"""Export canonical assemblies and check the actual GLB against pinned source triangles."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

import numpy as np
import trimesh

from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.part_coordinates import ldraw_source_frame
from app.conversion.v8_inspection import canonical_glb_export
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY
from scripts.export_canonical_ldraw import (
    expanded_fixture,
    fixture,
    provenance_hashes,
    source_vertices,
)

# Covers six-decimal stud/plate asset rounding plus float32 GLB coordinates.
TOLERANCE_METERS = 3e-8


def readback(
    artifact: dict, scene: trimesh.Scene, ldraw_text: str | None = None
) -> tuple[dict, list]:
    placements = artifact["placements"]
    expected_nodes = {f"placement_{i:06d}" for i in range(len(placements))}
    if set(scene.graph.nodes_geometry) != expected_nodes:
        raise ValueError("GLB nodes do not match the ordered placement list.")
    records = None
    if ldraw_text is not None:
        records = [line.split() for line in ldraw_text.splitlines() if line.startswith("1 ")]
        if len(records) != len(placements):
            raise ValueError("LDraw record count differs from GLB placement count.")
    max_error = 0.0
    max_ldraw_error = 0.0
    counts = Counter()
    instances = []
    slopes = []
    bounds_min = np.full(3, np.inf)
    bounds_max = np.full(3, -np.inf)
    for index, row in enumerate(placements):
        node = f"placement_{index:06d}"
        transform, geometry_name = scene.graph[node]
        part = PART_BY_ID[row["partId"]]
        frame = ldraw_source_frame(part.part_id)
        color = REFINEMENT_COLORS_BY_KEY[row["color"]]
        if geometry_name != f"{part.part_id}__{color.ldraw_code}":
            raise ValueError(f"Incorrect geometry identity at {node}.")
        mesh = scene.geometry[geometry_name]
        vertices = np.asarray(mesh.vertices)
        faces = np.asarray(mesh.faces)
        if (
            not np.isfinite(vertices).all()
            or not np.isfinite(transform).all()
            or faces.ndim != 2
            or faces.shape[1] != 3
            or faces.min() < 0
            or faces.max() >= len(vertices)
        ):
            raise ValueError(f"Invalid GLB geometry at {node}.")
        raw = source_vertices(frame.ldraw_id)
        if len(vertices) != len(raw) or len(faces) * 3 != len(raw):
            raise ValueError(f"Unexpected authored mesh size at {node}.")
        expected_faces = np.arange(len(raw)).reshape(-1, 3)
        if frame.long_axis == "z":
            expected_faces = expected_faces[:, (0, 2, 1)]
        if not np.array_equal(faces, expected_faces):
            raise ValueError(f"Incorrect triangle indices or winding at {node}.")
        material = mesh.visual.material
        srgb = np.asarray(color.rgb, dtype=float) / 255
        linear = np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)
        rgba = np.append(np.rint(linear * 255), 255).astype(np.uint8)
        if (
            material.name != f"ldraw:{color.ldraw_code}"
            or not material.doubleSided
            or not np.array_equal(material.baseColorFactor, rgba)
        ):
            raise ValueError(f"Incorrect GLB material at {node}.")
        actual = vertices @ transform[:3, :3].T + transform[:3, 3]
        sx, sy, sz = raw.T
        ox, oy, oz = frame.ldraw_origin_in_part_local
        x = ox + (sx if frame.long_axis == "x" else sz) / 20
        y = oy + (sz if frame.long_axis == "x" else sx) / 20
        z = oz - sy / 8
        angle = row["orientationDegrees"]
        if angle == 90:
            x, y = y, part.length_studs - x
        elif angle == 180:
            x, y = part.length_studs - x, part.width_studs - y
        elif angle == 270:
            x, y = part.width_studs - y, x
        elif angle != 0:
            raise ValueError("Invalid quarter turn.")
        pos = row["position"]
        expected = np.column_stack(
            ((x + pos["x"]) * 0.008, (z + pos["z"]) * 0.0032, -(y + pos["y"]) * 0.008)
        )
        error = float(np.max(np.abs(actual - expected)))
        if error > TOLERANCE_METERS:
            raise ValueError(f"Incorrect source geometry or transform at {node}: {error} m.")
        max_error = max(error, max_error)
        if records is not None:
            fields = records[index]
            if (
                len(fields) != 15
                or fields[1] != str(color.ldraw_code)
                or fields[14] != f"{frame.ldraw_id}.dat"
            ):
                raise ValueError(f"LDraw source or colour mismatch at {node}.")
            matrix = np.array([float(v) for v in fields[5:14]]).reshape(3, 3)
            offset = np.array([float(v) for v in fields[2:5]])
            ldraw = raw @ matrix.T + offset
            ldraw_glb = ldraw[:, (0, 1, 2)] * (0.0004, -0.0004, -0.0004)
            ldraw_error = float(np.max(np.abs(actual - ldraw_glb)))
            if ldraw_error > TOLERANCE_METERS:
                raise ValueError(f"LDraw and GLB geometry differ at {node}.")
            max_ldraw_error = max(ldraw_error, max_ldraw_error)
        lo, hi = actual.min(axis=0), actual.max(axis=0)
        bounds_min = np.minimum(bounds_min, lo)
        bounds_max = np.maximum(bounds_max, hi)
        counts[(part.part_id, color.color_id)] += 1
        entry = {
            "index": index,
            "node": node,
            "geometry": geometry_name,
            "partId": part.part_id,
            "sourceId": frame.ldraw_id,
            "colorId": color.color_id,
            "maxVertexErrorMeters": error,
        }
        instances.append(entry)
        if part.part_id == "3039":
            slopes.append(
                {
                    **entry,
                    "anchor": pos,
                    "rotation": angle,
                    "boundsMeters": [lo.tolist(), hi.tolist()],
                }
            )
    return (
        {
            "placementCount": len(instances),
            "nodeCount": len(scene.graph.nodes_geometry),
            "geometryCount": len(scene.geometry),
            "partColorGroups": len(counts),
            "maxVertexErrorMeters": max_error,
            "toleranceMeters": TOLERANCE_METERS,
            "maxLdrawDifferenceMeters": max_ldraw_error if records is not None else None,
            "boundsMeters": [bounds_min.tolist(), bounds_max.tolist()],
            "slope3039": slopes,
        },
        instances,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--artifact", type=Path)
    group.add_argument("--fixture", action="store_true")
    group.add_argument("--expanded-fixture", action="store_true")
    parser.add_argument("--provenance", type=Path)
    parser.add_argument("--result", type=Path)
    parser.add_argument("--ldraw", type=Path)
    args = parser.parse_args()
    if bool(args.provenance) != bool(args.result) or (
        (args.fixture or args.expanded_fixture) and args.provenance
    ):
        parser.error("Provide provenance and result together for a saved artifact.")
    input_bytes = args.artifact.read_bytes() if args.artifact else None
    artifact = (
        json.loads(input_bytes)
        if input_bytes
        else (expanded_fixture() if args.expanded_fixture else fixture())
    )
    provenance_hash = result_hash = None
    if args.provenance:
        provenance_hash, result_hash = provenance_hashes(artifact, args.provenance, args.result)
    glb = canonical_glb_export(artifact)
    args.output.mkdir(parents=True, exist_ok=False)
    path = args.output / ("fixture.glb" if args.fixture or args.expanded_fixture else "duck.glb")
    path.write_bytes(glb)
    scene = trimesh.load(path, file_type="glb", force="scene", process=False)
    ldraw_bytes = args.ldraw.read_bytes() if args.ldraw else None
    report, instances = readback(
        artifact, scene, ldraw_bytes.decode("utf-8") if ldraw_bytes else None
    )
    manifest = {
        "representation": artifact["metadata"]["placementRepresentation"],
        "inputSha256": hashlib.sha256(input_bytes).hexdigest() if input_bytes else None,
        "resultSha256": result_hash,
        "provenanceSha256": provenance_hash,
        "ldrawSha256": hashlib.sha256(ldraw_bytes).hexdigest() if ldraw_bytes else None,
        "glbSha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "glbBytes": path.stat().st_size,
        "instances": instances,
    }
    for name, value in (("export-manifest.json", manifest), ("glb-readback.json", report)):
        (args.output / name).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
