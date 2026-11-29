"""Verify frozen poses, half-stud construction and regional feasibility offline."""

import argparse
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from time import monotonic
from typing import Any

import numpy as np
import trimesh
from PIL import Image

from app.conversion import core
from app.conversion.v8_appearance import srgb_to_linear
from app.conversion.v8_visuals import camera_for, frame_lighting, rasterize
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY
from app.conversion.v85_foundation import FOUNDATION_HEIGHT
from app.conversion.v88_fixture import (
    MECHANICAL_VERSION,
    aligned_cap,
    connectors,
    placement,
    receiver_source_sections,
    validate_fixture,
)
from app.conversion.v88_migration import raw_triangles, verify_migration
from app.conversion.v88_pose import (
    LDU_PER_PLATE,
    LOCAL_TO_LDRAW,
    MM_PER_LDU,
    POSE_SCHEMA,
    PhysicalPlacement,
    Pose,
    compose,
)
from app.conversion.v88_regional import regional_trials

ROOT = Path(__file__).resolve().parents[2]
STAGE_SECONDS = {"migration": 150, "fixture": 30, "regional": 90}
FIXTURE_PREVIEW_TRIANGLES = 10_000
FIXTURE_PREVIEW_SIZE = 640


def _json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path: Path, value: object) -> None:
    pending = path.with_suffix(".tmp")
    pending.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    pending.replace(path)


def _canonical(parts: tuple[PhysicalPlacement, ...], legacy_compatible: bool) -> dict[str, object]:
    return {
        "schema": POSE_SCHEMA,
        "frame": "right-handed application +X +Y +Z with +Z up",
        "unit": "LDraw unit",
        "legacyFrontendCompatible": legacy_compatible,
        "partCount": len(parts),
        "placements": [
            {
                "partId": part.part_id,
                "ldrawId": part.ldraw_id,
                "colorId": part.color_id,
                "pose": {
                    "translationLdu": part.pose.translation,
                    "rotation": part.pose.rotation,
                },
                "sourceOriginLdu": part.source_origin,
                "sourceBasis": part.source_basis,
            }
            for part in parts
        ],
    }


def _migration(args: argparse.Namespace) -> bool:
    baseline = args.baseline
    previous = args.previous
    if args.source.stat().st_size > core.MAX_INPUT_BYTES:
        raise ValueError("Source exceeds configured byte limit.")
    records = {
        key: _json(baseline / name)
        for key, name in (
            ("canonical", "canonical-lego-model.json"),
            ("state", "run-state.json"),
            ("metrics", "fidelity-metrics.json"),
            ("mechanical", "mechanical-validation.json"),
            ("coverage", "shell-coverage.json"),
            ("inventory", "parts-list.json"),
        )
    }
    records["prior"] = _json(previous / "canonical-lego-model.json")
    physical = verify_migration(
        args.source.read_bytes(), baseline, previous, args.ldraw_root, records
    )
    report = records["verification"]
    differences = [
        part_id
        for part_id, item in report["visualGeometry"].items()
        if not item["equivalentVertexLocations"]
    ]
    report["visualGatePassed"] = not differences
    report["visualMismatchPartIds"] = differences
    with np.load(baseline / "boundary-evidence.npz", allow_pickle=False) as evidence:
        report["boundaryArchive"] = {
            "indexedCells": len(evidence["cells"]),
            "cellsWithValidSamples": int((evidence["face_ids"] >= 0).any(axis=1).sum()),
            "exactCrossingCells": int((evidence["triangle_intersections"] > 0).sum()),
            "insideOutsideUnknownCells": int(evidence["inside_outside_unknown"].sum()),
        }
    _write(args.output / "migration-verification.json", report)
    _write(args.output / "fidelity-metrics.json", records["metrics"])
    if not differences:
        document = _canonical(physical, True)
        document.update(
            sourceSha256=report["sourceSha256"],
            subjectParts=records["state"]["subjectParts"],
            foundationParts=report["foundationParts"],
            subjectToCanonicalTranslationLdu=[0, 0, FOUNDATION_HEIGHT * LDU_PER_PLATE],
        )
        _write(args.output / "migrated-v87-physical-poses.json", document)
    return not differences


