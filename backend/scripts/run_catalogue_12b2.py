"""Freeze and run the M12B.2 synthetic surface comparison in a fresh directory."""

import argparse
import hashlib
import json
from collections import Counter
from dataclasses import asdict
from itertools import product
from pathlib import Path
from time import monotonic

import numpy as np

from app.conversion import iterative_reconstruction as engine
from app.conversion import mixed_stock_qualification as mixed
from app.conversion import specialised_reconstruction as special
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.experimental_assembly import Assembly, Budgets, Work
from app.conversion.packing_v8 import structural_parts
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.specialised_qualification import MM_SCALE
from app.conversion.v8_visuals import camera_for, rasterize
from app.conversion.v83_refinement import MIN_CHANGED_RAYS, MIN_GEOMETRY_RAY_GAIN_MM
from app.conversion.v83_surface import ORTHOGRAPHIC_VIEWS, View
from app.conversion.v84_reconstruction import RAY_DEPTH_NOISE_MM, _rectangular_shapes, pose_record
from scripts.run_catalogue_milestone_6ap2_pilot import evaluate
from scripts.run_catalogue_milestone_9b import STOCK

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "artifacts/catalog-expansion/milestone-12b/m12b2"
COLOUR = "black"
GRID = (7, 5, 7)
CAP = 20
PIXELS = 128
MICRO = 4  # subdivisions per stud and plate, as in the permission contract
LIMITS = special.Limits(regions=1, candidates_per_region=512)
BUDGETS = Budgets(candidates=512, trials=1536, transactions=1, seconds=60)
THRESHOLDS = {"localGain": 0.10, "depthRegression": 0.02, "viewIoUDrop": 0.005}
SPECIALISED = {"B0": (), "B1": STOCK["D"], "B2": STOCK["D"] + special.M12B_SURFACE_IDS}


def placement(key: str, x: int, y: int, z: int) -> BrickPlacement:
    return BrickPlacement(PART_BY_ID[key], GridPosition(x, y, z), 0, COLOUR)


def decode(row: dict) -> BrickPlacement:
    return BrickPlacement(
        PART_BY_ID[row["partId"]], GridPosition(*row["position"]), row["rotation"], row["colour"]
    )


def profiles(name: str) -> dict:
    """Independent solid sections, fully specified in stud/plate coordinates."""
    wide = (placement("3020", 1, 1, 0),)
    brick = placement("3001", 1, 1, 1)
    foundation = wide
    initial = (*wide, brick)
    seed = (3, 2, 3)
    axis, cross, base = 1, (1, 5), 1
    supports = [(1, 5, 1, 3, 0, 1)]  # xmin, xmax, ymin, ymax, zmin, zmax
    protected = []
    if name == "incline":
        sections = [(1, [(1, 1.65), (2, 3.95), (3, 3.95)])]
        formula = "z = 1.65 + 2.30 * min(y - 1, 1), baseline plane z = 1"
    elif name == "bridge":
        foundation = (placement("3710", 1, 1, 0),)
        posts = tuple(placement("3024", x, 1, 1) for x in (1, 4))
        initial = (*foundation, *posts, placement("3010", 1, 1, 2))
        axis, cross, base = 0, (1, 2), 2
        seed = (3, 1, 3)
        supports = [(1, 5, 1, 2, 0, 1), (1, 2, 1, 2, 1, 2), (4, 5, 1, 2, 1, 2)]
        sections = [
            (bottom, [(float(x), 2.55 + 1.40 * (1 - ((x - 3) / 2) ** 2)) for x in xs])
            for bottom, xs in (
                (2, np.linspace(1, 2, 9)),
                (3, np.linspace(2, 4, 17)),
                (2, np.linspace(4, 5, 9)),
            )
        ]
        formula = "z = 2.55 + 1.40 * (1 - ((x - 3)/2)^2), 1/8-stud samples, stepped underside"
        # Protect the highest quarter-plate of the opening. Leave one microcell
        # above the z=1.5 stud caps for conservative stud-box rounding.
        protected = list(product(range(8, 16), range(4, 8), (7,)))
    elif name == "broad-curve":
        initial = (*wide, placement("3020", 1, 1, 1), placement("3020", 1, 1, 2))
        seed = (3, 2, 2)
        sections = [
            (1, [(float(y), 1.6 + 1.35 * (1 - ((3 - y) / 2) ** 2)) for y in np.linspace(1, 3, 17)])
        ]
        formula = "z = 1.60 + 1.35 * (1 - ((3 - y)/2)^2), 1/8-stud samples"
    elif name == "flat":
        sections = [(1, [(1, 4), (3, 4)])]
        formula = "z = 4, baseline plane z = 1"
    else:
        raise ValueError(f"Unknown surface target: {name}")

    allowed = np.zeros(GRID, dtype=bool)
    allowed[1:5, 1 : (2 if name == "bridge" else 3), :6] = True
    if name == "bridge":
        allowed[2:4, 1, 1] = False
    return {
        "formula": formula,
        "axis": axis,
        "crossSpan": cross,
        "sections": sections,
        "analyticSupports": supports,
        "startingAssembly": [pose_record(p) for p in initial],
        "foundation": [pose_record(p) for p in foundation],
        "regionSeed": seed,
        "seedIsMissing": False,
        "allowedCells": np.argwhere(allowed).tolist(),
        "protectedMicrocells": protected,
        "localBounds": [(1, 1, base), (5, 2 if name == "bridge" else 3, 5)],
        "wholeBounds": [(0, 0, 0), (6, 4, 6)],
    }


