"""Export and independently read back offline canonical upright assemblies."""

import argparse
import hashlib
import json
from collections import Counter
from functools import lru_cache
from pathlib import Path

import numpy as np

from app.conversion.experimental_artifact import adapt_experimental_poses
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.part_coordinates import ldraw_source_frame
from app.conversion.v8_outputs import canonical_ldraw_export
from app.conversion.v88_migration import raw_triangles

ROOT = Path(__file__).resolve().parents[2]
LIBRARY = ROOT / "part_geometry" / "ldraw_source"
TOLERANCE_LDU = 1e-8


@lru_cache
def source_vertices(source_id: str) -> np.ndarray:
    return raw_triangles(LIBRARY, source_id).reshape(-1, 3)


def readback(artifact: dict, text: str) -> dict:
    """Reconstruct each source mesh from the actual records and compare world vertices.

    The oracle uses direct scalar source-coordinate and quarter-turn equations,
    independently of the writer's matrix composition and translation helper.
    """
    records = [line.split() for line in text.splitlines() if line.startswith("1 ")]
    placements = artifact["placements"]
    if len(records) != len(placements):
        raise ValueError("Type-1 record count differs from input placements.")
    max_error = 0.0
    per_part = {}
    quantities = Counter()
    slopes = []
    for index, (row, fields) in enumerate(zip(placements, records, strict=True)):
        if len(fields) != 15:
            raise ValueError(f"Invalid type-1 record {index}.")
        part = PART_BY_ID[row["partId"]]
        frame = ldraw_source_frame(part.part_id)
        if fields[14] != f"{frame.ldraw_id}.dat" or fields[1] != row["colorId"].split(":")[1]:
            raise ValueError(f"Source or colour mismatch at placement {index}.")
        translation = np.array([float(v) for v in fields[2:5]])
        matrix = np.array([float(v) for v in fields[5:14]]).reshape(3, 3)
        if not np.isfinite(matrix).all() or not np.isfinite(translation).all():
            raise ValueError(f"Non-finite pose at placement {index}.")
        if not np.array_equal(matrix @ matrix.T, np.eye(3)):
            raise ValueError(f"Non-orthogonal pose at placement {index}.")
        determinant = round(float(np.linalg.det(matrix)))
        if determinant != (1 if frame.long_axis == "x" else -1):
            raise ValueError(f"Wrong handedness at placement {index}.")
        vertices = source_vertices(frame.ldraw_id)
        actual = vertices @ matrix.T + translation
        ox, oy, oz = frame.ldraw_origin_in_part_local
        sx, sy, sz = vertices.T
        x = ox * 20 + (sx if frame.long_axis == "x" else sz)
        y = oy * 20 + (sz if frame.long_axis == "x" else sx)
        z = oz * 8 - sy
        length, width = part.length_studs * 20, part.width_studs * 20
        angle = row["orientationDegrees"]
        if angle == 90:
            x, y = y, length - x
        elif angle == 180:
            x, y = length - x, width - y
        elif angle == 270:
            x, y = width - y, x
        elif angle != 0:
            raise ValueError("Unsupported quarter turn.")
        pos = row["position"]
        expected = np.column_stack((x + 20 * pos["x"], -z - 8 * pos["z"], y + 20 * pos["y"]))
        error = float(np.max(np.abs(actual - expected)))
        if error > TOLERANCE_LDU:
            raise ValueError(f"Source geometry mismatch at placement {index}: {error} LDU.")
        # Basis probes also verify matrix columns if the source mesh is degenerate.
        if np.linalg.matrix_rank(vertices - vertices[0]) != 3:
            raise ValueError(f"Source geometry lacks three-dimensional extent: {frame.ldraw_id}.")
        max_error = max(max_error, error)
        entry = per_part.setdefault(part.part_id, {"count": 0, "source": frame.ldraw_id})
        entry["count"] += 1
        quantities[(frame.ldraw_id, fields[1])] += 1
        if part.part_id == "3039":
            slopes.append(
                {
                    "index": index,
                    "anchor": pos,
                    "rotation": angle,
                    "color": fields[1],
                    "source": fields[14],
                    "translationLdu": translation.tolist(),
                    "matrix": matrix.tolist(),
                    "boundsLdu": [actual.min(axis=0).tolist(), actual.max(axis=0).tolist()],
                    "sourceLandmarkLdu": vertices[0].tolist(),
                    "worldLandmarkLdu": actual[0].tolist(),
                    "maxVertexErrorLdu": error,
                }
            )
    return {
        "type1Count": len(records),
        "orderedRecordsReconciled": len(records),
        "maxVertexErrorLdu": max_error,
        "toleranceLdu": TOLERANCE_LDU,
        "lduMillimeters": 0.4,
        "identities": per_part,
        "sourceColorQuantities": [
            {"source": source, "color": color, "quantity": quantity}
            for (source, color), quantity in sorted(quantities.items())
        ],
        "slope3039": slopes,
    }


