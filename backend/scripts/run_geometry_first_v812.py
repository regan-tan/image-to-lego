"""Run one offline V8.12 bust experiment against the frozen V8.9 archive."""

import argparse
import subprocess
import sys
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from time import monotonic
from typing import Any

import numpy as np

from app.conversion.core import MAX_INPUT_BYTES, BrickPlacement
from app.conversion.geometry_first_v8 import (
    CELL_MM,
    ResourceExhausted,
    SourceGeometry,
    SourceVolume,
    classify_volume,
    prepare_source,
)
from app.conversion.packing_v8 import MAX_PARTS, MechanicalResult, pack_volume
from app.conversion.v8_inspection import AssemblySurface
from app.conversion.v8_outputs import model_export, voxel_surface
from app.conversion.v8_visuals import VISUAL_VIEWS
from app.conversion.v83_mechanics import AssemblyIndex, body_cells, envelope, inside_protection
from app.conversion.v83_surface import capture
from app.conversion.v84_reconstruction import Cell, ranked_neighborhoods, reconstruct
from app.conversion.v85_foundation import FOUNDATION_HEIGHT, build_foundation, validate_foundation
from app.conversion.v85_inspection import placement_colours, save_inspection_sheet
from app.conversion.v86_inspection import fidelity
from app.conversion.v86_run import _colour, _coverage
from app.conversion.v86_shell import ShellPlan
from app.conversion.v87_run import _metric_summary
from app.conversion.v88_migration import SOURCE_SHA256
from app.conversion.v88_pose import adapt_legacy
from app.conversion.v89_experiment import Study
from app.conversion.v812_planning import (
    Features,
    adaptive_shell,
    detail_budgets,
    measure_features,
    regional_counts,
)
from scripts.run_geometry_first_v88 import _canonical, _json, _write
from scripts.run_geometry_first_v810 import (
    ROOT,
    _head_vertices,
    _working_set,
    baseline,
    digest,
    load_study,
    manifest,
)
from scripts.v89_principal import _authentic_visual, _ground_interfaces

WIDTHS = (64, 80, 96)
VERSION = "geometry-first-v8.12"
GRID_LIMIT = 2_300_000
FOUNDATION_LIMIT = max(WIDTHS) ** 2
SAMPLING_LIMIT = 16_000_000
PACKING_LIMIT = 4_000_000
TRIANGLE_LIMIT = 450_000  # Discretized source metric, not the audited LDraw mesh.
PEAK_MEMORY_LIMIT = 1_500 * 1024**2
REFINEMENT_REGIONS = 6
ATTEMPTS_PER_REGION = 40
NEIGHBORHOODS_PER_REGION = 8
REFINEMENT_SECONDS = 3.0
HISTORICAL_COVERAGE_TOLERANCE = 0.01
STAGES = {"baseline": 110, "preflight": 120, "evaluate": 240}
GATE = {
    "minimumRelativeHeadDepthGain": 0.05,
    "maximumRelativeFullDepthRegression": 0.02,
    "maximumSilhouetteIoUDecrease": 0.005,
    "maximumCiede2000Increase": 0.25,
    "maximumNormalIncreaseDegrees": 1.0,
    "requiresCompleteAdaptiveCoverage": True,
    "requiresHistoricalCoverageWithinOnePercentagePoint": True,
    "requiresNominalMechanicalAndExportAudit": True,
    "requiresVisibleImprovementReview": True,
}


def check_memory() -> None:
    peak = _working_set()
    if peak is not None and peak > PEAK_MEMORY_LIMIT:
        raise ResourceExhausted(f"Stage peak working set exceeded {PEAK_MEMORY_LIMIT} bytes.")


def prepare(args: argparse.Namespace) -> tuple[SourceGeometry, SourceVolume, Features]:
    if args.source.stat().st_size > MAX_INPUT_BYTES or digest(args.source) != SOURCE_SHA256:
        raise ValueError("Source length and SHA-256 must match the frozen benchmark input.")
    source = prepare_source(
        args.source.read_bytes(),
        width_studs=args.width,
        source_color=True,
        max_grid_cells=GRID_LIMIT,
    )
    volume = classify_volume(source, SAMPLING_LIMIT)
    return source, volume, measure_features(source, volume)


