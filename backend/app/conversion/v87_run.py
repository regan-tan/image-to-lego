"""Supervised offline V8.7 refinement of a verified V8.6 checkpoint."""

import argparse
from collections import Counter
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path
from time import monotonic
from typing import Any, cast

import numpy as np

from app.conversion import core
from app.conversion.geometry_first_v8 import CELL_MM, SourceGeometry, SourceVolume
from app.conversion.v8_inspection import AssemblySurface, _save_visual_glb, assembly_surface
from app.conversion.v8_outputs import model_export, voxel_surface
from app.conversion.v83_mechanics import AssemblyIndex, eligible_parts
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY
from app.conversion.v83_run import WriteJson, _record
from app.conversion.v83_surface import (
    SurfaceEvidence,
    apply_colour,
    capture,
    choose,
    evaluate_colours,
)
from app.conversion.v84_reconstruction import _ray_points, pose_record
from app.conversion.v85_foundation import (
    FOUNDATION_HEIGHT,
    Foundation,
    completion,
    lift,
    validate_foundation,
)
from app.conversion.v85_inspection import placement_colours, save_inspection_sheet
from app.conversion.v86_inspection import VIEWS, fidelity, select_faces
from app.conversion.v86_run import _coverage, _grid_bounds
from app.conversion.v86_shell import ShellPlan
from app.conversion.v87_boundary import SAMPLE_OFFSETS, boundary_evidence
from app.conversion.v87_inspection import (
    boundary_map,
    comparison,
    error_sheet,
    missing_map,
    patch_sheet,
)
from app.conversion.v87_refinement import RepairMasks, refine, seed_order

VERSION = "geometry-first-v8.7"
REFINEMENT_SECONDS = 72.0
MAX_BOUNDARY_OPERATIONS = 64_000_000
LOW_ORIENTATION_AGREEMENT = 0.8


def _saved_placements(saved: dict[str, Any]) -> tuple[core.BrickPlacement, ...]:
    parts = eligible_parts(expanded=True)
    return tuple(
        apply_colour(
            core.BrickPlacement(
                parts[row["partId"]],
                core.GridPosition(**row["position"]),
                row["orientationDegrees"],
            ),
            REFINEMENT_COLORS_BY_KEY[row["color"]],
        )
        for row in saved["placements"]
    )


def _metric_summary(metrics: dict[str, Any]) -> dict[str, float]:
    rays = list(metrics["sourceToLego"].values())
    return {
        "normalizedDepthPercent": 100 * metrics["comparableCombinedLossFractionOfWidthPerUnionRay"],
        "frozenDepthLossMmRays": metrics["combinedDepthLossMmRays"],
        "silhouetteIoU": float(np.mean([r["silhouetteIoU"] for r in rays])),
        "sharedDepthMeanMm": float(
            np.average(
                [r["meanAbsoluteMm"] for r in rays], weights=[r["comparedPixels"] for r in rays]
            )
        ),
        "visibleSymmetricP95Mm": metrics["visibleSurfaceDistance"]["symmetricP95Mm"],
        "meanCiede2000": metrics["colour"]["meanCiede2000"],
        "missingRays": sum(r["missingVisiblePixels"] for r in rays),
        "excessRays": sum(r["excessVisiblePixels"] for r in rays),
    }


def _visible_triangle_votes(evidence: SurfaceEvidence, triangle_count: int) -> np.ndarray:
    votes = np.zeros(triangle_count, dtype=np.int32)
    for view in evidence.views.values():
        votes += np.bincount(
            view.source.face[view.source.visible], minlength=triangle_count
        ).astype(np.int32)
    return votes


def _sample_colour_summary(
    subject: tuple[core.BrickPlacement, ...], evidence: SurfaceEvidence
) -> dict[str, object]:
    result: dict[str, object] = {}
    for colour in sorted({part.color for part in subject}):
        owners = np.array([part.color == colour for part in subject])
        rows = np.flatnonzero(owners[evidence.samples.owner])
        if len(rows):
            rgb = evidence.samples.rgb[rows]
            result[colour] = {
                **evaluate_colours(subject, evidence, rows),
                "meanMatchedSourceSrgb": rgb.mean(axis=0).tolist(),
                "exportedSrgb": list(REFINEMENT_COLORS_BY_KEY[colour].rgb),
            }
    return result