def _render_fixture(
    output: Path, root: Path, parts: tuple[PhysicalPlacement, ...], lines: list[str]
) -> dict[str, object]:
    world_to_ldraw = np.asarray(LOCAL_TO_LDRAW)
    triangles = []
    for part, line in zip(parts, lines, strict=True):
        _, code, *fields, filename = line.split()
        if code != "0" or filename != f"{part.ldraw_id}.dat":
            raise ValueError("Unexpected fixture type-1 part or colour.")
        raw = raw_triangles(root, filename.removesuffix(".dat"))
        # Decode the actual serialized transform independently of the pose API.
        decoded = np.asarray([int(value) for value in fields])
        exported = raw @ decoded[3:].reshape(3, 3).T + decoded[:3]
        exported = exported @ world_to_ldraw
        source_rotation = compose(part.pose.rotation, part.source_basis)
        placed = raw @ np.asarray(source_rotation).T + part.pose.point(part.source_origin)
        if not np.array_equal(exported, placed):
            raise ValueError("Decoded LDraw geometry disagrees with the canonical pose.")
        triangles.append(exported * MM_PER_LDU)
    mesh_triangles = np.concatenate(triangles)
    if len(mesh_triangles) > FIXTURE_PREVIEW_TRIANGLES:
        raise ValueError("Authentic fixture exceeds its preview triangle cap.")
    vertices = mesh_triangles.reshape(-1, 3)
    glb_vertices = vertices[:, (0, 2, 1)] * (0.001, 0.001, -0.001)
    black = np.asarray(REFINEMENT_COLORS_BY_KEY["black"].rgb) / 255
    glb_color = np.append(np.rint(srgb_to_linear(black) * 255), 255).astype(np.uint8)
    mesh = trimesh.Trimesh(
        vertices=glb_vertices,
        faces=np.arange(len(vertices)).reshape(-1, 3),
        vertex_colors=np.tile(glb_color, (len(vertices), 1)),
        process=False,
    )
    glb_file = output / "synthetic-half-stud.glb"
    glb_file.write_bytes(trimesh.Scene(mesh).export(file_type="glb"))  # type: ignore[no-untyped-call]
    reread = trimesh.load(glb_file, force="mesh", process=False)  # type: ignore[no-untyped-call]
    if len(reread.faces) != len(mesh_triangles) or not np.allclose(
        reread.vertices, glb_vertices, atol=1e-8, rtol=0
    ):
        raise ValueError("GLB round trip changed fixture geometry.")
    if not np.all(reread.visual.vertex_colors == glb_color):
        raise ValueError("GLB round trip changed the verified fixture colour.")
    bounds = np.array((vertices.min(axis=0), vertices.max(axis=0)))
    camera = camera_for(bounds, ((1, -1, 0), (1, 1, 2), (-1, -1, 1)), FIXTURE_PREVIEW_SIZE)
    frame = rasterize(mesh_triangles, camera)
    lighting = frame_lighting(mesh_triangles, frame, camera)
    image = np.full((camera.size, camera.size, 3), 243, dtype=np.uint8)
    image[frame.visible] = (lighting[:, None] * np.array([58, 66, 72])).astype(np.uint8)
    Image.fromarray(image).save(output / "synthetic-half-stud.png")
    return {
        "decodedLDrawRows": len(lines),
        "authenticTriangles": len(mesh_triangles),
        "decodedGlbTriangles": len(reread.faces),
        "nominalVisualProxyParts": 0,
        "canonicalToLdrawVisualGeometryEqual": True,
        "decodedGlbLinearRgba": glb_color.tolist(),
        "pngMode": "monochrome geometry inspection",
    }


def _fixture(args: argparse.Namespace) -> bool:
    foundation = placement("3023", Pose((0, 0, 0)))
    jumper = placement("15573", Pose((0, 0, 8)))
    cap = aligned_cap(jumper)
    parts = foundation, jumper, cap
    source = args.ldraw_root / "parts" / "15573.dat"
    sources = {
        p.part_id: receiver_source_sections(p.part_id, raw_triangles(args.ldraw_root, p.ldraw_id))
        for p in parts[1:]
    }
    _write(
        args.output / "jumper-part-metadata.json",
        {
            "partId": "15573",
            "ldrawId": "15573",
            "source": "https://library.ldraw.org/parts/904",
            "sourceSha256": sha256(source.read_bytes()).hexdigest(),
            "license": "CC BY 4.0",
            "author": "Magnus Forsberg",
            "nominalBodyLdu": [40, 20, 8],
            "studHeightLdu": 4,
            "ldrawOriginInPhysicalLocalLdu": [20, 10, 8],
            "admittedOrientationsDegrees": [0, 90, 180, 270],
            "admittedColor": {"ldraw": 0, "legoElement": 6092587},
            "nominalReceiverGaugeSections": sources,
            "mechanicalScope": "Reviewed nominal geometry and anchored fixture only",
        },
    )
    allowed = np.ones((2, 1, 3), dtype=bool)
    mechanics = validate_fixture(parts, allowed, (foundation,), cap=3)
    document = _canonical(parts, legacy_compatible=False)
    document["foundationParts"] = mechanics["foundationParts"]
    lines = [part.type_one() for part in parts]
    audit = _render_fixture(args.output, args.ldraw_root, parts, lines)
    _write(args.output / "synthetic-physical-poses.json", document)
    (args.output / "synthetic-half-stud.ldr").write_text(
        "\n".join(["0 V8.8 synthetic half-stud fixture", *lines]) + "\n", encoding="ascii"
    )
    _write(
        args.output / "synthetic-inventory.json",
        [{"partId": part.part_id, "colorId": part.color_id, "quantity": 1} for part in parts],
    )
    _write(args.output / "synthetic-export-audit.json", audit)
    _write(
        args.output / "synthetic-mechanics.json",
        {
            "contract": MECHANICAL_VERSION,
            **mechanics,
            "offsetCapTranslationLdu": cap.pose.translation,
            "jumperConnectors": [c._asdict() for c in connectors(jumper.part_id, jumper.pose)],
            "nominalBodyVolumesExcludeEngagementStuds": True,
        },
    )
    return True


