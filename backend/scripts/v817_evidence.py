"""Read local evidence and audit the offline poses independently of candidate generation."""

from collections import Counter, defaultdict
from functools import cache
from pathlib import Path
from typing import Any

import numpy as np
import trimesh

from app.conversion import ldraw_importer
from app.conversion.colors import LegoColor
from app.conversion.connector_evidence import extract_connector_evidence
from app.conversion.part_coordinates import LDrawSourceFrame, ldraw_source_frame
from app.conversion.v8_appearance import srgb_to_linear
from app.conversion.v8_visuals import VISUAL_VIEWS, camera_for, frame_lighting, rasterize, shade
from app.conversion.v83_palette import PALETTE
from app.conversion.v88_fixture import receiver_source_sections
from app.conversion.v88_migration import raw_triangles
from app.conversion.v88_pose import LOCAL_TO_LDRAW, MM_PER_LDU, UPRIGHT, PhysicalPlacement, compose
from app.conversion.v817_screening import ADAPTERS
from scripts.run_geometry_first_v88 import _canonical, _json, _write
from scripts.run_geometry_first_v810 import ROOT, digest
from scripts.v89_principal import GLB_VERTEX_TOLERANCE_METERS

LEGACY_LDRAW = ROOT / "part_geometry/ldraw_source"
COLOURS = {c.color_id: c for c in PALETTE}


@cache
def source_mesh(studio: Path, part: str) -> np.ndarray:
    if part not in ADAPTERS:
        return raw_triangles(LEGACY_LDRAW, part)
    root = studio / "ldraw"
    triangles: list[tuple[ldraw_importer.Point, ldraw_importer.Point, ldraw_importer.Point]] = []
    ldraw_importer._read_file(
        root,
        root / "parts" / f"{part}.dat",
        ldraw_importer.IDENTITY,
        ldraw_importer.ORIGIN,
        False,
        (),
        triangles,
        honor_declared_winding=True,
    )
    if not triangles:
        raise ValueError(f"Missing authored surfaces: {part}")
    return np.asarray(triangles)


