"""Expanded conventional stock is opt-in and produces audited packings."""

from pathlib import Path

import numpy as np
import pytest

from app.conversion.packing_v8 import EXPANDED_PART_IDS, pack_volume, structural_parts
from app.conversion.part_catalogue import FITTER_PARTS
from scripts.run_catalogue_milestone_12a1b2 import run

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


def test_stock_and_default_packing_are_preserved() -> None:
    assert tuple(p.part_id for p in structural_parts()) == HISTORICAL
    assert tuple(p.part_id for p in FITTER_PARTS) == HISTORICAL + ("4286",)
    assert len(HISTORICAL + EXPANDED_PART_IDS) == len(set(HISTORICAL + EXPANDED_PART_IDS)) == 22
    demand = np.ones((6, 2, 3), dtype=bool)
    assert pack_volume(demand) == pack_volume(demand, stock_configuration="historical")
    assert all(
        p.brick_type.part_id not in EXPANDED_PART_IDS for p in pack_volume(demand).placements
    )
    with pytest.raises(ValueError, match="Colour"):
        pack_volume(demand, stock_configuration="expanded")


def test_all_frozen_fixture_results_are_independently_audited(tmp_path: Path) -> None:
    results = run(tmp_path)
    selected = set()
    for arms in results.values():
        for arm in arms.values():
            assert arm["audit"] == "passed"
            assert arm["foundationPreserved"]
            assert arm["missing"] == arm["excess"] == 0
            assert len(arm["groups"]) == 1
            assert len(arm["grounded"]) == arm["totalParts"]
            assert arm["termination"] == "complete"
        selected.update(arms["expanded"]["subjectIdentities"])
    assert set(EXPANDED_PART_IDS) <= selected
    assert results["3x1x1"]["historical"]["subjectParts"] == 1
    assert results["3x1x1"]["expanded"]["subjectParts"] == 1
