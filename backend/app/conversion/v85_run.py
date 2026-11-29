"""Replay a saved V8.4 subject and export an independently validated V8.5 assembly."""

import argparse
from collections import Counter
from collections.abc import Callable
from dataclasses import asdict, fields, replace
from pathlib import Path
from typing import Any, cast

import numpy as np

from app.conversion import core
from app.conversion.colors import COLORS_BY_KEY, DEFAULT_COLOR
from app.conversion.geometry_first_v8 import (
    CELL_MM,
    ResourceExhausted,
    SourceGeometry,
    SourceVolume,
)
from app.conversion.packing_v8 import MechanicalResult
from app.conversion.v8_inspection import _save_visual_glb, assembly_surface
from app.conversion.v8_outputs import model_export
from app.conversion.v8_visuals import VISUAL_VIEWS
from app.conversion.v83_mechanics import AssemblyIndex, components, eligible_parts, validate_final
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY
from app.conversion.v83_run import WriteJson, _record, _shape_metrics
from app.conversion.v83_surface import apply_colour, capture, evaluate_colours
from app.conversion.v84_run import _surface_distances, _visible_recovery
from app.conversion.v85_foundation import (
    FOUNDATION_HEIGHT,
    MAX_FOUNDATION_CELLS,
    MAX_FOUNDATION_OPERATIONS,
    build_foundation,
    completion,
    lift,
    validate_foundation,
)
from app.conversion.v85_inspection import (
    UNDERSIDE,
    bounds_mm,
    component_diagnostics,
    placement_colours,
    save_contact_map,
    save_inspection_sheet,
)

BASELINE_VERSION = "geometry-first-v8.4"
VERSION = "geometry-first-v8.5"


def _mechanical_fields(result: MechanicalResult) -> dict[str, Any]:
    return {f.name: getattr(result, f.name) for f in fields(result) if f.name != "occupancy"}


def _load_baseline(
    path: Path,
    source: SourceGeometry,
    volume: SourceVolume,
    digest: str,
    cap: int,
    roi_cells: list[int],
) -> tuple[AssemblyIndex, MechanicalResult]:
    prefix = "diagnostic-"
    saved = _record(path / f"{prefix}source-color-canonical-lego-model.json")
    mono = _record(path / f"{prefix}canonical-lego-model.json")
    source_record = _record(path / "source-metadata.json")
    state = _record(path / "run-state.json")
    status = state["status"]
    if (
        status != "incomplete"
        or state["roiCells"] != roi_cells
        or source_record["sourceSha256"] != digest
        or state["sourceSha256"] != digest
        or any(source_record.get(key) != value for key, value in source.metadata.items())
    ):
        raise ValueError("Saved V8.4 source, transform, ROI or status differs from the replay.")
    with np.load(path / "geometry-classes.npz", allow_pickle=False) as classes:
        for key, mask in (
            ("classes", volume.classes),
            ("target", volume.target),
            ("protected", ~volume.target),
            ("observed_surface", volume.observed_surface),
        ):
            if not np.array_equal(classes[key], mask):
                raise ValueError(f"Saved V8.4 {key} does not match the rebuilt source volume.")

    parts = eligible_parts(expanded=True)
    placements = []
    for row in saved["placements"]:
        pose, angle = row["position"], row["orientationDegrees"]
        x, y, z = (pose[key] for key in "xyz")
        if any(type(value) is not int for value in (x, y, z, angle)):
            raise ValueError("Saved V8.4 pose must use integer studs, plates and degrees.")
        placements.append(
            apply_colour(
                core.BrickPlacement(parts[row["partId"]], core.GridPosition(x, y, z), angle),
                REFINEMENT_COLORS_BY_KEY[row["color"]],
            )
        )
    if len(placements) > cap or not placements:
        raise ValueError("Saved V8.4 placements violate the requested part cap or are empty.")
    original = tuple(placements)
    index = AssemblyIndex.build(original, volume.target, expanded=True)
    mechanical, _ = validate_final(index, components(index.links), cap)
    historical_mechanics = _record(path / "mechanical-validation.json")
    if any(historical_mechanics.get(k) != v for k, v in _mechanical_fields(mechanical).items()):
        raise ValueError(
            "Saved V8.4 mechanical metrics differ from the independently rebuilt graph."
        )
    with np.load(path / "assembly-occupancy.npz", allow_pickle=False) as occupancy:
        for key, mask in (
            ("occupied", mechanical.occupancy),
            ("missing", volume.target & ~mechanical.occupancy),
            ("ground_contact", mechanical.occupancy[:, :, 0]),
        ):
            if not np.array_equal(occupancy[key], mask):
                raise ValueError(f"Saved V8.4 {key} does not match the rebuilt placement geometry.")
    for record, parts_in_model in (
        (saved, original),
        (mono, tuple(apply_colour(p, COLORS_BY_KEY[DEFAULT_COLOR]) for p in original)),
    ):
        rebuilt, _, _ = model_export(
            source,
            digest,
            parts_in_model,
            mechanical,
            cap,
            record["metadata"]["candidateCount"],
            status,
            refined=True,
            reconstruction=True,
        )
        if record != rebuilt:
            raise ValueError(f"Saved {BASELINE_VERSION} canonical JSON differs from the rebuild.")
    return index, mechanical