def catalogue(studio: Path) -> tuple[dict[str, Any], dict[str, set[str]]]:
    root = studio / "ldraw"
    elements = studio / "data/elementInfoList.json"
    ids = (*ADAPTERS, "3005", "3024", "15573", "11477", "41769", "41770")
    catalog: dict[str, defaultdict[str, list[str]]] = {part: defaultdict(list) for part in ids}
    colors_by_code = {str(c.bricklink_color_id): c.color_id for c in PALETTE}
    for row in _json(elements):
        part, code = row["blItemNo"], row["blColorCode"]
        if part in catalog and code in colors_by_code:
            catalog[part][colors_by_code[code]].append(row["elementId"])

    parts = {}
    gauges: dict[str, Any] = {}
    for part in ids:
        local = ADAPTERS.get(part)
        folder = root if local else LEGACY_LDRAW
        name = (
            f"{part}.dat"
            if local or part == "15573"
            else f"{ldraw_source_frame(part).ldraw_id}.dat"
        )
        files = ldraw_importer.referenced_source_files(folder, name)
        datum = folder / "parts" / name
        raw = source_mesh(studio, datum.stem)
        contacts: list[dict[str, Any]] = []
        if local:
            x, y, z = local.source_origin
            frame = LDrawSourceFrame(part, part, "x", (x / 20, y / 20, z / 8))
            contacts = [
                {
                    "sourcePath": c.source_path,
                    "sourceLdu": c.ldraw_coordinate,
                    "direction": c.direction,
                    "primitive": c.feature_kind,
                }
                for c in extract_connector_evidence(
                    folder,
                    part_id=part,
                    source_file=name,
                    source_frame=frame,
                    part_family="adapter",
                )
            ]
        # The legacy evidence recognises closed stud.dat. Record the open
        # stud primitive at each side directly and check its full nominal sweep.
        if local and part in {"4070", "87087"}:
            x, y, z = local.lateral_studs[0]
            origin_x, origin_y, origin_z = local.source_origin
            tip_plane = y - origin_y - 4
            points = raw.reshape(-1, 3)
            layer = points[np.isclose(points[:, 2], tip_plane, atol=1e-7, rtol=0)]
            expected = np.asarray((x - origin_x, origin_z - z))
            cardinal = expected + np.asarray(((6, 0), (-6, 0), (0, 6), (0, -6)))
            if not all(
                np.any(np.isclose(layer[:, :2], p, atol=0.001, rtol=0).all(axis=1))
                for p in cardinal
            ):
                raise ValueError(f"{part} open side stud fails the authentic radius/depth check.")
            side_evidence = [
                line.strip()
                for line in datum.read_text(encoding="utf-8-sig").splitlines()
                if line.strip().lower().endswith(" stud2a.dat")
            ]
            if len(side_evidence) != 1:
                raise ValueError(f"{part} open side stud primitive is unavailable.")
            fields = side_evidence[0].split()
            reference = np.asarray(fields[2:14], dtype=int)
            if tuple(reference[:3]) != (x - origin_x, origin_z - z, y - origin_y) or tuple(
                reference[3:].reshape(3, 3) @ np.asarray((0, -1, 0))
            ) != (0, 0, -1):
                raise ValueError(f"{part} side stud source transform changed.")
            contacts.append(
                {
                    "localPointLdu": local.lateral_studs[0],
                    "direction": "-Y",
                    "reference": side_evidence[0],
                    "radiusLdu": 6,
                    "depthLdu": 4,
                }
            )
        if part in {"4070", "87087", "3005"}:
            try:
                gauges[part] = {
                    "passed": True,
                    "offsetFromPlateSourceLdu": 16,
                    **receiver_source_sections("3024", raw - (0, 16, 0)),
                }
            except ValueError as error:
                gauges[part] = {"passed": False, "reason": str(error)}
        parts[part] = {
            "ldrawId": datum.stem,
            "sourceSet": "installed Studio" if local else "repository",
            "rootHeader": datum.read_text(encoding="utf-8-sig").splitlines()[:5],
            "sourceHashes": {file.relative_to(folder).as_posix(): digest(file) for file in files},
            "sourceTriangles": len(raw),
            "rawBoundsLdu": [raw.min(axis=(0, 1)).tolist(), raw.max(axis=(0, 1)).tolist()],
            "sourceContactEvidence": contacts,
            "studioConnectivitySha256": digest(root / "connectivity" / f"{part}.conn")
            if local
            else None,
            "manufacturedElementsByLDrawColour": dict(sorted(catalog[part].items())),
        }
    return (
        {
            "studioVersion": (studio / "version.txt").read_text().splitlines()[1],
            "elementCatalogueSha256": digest(elements),
            "parts": parts,
            "receiverSections": gauges,
            "gaugeScope": "Nominal circular radii at four planes through the 4 LDU engagement",
        },
        {p: set(colors) for p, colors in catalog.items()},
    )


def authored(studio: Path, part: PhysicalPlacement) -> np.ndarray:
    raw = source_mesh(studio, part.ldraw_id)
    basis = np.asarray(compose(part.pose.rotation, part.source_basis))
    translated = raw @ basis.T + part.pose.point(part.source_origin)
    return np.asarray(translated * MM_PER_LDU)


def linear_rgba(color: LegoColor) -> np.ndarray:
    rgb = np.rint(srgb_to_linear(np.asarray(color.rgb) / 255) * 255)
    return np.append(rgb, 255).astype(np.uint8)


def decode_type_one(studio: Path, row: str) -> tuple[str, np.ndarray]:
    _, color, *numbers, dat = row.split()
    decoded = np.asarray([int(value) for value in numbers])
    raw = source_mesh(studio, dat.removesuffix(".dat"))
    world = raw @ decoded[3:].reshape(3, 3).T + decoded[:3]
    return f"ldraw:{color}", world


def audit_glb(
    studio: Path, lines: list[str], glb: Path, *, offline_adapters: bool
) -> dict[str, Any]:
    """Decode LDraw and compare every authored triangle against the serialized GLB."""
    scene = trimesh.load_scene(glb, process=False)
    by_colour: dict[str, list[np.ndarray]] = defaultdict(list)
    for row in lines:
        colour, vertices = decode_type_one(studio, row)
        # Conversion from LDraw to GLB reverses both LDraw Y and Z.
        by_colour[colour].append(vertices * (MM_PER_LDU / 1000) * (1, -1, -1))
    if by_colour.keys() != scene.geometry.keys():
        raise ValueError("GLB and LDraw colour groups disagree.")
    triangles = 0
    for color, points in by_colour.items():
        mesh = scene.geometry[color]
        joined = np.concatenate(points)
        if (
            len(mesh.faces) != len(joined)
            or not np.allclose(
                mesh.vertices[mesh.faces], joined, atol=GLB_VERTEX_TOLERANCE_METERS, rtol=0
            )
            or not np.all(mesh.visual.vertex_colors == linear_rgba(COLOURS[color]))
        ):
            raise ValueError(f"GLB triangle order, geometry or palette differs for {color}.")
        triangles += len(joined)
    return {
        "parts": len(lines),
        "authenticTriangles": triangles,
        "geometryAndPaletteVerified": True,
        "usesOfflineAdapters": offline_adapters,
    }


