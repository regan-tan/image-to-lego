"""M5A admission, hard gates, immutable transactions and real fixture controls."""

from dataclasses import replace

import numpy as np
import pytest

from app.conversion import specialised_reconstruction as r
from app.conversion.core import GridPosition
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.v83_mechanics import AssemblyIndex
from app.conversion.v84_reconstruction import patch_gain
from scripts.run_catalogue_milestone_5a import (
    evidence,
    fixture,
    metrics,
    negative_controls,
    stock,
    target_prism,
)


def test_admission_is_explicit_independent_and_closed() -> None:
    for key in (*r.EXPERIMENTAL_IDS, "50950", "unknown", "4286"):
        if key in r.EXPERIMENTAL_IDS:
            admission = r.Admission(frozenset((key,)))
            options = tuple(r.candidates_near((2, 2, 3), False, admission, "black", r.Limits()))
            assert options and {p.brick_type.part_id for p in options} == {key}
            assert not PART_BY_ID[key].fitter_enabled
        else:
            with pytest.raises(ValueError, match="explicitly reviewed"):
                r.Admission(frozenset((key,)))
    assert not tuple(r.candidates_near((0, 0, 2), False, r.DISABLED, "black", r.Limits()))


@pytest.mark.parametrize("key", r.EXPERIMENTAL_IDS)
def test_generation_deterministic_and_square_turns_preserved(key: str) -> None:
    args = ((2, 2, 3), False, r.Admission(frozenset((key,))), "black", r.Limits())
    first = tuple(r.candidates_near(*args))
    assert first == tuple(r.candidates_near(*args))
    assert {p.orientation_degrees for p in first} == {0, 90, 180, 270}
    placed = [replace(first[0], orientation_degrees=a) for a in r.q.QUARTER_TURNS]
    assert len({r.q.world_occupancy(p, positive_volume=True) for p in placed}) == 4


@pytest.mark.parametrize("key", r.EXPERIMENTAL_IDS)
def test_real_generation_scoring_installation_and_disabled_parity(key: str) -> None:
    index, target, seed = fixture(key)
    frames = evidence(index, target)
    baseline = tuple(index.placements.values())
    owners = index.owners.copy()
    links = {k: v.copy() for k, v in index.links.items()}
    disabled = r.reconstruct(index, iter(((seed, False),)), frames, 12)
    assert disabled.placements == baseline and not disabled.candidates
    enabled = r.reconstruct(
        index, iter(((seed, False),)), frames, 12, admission=r.Admission(frozenset((key,)))
    )
    assert enabled.stop == "single transaction accepted"
    installed = [p for p in enabled.placements if p.brick_type.part_id == key]
    assert len(installed) == 1 and installed[0].orientation_degrees == 0
    assert metrics(enabled.placements, frames, baseline)["retainedDependencyChanges"] == {
        "removedAttachmentEdges": 1,
        "addedAttachmentEdges": 1,
        "lostRetainedSupportDirections": 0,
    }
    assert (
        metrics(enabled.placements, frames)["sourceSurfaceLossMm"]
        < metrics(baseline, frames)["sourceSurfaceLossMm"]
    )
    r.q.validate_fixture(enabled.placements)
    assert tuple(index.placements.values()) == baseline
    assert np.array_equal(index.owners, owners) and index.links == links
    accepted = [c for c in enabled.candidates if "final surviving" in c.stages]
    assert len(accepted) == 1
    assert all(c.failure is not None or c in accepted for c in enabled.candidates)
    assert len(enabled.candidates) == sum(c.failure is not None for c in enabled.candidates) + len(
        accepted
    )
    for counts in enabled.funnel().values():
        failures = sum(v for k, v in counts.items() if k.startswith("failure:"))
        assert counts["generated"] == failures + counts.get("final surviving", 0)
    assert accepted[0].record()["bodyPrismsMm"]


@pytest.mark.parametrize("key", r.EXPERIMENTAL_IDS)
def test_flat_region_keeps_rectangles_under_existing_policy(key: str) -> None:
    index, target, seed = fixture(key, flat=True)
    baseline = tuple(index.placements.values())
    result = r.reconstruct(
        index,
        iter(((seed, False),)),
        evidence(index, target),
        12,
        admission=r.Admission(frozenset((key,))),
    )
    assert result.placements == baseline
    assert any(c.failure == "existing selection policy" for c in result.candidates)


