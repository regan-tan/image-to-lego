import pytest
from pydantic import ValidationError

from app.conversion.experimental_artifact import adapt_experimental_poses


def test_adapts_ordered_catalogue_poses_without_promoting_sourcing() -> None:
    poses = [
        {"partId": "3040b", "position": [3, 2, 1], "rotation": 270, "colour": "black"},
        {"partId": "3023", "position": [1, 0, 0], "rotation": 90, "colour": "red"},
        {"partId": "3040b", "position": [4, 2, 1], "rotation": 0, "colour": "black"},
        {"partId": "54200", "position": [0, 0, 0], "rotation": 180, "colour": "black"},
    ]
    artifact = adapt_experimental_poses(poses, "a" * 64)
    placements = artifact["placements"]
    assert isinstance(placements, list)
    assert [p["partId"] for p in placements] == ["3040b", "3023", "3040b", "54200"]
    assert placements[0]["externalIds"]["bricklink"] == {"partId": "3040", "colorId": 11}
    assert placements[0]["dimensions"] == {"lengthStuds": 2, "widthStuds": 1, "heightPlates": 3}
    assert placements[1]["dimensions"] == {"lengthStuds": 2, "widthStuds": 1, "heightPlates": 1}
    assert placements[0]["position"] == {"x": 3, "y": 2, "z": 1}
    assert [p["orientationDegrees"] for p in placements] == [270, 90, 0, 180]
    metadata = artifact["metadata"]
    assert isinstance(metadata, dict)
    assert metadata["placementRepresentation"] == "canonical-upright-v1"
    assert metadata["algorithmVersion"] == "offline-experimental-pose-adapter-v1"


def test_unverified_colour_is_not_promoted() -> None:
    pose = {"partId": "3298", "position": [0, 0, 0], "rotation": 0, "colour": "dark_green"}
    placements = adapt_experimental_poses([pose], "a" * 64)["placements"]
    assert isinstance(placements, list)
    assert placements[0]["partColorVerified"] is False


@pytest.mark.parametrize(
    "changes",
    [
        {"partId": "unknown"},
        {"colour": "unknown"},
        {"position": [-1, 0, 0]},
        {"rotation": 45},
        {"position": [0.5, 0, 0]},
        {"unexpected": 1},
    ],
)
def test_rejects_unsupported_pose(changes: dict[str, object]) -> None:
    pose: dict[str, object] = {
        "partId": "3001",
        "position": [0, 0, 0],
        "rotation": 0,
        "colour": "black",
    }
    pose.update(changes)
    with pytest.raises((ValueError, ValidationError)):
        adapt_experimental_poses([pose], "a" * 64)
