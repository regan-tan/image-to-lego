"""Offline V8.6 construction, refinement, validation and artifact export."""

import argparse
from collections import Counter
from collections.abc import Callable
from dataclasses import replace
from math import ceil
from pathlib import Path
from time import monotonic
from typing import Any, cast

import numpy as np

from app.conversion import core
from app.conversion.colors import COLORS_BY_KEY, DEFAULT_COLOR
from app.conversion.geometry_first_v8 import (
    CELL_MM,
    ResourceExhausted,
    SourceGeometry,
    SourceVolume,
    prepare_source,
)
from app.conversion.packing_v8 import pack_volume
from app.conversion.v8_inspection import (
    AssemblySurface,
    _save_visual_glb,
    _source_bounds,
    assembly_surface,
)
from app.conversion.v8_outputs import model_export, voxel_surface
from app.conversion.v83_mechanics import (
    AssemblyIndex,
    components,
    eligible_parts,
    envelope,
    validate_final,
)
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY
from app.conversion.v83_refinement import split_colours
from app.conversion.v83_run import WriteJson, _record
from app.conversion.v83_surface import SurfaceEvidence, apply_colour, capture, choose
from app.conversion.v84_reconstruction import ranked_neighborhoods, reconstruct
from app.conversion.v85_foundation import (
    FOUNDATION_HEIGHT,
    MAX_FOUNDATION_OPERATIONS,
    TILE_DEPTH,
    TILE_WIDTH,
    build_foundation,
    completion,
    validate_foundation,
)
from app.conversion.v85_inspection import bounds_mm, placement_colours, save_inspection_sheet
from app.conversion.v85_run import _mechanical_fields
from app.conversion.v86_inspection import (
    VIEWS,
    fidelity,
    save_sections,
    save_source_preview,
    select_faces,
)
from app.conversion.v86_shell import DEFAULT_SHELL_MM, ShellPlan, plan_shell

VERSION = "geometry-first-v8.6"
SPLIT_ATTEMPTS = 96
RECONSTRUCTION_ATTEMPTS = 180
REFINEMENT_SECONDS = 18.0  # per pass, within the runner's hard process and stage limits


def _grid_bounds(shape: tuple[int, ...]) -> np.ndarray:
    return np.array(((0, 0, 0), np.asarray(shape) * CELL_MM))


def _baseline(
    path: Path, source_data: bytes, digest: str
) -> tuple[SourceGeometry, tuple[core.BrickPlacement, ...], np.ndarray, np.ndarray]:
    state = _record(path / "run-state.json")
    saved = _record(path / "canonical-lego-model.json")
    if (
        state["sourceSha256"] != digest
        or saved["metadata"]["sourceSha256"] != digest
        or saved["metadata"]["algorithmVersion"] != "geometry-first-v8.5"
    ):
        raise ValueError("Comparison requires a V8.5 assembly of the identical source.")
    metadata = _record(path / "source-metadata.json")
    old_source = prepare_source(
        source_data,
        width_studs=state["grid"]["width_studs"],
        source_color=True,
        up_axis=core.Axis(metadata["upAxis"]),
    )
    parts = eligible_parts(expanded=True)
    foundation = saved["metadata"]["foundationCoordinates"]["foundationThicknessPlates"]
    subject = tuple(
        apply_colour(
            core.BrickPlacement(
                parts[row["partId"]],
                core.GridPosition(
                    row["position"]["x"], row["position"]["y"], row["position"]["z"] - foundation
                ),
                row["orientationDegrees"],
            ),
            REFINEMENT_COLORS_BY_KEY[row["color"]],
        )
        for row in saved["placements"][: state["partCount"] - state["foundationParts"]]
    )
    with np.load(path / "geometry-classes.npz", allow_pickle=False) as masks:
        solid = masks["target"]
    with np.load(path / "assembly-occupancy.npz", allow_pickle=False) as masks:
        occupancy = masks["subject_occupied"]
    index = AssemblyIndex.build(subject, solid, expanded=True)
    checked, _ = validate_final(index, components(index.links), state["maxParts"])
    if not np.array_equal(checked.occupancy, occupancy):
        raise ValueError("Saved V8.5 subject occupancy does not match its placements.")
    return old_source, subject, solid, np.asarray(state["roiCells"]).reshape(2, 3) * CELL_MM