def run_boundary_refinement(
    args: argparse.Namespace,
    state: dict[str, Any],
    source: SourceGeometry,
    *,
    begin: Callable[[str], None],
    write_json: WriteJson,
) -> tuple[str, str | None]:
    output: Path = args.output_dir
    baseline: Path = args.reuse_baseline
    cap, max_triangles = int(state["maxParts"]), int(state["maxPreviewTriangles"])
    digest = str(state["sourceSha256"])

    begin("verify V8.6 source, masks and exported assembly")
    saved = _record(baseline / "canonical-lego-model.json")
    old_state = _record(baseline / "run-state.json")
    old_meta = _record(baseline / "source-metadata.json")
    if (
        saved["metadata"]["algorithmVersion"] != "geometry-first-v8.6"
        or {saved["metadata"]["sourceSha256"], old_state["sourceSha256"], old_meta["sourceSha256"]}
        != {digest}
        or old_state["grid"] != asdict(source.grid)
        or old_state["maxParts"] != cap
        or source.metadata["upAxis"] != old_meta["upAxis"]
        or not np.allclose(
            cast(list[float], source.metadata["verticesMmExtents"]), old_meta["verticesMmExtents"]
        )
        or saved["metadata"]["subjectToCanonicalTranslationStudsPlates"]
        != [0, 0, FOUNDATION_HEIGHT]
    ):
        raise ValueError("Source, physical frame or part cap does not match the V8.6 baseline.")
    roi = np.asarray(old_state["roiMm"], dtype=float)
    with np.load(baseline / "shell-plan.npz", allow_pickle=False) as data:
        solid, observed, protected = (
            data["solid"],
            data["observed_surface"],
            data["source_protected"],
        )
        plan = ShellPlan(
            data["shell"],
            data["reinforcement"],
            data["intentional_hollow"],
            data["unreachable_shell"],
            tuple(old_state["shellErosionRadiiCells"]),
        )
    with np.load(baseline / "geometry-classes.npz", allow_pickle=False) as data:
        classes = data["classes"]
        if any(
            not np.array_equal(data[key], expected)
            for key, expected in (
                ("target", solid),
                ("observed_surface", observed),
                ("protected", protected),
            )
        ):
            raise ValueError("Saved V8.6 classification and shell plan disagree.")
    if not np.array_equal(protected, ~solid) or not np.all(
        plan.shell.astype(np.int8) + plan.reinforcement + plan.hollow == solid
    ):
        raise ValueError("Saved V8.6 shell masks do not partition the original target.")
    with np.load(baseline / "assembly-occupancy.npz", allow_pickle=False) as data:
        baseline_subject, baseline_combined = data["subject_occupied"], data["occupied"]
        permission = data["foundation_permission"]
    old_final = _saved_placements(saved)
    split = old_state["subjectParts"]
    old_subject = tuple(lift(p, -FOUNDATION_HEIGHT) for p in old_final[:split])
    base = Foundation(old_final[split:], permission, {}, 0)
    index = AssemblyIndex.build(old_subject, plan.shell | plan.reinforcement, expanded=True)
    _, old_mechanics, old_foundation_checks = validate_foundation(index, base, cap)
    old_check = _record(baseline / "mechanical-validation.json")
    if (
        len(old_final) != old_state["partCount"]
        or len(base.placements) != old_state["foundationParts"]
        or old_mechanics.connection_edges != old_check["connection_edges"]
        or old_mechanics.components != old_check["components"]
        or not np.array_equal(old_mechanics.occupancy, baseline_combined)
        or not np.array_equal(old_mechanics.occupancy[:, :, FOUNDATION_HEIGHT:], baseline_subject)
    ):
        raise ValueError("Rebuilt V8.6 assembly disagrees with its saved placements or mechanics.")
    original_coverage = _coverage(
        SourceVolume(classes, solid, observed, 0, 0), plan, baseline_subject, roi
    )
    if original_coverage != _record(baseline / "shell-coverage.json"):
        raise ValueError("Rebuilt V8.6 shell counts disagree with saved coverage.")
    state.update(
        roiMm=roi.tolist(),
        requestedShellThicknessMm=old_state["requestedShellThicknessMm"],
        foundationParts=len(base.placements),
        baselineParts=len(old_final),
        baselineVerified=True,
        experimentalBoundaryPermission=False,
    )
    bounds = _grid_bounds(solid.shape)
    begin("reproduce frozen V8.6 fidelity at saved cameras")
    discrete = voxel_surface(solid, max_triangles)
    full = capture(source, old_subject, bounds)
    head = capture(source, old_subject, roi, clip=True)
    old_metrics = {
        "full": fidelity(source, old_subject, full, discrete),
        "head": fidelity(source, old_subject, head, discrete),
    }
    recorded = _record(baseline / "fidelity-metrics.json")["v86"]
    for region, metrics in old_metrics.items():
        calculated = _metric_summary(metrics)
        for key, value in _metric_summary(recorded[region]).items():
            if not np.isclose(calculated[key], value, atol=1e-7, rtol=1e-7):
                raise ValueError(f"Recomputed V8.6 {region} {key} differs from its saved value.")
    write_json(
        output / "baseline-verification.json",
        {
            "sourceSha256": digest,
            "partCount": len(old_final),
            "foundationParts": len(base.placements),
            "mechanicalValidation": old_check,
            "shellCoverage": original_coverage,
            "geometryDiagnostics": _record(baseline / "geometry-diagnostics.json"),
            "missingShellWithoutOccupiedCellBelow": int(
                (
                    plan.shell[:, :, 1:]
                    & ~baseline_subject[:, :, 1:]
                    & ~baseline_subject[:, :, :-1]
                ).sum()
            ),
            "partIds": dict(Counter(p.brick_type.part_id for p in old_final)),
            "orientations": dict(Counter(p.orientation_degrees for p in old_final)),
            "localReconstruction": _record(baseline / "refinement.json")["localReconstruction"],
            "fidelity": {key: _metric_summary(value) for key, value in old_metrics.items()},
        },
    )

    begin("index continuous boundary and visibility evidence")
    triangles = source.vertices_mm[source.faces]
    try:
        boundary = boundary_evidence(
            triangles,
            observed | (plan.shell & ~baseline_subject),
            watertight=source.watertight,
            max_operations=MAX_BOUNDARY_OPERATIONS,
        )
    except core.ConversionError as error:
        # The previous assembly was fully checked before starting the sparse pass.
        state["retainedAssembly"] = "validated V8.6 input"
        return "resource_exhausted", str(error)
    cells = boundary.cells
    keys = tuple(cells.T)
    votes = _visible_triangle_votes(full, len(triangles)) + _visible_triangle_votes(
        head, len(triangles)
    )
    face_visible = np.where(boundary.face_ids >= 0, votes[boundary.face_ids], 0)
    crossing = boundary.intersecting_triangles > 0
    excluded = observed[keys] & protected[keys]
    evidence_class = np.zeros(len(cells), dtype=np.uint8)
    evidence_class[~crossing & (boundary.face_ids >= 0).any(axis=1)] = 1
    evidence_class[crossing & (face_visible.max(axis=1) == 0)] = 2
    evidence_class[crossing & (face_visible.max(axis=1) > 0)] = 3
    evidence_class[crossing & (boundary.orientation_consistency < LOW_ORIENTATION_AGREEMENT)] = 4
    roi_lo = np.floor(roi[0] / CELL_MM + 1e-8)
    roi_hi = np.ceil(roi[1] / CELL_MM - 1e-8)
    in_head = ((cells >= roi_lo) & (cells < roi_hi)).all(axis=1)
    labels = {
        "no evidence": 0,
        "nearby only": 1,
        "crossing without sampled visibility": 2,
        "visible coherent crossing": 3,
        "orientation disagreement": 4,
    }
    metadata = {
        "sampleOffsetsWithinCell": SAMPLE_OFFSETS.tolist(),
        "neighborhoodRadiusCells": 1,
        "operations": boundary.operations,
        "operationLimit": MAX_BOUNDARY_OPERATIONS,
        "topologyClosed": boundary.topology_closed,
        "classificationConfidenceKeys": labels,
        "orientationAgreementThreshold": LOW_ORIENTATION_AGREEMENT,
        "insideOutsideAtSamples": "unknown; unsigned local query",
        "fractionalOccupancy": "not computed",
        "excludedHistoricalObservedCells": int(excluded.sum()),
        "excludedHeadHistoricalObservedCells": int((excluded & in_head).sum()),
        "excludedByEvidence": {
            region: {
                label: int((mask & (evidence_class == value)).sum())
                for label, value in labels.items()
            }
            for region, mask in (("full", excluded), ("head", excluded & in_head))
        },
        "trueCrossingsMissedByHistoricalObservedMask": int((crossing & ~observed[keys]).sum()),
        "excludedCellsWithPermissionGranted": 0,
        "protectedOpenings": (
            "No independently labeled opening mask was saved. All historical protected cells "
            "remain forbidden, including openings. Open topology does not establish intent."
        ),
        "sourceSheets": (
            "Orientation disagreement or weak visibility flags uncertainty. Neither identifies "
            "an artifact or proves which side is interior."
        ),
    }
    write_json(output / "boundary-evidence.json", metadata)
    np.savez_compressed(
        output / "boundary-evidence.npz",
        cells=cells,
        triangle_intersections=boundary.intersecting_triangles,
        face_ids=boundary.face_ids,
        closest_mm=boundary.closest_mm,
        distance_mm=boundary.distance_mm,
        normals=boundary.normals,
        orientation_consistency=boundary.orientation_consistency,
        matched_triangle_visible_rays=face_visible,
        evidence_class=evidence_class,
        inside_outside_unknown=np.ones(len(cells), dtype=bool),
        historically_excluded=excluded,
    )
    np.savez_compressed(
        output / "material-classes.npz",
        source_protected=protected,
        source_observed=observed,
        triangle_crossing_cells=cells[crossing],
        uncertain_boundary_cells=cells,
        permitted_material=solid,
        shell=plan.shell,
        reinforcement=plan.reinforcement,
        intentional_hollow=plan.hollow,
        foundation_permission=permission,
    )
    excluded_colours = np.asarray(
        ((150, 150, 150), (229, 160, 50), (31, 143, 170), (53, 124, 75), (151, 64, 165))
    )
    order = np.flatnonzero(excluded)
    order = order[np.argsort(evidence_class[order], kind="stable")]
    boundary_map(
        output / "excluded-observed-boundary.png",
        cells[order],
        excluded_colours[evidence_class[order]],
        solid.shape,
        "Excluded | gray: no hit | amber: nearby | blue: weak visibility"
        " | green: visible | purple: mixed normals",
    )

    begin("plan strict exterior support and adaptive geometry")
    # Structural stock can use a narrowly budgeted subset of the existing cavity.
    # The historical exterior remains a hard limit.
    index.allowed = solid
    lookup = {tuple(c): i for i, c in enumerate(cells.tolist())}

    def samples(cell: tuple[int, ...]) -> tuple[np.ndarray, np.ndarray]:
        row = lookup.get(cell)
        if row is None:
            # Excess seeds can be just inside the measured boundary band.
            return np.empty((0, 3)), np.empty((0, 3))
        keep = boundary.face_ids[row] >= 0
        return boundary.closest_mm[row, keep], boundary.normals[row, keep]

    masks = RepairMasks(plan.shell, plan.reinforcement, plan.hollow, observed, baseline_subject)
    frames = (full.views, head.views)
    report = refine(
        index,
        masks,
        seed_order(index, masks, full, head),
        frames,
        samples,
        cap - len(base.placements),
        monotonic() + min(REFINEMENT_SECONDS, args.max_stage_seconds * 0.7),
        lambda accepted: write_json(
            output / "patch-checkpoint.json", {"locallyValidated": accepted}
        ),
    )
    write_json(output / "refinement.json", report)

    begin("validate candidate and compare fixed fidelity")
    attempted = tuple(index.placements.values())
    rejection: str | None
    try:
        # Rebuild with fresh lineage after all local edits, independently of the trial graph.
        candidate_index = AssemblyIndex.build(attempted, solid, expanded=True)
        candidate_final, mechanics, foundation_checks = validate_foundation(
            candidate_index, base, cap
        )
        if foundation_checks["interfaceEdges"] != old_foundation_checks["interfaceEdges"]:
            raise ValueError("The foundation interface changed.")
    except (ValueError, core.ConversionError) as error:
        rejection = f"candidate whole-assembly check: {error}"
        candidate_final, mechanics, foundation_checks = (
            old_final,
            old_mechanics,
            old_foundation_checks,
        )
        attempted = old_subject
    else:
        rejection = None

    new_full = capture(source, attempted, bounds, reference=full.views)
    new_head = capture(source, attempted, roi, clip=True, reference=head.views)
    old_poses = set(old_subject)
    # Preserve all unchanged colours. Choose new colours on compatible first-visible
    # source rays only, with the V8 verified palette and normal/distance gates.
    rows = new_full.samples.for_parts(len(attempted))
    subject = tuple(
        apply_colour(p, choose(p, rows[i], new_full.samples).color)
        if p not in old_poses and len(rows[i])
        else p
        for i, p in enumerate(attempted)
    )
    candidate_metrics = {
        "full": fidelity(source, subject, new_full, discrete),
        "head": fidelity(source, subject, new_head, discrete),
    }
    old_summary = {region: _metric_summary(m) for region, m in old_metrics.items()}
    candidate_summary = {region: _metric_summary(m) for region, m in candidate_metrics.items()}
    if not rejection and (
        candidate_summary["head"]["normalizedDepthPercent"]
        >= old_summary["head"]["normalizedDepthPercent"]
        or candidate_summary["full"]["normalizedDepthPercent"]
        > old_summary["full"]["normalizedDepthPercent"]
        or any(
            candidate_summary[region]["frozenDepthLossMmRays"]
            > old_summary[region]["frozenDepthLossMmRays"]
            or candidate_summary[region]["missingRays"] > old_summary[region]["missingRays"]
            for region in old_summary
        )
    ):
        rejection = (
            "strict candidate failed fixed head improvement and full/frozen depth "
            "or missing-ray gates"
        )
    if rejection:
        subject, final, mechanics = old_subject, old_final, old_mechanics
        new_full, new_head = full, head
        foundation_checks = old_foundation_checks
        final_metrics = old_metrics
    else:
        # Colours are already independently verified by the existing palette.
        final = (
            *(
                apply_colour(p, REFINEMENT_COLORS_BY_KEY[s.color])
                for p, s in zip(candidate_final[: len(subject)], subject, strict=True)
            ),
            *base.placements,
        )
        final_metrics = candidate_metrics
    occupied = mechanics.occupancy[:, :, FOUNDATION_HEIGHT:]
    historical = completion(solid, occupied, mechanics)
    coverage = _coverage(SourceVolume(classes, solid, observed, 0, 0), plan, occupied, roi)
    hollow_status = (
        "complete"
        if not (
            coverage["full"]["shell"]["missing"] or coverage["full"]["reinforcement"]["missing"]
        )
        else "incomplete"
    )
    state.update(
        selectedAssembly="baseline" if rejection else "strict candidate",
        selectionRejection=rejection,
        hollowAcceptance=hollow_status,
        partCount=len(final),
        subjectParts=len(subject),
        boundaryOperations=boundary.operations,
        refinementOptions=report["generatedOptions"],
        refinementRayTrials=report["rayTrials"],
        refinementStopReason=report["stopReason"],
    )

    begin("checkpoint selected canonical assembly and diagnostics")
    status = str(historical["status"])
    canonical, inventory, ldraw = model_export(
        source,
        digest,
        final,
        mechanics,
        cap,
        int(str(report["generatedOptions"])),
        status,
        refined=True,
    )
    cast(dict[str, object], canonical["metadata"]).update(
        algorithmVersion=VERSION,
        foundationCoordinates={"foundationThicknessPlates": FOUNDATION_HEIGHT},
        subjectToCanonicalTranslationStudsPlates=[0, 0, FOUNDATION_HEIGHT],
        constructionMode="hollow-reinforced",
        hollowAcceptance=hollow_status,
        boundaryPolicy="historical source protection",
    )
    write_json(output / "canonical-lego-model.json", canonical)
    write_json(output / "parts-list.json", inventory)
    (output / "model.ldr").write_text(
        ldraw.replace("Geometry-first V8 (", "Geometry-first V8.7 (", 1), encoding="utf-8"
    )
    mechanical = {k: v for k, v in asdict(mechanics).items() if k != "occupancy"}
    write_json(
        output / "mechanical-validation.json",
        {
            **mechanical,
            **foundation_checks,
            "historicalCompletion": historical,
            "hollowAcceptance": hollow_status,
            "historicalProtectedBodyCellsFilled": int((occupied & protected).sum()),
            "experimentalBoundaryPolicy": "not enabled",
            "tippingResistance": "unevaluated",
            "clutchStrength": "unevaluated",
        },
    )
    np.savez_compressed(
        output / "assembly-occupancy.npz",
        occupied=mechanics.occupancy,
        subject_occupied=occupied,
        foundation_permission=permission,
        missing_shell=plan.shell & ~occupied,
        missing_reinforcement=plan.reinforcement & ~occupied,
        recovered_observed=observed & solid & occupied & ~baseline_subject,
    )
    write_json(output / "shell-coverage.json", coverage)
    write_json(
        output / "material-savings.json",
        {
            "originalCoverage": original_coverage,
            "selectedCoverage": coverage,
            "originalIntentionalHollowCells": int(plan.hollow.sum()),
            "retainedIntentionalHollowCells": int((plan.hollow & ~occupied).sum()),
            "consumedIntentionalHollowCells": int((plan.hollow & occupied).sum()),
            "recoveredShellCells": int((plan.shell & occupied & ~baseline_subject).sum()),
            "newMissingShellCells": int((plan.shell & ~occupied & baseline_subject).sum()),
            "recoveredObservedCells": int((observed & solid & occupied & ~baseline_subject).sum()),
            "newMissingObservedCells": int((observed & solid & ~occupied & baseline_subject).sum()),
            "subjectParts": len(subject),
            "foundationParts": len(base.placements),
            "totalParts": len(final),
            "specializedPartCounts": dict(
                Counter(
                    p.brick_type.part_id for p in subject if p.brick_type.shape != "rectangular"
                )
            ),
        },
    )
    write_json(
        output / "fidelity-metrics.json",
        {
            "v86": old_metrics,
            "strictCandidateSummary": candidate_summary,
            "v87": final_metrics,
            "summary": {
                "v86": old_summary,
                "v87": {r: _metric_summary(m) for r, m in final_metrics.items()},
            },
            "selectionRejection": rejection,
            "headColourSamplesByExportedColour": {
                "v86": _sample_colour_summary(old_subject, head),
                "v87": _sample_colour_summary(subject, new_head),
            },
        },
    )

    begin("render matched actual assemblies and spatial errors")
    _render(
        output,
        source,
        roi,
        bounds,
        old_final,
        final,
        baseline_combined,
        mechanics.occupancy,
        head,
        new_head,
        max_triangles,
        status,
        [] if rejection else cast(list[dict[str, Any]], report["accepted"]),
        observed & solid & ~baseline_subject,
        observed & solid & ~occupied,
        plan.hollow,
        write_json,
    )
    return status, (
        f"{coverage['full']['shell']['missing']} missing shell cells / "
        f"{coverage['full']['reinforcement']['missing']} missing reinforcement cells"
    )


