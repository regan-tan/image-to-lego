from dataclasses import replace
from itertools import product

import numpy as np
import pytest

from app.conversion import experimental_assembly as a
from app.conversion.core import GridPosition
from scripts.run_catalogue_milestone_5a import stock


def fixture():
    parts = (stock("3024"), stock("3024", z=1))
    cavity = np.ones((1, 1, 1), dtype=bool)
    # The upper plate's sole stud covers four by four by two microcells.
    records = frozenset((1, 0, (x, y, z)) for x, y, z in product(range(4), range(4), (8, 9)))
    protection = a.HistoricalProtection.create(cavity, parts, records)
    allowed = np.ones((2, 2, 4), dtype=bool)
    return parts, protection, allowed


def test_compact_membership_matches_literal_expansion_and_is_immutable():
    mask = np.zeros((2, 2, 2), dtype=bool)
    mask[0, 1, 0] = True
    mask[1, 0, 1] = True
    protection = a.HistoricalProtection.create(mask, (), frozenset())
    literal = {
        (4 * x + dx, 4 * y + dy, 4 * (z + 2) + dz)
        for x, y, z in np.argwhere(mask)
        for dx, dy, dz in product(range(4), repeat=3)
    }
    work = a.Work()
    for cell in product(range(-1, 10), range(-1, 10), range(-1, 18)):
        assert protection.contains(cell, work) == (cell in literal)
    mask[:] = False
    assert protection.contains((0, 4, 8), work)
    assert not protection.contains((0, 4, 7), work)


def test_exact_membership_build_and_independent_audit():
    parts, protection, allowed = fixture()
    work = a.Work()
    state = a.Assembly.build(parts, allowed, frozenset(), 10, work, historical=protection)
    state.audit(10, a.Work())
    assert work.counts["protection queries"] > 0
    assert work.counts["validation work"] >= work.counts["protection queries"]
    with pytest.raises(a.WorkLimit):
        protection.contains((0, 0, 8), a.Work(a.Budgets(validation_work=0)))
    with pytest.raises(a.WorkLimit, match="protection query limit"):
        protection.contains((0, 0, 8), a.Work(a.Budgets(protection_queries=0)))


def test_rejects_body_and_new_stud_and_preserves_explicit_protection():
    parts, protection, allowed = fixture()
    with pytest.raises(ValueError, match="cavity body"):
        a.permissions(
            stock("3024", z=2),
            a.geometry(stock("3024", z=2)),
            allowed,
            frozenset(),
            a.Work(),
            owner=2,
            historical=protection,
        )
    shape = a.geometry(parts[1])
    with pytest.raises(ValueError, match="cavity stud"):
        a.permissions(
            parts[1], shape, allowed, frozenset(), a.Work(), owner=2, historical=protection
        )
    with pytest.raises(ValueError, match="protected stud"):
        a.Assembly.build(
            parts, allowed, frozenset({(0, 0, 8)}), 10, a.Work(), historical=protection
        )


def test_registry_rejects_wrong_owner_pose_stud_and_extra_or_missing_membership():
    parts, protection, allowed = fixture()
    record = next(iter(protection.exceptions))
    for records in (
        protection.exceptions - {record},
        protection.exceptions | {(0, record[1], record[2])},
        protection.exceptions | {(1, 9, record[2])},
        protection.exceptions | {(1, 0, (0, 0, 10))},
    ):
        with pytest.raises(ValueError, match="cavity stud|exception disagreement"):
            a.Assembly.build(
                parts,
                allowed,
                frozenset(),
                10,
                a.Work(),
                historical=replace(protection, exceptions=frozenset(records)),
            )
    moved = replace(parts[1], position=GridPosition(1, 0, 1))
    with pytest.raises(ValueError, match="baseline mismatch"):
        a.Assembly.build(
            (parts[0], moved), allowed, frozenset(), 10, a.Work(), historical=protection
        )
    with pytest.raises(ValueError, match="cavity stud"):
        a.permissions(
            moved,
            a.geometry(parts[1]),
            allowed,
            frozenset(),
            a.Work(),
            owner=1,
            historical=protection,
        )
    with pytest.raises(ValueError, match="cavity stud"):
        a.permissions(
            replace(parts[1], color="white"),
            a.geometry(parts[1]),
            allowed,
            frozenset(),
            a.Work(),
            owner=1,
            historical=protection,
        )


def test_storage_volume_and_exception_limits(monkeypatch):
    parts, protection, _ = fixture()
    monkeypatch.setattr(a, "MAX_CAVITY_STORAGE_CELLS", 1)
    with pytest.raises(ValueError, match="storage"):
        a.HistoricalProtection.create(np.zeros((1, 1, 2), bool), parts, frozenset())
    monkeypatch.setattr(a, "MAX_CAVITY_MICROCELLS", 63)
    with pytest.raises(ValueError, match="volume"):
        a.HistoricalProtection.create(np.ones((1, 1, 1), bool), parts, frozenset())
    monkeypatch.setattr(a, "MAX_CAVITY_MICROCELLS", 64)
    monkeypatch.setattr(a, "MAX_INHERITED_STUD_MEMBERSHIPS", 1)
    with pytest.raises(ValueError, match="exception"):
        a.HistoricalProtection.create(np.ones((1, 1, 1), bool), parts, protection.exceptions)


def test_retirement_nontransfer_and_failed_transaction_rollback():
    parts = (stock("3024"), stock("3005", z=1))
    cavity = np.zeros((1, 1, 3), dtype=bool)
    cavity[0, 0, 2] = True
    records = frozenset((1, 0, (x, y, z)) for x, y, z in product(range(4), range(4), (16, 17)))
    protection = a.HistoricalProtection.create(cavity, parts, records)
    allowed = np.ones((1, 1, 5), dtype=bool)
    state = a.Assembly.build(parts, allowed, frozenset(), 10, a.Work(), historical=protection)
    with pytest.raises(ValueError, match="cavity stud"):
        state.propose({1}, (parts[1],), 10, a.Work())
    assert state.historical == protection and state.next_id == 2
    removed = state.propose(
        {1}, (stock("3024", z=1), stock("3024", z=2)), 10, a.Work(), independent=False
    )
    assert removed.historical is not None and not removed.historical.exceptions
    removed.audit(10, a.Work())
    with pytest.raises(ValueError, match="cavity stud"):
        removed.propose(set(), (parts[1],), 10, a.Work())
    assert state.historical == protection


def test_default_absolute_protection_unchanged():
    parts, _, allowed = fixture()
    a.Assembly.build(parts, allowed, frozenset(), 10, a.Work()).audit(10, a.Work())
    with pytest.raises(ValueError, match="protected stud"):
        a.Assembly.build(parts, allowed, frozenset({(0, 0, 8)}), 10, a.Work())
