"""Physical-frame previews, fidelity diagnostics, and model exports for V8."""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from app.conversion import benchmark, core
from app.conversion.colors import COLORS_BY_KEY
from app.conversion.fidelity import binary_mask_iou
from app.conversion.geometry_first_v8 import (
    ALGORITHM_VERSION,
    CELL_MM,
    CellClass,
    ResourceExhausted,
    SourceGeometry,
    SourceVolume,
)
from app.conversion.packing_v8 import MechanicalResult
from app.conversion.part_catalogue import PART_BY_ID, PART_COLOR_VERIFICATION_VERSION
from app.conversion.part_coordinates import (
    LDRAW_SOURCE_FRAME_BY_PART_ID,
    LDU_PER_PLATE,
    LDU_PER_STUD,
    PartLocalFrame,
    rotate_part_local,
    visual_offset,
)
from app.conversion.part_geometry import load_part_geometry
from app.conversion.v83_palette import PALETTE_VERSION, REFINEMENT_COLORS_BY_KEY, verified
from app.conversion.v88_pose import LOCAL_TO_LDRAW, UPRIGHT, compose, grid_to_ldu, rotate

DEFAULT_MAX_PREVIEW_TRIANGLES = 450_000
PREVIEW_PIXELS = 320
SURFACE_SAMPLES = 2_048
DISTANCE_BATCH = 64
# camera right, image up, and toward viewer, before orthonormalization
VIEWS = {
    "front": ((1, 0, 0), (0, 0, 1), (0, -1, 0)),
    "side": ((0, 1, 0), (0, 0, 1), (1, 0, 0)),
    "top": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
    "perspective": ((4, 3, 0), (-3, 4, 14), (3, -4, 2)),
}
# Vertex order gives opposing faces outward normals.
QUADS = (
    ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)),
    ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)),
    ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)),
    ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)),
    ((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)),
    ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)),
)
QUAD_TRIANGLES = ((0, 1, 2), (0, 2, 3))


@dataclass(frozen=True, slots=True)
class Preview:
    images: dict[str, Image.Image]
    masks: dict[str, Image.Image]


