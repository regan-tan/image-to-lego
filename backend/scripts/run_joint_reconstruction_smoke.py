"""Frozen 2 x 1 x 6-plate analytic smoke fixtures, offline only."""

import json
from dataclasses import asdict
from pathlib import Path
from time import monotonic

import numpy as np

from app.conversion import joint_reconstruction as joint
from scripts.run_catalogue_milestone_5a import stock

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "artifacts/catalog-expansion/milestone-11b/m11b1a"


def main() -> None:
    foundation = (stock("3023"),)
    allowed = np.ones((2, 1, 6), dtype=bool)
    conventional = tuple(
        stock(part, x=x, z=z)
        for part, xs, zs in (
            ("3024", range(2), range(1, 6)),
            ("3023", range(1), range(1, 6)),
            ("3005", range(2), range(1, 4)),
        )
        for x in xs
        for z in zs
    )
    slopes = tuple(
        stock("54200", x=x, z=z, angle=angle)
        for x in range(2)
        for z in range(1, 5)
        for angle in (0, 90, 180, 270)
    )
    # Quarter-stud and quarter-plate centre samples, independent analytic roof.
    targets = {
        name: frozenset(
            (x, y, z)
            for x in range(8)
            for y in range(4)
            for z in range(24)
            if (z + 0.5) / 4 < (3.0 if name == "flat" else 1.5 + (x + 0.5) / 4)
        )
        for name in ("incline", "flat")
    }
    OUTPUT.mkdir(parents=True, exist_ok=True)
    records = []
    for name, target in targets.items():
        for arm, candidates in (("J0", conventional), ("J1", conventional + slopes)):
            start = monotonic()
            result = joint.solve(foundation, candidates, allowed, frozenset(), target, 5)
            records.append(
                {
                    "fixture": name,
                    "arm": arm,
                    "candidate_count": len(candidates),
                    "seconds": monotonic() - start,
                    **asdict(result),
                }
            )
            print(name, arm, result.status, result.primary, result.audit_error, flush=True)
    (OUTPUT / "results.json").write_text(
        json.dumps(records, indent=2, default=str), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
