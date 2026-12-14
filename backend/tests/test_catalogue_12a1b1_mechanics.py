"""Nominal longer rectangular stock: source-backed grids and complete audits."""

from dataclasses import replace

import numpy as np
import pytest

from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.experimental_assembly import Assembly, Work, geometry
from app.conversion.mechanical_connectors import MechanicalInterfaceKind
from app.conversion.packing_v8 import structural_parts
from app.conversion.part_catalogue import FITTER_PARTS, PART_BY_ID

IDS = ("3009", "3008", "2456", "3007", "3666", "3460", "3795", "3034")
HISTORICAL = (
    "3001",
    "3002",
    "3003",
    "3010",
    "3622",
    "3020",
    "3021",
    "3004",
    "3022",
    "3710",
    "3005",
    "3623",
    "3023",
    "3024",
)


def placement(part_id: str, x: int, y: int, z: int, angle: int = 0) -> BrickPlacement:
    return BrickPlacement(PART_BY_ID[part_id], GridPosition(x, y, z), angle, "black")


@pytest.mark.parametrize("part_id", IDS)
@pytest.mark.parametrize("angle", (0, 90, 180, 270))
def test_audited_end_supported_assembly(part_id: str, angle: int) -> None:
    part = PART_BY_ID[part_id]
    dx, dy = (
        (part.width_studs, part.length_studs)
        if angle in (90, 270)
        else (part.length_studs, part.width_studs)
    )
    long = placement(part_id, 1, 1, 1, angle)
    lower_a = placement("3024", 1, 1, 0)
    lower_b = placement("3024", dx, dy, 0)
    upper_a = placement("3024", 1, 1, 1 + part.height_plates)
    upper_b = placement("3024", dx, dy, 1 + part.height_plates)
    shape = geometry(long)
    assert len(shape.coverage) == dx * dy * part.height_plates * 64
    assert len(shape.studs) == part.length_studs * part.width_studs
    assert len(shape.receivers) == part.length_studs * part.width_studs
    expected = {(x + 1.5, y + 1.5, 1.0) for x in range(dx) for y in range(dy)}
    assert {c.coordinate for c in shape.receivers} == expected
    assert all(c.interface_kind == MechanicalInterfaceKind.STUD_RECEIVER for c in shape.receivers)
    state = Assembly.build(
        (lower_a, lower_b, long, upper_a, upper_b),
        np.ones((10, 10, 6), dtype=bool),
        frozenset(),
        5,
        Work(),
    )
    assert state.edges == frozenset({(0, 2), (1, 2), (2, 3), (2, 4)})
    assert len(state.groups) == 1 and len(state.grounded) == 5
    state.audit(5, Work())


@pytest.mark.parametrize("part_id", IDS)
def test_reject_invalid_assemblies(part_id: str) -> None:
    long = placement(part_id, 1, 1, 1)
    allowed = np.ones((10, 10, 6), dtype=bool)

    def build(parts, permission=allowed, protected=frozenset()):
        return Assembly.build(parts, permission, protected, 5, Work())

    with pytest.raises(ValueError, match="support unreachable"):
        build((long,))
    with pytest.raises(ValueError, match="body collision"):
        build((placement("3024", 1, 1, 0), long, long))
    with pytest.raises(ValueError, match="manufactured colour"):
        build((replace(long, color="red"),))
    denied = allowed.copy()
    denied[1, 1, 1] = False
    with pytest.raises(ValueError, match="material permission"):
        build((long,), denied)
    with pytest.raises(ValueError, match="protected volume"):
        build((long,), allowed, frozenset({(4, 4, 4)}))
    lower = placement(part_id, 1, 1, 0)
    wedge = placement("24299", 0, 0, lower.brick_type.height_plates)
    with pytest.raises(ValueError, match="stud clearance"):
        build((lower, wedge))
    with pytest.raises(ValueError, match="bounds"):
        build((placement(part_id, 9, 1, 0),))


def test_historical_stock_unchanged() -> None:
    assert tuple(p.part_id for p in structural_parts()) == HISTORICAL
    assert tuple(p.part_id for p in FITTER_PARTS) == HISTORICAL + ("4286",)