def export_assessed(
    studio: Path, folder: Path, parts: tuple[PhysicalPlacement, ...], foundation_parts: int
) -> dict[str, Any]:
    folder.mkdir()
    uses_offline_adapters = any(
        p.part_id in ADAPTERS or p.pose.rotation not in UPRIGHT.values() for p in parts
    )
    document = _canonical(parts, legacy_compatible=not uses_offline_adapters)
    document["foundationParts"] = foundation_parts
    _write(folder / "canonical-physical-poses.json", document)
    lines = [p.type_one() for p in parts]
    count = Counter((p.part_id, p.color_id) for p in parts)
    inventory = [{"partId": p, "colorId": c, "quantity": n} for (p, c), n in sorted(count.items())]
    _write(folder / "parts-list.json", {"parts": inventory})
    (folder / "model.ldr").write_text(
        "\n".join(["0 V8.17 offline verified nominal pose", *lines, ""]), encoding="ascii"
    )
    by_colour: dict[str, list[np.ndarray]] = defaultdict(list)
    for part, line in zip(parts, lines, strict=True):
        color, actual = decode_type_one(studio, line)
        if color != part.color_id or not np.allclose(
            authored(studio, part),
            actual @ np.asarray(LOCAL_TO_LDRAW) * MM_PER_LDU,
            atol=1e-10,
            rtol=0,
        ):
            raise ValueError("Canonical pose and LDraw row disagree.")
        by_colour[color].append(actual * (MM_PER_LDU / 1000) * (1, -1, -1))
    scene = trimesh.Scene()
    for color, points in sorted(by_colour.items()):
        vertices, inverse = np.unique(
            np.concatenate(points).reshape(-1, 3), axis=0, return_inverse=True
        )
        mesh = trimesh.Trimesh(
            vertices=vertices,
            faces=inverse.reshape(-1, 3),
            process=False,
            vertex_colors=np.tile(linear_rgba(COLOURS[color]), (len(vertices), 1)),
        )
        scene.add_geometry(mesh, geom_name=color, node_name=color)
    path = folder / "actual-assembly.glb"
    path.write_bytes(trimesh.exchange.gltf.export_glb(scene))  # type: ignore[no-untyped-call]
    result = audit_glb(studio, lines, path, offline_adapters=uses_offline_adapters)
    canonical = _json(folder / "canonical-physical-poses.json")
    observed_inventory = _json(folder / "parts-list.json")["parts"]
    serialized_lines = (folder / "model.ldr").read_text(encoding="ascii").splitlines()
    result["canonicalLDrawAndInventoryAgree"] = bool(
        len(canonical["placements"]) == sum(r["quantity"] for r in observed_inventory)
        and len(canonical["placements"]) == len(parts)
        and serialized_lines[1:] == lines
        and Counter((r["partId"], r["colorId"]) for r in canonical["placements"]) == count
        and {(r["partId"], r["colorId"]): r["quantity"] for r in observed_inventory} == count
    )
    if not result["canonicalLDrawAndInventoryAgree"]:
        raise ValueError("Canonical, LDraw and inventory disagree.")
    if len(parts) <= 4:
        triangles = [authored(studio, p) for p in parts]
        solid = np.concatenate(triangles)
        bounds = np.stack((solid.min(axis=(0, 1)), solid.max(axis=(0, 1))))
        camera = camera_for(bounds, VISUAL_VIEWS["perspective"], 480, perspective=True)
        frame = rasterize(solid, camera)
        rgb = np.repeat(
            np.asarray([COLOURS[p.color_id].rgb for p in parts]),
            [len(t) for t in triangles],
            axis=0,
        )
        shade(frame, frame_lighting(solid, frame, camera), rgb).save(
            folder / "authored-fixture.png"
        )
    _write(folder / "export-audit.json", result)
    return result