def preflight(args: argparse.Namespace) -> None:
    source, volume, features = prepare(args)
    rows = []
    for layout, projected, full_backing, volume_first in (
        ("backed", False, True, True),
        ("compact", False, False, True),
        ("bridged", False, False, False),
        ("projected", True, False, True),
    ):
        plan, permission, _ = adaptive_shell(volume, features, projected_only=projected)
        demand = permission if full_backing else plan.shell | plan.reinforcement
        first_layer = np.zeros_like(demand)
        first_layer[:, :, 0] = demand[:, :, 0]
        ground = pack_volume(
            first_layer,
            permission=permission,
            volume_first=volume_first,
            max_operations=PACKING_LIMIT,
        )
        ground_index = AssemblyIndex.build(ground.placements, permission, expanded=True)
        foundation = build_foundation(
            ground_index, MAX_PARTS, max_footprint_cells=FOUNDATION_LIMIT, consolidate_bonds=True
        )
        # The provisional ground layout can differ from the full solve, so the final
        # foundation is measured again. Its worst possible reserve is two parts per tile.
        packed = pack_volume(
            demand, permission=permission, volume_first=volume_first, max_operations=PACKING_LIMIT
        )
        index = AssemblyIndex.build(packed.placements, permission, expanded=True)
        # Plan the entire geometry before testing the combined budget. This call counts
        # the foundation against ground placements only and publishes no assembly.
        ground_index = AssemblyIndex.build(
            tuple(p for p in packed.placements if p.position.z == 0), permission, expanded=True
        )
        exact = build_foundation(
            ground_index, MAX_PARTS, max_footprint_cells=FOUNDATION_LIMIT, consolidate_bonds=True
        )
        actual = index.owners >= 0
        stock = regional_counts(features, packed.placements)
        requested = np.bincount(
            features.region_ids[plan.shell | plan.reinforcement], minlength=len(features.scores)
        )
        missing = np.bincount(
            features.region_ids[(plan.shell | plan.reinforcement) & ~actual],
            minlength=len(features.scores),
        )
        row = {
            "layout": layout,
            "projectionOnly": projected,
            "fullBacking": full_backing,
            "volumeFirst": volume_first,
            "stopReason": packed.stop_reason,
            "packingOperations": packed.operations,
            "subjectParts": len(packed.placements),
            "foundationParts": len(exact.placements),
            "provisionalFoundationParts": len(foundation.placements),
            "foundationFootprintCells": int(np.prod(exact.permission.shape[:2])),
            "foundationTopOccupiedStuds": int(exact.permission[:, :, -1].sum()),
            "foundationOperations": exact.operations,
            "totalParts": len(packed.placements) + len(exact.placements),
            "missingAdaptiveShell": int((plan.shell & ~actual).sum()),
            "missingAdaptiveReinforcement": int((plan.reinforcement & ~actual).sum()),
            "missingHistoricalTarget": int((permission & ~actual).sum()),
            "missingProjectedCells": int((features.projected & permission & ~actual).sum()),
            "regions": [
                {
                    "id": r,
                    "requiredCells": int(n),
                    "uncoveredCells": int(missing[r]),
                    "estimatedStockParts": stock[r],
                    "detail": bool(features.detail[r]),
                    "featureScore": float(features.scores[r]),
                    **{key: float(values[r]) for key, values in features.measurements.items()},
                }
                for r, n in enumerate(requested)
                if n or stock[r]
            ],
        }
        row["fitsBudget"] = (
            row["stopReason"] not in {"part cap", "operation limit"}
            and row["totalParts"] <= MAX_PARTS
        )
        rows.append(row)
        check_memory()
    feasible = [row for row in rows if row["fitsBudget"]]
    chosen = min(
        feasible,
        key=lambda row: (
            row["missingProjectedCells"],
            row["projectionOnly"],
            row["missingAdaptiveShell"],
            row["missingHistoricalTarget"],
            row["totalParts"],
        ),
        default=None,
    )
    _write(
        args.output / "preflight.json",
        {
            "grid": volume.target.shape,
            "source": source.metadata,
            "partCap": MAX_PARTS,
            "selectedLayout": chosen["layout"] if chosen else None,
            "noTruncatedStockAllowed": True,
            "layouts": rows,
        },
    )


