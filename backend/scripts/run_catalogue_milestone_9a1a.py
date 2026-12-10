"""Matched round-plate reconstruction with an independently specified target."""

import argparse
import json
from collections import Counter
from math import cos, pi, sin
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


def target_cylinder() -> np.ndarray:
    """32-sided target, specified in millimetres independently of part geometry."""
    count = 32
    points = np.asarray(
        [
            (24 + 8 * cos(2 * pi * i / count), 24 + 8 * sin(2 * pi * i / count), z)
            for z in (3.2, 6.4)
            for i in range(count)
        ]
    )
    faces = []
    for i in range(1, count - 1):
        faces.extend(((0, i + 1, i), (count, count + i, count + i + 1)))
    for i in range(count):
        j = (i + 1) % count
        faces.extend(((i, j, count + j), (i, count + j, count + i)))
    return points[np.asarray(faces)]


def run(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=False)
    parts = tuple(
        BrickPlacement(PART_BY_ID["3022"], GridPosition(2, 2, z), 0, "yellow") for z in (0, 1)
    )
    allowed = np.ones((6, 6, 4), dtype=bool)
    source = np.concatenate((stock.placement_triangles(parts[0]), target_cylinder()))
    baseline = np.concatenate([stock.placement_triangles(p) for p in parts])
    bounds = np.asarray(((0, 0, 0), (48, 48, 12.8)))
    views = {}
    for name, axes in ORTHOGRAPHIC_VIEWS.items():
        camera = camera_for(bounds, axes, 160)
        views[name] = View(camera, rasterize(source, camera), rasterize(baseline, camera))
    frames = (views,)
    protected = frozenset({(0, 0, 0)})
    arms = {}
    for name, ids in (
        ("control", stock.EXPERIMENTAL_IDS),
        ("treatment", stock.ALL_EXPERIMENTAL_IDS),
    ):
        result = engine.reconstruct(
            parts,
            allowed,
            (((2, 2, 1), False),),
            frames,
            8,
            admission=stock.Admission(frozenset(ids)),
            colour="yellow",
            protected=protected,
            single_transaction=True,
        )
        audit = {"passed": False, "reason": "no validated state"}
        if result.state is not None:
            result.state.audit(8, Work())
            audit = {"passed": True, "components": len(result.state.groups)}
        arms[name] = {
            **result.record(),
            "startingPartCount": len(parts),
            "finalPartCount": len(result.placements),
            "surviving4032": sum(p.brick_type.part_id == "4032" for p in result.placements),
            "rejections": dict(
                Counter(str(c["failure"]) for c in result.candidates if c["failure"])
            ),
            "nominalMetrics": surface_metrics(result.placements, frames),
            "authoredMetrics": authored_metrics(result.placements, frames),
            "independentFinalAudit": audit,
        }
    payload = {
        "fixture": {
            "target": "32-sided radius 8 mm, height 3.2 mm above 2x2 plate",
            "frames": "fixed six orthographic views, 160 pixels",
            "grid": [6, 6, 4],
            "colour": "yellow",
            "protectedMicrocells": sorted(protected),
            "partCap": 8,
            "seed": [2, 2, 1],
            "candidateProtocol": "B0 defaults; single transaction",
        },
        "baselineNominalMetrics": surface_metrics(parts, frames),
        "baselineAuthoredMetrics": authored_metrics(parts, frames),
        "arms": arms,
    }
    (output / "results.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    run(parser.parse_args().output)