def run_foundation(
    args: argparse.Namespace,
    state: dict[str, Any],
    source: SourceGeometry,
    volume: SourceVolume,
    *,
    begin: Callable[[str], None],
    write_json: WriteJson,
) -> tuple[str, str | None]:
    output: Path = args.output_dir
    baseline: Path = args.reuse_baseline
    digest, cap = str(state["sourceSha256"]), int(state["maxParts"])
    if args.roi is None:
        raise ValueError("V8.5 requires the saved V8.4 region of interest via --roi.")
    roi = np.asarray(args.roi).reshape(2, 3)
    source_bounds = np.asarray(((0, 0, 0), np.asarray(volume.target.shape) * CELL_MM))
    roi_mm = roi * CELL_MM
    state["foundationLimits"] = {
        "maxPaddedHorizontalStuds": MAX_FOUNDATION_CELLS,
        "maxOperations": min(MAX_FOUNDATION_OPERATIONS, int(state["maxOperations"])),
        "maxAttemptCount": 1,
    }
    begin("V8.4 saved assembly verification")
    index, prior = _load_baseline(baseline, source, volume, digest, cap, args.roi)
    subject = tuple(index.placements.values())
    reports, group_colours, receivers = component_diagnostics(index, source, volume)
    write_json(
        output / "original-components.json",
        {
            "componentCount": len(reports),
            "groundPlacementCount": len(receivers),
            "planeReceivers": sum(z == 0 for row in receivers.values() for _, _, z in row),
            "groundSheet": _record(baseline / "ground-diagnostics.json"),
            "componentIdBasis": "Smallest zero-based V8.4 canonical placement index.",
            "sourceOverlapPolicy": (
                "Nominal cell centres and stud cells intersecting the projected source slab."
            ),
            "groundPathPolicy": "Follow original placement parent indices to a null ground root.",
            "components": reports,
        },
    )
    missing = _visible_recovery(volume, prior.occupancy, prior.occupancy, roi)
    write_json(output / "missing-visible-surface.json", missing)
    historical_missing = _record(baseline / "missing-visible-surface.json")
    for region in ("full", "roi"):
        for key in ("missingTargetAfter", "missingObservedAfter"):
            if cast(dict[str, Any], missing[region])[key] != historical_missing[region][key]:
                raise ValueError(f"Saved V8.4 missing-cell counts differ at {region}.{key}.")

    historical_shape = _record(baseline / "shape-aware-fidelity.json")
    historical_distance = _record(baseline / "visible-surface-distances.json")
    begin("verify fixed-frame V8.4 subject fidelity")
    full = capture(source, subject, source_bounds)
    head = capture(source, subject, roi_mm, clip=True)
    diagonal = float(np.linalg.norm(np.ptp(source.vertices_mm, axis=0)))
    subject_fidelity: dict[str, Any] = {}
    for name, evidence in (("full", full), ("roi", head)):
        depth = _shape_metrics(evidence)
        for view, result in depth.items():
            if not np.isclose(
                result["combinedLossSum"],
                historical_shape[name]["finalDepth"][view]["combinedLossSum"],
                atol=0.01,
                rtol=0,
            ):
                raise ValueError(f"Saved V8.4 depth loss differs at {name}.{view}.")
        metrics = {
            "depthByView": depth,
            "combinedDepthLossMmRays": sum(row["combinedLossSum"] for row in depth.values()),
            "colour": evaluate_colours(subject, evidence),
            "historicalColourOnSharedV83Rays": historical_shape[name]["colourOnSameCompatibleRays"][
                "final"
            ],
            "visibleSurfaceDistance": _surface_distances(evidence, evidence, diagonal)["final"],
        }
        subject_fidelity[name] = {"original": metrics, "finalSubject": metrics}
    write_json(
        output / "baseline-verification.json",
        {
            "sourceSha256": digest,
            "grid": asdict(source.grid),
            "sourceMetadata": source.metadata,
            "orientedSourceMinimum": state["orientedSourceMinimum"],
            "parts": len(subject),
            "partCap": cap,
            "canonicalPosesColoursMasksAndStoredOccupancyMatch": True,
            "fixedFrameDepthMatches": True,
            **_mechanical_fields(prior),
        },
    )

    begin("bounded foundation construction and independent mixed validation")
    failure = None
    exhausted = False
    foundation = None
    final, mechanics = subject, prior
    checks: dict[str, object] = {}
    try:
        candidate = build_foundation(
            index, cap, max_operations=state["foundationLimits"]["maxOperations"]
        )
        final, mechanics, checks = validate_foundation(index, candidate, cap)
        foundation = candidate
    except ResourceExhausted as error:
        failure, exhausted = str(error), True
    except ValueError as error:
        failure = str(error)

    added = foundation.placements if foundation else ()
    offset = FOUNDATION_HEIGHT if foundation else 0
    sx, sy, sz = volume.target.shape
    actual_subject_occupancy = mechanics.occupancy[:sx, :sy, offset : offset + sz]
    subject_equal = tuple(lift(p, -offset) for p in final[: len(subject)]) == subject
    if not subject_equal or not np.array_equal(prior.occupancy, actual_subject_occupancy):
        raise ValueError(
            "V8.5 did not reproduce the full original subject after removing translation."
        )
    outcome = completion(volume.target, actual_subject_occupancy, mechanics)
    status = "resource_exhausted" if exhausted else str(outcome["status"])
    reasons = list(cast(list[str], outcome["remainingRequirements"]))
    if failure:
        reasons.append(failure)
    remaining = "; ".join(reasons) if reasons else None
    coordinates = {
        "gridCellMm": CELL_MM,
        "sourceUpAxis": source.metadata["upAxis"],
        "mmPerSourceUnit": source.metadata["mmPerSourceUnit"],
        "orientedSourceMinimum": state["orientedSourceMinimum"],
        "sourceTransform": (
            "Apply the V8 axis mapping, subtract the oriented minimum, and scale to mm."
        ),
        "subjectToCanonicalTranslationStudsPlates": [0, 0, offset],
        "subjectToCanonicalTranslationMm": [0, 0, offset * CELL_MM[2]],
        "originalSculptureBoundsMm": bounds_mm(subject).tolist(),
        "foundationBoundsMmInSubjectFrame": bounds_mm(
            tuple(lift(p, -offset) for p in added)
        ).tolist()
        if added
        else None,
        "assemblyBoundsMmInCanonicalFrame": bounds_mm(final).tolist(),
        "foundationThicknessPlates": offset,
    }
    state.update(
        partCount=len(final),
        foundationParts=len(added),
        partCap=cap,
        coverage=outcome["targetCoverage"],
        mechanicallyConnectedApproximation=outcome["mechanicallyConnectedApproximation"],
        remainingRequirements=reasons,
    )
    write_json(
        output / "mechanical-validation.json",
        {
            "original": _mechanical_fields(prior),
            "final": _mechanical_fields(mechanics),
            **checks,
            **outcome,
            "remainingRequirements": reasons,
            "stability": "unevaluated",
            "clutchStrength": "unevaluated",
            "tippingResistance": "unevaluated",
            "humanAssemblyFeasibility": "unevaluated",
        },
    )
    permission = foundation.permission if foundation else np.zeros((sx, sy, 0), dtype=bool)
    np.savez_compressed(
        output / "assembly-occupancy.npz",
        occupied=mechanics.occupancy,
        subject_occupied=actual_subject_occupancy,
        foundation_permission=permission,
        missing=volume.target & ~actual_subject_occupancy,
    )
    contacts = foundation.contacts if foundation else {}
    write_json(
        output / "foundation-inventory.json",
        {
            **coordinates,
            "partCounts": dict(Counter(p.brick_type.part_id for p in added)),
            "partsAdded": len(added),
            "subjectPartsRemoved": 0,
            "totalParts": len(final),
            "operations": foundation.operations if foundation else None,
            "selectedPlaneReceiversByOriginalPlacement": contacts,
            "intentionalFoundationCellsOutsideSource": int(np.count_nonzero(permission)),
            "foundationPermission": "Separate under-plane layers in assembly-occupancy.npz.",
            "constructionFailure": failure,
        },
    )
    write_json(
        output / "local-repair.json",
        {
            "performed": False,
            "reason": "All original ground placements mated to the foundation."
            if added
            else failure,
            "changedOriginalPlacements": 0,
            "originalHeadPosesIdsAndColoursPreserved": subject_equal,
            "specializedPartCounts": dict(
                Counter(
                    p.brick_type.part_id for p in subject if p.brick_type.shape != "rectangular"
                )
            ),
        },
    )
    write_json(
        output / "subject-only-fidelity.json",
        {
            **subject_fidelity,
            **outcome,
            "exactRelativePositionOrientationPartAndColourEquality": subject_equal,
            "visibleSurfaceDistanceHistorical": historical_distance,
            "sourceAndCameraPolicy": (
                "Original source frame and identical V8.4 fixed cameras. "
                "Both stages reuse the measured frames because their poses and colours match."
            ),
        },
    )

    begin("canonical and LDraw exports")
    for prefix, export_parts in (
        ("", final),
        ("monochromatic-", tuple(apply_colour(p, COLORS_BY_KEY[DEFAULT_COLOR]) for p in final)),
    ):
        canonical, bom, ldraw = model_export(
            source,
            digest,
            export_parts,
            mechanics,
            cap,
            foundation.operations if foundation else 0,
            status,
            refined=True,
            reconstruction=True,
        )
        metadata = cast(dict[str, Any], canonical["metadata"])
        metadata.update(
            algorithmVersion=VERSION,
            foundationCoordinates=coordinates,
            mechanicallyConnectedApproximation=outcome["mechanicallyConnectedApproximation"],
        )
        write_json(output / f"{prefix}canonical-lego-model.json", canonical)
        write_json(output / f"{prefix}parts-list.json", bom)
        (output / f"{prefix}model.ldr").write_text(
            ldraw.replace("Geometry-first V8 (", "Geometry-first V8.5 (", 1), encoding="utf-8"
        )

    begin("separate full-assembly fidelity in fixed source frame")
    in_source_frame = tuple(lift(part, -offset) for part in final)
    assembled = (
        capture(source, in_source_frame, source_bounds, reference=full.views) if added else full
    )
    depth = _shape_metrics(assembled)
    write_json(
        output / "full-assembly-fidelity.json",
        {
            "originalSubject": subject_fidelity["full"]["original"],
            "finalSubjectPlusFoundation": {
                "depthByView": depth,
                "combinedDepthLossMmRays": sum(row["combinedLossSum"] for row in depth.values()),
                "colour": evaluate_colours(in_source_frame, assembled),
                "visibleSurfaceDistances": _surface_distances(full, assembled, diagonal),
            },
            "intentionalOutsideSourceBodyCells": int(permission.sum()),
            "measurementFrame": (
                "The same fixed full-subject source and cameras. The foundation is below "
                "the source origin and included only in the full-assembly result."
            ),
        },
    )

    begin("exported-placement inspection views and GLB")
    visual = assembly_surface(
        final, mechanics.occupancy, int(state["maxPreviewTriangles"]), refined=True
    )
    _save_visual_glb(output, visual, final, status)
    subject_faces = visual.part_indices < len(subject)
    subject_visual = replace(
        visual,
        triangles=visual.triangles[subject_faces] - (0, 0, offset * CELL_MM[2]),
        part_indices=visual.part_indices[subject_faces],
    )
    subject_colours, final_colours = placement_colours(subject), placement_colours(final)
    save_contact_map(output, index, group_colours, receivers, contacts)
    views = {name: VISUAL_VIEWS[name] for name in ("perspective", "front", "side")}
    save_inspection_sheet(
        output / "original-components.png",
        [("V8.4 connector components", subject_visual, group_colours)],
        source_bounds,
        views,
    )
    aligned = replace(visual, triangles=visual.triangles - (0, 0, offset * CELL_MM[2]))
    visual_bounds = np.array(((0, 0, -offset * CELL_MM[2]), source_bounds[1]))
    save_inspection_sheet(
        output / "sculpture-before-after.png",
        [
            ("V8.4 subject", subject_visual, subject_colours),
            ("V8.5 assembly", aligned, final_colours),
        ],
        visual_bounds,
        views,
    )
    save_inspection_sheet(
        output / "head-before-after.png",
        [
            ("V8.4 head", subject_visual, subject_colours),
            ("V8.5 subject head", subject_visual, subject_colours),
        ],
        roi_mm,
        views,
        clip=True,
    )
    if added:
        base_visual = replace(
            visual,
            triangles=visual.triangles[~subject_faces],
            part_indices=visual.part_indices[~subject_faces],
        )
        save_inspection_sheet(
            output / "foundation-views.png",
            [("V8.5 foundation", base_visual, final_colours)],
            bounds_mm(added),
            {"perspective": views["perspective"], "underside": UNDERSIDE, "side": views["side"]},
        )
    write_json(
        output / "artifact-manifest.json",
        {
            "files": sorted(
                {p.name for p in output.iterdir() if p.is_file()} | {"artifact-manifest.json"}
            ),
            "visualRepresentations": dict(Counter(visual.representations)),
            "nominalBodyBoundsExcludeConnectorProtrusions": True,
        },
    )
    return status, remaining