def refine(
    index: AssemblyIndex,
    features: Features,
    source: SourceGeometry,
    volume: SourceVolume,
    bounds: np.ndarray,
    plan: ShellPlan,
    subject_cap: int,
) -> dict[str, Any]:
    stock = tuple(index.placements.values())
    allocation = detail_budgets(
        features, regional_counts(features, stock), subject_cap - len(stock)
    )
    full = capture(source, stock, bounds)
    hotspots: dict[int, list[tuple[Cell, bool]]] = {}
    for cell, missing in ranked_neighborhoods(index, volume.observed_surface, full, None):
        region = int(features.region_ids[cell])
        if region in allocation:
            seeds = hotspots.setdefault(region, [])
            if len(seeds) < NEIGHBORHOODS_PER_REGION:
                seeds.append((cell, missing))
    regions = sorted(hotspots, key=lambda r: (-features.scores[r], r))[:REFINEMENT_REGIONS]
    # Regions with no scheduled search transfer their allocation immediately.
    carry = sum(amount for r, amount in allocation.items() if r not in regions)
    reports = []
    for region in regions:
        before = len(index.placements)
        reserve = carry + allocation[region]
        report = reconstruct(
            index,
            iter(hotspots[region]),
            (full.views,),
            min(subject_cap, before + reserve),
            ATTEMPTS_PER_REGION,
            monotonic() + REFINEMENT_SECONDS,
            retain_material=plan.reinforcement,
        )
        used = len(index.placements) - before
        carry = reserve - used
        reports.append({"region": region, "available": reserve, "netUsed": used, **report.record()})
    return {"plannedByRegion": allocation, "trials": reports, "unspentParts": carry}


