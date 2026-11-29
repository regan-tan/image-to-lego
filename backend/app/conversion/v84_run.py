"""Supervised offline V8.4 replay, refinement, validation and artifact export."""

import argparse
from collections import Counter
from collections.abc import Callable
from dataclasses import fields
from pathlib import Path
from time import monotonic
from typing import Any, cast

import numpy as np
from PIL import Image, ImageDraw

from app.conversion import core
from app.conversion.colors import COLORS_BY_KEY, DEFAULT_COLOR
from app.conversion.geometry_first_v8 import CELL_MM, SourceGeometry, SourceVolume
from app.conversion.v8_inspection import _save_shaded, _save_visual_glb, assembly_surface
from app.conversion.v8_outputs import _cloud_distance, part_triangles
from app.conversion.v8_visuals import VISUAL_VIEWS, camera_for, frame_lighting, rasterize, shade
from app.conversion.v83_mechanics import AssemblyIndex, components, eligible_parts, validate_final
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY
from app.conversion.v83_refinement import DEFAULT_SLOPE_ATTEMPTS, fit_slopes
from app.conversion.v83_run import (
    CHECKPOINT_RESERVE_SECONDS,
    WriteJson,
    _actual_colours,
    _baseline,
    _before_after,
    _colour,
    _evaluate,
    _exports,
    _heatmaps,
    _missing_audit,
    _record,
    _shape_metrics,
)
from app.conversion.v83_surface import SurfaceEvidence, apply_colour, capture
from app.conversion.v84_reconstruction import (
    DEFAULT_RECONSTRUCTION_ATTEMPTS,
    MAX_ACCEPTED_PATCHES,
    MAX_ADDED_PARTS,
    MAX_REMOVED_PARTS,
    _ray_points,
    patch_gain,
    pose_record,
    ranked_neighborhoods,
    reconstruct,
)

DISTANCE_SAMPLE_PITCH_PIXELS = 12
PATCH_EXAMPLE_LIMIT = 6
PATCH_PREVIEW_PIXELS = 240
BASELINE_VERSION = "geometry-first-v8.3"
MAX_CHECKPOINT_BYTES = 4 * 1024**2


def _replay_slopes(
    baseline: Path,
    index: AssemblyIndex,
    full: SurfaceEvidence,
    head: SurfaceEvidence | None,
    cap: int,
    deadline: float,
) -> dict[str, object]:
    candidates: list[dict[str, object]] = []
    detail: Counter[str] = Counter()
    report = fit_slopes(
        index,
        full,
        head,
        cap,
        DEFAULT_SLOPE_ATTEMPTS,
        deadline,
        audit=candidates,
        screening_detail=detail,
    )
    historical = _record(baseline / "slope-candidates.json")
    matches = report.record() == historical
    exact = {}
    if matches:
        frames = (full.views, head.views) if head else (full.views,)
        for item in candidates:
            if monotonic() >= deadline:
                break
            x, y, z = cast(list[int], item["position"])
            p = core.BrickPlacement(
                eligible_parts()["4286"],
                core.GridPosition(x, y, z),
                cast(int, item["rotation"]),
            )
            removed = set(cast(list[int], item["removed"]))
            gain, rays, regions = patch_gain(index, removed, (p,), frames)
            item["exactGainMmPerChangedRay"] = gain
            item["exactChangedRays"] = rays
            item["exactRegionLossReductionMmRays"] = regions
        exact = {
            "rescored": sum("exactChangedRays" in item for item in candidates),
            "interpretation": "Uses the original pose and removal list with retained occluders.",
        }
    return {
        "historical": historical,
        "replay": report.record(),
        "matchesHistoricalTotals": matches,
        "patchScreeningDetail": dict(detail),
        "counterfactualMechanics": dict(
            Counter(str(item["independentMechanicalGate"]) for item in candidates)
        ),
        "exactRescore": exact,
        "scoredCandidates": candidates,
    }


