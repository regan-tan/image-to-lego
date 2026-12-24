"""Opt-in packing checks the existing cavity protection contract."""

import numpy as np
import pytest

from app.conversion.candidate_protection import CandidateProtection
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.experimental_assembly import Budgets, Work
from app.conversion.packing_v8 import pack_volume
from app.conversion.part_catalogue import PART_BY_ID


@pytest.mark.parametrize("part_id", ("3010", "3001"))
@pytest.mark.parametrize("angle", (0, 90, 180, 270))
def test_cavity_checks_and_legal_contacts(part_id: str, angle: int) -> None:
    cavity = np.zeros((10, 10, 6), bool)
    allowed = np.ones((10, 10, 8), bool)
    part = BrickPlacement(PART_BY_ID[part_id], GridPosition(1, 1, 0), angle, "black")
    checker = CandidateProtection(allowed, cavity)
    assert checker(part)
    cavity[1, 1, 3] = True
    checker = CandidateProtection(allowed, cavity)
    assert not checker(part)
    assert checker.counts["cavity stud"] == 1
    cavity[1, 1, 3] = False
    cavity[1, 1, 0] = True
    checker = CandidateProtection(allowed, cavity)
    assert not checker(part)
    assert checker.counts["cavity body"] == 1


def test_packer_rejects_stud_intrusion_and_keeps_legal_cell() -> None:
    target = np.ones((2, 1, 1), bool)
    cavity = np.zeros((2, 1, 2), bool)
    cavity[0, 0, 1] = True
    checker = CandidateProtection(np.ones((2, 1, 3), bool), cavity)
    result = pack_volume(target, color_key="black", candidate_allowed=checker)
    assert result.stop_reason == "uncovered target cells"
    assert len(result.placements) == 1
    assert result.placements[0].position.x == 1
    assert checker.counts["cavity stud"] > 0
    assert pack_volume(target).stop_reason is None


def test_protection_work_limit_stops_packing() -> None:
    checker = CandidateProtection(
        np.ones((2, 1, 3), bool),
        np.zeros((2, 1, 2), bool),
        work=Work(limits=Budgets(protection_queries=1)),
    )
    result = pack_volume(np.ones((2, 1, 1), bool), color_key="black", candidate_allowed=checker)
    assert result.stop_reason == "candidate protection limit"
    assert checker.counts["work limit"] == 1


def test_prefilter_uses_the_same_immutable_cavity_as_authoritative_validation() -> None:
    cavity = np.zeros((2, 1, 2), bool)
    checker = CandidateProtection(np.ones((2, 1, 3), bool), cavity)
    cavity[0, 0, 1] = True
    candidate = BrickPlacement(PART_BY_ID["3024"], GridPosition(0, 0, 0), 0, "black")
    assert checker(candidate)
    assert not checker.cavity.flags.writeable