def surface(target: dict) -> tuple[np.ndarray, set[tuple[int, int, int]]]:
    """Tessellate and independently sample the analytic solids at quarter-cell resolution."""
    axis = target["axis"]
    c0, c1 = target["crossSpan"]
    spans = [
        (a, b, low, high, bottom, c0, c1)
        for bottom, points in target["sections"]
        for (a, low), (b, high) in zip(points[:-1], points[1:], strict=True)
    ]
    for x0, x1, y0, y1, z0, z1 in target["analyticSupports"]:
        a, b, lo, hi = (x0, x1, y0, y1) if axis == 0 else (y0, y1, x0, x1)
        spans.append((a, b, z1, z1, z0, lo, hi))
    faces = np.asarray(
        [
            (0, 1, 2),
            (0, 2, 3),
            (4, 6, 5),
            (4, 7, 6),
            (0, 4, 5),
            (0, 5, 1),
            (1, 5, 6),
            (1, 6, 2),
            (2, 6, 7),
            (2, 7, 3),
            (3, 7, 4),
            (3, 4, 0),
        ]
    )
    meshes = []
    cells = set()
    for a, b, low, high, bottom, lo, hi in spans:
        vertices = np.asarray(
            [
                (u, v, z)
                for v in (lo, hi)
                for u, z in ((a, bottom), (b, bottom), (b, high), (a, low))
            ]
        )
        if axis == 1:
            vertices = vertices[:, (1, 0, 2)]
        meshes.append(vertices[faces] * MM_SCALE)
        for u in range(int(a * MICRO), int(np.ceil(b * MICRO))):
            left = max(a, u / MICRO)
            right = min(b, (u + 1) / MICRO)
            roof = low + (high - low) * ((right if high >= low else left) - a) / (b - a)
            for v, z in product(
                range(lo * MICRO, hi * MICRO), range(bottom * MICRO, int(np.ceil(roof * MICRO)))
            ):
                cells.add((u, v, z) if axis == 0 else (v, u, z))
    return np.concatenate(meshes), cells


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def save(path: Path, value: object) -> None:
    with path.open("xb") as handle:
        handle.write(json_bytes(value))


def input_frames(target: dict, pixels: int) -> tuple[tuple[dict[str, View], ...], dict]:
    mesh, _ = surface(target)
    groups = []
    frames = {}
    for prefix, bounds in (("region-0", target["localBounds"]), ("whole", target["wholeBounds"])):
        group = {}
        for name, axes in ORTHOGRAPHIC_VIEWS.items():
            key = f"{prefix}-{name}"
            camera = camera_for(np.asarray(bounds) * MM_SCALE, axes, pixels, clip=prefix != "whole")
            frame = rasterize(mesh, camera)
            group[key] = View(camera, frame, frame)
            frames[key] = {
                "axes": axes,
                "centerMm": camera.center.tolist(),
                "pixelsPerMm": camera.pixels_per_mm,
                "depthSha256": hashlib.sha256(frame.depth.tobytes()).hexdigest(),
                "faceSha256": hashlib.sha256(frame.face.tobytes()).hexdigest(),
                "weightsSha256": hashlib.sha256(frame.weights.tobytes()).hexdigest(),
            }
        groups.append(group)
    return tuple(groups), frames


def assembly_inputs(target: dict, grid: tuple) -> tuple:
    initial = tuple(map(decode, target["startingAssembly"]))
    allowed = np.zeros(grid, dtype=bool)
    allowed[tuple(np.asarray(target["allowedCells"]).T)] = True
    protected = frozenset(map(tuple, target["protectedMicrocells"]))
    return initial, allowed, protected


