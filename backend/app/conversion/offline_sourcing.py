"""Evidence-based sourcing for offline inventories; does not alter production gates."""

from collections import Counter
from typing import Any

from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.v83_palette import PALETTE_VERSION, REFINEMENT_COLORS_BY_KEY, verified


def offline_sourcing(inventory: list[dict[str, Any]]) -> dict[str, Any]:
    eligible: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []
    for row in inventory:
        quantity = row.get("quantity")
        if type(quantity) is not int or quantity <= 0:
            raise ValueError("Inventory quantities must be positive integers")
        part_id = row.get("partId")
        color_key = row.get("color")
        part = PART_BY_ID.get(part_id) if isinstance(part_id, str) else None
        color = REFINEMENT_COLORS_BY_KEY.get(color_key) if isinstance(color_key, str) else None
        external = row.get("externalIds")
        reason = None
        if row.get("metadataConflict"):
            reason = "conflicting_metadata"
        elif part is None:
            reason = "unknown_part"
        elif color is None or row.get("colorId") != color.color_id:
            reason = "unknown_or_conflicting_color"
        elif (
            row.get("lengthStuds") != part.length_studs
            or row.get("widthStuds") != part.width_studs
            or row.get("heightPlates") != part.height_plates
            or row.get("shape") != part.shape
            or row.get("geometryAsset") != part.geometry_asset
            or row.get("partName") != part.name
        ):
            reason = "conflicting_part_metadata"
        elif not isinstance(external, dict) or external.get("bricklink") != {
            "partId": part.bricklink_id,
            "colorId": color.bricklink_color_id,
        }:
            reason = "conflicting_or_missing_external_ids"
        elif not verified(part, color):
            reason = "unverified_part_color"
        elif row.get("partColorVerified") is False:
            reason = "conflicting_verification_metadata"
        if reason:
            excluded.append({"part": row, "reason": reason})
            continue
        assert part is not None and color is not None
        eligible.append(
            {
                "partId": part.part_id,
                "colorId": color.color_id,
                "quantity": quantity,
                "partName": part.name,
                "colorName": color.name,
                "partColorVerified": True,
                "partColorVerificationVersion": PALETTE_VERSION,
                "externalIds": {
                    "bricklink": {"partId": part.bricklink_id, "colorId": color.bricklink_color_id}
                },
            }
        )
    reasons: Counter[str] = Counter()
    for entry in excluded:
        reasons[entry["reason"]] += entry["part"]["quantity"]
    return {
        "parts": eligible,
        "unresolvedParts": excluded,
        "eligibleQuantity": sum(row["quantity"] for row in eligible),
        "excludedQuantity": sum(reasons.values()),
        "exclusionQuantities": dict(reasons),
        "evidenceVersion": PALETTE_VERSION,
    }
