"""Frozen matched left/right diagonal reconstruction experiments."""

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np

from app.conversion import iterative_reconstruction as engine
from app.conversion import specialised_reconstruction as stock
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.experimental_assembly import Work
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.v8_visuals import camera_for, rasterize
from app.conversion.v83_surface import ORTHOGRAPHIC_VIEWS, View
from scripts.run_catalogue_milestone_5a import surface_metrics
from scripts.run_catalogue_milestone_6a1 import authored_metrics


def diagonal_target(left: bool) -> np.ndarray:
    """Ideal quadrilateral, intentionally independent of authored wedge vertices."""
    polygon = ((0, 0), (1, 0), (2, 2), (0, 2)) if left else ((1, 0), (2, 0), (2, 2), (0, 2))
    vertices = np.asarray([(x + 2, y + 2, z) for z in (1, 2) for x, y in polygon])
    faces = (
        (0, 2, 1),
        (0, 3, 2),
        (4, 5, 6),
        (4, 6, 7),
        (0, 1, 5),
        (0, 5, 4),
        (1, 2, 6),
        (1, 6, 5),
        (2, 3, 7),
        (2, 7, 6),
        (3, 0, 4),
        (3, 4, 7),
    )
    return vertices[np.asarray(faces)] * (8, 8, 3.2)


def run(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=False)
    parts = tuple(
        BrickPlacement(PART_BY_ID["3022"], GridPosition(2, 2, z), 0, "black") for z in (0, 1)
    )
    allowed = np.ones((6, 6, 4), bool)
    protected = frozenset({(0, 0, 0)})
    baseline = np.concatenate([stock.placement_triangles(p) for p in parts])
    bounds = np.asarray(((0, 0, 0), (48, 48, 12.8)))
    fixtures = {}
    for left in (True, False):
        source = np.concatenate((stock.placement_triangles(parts[0]), diagonal_target(left)))
        views = {}
        for name, axes in ORTHOGRAPHIC_VIEWS.items():
            camera = camera_for(bounds, axes, 160)
            views[name] = View(camera, rasterize(source, camera), rasterize(baseline, camera))
        fixtures["left" if left else "right"] = (views,)
    output_data = {}
    for fixture_name, frames in fixtures.items():
        arms = {}
        for name, ids in (
            ("control", stock.ALL_REVIEWED_EXPERIMENTAL_IDS),
            ("treatment", stock.ALL_WEDGE_EXPERIMENTAL_IDS),
        ):
            result = engine.reconstruct(
                parts,
                allowed,
                (((2, 2, 1), False),),
                frames,
                8,
                admission=stock.Admission(frozenset(ids)),
                colour="black",
                protected=protected,
                single_transaction=True,
                candidate_experiment=engine.CandidateExperiment(),
            )
            audit = {"passed": False, "reason": "no validated state"}
            if result.state is not None:
                result.state.audit(8, Work())
                audit = {"passed": True, "components": len(result.state.groups)}
            arms[name] = {
                **result.record(),
                "generatedByIdentity": dict(Counter(c["partId"] for c in result.candidates)),
                "rejections": dict(
                    Counter(str(c["failure"]) for c in result.candidates if c["failure"])
                ),
                "startingPartCount": len(parts),
                "finalPartCount": len(result.placements),
                "nominalMetrics": surface_metrics(result.placements, frames),
                "authoredMetrics": authored_metrics(result.placements, frames),
                "independentFinalAudit": audit,
            }
        output_data[fixture_name] = arms
    payload = {
        "fixture": {
            "targets": "fixed mirrored ideal quadrilaterals, 2x2 by 1 plate",
            "frames": "five fixed orthographic views, 160 pixels",
            "grid": [6, 6, 4],
            "colour": "black",
            "protectedMicrocells": sorted(protected),
            "partCap": 8,
            "seed": [2, 2, 1],
            "protocol": "B1 defaults; one transaction",
        },
        "arms": output_data,
    }
    (output / "results.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    run(parser.parse_args().output)
