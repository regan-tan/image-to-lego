"""Additional offline evidence; preserves the original smoke results."""

import json
from collections import Counter
from dataclasses import asdict
from pathlib import Path

import numpy as np

from app.conversion import experimental_assembly as mech
from app.conversion import joint_reconstruction as joint
from scripts.run_catalogue_milestone_5a import stock

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts/catalog-expansion/milestone-11b/m11b1a-completion"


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
    candidates = conventional + slopes
    target = frozenset(
        (x, y, z)
        for x in range(8)
        for y in range(4)
        for z in range(24)
        if (z + 0.5) / 4 < 1.5 + (x + 0.5) / 4
    )
    parts = foundation + candidates
    shapes = {i: mech.geometry(p) for i, p in enumerate(parts)}
    work = mech.Work()
    rejected: Counter[str] = Counter()
    eligible = {0}
    for i, p in enumerate(parts[1:], 1):
        try:
            mech.permissions(p, shapes[i], allowed, frozenset(), work)
            eligible.add(i)
        except ValueError as exc:
            if p.brick_type.part_id == "54200":
                rejected[str(exc)] += 1
    edges = set()
    for i in sorted(eligible):
        for j in sorted(eligible):
            if j <= i or not mech.intersects(shapes[i].bounds, shapes[j].bounds):
                continue
            try:
                edges.update(mech.pair_edges(i, j, dict(enumerate(parts)), shapes, work))
            except ValueError:
                continue
    reachable = {0}
    while True:
        expanded = reachable | {b for a, b in edges if a in reachable}
        if expanded == reachable:
            break
        reachable = expanded
    slope_ids = set(range(1 + len(conventional), len(parts)))
    forced = joint.solve(
        foundation, candidates, allowed, frozenset(), target, 5, require_slope=True
    )
    base = (stock("3024"),)
    witness_candidates = (stock("3024", z=1), stock("54200", z=2))
    witness_target = frozenset().union(
        *(joint.occupancy(p, mech.geometry(p)) for p in base + witness_candidates)
    )
    witness_allowed = np.ones((1, 1, 5), dtype=bool)
    rejected_witness = joint.solve(
        base,
        witness_candidates,
        witness_allowed,
        frozenset(),
        witness_target,
        3,
        fixed_selection=(False, True),
    )
    witness = joint.solve(
        base,
        witness_candidates,
        witness_allowed,
        frozenset(),
        witness_target,
        3,
        require_slope=True,
    )
    record = {
        "slope_generated": len(slopes),
        "slope_unary_rejections": dict(rejected),
        "slope_unary_eligible": len(slope_ids & eligible),
        "slope_with_potential_support": len({b for _, b in edges} & slope_ids),
        "slope_reachable": len(reachable & slope_ids),
        "slope_target_memberships": [
            len(joint.occupancy(parts[i], shapes[i]) & target) for i in sorted(slope_ids & eligible)
        ],
        "forced_incline": asdict(forced),
        "unsupported_witness": asdict(rejected_witness),
        "forced_witness": asdict(witness),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "diagnostics.json").write_text(
        json.dumps(record, indent=2, default=str), encoding="utf-8"
    )
    print(
        json.dumps(
            {
                k: v
                for k, v in record.items()
                if k not in ("forced_incline", "forced_witness", "unsupported_witness")
            },
            indent=2,
        )
    )
    print(
        "forced incline:", forced.status, forced.primary, len(forced.placements), forced.audit_error
    )
    print("witness:", rejected_witness.status, witness.status, witness.primary, witness.audit_error)


if __name__ == "__main__":
    main()
