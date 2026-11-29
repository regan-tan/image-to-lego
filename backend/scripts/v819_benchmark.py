"""V8.19a calibration and V8.19b cylinder Arm A/B offline experiment."""

import argparse
from pathlib import Path
from time import monotonic
from typing import Any

import numpy as np

from app.conversion.packing_v8 import MAX_PARTS, pack_volume
from app.conversion.v8_visuals import camera_for, compare_depth, rasterize
from app.conversion.v83_mechanics import AssemblyIndex
from app.conversion.v83_surface import capture
from app.conversion.v85_foundation import Foundation, build_foundation, validate_foundation
from app.conversion.v86_run import _colour
from app.conversion.v819_initial_packing import (
    GeometryPackingPolicy,
    rank_calibration,
    sparse_surface_samples,
)
from scripts.run_geometry_first_v88 import _write
from scripts.run_geometry_first_v810 import digest
from scripts.run_geometry_first_v812 import PACKING_LIMIT, check_memory
from scripts.v818_benchmark import (
    ARCHIVES,
    demand_for_case,
    grid_bounds,
    save_assembly,
    source_specs,
)

V818 = ARCHIVES / "multi-source-v818"
OUTPUT_NAME = "multi-source-v819"
CALIBRATION_SIZE = 96


def _authored_score(source: np.ndarray, candidate: np.ndarray) -> float:
    camera = camera_for(
        np.asarray(((0, 0, 0), (32, 32, 32))), ((1, 0, 0), (0, 0, 1), (0, -1, 0)), CALIBRATION_SIZE
    )
    first, second = rasterize(source, camera), rasterize(candidate, camera)
    result = compare_depth(first, second)
    mean = float(result["meanAbsoluteMm"] or 0.0)
    return -(
        mean * int(result["comparedPixels"])
        + 16 * (int(result["missingVisiblePixels"]) + int(result["excessVisiblePixels"]))
    )


def calibration(output: Path) -> dict[str, object]:
    """Small authored-raster calibration, frozen before construction."""
    source = np.asarray(
        [[[4, 4, 8], [28, 4, 8], [4, 28, 8]], [[28, 4, 8], [28, 28, 8], [4, 28, 8]]], dtype=float
    )
    # The cases intentionally include a closer flat fit, a depth-regressing plate,
    # a sloped alternative, an occluded rear candidate, and a curved faceted proxy.
    candidates = {
        "flat": source,
        "deep": source + (0, 0, -5),
        "slope": np.asarray(
            [[[4, 4, 8], [28, 4, 8], [4, 28, 3]], [[28, 4, 8], [28, 28, 3], [4, 28, 3]]],
            dtype=float,
        ),
        "rear": source + (0, 0, 12),
        "curve": np.asarray(
            [
                [[4, 4, 8], [28, 4, 8], [16, 16, 12]],
                [[28, 4, 8], [28, 28, 8], [16, 16, 12]],
                [[28, 28, 8], [4, 28, 8], [16, 16, 12]],
                [[4, 28, 8], [4, 4, 8], [16, 16, 12]],
            ],
            dtype=float,
        ),
    }
    from app.conversion.v819_initial_packing import SurfaceSample, geometry_decision

    samples = tuple(
        SurfaceSample(tuple(point), (0, 0, 1), i) for i, point in enumerate(source.reshape(-1, 3))
    )
    cheap = [geometry_decision(mesh, samples).score for mesh in candidates.values()]
    authored = [_authored_score(source, mesh) for mesh in candidates.values()]
    report: dict[str, object] = {
        "objective": (
            "negative authored first-hit depth error plus 16 mm per missing/excess ray; "
            "higher is better"
        ),
        "tieHandling": "stable candidate identifier order",
        "minimumCriteria": (
            "top-1 agreement and top-3 retention are descriptive only for this "
            "five-candidate fixture"
        ),
        "fixtures": [
            {"id": name, "cheapScore": score, "authoredScore": actual}
            for (name, score, actual) in zip(candidates, cheap, authored, strict=True)
        ],
        "calibration": rank_calibration(cheap, authored, top_k=3),
        "limitations": [
            (
                "The calibration includes flat, sloped, curved, competing-depth and "
                "rear/occluded geometry."
            ),
            (
                "Hidden structural stock has no visible source samples and therefore "
                "receives no credit."
            ),
            "Multi-view disagreement is deferred to frozen cylinder fidelity evaluation.",
        ],
    }
    _write(output / "calibration.json", report)
    return report


