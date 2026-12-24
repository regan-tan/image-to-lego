"""Generate audited M12C.2 mechanical fixtures and canonical export readbacks."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
import trimesh

from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.experimental_artifact import adapt_experimental_poses
from app.conversion.experimental_assembly import Assembly, Work
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.part_coordinates import PartLocalFrame, rotate_part_local
from app.conversion.v8_inspection import canonical_glb_export
from app.conversion.v8_outputs import canonical_ldraw_export
from scripts.export_canonical_glb import readback as glb_readback
from scripts.export_canonical_ldraw import readback as ldraw_readback

IDS = ("3070b", "6141", "3062b", "30357")
TURNS = (0, 90, 180, 270)


def part(key, x=1, y=1, z=1, angle=0):
    return BrickPlacement(PART_BY_ID[key], GridPosition(x, y, z), angle, "black")


def fixture(key, angle):
    subject = part(key, angle=angle)
    if key == "30357":
        # Exercise every reviewed contact without a ninth fictitious support.
        frame = PartLocalFrame(3, 3, 1)
        centres = [(x + 0.5, y + 0.5, 0) for x in range(3) for y in range(3) if (x, y) != (2, 2)]
        cells = [rotate_part_local(p, frame, angle) for p in centres]
        bases = tuple(part("3024", int(x) + 1, int(y) + 1, 0) for x, y, _ in cells)
        caps = tuple(part("3024", int(x) + 1, int(y) + 1, 2) for x, y, _ in cells)
        return (*bases, subject, *caps)
    base = part("3024", z=0)
    if key == "3070b":
        return base, subject
    return base, subject, part("3024", z=1 + subject.brick_type.height_plates)


def save(path, payload):
    with path.open("x", encoding="utf-8") as file:
        json.dump(payload, file, indent=2)
        file.write("\n")


def qualify(output, *, part_ids=IDS, make_fixture=fixture):
    output.mkdir(parents=True, exist_ok=False)
    summary = {}
    for key in part_ids:
        for angle in TURNS:
            name = f"{key}-{angle}"
            directory = output / name
            directory.mkdir()
            parts = make_fixture(key, angle)
            allowed = np.ones((8, 8, 10), bool)
            work = Work()
            assembly = Assembly.build(parts, allowed, frozenset(), len(parts), work)
            audit_work = Work()
            assembly.audit(len(parts), audit_work)
            if len(assembly.groups) != 1 or len(assembly.grounded) != len(parts):
                raise ValueError(f"Grounding failed: {name}")
            poses = [
                {
                    "partId": p.brick_type.part_id,
                    "position": [p.position.x, p.position.y, p.position.z],
                    "rotation": p.orientation_degrees,
                    "colour": p.color,
                }
                for p in parts
            ]
            source = directory / "poses.json"
            save(source, poses)
            digest = sha256(source.read_bytes()).hexdigest()
            audit = {
                "status": "passed",
                "grounded": sorted(assembly.grounded),
                "edges": sorted(assembly.edges),
                "groups": [sorted(g) for g in assembly.groups],
                "buildWork": dict(work.counts),
                "auditWork": dict(audit_work.counts),
            }
            save(
                directory / "provenance.json",
                {"poses": poses, "sourceSha256": digest, "audit": audit},
            )
            artifact = adapt_experimental_poses(poses, digest)
            save(directory / "canonical-artifact.json", artifact)
            ldraw = canonical_ldraw_export(artifact)
            with (directory / "model.ldr").open("x", encoding="utf-8", newline="\n") as file:
                file.write(ldraw)
            glb = canonical_glb_export(artifact)
            with (directory / "model.glb").open("xb") as file:
                file.write(glb)
            scene = trimesh.load(
                directory / "model.glb", file_type="glb", force="scene", process=False
            )
            ldraw_report = ldraw_readback(artifact, ldraw)
            glb_report, instances = glb_readback(artifact, scene, ldraw)
            save(
                directory / "export-readback.json",
                {"ldraw": ldraw_report, "glb": glb_report, "instances": instances},
            )
            summary[name] = {
                "partCount": len(parts),
                "audit": audit,
                "ldraw": ldraw_report,
                "glb": glb_report,
            }
    save(output / "fixtures.json", summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    qualify(parser.parse_args().output)
