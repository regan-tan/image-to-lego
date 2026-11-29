"""Offline V8.3 orchestration and durable diagnostic exports."""

import argparse
import json
from collections import Counter
from collections.abc import Callable
from dataclasses import fields
from pathlib import Path
from time import monotonic
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

from app.conversion import core
from app.conversion.colors import COLORS_BY_KEY, DEFAULT_COLOR
from app.conversion.geometry_first_v8 import (
    CELL_MM,
    ResourceExhausted,
    SourceGeometry,
    SourceVolume,
)
from app.conversion.packing_v8 import MechanicalResult, pack_volume, validate_assembly
from app.conversion.v8_inspection import (
    _save_shaded,
    _save_visual_glb,
    assembly_surface,
    ground_diagnostics,
    resolution_diagnostics,
)
from app.conversion.v8_outputs import (
    fidelity_metrics,
    model_export,
    part_triangles,
    render_previews,
    voxel_surface,
)
from app.conversion.v83_mechanics import (
    SLOPE_ID,
    AssemblyIndex,
    components,
    eligible_parts,
    envelope,
    validate_final,
)
from app.conversion.v83_palette import (
    ELEMENT_BY_PAIR,
    PALETTE_VERSION,
    REFINEMENT_COLORS_BY_KEY,
    verified,
)
from app.conversion.v83_refinement import (
    DEFAULT_SLOPE_ATTEMPTS,
    DEFAULT_SPLIT_ATTEMPTS,
    colour_statistics,
    fit_slopes,
    split_colours,
)
from app.conversion.v83_surface import (
    COLOR_DISTANCE_MM,
    MIN_NORMAL_DOT,
    MISSING_RAY_COST_MM,
    PALETTE_INDEX,
    SurfaceEvidence,
    apply_colour,
    capture,
    choose,
    depth_measurement,
)

# Leave time for the refinement stage to persist its final accepted state before
# the independent process supervisor enforces the stage deadline.
CHECKPOINT_RESERVE_SECONDS = 3.0
DIAGNOSTIC_VIEWS = ("front", "side", "rear", "top")

WriteJson = Callable[[Path, dict[str, Any]], None]


