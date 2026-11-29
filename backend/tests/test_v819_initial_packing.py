import numpy as np
import pytest

from app.conversion import core
from app.conversion.packing_v8 import pack_volume
from app.conversion.v819_initial_packing import (
    JointPlan,
    SupportReservation,
    SurfaceSample,
    beam_layouts,
    choose_joint_plan,
    geometry_decision,
    rank_calibration,
)


def sample(ray: int, x: float = 0.0) -> SurfaceSample:
    return SurfaceSample((x, 0.0, 0.0), (0.0, 0.0, 1.0), ray)


def test_candidate_score_does_not_double_count_claimed_rays() -> None:
    triangles = np.asarray([[[0, -1, 0], [0, 1, 0], [1, 0, 0]]], dtype=float)
    decision = geometry_decision(triangles, [sample(1), sample(2)], claimed_rays=frozenset({1}))
    assert decision.contribution.covered_rays == (2,)


def test_occluded_or_distant_candidates_get_no_visible_credit() -> None:
    triangles = np.asarray([[[100, 0, 0], [100, 1, 0], [100, 0, 1]]], dtype=float)
    decision = geometry_decision(triangles, [sample(1)])
    assert decision.rejected == "no visible source contribution"


def test_joint_planner_accounts_for_shared_support_reservations() -> None:
    reservation = SupportReservation((0, 0, 1), frozenset({(0, 0, 0)}), 2)
    plans = choose_joint_plan([JointPlan("b", reservation, 2.0), JointPlan("a", reservation, 1.0)])
    assert [plan.candidate_id for plan in plans] == ["b"]


def test_beam_and_calibration_are_deterministic() -> None:
    assert beam_layouts([(("b",), 2), (("a",), 2), (("c",), 1)], width=2) == (
        (("a",), 2),
        (("b",), 2),
    )
    result = rank_calibration([3, 2, 1], [2, 3, 1], top_k=2)
    assert result["topKRetention"] == 1.0


def test_limits_are_explicit() -> None:
    with pytest.raises(ValueError):
        beam_layouts([], width=0)


def test_packer_calls_geometry_scorer_and_acceptance_callback() -> None:
    target = np.ones((2, 1, 1), dtype=bool)
    observed: list[core.BrickPlacement] = []
    result = pack_volume(
        target,
        max_operations=100,
        geometry_scorer=lambda placement: float(placement.brick_type.length_studs),
        placement_accepted=observed.append,
    )
    assert result.placements == tuple(observed)
    assert result.placements