def fresh_pack(
    demand: Any, cap: int, policy: GeometryPackingPolicy | None
) -> tuple[AssemblyIndex, Foundation, dict[str, object]]:
    # Same foundation policy and part cap as V8.18's fresh transfer controls.
    target = demand.adaptive.shell | demand.adaptive.reinforcement  # type: ignore[attr-defined]
    reinforcement = demand.adaptive.reinforcement | demand.historical.reinforcement  # type: ignore[attr-defined]
    scorer = policy.score if policy else None
    accepted = policy.placement_accepted if policy else None
    planned = pack_volume(
        target,
        permission=demand.permission,
        max_parts=cap,
        max_operations=PACKING_LIMIT,
        volume_first=True,
        future_reinforcement=reinforcement,
        geometry_scorer=scorer,
        placement_accepted=accepted,
    )
    ground = AssemblyIndex.build(
        tuple(p for p in planned.placements if p.position.z == 0), demand.permission, expanded=True
    )  # type: ignore[attr-defined]
    footprint = int(np.prod(demand.permission.shape[:2])) + 8 * sum(demand.permission.shape[:2])  # type: ignore[attr-defined]
    foundation = build_foundation(
        ground, cap, max_footprint_cells=footprint, consolidate_bonds=True
    )
    subject_cap = cap - len(foundation.placements)
    final = pack_volume(
        target,
        permission=demand.permission,
        max_parts=subject_cap,
        max_operations=PACKING_LIMIT,
        volume_first=True,
        future_reinforcement=reinforcement,
        geometry_scorer=scorer,
        placement_accepted=accepted,
    )
    colours = _colour(
        final.placements, capture(demand.source, final.placements, grid_bounds(demand.permission))
    )  # type: ignore[attr-defined]
    index = AssemblyIndex.build(colours, demand.permission, expanded=True)  # type: ignore[attr-defined]
    validate_foundation(index, foundation, cap)
    return (
        index,
        foundation,
        {
            "planningOperations": planned.operations,
            "constructionOperations": final.operations,
            "stopReason": final.stop_reason,
            "subjectCap": subject_cap,
        },
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--studio", type=Path, default=Path("C:/Program Files/Studio 2.0"))
    parser.add_argument("--output", type=Path, default=ARCHIVES / OUTPUT_NAME)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    _write(
        output / "run-state.json",
        {"status": "running", "scope": "V8.19a calibration and V8.19b cylinder A/B"},
    )
    calibration_report = calibration(output)
    # demand_for_case has one legacy baseline input used for fixed ROI metadata.
    baseline = V818 / "verified-v89-baseline.json"
    if not baseline.is_file():
        raise ValueError("V8.18 frozen baseline is required.")
    if not (output / baseline.name).exists():
        (output / baseline.name).write_bytes(baseline.read_bytes())
    args.output = output
    args.source = args.source.resolve()
    specs = source_specs(args)
    demand = demand_for_case(args, "cylinder", specs["cylinder"])
    arms: dict[str, object] = {}
    for name, policy in (
        ("arm-a", None),
        (
            "arm-b",
            GeometryPackingPolicy(
                sparse_surface_samples(demand.source, grid_bounds(demand.permission))
            ),
        ),
    ):
        started = monotonic()
        index, foundation, packing = fresh_pack(demand, MAX_PARTS, policy)
        folder = output / "cylinder" / name
        arms[name] = {
            **save_assembly(args, folder, demand, index, foundation, MAX_PARTS, export=True),
            "packing": packing,
            "geometryPolicy": policy.record() if policy else {"enabled": False},
            "seconds": monotonic() - started,
        }
        check_memory()
    _write(
        output / "cylinder" / "comparison.json",
        {
            "frozenScorer": {"samplesPerView": 128, "weights": "DEFAULT_GEOMETRY_WEIGHTS"},
            "calibration": calibration_report["calibration"],
            "arms": arms,
            "matchedBudgetPolicy": (
                "Compare the reproduced Arm A count; Arm B may not claim efficiency if it uses "
                "more parts or omits more required material."
            ),
        },
    )
    manifest = {
        p.relative_to(output).as_posix(): {"sha256": digest(p), "bytes": p.stat().st_size}
        for p in sorted(output.rglob("*"))
        if p.is_file()
    }
    _write(output / "artifact-manifest.json", manifest)
    _write(
        output / "run-state.json",
        {
            "status": "finished",
            "scope": "V8.19a/V8.19b cylinder",
            "calibration": calibration_report["calibration"],
        },
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