def fixture() -> dict:
    identities = ["3001", "3020", "3023", "4286", "3040b", "11477", "54200", "3039", "3298"]
    poses = [
        {
            "partId": part,
            "position": [2 + i * 5, 3 + q * 5, 4],
            "rotation": q * 90,
            "colour": "black" if i % 2 else "white",
        }
        for i, part in enumerate(identities)
        for q in range(4)
    ]
    return adapt_experimental_poses(poses, "0" * 64)


def expanded_fixture() -> dict:
    """Coordinate demonstration only, with reviewed colours and no assembly claim."""
    poses = [
        {
            "partId": part,
            "position": [2 + index * 6, 3 + turn * 5, 4],
            "rotation": turn * 90,
            "colour": "yellow" if part == "4032" else "black",
        }
        for index, part in enumerate(("4032", "93606", "24299", "24307"))
        for turn in range(4)
    ]
    return adapt_experimental_poses(poses, "0" * 64)


def provenance_hashes(artifact: dict, provenance_path: Path, result_path: Path) -> tuple[str, str]:
    provenance_bytes = provenance_path.read_bytes()
    provenance = json.loads(provenance_bytes)
    result_hash = hashlib.sha256(result_path.read_bytes()).hexdigest()
    if provenance["inputSha256"] != result_hash:
        raise ValueError("Saved result does not match provenance.")
    if artifact["metadata"]["sourceSha256"] != provenance["baselineHashes"]["source"]:
        raise ValueError("Artifact source does not match provenance.")
    saved_result = json.loads(result_path.read_bytes())
    if "fixture" in saved_result and "arms" in saved_result:
        from scripts.export_m9a_fixture import adapt_fixture

        if "expectedPart" not in provenance:
            raise ValueError("Accepted fixture audit provenance is missing.")
        expected_artifact, expected_provenance = adapt_fixture(
            result_path.read_bytes(), provenance["expectedPart"]
        )
        if artifact != expected_artifact or provenance != expected_provenance:
            raise ValueError("Accepted fixture artifact or audit provenance does not match result.")
    return hashlib.sha256(provenance_bytes).hexdigest(), result_hash


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--artifact", type=Path)
    group.add_argument("--fixture", action="store_true")
    group.add_argument("--expanded-fixture", action="store_true")
    parser.add_argument("--provenance", type=Path)
    parser.add_argument("--result", type=Path)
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
    provenance_hash = None
    result_hash = None
    if args.provenance:
        provenance_hash, result_hash = provenance_hashes(artifact, args.provenance, args.result)
    text = canonical_ldraw_export(artifact)
    args.output.mkdir(parents=True, exist_ok=False)
    ldraw_path = args.output / (
        "fixture.ldr" if args.fixture or args.expanded_fixture else "duck.ldr"
    )
    ldraw_path.write_text(text, encoding="utf-8", newline="\n")
    report = readback(artifact, ldraw_path.read_text(encoding="utf-8"))
    output_hash = hashlib.sha256(ldraw_path.read_bytes()).hexdigest()
    manifest = {
        "representation": artifact["metadata"]["placementRepresentation"],
        "inputSha256": hashlib.sha256(input_bytes).hexdigest() if input_bytes else None,
        "resultSha256": result_hash,
        "provenanceSha256": provenance_hash,
        "ldrawSha256": output_hash,
        "placementCount": len(artifact["placements"]),
        "fixture": bool(args.fixture or args.expanded_fixture),
    }
    for name, value in (("export-manifest.json", manifest), ("ldraw-readback.json", report)):
        (args.output / name).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
