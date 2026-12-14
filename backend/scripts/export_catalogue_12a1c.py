"""Audit and export the saved M12A.1B.2 expanded-stock assemblies."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.experimental_artifact import adapt_experimental_poses
from app.conversion.experimental_assembly import Assembly, Work
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.v8_inspection import canonical_glb_export
from app.conversion.v8_outputs import canonical_ldraw_export
from app.conversion.v83_mechanics import envelope
from scripts.export_canonical_glb import readback as glb_readback
from scripts.export_canonical_ldraw import readback as ldraw_readback
from scripts.run_catalogue_milestone_12a1b2 import foundation


def run(source: Path, output: Path) -> None:
    source_bytes = source.read_bytes()
    saved = json.loads(source_bytes)
    source_hash = hashlib.sha256(source_bytes).hexdigest()
    output.mkdir(parents=True, exist_ok=False)
    summary = {}
    for name, arms in saved.items():
        if name == "3x1x1":
            continue
        length, width, height = (int(v) for v in name.split("x"))
        arm = arms["expanded"]
        poses = [
            {
                "partId": p["partId"],
                "position": [p["x"], p["y"], p["z"]],
                "rotation": p["orientation"],
                "colour": p["color"],
            }
            for p in arm["placements"]
        ]
        placements = tuple(
            BrickPlacement(
                PART_BY_ID[p["partId"]], GridPosition(*p["position"]), p["rotation"], p["colour"]
            )
            for p in poses
        )
        allowed = np.zeros((8, 2, 5), dtype=bool)
        allowed[:length, :width, 2 : 2 + height] = True
        if placements[:5] != foundation():
            raise ValueError(f"Foundation differs from frozen protocol: {name}")
        for placement in foundation():
            allowed[envelope(placement)] = True
        if not arm["foundationPreserved"] or arm["audit"] != "passed":
            raise ValueError(f"Saved qualification was not complete: {name}")
        assembly = Assembly.build(placements, allowed, frozenset(), 30, Work())
        assembly.audit(30, Work())
        artifact = adapt_experimental_poses(poses, source_hash)
        directory = output / name
        directory.mkdir()
        (directory / "canonical-artifact.json").write_text(
            json.dumps(artifact, indent=2) + "\n", encoding="utf-8"
        )
        ldraw = canonical_ldraw_export(artifact)
        (directory / "model.ldr").write_text(ldraw, encoding="utf-8", newline="\n")
        ldraw_report = ldraw_readback(artifact, ldraw)
        glb_path = directory / "model.glb"
        glb_path.write_bytes(canonical_glb_export(artifact))
        scene = trimesh.load(glb_path, file_type="glb", force="scene", process=False)
        glb_report, _ = glb_readback(artifact, scene, ldraw)
        summary[name] = {
            "inputSha256": source_hash,
            "audit": "passed",
            "parts": len(poses),
            "edges": sorted(assembly.edges),
            "ldraw": ldraw_report,
            "glb": glb_report,
        }
    (output / "backend-reconciliation.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run(args.source, args.output)