def evaluate(args: argparse.Namespace) -> None:
    report = _json(args.output / "preflight.json")
    if report["selectedLayout"] is None:
        _write(
            args.output / "result.json",
            {
                "status": "infeasible under the global part budget",
                "selectedAssembly": "V8.9",
            },
        )
        return
    choice = next(row for row in report["layouts"] if row["layout"] == report["selectedLayout"])
    source, volume, features = prepare(args)
    study, _ = load_study(args)
    ratio = args.width / WIDTHS[0]
    roi = study.roi * ratio
    bounds = np.asarray(((0, 0, 0), np.asarray(volume.target.shape) * CELL_MM))
    plan, permission, historical_shell = adaptive_shell(
        volume, features, projected_only=choice["projectionOnly"]
    )
    demand = permission if choice["fullBacking"] else plan.shell | plan.reinforcement
    subject_cap = MAX_PARTS - choice["foundationParts"]
    packed = pack_volume(
        demand,
        permission=permission,
        volume_first=choice["volumeFirst"],
        max_parts=subject_cap,
        max_operations=PACKING_LIMIT,
    )
    if (
        len(packed.placements) != choice["subjectParts"]
        or packed.stop_reason != choice["stopReason"]
    ):
        raise ValueError("The budgeted stock solve differs from preflight.")
    initial = AssemblyIndex.build(packed.placements, permission, expanded=True)
    stock_occupied = initial.owners >= 0
    refinement = refine(initial, features, source, volume, bounds, plan, subject_cap)
    parts = tuple(initial.placements.values())
    occupied = np.zeros_like(permission)
    for part in parts:
        occupied[envelope(part)] |= body_cells(part, positive_volume=False)
    required = plan.shell | plan.reinforcement
    if np.any(required & stock_occupied & ~occupied):
        refinement["rolledBack"] = "lost stock shell or reinforcement coverage"
        parts = packed.placements
    evidence = capture(source, parts, bounds)
    subject = _colour(parts, evidence)
    del evidence
    index = AssemblyIndex.build(subject, permission, expanded=True)
    foundation = build_foundation(
        index, MAX_PARTS, max_footprint_cells=FOUNDATION_LIMIT, consolidate_bonds=True
    )
    if len(foundation.placements) != choice["foundationParts"]:
        raise ValueError("Foundation reserve changed during refinement.")
    final, mechanical, checks = validate_foundation(index, foundation, MAX_PARTS)
    occupied = mechanical.occupancy[:, :, FOUNDATION_HEIGHT:]
    if not all(inside_protection(p, permission) for p in subject):
        raise ValueError("Independent positive-body material permission failed.")
    complete = not (required & ~occupied).any()
    status = "completed" if complete else "incomplete"
    _write(args.output / "refinement.json", refinement)
    _write(
        args.output / "mechanics.json",
        {
            **{key: value for key, value in asdict(mechanical).items() if key != "occupancy"},
            **checks,
            "passed": mechanical.passed and not mechanical.isolated,
            "exactFoundationEngagements": len(_ground_interfaces(index, foundation)),
        },
    )
    historical = ShellPlan(
        historical_shell, permission & ~historical_shell, plan.hollow, plan.unreachable_shell, ()
    )
    coverage = {
        "adaptive": _coverage(volume, plan, occupied, roi),
        "historical": _coverage(volume, historical, occupied, roi),
        "retainedIntentionalCavityCells": int((plan.hollow & ~occupied).sum()),
        "positiveBodyProtectedIntersections": 0,
        "additionalAuthorizedExteriorVolumeMm3": 0,
    }
    _write(args.output / "coverage.json", coverage)
    np.savez_compressed(
        args.output / "material-masks.npz",
        permission=permission,
        cavity=plan.hollow,
        shell=plan.shell,
        historical_shell=historical_shell,
        reinforcement=plan.reinforcement,
        subject_occupied=occupied,
        feature_region=features.region_ids,
        foundation=foundation.permission,
    )
    origins_mm = np.asarray([(p.position.x, p.position.y, p.position.z) for p in subject]) * CELL_MM
    in_head = ((origins_mm >= roi[0]) & (origins_mm < roi[1])).all(axis=1)
    _write(
        args.output / "part-allocation.json",
        {
            "total": len(final),
            "subject": len(subject),
            "foundation": len(foundation.placements),
            "stockSubject": len(packed.placements),
            "subjectCap": subject_cap,
            "byRegion": regional_counts(features, subject),
            "byPartId": dict(Counter(p.brick_type.part_id for p in subject)),
            "subjectPartsTouchingReinforcement": sum(
                bool(plan.reinforcement[envelope(p)].any()) for p in subject
            ),
            "headPartsByOrigin": int(in_head.sum()),
            "effectiveHeadWidthStuds": float(
                np.ptp(_head_vertices(study)[:, 0]) * ratio / CELL_MM[0]
            ),
        },
    )
    discrete = voxel_surface(volume.target, TRIANGLE_LIMIT)
    metrics = {}
    for key, box in (("full", bounds), ("head", roi)):
        measurement = fidelity(
            source, subject, capture(source, subject, box, clip=key == "head"), discrete
        )
        distances = measurement["visibleSurfaceDistance"]
        measurement["scaleNormalizedVisibleSymmetricDistance"] = {
            k.removesuffix("Mm"): v / (args.width * CELL_MM[0])
            for k, v in distances.items()
            if k.endswith("Mm") and isinstance(v, (float, int))
        }
        metrics[key] = measurement
        check_memory()
    summaries = {key: _metric_summary(row) for key, row in metrics.items()}
    _write(args.output / "fidelity.json", {"summary": summaries, "candidate": metrics})
    export_and_render(args, source, study, final, mechanical, status, packed.operations)
    old = _json(args.output / "verified-v89-baseline.json")
    failures = selection_failures(summaries, metrics, coverage["historical"], complete, old)
    _write(
        args.output / "result.json",
        {
            "status": status,
            "selectedAssembly": "V8.9",
            "failedSelectionGates": failures,
            "visibleReviewRequiredForPromotion": True,
        },
    )