def _colour(
    subject: tuple[core.BrickPlacement, ...], evidence: SurfaceEvidence
) -> tuple[core.BrickPlacement, ...]:
    return tuple(
        apply_colour(part, choose(part, rows, evidence.samples).color) if len(rows) else part
        for part, rows in zip(subject, evidence.samples.for_parts(len(subject)), strict=True)
    )


def _coverage(
    volume: SourceVolume, plan: ShellPlan, occupied: np.ndarray, roi: np.ndarray | None
) -> dict[str, Any]:
    report = {}
    regions: dict[str, tuple[slice, ...]] = {"full": (slice(None),) * 3}
    if roi is not None:
        lower = np.floor(roi[0] / CELL_MM + 1e-8).astype(int)
        upper = np.ceil(roi[1] / CELL_MM - 1e-8).astype(int)
        regions["head"] = tuple(slice(low, high) for low, high in zip(lower, upper, strict=True))
    for name, region in regions.items():
        actual = occupied[region]
        row: dict[str, Any] = {}
        for key, cells in (
            ("solid", volume.target),
            ("shell", plan.shell),
            ("reinforcement", plan.reinforcement),
            ("observedWithinTarget", volume.target & volume.observed_surface),
        ):
            wanted = int(cells[region].sum())
            missing = int((cells[region] & ~actual).sum())
            row[key] = {
                "cells": wanted,
                "missing": missing,
                "coverage": 1 - missing / wanted if wanted else None,
            }
        row["observedOutsideProtectedTarget"] = int(
            (volume.observed_surface & ~volume.target)[region].sum()
        )
        row["unreachableShellCellsByOneStudBridgeModel"] = int(plan.unreachable_shell[region].sum())
        report[name] = row
    return report


