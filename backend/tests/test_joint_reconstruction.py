from itertools import combinations

import numpy as np
import pytest

from app.conversion import experimental_assembly as mech
from app.conversion import joint_reconstruction as joint
from scripts.run_catalogue_milestone_5a import stock


def test_exhaustive_audited_optimum() -> None:
    foundation = (stock("3023"),)
    candidates = (
        stock("3024", z=1),
        stock("54200", z=2),
        stock("3005", z=1),
        stock("3024", x=1, z=3),
    )
    allowed = np.ones((2, 1, 6), dtype=bool)
    target = frozenset(
        (x, y, z) for x in range(8) for y in range(4) for z in range(12) if z < 4 + x
    )
    result = joint.solve(foundation, candidates, allowed, frozenset(), target, 4)
    scores = []
    for count in range(len(candidates) + 1):
        for subset in combinations(candidates, count):
            parts = foundation + subset
            try:
                assembly = mech.Assembly.build(parts, allowed, frozenset(), 4, mech.Work())
                assembly.audit(4, mech.Work())
                if len(assembly.groups) != 1:
                    continue
            except ValueError:
                continue
            cells = frozenset().union(*(joint.occupancy(p, mech.geometry(p)) for p in parts))
            scores.append((len(cells ^ target), count))
    assert result.status == "OPTIMAL"
    assert result.audit_error is None
    assert (result.primary, len(result.placements) - 1) == min(scores)


def test_limits_and_identity() -> None:
    p = stock("3024", z=1)
    assert joint.identity(p) == joint.identity(stock("3024", z=1))
    with pytest.raises(ValueError, match="duplicate"):
        joint.solve((stock("3024"),), (p, p), np.ones((1, 1, 4), bool), frozenset(), frozenset(), 3)
    result = joint.solve(
        (stock("3024"),), (p,) * 513, np.ones((1, 1, 4), bool), frozenset(), frozenset(), 3
    )
    assert result.status == "INCOMPLETE"
    assert result.incomplete_reason == "candidate or pair limit"


@pytest.mark.parametrize(
    "protected,cap", [(frozenset(), 4), (frozenset({(0, 0, 7)}), 4), (frozenset(), 1)]
)
def test_support_protection_and_cap(protected: frozenset[tuple[int, int, int]], cap: int) -> None:
    foundation = (stock("3024"),)
    support = stock("3024", z=1)
    slope = stock("54200", z=2)
    floating = stock("3024", z=4)
    target = frozenset().union(
        *(joint.occupancy(p, mech.geometry(p)) for p in (foundation[0], support, slope, floating))
    )
    result = joint.solve(
        foundation, (support, slope, floating), np.ones((1, 1, 6), bool), protected, target, cap
    )
    assert result.status == "OPTIMAL"
    assert result.audit_error is None
    assert result.placements[:1] == foundation
    assert floating not in result.placements
    if protected or cap == 1:
        assert result.placements == foundation
    else:
        assert support in result.placements and slope in result.placements


def test_complete_feasible_set_and_forced_joint_witness() -> None:
    foundation = (stock("3024"),)
    support = stock("3024", z=1)
    slope = stock("54200", z=2)
    floating = stock("3024", z=5)
    overlap = stock("3005", z=1)
    candidates = (support, slope, floating, overlap)
    allowed = np.ones((1, 1, 7), dtype=bool)
    target = frozenset().union(
        *(joint.occupancy(p, mech.geometry(p)) for p in foundation + (support, slope))
    )
    valid = []
    for mask in range(1 << len(candidates)):
        bits = tuple(bool(mask & (1 << i)) for i in range(len(candidates)))
        parts = foundation + tuple(
            p for p, selected in zip(candidates, bits, strict=True) if selected
        )
        try:
            assembly = mech.Assembly.build(parts, allowed, frozenset(), 4, mech.Work())
            assembly.audit(4, mech.Work())
            audit_valid = len(assembly.groups) == 1
        except ValueError:
            audit_valid = False
        result = joint.solve(
            foundation, candidates, allowed, frozenset(), target, 4, fixed_selection=bits
        )
        assert (result.status == "OPTIMAL" and result.audit_error is None) == audit_valid, bits
        if audit_valid:
            cells = frozenset().union(*(joint.occupancy(p, mech.geometry(p)) for p in parts))
            assert result.primary == len(cells ^ target)
            valid.append((len(cells ^ target), sum(bits)))
    unrestricted = joint.solve(foundation, candidates, allowed, frozenset(), target, 4)
    assert (unrestricted.primary, len(unrestricted.placements) - 1) == min(valid)
    unsupported = joint.solve(
        foundation,
        candidates,
        allowed,
        frozenset(),
        target,
        4,
        fixed_selection=(False, True, False, False),
    )
    assert unsupported.status == "INFEASIBLE"
    forced = joint.solve(
        foundation, candidates, allowed, frozenset(), target, 4, require_slope=True
    )
    assert forced.status == "OPTIMAL" and forced.audit_error is None
    assert support in forced.placements and slope in forced.placements


