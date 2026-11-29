"""Material sections and comparable, source-aligned V8.6 measurements."""

from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

from app.conversion import core
from app.conversion.geometry_first_v8 import CELL_MM, SourceGeometry
from app.conversion.v8_inspection import SOURCE_GRAY, AssemblySurface
from app.conversion.v8_visuals import VISUAL_VIEWS, camera_for, frame_lighting, rasterize, shade
from app.conversion.v83_surface import (
    MISSING_RAY_COST_MM,
    SurfaceEvidence,
    View,
    depth_measurement,
    evaluate_colours,
    face_normals,
)
from app.conversion.v84_run import _surface_distances
from app.conversion.v86_shell import ShellPlan

VIEWS = {name: VISUAL_VIEWS[name] for name in ("front", "side", "perspective")}
SECTION_PIXELS = 350
COMPARISON_WIDTH_MM = 384.0


def save_sections(output: Path, target: np.ndarray, plan: ShellPlan, occupied: np.ndarray) -> None:
    # Sample the densest vertical slices so the shell and the support paths can be inspected.
    for name, mask, labels in (
        (
            "hollow-shell",
            plan.shell.astype(np.uint8) + 2 * (target & ~plan.shell),
            ("Retained shell", "Interior before reinforcement"),
        ),
        (
            "reinforcement",
            plan.shell.astype(np.uint8)
            + 2 * plan.hollow
            + 3 * (plan.reinforcement & occupied)
            + 4 * (plan.reinforcement & ~occupied)
            + 5 * (plan.shell & ~occupied).astype(np.uint8),
            ("Shell", "Hollow", "Built support", "Missing support", "Missing shell"),
        ),
    ):
        palette = np.array(
            [
                [246, 247, 249],
                [42, 112, 152],
                [223, 222, 221],
                [219, 151, 43],
                [178, 58, 108],
                [204, 66, 64],
                [204, 66, 64],
            ],
            dtype=np.uint8,
        )
        sheet = Image.new("RGB", (3 * SECTION_PIXELS, SECTION_PIXELS + 54), "white")
        draw = ImageDraw.Draw(sheet)
        for column, axis in enumerate((0, 1, 2)):
            counts = (plan.reinforcement if name == "reinforcement" else plan.hollow).sum(
                axis=tuple(i for i in range(3) if i != axis)
            )
            index = int(np.argmax(counts)) if counts.any() else target.shape[axis] // 2
            section = np.take(mask, index, axis=axis)
            horizontal, vertical = (pitch for i, pitch in enumerate(CELL_MM) if i != axis)
            width, height = np.asarray(section.shape) * (horizontal, vertical)
            scale = (SECTION_PIXELS - 16) / max(width, height)
            tile = Image.fromarray(palette[section.T[::-1]]).resize(
                (max(1, round(width * scale)), max(1, round(height * scale))),
                Image.Resampling.NEAREST,
            )
            left = column * SECTION_PIXELS
            sheet.paste(tile, (left + (SECTION_PIXELS - tile.width) // 2, 26))
            draw.text((left + 8, 7), f"{'XYZ'[axis]} section at cell {index}", fill="black")
        left = 8
        for label, rgb in zip(labels, palette[1:], strict=False):
            if label == "Missing shell":
                rgb = palette[6]
            draw.rectangle(
                (left, SECTION_PIXELS + 30, left + 13, SECTION_PIXELS + 43), fill=tuple(rgb)
            )
            draw.text((left + 19, SECTION_PIXELS + 29), label, fill="black")
            left += 164
        sheet.save(output / f"{name}-sections.png")


def fidelity(
    source: SourceGeometry,
    subject: tuple[core.BrickPlacement, ...],
    evidence: SurfaceEvidence,
    discretized: np.ndarray,
) -> dict[str, Any]:
    width = float(np.ptp(source.vertices_mm[:, 0]))
    diagonal = float(np.linalg.norm(np.ptp(source.vertices_mm, axis=0)))
    discrete_normals = face_normals(discretized)
    stages: dict[str, dict[str, Any]] = {
        "sourceToLego": {},
        "sourceToDiscretized": {},
        "discretizedToLego": {},
    }
    loss = 0.0
    union_count = 0
    for name, view in evidence.views.items():
        grid = rasterize(discretized, view.camera)
        for comparison, pair, normals in (
            ("sourceToLego", view, (evidence.source_normals, evidence.body_normals)),
            (
                "sourceToDiscretized",
                View(view.camera, view.source, grid),
                (evidence.source_normals, discrete_normals),
            ),
            (
                "discretizedToLego",
                View(view.camera, grid, view.assembly),
                (discrete_normals, evidence.body_normals),
            ),
        ):
            row = depth_measurement(pair, *normals)
            count = row["combinedRayCount"]
            row["silhouetteIoU"] = row["comparedPixels"] / count if count else None
            stages[comparison][name] = row
        # Scale the loss cap with the source so a missing ray has equal relative cost.
        first, last = view.source, view.assembly
        shared = first.visible & last.visible
        count = int(np.count_nonzero(first.visible | last.visible))
        differences = np.abs(first.depth[shared] - last.depth[shared]) / width
        penalty = MISSING_RAY_COST_MM / COMPARISON_WIDTH_MM
        loss += float(np.minimum(differences, penalty).sum())
        loss += (count - len(differences)) * penalty
        union_count += count
    stage = stages["sourceToLego"]
    return {
        **stages,
        "combinedDepthLossMmRays": sum(row["combinedLossSum"] for row in stage.values()),
        "comparableCombinedLossFractionOfWidthPerUnionRay": loss / union_count
        if union_count
        else None,
        "comparableMissingRayPenaltyFractionOfWidth": MISSING_RAY_COST_MM / COMPARISON_WIDTH_MM,
        "visibleSurfaceDistance": _surface_distances(evidence, evidence, diagonal)["final"],
        "colour": evaluate_colours(subject, evidence),
    }


def save_source_preview(
    output: Path, source: SourceGeometry, bounds: np.ndarray, *, clip: bool = False
) -> None:
    size, label = 420, 24
    sheet = Image.new("RGB", (size * len(VIEWS), size + label), "white")
    draw = ImageDraw.Draw(sheet)
    triangles = source.vertices_mm[source.faces]
    for i, (name, axes) in enumerate(VIEWS.items()):
        camera = camera_for(bounds, axes, size, perspective=name == "perspective", clip=clip)
        frame = rasterize(triangles, camera)
        image = shade(
            frame, frame_lighting(triangles, frame, camera), SOURCE_GRAY, source.appearance
        )
        sheet.paste(image, (i * size, label))
        draw.text((i * size + 8, 5), f"Original source / {name}", fill="black")
    sheet.save(output)


def select_faces(
    surface: AssemblySurface, selected: np.ndarray, *, elevation_mm: float = 0
) -> AssemblySurface:
    return replace(
        surface,
        triangles=surface.triangles[selected] - (0, 0, elevation_mm),
        part_indices=surface.part_indices[selected],
    )