def voxel_surface(cells: np.ndarray, max_triangles: int) -> np.ndarray:
    """Generate just exposed rectangular-cell faces in physical millimeters."""
    padded = np.pad(cells, 1)
    width, depth, height = cells.shape
    batches: list[np.ndarray] = []
    remaining = max_triangles
    for face, corners in enumerate(QUADS):
        offset = [1, 1, 1]
        offset[face // 2] += 1 if face % 2 else -1
        x, y, z = offset
        exposed = cells & ~padded[x : x + width, y : y + depth, z : z + height]
        triangle_count = 2 * int(np.count_nonzero(exposed))
        if triangle_count > remaining:
            raise ResourceExhausted("Exposed voxel surfaces exceed the preview triangle limit.")
        remaining -= triangle_count
        quad = np.argwhere(exposed)[:, None, :] + np.asarray(corners)[None, :, :]
        batches.append((quad[:, QUAD_TRIANGLES, :] * CELL_MM).reshape(-1, 3, 3))
    return np.concatenate(batches)


def part_triangles(
    placements: tuple[core.BrickPlacement, ...], max_triangles: int
) -> tuple[np.ndarray, dict[str, int]]:
    """Use checked-in visual geometry within budget and declared boxes elsewhere."""
    spare = max_triangles - 12 * len(placements)
    if spare < 0:
        raise ResourceExhausted("Nominal part bodies exceed the preview triangle limit.")
    batches: list[np.ndarray] = []
    representations: Counter[str] = Counter()
    for placement in placements:
        part = placement.brick_type
        asset = load_part_geometry(part.part_id) if part.geometry_asset else None
        if asset is not None and len(asset.indices) // 3 - 12 <= spare:
            spare -= len(asset.indices) // 3 - 12
            local = np.asarray(asset.positions).reshape(-1, 3)[np.asarray(asset.indices)]
            local = local + visual_offset(part.part_id)
            local = local.reshape(-1, 3, 3)
            representations["ldrawMeshParts"] += 1
        else:
            extent = (part.length_studs, part.width_studs, part.height_plates)
            local = (np.asarray(QUADS)[:, QUAD_TRIANGLES, :] * extent).reshape(-1, 3, 3)
            representations["nominalBodyProxyParts"] += 1
        batches.append(placement_triangles_mm(placement, local))
    return (np.concatenate(batches) if batches else np.empty((0, 3, 3))), dict(representations)


def placement_triangles_mm(placement: core.BrickPlacement, local: np.ndarray) -> np.ndarray:
    part = placement.brick_type
    if placement.orientation_degrees == 90:
        local = np.stack((local[..., 1], part.length_studs - local[..., 0], local[..., 2]), -1)
    elif placement.orientation_degrees == 180:
        local = (part.length_studs, part.width_studs, 0) + local * (-1, -1, 1)
    elif placement.orientation_degrees == 270:
        local = np.stack((part.width_studs - local[..., 1], local[..., 0], local[..., 2]), -1)
    shift = (placement.position.x, placement.position.y, placement.position.z)
    return (local + shift) * CELL_MM


def render_previews(
    triangles_mm: np.ndarray, extent_mm: Sequence[float], color: tuple[int, int, int]
) -> Preview:
    """Shared model center, camera and pixel scale for each comparison column."""
    extent = np.asarray(extent_mm)
    center = extent / 2
    span = float(np.linalg.norm(extent))
    images: dict[str, Image.Image] = {}
    masks: dict[str, Image.Image] = {}
    normals = np.cross(
        triangles_mm[:, 1] - triangles_mm[:, 0], triangles_mm[:, 2] - triangles_mm[:, 0]
    )
    normal_lengths = np.linalg.norm(normals, axis=1)
    normals /= np.maximum(normal_lengths[:, None], np.finfo(float).tiny)
    for view, (right, up, toward) in VIEWS.items():
        basis = np.asarray([right, up, toward], dtype=float)
        basis /= np.linalg.norm(basis, axis=1)[:, None]
        projected = (triangles_mm - center) @ basis.T
        if view == "perspective":
            distance = 2 * span
            projected[..., :2] *= distance / (distance - projected[..., 2:3])
        scale = (PREVIEW_PIXELS - 32) / span
        pixels = np.rint(projected[..., :2] * (scale, -scale) + PREVIEW_PIXELS / 2).astype(int)
        signed_area = (pixels[:, 1, 0] - pixels[:, 0, 0]) * (pixels[:, 2, 1] - pixels[:, 0, 1]) - (
            pixels[:, 1, 1] - pixels[:, 0, 1]
        ) * (pixels[:, 2, 0] - pixels[:, 0, 0])
        depth_order = np.argsort(projected[..., 2].mean(axis=1), kind="stable")
        light = basis[1] * 0.45 - basis[0] * 0.25 + basis[2] * 0.75
        shade = 0.48 + 0.52 * np.abs(normals @ light)
        image = Image.new("RGB", (PREVIEW_PIXELS, PREVIEW_PIXELS), "#edf0f3")
        mask = Image.new("1", image.size)
        draw = ImageDraw.Draw(image)
        mask_draw = ImageDraw.Draw(mask)
        colors = np.rint(shade[:, None] * np.asarray(color)).astype(np.uint8)
        visible = depth_order[signed_area[depth_order] != 0]
        polygons = pixels[visible].reshape(-1, 6).tolist()
        for polygon, rgb in zip(polygons, colors[visible].tolist(), strict=True):
            draw.polygon(polygon, fill=tuple(rgb))
            mask_draw.polygon(polygon, fill=1)
        images[view] = image
        masks[view] = mask
    return Preview(images, masks)


def save_previews(output: Path, name: str, preview: Preview) -> None:
    for view, image in preview.images.items():
        image.save(output / f"{name}-{view}.png")


def save_comparison(output: Path, rows: dict[str, Preview]) -> None:
    header = 25
    canvas = Image.new(
        "RGB", (PREVIEW_PIXELS * len(VIEWS), (PREVIEW_PIXELS + header) * len(rows)), "#ffffff"
    )
    draw = ImageDraw.Draw(canvas)
    for row, (name, preview) in enumerate(rows.items()):
        for column, (view, image) in enumerate(preview.images.items()):
            x, y = column * PREVIEW_PIXELS, row * (PREVIEW_PIXELS + header)
            canvas.paste(image, (x, y + header))
            draw.text((x + 8, y + 7), f"{name} / {view}", fill="#26313d")
    canvas.save(output / "comparison.png")


def save_volume_sections(output: Path, volume: SourceVolume) -> None:
    """Show central sections using the same anisotropic dimensions as the model."""
    palette = np.array(
        [
            (237, 240, 243),
            (38, 130, 120),
            (98, 130, 183),
            (228, 174, 84),
        ],
        dtype=np.uint8,
    )
    canvas = Image.new("RGB", (PREVIEW_PIXELS * 3, PREVIEW_PIXELS * 2), "white")
    draw = ImageDraw.Draw(canvas)
    for column, (view, axis) in enumerate((("front", 1), ("side", 0), ("top", 2))):
        index = volume.target.shape[axis] // 2
        classes = np.take(volume.classes, index, axis=axis)
        target = np.take(volume.target, index, axis=axis)
        observed = np.take(volume.observed_surface, index, axis=axis)
        classified = palette[classes]
        footprint = np.where(
            target[..., None], palette[CellClass.INTERIOR], palette[CellClass.EXTERIOR]
        )
        footprint[observed] = (85, 73, 105)
        kept = [item for item in range(3) if item != axis]
        width_mm, height_mm = [volume.target.shape[item] * CELL_MM[item] for item in kept]
        scale = (PREVIEW_PIXELS - 54) / max(width_mm, height_mm)
        pixel_size = (max(1, round(width_mm * scale)), max(1, round(height_mm * scale)))
        for row, (label, colors) in enumerate(
            (("Classification", classified), ("Target and sampled surface", footprint))
        ):
            x, y = column * PREVIEW_PIXELS, row * PREVIEW_PIXELS
            image = Image.fromarray(colors.transpose((1, 0, 2))[::-1])
            image = image.resize(pixel_size, Image.Resampling.NEAREST)
            canvas.paste(image, (x + (PREVIEW_PIXELS - image.width) // 2, y + 32))
            draw.text((x + 10, y + 6), f"{label} / {view} (index {index})", fill="#26313d")
    draw.text(
        (10, canvas.height - 20),
        "Gray exterior or protected   Green interior or target   Blue inferred   "
        "Gold uncertain   Purple sampled mesh crossing",
        fill="#26313d",
    )
    canvas.save(output / "volume-sections.png")


def fidelity_metrics(
    stages: dict[str, tuple[Preview, np.ndarray]], source_diagonal_mm: float
) -> dict[str, object]:
    """Measure silhouettes and bounded bidirectional samples for available stage pairs."""
    clouds = {}
    for name, (_, triangles) in stages.items():
        valid = benchmark._non_degenerate_triangles(triangles)
        if len(valid):
            clouds[name] = benchmark._sample_surface(valid, SURFACE_SAMPLES)
    pairs: dict[str, object] = {}
    for left, right in (("source", "discretized"), ("discretized", "lego"), ("source", "lego")):
        if left not in stages or right not in stages:
            continue
        left_masks, right_masks = stages[left][0].masks, stages[right][0].masks
        pairs[f"{left}To{right.capitalize()}"] = {
            "silhouetteIoU": {
                view: binary_mask_iou(left_masks[view], right_masks[view]) for view in VIEWS
            },
            "sampledSurfaceDistance": (
                _cloud_distance(clouds[left], clouds[right], source_diagonal_mm)
                if left in clouds and right in clouds
                else {"status": "empty surface"}
            ),
        }
    return {
        "version": "v8-aligned-mesh-and-body-proxy-v1",
        "comparisons": pairs,
        "depthDifference": "not computed",
    }


def _cloud_distance(
    first: np.ndarray, second: np.ndarray, diagonal_mm: float
) -> dict[str, int | float]:
    forward = []
    backward = np.full(len(second), np.inf)
    for offset in range(0, len(first), DISTANCE_BATCH):
        delta = first[offset : offset + DISTANCE_BATCH, None, :] - second[None, :, :]
        squared = np.einsum("ijk,ijk->ij", delta, delta)
        forward.extend(np.sqrt(squared.min(axis=1)).tolist())
        backward = np.minimum(backward, squared.min(axis=0))
    reverse = np.sqrt(backward)
    first_mean = float(np.mean(forward))
    second_mean = float(reverse.mean())
    return {
        "samplesPerSurface": SURFACE_SAMPLES,
        "leftToRightMeanMm": first_mean,
        "rightToLeftMeanMm": second_mean,
        "symmetricP95Mm": float(np.percentile(np.concatenate((forward, reverse)), 95)),
        "normalizedSymmetricMean": (first_mean + second_mean) / (2 * diagonal_mm),
    }


def model_export(
    source: SourceGeometry,
    source_sha256: str,
    placements: tuple[core.BrickPlacement, ...],
    mechanical: MechanicalResult,
    max_parts: int | None,
    operations: int,
    status: str,
    *,
    refined: bool = False,
    reconstruction: bool = False,
) -> tuple[dict[str, object], dict[str, object], str]:
    """Emit the canonical client schema without the worker's instruction-generation path."""
    size = core._model_dimensions(placements)
    canonical_placements = []
    inventory: Counter[tuple[str, str]] = Counter()
    lines = [f"0 Geometry-first V8 ({status})", "0 !LDRAW_ORG Unofficial_Model"]
    for placement in placements:
        part = placement.brick_type
        part_id = part.part_id
        palette = REFINEMENT_COLORS_BY_KEY if refined else COLORS_BY_KEY
        color = palette[placement.color]
        is_verified = verified(part, color) if refined else part.supports_color_id(color.color_id)
        if not is_verified:
            raise ValueError(f"Unverified export colour for part {part_id}.")
        inventory[(part_id, color.color_id)] += 1
        canonical_placements.append(
            {
                "brickType": part.catalogue_key,
                "partId": part_id,
                "partName": part.name,
                "shape": part.shape,
                "geometryAsset": (
                    part_id if refined and load_part_geometry(part_id) else part.geometry_asset
                ),
                "dimensions": {
                    "lengthStuds": part.length_studs,
                    "widthStuds": part.width_studs,
                    "heightPlates": part.height_plates,
                },
                "position": {
                    "x": placement.position.x,
                    "y": placement.position.y,
                    "z": placement.position.z,
                },
                "orientationDegrees": placement.orientation_degrees,
                "color": color.key,
                "colorId": color.color_id,
                "colorName": color.name,
                "colorHex": color.hex,
                "partColorVerified": is_verified,
                "externalIds": {
                    "bricklink": {"partId": part.bricklink_id, "colorId": color.bricklink_color_id}
                },
            }
        )
        fields = _ldraw_transform(placement)
        lines.append(f"1 {color.ldraw_code} {fields} {part.ldraw_id or part_id}.dat")
    metadata: dict[str, object] = {
        "algorithmVersion": ALGORITHM_VERSION
        + (".4" if reconstruction else ".3" if refined else ""),
        "sourceSha256": source_sha256,
        "gridSize": {
            "widthStuds": source.grid.width_studs,
            "depthStuds": source.grid.depth_studs,
            "heightPlates": source.grid.height_plates,
        },
        "occupiedCellCount": int(np.count_nonzero(mechanical.occupancy)),
        "candidateCount": operations,
        "occupancyMode": "v8-three-axis-parity",
        "partColorVerificationVersion": (
            PALETTE_VERSION if refined else PART_COLOR_VERIFICATION_VERSION
        ),
        "offlineStatus": status,
        "buildability": {
            "version": (
                "stud-connectivity-v1-mixed-indexed"
                if refined
                else "stud-connectivity-v1-rectangular-indexed"
            ),
            "connectedComponents": mechanical.components,
            "unsupportedPlacements": mechanical.unsupported,
            "connectionEdges": mechanical.connection_edges,
            "largestComponentRatio": mechanical.largest_component_fraction,
        },
    }
    if max_parts is not None:
        metadata["maxParts"] = max_parts
    return (
        {
            "partCount": len(placements),
            "metadata": metadata,
            "placements": canonical_placements,
            "dimensions": {
                "widthStuds": size.width_studs,
                "depthStuds": size.depth_studs,
                "heightPlates": size.height_plates,
                "widthMm": size.width_mm,
                "depthMm": size.depth_mm,
                "heightMm": size.height_mm,
            },
        },
        {
            "status": status,
            "totalParts": len(placements),
            "parts": [
                {"partId": part_id, "colorId": color_id, "quantity": count}
                for (part_id, color_id), count in sorted(inventory.items())
            ],
        },
        "\n".join(lines) + "\n",
    )


def canonical_ldraw_export(artifact: dict[str, object]) -> str:
    """Export explicitly marked offline upright placements using reviewed source frames."""
    metadata = artifact.get("metadata")
    if not isinstance(metadata, dict) or metadata.get("placementRepresentation") != (
        "canonical-upright-v1"
    ):
        raise ValueError("Expected canonical-upright-v1 placement representation.")
    placements = artifact.get("placements")
    if (
        not isinstance(placements, list)
        or not placements
        or artifact.get("partCount") != len(placements)
    ):
        raise ValueError("Invalid canonical placement list or part count.")
    lines = ["0 Canonical upright offline assembly", "0 !LDRAW_ORG Unofficial_Model"]
    for row in placements:
        if not isinstance(row, dict):
            raise ValueError("Invalid placement.")
        part_id, color_key = row.get("partId"), row.get("color")
        if not isinstance(part_id, str) or not isinstance(color_key, str):
            raise ValueError("Invalid part or colour identity.")
        part = PART_BY_ID.get(part_id)
        color = REFINEMENT_COLORS_BY_KEY.get(color_key)
        if part is None or color is None or row.get("colorId") != color.color_id:
            raise ValueError("Unknown or conflicting part or colour.")
        if part.shape != "rectangular" and part.part_id not in {
            "4286",
            "3040b",
            "11477",
            "54200",
            "3039",
            "3037",
            "3298",
            "4032",
            "93606",
            "24299",
            "24307",
            "93273",
            "88930",
            "3070b",
            "6141",
            "3062b",
            "30357",
            "43722",
            "43723",
            "3068b",
            "3069b",
            "14769",
            "3063b",
            "3747b",
            "98138",
        }:
            raise ValueError(f"Unreviewed canonical LDraw identity: {part.part_id}.")
        source = LDRAW_SOURCE_FRAME_BY_PART_ID.get(part.part_id)
        if source is None or (part.ldraw_id is not None and source.ldraw_id != part.ldraw_id):
            raise ValueError(f"Missing or conflicting source frame: {part.part_id}.")
        dimensions = {
            "lengthStuds": part.length_studs,
            "widthStuds": part.width_studs,
            "heightPlates": part.height_plates,
        }
        if row.get("dimensions") != dimensions or row.get("ldrawId") != part.ldraw_id:
            raise ValueError(f"Conflicting catalogue metadata: {part.part_id}.")
        position = row.get("position")
        angle = row.get("orientationDegrees")
        if (
            not isinstance(position, dict)
            or set(position) != {"x", "y", "z"}
            or any(type(position[k]) is not int or position[k] < 0 for k in ("x", "y", "z"))
            or type(angle) is not int
            or angle not in UPRIGHT
        ):
            raise ValueError("Invalid canonical anchor or orientation.")
        frame = PartLocalFrame(part.length_studs, part.width_studs, part.height_plates)
        origin = rotate_part_local(source.ldraw_origin_in_part_local, frame, angle)
        translation = grid_to_ldu(
            (origin[0] + position["x"], origin[1] + position["y"], origin[2] + position["z"])
        )
        basis = (
            ((1, 0, 0), (0, 0, 1), (0, -1, 0))
            if source.long_axis == "x"
            else ((0, 0, 1), (1, 0, 0), (0, -1, 0))
        )
        matrix = compose(LOCAL_TO_LDRAW, compose(UPRIGHT[angle], basis))
        fields = (*rotate(LOCAL_TO_LDRAW, translation), *(v for r in matrix for v in r))
        lines.append(f"1 {color.ldraw_code} {' '.join(map(str, fields))} {source.ldraw_id}.dat")
    return "\n".join(lines) + "\n"


def _ldraw_transform(placement: core.BrickPlacement) -> str:
    part = placement.brick_type
    frame = PartLocalFrame(part.length_studs, part.width_studs, part.height_plates)
    ldraw_frame = LDRAW_SOURCE_FRAME_BY_PART_ID.get(part.part_id)
    origin = (
        ldraw_frame.ldraw_origin_in_part_local
        if ldraw_frame
        else (part.length_studs / 2, part.width_studs / 2, part.height_plates)
    )
    if part.part_id == "15068":
        # This mould's LDraw origin is already at the underside plane.
        origin = (1.0, 1.0, 0.0)
    x, y, z = rotate_part_local(origin, frame, placement.orientation_degrees)
    px, py, pz = placement.position.x, placement.position.y, placement.position.z
    tx, ty, tz = (
        round((x + px) * LDU_PER_STUD),
        round(-((z + pz) * LDU_PER_PLATE)),
        round((y + py) * LDU_PER_STUD),
    )
    matrices = {
        0: "1 0 0 0 1 0 0 0 1",
        90: "0 0 1 0 1 0 -1 0 0",
        180: "-1 0 0 0 1 0 0 0 -1",
        270: "0 0 -1 0 1 0 1 0 0",
    }
    angle = placement.orientation_degrees
    if ldraw_frame is not None and ldraw_frame.long_axis == "z":
        if part.part_id not in {"4286", "11477", "3040b"}:
            raise ValueError("No reviewed V8 LDraw pose for this part.")
        # These profiles run along LDraw +Z. Rotating them to +X puts symmetric
        # width along -Z and preserves the handedness of the real moulding.
        angle = (angle + 90) % 360
    matrix = matrices[angle]
    return f"{tx} {ty} {tz} {matrix}"
