"""M12B.2 candidate admission, reviewed geometry and frozen selection controls."""

from dataclasses import replace

import numpy as np
import pytest

from app.conversion import iterative_reconstruction as engine
from app.conversion import specialised_qualification as q
from app.conversion import specialised_reconstruction as special
from app.conversion.core import GridPosition
from app.conversion.experimental_assembly import Assembly, GeometryCache, Work, geometry
from scripts import run_catalogue_12b2 as experiment


@pytest.fixture(scope="module")
def frozen() -> dict:
    return experiment.protocol()


def test_explicit_admission_preserves_the_existing_candidate_sequence(frozen: dict) -> None:
    ids = frozen["orderedCandidates"]
    assert ids["B0"] == ()
    assert ids["B1"] == ("54200", "3039", "3298", "93606", "24299", "24307")
    assert ids["B2"] == ids["B1"] + ("3037", "93273", "88930")
    stock = frozen["orderedStocks"]
    assert len(stock["B0"]) == 14
    assert stock["B1"] == stock["B0"] + ids["B1"]
    assert stock["B2"] == stock["B0"] + ids["B2"]
    args = ((3, 2, 3), False, special.Admission(frozenset(ids["B2"])), "black", special.Limits())
    poses = tuple(special.candidates_near(*args))
    assert tuple(dict.fromkeys(p.brick_type.part_id for p in poses)) == ids["B2"]
    assert poses == tuple(special.candidates_near(*args))
    screened = engine.enumerate_screening_poses(*args, Work())
    for key in special.M12B_SURFACE_IDS:
        assert {p.orientation_degrees for p in screened if p.brick_type.part_id == key} == {
            0,
            90,
            180,
            270,
        }
    with pytest.raises(ValueError, match="explicitly reviewed"):
        special.Admission(frozenset((*ids["B2"], "50950")))


@pytest.mark.parametrize(
    ("identity", "prisms", "studs", "receivers"),
    [("3037", 2, 4, 8), ("93273", 14, 0, 2), ("88930", 6, 0, 8)],
)
def test_new_candidates_score_and_validate_on_the_same_reviewed_geometry(
    identity: str,
    prisms: int,
    studs: int,
    receivers: int,
) -> None:
    work, cache = Work(), GeometryCache()
    for turn in q.QUARTER_TURNS:
        part = replace(experiment.placement(identity, 1, 1, 2), orientation_degrees=turn)
        cached = cache.get(part, work)
        direct = geometry(part)
        assert len(cached.bodies) == prisms
        assert len(cached.studs) == studs
        assert len(cached.receivers) == receivers
        assert {c.coordinate[2] for c in cached.receivers} == {part.position.z}
        assert cached.coverage == direct.coverage == q.world_occupancy(part, positive_volume=True)
        np.testing.assert_array_equal(cached.triangles, special.placement_triangles(part))
        np.testing.assert_array_equal(cached.triangles, direct.triangles)
        for a, b in zip(cached.bodies, direct.bodies, strict=True):
            np.testing.assert_array_equal(a, b)


def test_raised_underside_gap_does_not_admit_a_raised_connector() -> None:
    part = experiment.placement("93273", 1, 1, 1)
    left = experiment.placement("3024", 1, 1, 0)
    right = experiment.placement("3024", 4, 1, 0)
    middle = replace(left, position=GridPosition(2, 1, 0))
    allowed = np.ones((7, 5, 6), dtype=bool)
    allowed[2:4, 1, 1] = False
    gap = frozenset({(8, 4, 7), (15, 4, 7)})
    state = Assembly.build((left, right), allowed, gap, 5, Work())
    assert state.propose(set(), (part,), 5, Work()).edges == {(0, 2), (1, 2)}
    # No middle receiver, even though material permission leaves its opening clear.
    unsupported = Assembly.build((middle,), allowed, gap, 5, Work())
    with pytest.raises(ValueError, match="support unreachable"):
        unsupported.propose(set(), (part,), 5, Work())
    assert tuple(unsupported.placements.values()) == (middle,)
    assert unsupported.version == 0
    assert {
        column[0].position.x
        for column in special.support_plans(
            part,
            (middle,),
            special.Limits(),
            mixed_stock=True,
        )
        if column
    } == {1, 4}


@pytest.mark.parametrize("identity", ["93273", "88930"])
def test_studless_roof_cannot_keep_a_retained_upper_part_grounded(identity: str) -> None:
    place = experiment.placement
    stock = (place("3710", 1, 1, 0), place("3710", 1, 1, 1), place("3710", 1, 1, 2))
    roof = place(identity, 1, 1, 1)
    upper = place("3024", 1, 1, 3)  # over the low toe, clear of the nominal body
    allowed = np.ones((7, 5, 6), dtype=bool)
    state = Assembly.build((*stock, upper), allowed, frozenset(), 8, Work())
    with pytest.raises(ValueError, match="support unreachable"):
        state.propose({1, 2}, (roof,), 8, Work())
    assert tuple(state.placements.values()) == (*stock, upper)
    state.audit(8, Work())


@pytest.mark.parametrize(
    ("name", "selected"), [("incline", "3037"), ("broad-curve", "88930"), ("flat", None)]
)
def test_frozen_surface_selection(name: str, selected: str | None, frozen: dict) -> None:
    run = experiment.run_arm(frozen, name, "B2")
    assert run["audit"]["status"] == "passed"
    assert run["audit"]["foundationPreserved"]
    assert all(status["enteredEnumeration"] for status in run["newIdentities"].values())
    assert [
        key for key, row in run["newIdentities"].items() if row["finalCommittedPlacements"]
    ] == ([selected] if selected else [])
    assert len(run["result"]["transactions"]) == int(selected is not None)
    if selected:
        committed = run["newIdentities"][selected]["finalCommittedPlacements"]
        assert committed == run["result"]["transactions"][0]["addedPlacements"]


def test_bridge_retiling_collision_is_reproducible_and_rolls_back(frozen: dict) -> None:
    target = frozen["targets"]["bridge"]
    parts, allowed, protected = experiment.assembly_inputs(target, frozen["grid"])
    state = Assembly.build(parts, allowed, protected, frozen["cap"], Work())
    run = experiment.run_arm(frozen, "bridge", "B2")
    result = run["result"]
    assert not result["transactions"]
    aligned = [
        row
        for row in result["candidates"]
        if row["partId"] == "93273" and row["position"] == [1, 1, 2]
    ]
    assert [row["rotation"] for row in aligned] == [0, 180]
    for row in aligned:
        assert row["failure"] == "body collision"
        removed = set(row["removedOwners"])
        repacked = engine.repack(state, experiment.decode(row), removed, "black")
        assert repacked is not None
        candidate, leftover = repacked
        assert leftover == experiment.placement("3710", 1, 1, 4)
        assert q.bodies_overlap(candidate, leftover)
        # The bare candidate can attach to both end posts. The frozen retiler
        # keeps the removed 3010's upper course, so the attempted plan fails.
        assert state.propose(removed, (candidate,), 20, Work()).edges == {
            (0, 1),
            (0, 2),
            (1, 4),
            (2, 4),
        }
        with pytest.raises(ValueError, match="body collision"):
            state.propose(removed, repacked, 20, Work())
    assert result["finalPlacements"] == target["startingAssembly"]
    assert tuple(state.placements.values()) == parts