def gate(
    parts: tuple[r.BrickPlacement, ...],
    *,
    protected: frozenset[r.MicroCell] = frozenset(),
    cap: int = 12,
    allowed: np.ndarray | None = None,
) -> str | None:
    mask = np.ones((8, 8, 10), bool) if allowed is None else allowed
    return r.validate_trial((), (), parts, mask, protected, cap)[0]


@pytest.mark.parametrize("key", r.EXPERIMENTAL_IDS)
def test_material_protection_and_budget_hard_gates(key: str) -> None:
    index, _, _ = fixture(key)
    support = next(iter(index.placements.values()))
    slope = stock(key, z=1)
    assert gate((support, slope)) is None
    mask = np.ones((8, 8, 10), bool)
    mask[0, 0, 1] = False
    assert gate((support, slope), allowed=mask) == "material permission"
    cell = min(r.q.world_occupancy(slope, positive_volume=True))
    assert gate((support, slope), protected=frozenset((cell,))) == "protected volume"
    assert gate((support, slope), cap=1) == "part budget"
    # Conservative volume cannot be replaced with centre-only coverage.
    fringe = r.q.world_occupancy(slope, positive_volume=True) - r.q.world_occupancy(
        slope, positive_volume=False
    )
    assert fringe
    assert gate((support, slope), protected=frozenset((min(fringe),))) == "protected volume"


@pytest.mark.parametrize("key", r.EXPERIMENTAL_IDS)
def test_invalid_colour_pose_and_canonical_identity(key: str) -> None:
    slope = stock(key, z=1)
    assert gate((replace(slope, color="unknown"),)) == "manufactured colour"
    assert gate((replace(slope, color_id="ldraw:999"),)) == "manufactured colour"
    for pose in (
        replace(slope, orientation_degrees=45),
        replace(slope, position=GridPosition(0, 0, 1.5)),
        replace(slope, brick_type=replace(slope.brick_type, height_plates=9)),
    ):
        assert gate((pose,)) == "identity or pose"


def test_50950_body_does_not_authorize_fitting_and_nonrectangular_retained_fails_closed() -> None:
    assert r.q.qualified_body("50950")
    assert gate((stock("50950"),)) == "unevaluated retained stock"
    index = AssemblyIndex.build(
        (stock("3024"), stock("4286", z=1)), np.ones((3, 1, 4), bool), expanded=True
    )
    result = r.reconstruct(
        index, iter((((0, 0, 3), False),)), (), 12, admission=r.Admission(frozenset(("54200",)))
    )
    assert result.stop == "unevaluated retained stock" and not result.candidates


@pytest.mark.parametrize("key", r.EXPERIMENTAL_IDS)
def test_retained_collision_and_unreachable_support(key: str) -> None:
    slope = stock(key, z=1)
    assert gate((slope,)) == "support unreachable"
    assert gate((slope, stock("3005", z=1))) == "body collision"
    assert gate((stock("3024", x=6), slope)) == "support unreachable"


def test_exact_pair_stud_exemption_does_not_cover_another_intruding_stud() -> None:
    slope = stock("3039", z=1)
    # Valid underside contact does not license a different stud above the toe.
    assert gate((stock("3022"), slope)) is None
    intruder = stock("3024", z=2)
    assert gate((stock("3022"), slope, intruder)) == "body collision"
    # A stud extending into the tall end at a wrong entry plane has no exemption.
    lower = stock("3005", x=1)
    raised = stock("3039", z=2)
    assert gate((lower, raised)) in {"body collision", "stud clearance"}


@pytest.mark.parametrize("key", ("3039", "3298"))
def test_only_plateau_supports_upper_stock(key: str) -> None:
    index, _, _ = fixture(key)
    base = next(iter(index.placements.values()))
    slope = stock(key, z=1)
    plateau = PART_BY_ID[key].length_studs - 1
    assert gate((base, slope, stock("3024", x=plateau, z=4))) is None
    assert gate((base, slope, stock("3024", z=4))) == "support unreachable"
    assert gate((base, slope, stock("54200", x=plateau, z=4))) == "stud clearance"