def _record(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _baseline(
    path: Path,
    source: SourceGeometry,
    volume: SourceVolume,
    digest: str,
    cap: int,
    *,
    version: str = "geometry-first-v8",
) -> tuple[tuple[core.BrickPlacement, ...], tuple[core.BrickPlacement, ...], MechanicalResult, int]:
    record = _record(path / "diagnostic-canonical-lego-model.json")
    coloured = _record(path / "diagnostic-source-color-canonical-lego-model.json")
    saved_source = _record(path / "source-metadata.json")
    saved_settings = _record(path / "run-state.json")
    grid = source.grid
    expected_grid = {
        "widthStuds": grid.width_studs,
        "depthStuds": grid.depth_studs,
        "heightPlates": grid.height_plates,
    }
    for model in (record, coloured):
        metadata = model["metadata"]
        if (
            metadata["algorithmVersion"] != version
            or metadata["gridSize"] != expected_grid
            or metadata["sourceSha256"] != digest
            or metadata["maxParts"] != cap
            or model["partCount"] != len(model["placements"])
        ):
            raise ValueError(
                "Saved canonical assembly does not match the requested source/grid/cap."
            )
    for field in ("upAxis", "mmPerSourceUnit", "verticesMmExtents", "vertices", "triangles"):
        if saved_source[field] != source.metadata[field]:
            raise ValueError(f"Saved source geometry differs at {field}.")
    if saved_source["sourceSha256"] != digest or saved_settings["sourceSha256"] != digest:
        raise ValueError("Saved source digest does not match.")
    with np.load(path / "geometry-classes.npz", allow_pickle=False) as stored:
        for key, observed in (
            ("target", volume.target),
            ("classes", volume.classes),
            ("observed_surface", volume.observed_surface),
            ("protected", ~volume.target),
        ):
            if not np.array_equal(stored[key], observed):
                raise ValueError(f"Saved baseline volume differs at {key}.")
    catalogue = eligible_parts()

    def placements(model: dict[str, Any]) -> tuple[core.BrickPlacement, ...]:
        result = []
        for item in model["placements"]:
            part = catalogue[item["partId"]]
            color = REFINEMENT_COLORS_BY_KEY[item["color"]]
            if not verified(part, color) or item["colorId"] != color.color_id:
                raise ValueError("Saved placement has an unverified colour.")
            pose = item["position"]
            result.append(
                apply_colour(
                    core.BrickPlacement(
                        part,
                        core.GridPosition(pose["x"], pose["y"], pose["z"]),
                        item["orientationDegrees"],
                    ),
                    color,
                )
            )
        return tuple(result)

    mono, color = placements(record), placements(coloured)
    grey = COLORS_BY_KEY[DEFAULT_COLOR]
    if tuple(apply_colour(p, grey) for p in color) != mono:
        raise ValueError("Saved coloured and monochromatic placements differ in geometry.")
    checked = validate_assembly(mono, volume.target, cap)
    if any(
        (
            checked.collision_pairs,
            checked.unevaluated,
            checked.unsupported,
            checked.out_of_bounds,
            checked.ungrounded,
            checked.protected_cells_filled,
            checked.exceeds_part_cap,
        )
    ):
        raise ValueError("Saved baseline has mechanically unsafe placements.")
    with np.load(path / "assembly-occupancy.npz", allow_pickle=False) as occupancy:
        if not np.array_equal(occupancy["occupied"], checked.occupancy):
            raise ValueError("Saved canonical assembly does not reproduce its stored occupancy.")
    return mono, color, checked, int(record["metadata"]["candidateCount"])


def _colour(
    placements: tuple[core.BrickPlacement, ...],
    evidence: SurfaceEvidence,
    exterior: np.ndarray,
    legacy: tuple[core.BrickPlacement, ...] | None = None,
    legacy_counts: list[int] | None = None,
) -> tuple[tuple[core.BrickPlacement, ...], list[dict[str, object]]]:
    result = []
    rows_by_part = evidence.samples.for_parts(len(placements))
    records = []
    for index, (placement, rows) in enumerate(zip(placements, rows_by_part, strict=True)):
        choice = choose(placement, rows, evidence.samples)
        result.append(apply_colour(placement, choice.color))
        reason = "minimum area-weighted robust CIEDE2000"
        fallback = None
        if not len(rows):
            if not exterior[index] and not evidence.visible[index]:
                fallback = "hidden interior"
            elif evidence.visible[index]:
                fallback = (
                    "visible with unavailable source material"
                    if evidence.rejected["materialUnavailable"]
                    else "visible without compatible source samples"
                )
            else:
                fallback = "exterior occluded in five orthographic views"
            reason = "verified fallback"
        diagnostics = colour_statistics(choice, rows, evidence.samples)
        if legacy is not None:
            previous = legacy[index].color
            samples = evidence.samples
            error = (
                float(
                    np.average(
                        samples.errors[rows, PALETTE_INDEX[previous]], weights=samples.weights[rows]
                    )
                )
                if len(rows)
                else None
            )
            diagnostics["previousColour"] = previous
            diagnostics["previousMeanCiede2000"] = error
            diagnostics["previousCorrespondenceCount"] = (
                legacy_counts[index] if legacy_counts is not None else None
            )
            original_palette = choose(placement, rows, samples, original_palette_only=True)
            diagnostics["oldPaletteOnNewSamples"] = original_palette.color.key
            diagnostics["oldPaletteOnNewSamplesMeanCiede2000"] = original_palette.mean_error
        records.append(
            {
                "placementIndex": index,
                "partId": placement.brick_type.part_id,
                "position": [placement.position.x, placement.position.y, placement.position.z],
                "exterior": bool(exterior[index] or evidence.visible[index]),
                "visible": bool(evidence.visible[index]),
                "candidateColourIds": [c.color_id for c in choice.candidates],
                "chosenColour": choice.color.key,
                "manufacturerElementId": ELEMENT_BY_PAIR.get(
                    (placement.brick_type.part_id, choice.color.color_id)
                ),
                "reason": reason,
                "fallback": fallback,
                **diagnostics,
            }
        )
    return tuple(result), records


def _exports(
    output: Path,
    prefix: str,
    source: SourceGeometry,
    digest: str,
    placements: tuple[core.BrickPlacement, ...],
    validation: MechanicalResult,
    cap: int,
    operations: int,
    status: str,
    write_json: WriteJson,
    *,
    reconstruction: bool = False,
) -> None:
    canonical, bom, ldraw = model_export(
        source,
        digest,
        placements,
        validation,
        cap,
        operations,
        status,
        refined=True,
        reconstruction=reconstruction,
    )
    write_json(output / f"{prefix}canonical-lego-model.json", canonical)
    write_json(output / f"{prefix}parts-list.json", bom)
    (output / f"{prefix}model.ldr").write_text(ldraw, encoding="utf-8")


def _missing_audit(
    volume: SourceVolume,
    occupied: np.ndarray,
    roi: tuple[int, ...] | None,
    index: AssemblyIndex,
) -> dict[str, object]:
    missing = volume.target & ~occupied
    padded = np.pad(volume.target, 1)
    exposed = np.zeros_like(missing)
    for axis in range(3):
        for sign in (-1, 1):
            start = [1, 1, 1]
            start[axis] += sign
            section = tuple(slice(i, i + n) for i, n in zip(start, missing.shape, strict=True))
            exposed |= ~padded[section]
    support = np.ones_like(missing)
    support[:, :, 1:] = occupied[:, :, :-1]
    # Rectangular stock has a verified stud at every footprint position only
    # at the top plane. Cavity/overhang occupancy alone is not direct support.
    direct = np.zeros_like(missing)
    direct[:, :, 0] = True
    for placement in index.placements.values():
        x, y, z = envelope(placement)
        if z.stop < missing.shape[2]:
            direct[x, y, z.stop] = True
    if roi:
        region = tuple(slice(lo, hi) for lo, hi in zip(roi[:3], roi[3:], strict=True))
        missing = missing[region]
        exposed, support, direct = exposed[region], support[region], direct[region]
        observed = volume.observed_surface[region]
    else:
        observed = volume.observed_surface
    return {
        "missing": int(missing.sum()),
        "adjacentToNonTarget": int((missing & exposed).sum()),
        "targetInterior": int((missing & ~exposed).sum()),
        "observedSourceSurface": int((missing & observed).sum()),
        "occupiedCellBelowOrGround": int((missing & support).sum()),
        "verifiedDirectSupportForOneStudPlate": int((missing & direct).sum()),
        "unsupportedOneStudPlate": int((missing & ~direct).sum()),
        "packingOrderEvidence": "saved final placements only; no historical candidate trace",
    }


def _shape_metrics(evidence: SurfaceEvidence) -> dict[str, dict[str, Any]]:
    return {
        name: depth_measurement(view, evidence.source_normals, evidence.body_normals)
        for name, view in evidence.views.items()
    }


def _heatmaps(
    output: Path,
    prefix: str,
    evidence: SurfaceEvidence,
    records: list[dict[str, object]],
) -> None:
    for name in DIAGNOSTIC_VIEWS:
        view = evidence.views[name]
        assembly = view.assembly.visible
        source = view.source.visible
        owners = evidence.owners[view.assembly.face[assembly]]
        backgrounds = (236, 238, 242)
        fallback = np.full((*assembly.shape, 3), backgrounds, dtype=np.uint8)
        fallback[assembly] = [
            (213, 52, 140) if records[i]["fallback"] else (70, 146, 132) for i in owners
        ]
        color = np.full((*assembly.shape, 3), backgrounds, dtype=np.uint8)
        errors = np.asarray([float(records[i]["meanCiede2000"] or 0) for i in owners])
        strength = np.minimum(errors / 40, 1)
        color[assembly] = np.column_stack((255 * strength, 180 * (1 - strength), 64 + 0 * strength))
        colour_values = color[assembly]
        colour_values[[records[i]["fallback"] is not None for i in owners]] = (213, 52, 140)
        color[assembly] = colour_values
        geo = np.full((*assembly.shape, 3), backgrounds, dtype=np.uint8)
        geo[source & ~assembly], geo[assembly & ~source] = (50, 80, 220), (230, 55, 160)
        shared = source & assembly
        signed = view.assembly.depth[shared] - view.source.depth[shared]
        strength = np.minimum(np.abs(signed) / 16, 1)
        geo[shared] = np.column_stack(
            (
                np.where(signed > 0, 100 + 155 * strength, 40 * (1 - strength)),
                158 * (1 - strength),
                np.where(signed < 0, 100 + 155 * strength, 40 * (1 - strength)),
            )
        )
        for metric, pixels in (
            ("fallback", fallback),
            ("colour-error", color),
            ("depth-error", geo),
        ):
            Image.fromarray(pixels).save(output / f"{prefix}{metric}-{name}.png")


def _before_after(
    output: Path, baseline: Path, labels: tuple[str, str] = ("V8.2 assembly", "V8.3 assembly")
) -> None:
    for prefix in ("", "roi-"):
        for key in ("lego", "lego-color"):
            tiles = []
            for folder in (baseline, output):
                with Image.open(folder / f"{prefix}{key}-front.png") as image:
                    tiles.append(image.copy())
            with Image.open(output / f"{prefix}{key.replace('lego', 'source')}-front.png") as image:
                tiles.insert(0, image.copy())
            sheet = Image.new("RGB", (400 * len(tiles), 430), "white")
            draw = ImageDraw.Draw(sheet)
            for i, (tile, title) in enumerate(
                zip(tiles, ("Original source", *labels), strict=True)
            ):
                draw.text((400 * i + 8, 8), title, fill="#26313d")
                sheet.paste(tile.resize((400, 400), Image.Resampling.LANCZOS), (400 * i, 30))
            mode = "coloured" if key.endswith("color") else "monochromatic"
            sheet.save(output / f"{prefix}{mode}-before-after.png")


def run_refinement(
    args: argparse.Namespace,
    state: dict[str, Any],
    source: SourceGeometry,
    volume: SourceVolume,
    output: Path,
    *,
    begin: Callable[[str], None],
    write_json: WriteJson,
) -> tuple[str, str | None]:
    begin("baseline verification")
    cap, operations = int(state["maxParts"]), int(state["maxOperations"])
    max_preview, digest = int(state["maxPreviewTriangles"]), str(state["sourceSha256"])
    roi = np.asarray(args.roi).reshape(2, 3) if args.roi else None
    extent = np.asarray(volume.target.shape) * CELL_MM
    bounds = np.array(((0, 0, 0), extent))
    roi_mm = roi * CELL_MM if roi is not None else None
    baseline: Path | None = args.reuse_baseline
    legacy_counts = None
    if baseline:
        mono, original_colours, baseline_validation, operations = _baseline(
            baseline, source, volume, digest, cap
        )
        legacy_counts = _record(baseline / "colour-diagnostics.json")["sampleCountByPlacementIndex"]
    else:
        packed = pack_volume(volume.target, max_parts=cap, max_operations=operations)
        if not packed.placements and packed.stop_reason == "operation limit":
            raise ResourceExhausted("Rectangular construction reached its operation limit.")
        if not packed.placements:
            raise ValueError("No usable rectangular baseline to refine.")
        mono = original_colours = packed.placements
        operations = packed.operations
        baseline_validation = validate_assembly(mono, volume.target, cap)
        state["constructionStopReason"] = packed.stop_reason
    index = AssemblyIndex.build(mono, volume.target)
    original_groups = components(index.links)
    _, original_mechanics = validate_final(index, original_groups, cap)
    write_json(
        output / "baseline-verification.json",
        {
            "reusedSavedAssembly": baseline is not None,
            "sourceSha256": digest,
            "partCount": len(mono),
            "grid": state["grid"],
            "baselineComponents": len(original_groups),
            "baselineConnectionEdges": baseline_validation.connection_edges,
            "baselineIsolated": baseline_validation.isolated,
            "missingCellAudit": {
                "full": _missing_audit(volume, baseline_validation.occupancy, None, index),
                "roi": _missing_audit(volume, baseline_validation.occupancy, tuple(args.roi), index)
                if roi is not None
                else None,
            },
            "largestComponent": original_mechanics["componentSizes"],
        },
    )
    begin("visible colour correspondence")
    before = capture(source, mono, bounds)
    before_roi = capture(source, mono, roi_mm, clip=True) if roi_mm is not None else None
    original_visual = assembly_surface(
        mono, baseline_validation.occupancy, max_preview, refined=True
    )
    corrected, attribution = _colour(
        mono, before, original_visual.exterior, original_colours, legacy_counts
    )
    for idx, placement in enumerate(corrected):
        index.placements[idx] = placement
    write_json(
        output / "baseline-colour-attribution.json",
        {
            "rejectedSourceRays": before.rejected,
            "placements": attribution,
        },
    )
    _exports(
        output,
        "corrected-colour-",
        source,
        digest,
        corrected,
        baseline_validation,
        cap,
        operations,
        "diagnostic",
        write_json,
    )
    begin("colour-boundary splitting")
    split_report = split_colours(
        index,
        before,
        cap,
        args.split_attempts or DEFAULT_SPLIT_ATTEMPTS,
        monotonic() + max(0.0, args.max_stage_seconds - CHECKPOINT_RESERVE_SECONDS),
        roi,
    )
    split = tuple(index.placements.values())
    split_lineage = tuple(index.lineage[idx] for idx in index.placements)
    split_check, _ = validate_final(index, original_groups, cap)
    if not np.array_equal(split_check.occupancy, baseline_validation.occupancy):
        raise ValueError("Colour splitting changed rectangular body occupancy.")
    write_json(output / "colour-splits.json", split_report.record())
    _exports(
        output,
        "colour-split-",
        source,
        digest,
        split,
        split_check,
        cap,
        operations,
        "diagnostic",
        write_json,
    )

    begin("local slope fitting")
    split_full = capture(source, split, bounds, reference=before.views)
    split_roi = (
        capture(source, split, roi_mm, clip=True, reference=before_roi.views)
        if roi_mm is not None and before_roi is not None
        else None
    )
    slope_report = fit_slopes(
        index,
        split_full,
        split_roi,
        cap,
        args.slope_attempts or DEFAULT_SLOPE_ATTEMPTS,
        float(state["stageStartedMonotonic"]) + args.max_stage_seconds - CHECKPOINT_RESERVE_SECONDS,
    )
    write_json(output / "slope-candidates.json", slope_report.record())

    begin("whole-assembly validation")
    mechanical, validation = validate_final(index, original_groups, cap)
    raw = tuple(index.placements.values())
    final_full = (
        capture(source, raw, bounds, reference=before.views)
        if slope_report.accepted
        else split_full
    )
    final_roi = (
        capture(source, raw, roi_mm, clip=True, reference=before_roi.views)
        if slope_report.accepted and roi_mm is not None and before_roi
        else split_roi
    )
    kept_slopes = bool(slope_report.accepted)
    if kept_slopes:
        pairs = [(split_full, final_full)]
        if split_roi and final_roi:
            pairs.append((split_roi, final_roi))
        kept_slopes = all(
            sum(v["combinedLossSum"] for v in _shape_metrics(after).values())
            <= sum(v["combinedLossSum"] for v in _shape_metrics(prior).values())
            for prior, after in pairs
        )
        if not kept_slopes:
            rebuilt = AssemblyIndex.build(split, volume.target)
            rebuilt.lineage = dict(enumerate(split_lineage))
            mechanical, validation = validate_final(rebuilt, original_groups, cap)
            raw, final_full, final_roi = split, split_full, split_roi
    visual = assembly_surface(raw, mechanical.occupancy, max_preview, refined=True)
    selected_colours, final_records = _colour(raw, final_full, visual.exterior)
    # Splits were selected on trials using these same physical samples. Preserve
    # their measured colours when no later geometry change was retained.
    final = selected_colours if kept_slopes else raw
    final_records = _actual_colours(final, final_full, final_records)
    missing = volume.target & ~mechanical.occupancy
    status = "completed" if mechanical.passed and not np.any(missing) else "incomplete"
    reason = None if status == "completed" else "Uncovered target cells or failed mechanical gates."
    if state.get("constructionStopReason") == "operation limit":
        status = "resource_exhausted"
        reason = "Rectangular construction reached its operation limit."
    state.update(
        {
            "partCount": len(final),
            "mechanicalValidationPassed": mechanical.passed,
            "baselineReused": baseline is not None,
            "acceptedColourSplits": len(split_report.accepted),
            "acceptedSlopes": len(slope_report.accepted) if kept_slopes else 0,
            "coverage": float(
                np.count_nonzero(mechanical.occupancy & volume.target) / volume.target.sum()
            ),
        }
    )
    write_json(
        output / "replacement-report.json",
        {
            "colourSplits": split_report.record(),
            "slopeTrials": slope_report.record(),
            "slopeBatchRetained": kept_slopes,
            "slopeBatchOutcome": (
                "retained"
                if kept_slopes
                else "rolled back by whole-model surface gate"
                if slope_report.accepted
                else "no locally admissible improvement"
            ),
            "specializedPartCounts": dict(
                Counter(
                    part.brick_type.part_id for part in final if part.brick_type.part_id == SLOPE_ID
                )
            ),
        },
    )
    write_json(
        output / "mechanical-validation.json",
        {
            **{
                f.name: getattr(mechanical, f.name)
                for f in fields(mechanical)
                if f.name != "occupancy"
            },
            **validation,
            "passed": mechanical.passed,
        },
    )
    np.savez_compressed(
        output / "assembly-occupancy.npz",
        occupied=mechanical.occupancy,
        missing=missing,
        ground_contact=mechanical.occupancy[:, :, 0],
    )
    write_json(
        output / "resolution-diagnostics.json",
        resolution_diagnostics(
            source, volume.target, mechanical.occupancy, tuple(args.roi) if args.roi else None
        ),
    )

    begin("validated assembly exports")
    grey = COLORS_BY_KEY[DEFAULT_COLOR]
    prefix = "diagnostic-" if status != "completed" else ""
    _exports(
        output,
        prefix,
        source,
        digest,
        tuple(apply_colour(p, grey) for p in final),
        mechanical,
        cap,
        operations,
        status,
        write_json,
    )
    _exports(
        output,
        f"{prefix}source-color-",
        source,
        digest,
        final,
        mechanical,
        cap,
        operations,
        status,
        write_json,
    )
    _save_visual_glb(output, visual, final, status)
    write_json(
        output / "preview-geometry.json",
        {
            "triangles": len(visual.triangles),
            "representations": dict(Counter(visual.representations)),
            "exteriorRepresentations": dict(
                Counter(
                    mode
                    for mode, exterior in zip(visual.representations, visual.exterior, strict=True)
                    if exterior
                )
            ),
            "representationByPlacementIndex": visual.representations,
        },
    )
    write_json(
        output / "colour-diagnostics.json",
        {
            "maximumCorrespondenceDistanceMm": COLOR_DISTANCE_MM,
            "minimumNormalDot": MIN_NORMAL_DOT,
            "paletteVerificationVersion": PALETTE_VERSION,
            "matchedRays": len(final_full.samples.owner),
            "rejectedSourceRays": final_full.rejected,
            "sourceMaterialStatus": source.appearance.status
            if source.appearance
            else "unavailable",
            "placements": final_records,
        },
    )
    begin("shape-aware and frozen evaluation")
    _evaluate(
        output,
        source,
        volume,
        extent,
        max_preview,
        baseline,
        original_colours,
        corrected,
        split,
        final,
        before,
        before_roi,
        split_full,
        split_roi,
        final_full,
        final_roi,
        mechanical,
        bounds,
        write_json,
    )
    _heatmaps(output, "", final_full, final_records)
    if final_roi:
        _heatmaps(output, "roi-", final_roi, final_records)
    begin("shaded comparisons")
    _save_shaded(output, source, visual, final, bounds, roi_mm, status)
    if baseline:
        _before_after(output, baseline)
    manifest = "artifact-manifest.json"
    write_json(
        output / manifest,
        {
            "files": sorted(
                {manifest, *(path.name for path in output.iterdir() if path.is_file())}
            ),
        },
    )
    return status, reason


def _actual_colours(
    placements: tuple[core.BrickPlacement, ...],
    evidence: SurfaceEvidence,
    records: list[dict[str, object]],
) -> list[dict[str, object]]:
    for placement, rows, record in zip(
        placements, evidence.samples.for_parts(len(placements)), records, strict=True
    ):
        if record["chosenColour"] == placement.color:
            continue
        record["chosenColour"] = placement.color
        record["reason"] = "retained volume-preserving split colour"
        record["manufacturerElementId"] = ELEMENT_BY_PAIR.get(
            (placement.brick_type.part_id, placement.color_id or "")
        )
        samples = evidence.samples
        record["meanCiede2000"] = (
            float(
                np.average(
                    samples.errors[rows, PALETTE_INDEX[placement.color]],
                    weights=samples.weights[rows],
                )
            )
            if len(rows)
            else None
        )
    return records


def _evaluate(
    output: Path,
    source: SourceGeometry,
    volume: SourceVolume,
    extent: np.ndarray,
    max_preview: int,
    baseline: Path | None,
    original: tuple[core.BrickPlacement, ...],
    corrected: tuple[core.BrickPlacement, ...],
    split: tuple[core.BrickPlacement, ...],
    final: tuple[core.BrickPlacement, ...],
    before: SurfaceEvidence,
    before_roi: SurfaceEvidence | None,
    split_full: SurfaceEvidence,
    split_roi: SurfaceEvidence | None,
    after: SurfaceEvidence,
    after_roi: SurfaceEvidence | None,
    mechanical: MechanicalResult,
    bounds: np.ndarray,
    write_json: WriteJson,
) -> None:
    from app.conversion.v83_surface import evaluate_colours

    results: dict[str, object] = {}
    for name, prior, divided, latest in (
        ("full", before, split_full, after),
        ("roi", before_roi, split_roi, after_roi),
    ):
        if prior is None or divided is None or latest is None:
            continue
        common = np.intersect1d(
            np.intersect1d(prior.samples.ray, divided.samples.ray), latest.samples.ray
        )
        results[name] = {
            "baselineDepth": _shape_metrics(prior),
            "splitDepth": _shape_metrics(divided),
            "finalDepth": _shape_metrics(latest),
            "colourOnSameCompatibleRays": {
                key: evaluate_colours(
                    placements, evidence, np.searchsorted(evidence.samples.ray, common)
                )
                for key, placements, evidence in (
                    ("baseline", original, prior),
                    ("corrected", corrected, prior),
                    ("split", split, divided),
                    ("final", final, latest),
                )
            },
            "colourMatchedRaysByStage": {
                "baseline": len(prior.samples.ray),
                "split": len(divided.samples.ray),
                "final": len(latest.samples.ray),
            },
        }
    write_json(
        output / "shape-aware-fidelity.json",
        {
            **results,
            "rayLossCapMm": MISSING_RAY_COST_MM,
            "samplePolicy": "400px orthographic first-visible body rays in fixed frames",
            "samplingUncertainty": "pixel-center quantization; each view reports pixels per mm",
            "limitations": "misses hidden surfaces, studs and seams; no surface registration",
        },
    )
    triangles = source.vertices_mm[source.faces]
    voxels = voxel_surface(volume.target, max_preview)
    nominal = voxel_surface(mechanical.occupancy, max_preview)
    preview, representations = part_triangles(final, max_preview)
    stages = {
        name: (render_previews(mesh, extent.tolist(), (160, 165, 169)), surface)
        for name, mesh, surface in (
            ("source", triangles, triangles),
            ("discretized", voxels, voxels),
            ("lego", preview, nominal),
        )
    }
    frozen = fidelity_metrics(stages, float(np.linalg.norm(np.ptp(source.vertices_mm, axis=0))))
    write_json(
        output / "fidelity-metrics.json",
        {
            **frozen,
            "legoPreviewRepresentations": representations,
            "surfaceDistanceUsesNominalBodyEnvelope": True,
            "missingTargetCells": int(np.count_nonzero(volume.target & ~mechanical.occupancy)),
            "excessOccupiedCells": int(np.count_nonzero(mechanical.occupancy & ~volume.target)),
            "baselineFrozen": _record(baseline / "fidelity-metrics.json") if baseline else None,
        },
    )
    write_json(
        output / "ground-diagnostics.json",
        ground_diagnostics(triangles, volume.target, mechanical.occupancy, bounds),
    )
