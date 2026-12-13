"""Independently rasterize original pinned sources in frozen evaluation cameras."""

import argparse
import json
from pathlib import Path

import numpy as np

from app.conversion.core import Axis
from app.conversion.geometry_first_v8 import prepare_source
from app.conversion.v8_visuals import rasterize
from app.conversion.v85_foundation import FOUNDATION_HEIGHT
from scripts.replay_independent_baseline import load_baseline


def verify_model(seal: dict, model: str) -> dict:
    summary, _, _, groups = load_baseline(seal, model)
    source = prepare_source(
        Path(seal["models"][model]["source"]).read_bytes(), up_axis=Axis.Y, width_studs=32
    )
    triangles = source.vertices_mm[source.faces] + np.asarray((0.0, 0.0, FOUNDATION_HEIGHT * 3.2))
    verified = []
    for group in groups:
        for key, view in group.items():
            if view.camera.clip_mm is not None or view.camera.distance is not None:
                raise ValueError(f"unexpected projection or clipping: {key}")
            rebuilt = rasterize(triangles, view.camera)
            saved = view.source
            if not (
                np.array_equal(rebuilt.visible, saved.visible)
                and np.array_equal(rebuilt.face, saved.face)
                and np.array_equal(rebuilt.depth, saved.depth)
                and np.array_equal(rebuilt.weights, saved.weights)
            ):
                raise ValueError(f"source frame differs: {key}")
            verified.append(key)
    if len(verified) != 20:
        raise ValueError("incorrect frame count")
    return {
        "model": model,
        "status": "passed",
        "frames": verified,
        "comparison": "exact depth including -inf, visible, face, barycentric weights",
        "baseline": summary,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seal", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    seal = json.loads(args.seal.read_text(encoding="utf-8-sig"))
    args.output.mkdir(parents=True, exist_ok=False)
    for model in seal["models"]:
        try:
            result = verify_model(seal, model)
        except Exception as error:
            result = {
                "model": model,
                "status": "blocked",
                "reason": f"{type(error).__name__}: {error}",
            }
        (args.output / f"{model}.json").write_text(
            json.dumps(result, indent=2) + "\n", encoding="utf-8"
        )
        print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