def _render(
    output: Path,
    source: SourceGeometry,
    roi: np.ndarray,
    bounds: np.ndarray,
    old_final: tuple[core.BrickPlacement, ...],
    final: tuple[core.BrickPlacement, ...],
    old_occupied: np.ndarray,
    occupied: np.ndarray,
    head: SurfaceEvidence,
    new_head: SurfaceEvidence,
    max_triangles: int,
    status: str,
    accepted: list[dict[str, Any]],
    before_missing: np.ndarray,
    after_missing: np.ndarray,
    hollow: np.ndarray,
    write_json: WriteJson,
) -> None:
    preferred = np.pad(new_head.visible, (0, len(final) - len(new_head.visible)))
    old_preferred = np.pad(head.visible, (0, len(old_final) - len(head.visible)))
    old_visual = assembly_surface(
        old_final, old_occupied, max_triangles, refined=True, preferred=old_preferred
    )
    visual = assembly_surface(final, occupied, max_triangles, refined=True, preferred=preferred)
    _save_visual_glb(output, visual, final, status)
    colours, old_colours = placement_colours(final), placement_colours(old_final)
    subject_panels = [
        (
            label,
            select_faces(
                surface, surface.part_indices < n, elevation_mm=FOUNDATION_HEIGHT * CELL_MM[2]
            ),
            rgb,
        )
        for label, surface, n, rgb in (
            ("V8.6", old_visual, len(head.visible), old_colours),
            ("V8.7 result", visual, len(new_head.visible), colours),
        )
    ]
    comparison(output / "head-comparison.png", source, subject_panels, roi, clip=True)
    comparison(
        output / "head-monochromatic.png", source, subject_panels, roi, clip=True, monochrome=True
    )
    full_panels = [
        (
            "V8.6 incl. foundation",
            select_faces(
                old_visual,
                np.ones(len(old_visual.triangles), bool),
                elevation_mm=FOUNDATION_HEIGHT * CELL_MM[2],
            ),
            old_colours,
        ),
        (
            "V8.7 incl. foundation",
            select_faces(
                visual,
                np.ones(len(visual.triangles), bool),
                elevation_mm=FOUNDATION_HEIGHT * CELL_MM[2],
            ),
            colours,
        ),
    ]
    full_bounds = bounds.copy()
    full_bounds[0, 2] -= FOUNDATION_HEIGHT * CELL_MM[2]
    comparison(output / "full-sculpture.png", source, full_panels, full_bounds)
    crown = roi.copy()
    crown[0, 2] += (crown[1, 2] - crown[0, 2]) * 0.65
    comparison(output / "crown-closeup.png", source, subject_panels, crown, clip=True, crown=True)
    view = head.views["front"]
    shared = view.source.visible & view.assembly.visible
    ys, xs = np.nonzero(shared)
    errors = np.abs(view.source.depth[ys, xs] - view.assembly.depth[ys, xs])
    high_rows = np.argsort(errors)[-max(1, len(errors) // 40) :]
    high_point = np.median(
        _ray_points(view.source.depth, ys[high_rows], xs[high_rows], view), axis=0
    )
    local = np.array((high_point - (44, 54, 32), high_point + (44, 54, 32)))
    local[0] = np.maximum(local[0], roi[0])
    local[1] = np.minimum(local[1], roi[1])
    comparison(output / "high-error-closeup.png", source, subject_panels, local, clip=True)
    error_sheet(output / "continuous-surface-error-head.png", head.views, new_head.views)
    missing_map(output / "missing-observed-surface.png", before_missing, after_missing)
    render_patch_examples(output, subject_panels, accepted, roi)
    cut_y = int(np.argmax(hollow.sum(axis=(0, 2))))
    keep = np.array([p.position.y >= cut_y for p in final])
    save_inspection_sheet(
        output / "interior-cutaway.png",
        [(f"Parts behind Y={cut_y}", select_faces(visual, keep[visual.part_indices]), colours)],
        _grid_bounds(occupied.shape),
        VIEWS,
    )
    specialized = [i for i, p in enumerate(final) if p.brick_type.shape != "rectangular"]
    if specialized:
        pos = pose_record(final[specialized[-1]])["position"]
        focus = np.asarray(pos)
        select = np.isin(visual.part_indices, specialized)
        save_inspection_sheet(
            output / "specialized-parts.png",
            [
                ("Installed specialized parts", select_faces(visual, select), colours),
                ("Surrounding assembly", visual, colours),
            ],
            np.array((focus - (3, 3, 7), focus + (5, 5, 9))) * CELL_MM,
            VIEWS,
            clip=True,
        )
    write_json(
        output / "artifact-manifest.json",
        {
            "files": sorted(
                {p.name for p in output.iterdir() if p.is_file()} | {"artifact-manifest.json"}
            ),
            "wholeAssemblyVisualMeshes": dict(Counter(visual.representations)),
            "headVisibleVisualMeshes": dict(
                Counter(
                    mesh
                    for mesh, visible in zip(visual.representations, preferred, strict=True)
                    if visible
                )
            ),
            "baselineHeadVisibleVisualMeshes": dict(
                Counter(
                    mesh
                    for mesh, visible in zip(old_visual.representations, old_preferred, strict=True)
                    if visible
                )
            ),
            "patchExamples": dict(Counter(r["method"] for r in accepted)),
            "status": status,
        },
    )


def render_patch_examples(
    output: Path,
    subject_panels: list[tuple[str, AssemblySurface, np.ndarray]],
    accepted: list[dict[str, Any]],
    roi: np.ndarray,
) -> None:
    parts = eligible_parts(expanded=True)
    support = [r for r in accepted if r["method"] == "exterior support"]
    if support:
        strongest = max(support, key=lambda r: r["cavityCellsConsumed"])
        patch_sheet(output / "support-reconstruction.png", subject_panels, [strongest["seed"]], roi)
    # Rebonding around a recovered exterior can also replace brick stock with
    # plates. Show the accepted pose change even if contour-only trims were rejected.
    adaptive = [
        r
        for r in accepted
        if any(parts[p["partId"]].family == "brick" for p in r["removed"])
        and any(parts[p["partId"]].family == "plate" for p in r["added"])
    ]
    if adaptive:
        example = max(adaptive, key=lambda r: r["regionCappedDepthGainMmRays"][0])
        patch_sheet(output / "adaptive-replacement.png", subject_panels, [example["seed"]], roi)
