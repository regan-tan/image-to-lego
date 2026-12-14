"""Recorded-owner conflict and transaction contract checks."""

from collections import Counter

import numpy as np
import pytest

from app.conversion import experimental_assembly as mech
from app.conversion import iterative_reconstruction as engine
from scripts.permission_first_m11c1c import templates
from scripts.run_catalogue_milestone_5a import stock
from scripts.run_retile_m11c2 import coarse, discover


def test_complete_conflicts_found_in_both_overlapped_owners(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from scripts import run_retile_m11c2 as experiment

    monkeypatch.setattr(experiment, "SCOPE", ((0, 0, 0), (2, 1, 5)))
    parts = (stock("3023"), stock("3024", z=1), stock("3024", x=1, z=1))
    state = mech.Assembly.build(parts, np.ones((2, 1, 5), bool), frozenset(), 8, mech.Work())
    lookup = {(t.part_id, t.angle): t for t in templates()}
    row = discover(
        state,
        stock("3023", z=1),
        mech.Work(),
        {
            "permissionLookups": 10000,
            "geometry": 100,
            "coverageMemberships": 10000,
            "pairChecks": 1000,
            "ownersPerTransaction": 3,
        },
        Counter(),
        lookup,
        set(),
    )
    assert {r["owner"] for r in row["conflicts"]} == {1, 2}
    assert set(row["removedOwners"]) == {1, 2}


def test_existing_repack_and_atomic_replacement_keep_ground() -> None:
    parts = (stock("3024"), stock("3005", z=1))
    state = mech.Assembly.build(parts, np.ones((1, 1, 6), bool), frozenset(), 8, mech.Work())
    primary = stock("3024", z=1)
    proposal = engine.repack(state, primary, {1}, "black")
    assert proposal is not None
    final = state.propose({1}, proposal, 8, mech.Work())
    assert state.placements[1] == parts[1]
    assert final.placements[0] == parts[0]
    final.audit(8, mech.Work())
    assert len(final.groups) == 1


def test_coverage_is_counted_as_union_and_audit_failure_propagates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    p = stock("3024", z=2)
    assert coarse(mech.geometry(p), (1, 1, 4)) == {(0, 0, 0)}
    state = mech.Assembly.build(
        (stock("3024"),), np.ones((1, 1, 4), bool), frozenset(), 8, mech.Work()
    )

    def fail(self, cap, work):
        raise ValueError("injected audit failure")

    monkeypatch.setattr(mech.Assembly, "audit", fail)
    with pytest.raises(ValueError, match="injected audit failure"):
        state.audit(8, mech.Work())


def test_exception_owner_and_retained_dependency_are_reported(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from scripts import run_retile_m11c2 as experiment

    monkeypatch.setattr(experiment, "SCOPE", ((0, 0, 0), (1, 1, 5)))
    parts = (stock("3024"), stock("3024", z=1), stock("3024", z=2))
    state = mech.Assembly.build(parts, np.ones((1, 1, 5), bool), frozenset(), 8, mech.Work())
    lookup = {(t.part_id, t.angle): t for t in templates()}
    bounds = {
        "permissionLookups": 10000,
        "geometry": 100,
        "coverageMemberships": 10000,
        "pairChecks": 1000,
        "ownersPerTransaction": 3,
    }
    row = discover(state, stock("3024", z=1), mech.Work(), bounds, Counter(), lookup, {1})
    assert row["protectedOwners"] == [1]
    assert row["retainedDependents"] == [2]
    with pytest.raises(ValueError, match="support unreachable|retained dependency"):
        state.propose({1}, (), 8, mech.Work())
    assert tuple(state.placements.values()) == parts


def test_candidate_outside_declared_scope_is_rejected() -> None:
    state = mech.Assembly.build(
        (stock("3024"),), np.ones((2, 2, 4), bool), frozenset(), 8, mech.Work()
    )
    lookup = {(t.part_id, t.angle): t for t in templates()}
    bounds = {
        "permissionLookups": 10000,
        "geometry": 100,
        "coverageMemberships": 10000,
        "pairChecks": 1000,
        "ownersPerTransaction": 3,
    }
    row = discover(state, stock("3024", z=1), mech.Work(), bounds, Counter(), lookup, set())
    assert row["reason"] == "candidate outside scope"
