"""Frozen small offline controls for the M10B support experiment."""

import argparse
import json
from pathlib import Path

import numpy as np

from app.conversion import iterative_reconstruction as engine
from app.conversion import specialised_reconstruction as special
from app.conversion.experimental_assembly import Work
from app.conversion.v83_mechanics import AssemblyIndex
from scripts.run_catalogue_milestone_5a import evidence, stock, surface_metrics, target_prism

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "artifacts/catalog-expansion/milestone-10b/fixtures"


def diagonal() -> np.ndarray:
    # Independent triangular prism in stud/plate coordinates, at z=2..3.
    vertices = np.asarray([(0, 0, 2), (2, 0, 2), (0, 2, 2), (0, 0, 3), (2, 0, 3), (0, 2, 3)])
    faces = [(0, 2, 1), (3, 4, 5), (0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4), (2, 0, 3), (2, 3, 5)]
    return vertices[np.asarray(faces)] * (8, 8, 3.2)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    output = parser.parse_args().output
    output.mkdir(parents=True, exist_ok=False)
    definitions = {
        "wedge": {"part": "24299", "seed": [0, 0, 2], "target": "triangular prism"},
        "curved": {"part": "93606", "seed": [0, 0, 4], "target": "segmented convex profile"},
        "startingAssembly": ["3020 at (0,0,0)", "3020 at (0,0,1)"],
        "allowedShape": [4, 2, 8],
        "cap": 30,
    }
    (output / "freeze.json").write_text(json.dumps(definitions, indent=2) + "\n")
    parts = (stock("3020"), stock("3020", z=1))
    allowed = np.ones((4, 2, 8), bool)
    index = AssemblyIndex.build(parts, allowed, expanded=True)
    targets = {
        "wedge": diagonal(),
        "curved": target_prism(((0, 2), (1, 4), (2, 4.7), (3, 5), (4, 5)), 2) + (0, 0, 3.2),
    }
    foundation = np.concatenate([special.placement_triangles(p) for p in parts])
    for name in ("wedge", "curved"):
        definition = definitions[name]
        assert isinstance(definition, dict)
        frames = evidence(index, np.concatenate((foundation, targets[name])))
        for enabled in (False, True):
            result = engine.reconstruct(
                parts,
                allowed,
                ((tuple(definition["seed"]), False),),
                frames,
                30,
                admission=special.Admission(frozenset((definition["part"],))),
                single_transaction=True,
                support_aware=enabled,
            )
            audit = "no state"
            if result.state is not None:
                result.state.audit(30, Work())
                audit = "passed"
            record = {
                "result": result.record(),
                "audit": audit,
                "before": surface_metrics(parts, frames),
                "after": surface_metrics(result.placements, frames),
            }
            (output / f"{name}-{'treatment' if enabled else 'control'}.json").write_text(
                json.dumps(record, indent=2) + "\n"
            )
            print(name, enabled, result.stop, len(result.transactions), audit, flush=True)


if __name__ == "__main__":
    main()