def protocol() -> dict:
    targets = {}
    for name in ("incline", "bridge", "broad-curve", "flat"):
        target = profiles(name)
        initial, allowed, protected = assembly_inputs(target, GRID)
        Assembly.build(initial, allowed, protected, CAP, Work(BUDGETS))
        _, target["sourceFrames"] = input_frames(target, PIXELS)
        targets[name] = target
    conventional = tuple(p.part_id for p in structural_parts())
    return {
        "schema": 1,
        "targets": targets,
        "grid": GRID,
        "cap": CAP,
        "pixels": PIXELS,
        "colour": COLOUR,
        "budgets": asdict(BUDGETS),
        "candidateLimits": asdict(LIMITS),
        "orderedStocks": {arm: conventional + ids for arm, ids in SPECIALISED.items()},
        "orderedCandidates": SPECIALISED,
        "orderedRetilingShapes": [(p.part_id, angle) for p, angle, *_ in _rectangular_shapes()],
        "replacementOrder": "region seed, configured identity, quarter turn, x then y anchor",
        "scoring": {
            "minimumChangedRays": MIN_CHANGED_RAYS,
            "minimumMeanGainMm": MIN_GEOMETRY_RAY_GAIN_MM,
            "noiseMm": RAY_DEPTH_NOISE_MM,
            "objective": "existing nominal changed-ray loss and full-region refresh",
        },
        "utilityThresholds": THRESHOLDS,
        "utilityRule": "positive: >=10% local authored loss gain; all: <=2% whole authored "
        "depth regression, <=0.005 loss in each local/whole authored IoU; flat also <=2% local "
        "depth regression and no specialised placement",
        "coverage": "quarter-cell positive volume over analytic solids and reviewed nominal "
        "bodies; historical wedge envelope coverage remains conservative; studs excluded",
        "history": "no cavity exceptions; explicit protected microcells and coarse permissions",
    }


def candidate_outcomes(result: engine.Result) -> dict:
    outcomes = {}
    for key in special.M12B_SURFACE_IDS:
        proposals = [row for row in result.candidates if row["partId"] == key]
        failures = Counter(str(row["failure"]) for row in proposals if row["failure"] is not None)
        trials = Counter(
            trial["reason"] for row in proposals for trial in row.get("trialFailures", [])
        )
        final = [pose_record(p) for p in result.placements if p.brick_type.part_id == key]
        outcomes[key] = {
            "enteredEnumeration": bool(proposals),
            "proposedPlacements": len(proposals),
            "uniqueProposedPlacements": len(
                {(tuple(row["position"]), row["rotation"]) for row in proposals}
            ),
            "placementRejections": dict(failures),
            "trialRejections": dict(trials),
            "mechanicallyEligibleTrials": sum(
                row.get("mechanicallyEligibleTrials", 0) for row in proposals
            ),
            "acceptedTransactions": sum(row.get("selected", False) for row in proposals),
            "finalCommittedPlacements": final,
        }
    return outcomes


