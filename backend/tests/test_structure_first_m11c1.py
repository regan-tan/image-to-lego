import numpy as np
import pytest

from app.conversion import experimental_assembly as mech
from scripts.recover_structure_m11c1 import candidates, search
from scripts.run_catalogue_milestone_5a import stock


def limits():
    return {
        "seconds": 30,
        "pairChecks": 2000,
        "retainedCandidates": 100,
        "arrangements": 24,
        "partCap": 8,
    }


def test_candidates_are_deterministic_and_apply_foundation_offset() -> None:
    missing = np.ones((1, 1, 1), bool)
    first = candidates(missing, 100, 1000)
    assert first == candidates(missing, 100, 1000)
    assert first and all(p.position.z == 2 for p in first)
    assert all(p.brick_type.part_id == "3024" for p in first)
    with pytest.raises(mech.WorkLimit, match="enumeration"):
        candidates(missing, 100, 1)
    with pytest.raises(mech.WorkLimit, match="retained"):
        candidates(missing, 0, 1000)


def test_additive_search_keeps_baseline_and_support() -> None:
    allowed = np.ones((1, 1, 5), bool)
    parts = (stock("3024"), stock("3024", z=1))
    state = mech.Assembly.build(parts, allowed, frozenset(), 8, mech.Work())
    result = search(state, candidates(np.ones((1, 1, 1), bool), 100, 1000), limits())
    assert result["added"] == (stock("3024", z=2),)
    assert all(result["state"].placements[i] == p for i, p in enumerate(parts))
    result["state"].audit(8, mech.Work())
    assert len(result["state"].groups) == 1


def test_protected_volume_excludes_addition() -> None:
    parts = (stock("3024"), stock("3024", z=1))
    state = mech.Assembly.build(
        parts, np.ones((1, 1, 5), bool), frozenset({(0, 0, 11)}), 8, mech.Work()
    )
    result = search(state, candidates(np.ones((1, 1, 1), bool), 100, 1000), limits())
    assert result["added"] == ()
    assert result["rejections"]["protected volume"] > 0


def test_part_cap_prevents_addition() -> None:
    parts = (stock("3024"), stock("3024", z=1))
    state = mech.Assembly.build(parts, np.ones((1, 1, 5), bool), frozenset(), 2, mech.Work())
    bound = limits()
    bound["partCap"] = 2
    result = search(state, candidates(np.ones((1, 1, 1), bool), 100, 1000), bound)
    assert result["added"] == ()
    assert result["rejections"]["part budget"] > 0


def test_no_historical_exception_transfer() -> None:
    from itertools import product

    parts = (stock("3024"), stock("3024", z=1))
    records = frozenset((1, 0, (x, y, z)) for x, y, z in product(range(4), range(4), (8, 9)))
    protection = mech.HistoricalProtection.create(np.ones((1, 1, 1), bool), parts, records)
    state = mech.Assembly.build(
        parts, np.ones((1, 1, 5), bool), frozenset(), 8, mech.Work(), historical=protection
    )
    result = search(state, candidates(np.ones((1, 1, 1), bool), 100, 1000), limits())
    assert result["added"] == ()
    assert result["rejections"]["protected cavity body volume"] == 1
    assert result["state"].historical.exceptions == records


def test_audit_failure_is_not_hidden(monkeypatch: pytest.MonkeyPatch) -> None:
    from scripts.recover_structure_m11c1 import audit_additions

    parts = (stock("3024"),)
    state = mech.Assembly.build(parts, np.ones((1, 1, 2), bool), frozenset(), 8, mech.Work())

    def fail(self, cap, work):
        raise ValueError("injected independent audit failure")

    monkeypatch.setattr(mech.Assembly, "audit", fail)
    with pytest.raises(ValueError, match="injected independent audit failure"):
        audit_additions(state, state, 8)


def test_source_component_selection_is_deterministic() -> None:
    from scripts.run_structure_first_m11c1 import handle_faces

    vertices = np.asarray(((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)))
    faces = np.tile(np.asarray([[0, 1, 2]]), (1168, 1))
    assert np.array_equal(handle_faces(vertices, faces), faces)
    with pytest.raises(ValueError, match="not unique"):
        handle_faces(vertices, faces[:-1])


def test_projected_opening_detects_enclosed_rays() -> None:
    from scripts.recover_structure_m11c1 import projected_opening

    visible = np.zeros((7, 7), bool)
    visible[1:6, 1:6] = True
    visible[2:5, 2:5] = False
    opening = projected_opening(visible)
    assert opening.sum() == 9
    assert not (opening & visible).any()


