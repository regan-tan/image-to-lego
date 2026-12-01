"""Bounded curved-stock controls. Run each arm in a fresh process; never overwrite.

C0 imports the preserved corrected M6A.2b tree. C1 imports current source.
Targets are independently specified planes and boxes, not imported LEGO meshes.
"""

import argparse
import hashlib
import json
import sys
from dataclasses import asdict
from pathlib import Path
from time import perf_counter

import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def fixture(angle=0):
    from scripts.run_catalogue_milestone_5a import stock, target_prism
    from scripts.run_catalogue_milestone_6a2 import box

    parts = tuple(stock("3023", x=2 * x, y=y) for y in range(4) for x in range(6))
    parts += tuple(stock("3023", x=2 * x + 1, y=y, z=1) for y in range(4) for x in range(5))
    parts += (
        stock("3023", y=0, z=1, angle=90),
        stock("3023", y=2, z=1, angle=90),
        stock("3023", x=11, y=1, z=1, angle=90),
    )
    parts += (
        stock("3024", x=1, z=2),
        stock("3024", x=1, z=3),
        stock("3003", x=1, y=2, z=2),
        stock("3002", x=5, y=2, z=2),
        stock("11477", x=8, z=2, angle=angle),
        stock("4286", x=8, y=3, z=2),
        stock("3024", x=10, y=3, z=5),
    )
    allowed = np.ones((12, 4, 7), bool)
    allowed[11, 0, 4] = False
    targets = [
        box((0, 0, 0), (12, 4, 1)),
        box((1, 0, 1), (11, 4, 2)),
        box((0, 0, 1), (1, 4, 2)),
        box((11, 1, 1), (12, 3, 2)),
        target_prism(((0.0, 1.5), (1.0, 3.0)), 1) + (8, 0, 3.2),
        target_prism(((0.0, 1.5), (1.0, 4.0), (2.0, 4.0)), 2) + (8, 16, 3.2),
        target_prism(((0.0, 1.5), (2.0, 4.0), (3.0, 4.0)), 2) + (40, 16, 3.2),
        # Curved region deliberately uses a simple independent bevel target.
        target_prism(((0.0, 1.5), (2.0, 3.0)), 1) + (64, 0, 3.2),
        target_prism(((0.0, 1.5), (2.0, 4.0), (3.0, 4.0)), 1) + (64, 24, 3.2),
        box((10, 3, 5), (11, 4, 6)),
    ]
    return (
        parts,
        allowed,
        np.concatenate(targets),
        (((1, 0, 3), False), ((1, 2, 4), False), ((5, 2, 4), False)),
        frozenset(((44, 0, 16),)),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arm", choices=("C0", "C1"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    backend = ROOT / (
        "artifacts/catalog-expansion/milestone-6ac/c0/backend" if args.arm == "C0" else "backend"
    )
    sys.path.insert(0, str(backend))
    from app.conversion import iterative_reconstruction as r
    from app.conversion import specialised_reconstruction as old
    from app.conversion.experimental_assembly import Assembly, Budgets, Work
    from app.conversion.v83_mechanics import AssemblyIndex
    from scripts.run_catalogue_milestone_5a import evidence, surface_metrics
    from scripts.run_catalogue_milestone_6a1 import authored_metrics

    parts, allowed, target, regions, protected = fixture()
    index = AssemblyIndex.build(parts, allowed, expanded=True)
    frames = evidence(index, target)
    camera_source = hashlib.sha256()
    for frame in frames:
        for name, view in frame.items():
            camera_source.update(name.encode())
            camera_source.update(
                json.dumps(asdict(view.camera), default=lambda v: v.tolist()).encode()
            )
            camera_source.update(view.source.depth.tobytes())
    cap = len(parts)
    validation = None
    try:
        Assembly.build(parts, allowed, protected, cap, Work())
    except ValueError as error:
        validation = str(error)
    started = perf_counter()
    # A blocked C0 is recorded honestly; it cannot legally enter candidate search.
    result = (
        None
        if validation
        else r.reconstruct(
            parts,
            allowed,
            regions,
            frames,
            cap,
            admission=old.Admission(frozenset(old.EXPERIMENTAL_IDS)),
            protected=protected,
        )
    )
    final = parts if result is None else result.placements
    if result is not None:
        result.state.audit(cap, Work())
    record = {
        "arm": args.arm,
        "baselineValidation": validation or "passed",
        "targetSha256": hashlib.sha256(target.tobytes()).hexdigest(),
        "cameraSourceSha256": camera_source.hexdigest(),
        "budgets": asdict(Budgets()),
        "candidateLimits": asdict(old.DEFAULT_LIMITS),
        "sourcePins": {
            name: hashlib.sha256((backend / name).read_bytes()).hexdigest()
            for name in (
                "app/conversion/mixed_stock_qualification.py",
                "app/conversion/experimental_assembly.py",
                "app/conversion/iterative_reconstruction.py",
                "app/conversion/specialised_reconstruction.py",
            )
        },
        "initialPlacements": [r.pose_record(p) for p in parts],
        "allowedSha256": hashlib.sha256(allowed.tobytes()).hexdigest(),
        "regions": regions,
        "protected": sorted(protected),
        "cap": cap,
        "seconds": perf_counter() - started,
        "result": None if result is None else result.record(),
        "baselineNominal": surface_metrics(parts, frames),
        "finalNominal": surface_metrics(final, frames),
        "baselineAuthored": authored_metrics(parts, frames),
        "finalAuthored": authored_metrics(final, frames),
        "retainedCurves": [r.pose_record(p) for p in final if p.brick_type.part_id == "11477"],
        "independentFinalAudit": result is not None,
        "collisionViolations": 0 if result is not None else None,
        "clearanceViolations": 0 if result is not None else None,
        "unsupportedPlacements": 0 if result is not None else None,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(record, file, indent=2)
    print(
        args.arm,
        record["baselineValidation"],
        len(final),
        0 if result is None else len(result.transactions),
    )


if __name__ == "__main__":
    main()
