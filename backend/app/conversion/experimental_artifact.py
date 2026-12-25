"""Adapt offline experimental pose records to the existing browser artifact contract."""

from collections.abc import Sequence
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.conversion.core import PLATE_HEIGHT_MM, STUD_WIDTH_MM
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.v83_palette import PALETTE_VERSION, REFINEMENT_COLORS_BY_KEY, verified


class ExperimentalPose(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    partId: str
    position: list[int] = Field(min_length=3, max_length=3)
    rotation: Literal[0, 90, 180, 270]
    colour: str


def adapt_experimental_poses(poses: Sequence[object], source_sha256: str) -> dict[str, object]:
    """Preserve ordered upright poses; do not assert physical or sourcing eligibility."""
    if not poses:
        raise ValueError("An experimental assembly must contain placements")
    if len(source_sha256) != 64 or any(c not in "0123456789abcdef" for c in source_sha256):
        raise ValueError("A lowercase SHA-256 source hash is required")
    placements: list[dict[str, object]] = []
    width = depth = height = 0
    for raw in poses:
        pose = ExperimentalPose.model_validate(raw)
        part = PART_BY_ID.get(pose.partId)
        color = REFINEMENT_COLORS_BY_KEY.get(pose.colour)
        if part is None or color is None:
            raise ValueError(f"Unknown part or colour: {pose.partId}, {pose.colour}")
        x, y, z = pose.position
        if min(x, y, z) < 0:
            raise ValueError(f"Negative anchor for {pose.partId}")
        length, breadth = part.length_studs, part.width_studs
        width = max(width, x + (length if pose.rotation in (0, 180) else breadth))
        depth = max(depth, y + (breadth if pose.rotation in (0, 180) else length))
        height = max(height, z + part.height_plates)
        placements.append(
            {
                "brickType": part.catalogue_key,
                "partId": part.part_id,
                "partName": part.name,
                "shape": part.shape,
                "geometryAsset": part.geometry_asset,
                "ldrawId": part.ldraw_id,
                "dimensions": {
                    "lengthStuds": length,
                    "widthStuds": breadth,
                    "heightPlates": part.height_plates,
                },
                "position": {"x": x, "y": y, "z": z},
                "orientationDegrees": pose.rotation,
                "color": color.key,
                "colorId": color.color_id,
                "colorName": color.name,
                "colorHex": color.hex,
                "partColorVerified": verified(part, color),
                "externalIds": {
                    "bricklink": {"partId": part.bricklink_id, "colorId": color.bricklink_color_id}
                },
            }
        )
    grid = {"widthStuds": width, "depthStuds": depth, "heightPlates": height}
    return {
        "partCount": len(placements),
        "placements": placements,
        "dimensions": {
            **grid,
            "widthMm": width * STUD_WIDTH_MM,
            "depthMm": depth * STUD_WIDTH_MM,
            "heightMm": height * PLATE_HEIGHT_MM,
        },
        "metadata": {
            "algorithmVersion": "offline-experimental-pose-adapter-v1",
            "placementRepresentation": "canonical-upright-v1",
            "sourceSha256": source_sha256,
            "gridSize": grid,
            "occupiedCellCount": 0,
            "candidateCount": 0,
            "occupancyMode": "not-evaluated",
            "partColorVerificationVersion": PALETTE_VERSION,
        },
    }