@pytest.mark.parametrize("protected,cap", [(frozenset({(0, 0, 7)}), 3), (frozenset(), 1)])
def test_feasible_sets_with_protection_and_cap(
    protected: frozenset[tuple[int, int, int]], cap: int
) -> None:
    foundation = (stock("3024"),)
    candidates = (stock("3024", z=1), stock("54200", z=2))
    allowed = np.ones((1, 1, 5), bool)
    for mask in range(4):
        selected = tuple(bool(mask & (1 << i)) for i in range(2))
        parts = foundation + tuple(p for p, use in zip(candidates, selected, strict=True) if use)
        try:
            audit = mech.Assembly.build(parts, allowed, protected, cap, mech.Work())
            audit.audit(cap, mech.Work())
            valid = len(audit.groups) == 1
        except ValueError:
            valid = False
        result = joint.solve(
            foundation, candidates, allowed, protected, frozenset(), cap, fixed_selection=selected
        )
        assert (result.status == "OPTIMAL" and result.audit_error is None) == valid


def test_work_limits_are_structured(monkeypatch: pytest.MonkeyPatch) -> None:
    foundation = (stock("3024"),)
    allowed = np.ones((1, 1, 5), bool)
    monkeypatch.setattr(joint, "MAX_MEMBERSHIPS", 1)
    result = joint.solve(foundation, (), allowed, frozenset(), frozenset(), 1)
    assert result.status == "INCOMPLETE"
    assert result.incomplete_reason == "occupancy membership limit"


@pytest.mark.parametrize("key", ["54200", "3039", "3298", "93606", "24299", "24307"])
def test_expanded_families_match_independent_audit(key: str) -> None:
    foundation = (stock("3020"),)
    candidates = (stock(key, z=1), stock("3024", x=3, z=1))
    allowed = np.ones((4, 2, 5), bool)
    target = frozenset().union(
        *(joint.occupancy(p, mech.geometry(p)) for p in foundation + candidates)
    )
    scores = []
    for mask in range(4):
        bits = tuple(bool(mask & (1 << i)) for i in range(2))
        parts = foundation + tuple(p for p, on in zip(candidates, bits, strict=True) if on)
        try:
            assembly = mech.Assembly.build(parts, allowed, frozenset(), 3, mech.Work())
            assembly.audit(3, mech.Work())
            valid = len(assembly.groups) == 1
        except ValueError:
            valid = False
        result = joint.solve(
            foundation, candidates, allowed, frozenset(), target, 3, fixed_selection=bits
        )
        assert (result.status == "OPTIMAL" and result.audit_error is None) == valid, (key, bits)
        if valid:
            occupied = frozenset().union(*(joint.occupancy(p, mech.geometry(p)) for p in parts))
            assert result.primary == len(occupied ^ target)
            scores.append((len(occupied ^ target), sum(bits)))
    result = joint.solve(foundation, candidates, allowed, frozenset(), target, 3)
    assert (result.primary, len(result.placements) - 1) == min(scores)


def test_pair_order_invariance() -> None:
    lower = stock("3020")
    for key in ("54200", "3039", "3298", "93606", "24299", "24307"):
        upper = stock(key, z=1)
        placements = {0: lower, 1: upper}
        shapes = {i: mech.geometry(p) for i, p in placements.items()}
        outcomes = []
        for a, b in ((0, 1), (1, 0)):
            try:
                outcomes.append(mech.pair_edges(a, b, placements, shapes, mech.Work()))
            except ValueError as exc:
                outcomes.append(str(exc))
        assert outcomes[0] == outcomes[1]


def test_final_audit_failure_is_retained(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail_audit(self: mech.Assembly, cap: int, work: mech.Work) -> None:
        raise ValueError("injected audit failure")

    monkeypatch.setattr(mech.Assembly, "audit", fail_audit)
    result = joint.solve(
        (stock("3024"),), (), np.ones((1, 1, 2), bool), frozenset(), frozenset(), 1
    )
    assert result.status == "OPTIMAL"
    assert result.audit_error == "injected audit failure"


def test_unmatched_studs_and_disconnected_elevated_chain() -> None:
    foundation = (stock("3020"),)
    wedge = stock("24299", z=1)
    allowed = np.ones((4, 2, 5), bool)
    with pytest.raises(ValueError, match="stud clearance"):
        mech.Assembly.build(foundation + (wedge,), allowed, frozenset(), 2, mech.Work())
    for order in ((wedge, stock("3024", x=3, z=1)), (stock("3024", x=3, z=1), wedge)):
        result = joint.solve(
            foundation, order, allowed, frozenset(), frozenset(), 3, fixed_selection=(True, True)
        )
        assert result.status == "INFEASIBLE"
    isolated = (stock("3024", x=1, z=1), stock("3024", x=1, z=2))
    base = (stock("3024"),)
    with pytest.raises(ValueError, match="support unreachable"):
        mech.Assembly.build(base + isolated, np.ones((2, 1, 4), bool), frozenset(), 3, mech.Work())
    result = joint.solve(
        base,
        isolated,
        np.ones((2, 1, 4), bool),
        frozenset(),
        frozenset(),
        3,
        fixed_selection=(True, True),
    )
    assert result.status == "INFEASIBLE"
