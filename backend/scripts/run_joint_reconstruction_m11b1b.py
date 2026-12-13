"""Frozen small-grid M11B.1B comparisons; opt-in, offline experiment."""

import json
import math
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
from time import monotonic

import numpy as np

from app.conversion import joint_reconstruction as joint
from scripts.run_catalogue_milestone_5a import stock

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts/catalog-expansion/milestone-11b/m11b1b"
CONVENTIONAL = (
    "3001",
    "3002",
    "3003",
    "3010",
    "3622",
    "3004",
    "3020",
    "3021",
    "3022",
    "3710",
    "3005",
    "3623",
    "3023",
    "3024",
)
SPECIALISED = ("54200", "3039", "3298", "93606", "24299", "24307")
DOMAIN = (4, 2, 4)
CAP = 8


def candidates(ids: tuple[str, ...]) -> tuple:
    result = []
    for key in ids:
        part = stock(key).brick_type
        angles = (
            (0, 90, 180, 270)
            if key in SPECIALISED
            else ((0,) if part.length_studs == part.width_studs else (0, 90))
        )
        for angle in angles:
            length, width = (
                (part.length_studs, part.width_studs)
                if angle in (0, 180)
                else (part.width_studs, part.length_studs)
            )
            for x in range(DOMAIN[0] - length + 1):
                for y in range(DOMAIN[1] - width + 1):
                    for z in range(1, DOMAIN[2] - part.height_plates + 1):
                        result.append(stock(key, x=x, y=y, z=z, angle=angle))
    return tuple(result)


def target(name: str) -> frozenset[tuple[int, int, int]]:
    cells = set()
    for ix in range(DOMAIN[0] * 4):
        for iy in range(DOMAIN[1] * 4):
            x, y = (ix + 0.5) / 4, (iy + 0.5) / 4
            for iz in range(DOMAIN[2] * 4):
                z = (iz + 0.5) / 4
                roofs = {
                    "incline": 1 + 0.625 * x,
                    "curve": 1 + 2.5 * math.sqrt(max(0.0, 1 - ((x - 4) / 4) ** 2)),
                    "diagonal": 3.0 if x + y < 4 else 1.0,
                    "flat": 3.0,
                }
                if z < roofs[name]:
                    cells.add((ix, iy, iz))
    return frozenset(cells)


def main() -> None:
    conventional = candidates(CONVENTIONAL)
    expanded = conventional + candidates(SPECIALISED)
    foundation = (stock("3020"),)
    allowed = np.ones(DOMAIN, bool)
    protocol = {
        "domain": DOMAIN,
        "cap": CAP,
        "foundation": joint.identity(foundation[0]),
        "conventional": [joint.identity(p) for p in conventional],
        "specialised": [joint.identity(p) for p in expanded[len(conventional) :]],
        "targets": {
            name: sorted(target(name)) for name in ("incline", "curve", "diagonal", "flat")
        },
        "sampling": "quarter-stud, quarter-plate centres",
        "protected": [],
        "solver_seconds": joint.SOLVER_SECONDS,
        "candidate_limit": joint.MAX_CANDIDATES,
    }
    encoded = json.dumps(protocol, sort_keys=True, separators=(",", ":")).encode()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "protocol.json").write_bytes(encoded)
    digest = sha256(encoded).hexdigest()
    records = []
    for name in ("incline", "curve", "diagonal", "flat"):
        for arm, universe in (("J0", conventional), ("J1", expanded)):
            started = monotonic()
            result = joint.solve(foundation, universe, allowed, frozenset(), target(name), CAP)
            records.append(
                {
                    "fixture": name,
                    "arm": arm,
                    "protocol_sha256": digest,
                    "candidate_counts": dict(Counter(p.brick_type.part_id for p in universe)),
                    "total_seconds": monotonic() - started,
                    **asdict(result),
                }
            )
            (OUT / "results.json").write_text(
                json.dumps(records, indent=2, default=str), encoding="utf-8"
            )
            print(
                name,
                arm,
                len(universe),
                result.status,
                result.primary,
                result.audit_error,
                result.incomplete_reason,
                flush=True,
            )


if __name__ == "__main__":
    main()
