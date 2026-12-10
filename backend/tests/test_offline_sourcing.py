import pytest

from app.conversion.experimental_artifact import adapt_experimental_poses
from app.conversion.offline_sourcing import offline_sourcing


def inventory(part_id: str, color: str) -> dict[str, object]:
    artifact = adapt_experimental_poses(
        [{"partId": part_id, "position": [0, 0, 0], "rotation": 0, "colour": color}], "a" * 64
    )
    placement = artifact["placements"][0]
    return {**placement, **placement["dimensions"], "quantity": 2}


@pytest.mark.parametrize("part_id", ["54200", "3039", "3298", "3001", "3040b"])
def test_reviewed_pairs_and_external_mappings(part_id: str) -> None:
    result = offline_sourcing([inventory(part_id, "black")])
    assert result["eligibleQuantity"] == 2
    assert result["excludedQuantity"] == 0
    entry = result["parts"][0]
    assert entry["externalIds"]["bricklink"] == {
        "partId": "3040" if part_id == "3040b" else part_id,
        "colorId": 11,
    }


@pytest.mark.parametrize(
    ("part_id", "colour", "bricklink_colour"),
    [("4032", "yellow", 3), ("93606", "black", 11), ("24299", "black", 11), ("24307", "black", 11)],
)
def test_new_reviewed_pairs_reconcile_with_inventory(
    part_id: str, colour: str, bricklink_colour: int
) -> None:
    row = inventory(part_id, colour)
    result = offline_sourcing([row])
    assert result["eligibleQuantity"] == row["quantity"]
    assert result["excludedQuantity"] == 0
    assert result["parts"][0]["externalIds"]["bricklink"] == {
        "partId": part_id,
        "colorId": bricklink_colour,
    }
    if part_id == "4032":
        assert row["ldrawId"] == "4032a"


@pytest.mark.parametrize("part_id", ["4032", "93606", "24299", "24307", "3941"])
def test_new_unreviewed_colours_remain_ineligible(part_id: str) -> None:
    colour = "black" if part_id in {"4032", "3941"} else "yellow"
    result = offline_sourcing([inventory(part_id, colour)])
    assert result["eligibleQuantity"] == 0
    assert result["exclusionQuantities"] == {"unverified_part_color": 2}


def test_unverified_forged_and_conflicting_records_are_excluded() -> None:
    unverified = inventory("3298", "dark_green")
    unverified["partColorVerified"] = True
    unknown = inventory("3001", "black")
    unknown["partId"] = "not-a-part"
    bad_external = inventory("3039", "black")
    bad_external["externalIds"] = {"bricklink": {"partId": "fake", "colorId": 11}}
    conflict = inventory("54200", "black")
    conflict["metadataConflict"] = True
    result = offline_sourcing([unverified, unknown, bad_external, conflict])
    assert result["eligibleQuantity"] == 0
    assert result["excludedQuantity"] == 8
    assert result["exclusionQuantities"] == {
        "unverified_part_color": 2,
        "unknown_part": 2,
        "conflicting_or_missing_external_ids": 2,
        "conflicting_metadata": 2,
    }


def test_bad_colour_and_unverified_metadata_are_not_promoted() -> None:
    wrong_color = inventory("3039", "black")
    wrong_color["colorId"] = "ldraw:4"
    unverified = inventory("3001", "black")
    unverified["partColorVerified"] = False
    result = offline_sourcing([wrong_color, unverified])
    assert result["exclusionQuantities"] == {
        "unknown_or_conflicting_color": 2,
        "conflicting_verification_metadata": 2,
    }


@pytest.mark.parametrize("part_id", ["54200", "3039", "3298"])
def test_unreviewed_supplemental_colour_is_excluded(part_id: str) -> None:
    row = inventory(part_id, "dark_tan")
    row["partColorVerified"] = True
    result = offline_sourcing([row])
    assert result["eligibleQuantity"] == 0
    assert result["exclusionQuantities"] == {"unverified_part_color": 2}