def run_arm(frozen: dict, name: str, arm: str) -> dict:
    target = frozen["targets"][name]
    views, frame_hashes = input_frames(target, frozen["pixels"])
    if json_bytes(frame_hashes) != json_bytes(target["sourceFrames"]):
        raise ValueError(f"Source frame mismatch for {name}")
    initial, allowed, protected = assembly_inputs(target, tuple(frozen["grid"]))
    foundation = tuple(map(decode, target["foundation"]))
    ids = frozen["orderedCandidates"][arm]
    seed = tuple(target["regionSeed"])
    budgets = Budgets(**frozen["budgets"])
    cap = frozen["cap"]

    start = monotonic()
    result = engine.reconstruct(
        initial,
        allowed,
        ((seed, target["seedIsMissing"]),),
        views[:1],
        cap,
        admission=special.Admission(frozenset(ids)),
        protected=protected,
        colour=frozen["colour"],
        budgets=budgets,
        candidate_limits=special.Limits(**frozen["candidateLimits"]),
    )
    seconds = monotonic() - start

    start = monotonic()
    audit_work = Work(budgets)
    rebuilt = Assembly.build(result.placements, allowed, protected, cap, audit_work)
    rebuilt.audit(cap, audit_work)
    mixed.validate_fixture(result.placements)
    if result.state is not None:
        owners = tuple(result.state.placements)
        if (
            {(owners[a], owners[b]) for a, b in rebuilt.edges} != set(result.state.edges)
            or {owners[i] for i in rebuilt.grounded} != set(result.state.grounded)
            or {frozenset(owners[i] for i in group) for group in rebuilt.groups}
            != set(result.state.groups)
        ):
            raise ValueError(f"Independent rebuild disagrees with committed state: {name} {arm}")
    if (
        tuple(p for p in result.placements if p.position.z == 0) != foundation
        or len(rebuilt.grounded) != len(result.placements)
        or len(rebuilt.groups) != 1
        or any(
            p.brick_type.part_id not in frozen["orderedStocks"][arm] or p.color != frozen["colour"]
            for p in result.placements
        )
    ):
        raise ValueError(f"Foundation, stock, colour or grounding mismatch: {name} {arm}")
    audit_seconds = monotonic() - start

    occupied = set().union(*(s.positive_volume for s in rebuilt.shapes.values()))
    _, target_cells = surface(target)
    return {
        "result": result.record(),
        "searchSeconds": seconds,
        "audit": {
            "status": "passed",
            "seconds": audit_seconds,
            "work": dict(audit_work.counts),
            "foundationPreserved": True,
            "edges": sorted(rebuilt.edges),
            "grounded": sorted(rebuilt.grounded),
            "groups": [sorted(g) for g in rebuilt.groups],
            "interfacesAndBodies": [result.inspection(p) for p in result.placements],
        },
        "partCount": len(result.placements),
        "identityUsage": dict(Counter(p.brick_type.part_id for p in result.placements)),
        "material": {
            "target": len(target_cells),
            "covered": len(target_cells & occupied),
            "coverage": len(target_cells & occupied) / len(target_cells),
            "missing": len(target_cells - occupied),
            "excess": len(occupied - target_cells),
        },
        "fidelity": evaluate(result.placements, views),
        "newIdentities": candidate_outcomes(result),
    }


def compare(reference: dict, treatment: dict, name: str, thresholds: dict) -> dict:
    before, after = (arm["fidelity"]["authored"] for arm in (reference, treatment))
    local_gain = before["local"]["meanLossMm"] - after["local"]["meanLossMm"]
    local_gain /= before["local"]["meanLossMm"]
    whole_gain = before["whole"]["meanLossMm"] - after["whole"]["meanLossMm"]
    whole_gain /= before["whole"]["meanLossMm"]
    deltas = {
        view: after["views"][view]["iou"] - row["iou"] for view, row in before["views"].items()
    }
    checks = {
        "wholeDepthNonRegression": whole_gain >= -thresholds["depthRegression"],
        "perViewIoUNonRegression": min(deltas.values()) >= -thresholds["viewIoUDrop"],
    }
    if name == "flat":
        checks["localDepthNonRegression"] = local_gain >= -thresholds["depthRegression"]
        checks["noSpecialisedSubstitution"] = not set(treatment["identityUsage"]).intersection(
            SPECIALISED["B2"]
        )
    else:
        checks["meaningfulLocalGain"] = local_gain >= thresholds["localGain"]
    return {
        "localAuthoredGain": local_gain,
        "wholeAuthoredGain": whole_gain,
        "perViewAuthoredIoUDelta": deltas,
        "gates": checks,
        "passed": all(checks.values()),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "run"))
    parser.add_argument("--output", type=Path, default=OUTPUT)
    options = parser.parse_args()
    output = options.output
    if options.action == "freeze":
        output.mkdir(parents=True, exist_ok=True)
        save(output / "protocol.json", protocol())
        return
    frozen = json.loads((output / "protocol.json").read_bytes())
    if json_bytes(frozen) != json_bytes(protocol()):
        raise ValueError("Runner and frozen protocol disagree")
    results = output / "runs"
    results.mkdir()
    comparisons = {}
    for name in frozen["targets"]:
        arms = {}
        for arm in frozen["orderedCandidates"]:
            arms[arm] = run_arm(frozen, name, arm)
            save(results / f"{name}-{arm}.json", arms[arm])
            print(name, arm, arms[arm]["result"]["stop"], arms[arm]["identityUsage"], flush=True)
        comparisons[name] = {
            "B2-B1": compare(arms["B1"], arms["B2"], name, frozen["utilityThresholds"]),
            "B1-B0": compare(arms["B0"], arms["B1"], name, frozen["utilityThresholds"]),
            "B2-B0": compare(arms["B0"], arms["B2"], name, frozen["utilityThresholds"]),
        }
    save(output / "comparisons.json", comparisons)


if __name__ == "__main__":
    main()
