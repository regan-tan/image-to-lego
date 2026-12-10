"""Matched 93606 experiment against an independently specified curved target."""

import argparse
import json
from collections import Counter
from math import sqrt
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


def target_curve() -> np.ndarray:
    """A sampled ideal arc and independently specified stepped bottom, in mm."""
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
    triangles = []
    for i in range(16):
        left, right = i / 4, (i + 1) / 4
        if left < 2:
            bottom = 0
        elif left < 3:
            bottom = 1
        else:
            bottom = 2

        def roof(x: float) -> float:
            return 3 - 18.5 * (1 - sqrt(1 - ((4 - x) / 8) ** 2))

        vertices = np.asarray(
            [
                (1 + left, 2, 1 + bottom),
                (1 + right, 2, 1 + bottom),
                (1 + right, 2, 1 + roof(right)),
                (1 + left, 2, 1 + roof(left)),
                (1 + left, 4, 1 + bottom),
                (1 + right, 4, 1 + bottom),
                (1 + right, 4, 1 + roof(right)),
                (1 + left, 4, 1 + roof(left)),
            ]
        ) * (8, 8, 3.2)
        triangles.extend(vertices[np.asarray(faces)])
    return np.asarray(triangles)


def run(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=False)
    parts = (
        BrickPlacement(PART_BY_ID["3022"], GridPosition(1, 2, 0), 0, "black"),
        BrickPlacement(PART_BY_ID["3003"], GridPosition(1, 2, 1), 0, "black"),
    )
    allowed = np.ones((7, 7, 6), bool)
    protected = frozenset({(0, 0, 0)})
    source = np.concatenate((stock.placement_triangles(parts[0]), target_curve()))
    baseline = np.concatenate([stock.placement_triangles(p) for p in parts])
    bounds = np.asarray(((0, 0, 0), (56, 56, 19.2)))
    views = {}
    for name, axes in ORTHOGRAPHIC_VIEWS.items():
        camera = camera_for(bounds, axes, 160)
        views[name] = View(camera, rasterize(source, camera), rasterize(baseline, camera))
    frames = (views,)
    arms = {}
    for name, ids in (
        ("control", stock.ALL_EXPERIMENTAL_IDS),
        ("treatment", stock.ALL_REVIEWED_EXPERIMENTAL_IDS),
    ):
        result = engine.reconstruct(
            parts,
            allowed,
            (((1, 2, 3), False),),
            frames,
            12,
            admission=stock.Admission(frozenset(ids)),
            colour="black",
            protected=protected,
            single_transaction=True,
        )
        audit = {"passed": False, "reason": "no validated state"}
        if result.state is not None:
            result.state.audit(12, Work())
            audit = {"passed": True, "components": len(result.state.groups)}
        arms[name] = {
            **result.record(),
            "startingPartCount": len(parts),
            "finalPartCount": len(result.placements),
            "surviving93606": sum(p.brick_type.part_id == "93606" for p in result.placements),
            "rejections": dict(
                Counter(str(c["failure"]) for c in result.candidates if c["failure"])
            ),
            "nominalMetrics": surface_metrics(result.placements, frames),
            "authoredMetrics": authored_metrics(result.placements, frames),
            "independentFinalAudit": audit,
        }
    payload = {
        "fixture": {
            "target": "16-segment ideal arc, 4x2 studs, 3 plates, stepped underside",
            "frames": "five fixed orthographic 160-pixel views",
            "grid": [7, 7, 6],
            "colour": "black",
            "protectedMicrocells": sorted(protected),
            "partCap": 12,
            "seed": [1, 2, 3],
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
