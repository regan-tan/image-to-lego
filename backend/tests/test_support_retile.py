"""Focused tests for the opt-in M10B transaction alternative."""

from dataclasses import replace
from types import MappingProxyType

import numpy as np
import pytest

from app.conversion import iterative_reconstruction as r
from app.conversion import specialised_reconstruction as old
from app.conversion.experimental_assembly import (
    Assembly,
    Budgets,
    HistoricalProtection,
    Work,
    WorkLimit,
)
from app.conversion.v83_mechanics import AssemblyIndex
from scripts.run_catalogue_milestone_5a import evidence as fixture_evidence
from scripts.run_catalogue_milestone_5a import stock
from scripts.run_catalogue_milestone_10b_fixtures import diagonal


def fixture() -> tuple[Assembly, Work]:
    work = Work()
    parts = (stock("3020"), stock("3020", z=1))
    return Assembly.build(parts, np.ones((4, 2, 8), bool), frozenset(), 30, work), work


def test_obstructing_owner_retile_is_audited_without_mutation() -> None:
    state, work = fixture()
    primary = stock("24299", z=2)
    with pytest.raises(ValueError, match="stud clearance"):
        state.propose(set(), (primary,), 30, work)
    original = dict(state.placements)
    alternatives = list(r.support_retile(state, primary, set(), (primary,), {0, 1}, work))
    assert len(alternatives) == 1
    removed, added = alternatives[0]
    assert removed == {1}
    replacement = state.propose(removed, added, 30, work)
    replacement.audit(30, Work())
    assert dict(state.placements) == original
    assert primary in replacement.placements.values()


def test_foundation_and_removal_limit_are_not_repairable() -> None:
    state, work = fixture()
    primary = stock("24299", z=1)
    assert not list(r.support_retile(state, primary, set(), (primary,), {0}, work))
    assert not list(
        r.support_retile(state, primary, set(range(r.MAX_REMOVED_PARTS)), (primary,), {0, 1}, work)
    )


def test_alternative_respects_addition_limit() -> None:
    state, work = fixture()
    primary = stock("24299", z=2)
    oversized_repacking = (primary,) * r.MAX_ADDED_PARTS
    assert not list(r.support_retile(state, primary, set(), oversized_repacking, {0, 1}, work))
    assert len(state.placements) == 2


def test_permission_protection_and_part_cap_reject_without_mutation() -> None:
    state, work = fixture()
    primary = stock("24299", z=2)
    removed, added = next(r.support_retile(state, primary, set(), (primary,), {0, 1}, work))
    baseline = dict(state.placements)
    allowed = state.allowed.copy()
    allowed[0, 0, 2] = False
    for altered, cap in (
        (replace(state, allowed=allowed), 30),
        (replace(state, protected=frozenset({(0, 0, 8)})), 30),
        (state, 2),
    ):
        with pytest.raises(ValueError):
            altered.propose(removed, added, cap, work)
        assert dict(state.placements) == baseline


def test_deadline_stops_discovery_without_mutation() -> None:
    state, _ = fixture()
    original = dict(state.placements)
    with pytest.raises(WorkLimit, match="deadline"):
        list(
            r.support_retile(
                state,
                stock("24299", z=2),
                set(),
                (stock("24299", z=2),),
                {0, 1},
                Work(Budgets(seconds=0)),
            )
        )
    assert dict(state.placements) == original


def test_validation_work_limit_stops_discovery_without_mutation() -> None:
    state, _ = fixture()
    original = dict(state.placements)
    primary = stock("24299", z=2)
    with pytest.raises(WorkLimit, match="validation work limit"):
        list(
            r.support_retile(
                state, primary, set(), (primary,), {0, 1}, Work(Budgets(validation_work=0))
            )
        )
    assert dict(state.placements) == original


def test_historical_owner_scan_obeys_protection_work_limit() -> None:
    state, _ = fixture()
    original = dict(state.placements)
    historical = HistoricalProtection.create(
        np.zeros((1, 1, 1), bool), tuple(state.placements.values()), frozenset({(1, 0, (0, 0, 0))})
    )
    state = replace(state, historical=historical)
    primary = stock("24299", z=2)
    with pytest.raises(WorkLimit, match="protection query limit"):
        list(
            r.support_retile(
                state, primary, set(), (primary,), {0, 1}, Work(Budgets(protection_queries=0))
            )
        )
    assert dict(state.placements) == original


def test_exhausted_support_allowance_does_not_try_alternatives() -> None:
    state, _ = fixture()
    parts = tuple(state.placements.values())
    index = AssemblyIndex.build(parts, state.allowed, expanded=True)
    frames = fixture_evidence(index, diagonal())
    result = r.reconstruct(
        parts,
        state.allowed,
        (((0, 0, 2), False),),
        frames,
        30,
        admission=old.Admission(frozenset({"24299"})),
        candidate_limits=replace(old.DEFAULT_LIMITS, support_plans=0),
        support_aware=True,
    )
    assert result.placements == parts
    assert result.work["alternative trials"] == 0
    assert result.work["alternative owners examined"] == 0


def test_independent_audit_detects_corrupted_alternative() -> None:
    state, work = fixture()
    primary = stock("24299", z=2)
    removed, added = next(r.support_retile(state, primary, set(), (primary,), {0, 1}, work))
    trial = state.propose(removed, added, 30, work)
    damaged = dict(trial.placements)
    damaged[trial.next_id] = stock("3024", z=7)
    with pytest.raises(ValueError):
        replace(trial, placements=MappingProxyType(damaged)).audit(30, Work())