def selection_failures(
    summaries: dict[str, Any],
    metrics: dict[str, Any],
    historical: dict[str, Any],
    complete: bool,
    old: dict[str, Any],
) -> list[str]:
    failures = [] if complete else ["adaptive shell or reinforcement coverage incomplete"]
    baseline_summary = old["fidelitySummary"]
    baseline_coverage = old["material"]["historicalCoverage"]
    for scope in ("full", "head"):
        candidate, frozen = summaries[scope], baseline_summary[scope]
        depth_multiplier = (
            1 + GATE["maximumRelativeFullDepthRegression"]
            if scope == "full"
            else 1 - GATE["minimumRelativeHeadDepthGain"]
        )
        if (
            candidate["normalizedDepthPercent"]
            > frozen["normalizedDepthPercent"] * depth_multiplier
        ):
            failures.append(f"{scope} normalized depth")
        if (
            candidate["silhouetteIoU"]
            < frozen["silhouetteIoU"] - GATE["maximumSilhouetteIoUDecrease"]
        ):
            failures.append(f"{scope} silhouette")
        if candidate["meanCiede2000"] > frozen["meanCiede2000"] + GATE["maximumCiede2000Increase"]:
            failures.append(f"{scope} colour")
        for view, data in metrics[scope]["sourceToLego"].items():
            comparison = old["recomputedFrozenFidelity"][scope]["sourceToLego"][view]
            angle = data["meanNormalAngleDegrees"]
            if angle is None or (
                angle > comparison["meanNormalAngleDegrees"] + GATE["maximumNormalIncreaseDegrees"]
            ):
                failures.append(f"{scope} {view} normals")
        for material in ("shell", "reinforcement"):
            if (
                historical[scope][material]["coverage"]
                < baseline_coverage[scope][material]["coverage"] - HISTORICAL_COVERAGE_TOLERANCE
            ):
                failures.append(f"{scope} historical {material} coverage")
    return failures