def run_hollow(
    args: argparse.Namespace,
    state: dict[str, Any],
    source: SourceGeometry,
    volume: SourceVolume,
    source_data: bytes,
    *,
    begin: Callable[[str], None],
    write_json: WriteJson,
) -> tuple[str, str | None]:
    output: Path = args.output_dir
    digest, cap = str(state["sourceSha256"]), int(state["maxParts"])
    max_triangles = int(state["maxPreviewTriangles"])
    thickness = DEFAULT_SHELL_MM if args.shell_thickness_mm is None else args.shell_thickness_mm
    bounds = _grid_bounds(volume.target.shape)
    roi = np.asarray(args.roi).reshape(2, 3) * CELL_MM if args.roi else None
    baseline = None
    if args.compare_baseline:
        begin("verify saved V8.5 comparison subject")
        baseline = _baseline(args.compare_baseline, source_data, digest)
        old_source, _, _, old_roi = baseline
        if old_source.metadata["upAxis"] != source.metadata["upAxis"]:
            raise ValueError("Comparison requires identical up-axis alignment.")
        roi = old_roi * (np.ptp(source.vertices_mm[:, 0]) / np.ptp(old_source.vertices_mm[:, 0]))

    begin("extract shell and plan descending reinforcement")
    plan = plan_shell(volume, thickness)
    allowed = plan.shell | plan.reinforcement
    assert volume.unanimous_interior is not None  # Always supplied by the source classifier.
    np.savez_compressed(
        output / "shell-plan.npz",
        solid=volume.target,
        shell=plan.shell,
        reinforcement=plan.reinforcement,
        intentional_hollow=plan.hollow,
        source_protected=~volume.target,
        observed_surface=volume.observed_surface,
        unanimous_interior=volume.unanimous_interior,
        unreachable_shell=plan.unreachable_shell,
    )
    width, depth, _ = volume.target.shape
    # V8.5 uses at most one tile per padded tile cell and one bond per tile.
    reserve = (
        2 * ceil(width / TILE_WIDTH) * ceil(depth / TILE_DEPTH) if args.connect_foundation else 0
    )
    # Very small caps still warrant a diagnostic subject and an exact foundation attempt.
    reserve = min(reserve, cap // 4)
    subject_cap = cap - reserve
    state.update(
        requestedShellThicknessMm=thickness,
        shellErosionRadiiCells=plan.radii_cells,
        roiMm=roi.tolist() if roi is not None else None,
        subjectPartCap=subject_cap,
        initialFoundationReserveParts=reserve,
        foundationRequested=args.connect_foundation,
        splitAttemptLimit=SPLIT_ATTEMPTS,
        reconstructionAttemptLimit=RECONSTRUCTION_ATTEMPTS,
        perRefinementPassSeconds=REFINEMENT_SECONDS,
    )
    write_json(output / "refinement.json", {"status": "pending initial assembly"})
    begin("pack shell and supports with local verified rectangles")
    packed = pack_volume(allowed, max_parts=subject_cap, max_operations=int(state["maxOperations"]))
    index = AssemblyIndex.build(packed.placements, allowed, expanded=True)
    initial, _ = validate_final(index, components(index.links), subject_cap)
    state.update(
        packingOperations=packed.operations,
        packingStopReason=packed.stop_reason,
        initialSubjectParts=len(packed.placements),
    )
    np.savez_compressed(output / "initial-occupancy.npz", occupied=initial.occupancy)
    begin("apply bounded appearance and surface refinement")
    full = capture(source, packed.placements, bounds)
    coloured = _colour(packed.placements, full) if args.source_color else packed.placements
    index = AssemblyIndex.build(coloured, allowed, expanded=True)
    head = capture(source, coloured, roi, clip=True) if roi is not None else None
    refinement: dict[str, Any] = {}
    soft_seconds = min(REFINEMENT_SECONDS, float(state["maxStageSeconds"]) / 4)
    if packed.placements and packed.stop_reason not in {"operation limit", "part cap"}:
        if args.source_color:
            split = split_colours(
                index,
                full,
                subject_cap,
                SPLIT_ATTEMPTS,
                monotonic() + soft_seconds,
                roi / CELL_MM if roi is not None else None,
            )
            refinement["colourSplits"] = split.record()
        frames = (full.views, head.views) if head else (full.views,)
        report = reconstruct(
            index,
            ranked_neighborhoods(index, volume.observed_surface, full, head),
            frames,
            subject_cap,
            RECONSTRUCTION_ATTEMPTS,
            monotonic() + soft_seconds,
            retain_material=plan.reinforcement,
        )
        refinement["localReconstruction"] = report.record()
    else:
        refinement["deferred"] = packed.stop_reason or "No subject placements."
    subject = tuple(index.placements.values())
    if subject != coloured and args.source_color:
        # Re-sample final placements with current occlusion after local edits.
        full = capture(source, subject, bounds, reference=full.views)
        subject = _colour(subject, full)
    write_json(output / "refinement.json", refinement)

    begin("validate final mixed assembly and connect foundation")
    index = AssemblyIndex.build(subject, allowed, expanded=True)
    mechanics, _ = validate_final(index, components(index.links), cap)
    subject_occupied = mechanics.occupancy
    final = subject
    added: tuple[core.BrickPlacement, ...] = ()
    foundation_error = None
    foundation_checks: dict[str, object] = {}
    foundation_exhausted = False
    permission = np.zeros((width, depth, 0), dtype=bool)
    if args.connect_foundation:
        try:
            foundation = build_foundation(
                index,
                cap,
                max_operations=min(MAX_FOUNDATION_OPERATIONS, int(state["maxOperations"])),
            )
            final, mechanics, foundation_checks = validate_foundation(index, foundation, cap)
            added, permission = foundation.placements, foundation.permission
            foundation_checks["operations"] = foundation.operations
        except (ValueError, ResourceExhausted) as error:
            foundation_error = str(error)
            foundation_exhausted = isinstance(error, ResourceExhausted)
    coverage = _coverage(volume, plan, subject_occupied, roi)
    historical = completion(volume.target, subject_occupied, mechanics)
    resource_exhausted = packed.stop_reason == "operation limit" or foundation_exhausted
    hollow_complete = bool(
        plan.hollow.any()
        and not coverage["full"]["shell"]["missing"]
        and not coverage["full"]["reinforcement"]["missing"]
        and historical["mechanicallyConnectedApproximation"]
        and not resource_exhausted
        and not foundation_error
    )
    hollow_status = "complete" if hollow_complete else "incomplete"
    status = str(historical["status"]) if hollow_complete else "incomplete"
    if resource_exhausted:
        status = "resource_exhausted"
    offset = FOUNDATION_HEIGHT if added else 0
    state.update(
        hollowAcceptance=hollow_status,
        partCount=len(final),
        foundationParts=len(added),
        subjectParts=len(subject),
        coverage=historical["targetCoverage"],
    )
    write_json(
        output / "mechanical-validation.json",
        {
            **_mechanical_fields(mechanics),
            **foundation_checks,
            "historicalCompletion": historical,
            "hollowAcceptance": hollow_status,
            "foundationFailure": foundation_error,
            "foundationAttached": bool(added),
            "resourceExhausted": resource_exhausted,
            "structuralStability": "unevaluated",
            "clutchStrength": "unevaluated",
            "tippingResistance": "unevaluated",
            "humanAssemblyFeasibility": "unevaluated",
        },
    )
    np.savez_compressed(
        output / "assembly-occupancy.npz",
        occupied=mechanics.occupancy,
        subject_occupied=subject_occupied,
        foundation_permission=permission,
        missing_shell=plan.shell & ~subject_occupied,
        missing_reinforcement=plan.reinforcement & ~subject_occupied,
    )
    write_json(output / "shell-coverage.json", coverage)
    write_json(
        output / "fractional-boundary-diagnostics.json",
        {
            "status": "deferred",
            "protectionChanged": False,
            "reason": (
                "Centre scanlines do not establish credible sub-cell inside/outside fractions, "
                "especially for open source geometry."
            ),
            "availableEvidence": "geometry-classes.npz and shell-plan.npz",
        },
    )

    begin("export canonical assemblies and material diagnostics")
    mono = COLORS_BY_KEY[DEFAULT_COLOR]
    for prefix, placements in (
        ("", final),
        ("monochromatic-", tuple(apply_colour(part, mono) for part in final)),
    ):
        canonical, inventory, ldraw = model_export(
            source, digest, placements, mechanics, cap, packed.operations, status, refined=True
        )
        cast(dict[str, object], canonical["metadata"]).update(
            algorithmVersion=VERSION,
            constructionMode="hollow-reinforced",
            subjectToCanonicalTranslationStudsPlates=[0, 0, offset],
            hollowAcceptance=hollow_status,
        )
        write_json(output / f"{prefix}canonical-lego-model.json", canonical)
        write_json(output / f"{prefix}parts-list.json", inventory)
        (output / f"{prefix}model.ldr").write_text(
            ldraw.replace("Geometry-first V8 (", "Geometry-first V8.6 (", 1), encoding="utf-8"
        )
    save_sections(output, volume.target, plan, subject_occupied)
    solid_count = int(volume.target.sum())
    hollow_count = int(plan.hollow.sum())
    occupied_count = int(subject_occupied.sum())
    inside = np.asarray([not plan.shell[envelope(p)].any() for p in subject], dtype=bool)
    final_evidence = capture(source, subject, bounds, reference=full.views)
    write_json(
        output / "material-savings.json",
        {
            "solidTargetCells": solid_count,
            "shellCells": int(plan.shell.sum()),
            "intentionalHollowCells": hollow_count,
            "reinforcementCells": int(plan.reinforcement.sum()),
            "nominalCellVolumeMm3": float(np.prod(CELL_MM)),
            "nominalSubjectOccupiedCells": occupied_count,
            "nominalFoundationCells": int(permission.sum()),
            "nominalSubjectVolumeMm3": occupied_count * float(np.prod(CELL_MM)),
            "intentionalSavingsFractionOfSolid": hollow_count / solid_count,
            "nominalUnfilledFractionOfSolidIncludingDefects": 1 - occupied_count / solid_count,
            "subjectParts": len(subject),
            "foundationParts": len(added),
            "totalParts": len(final),
            "subjectPartsTouchingShell": len(subject) - int(inside.sum()),
            "reinforcementOnlyParts": int(inside.sum()),
            "reinforcementOnlyPartsVisibleInFiveOrthographicViews": dict(
                Counter(
                    p.color
                    for p, visible in zip(subject, inside & final_evidence.visible, strict=True)
                    if visible
                )
            ),
            "specializedPartCounts": dict(
                Counter(
                    p.brick_type.part_id for p in subject if p.brick_type.shape != "rectangular"
                )
            ),
            "foundationPartCounts": dict(Counter(p.brick_type.part_id for p in added)),
            "sourceExtentsMm": np.ptp(source.vertices_mm, axis=0).tolist(),
            "subjectBodyBoundsMm": bounds_mm(subject).tolist() if subject else None,
            "foundationBodyBoundsMm": bounds_mm(added).tolist() if added else None,
            "fullBodyBoundsMm": bounds_mm(final).tolist() if final else None,
            "sourceRelativeRoiMm": roi.tolist() if roi is not None else None,
            "headSourceBounds": _source_bounds(source.vertices_mm[source.faces], roi)
            if roi is not None
            else None,
            "shellErosionMmByAxis": [
                radius * pitch for radius, pitch in zip(plan.radii_cells, CELL_MM, strict=True)
            ],
        },
    )

    begin("measure comparable source-aligned fidelity")
    discrete = voxel_surface(volume.target, max_triangles)
    metrics = {"v86": {"full": fidelity(source, subject, final_evidence, discrete)}}
    if roi is not None:
        evidence = capture(source, subject, roi, clip=True)
        metrics["v86"]["head"] = fidelity(source, subject, evidence, discrete)
    if baseline:
        old_source, old_subject, old_solid, old_roi = baseline
        old_discrete = voxel_surface(old_solid, max_triangles)
        metrics["v85"] = {
            "full": fidelity(
                old_source,
                old_subject,
                capture(old_source, old_subject, _grid_bounds(old_solid.shape)),
                old_discrete,
            ),
            "head": fidelity(
                old_source,
                old_subject,
                capture(old_source, old_subject, old_roi, clip=True),
                old_discrete,
            ),
        }
    write_json(output / "fidelity-metrics.json", metrics)

    begin("render artifact geometry and interior cutaway")
    visual = assembly_surface(final, mechanics.occupancy, max_triangles, refined=True)
    if final:
        _save_visual_glb(output, visual, final, status)
    base_mask = visual.part_indices >= len(subject)
    subject_visual = select_faces(visual, ~base_mask, elevation_mm=offset * CELL_MM[2])
    discrete_visual = AssemblySurface(discrete, np.zeros(len(discrete), dtype=int), [], np.empty(0))
    colours = placement_colours(final).reshape(-1, 3)
    gray = np.tile(mono.rgb, (len(final), 1))
    save_source_preview(output / "source-preview.png", source, bounds)
    save_inspection_sheet(
        output / "discretized-exterior.png",
        [("Discretized exterior", discrete_visual, np.array([mono.rgb]))],
        bounds,
        VIEWS,
    )
    save_inspection_sheet(
        output / "full-sculpture.png",
        [
            ("Exported colour assembly", visual, colours),
            ("Exported monochromatic assembly", visual, gray),
        ],
        _grid_bounds(mechanics.occupancy.shape),
        VIEWS,
    )
    if added:
        save_inspection_sheet(
            output / "foundation-views.png",
            [("Foundation", select_faces(visual, base_mask), colours)],
            bounds_mm(added),
            VIEWS,
        )
    if roi is not None:
        save_source_preview(output / "source-head.png", source, roi, clip=True)
        head_rows = [
            ("V8.6 head", subject_visual, colours),
            ("V8.6 monochromatic head", subject_visual, gray),
        ]
        if baseline:
            old_source, old_subject, old_solid, old_roi = baseline
            with np.load(
                args.compare_baseline / "assembly-occupancy.npz", allow_pickle=False
            ) as old_masks:
                old_visual = assembly_surface(
                    old_subject, old_masks["subject_occupied"], max_triangles, refined=True
                )
            old_visual = replace(
                old_visual, triangles=old_visual.triangles * (roi[1, 0] / old_roi[1, 0])
            )
            head_rows.insert(
                0, ("V8.5 head at matched scale", old_visual, placement_colours(old_subject))
            )
        save_inspection_sheet(output / "head-comparison.png", head_rows, roi, VIEWS, clip=True)
    # Hide whole parts in front of the densest planned hollow slice.
    cut_y = int(np.argmax(plan.hollow.sum(axis=(0, 2))))
    behind_cut = np.asarray([p.position.y >= cut_y for p in final], dtype=bool)
    cutaway = select_faces(visual, behind_cut[visual.part_indices])
    save_inspection_sheet(
        output / "interior-cutaway.png",
        [(f"Cutaway, parts hidden before Y={cut_y}", cutaway, colours)],
        _grid_bounds(mechanics.occupancy.shape),
        VIEWS,
    )
    write_json(
        output / "artifact-manifest.json",
        {
            "files": sorted(
                {p.name for p in output.iterdir() if p.is_file()} | {"artifact-manifest.json"}
            ),
            "visualRepresentations": dict(Counter(visual.representations)),
            "historicalStatus": historical["status"],
            "hollowAcceptance": hollow_status,
        },
    )
    missing_shell = coverage["full"]["shell"]["missing"]
    missing_support = coverage["full"]["reinforcement"]["missing"]
    reasons = [
        f"{missing_shell} missing shell cells",
        f"{missing_support} missing reinforcement cells",
        str(packed.stop_reason or "packing finished"),
    ]
    if foundation_error:
        reasons.append(foundation_error)
    if not hollow_count:
        reasons.append("No interior qualified for intentional hollowing.")
    return status, " / ".join(reasons) if status != "completed" else None