def _sample_points(evidence: SurfaceEvidence, *, source: bool) -> np.ndarray:
    points = []
    for view in evidence.views.values():
        frame = view.source if source else view.assembly
        stride = DISTANCE_SAMPLE_PITCH_PIXELS
        ys, xs = np.nonzero(frame.visible[::stride, ::stride])
        if len(ys):
            points.append(_ray_points(frame.depth, ys * stride, xs * stride, view))
    return np.concatenate(points) if points else np.empty((0, 3))


def _surface_distances(
    before: SurfaceEvidence, after: SurfaceEvidence, diagonal: float
) -> dict[str, object]:
    reference = _sample_points(before, source=True)
    metrics: dict[str, object] = {}
    for stage, evidence in (("baseline", before), ("final", after)):
        body = _sample_points(evidence, source=False)
        if not len(reference) or not len(body):
            metrics[stage] = {"sourcePoints": len(reference), "legoPoints": len(body)}
            continue
        distance = _cloud_distance(reference, body, diagonal)
        distance.pop("samplesPerSurface")
        metrics[stage] = {
            **distance,
            "sourcePoints": len(reference),
            "legoPoints": len(body),
        }
    return metrics


def _visible_recovery(
    volume: SourceVolume, first: np.ndarray, last: np.ndarray, roi: np.ndarray | None
) -> dict[str, object]:
    regions = {"full": np.ones_like(volume.target)}
    if roi is not None:
        region = np.zeros_like(volume.target)
        region[tuple(slice(a, b) for a, b in zip(*roi, strict=True))] = True
        regions["roi"] = region
    result: dict[str, object] = {}
    for name, region in regions.items():
        observed = volume.observed_surface & volume.target & region
        missing = volume.target & region & ~first
        current = volume.target & region & ~last
        recovered = missing & last & observed
        exposed_gaps = current & observed
        result[name] = {
            "missingTargetBefore": int(np.count_nonzero(missing)),
            "missingTargetAfter": int(np.count_nonzero(current)),
            "missingObservedBefore": int(np.count_nonzero(missing & observed)),
            "missingObservedAfter": int(np.count_nonzero(exposed_gaps)),
            "recoveredObservedCells": np.argwhere(recovered).tolist(),
            "newMissingObservedCells": np.argwhere(exposed_gaps & first).tolist(),
            "recoveredMissingCells": int(np.count_nonzero(missing & last)),
        }
    return result


def _examples(
    output: Path,
    accepted: list[dict[str, object]],
    poses: dict[int, core.BrickPlacement],
    max_triangles: int,
) -> None:
    # Show both the actual removed placements and the actual additions in a common frame.
    ranked = sorted(
        accepted,
        key=lambda row: -sum(cast(list[float], row["regionLossReductionMmRays"])),
    )
    selection = []
    families = set()
    for patch in ranked:
        primary = poses[cast(list[int], patch["addedIds"])[0]].brick_type
        family = primary.family if primary.shape != "rectangular" else "rectangular"
        if family not in families:
            families.add(family)
            selection.append(patch)
    selection.extend(patch for patch in ranked if patch not in selection)
    selection = selection[:PATCH_EXAMPLE_LIMIT]
    if not selection:
        return
    tile = PATCH_PREVIEW_PIXELS
    sheet = Image.new("RGB", (2 * tile, (tile + 24) * len(selection)), "white")
    draw = ImageDraw.Draw(sheet)
    for row, record in enumerate(selection):
        groups = [
            tuple(poses[i] for i in cast(list[int], record[key]))
            for key in ("removedIds", "addedIds")
        ]
        triangles = [part_triangles(group, max_triangles)[0] for group in groups]
        points = np.concatenate(triangles).reshape(-1, 3)
        bounds = np.array((points.min(axis=0), points.max(axis=0)))
        camera = camera_for(bounds, VISUAL_VIEWS["perspective"], tile, perspective=True)
        for col, (label, group, mesh) in enumerate(
            zip(("Removed", "Added"), groups, triangles, strict=True)
        ):
            draw.text(
                (col * tile + 8, row * (tile + 24) + 7),
                f"{label} ({len(group)}) at {record['seed']}",
                fill="#26313d",
            )
            if len(mesh):
                frame = rasterize(mesh, camera)
                image = shade(frame, frame_lighting(mesh, frame, camera), np.array((160, 165, 169)))
                sheet.paste(image, (col * tile, row * (tile + 24) + 24))
    sheet.save(output / "local-reconstruction-examples.png")


