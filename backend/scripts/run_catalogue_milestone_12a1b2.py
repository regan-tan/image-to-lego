"""Run frozen dimension-matched conventional stock qualification fixtures."""

import json
import sys
from collections import Counter
from pathlib import Path
from time import perf_counter

import numpy as np

from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.experimental_assembly import Assembly, Work
from app.conversion.packing_v8 import EXPANDED_PART_IDS, pack_volume, structural_parts
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.v83_mechanics import envelope

FIXTURES = (
    (6, 1, 3),
    (8, 1, 3),
    (6, 2, 3),
    (8, 2, 3),
    (6, 1, 1),
    (8, 1, 1),
    (6, 2, 1),
    (8, 2, 1),
    (3, 1, 1),
)
CAP = 30
MAX_OPERATIONS = 2_000_000


def foundation() -> tuple[BrickPlacement, ...]:
    return tuple(
        BrickPlacement(PART_BY_ID[part], GridPosition(x, 0, z), 0, "black")
        for part, x, z in (
            ("3020", 0, 0),
            ("3020", 4, 0),
            ("3022", 0, 1),
            ("3020", 2, 1),
            ("3022", 6, 1),
        )
    )


def run(output: Path) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    baseline = tuple(p.part_id for p in structural_parts())
    frozen = {
        "fixtures": FIXTURES,
        "grid": [8, 2, 5],
        "targetOrigin": [0, 0, 2],
        "foundation": [
            [p.brick_type.part_id, p.position.x, p.position.y, p.position.z] for p in foundation()
        ],
        "permission": "foundation cells and target cells only",
        "protected": [],
        "color": "black",
        "partCap": CAP,
        "maxOperations": MAX_OPERATIONS,
        "volumeFirst": True,
        "candidateOrder": "descending volume, part ID, rotation",
        "R0": baseline,
        "R1": baseline + EXPANDED_PART_IDS,
    }
    (output / "protocol.json").write_text(json.dumps(frozen, indent=2) + "\n", encoding="utf-8")
    results = {}
    for length, width, height in FIXTURES:
        name = f"{length}x{width}x{height}"
        demand = np.zeros((8, 2, 5), bool)
        demand[:length, :width, 2 : 2 + height] = True
        permission = demand.copy()
        for part in foundation():
            permission[envelope(part)] = True
        arms = {}
        for configuration in ("historical", "expanded"):
            start = perf_counter()
            packed = pack_volume(
                demand,
                stock_configuration=configuration,
                color_key="black",
                max_parts=CAP,
                max_operations=MAX_OPERATIONS,
                permission=permission,
                volume_first=True,
                reserved=foundation(),
            )
            duration = perf_counter() - start
            bodies = np.zeros_like(demand)
            for part in packed.placements:
                bodies[envelope(part)] = True
            foundation_preserved = packed.constructed_reservations == foundation()
            subject = tuple(p for p in packed.placements if p not in foundation())
            audit = "passed"
            edges = []
            groups = []
            grounded = []
            try:
                assembly = Assembly.build(packed.placements, permission, frozenset(), CAP, Work())
                assembly.audit(CAP, Work())
                edges = sorted(assembly.edges)
                groups = [sorted(group) for group in assembly.groups]
                grounded = sorted(assembly.grounded)
            except ValueError as exc:
                audit = str(exc)
            arms[configuration] = {
                "targetCells": int(demand.sum()),
                "covered": int(np.count_nonzero(bodies & demand)),
                "missing": int(np.count_nonzero(demand & ~bodies)),
                "excess": int(np.count_nonzero(bodies & ~permission)),
                "subjectParts": len(subject),
                "foundationParts": len(packed.constructed_reservations),
                "totalParts": len(packed.placements),
                "subjectIdentities": dict(
                    sorted(Counter(p.brick_type.part_id for p in subject).items())
                ),
                "foundationPreserved": foundation_preserved,
                "audit": audit,
                "edges": edges,
                "groups": groups,
                "grounded": grounded,
                "operations": packed.operations,
                "seconds": duration,
                "termination": packed.stop_reason or "complete",
                "placements": [
                    {
                        "partId": p.brick_type.part_id,
                        "x": p.position.x,
                        "y": p.position.y,
                        "z": p.position.z,
                        "orientation": p.orientation_degrees,
                        "color": p.color,
                    }
                    for p in packed.placements
                ],
            }
        results[name] = arms
    (output / "results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    return results


if __name__ == "__main__":
    run(Path(sys.argv[1]))