def test_cheese_cannot_support_top_stock() -> None:
    assert gate((stock("3024"), stock("54200", z=1), stock("3024", z=3))) == "support unreachable"


def test_support_columns_are_real_validated_rectangular_stock() -> None:
    p = stock("54200", z=2)
    plans = list(r.support_plans(p, (stock("3024"),), r.Limits()))
    assert () in plans
    assert any(plan and gate((stock("3024"), *plan, p)) is None for plan in plans)
    assert gate((stock("3024"), stock("3024", x=1, z=1), p)) == "support unreachable"


def test_retained_dependency_cannot_be_dropped_even_when_grounded() -> None:
    lower, old = stock("3024"), stock("3005", z=1)
    # Upper keeps a grounding path through a separate column; the original
    # direct attachment is still an explicit retained dependency to preserve.
    side = (stock("3024", x=1), stock("3005", x=1, z=1))
    bridge = stock("3023", z=4)
    baseline = (lower, old, *side, bridge)
    retained = (lower, *side, bridge)
    failure, passed = r.validate_trial(
        baseline, retained, (stock("54200", z=1),), np.ones((2, 1, 5), bool), frozenset(), 12
    )
    assert failure == "retained dependency" and "support reachable" in passed


@pytest.mark.parametrize(
    "limits,stop",
    (
        (r.Limits(trials=0), "trial limit"),
        (r.Limits(regions=0), "region limit"),
        (r.Limits(validation_pairs=0), "validation work limit"),
        (r.Limits(seconds=0), "deadline"),
        (r.Limits(assembly_parts=0), "input work limit"),
    ),
)
def test_limits_and_complete_rollback(limits: r.Limits, stop: str) -> None:
    index, target, seed = fixture("54200")
    before = tuple(index.placements.values())
    result = r.reconstruct(
        index,
        iter(((seed, False),)),
        evidence(index, target),
        12,
        admission=r.Admission(frozenset(("54200",))),
        limits=limits,
    )
    assert result.stop == stop and result.placements == before
    assert tuple(index.placements.values()) == before


def test_candidate_truncation_and_duplicate_reconciliation() -> None:
    index, target, seed = fixture("54200", flat=True)
    result = r.reconstruct(
        index,
        iter(((seed, False), (seed, False))),
        evidence(index, target),
        12,
        admission=r.Admission(frozenset(("54200",))),
    )
    assert sum(c.failure == "duplicate" for c in result.candidates) == 4
    limited = r.reconstruct(
        index,
        iter(((seed, False),)),
        evidence(index, target),
        12,
        admission=r.Admission(frozenset(("54200",))),
        limits=r.Limits(candidates_per_region=1),
    )
    assert len(limited.candidates) == 1 and limited.truncations["candidates per region"] == 1


def test_final_independent_failure_rolls_back_everything(monkeypatch: pytest.MonkeyPatch) -> None:
    index, target, seed = fixture("54200")
    original = r.q.validate_fixture

    def reject_specialised(parts: tuple[r.BrickPlacement, ...]) -> None:
        if any(p.brick_type.part_id == "54200" for p in parts):
            raise ValueError("injected independent rejection")
        original(parts)

    monkeypatch.setattr(r.q, "validate_fixture", reject_specialised)
    result = r.reconstruct(
        index,
        iter(((seed, False),)),
        evidence(index, target),
        12,
        admission=r.Admission(frozenset(("54200",))),
    )
    assert result.placements == tuple(index.placements.values())
    assert any(c.failure and "independent validation" in c.failure for c in result.candidates)
    assert not any("final surviving" in c.stages for c in result.candidates)


def test_default_scorer_is_byte_for_byte_unchanged_for_historical_geometry() -> None:
    index, target, _ = fixture("3039")
    frames = evidence(index, target)
    added = (stock("3024", z=1),)
    assert patch_gain(index, {1}, added, frames) == patch_gain(
        index, {1}, added, frames, triangles=r.placement_triangles
    )