def test_support_aligned_generation_and_retention() -> None:
    from collections import Counter
    from time import monotonic

    from app.conversion.v8_visuals import camera_for
    from app.conversion.v83_surface import ORTHOGRAPHIC_VIEWS
    from scripts.recover_structure_m11c1 import supported_extensions

    parts = (stock("3024"), stock("3024", z=1))
    state = mech.Assembly.build(parts, np.ones((1, 1, 5), bool), frozenset(), 8, mech.Work())
    missing = np.zeros((1, 1, 3), bool)
    missing[0, 0, 0] = True
    bounds = ((0, 0, 2), (1, 1, 4))
    camera = camera_for(np.asarray(((0, 0, 0), (8, 8, 16))), ORTHOGRAPHIC_VIEWS["front"], 32)
    configuration = {
        "generationOperations": 30000,
        "seconds": 30,
        "geometryBuilds": 1000,
        "occupancyMemberships": 100000,
        "pairChecks": 2000,
        "retainedCandidates": 100,
    }
    counters = Counter()
    result = supported_extensions(
        state,
        missing,
        bounds,
        np.zeros((32, 32), bool),
        camera,
        mech.Work(),
        configuration,
        counters,
        monotonic(),
    )
    assert stock("3024", z=2) in result
    assert counters["mechanically eligible"] >= 1
    proposed = state.propose(set(), (stock("3024", z=2),), 8, mech.Work())
    assert proposed.placements[0] == parts[0] and len(proposed.groups) == 1
    limited = dict(configuration, retainedCandidates=0)
    counts = Counter()
    assert (
        supported_extensions(
            state,
            missing,
            bounds,
            np.zeros((32, 32), bool),
            camera,
            mech.Work(),
            limited,
            counts,
            monotonic(),
        )
        == []
    )
    assert counts["retention discarded"] >= 1


def test_opening_witness_blocks_extension() -> None:
    from collections import Counter
    from time import monotonic

    from app.conversion.v8_visuals import camera_for
    from app.conversion.v83_surface import ORTHOGRAPHIC_VIEWS
    from scripts.recover_structure_m11c1 import supported_extensions

    parts = (stock("3024"), stock("3024", z=1))
    state = mech.Assembly.build(parts, np.ones((1, 1, 5), bool), frozenset(), 8, mech.Work())
    missing = np.zeros((1, 1, 3), bool)
    missing[0, 0, 0] = True
    camera = camera_for(np.asarray(((0, 0, 0), (8, 8, 16))), ORTHOGRAPHIC_VIEWS["front"], 32)
    configuration = {
        "generationOperations": 30000,
        "seconds": 30,
        "geometryBuilds": 1000,
        "occupancyMemberships": 100000,
        "pairChecks": 2000,
        "retainedCandidates": 100,
    }
    counts = Counter()
    result = supported_extensions(
        state,
        missing,
        ((0, 0, 2), (1, 1, 4)),
        np.ones((32, 32), bool),
        camera,
        mech.Work(),
        configuration,
        counts,
        monotonic(),
    )
    assert result == []
    assert counts["opening projection"] >= 1


def test_two_support_first_extensions_remain_grounded() -> None:
    from collections import Counter
    from time import monotonic

    from app.conversion.v8_visuals import camera_for
    from app.conversion.v83_surface import ORTHOGRAPHIC_VIEWS
    from scripts.recover_structure_m11c1 import supported_extensions

    parts = (stock("3024"), stock("3024", z=1))
    state = mech.Assembly.build(parts, np.ones((1, 1, 5), bool), frozenset(), 8, mech.Work())
    camera = camera_for(np.asarray(((0, 0, 0), (8, 8, 16))), ORTHOGRAPHIC_VIEWS["front"], 32)
    configuration = {
        "generationOperations": 30000,
        "seconds": 30,
        "geometryBuilds": 1000,
        "occupancyMemberships": 100000,
        "pairChecks": 2000,
        "retainedCandidates": 100,
    }
    missing = np.ones((1, 1, 2), bool)
    for z in (2, 3):
        choices = supported_extensions(
            state,
            missing,
            ((0, 0, 2), (1, 1, 5)),
            np.zeros((32, 32), bool),
            camera,
            mech.Work(),
            configuration,
            Counter(),
            monotonic(),
        )
        part = stock("3024", z=z)
        assert part in choices
        state = state.propose(set(), (part,), 8, mech.Work())
        missing[0, 0, z - 2] = False
    assert len(state.groups) == 1 and len(state.grounded) == 4
    assert tuple(state.placements[i] for i in range(2)) == parts


def test_unreachable_candidates_are_not_generated() -> None:
    from collections import Counter
    from time import monotonic

    from app.conversion.v8_visuals import camera_for
    from app.conversion.v83_surface import ORTHOGRAPHIC_VIEWS
    from scripts.recover_structure_m11c1 import supported_extensions

    state = mech.Assembly.build(
        (stock("3024"),), np.ones((1, 1, 6), bool), frozenset(), 8, mech.Work()
    )
    missing = np.zeros((1, 1, 4), bool)
    missing[0, 0, 2] = True
    camera = camera_for(np.asarray(((0, 0, 0), (8, 8, 16))), ORTHOGRAPHIC_VIEWS["front"], 32)
    configuration = {
        "generationOperations": 30000,
        "seconds": 30,
        "geometryBuilds": 1000,
        "occupancyMemberships": 100000,
        "pairChecks": 2000,
        "retainedCandidates": 100,
    }
    assert not supported_extensions(
        state,
        missing,
        ((0, 0, 4), (1, 1, 6)),
        np.zeros((32, 32), bool),
        camera,
        mech.Work(),
        configuration,
        Counter(),
        monotonic(),
    )