def _checkpoint_pose(record: dict[str, Any]) -> core.BrickPlacement:
    x, y, z = record["position"]
    angle = record["rotation"]
    part = eligible_parts(expanded=True).get(record["partId"])
    if part is None or any(type(value) is not int for value in (x, y, z, angle)):
        raise ValueError("Invalid part or pose in V8.4 checkpoint.")
    return core.BrickPlacement(part, core.GridPosition(x, y, z), angle, color=record["colour"])


def restore_patches(index: AssemblyIndex, accepted: list[dict[str, Any]], cap: int) -> None:
    if len(accepted) > MAX_ACCEPTED_PATCHES:
        raise ValueError("Too many accepted patches in V8.4 checkpoint.")
    for row in accepted:
        removed = row["removedIds"]
        added = row["added"]
        if (
            removed != sorted(set(removed))
            or len(removed) > MAX_REMOVED_PARTS
            or not 0 < len(added) <= MAX_ADDED_PARTS
            or any(i not in index.placements for i in removed)
            or row["removed"] != [pose_record(index.placements[i]) for i in removed]
            or row["addedIds"] != list(range(index.next_id, index.next_id + len(added)))
        ):
            raise ValueError("V8.4 checkpoint does not match the assembly it replaces.")
        rejection = index.replace(set(removed), tuple(map(_checkpoint_pose, added)), cap)
        if rejection:
            raise ValueError(f"Invalid V8.4 checkpoint patch: {rejection}")