@pytest.mark.parametrize("limits", (r.Limits(orientations=1), r.Limits(anchors=1)))
def test_anchor_and_orientation_bounds_report_truncation(limits: r.Limits) -> None:
    index, target, seed = fixture("3039", flat=True)
    result = r.reconstruct(
        index,
        iter(((seed, False),)),
        evidence(index, target),
        12,
        admission=r.Admission(frozenset(("3039",))),
        limits=limits,
    )
    assert result.truncations


@pytest.mark.parametrize(
    "kwargs", ({"seconds": float("nan")}, {"regions": -1}, {"orientations": 5})
)
def test_invalid_work_limits_rejected(kwargs: dict[str, float]) -> None:
    with pytest.raises(ValueError):
        r.Limits(**kwargs)


@pytest.mark.parametrize("key,colour", (("3039", "dark_brown"), ("3298", "dark_green")))
def test_identity_specific_manufactured_subset_enforced(key: str, colour: str) -> None:
    assert gate((replace(stock(key), color=colour),)) == "manufactured colour"
    assert gate((stock("3024"), replace(stock("54200", z=1), color=colour))) is None


def test_retiled_support_stock_survives_real_transaction() -> None:
    baseline = (stock("3024"), stock("3005", z=1))
    index = AssemblyIndex.build(baseline, np.ones((1, 1, 4), bool), expanded=True)
    target = np.concatenate(
        (r.placement_triangles(baseline[0]), target_prism(((0.0, 2.5), (1.0, 4.0)), 1))
    )
    result = r.reconstruct(
        index,
        iter((((0, 0, 3), False),)),
        evidence(index, target),
        12,
        admission=r.Admission(frozenset(("54200",))),
    )
    assert result.stop == "single transaction accepted"
    assert stock("3024", z=1) in result.placements
    assert stock("54200", z=2) in result.placements
    assert len(result.placements) == 3
    assert result.placements[0] == baseline[0]


def test_persisted_negative_controls_exercise_generation_and_rollbacks() -> None:
    controls = negative_controls()
    for name in ("no-legal-support", "protected-volume", "part-budget"):
        assert controls[name]["candidates"]
        assert controls[name]["rollbackCount"] > 0
        assert all("final surviving" not in c["stages"] for c in controls[name]["candidates"])


def test_protected_stud_volume_checked_separately_from_body() -> None:
    # Plateau stud extends above the nominal roof, into microcell z=16.
    assert (
        gate((stock("3022"), stock("3039", z=1)), protected=frozenset(((6, 2, 16),)))
        == "protected stud volume"
    )


def test_candidate_at_wrong_integer_anchor_plane_has_no_nominal_support() -> None:
    assert gate((stock("3024"), stock("3039", z=2))) == "support unreachable"


def test_grounded_new_component_cannot_disconnect_from_retained_assembly() -> None:
    baseline = (stock("3024", x=1),)
    added = (stock("3024"), stock("54200", z=1))
    failure, passed = r.validate_trial(
        baseline, baseline, added, np.ones((2, 1, 3), bool), frozenset(), 12
    )
    assert failure == "replacement disconnected from retained assembly"
    assert "support reachable" in passed


@pytest.mark.parametrize("key", r.EXPERIMENTAL_IDS)
def test_floor_alone_is_not_a_reviewed_specialised_receiver_interface(key: str) -> None:
    assert gate((stock(key),)) == "support unreachable"


@pytest.mark.parametrize("reason", ("deadline", "trial limit"))
def test_best_valid_trial_keeps_termination_diagnostic(
    reason: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    index, target, seed = fixture("54200")
    frames = evidence(index, target)
    limits = r.Limits(trials=1)
    if reason == "deadline":
        ticks = iter((0.0, 0.0, 0.0, 2.0, 2.0))
        monkeypatch.setattr(r, "monotonic", lambda: next(ticks))
        limits = r.Limits(seconds=1)
    result = r.reconstruct(
        index,
        iter(((seed, False),)),
        frames,
        12,
        admission=r.Admission(frozenset(("54200",))),
        limits=limits,
    )
    assert result.stop == "single transaction accepted"
    assert result.truncations[reason] == 1
    assert len(result.candidates) == 1