def _regional(args: argparse.Namespace) -> bool:
    state = _json(args.baseline / "run-state.json")
    records = {
        "state": state,
        "grid": core.GridSize(**state["grid"]),
        "canonical": _json(args.baseline / "canonical-lego-model.json"),
    }
    if args.source.stat().st_size > core.MAX_INPUT_BYTES:
        raise ValueError("Source exceeds configured byte limit.")
    source = args.source.read_bytes()
    if sha256(source).hexdigest() != state["sourceSha256"]:
        raise ValueError("Regional source differs from the saved V8.7 source.")
    results = regional_trials(source, args.baseline, records)
    _write(args.output / "regional-ablation.json", results)
    return bool(results["qualifyingHalfStudAlternatives"])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--baseline", type=Path, default=ROOT / "artifacts/v8/human-bust-64-v87")
    parser.add_argument("--previous", type=Path, default=ROOT / "artifacts/v8/human-bust-64-v86")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/v8/human-bust-64-v88")
    parser.add_argument("--ldraw-root", type=Path, default=ROOT / "part_geometry/ldraw_source")
    parser.add_argument("--stage", choices=tuple(STAGE_SECONDS), help=argparse.SUPPRESS)
    args = parser.parse_args()
    output = args.output.resolve()
    for historical in (args.baseline.resolve(), args.previous.resolve()):
        if output.is_relative_to(historical) or historical.is_relative_to(output):
            parser.error("Output must be separate from both historical artifact directories.")
    args.output.mkdir(parents=True, exist_ok=True)
    tasks = {"migration": _migration, "fixture": _fixture, "regional": _regional}
    if args.stage:
        return 0 if tasks[args.stage](args) else 2

    state: dict[str, object] = {
        "selectedAssembly": "frozen V8.7 baseline",
        "principalBust": "pending stage gates",
        "stageDeadlinesSeconds": STAGE_SECONDS,
    }
    statuses: dict[str, str] = {}
    for stage, seconds in STAGE_SECONDS.items():
        if stage == "regional" and any(status != "passed" for status in statuses.values()):
            state[stage] = {"status": "blocked by preceding stage"}
            break
        started = monotonic()
        state[stage] = {"status": "running"}
        _write(args.output / "run-state.json", state)
        try:
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "scripts.run_geometry_first_v88",
                    *sys.argv[1:],
                    "--stage",
                    stage,
                ],
                check=False,
                timeout=seconds,
            )
            gate = {
                "migration": "visual equivalence gate failed",
                "regional": "no qualifying half-stud alternative",
            }
            status = {0: "passed", 2: gate.get(stage, "failed")}.get(result.returncode, "failed")
        except subprocess.TimeoutExpired:
            status = "deadline exceeded"
        statuses[stage] = status
        state[stage] = {"status": status, "seconds": round(monotonic() - started, 3)}
        _write(args.output / "run-state.json", state)
    state["principalBust"] = "not run"
    if statuses.get("regional") == "no qualifying half-stud alternative":
        blocker = "No superior half-stud alternative passed the frozen regional gates."
    elif statuses.get("regional") != "passed":
        blocker = "The earlier stages did not establish regional feasibility."
    else:
        blocker = "Regional success still requires a full mixed-assembly validator."
    state["principalBustBlocker"] = blocker
    _write(args.output / "run-state.json", state)
    _write(
        args.output / "artifact-manifest.json",
        {
            path.name: {
                "bytes": path.stat().st_size,
                "sha256": sha256(path.read_bytes()).hexdigest(),
            }
            for path in sorted(args.output.iterdir())
            if path.is_file() and path.name != "artifact-manifest.json"
        },
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
