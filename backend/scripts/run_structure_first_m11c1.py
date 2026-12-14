"""Bounded offline Boom Box handle recovery using the sealed M11A baseline."""

import argparse
import json
from pathlib import Path
from time import monotonic

import numpy as np

from app.conversion.core import GridSize
from app.conversion.geometry_first_v8 import SourceGeometry, classify_volume
from scripts.replay_independent_baseline import load_baseline

ROOT = Path(__file__).resolve().parents[2]
SEAL = ROOT / "artifacts/catalog-expansion/milestone-11a/m11a1d-corpus-seal.json"
BASE = ROOT / "artifacts/catalog-expansion/milestone-11a/m11a1d-baselines-01/BoomBox"


def handle_faces(vertices: np.ndarray, faces: np.ndarray) -> np.ndarray:
    """Identify the unique 1,168-face connected source component, not LEGO parts."""
    _, mapping = np.unique(vertices, axis=0, return_inverse=True)
    mapped = mapping[faces]
    parent = np.arange(int(mapping.max()) + 1)

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = int(parent[i])
        return i

    for face in mapped:
        root = find(int(face[0]))
        for vertex in face[1:]:
            parent[find(int(vertex))] = root
    groups: dict[int, list[int]] = {}
    for i, face in enumerate(mapped):
        groups.setdefault(find(int(face[0])), []).append(i)
    matches = [indices for indices in groups.values() if len(indices) == 1168]
    if len(matches) != 1:
        raise ValueError("handle source component is not unique")
    return faces[np.asarray(matches[0])]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    started = monotonic()
    seal = json.loads(SEAL.read_text(encoding="utf-8-sig"))
    summary, state, _, _ = load_baseline(seal, "BoomBox")
    with np.load(BASE / "source-geometry.npz", allow_pickle=False) as source:
        vertices, faces = source["vertices"], source["faces"]
    selected = handle_faces(vertices, faces)
    handle = SourceGeometry(vertices, faces, selected, GridSize(32, 33, 79), False, {})
    volume = classify_volume(handle, 16_000_000)
    with np.load(BASE / "masks.npz", allow_pickle=False) as masks:
        target, shell, reinforcement, permission, cavity = (
            masks[k] for k in ("target", "shell", "reinforcement", "permission", "cavity")
        )
        feature = volume.target | volume.observed_surface
        occupied = np.zeros(target.shape, dtype=bool)
        for shape in state.shapes.values():
            for x, y, z in shape.coverage:
                x, y, z = x // 4, y // 4, z // 4 - 2
                if (
                    0 <= x < target.shape[0]
                    and 0 <= y < target.shape[1]
                    and 0 <= z < target.shape[2]
                ):
                    occupied[x, y, z] = True
        bounds = np.stack(
            (vertices[selected].min(axis=(0, 1)), vertices[selected].max(axis=(0, 1)))
        )
        trace = {
            "componentTriangles": len(selected),
            "boundsMmUnlifted": bounds.tolist(),
            "featureCells": int(feature.sum()),
            "componentTarget": int(volume.target.sum()),
            "componentObservedSurface": int(volume.observed_surface.sum()),
            "globalTarget": int((feature & target).sum()),
            "shell": int((feature & shell).sum()),
            "reinforcement": int((feature & reinforcement).sum()),
            "permitted": int((feature & permission).sum()),
            "cavity": int((feature & cavity).sum()),
            "occupied": int((feature & occupied).sum()),
            "featureTargetCovered": int((feature & target & occupied).sum()),
            "featureTargetMissing": int((feature & target & ~occupied).sum()),
            "elapsedSeconds": monotonic() - started,
            "baseline": summary,
        }
        np.savez_compressed(
            args.output / "feature.npz",
            feature=feature,
            component_target=volume.target,
            observed=volume.observed_surface,
            occupied=occupied,
            faces=selected,
        )
    (args.output / "trace.json").write_text(json.dumps(trace, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in trace.items() if k != "baseline"}, indent=2), flush=True)


if __name__ == "__main__":
    main()
