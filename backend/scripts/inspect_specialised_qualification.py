"""Render Milestone 4A sheets and fixture summaries with existing NumPy/Pillow.

Run from backend: uv run python -m scripts.inspect_specialised_qualification
Outputs are ignored, reproducible inspection evidence, not historical benchmarks.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from app.conversion import specialised_qualification as q
from app.conversion.connector_evidence import CanonicalDirection
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.mechanical_connectors import WorldMechanicalConnector
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.part_coordinates import PartLocalFrame, rotate_part_local
from app.conversion.part_geometry import load_part_geometry

ROOT = Path(__file__).resolve().parents[2]
PANEL_WIDTH, PANEL_HEIGHT = 400, 310
RASTER_HEIGHT = 230
RENDER_DEPTH_EPSILON_MM = 1e-8


def placement(key: str, *, x: int = 0, y: int = 0, z: int = 0, angle: int = 0) -> BrickPlacement:
    return BrickPlacement(PART_BY_ID[key], GridPosition(x, y, z), angle)


def visual_triangles(pose: BrickPlacement) -> q.FloatArray:
    mesh = load_part_geometry(pose.brick_type.part_id)
    if mesh is None:
        raise ValueError("Missing authored visual mesh.")
    frame = PartLocalFrame(
        pose.brick_type.length_studs, pose.brick_type.width_studs, pose.brick_type.height_plates
    )
    vertices: q.FloatArray = np.asarray(
        [
            rotate_part_local(tuple(p), frame, pose.orientation_degrees)
            for p in np.asarray(mesh.positions).reshape(-1, 3)
        ],
        dtype=np.float64,
    )
    vertices = (vertices + (pose.position.x, pose.position.y, pose.position.z)) * q.MM_SCALE
    return np.asarray(vertices[np.asarray(mesh.indices).reshape(-1, 3)], dtype=np.float64)


def render_panel(
    sheet: Image.Image,
    panel: int,
    title: str,
    meshes: list[tuple[q.FloatArray, tuple[int, int, int]]],
    *,
    side: bool = False,
    underside: bool = False,
    dots: q.FloatArray | None = None,
    connectors: tuple[WorldMechanicalConnector, ...] = (),
    caption: str = "",
) -> None:
    left, top = panel % 4 * PANEL_WIDTH, 80 + panel // 4 * PANEL_HEIGHT
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=17)
    draw.rectangle((left + 3, top + 3, left + 397, top + 307), outline="#b9c6d3")
    draw.text((left + 12, top + 12), title, font=font, fill="black")
    right = np.asarray((1.0, 0.0, 0.0)) if side else np.asarray((0.70710678, -0.70710678, 0.0))
    up = np.asarray((0.0, 0.0, 1.0)) if side else np.asarray((-0.40824829, -0.40824829, 0.81649658))
    direction = np.cross(up, right)
    if underside:
        direction = -direction
    vertices = np.concatenate([triangles.reshape(-1, 3) for triangles, _ in meshes])
    projected = np.column_stack((vertices @ right, -vertices @ up))
    low, high = projected.min(axis=0), projected.max(axis=0)
    centre = (low + high) / 2
    scale = min(330 / max(high[0] - low[0], 1), 180 / max(high[1] - low[1], 1))

    def project(points: q.FloatArray) -> q.FloatArray:
        return np.asarray(
            (np.column_stack((points @ right, -points @ up)) - centre) * scale + (200, 110),
            dtype=np.float64,
        )

    depth = np.full((RASTER_HEIGHT, PANEL_WIDTH), -np.inf)
    raster = np.full((RASTER_HEIGHT, PANEL_WIDTH, 3), 255, dtype=np.uint8)
    for triangles, color in meshes:
        for triangle in triangles:
            points = project(triangle)
            (x0, y0), (x1, y1), (x2, y2) = points
            denominator = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(denominator) < 1e-10:
                continue
            start = np.maximum(np.floor(points.min(axis=0)).astype(int), (0, 0))
            end = np.minimum(np.ceil(points.max(axis=0)).astype(int), (399, RASTER_HEIGHT - 1))
            if np.any(end < start):
                continue
            xx, yy = np.meshgrid(
                np.arange(start[0], end[0] + 1) + 0.5, np.arange(start[1], end[1] + 1) + 0.5
            )
            a = ((y1 - y2) * (xx - x2) + (x2 - x1) * (yy - y2)) / denominator
            b = ((y2 - y0) * (xx - x2) + (x0 - x2) * (yy - y2)) / denominator
            c = 1 - a - b
            distance = triangle @ direction
            zz = a * distance[0] + b * distance[1] + c * distance[2]
            region = depth[start[1] : end[1] + 1, start[0] : end[0] + 1]
            visible = (a >= 0) & (b >= 0) & (c >= 0) & (zz > region + RENDER_DEPTH_EPSILON_MM)
            normal = np.cross(triangle[1] - triangle[0], triangle[2] - triangle[0])
            length = np.linalg.norm(normal)
            shade = (
                0.5 + 0.45 * abs(float(normal @ np.asarray((-0.4, -0.6, 1.0))) / length)
                if length
                else 0.5
            )
            region[visible] = zz[visible]
            raster[start[1] : end[1] + 1, start[0] : end[0] + 1][visible] = np.clip(
                np.asarray(color) * shade, 0, 255
            )
    sheet.paste(Image.fromarray(raster), (left, top + 40))
    draw = ImageDraw.Draw(sheet)
    if side and len(meshes) > 1:
        # Body outline over authored surfaces makes conservative filling visible.
        for triangle in meshes[-1][0]:
            points = project(triangle) + (left, top + 40)
            draw.line([tuple(p) for p in points] + [tuple(points[0])], fill="#d97706", width=1)
    if dots is not None:
        for x, y in project(dots) + (left, top + 40):
            draw.ellipse((x - 2, y - 2, x + 2, y + 2), fill="#172554")
    for connector in connectors:
        start = np.asarray(connector.coordinate) * q.MM_SCALE
        sign = 1 if connector.direction == CanonicalDirection.POSITIVE_Z else -1
        points = project(np.asarray((start, start + (0, 0, sign * 2)))) + (left, top + 40)
        connector_color = "#15803d" if sign > 0 else "#b91c1c"
        draw.line([tuple(p) for p in points], fill=connector_color, width=3)
        x, y = points[0]
        draw.ellipse((x - 4, y - 4, x + 4, y + 4), outline=connector_color, width=2)
    draw.text((left + 12, top + 282), caption, fill="#334155", font=ImageFont.load_default(size=13))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "artifacts/catalog-expansion/milestone-4a/inspection",
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=False)
    evidence = json.loads((ROOT / "part_geometry/milestone-4a-qualification.json").read_text())
    for key in q.QUALIFICATION_PART_IDS:
        record = evidence["parts"][key]
        pose = placement(key)
        body, visual = q.body_triangles_mm(pose), visual_triangles(pose)
        sheet = Image.new("RGB", (1600, 1320), "white")
        draw = ImageDraw.Draw(sheet)
        draw.text(
            (16, 12),
            f"{key} | Milestone 4A | conservative nominal envelope; no fitting admission",
            fill="black",
            font=ImageFont.load_default(size=22),
        )
        draw.text(
            (16, 44),
            "8 mm/stud; 3.2 mm/plate. Blue: visual; orange: body; red solids: invalid. "
            "Connector lines: green +Z / red -Z. Side: +X right, +Z up.",
            fill="black",
            font=ImageFont.load_default(size=15),
        )
        render_panel(sheet, 0, "Authentic authored visual", [(visual, (90, 165, 220))])
        render_panel(sheet, 1, "Closed nominal body components", [(body, (235, 165, 65))])
        render_panel(
            sheet,
            2,
            "Visual / body overlay: XZ",
            [(visual, (90, 165, 220)), (body, (235, 165, 65))],
            side=True,
            caption="Hollow cavities filled; studs separate",
        )
        render_panel(
            sheet,
            3,
            "Interfaces / authored underside",
            [(visual, (190, 210, 230))],
            connectors=q.qualification_connectors(pose),
            underside=True,
            caption=record["connectorStatus"],
        )
        for panel, positive in ((4, False), (5, True)):
            cells = np.asarray(sorted(q.local_occupancy(key, positive_volume=positive)))
            dots = (cells + 0.5) / (4, 4, 4) * q.MM_SCALE
            render_panel(
                sheet,
                panel,
                "Positive-volume coverage" if positive else "Centre occupancy",
                [(body, (235, 215, 170))],
                dots=dots,
                caption=f"{len(cells)} cells; 2 x 2 x 0.8 mm",
            )
        for panel, angle in enumerate(q.QUARTER_TURNS, 6):
            turned = placement(key, angle=angle)
            render_panel(
                sheet,
                panel,
                f"Canonical quarter turn {angle}",
                [(visual_triangles(turned), (90, 165, 220))],
                connectors=q.qualification_connectors(turned),
            )
        upper, stock = placement(key, z=1), placement("3024")
        supported = key != "50950"
        assert q.nominal_contact(stock, upper) == supported
        if supported:
            q.validate_fixture((stock, upper))
        wrong = placement(key, z=2)
        assert not q.nominal_contact(stock, wrong)
        render_panel(
            sheet,
            10,
            "Supported stock" if supported else "Receiver unresolved: reject",
            [(visual_triangles(stock), (100, 180, 110)), (visual_triangles(upper), (90, 165, 220))],
        )
        render_panel(
            sheet,
            11,
            "Wrong mating plane: reject",
            [(visual_triangles(stock), (100, 180, 110)), (visual_triangles(wrong), (220, 90, 90))],
        )
        render_panel(
            sheet,
            12,
            "Body collision: reject",
            [(body, (235, 165, 65)), (q.body_triangles_mm(stock), (220, 90, 90))],
            side=True,
        )
        clear_x = 2 if key == "50950" else PART_BY_ID[key].length_studs
        clearance = placement("3024", x=clear_x)
        assert not q.bodies_overlap(pose, clearance)
        render_panel(
            sheet,
            13,
            "Body clearance (contact separate)",
            [(body, (235, 165, 65)), (q.body_triangles_mm(clearance), (100, 180, 110))],
            side=True,
            caption="50950 recess is NOT a verified receiver"
            if key == "50950"
            else "Touching bodies have no material overlap",
        )
        render_panel(
            sheet,
            14,
            "Forbidden body volume: reject",
            [(body, (235, 165, 65)), (q.body_triangles_mm(stock), (220, 90, 90))],
        )
        draw.text(
            (1220, 1030), "Unresolved evidence", fill="black", font=ImageFont.load_default(size=20)
        )
        for row, text in enumerate(
            (
                "Exact mould / colour equivalence",
                "Clutch, strength and insertion",
                "Full assembly feasibility",
                "50950: old square snap / new ridges"
                if key == "50950"
                else "Only rectangular stock counterparts",
                "No production or experimental admission",
            )
        ):
            draw.text(
                (1220, 1080 + row * 30), text, fill="#7f1d1d", font=ImageFont.load_default(size=14)
            )
        sheet.save(args.output_dir / f"{key}-inspection.png")
        summary = dict(record)
        summary["fixtureResults"] = {
            "correctStockContact": supported,
            "wrongMatingPlaneRejected": True,
            "bodyCollisionRejected": q.bodies_overlap(pose, stock),
            "clearanceAcceptedForBodyOnly": True,
            "receiverUnevaluated": not supported,
            "mechanicalScope": "nominal contact only; focused pytest covers negative cases",
        }
        summary["worldConnectorsByQuarterTurn"] = {
            str(angle): [asdict(c) for c in q.qualification_connectors(placement(key, angle=angle))]
            for angle in q.QUARTER_TURNS
        }
        cases = [
            ("grounded_body", (pose,), (), None),
            ("correct_stock", (stock, upper), (), None if supported else "Unverified stud"),
            ("wrong_plane", (stock, wrong), (), "grounding"),
            ("misaligned", (placement("3024", x=10), upper), (), "grounding"),
            ("no_ground_path", (upper,), (), "grounding"),
            ("retained_collision", (pose, stock), (), "collision"),
            ("protected_volume", (pose,), (stock,), "Protected"),
            ("separated_bodies", (pose, placement("3024", x=10)), (), None),
            (
                "touching_bodies",
                (pose, placement("3024", x=PART_BY_ID[key].length_studs)),
                (),
                None,
            ),
        ]
        if key == "50950":
            cases.append(
                (
                    "unverified_recess_engagement",
                    (pose, placement("3024", x=2)),
                    (),
                    "Unverified stud",
                )
            )
        results = []
        for name, assembly, forbidden, reason in cases:
            observed = None
            try:
                q.validate_fixture(assembly, forbidden=forbidden)
            except ValueError as error:
                observed = str(error)
            if (reason is None and observed is not None) or (
                reason is not None and (observed is None or reason not in observed)
            ):
                raise ValueError(f"Unexpected fixture result for {key}/{name}: {observed}")
            results.append(
                {
                    "name": name,
                    "passed": True,
                    "accepted": observed is None,
                    "rejectionReason": observed,
                }
            )
        summary["fixtureResults"]["assemblyCases"] = results
        (args.output_dir / f"{key}-qualification.json").write_text(
            json.dumps(summary, indent=2) + "\n"
        )
        print(f"Rendered and checked {key}", flush=True)


if __name__ == "__main__":
    main()