def export_and_render(
    args: argparse.Namespace,
    source: SourceGeometry,
    study: Study,
    final: tuple[BrickPlacement, ...],
    mechanical: MechanicalResult,
    status: str,
    operations: int,
) -> None:
    canonical, inventory, ldraw = model_export(
        source, SOURCE_SHA256, final, mechanical, MAX_PARTS, operations, status, refined=True
    )
    canonical["metadata"].update(
        algorithmVersion=VERSION,
        foundationCoordinates={"foundationThicknessPlates": FOUNDATION_HEIGHT},
        coverageStatus=status,
    )
    colours = [row["colorId"] for row in canonical["placements"]]
    poses = tuple(adapt_legacy(p, colour) for p, colour in zip(final, colours, strict=True))
    if [row for row in ldraw.splitlines() if row.startswith("1 ")] != [p.type_one() for p in poses]:
        raise ValueError("Canonical physical poses and LDraw rows disagree.")
    if Counter((p.part_id, p.color_id) for p in poses) != {
        (row["partId"], row["colorId"]): row["quantity"] for row in inventory["parts"]
    }:
        raise ValueError("Canonical physical poses and parts inventory disagree.")
    physical = _canonical(poses, True)
    physical.update(algorithmVersion=VERSION, coverageStatus=status)
    _write(args.output / "canonical-physical-poses.json", physical)
    _write(args.output / "canonical-lego-model.json", canonical)
    _write(args.output / "parts-list.json", inventory)
    (args.output / "model.ldr").write_text(
        ldraw.replace("Geometry-first V8 (", "Geometry-first V8.12 (", 1), encoding="utf-8"
    )
    visual, audit = _authentic_visual(
        final, args.ldraw, args.output / "actual-assembly.glb", colour_ids=colours
    )
    check_memory()
    _write(
        args.output / "export-audit.json",
        {
            **audit,
            "canonicalLDrawInventoryAgree": True,
            "diagnosticOnly": status != "completed",
        },
    )
    # Render the subject in source coordinates and include the attached base below z=0.
    visual.triangles[..., 2] -= FOUNDATION_HEIGHT * CELL_MM[2]
    visual.triangles[...] *= WIDTHS[0] / args.width
    baseline_parts = (*study.subject, *study.foundation)
    baseline_colours = [
        row["colorId"] for row in _json(args.baseline / "canonical-lego-model.json")["placements"]
    ]
    frozen, _ = _authentic_visual(baseline_parts, args.ldraw, None, colour_ids=baseline_colours)
    frozen.triangles[frozen.part_indices >= len(study.subject), :, 2] -= (
        FOUNDATION_HEIGHT * CELL_MM[2]
    )
    mesh = study.source.vertices_mm[study.source.faces]
    indices = np.arange(len(mesh))
    appearance = study.source.appearance
    rgb = appearance.sample(indices, np.full((len(mesh), 3), 1 / 3)) if appearance else None
    if rgb is None:
        rgb = np.full((len(mesh), 3), 170)
    rows = [
        ("Source", AssemblySurface(mesh, indices, [], np.empty(0)), rgb),
        ("V8.9 frozen", frozen, placement_colours(baseline_parts)),
        (f"V8.12 {args.width} studs ({status})", visual, placement_colours(final)),
    ]
    bounds = np.array((mesh.min(axis=(0, 1)), mesh.max(axis=(0, 1))))
    bounds[0, 2] -= FOUNDATION_HEIGHT * CELL_MM[2]
    save_inspection_sheet(
        args.output / "matched-full.png",
        rows,
        bounds,
        {name: VISUAL_VIEWS[name] for name in ("front", "side", "rear", "perspective")},
    )
    save_inspection_sheet(
        args.output / "matched-head.png",
        rows,
        study.roi,
        {name: VISUAL_VIEWS[name] for name in ("front", "side", "perspective")},
        clip=True,
    )
    check_memory()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--width", type=int, choices=WIDTHS, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, default=ROOT / "artifacts/v8/human-bust-64-v89")
    parser.add_argument("--history", type=Path, default=ROOT / "artifacts/v8/human-bust-64-v87")
    parser.add_argument("--ldraw", type=Path, default=ROOT / "part_geometry/ldraw_source")
    parser.add_argument("--stage", choices=STAGES, help=argparse.SUPPRESS)
    args = parser.parse_args()
    args.output = args.output.resolve()
    for path in (args.baseline, args.history, args.ldraw, args.source):
        resolved = path.resolve()
        if (
            args.output == resolved
            or args.output in resolved.parents
            or resolved in args.output.parents
        ):
            parser.error("Output must be independent of the source, archives and LDraw directory.")
    if args.stage:
        state_path = args.output / "run-state.json"
        resources_path = args.output / f"{args.stage}-resources.json"
        if (
            not (args.output / "frozen-selection.json").is_file()
            or not state_path.is_file()
            or resources_path.exists()
            or _json(state_path)["stages"].get(args.stage, {}).get("status") != "running"
        ):
            parser.error("The supervisor must start this stage in a fresh run.")
        try:
            {"baseline": baseline, "preflight": preflight, "evaluate": evaluate}[args.stage](args)
            check_memory()
        finally:
            _write(resources_path, {"peakWorkingSetBytes": _working_set()})
        return 0
    args.output.mkdir(parents=True, exist_ok=True)
    if any(args.output.iterdir()):
        parser.error("Use a new empty output directory.")
    _write(
        args.output / "frozen-selection.json",
        {
            "sourceSha256": SOURCE_SHA256,
            "referenceWidthStuds": WIDTHS[0],
            "widthStuds": args.width,
            "maxParts": MAX_PARTS,
            "gate": GATE,
            "stageDeadlinesSeconds": STAGES,
            "workingSetCheckpointLimitBytes": PEAK_MEMORY_LIMIT,
        },
    )
    started = monotonic()
    state: dict[str, Any] = {"status": "running", "stages": {}}
    path = args.output / "run-state.json"
    for stage, timeout in STAGES.items():
        stage_start = monotonic()
        state["stages"][stage] = {"status": "running"}
        _write(path, state)
        with (args.output / f"{stage}.log").open("x", encoding="utf-8") as log:
            try:
                child = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "scripts.run_geometry_first_v812",
                        *sys.argv[1:],
                        "--stage",
                        stage,
                    ],
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    timeout=timeout,
                    check=False,
                )
                status = "passed" if child.returncode == 0 else f"failed ({child.returncode})"
            except subprocess.TimeoutExpired:
                status = "deadline reached"
        state["stages"][stage] = {"status": status, "seconds": monotonic() - stage_start}
        if status != "passed":
            break
    state["status"] = "finished" if status == "passed" else "failed"
    state["seconds"] = monotonic() - started
    _write(path, state)
    manifest(args.output)
    return 0 if status == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