def run_reconstruction(
    args: argparse.Namespace,
    state: dict[str, Any],
    source: SourceGeometry,
    volume: SourceVolume,
    output: Path,
    *,
    begin: Callable[[str], None],
    write_json: WriteJson,
) -> tuple[str, str | None]:
    begin("V8.3 baseline verification and fixed reference")
    cap, digest = int(state["maxParts"]), str(state["sourceSha256"])
    max_preview = int(state["maxPreviewTriangles"])
    baseline = args.reuse_baseline
    roi = np.asarray(args.roi).reshape(2, 3) if args.roi else None
    extent = np.asarray(volume.target.shape) * CELL_MM
    bounds = np.asarray(((0, 0, 0), extent))
    roi_mm = roi * CELL_MM if roi is not None else None
    mono, original, baseline_mechanics, _ = _baseline(
        baseline, source, volume, digest, cap, version=BASELINE_VERSION
    )
    baseline_full = capture(source, mono, bounds)
    baseline_head = capture(source, mono, roi_mm, clip=True) if roi_mm is not None else None
    write_json(
        output / "baseline-verification.json",
        {
            "reusedSavedAssembly": True,
            "version": BASELINE_VERSION,
            "sourceSha256": digest,
            "grid": state["grid"],
            "parts": len(mono),
            "partCap": cap,
            "baselineComponents": baseline_mechanics.components,
            "baselineIsolated": baseline_mechanics.isolated,
            "missingCellAudit": _missing_audit(
                volume,
                baseline_mechanics.occupancy,
                tuple(args.roi) if args.roi else None,
                AssemblyIndex.build(mono, volume.target),
            ),
        },
    )

    index = AssemblyIndex.build(original, volume.target, expanded=True)
    original_groups = components(index.links)
    saved_checkpoint: Path | None = args.replay_reconstruction
    if saved_checkpoint is not None:
        begin("replay accepted reconstruction patches")
        if saved_checkpoint.stat().st_size > MAX_CHECKPOINT_BYTES:
            raise ValueError("V8.4 checkpoint exceeds the size limit.")
        prior = _record(saved_checkpoint.parent / "run-state.json")
        if any(
            prior.get(key) != state[key] for key in ("sourceSha256", "grid", "maxParts", "roiCells")
        ):
            raise ValueError("Checkpoint source, grid, part cap or ROI does not match.")
        search_record = _record(saved_checkpoint)
        if (
            search_record["baseAssemblyVersion"] != BASELINE_VERSION
            or search_record["sourceSha256"] != digest
        ):
            raise ValueError("V8.4 checkpoint differs from the required source or baseline.")
        restore_patches(index, search_record["accepted"], cap)
        state["replayedSearch"] = {
            "stageDurationsSeconds": prior["stageDurationsSeconds"],
            "priorOutcome": prior["status"],
            "priorReason": prior.get("reason"),
        }
        write_json(
            output / "v83-slope-diagnosis.json",
            _record(saved_checkpoint.parent / "v83-slope-diagnosis.json"),
        )
    else:
        begin("V8.3 slope diagnosis")
        write_json(
            output / "v83-slope-diagnosis.json",
            _replay_slopes(
                baseline,
                AssemblyIndex.build(mono, volume.target),
                baseline_full,
                baseline_head,
                cap,
                float(state["stageStartedMonotonic"])
                + args.max_stage_seconds
                - CHECKPOINT_RESERVE_SECONDS,
            ),
        )
        begin("bounded local reconstruction")
        frames = (
            (baseline_full.views, baseline_head.views) if baseline_head else (baseline_full.views,)
        )
        deadline = (
            float(state["stageStartedMonotonic"])
            + args.max_stage_seconds
            - CHECKPOINT_RESERVE_SECONDS
        )
        attempt_limit = min(
            args.reconstruction_attempts or DEFAULT_RECONSTRUCTION_ATTEMPTS,
            int(state["maxOperations"]),
        )
        search = reconstruct(
            index,
            ranked_neighborhoods(index, volume.observed_surface, baseline_full, baseline_head),
            frames,
            cap,
            attempt_limit,
            deadline,
            checkpoint=lambda report: write_json(
                output / "reconstruction-checkpoint.json",
                {
                    "baseAssemblyVersion": BASELINE_VERSION,
                    "sourceSha256": digest,
                    **report.record(),
                },
            ),
        )
        search_record = {
            "baseAssemblyVersion": BASELINE_VERSION,
            "sourceSha256": digest,
            **search.record(),
        }
    write_json(output / "reconstruction-checkpoint.json", search_record)
    accepted = search_record["accepted"]

    begin("whole-assembly validation and corrected appearance")
    mechanics, validation = validate_final(index, original_groups, cap)
    ids = tuple(index.placements)
    final = tuple(index.placements.values())
    full = capture(source, final, bounds, reference=baseline_full.views)
    head = (
        capture(source, final, roi_mm, clip=True, reference=baseline_head.views)
        if baseline_head is not None and roi_mm is not None
        else None
    )
    retained = (
        all(
            sum(v["combinedLossSum"] for v in _shape_metrics(after).values())
            <= sum(v["combinedLossSum"] for v in _shape_metrics(before).values())
            for before, after in ((baseline_full, full), (baseline_head, head))
            if before is not None and after is not None
        )
        and not mechanics.exceeds_part_cap
    )
    if not retained:
        index = AssemblyIndex.build(original, volume.target, expanded=True)
        mechanics, validation = validate_final(index, original_groups, cap)
        ids, final, full, head = tuple(index.placements), original, baseline_full, baseline_head

    visual = assembly_surface(final, mechanics.occupancy, max_preview, refined=True)
    recoloured, colour_records = _colour(final, full, visual.exterior)
    shared = np.intersect1d(baseline_full.samples.ray, full.samples.ray)
    original_owners = baseline_full.samples.owner[
        np.searchsorted(baseline_full.samples.ray, shared)
    ]
    updated_owners = np.asarray(ids)[full.samples.owner[np.searchsorted(full.samples.ray, shared)]]
    changed_owner = original_owners != updated_owners
    affected = set(updated_owners[changed_owner]) | set(original_owners[changed_owner])
    for evidence, evidence_ids in (
        (baseline_full, np.arange(len(original))),
        (full, np.asarray(ids)),
    ):
        exclusive = ~np.isin(evidence.samples.ray, shared, assume_unique=True)
        affected.update(evidence_ids[evidence.samples.owner[exclusive]])
    if retained and accepted:
        final = tuple(
            best if key >= len(original) or key in affected else existing
            for key, best, existing in zip(ids, recoloured, final, strict=True)
        )
    _actual_colours(final, full, colour_records)
    missing = volume.target & ~mechanics.occupancy
    status = "completed" if mechanics.passed and not np.any(missing) else "incomplete"
    reason = None if status == "completed" else "Uncovered target cells or failed mechanical gates."
    usage = dict(
        Counter(p.brick_type.part_id for p in final if p.brick_type.shape != "rectangular")
    )
    state.update(
        {
            "partCount": len(final),
            "mechanicalValidationPassed": mechanics.passed,
            "baselineReused": True,
            "coverage": float(np.count_nonzero(mechanics.occupancy) / volume.target.sum()),
            "acceptedPatches": len(accepted) if retained else 0,
            "reconstructionStopReason": search_record["stopReason"],
        }
    )
    write_json(
        output / "local-reconstruction.json",
        {
            **search_record,
            "batchRetained": retained,
            "specializedPartCounts": usage,
        },
    )
    write_json(
        output / "mechanical-validation.json",
        {
            **{
                f.name: getattr(mechanics, f.name)
                for f in fields(mechanics)
                if f.name != "occupancy"
            },
            **validation,
            "passed": mechanics.passed,
        },
    )
    write_json(
        output / "missing-visible-surface.json",
        _visible_recovery(
            volume,
            baseline_mechanics.occupancy,
            mechanics.occupancy,
            roi,
        ),
    )
    np.savez_compressed(
        output / "assembly-occupancy.npz",
        occupied=mechanics.occupancy,
        missing=missing,
        ground_contact=mechanics.occupancy[:, :, 0],
    )

    begin("validated assembly exports")
    prefix = "diagnostic-" if status != "completed" else ""
    grey = COLORS_BY_KEY[DEFAULT_COLOR]
    for name, placements in (
        (prefix, tuple(apply_colour(p, grey) for p in final)),
        (f"{prefix}source-color-", final),
    ):
        _exports(
            output,
            name,
            source,
            digest,
            placements,
            mechanics,
            cap,
            int(search_record["attempts"]),
            status,
            write_json,
            reconstruction=True,
        )
    _save_visual_glb(output, visual, final, status)
    write_json(
        output / "colour-diagnostics.json",
        {
            "recomputedAffectedVisibleParts": len(affected & set(ids)) if retained else 0,
            "matchedRays": len(full.samples.ray),
            "rejectedSourceRays": full.rejected,
            "placements": colour_records,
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
        original,
        original,
        original,
        final,
        baseline_full,
        baseline_head,
        baseline_full,
        baseline_head,
        full,
        head,
        mechanics,
        bounds,
        write_json,
    )
    diagonal = float(np.linalg.norm(np.ptp(source.vertices_mm, axis=0)))
    write_json(
        output / "visible-surface-distances.json",
        {
            "sampling": "Nearest sampled points on visible hulls in five fixed cameras.",
            "pixelStride": DISTANCE_SAMPLE_PITCH_PIXELS,
            "full": _surface_distances(baseline_full, full, diagonal),
            "roi": _surface_distances(baseline_head, head, diagonal)
            if baseline_head and head
            else None,
        },
    )
    _heatmaps(output, "", full, colour_records)
    if head is not None:
        _heatmaps(output, "roi-", head, colour_records)

    begin("shaded comparisons and reconstruction examples")
    _save_shaded(output, source, visual, final, bounds, roi_mm, status)
    _before_after(output, baseline, ("V8.3 assembly", "V8.4 assembly"))
    if retained:
        # Earlier replacements may themselves be removed by later patches.
        # The versioned checkpoint records those complete intermediate poses.
        poses = dict(enumerate(original))
        catalogue = eligible_parts(expanded=True)
        for row in accepted:
            for idx, part in zip(
                cast(list[int], row["addedIds"]),
                cast(list[dict[str, Any]], row["added"]),
                strict=True,
            ):
                x, y, z = part["position"]
                material = REFINEMENT_COLORS_BY_KEY[part["colour"]]
                poses[idx] = apply_colour(
                    core.BrickPlacement(
                        catalogue[part["partId"]],
                        core.GridPosition(x, y, z),
                        part["rotation"],
                    ),
                    material,
                )
        _examples(output, accepted, poses, max_preview)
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
