"""Indexed and rebuilt decisions versus the original exhaustive nominal oracle."""

from dataclasses import replace

import numpy as np
import pytest

from app.conversion import experimental_assembly as a
from app.conversion import iterative_reconstruction as r
from app.conversion import specialised_reconstruction as old
from app.conversion.core import GridPosition
from app.conversion.v83_mechanics import AssemblyIndex
from scripts.run_catalogue_milestone_5a import evidence, fixture, stock
from scripts.run_catalogue_milestone_6a1 import mixed_fixture


def build(parts: tuple[old.BrickPlacement, ...]) -> a.Assembly:
    return a.Assembly.build(parts, np.ones((30, 4, 12), bool), frozenset(), 100, a.Work())


@pytest.mark.parametrize("key", old.EXPERIMENTAL_IDS)
@pytest.mark.parametrize("flat", (False, True))
def test_matched_single_decisions_and_unchanged_objective(key: str, flat: bool) -> None:
    index, target, seed = fixture(key, flat=flat)
    frames = evidence(index, target)
    admission = old.Admission(frozenset(old.EXPERIMENTAL_IDS))
    original = old.reconstruct(
        index, iter(((seed, False),)), frames, 12, admission=admission, mixed_stock=True
    )
    indexed = r.reconstruct(
        tuple(index.placements.values()),
        index.allowed,
        ((seed, False),),
        frames,
        12,
        admission=admission,
        single_transaction=True,
    )
    assert indexed.placements == original.placements
    assert len(indexed.transactions) == int(not flat)
    scored_old = [
        (c.placement, c.gain, c.changed_rays) for c in original.candidates if c.gain is not None
    ]
    scored_new = [
        (c["partId"], c["rotation"], c["meanGainMm"], c["changedRays"])
        for c in indexed.candidates
        if "meanGainMm" in c
    ]
    assert [
        (p.brick_type.part_id, p.orientation_degrees, gain, rays) for p, gain, rays in scored_old
    ] == scored_new


@pytest.mark.parametrize("key", ("3040b", "4286"))
@pytest.mark.parametrize("angle", (0, 90, 180, 270))
def test_retained_historical_rotations_match_exhaustive(key: str, angle: int) -> None:
    index, target = mixed_fixture(key, angle)
    admission = old.Admission(frozenset(old.EXPERIMENTAL_IDS))
    frames = evidence(index, target)
    regions = (((0, 0, 2), False),)
    original = old.reconstruct(
        index, iter(regions), frames, 12, admission=admission, mixed_stock=True
    )
    indexed = r.reconstruct(
        tuple(index.placements.values()),
        index.allowed,
        regions,
        frames,
        12,
        admission=admission,
        single_transaction=True,
    )
    assert indexed.placements == original.placements


def test_hash_and_sweep_neighbours_equal_exhaustive_all_stock_rotations() -> None:
    parts = tuple(
        stock(key, x=x, y=y, z=z, angle=angle)
        for key in sorted(a.REVIEWED_IDS)
        for angle in (0, 90, 180, 270)
        for x, y, z in ((0, 0, 0), (2, 1, 1))
    )
    cache, work = a.GeometryCache(), a.Work()
    shapes = {i: cache.get(p, work) for i, p in enumerate(parts)}
    spatial = a.SpatialIndex.build(shapes, work)
    expected = a.exhaustive_neighbours(shapes)
    queried = {(i, j) for i, s in shapes.items() for j in spatial.query(s.bounds, work) if i < j}
    assert queried == expected == set(a.sweep_pairs(shapes, work))
    assert any(len(owners) > 1 for owners in spatial.bins.values())
    # Touching a distant end of a long rotated part must find its owner.
    for i, s in shapes.items():
        assert i in spatial.query((s.bounds[1], s.bounds[1]), work)


def test_continuous_subcell_overlap_not_lost_by_discovery() -> None:
    work = a.Work()
    one = a.geometry(stock("3039", z=1))
    offset = np.array((16.0 - 1e-7, 0, 0))
    shifted = replace(
        one,
        bodies=tuple(p + offset for p in one.bodies),
        bounds=(
            tuple(np.asarray(one.bounds[0]) + offset),
            tuple(np.asarray(one.bounds[1]) + offset),
        ),
    )
    shapes = {0: one, 1: shifted}
    spatial = a.SpatialIndex.build(shapes, work)
    assert 1 in spatial.query(one.bounds, work)
    assert any(a.overlap(p, q, work) for p in one.bodies for q in shifted.bodies)


@pytest.mark.parametrize("key", ("50950", "15068", "41769", "41770"))
def test_excluded_stock_fails_closed(key: str) -> None:
    with pytest.raises(ValueError, match="unevaluated"):
        build((stock(key),))


def test_cache_pose_contract_identity_and_readonly_arrays() -> None:
    cache, work = a.GeometryCache(), a.Work()
    p = stock("3039", z=1)
    first = cache.get(p, work)
    assert cache.get(p, work) is first
    assert cache.hits == 1
    changed = cache.get(replace(p, position=GridPosition(1, 0, 1)), work)
    rotated = cache.get(replace(p, orientation_degrees=180), work)
    assert changed is not first and rotated is not first
    assert cache.local_hits == 1
    assert np.array_equal(changed.bodies[0], first.bodies[0] + (8, 0, 0))
    assert not np.array_equal(first.bodies[0], rotated.bodies[0])
    with pytest.raises(ValueError):
        first.bodies[0][0, 0] = 900
    with pytest.raises(ValueError, match="canonical|catalogue"):
        cache.get(replace(p, brick_type=replace(p.brick_type, height_plates=5)), work)


def test_tall_stack_cache_preserves_reviewed_transform_rounding() -> None:
    parts = (stock("3024"), *(stock("3005", z=1 + 3 * i) for i in range(30)))
    old.mixed.validate_fixture(parts)
    state = a.Assembly.build(parts, np.ones((1, 1, 92), bool), frozenset(), 100, a.Work())
    state.audit(100, a.Work())
    assert len(state.edges) == len(parts) - 1
    for i, part in state.placements.items():
        for cached, direct in zip(
            state.shapes[i].bodies, old.mixed.body_prisms_mm(part), strict=True
        ):
            assert np.array_equal(cached, direct)
        for (_, cached), (_, direct) in zip(
            state.shapes[i].studs, old.mixed.stud_clearance_boxes_mm(part), strict=True
        ):
            assert np.array_equal(cached, direct)


def test_valid_multi_owner_bucket_and_positive_historical_coverage() -> None:
    state = build((stock("3024"), stock("3024", x=1)))
    assert any({0, 1} <= owners for owners in state.spatial.bins.values())
    state.audit(12, a.Work())
    historical = a.GeometryCache().get(stock("4286", z=1), a.Work())
    assert historical.positive_volume < historical.coverage


def test_independent_rebuild_rejects_missing_or_stale_incremental_state() -> None:
    state = build((stock("3024"), stock("3024", z=1)))
    with pytest.raises(ValueError, match="disagreement"):
        replace(state, edges=frozenset()).audit(12, a.Work())
    with pytest.raises(ValueError, match="collision"):
        replace(state, placements={0: stock("3024"), 1: stock("3024")}).audit(12, a.Work())
    with pytest.raises(ValueError, match="unevaluated"):
        build(
            (
                replace(
                    stock("3024"), brick_type=replace(stock("3024").brick_type, part_id="unknown")
                ),
            )
        )


def test_exhaustive_rejection_oracle_for_collisions_clearance_and_protection() -> None:
    parts = (stock("3022"),)
    allowed = np.ones((4, 4, 8), bool)
    added_cases = [
        (stock(key, x=x, z=z, angle=angle),)
        for key in old.EXPERIMENTAL_IDS
        for x, z in ((0, 1), (0, 0), (0, 2), (2, 1))
        for angle in (0, 90, 180, 270)
    ]
    added_cases.extend(
        ((stock("3039", z=1), stock("54200", x=1, z=4)), (stock("3039", z=1), stock("3024", z=2)))
    )
    for protected in (frozenset(), frozenset(((0, 0, 7),))):
        state = a.Assembly.build(parts, allowed, protected, 12, a.Work())
        for added in added_cases:
            exhaustive = old.validate_trial(
                parts, parts, added, allowed, protected, 12, mixed_stock=True
            )[0]
            try:
                prospective = state.propose(set(), added, 12, a.Work(), independent=False)
            except ValueError as error:
                incremental = str(error)
            else:
                incremental = None
                prospective.audit(12, a.Work())
            assert (exhaustive is None) == (incremental is None), (added, exhaustive, incremental)


@pytest.mark.parametrize("key", old.EXPERIMENTAL_IDS)
@pytest.mark.parametrize("angle", (0, 90, 180, 270))
def test_incremental_original_and_rebuilt_oracles_agree(key: str, angle: int) -> None:
    index, _, _ = fixture(key)
    parts = tuple(index.placements.values())
    state = a.Assembly.build(parts, index.allowed, frozenset(), 12, a.Work())
    p = stock(key, z=1, angle=angle)
    removed = set(range(1, len(parts)))
    original = old.validate_trial(
        parts, (parts[0],), (p,), index.allowed, frozenset(), 12, mixed_stock=True
    )[0]
    try:
        prospective = state.propose(removed, (p,), 12, a.Work(), independent=False)
    except ValueError as error:
        incremental = str(error)
    else:
        incremental = None
        prospective.audit(12, a.Work())
    assert (original is None) == (incremental is None), (original, incremental)


def test_exact_pair_clearance_specialised_pair_and_permission_rejections() -> None:
    state = build((stock("3022"),))
    accepted = state.propose(set(), (stock("3039", z=1),), 12, a.Work())
    accepted.audit(12, a.Work())
    with pytest.raises(ValueError, match="collision|clearance|support"):
        accepted.propose(set(), (stock("54200", x=1, z=4),), 12, a.Work())
    with pytest.raises(ValueError, match="collision|clearance"):
        accepted.propose(set(), (stock("3024", z=2),), 12, a.Work())
    for protected in (frozenset(((0, 0, 4),)), frozenset(((1, 1, 0),))):
        with pytest.raises(ValueError, match="protected"):
            a.Assembly.build(
                (stock("3022"), stock("3039", z=1)), state.allowed, protected, 12, a.Work()
            )
    mask = state.allowed.copy()
    mask[0, 0, 1] = False
    blocked = a.Assembly.build((stock("3022"),), mask, frozenset(), 12, a.Work())
    with pytest.raises(ValueError, match="material"):
        blocked.propose(set(), (stock("3039", z=1),), 12, a.Work())


def test_nonlocal_grounding_loss_and_retained_attachment() -> None:
    column = (stock("3024"), *(stock("3005", z=z) for z in (1, 4, 7)))
    state = build(column)
    with pytest.raises(ValueError, match="support unreachable"):
        state.propose({1}, (), 12, a.Work())
    side = (stock("3024", x=1), stock("3005", x=1, z=1))
    parts = (stock("3024"), stock("3005", z=1), *side, stock("3023", z=4))
    state = build(parts)
    with pytest.raises(ValueError, match="retained dependency"):
        state.propose({1}, (stock("54200", z=1),), 12, a.Work())


def test_full_historical_owner_requirement_and_foundation_are_transaction_gates() -> None:
    state = build((stock("3023"), stock("3040b", z=1)))
    with pytest.raises(ValueError, match="partial historical"):
        state.propose({1}, (stock("3024", z=1),), 12, a.Work())
    with pytest.raises(ValueError, match="foundation"):
        state.propose({0}, (stock("3023"),), 12, a.Work())


def test_budget_after_acceptance_returns_last_valid_snapshot_and_inspection_is_opt_in() -> None:
    index, target, seed = fixture("54200")
    result = r.reconstruct(
        tuple(index.placements.values()),
        index.allowed,
        ((seed, False),),
        evidence(index, target),
        12,
        admission=old.Admission(frozenset(("54200",))),
        budgets=a.Budgets(candidates=4),
    )
    assert len(result.transactions) == 1 and result.stop == "candidate limit"
    assert result.state is not None
    result.state.audit(12, a.Work())
    assert not any("bodyPrismsMm" in c for c in result.candidates)
    assert result.inspection(result.placements[-1])["bodyPrismsMm"]


def test_nonlocal_component_split_even_with_replaced_local_directions() -> None:
    state = build((stock("3024"), stock("3024", x=1), stock("3023", z=1)))
    # Both surviving foundations retain an upper attachment, but no longer to
    # each other. A local degree check would incorrectly accept this split.
    with pytest.raises(ValueError, match="retained component split"):
        state.propose({2}, (stock("3024", z=1), stock("3024", x=1, z=1)), 12, a.Work())


def test_atomic_update_and_failure_leave_snapshot_cache_allocator_unchanged() -> None:
    state = build((stock("3024"), stock("3024", z=1), stock("3024", z=2)))
    original_entries = dict(state.cache.entries)
    original_bins = dict(state.spatial.bins)
    prospective = state.propose({1, 2}, (stock("54200", z=1),), 12, a.Work())
    assert prospective.version == 1 and prospective.next_id == 4
    assert prospective.lineage == (((1, 2), (3,)),)
    assert set(prospective.placements) == {0, 3}
    assert set(state.placements) == {0, 1, 2}
    assert state.cache.entries == original_entries and state.spatial.bins == original_bins
    assert state.next_id == 3 and state.version == 0 and not state.lineage
    with pytest.raises(ValueError):
        state.propose({1}, (stock("3039", z=1),), 12, a.Work())
    assert state.cache.entries == original_entries and state.spatial.bins == original_bins
    # Failure after successful independent audit still cannot publish a trial.
    index, target, seed = fixture("54200")
    captured = []

    def fail(snapshot: a.Assembly) -> None:
        captured.append(snapshot)
        raise RuntimeError("injected failure")

    with pytest.raises(RuntimeError, match="injected failure"):
        r.reconstruct(
            tuple(index.placements.values()),
            index.allowed,
            ((seed, False),),
            evidence(index, target),
            12,
            admission=old.Admission(frozenset(("54200",))),
            before_commit=fail,
        )
    assert captured[0].version == 1
    assert len(index.placements) == 3 and index.next_id == 3


@pytest.mark.parametrize(
    "budget",
    (
        a.Budgets(seconds=0),
        a.Budgets(validation_work=0),
        a.Budgets(candidates=0),
        a.Budgets(trials=0),
        a.Budgets(diagnostic_bytes=0),
        a.Budgets(geometry_entries=0),
        a.Budgets(spatial_entries=0),
        a.Budgets(coverage_cells=0),
        a.Budgets(raster_work=0),
    ),
)
def test_limits_return_no_partial_transaction(budget: a.Budgets) -> None:
    index, target, seed = fixture("54200")
    parts = tuple(index.placements.values())
    result = r.reconstruct(
        parts,
        index.allowed,
        ((seed, False),),
        evidence(index, target),
        12,
        admission=old.Admission(frozenset(("54200",))),
        budgets=budget,
    )
    assert result.placements == parts and not result.transactions
    assert "limit" in result.stop or "deadline" in result.stop


def test_multiple_replacements_regeneration_and_refreshed_ray_owner_state() -> None:
    base, target, seed = fixture("54200")
    parts = tuple(base.placements.values()) + tuple(
        replace(p, position=GridPosition(p.position.x + 2, p.position.y, p.position.z))
        for p in base.placements.values()
    )
    allowed = np.ones((3, 1, 3), bool)
    historical = AssemblyIndex.build(parts, allowed, expanded=True)
    frames = evidence(historical, np.concatenate((target, target + (16, 0, 0))))
    args = (parts, allowed, ((seed, False), ((2, 0, 2), False)), frames, 12)
    kw = {"admission": old.Admission(frozenset(("54200",)))}
    first = r.reconstruct(*args, **kw)
    second = r.reconstruct(*args, **kw)
    assert len(first.transactions) == 2
    assert first.placements == second.placements and first.transactions == second.transactions
    assert first.state is not None and first.state.version == 2
    first.state.audit(12, a.Work())
    assert all(b <= a for a, b in zip(first.nominal_loss, first.nominal_loss[1:], strict=False))
    assert {c["version"] for c in first.candidates} >= {0, 1, 2}
    assert any(c["failure"] == "cycle or duplicate transaction" for c in first.candidates)
    for views, owners in zip(first.evidence, first.ray_owners, strict=True):
        for name, view in views.items():
            expected = r.render(first.placements, view, a.Work())
            assert np.array_equal(expected.depth, view.assembly.depth)
            assert set(np.unique(owners[name])) - {-1} <= first.state.placements.keys()


@pytest.mark.parametrize("value", (-1, float("inf"), float("nan")))
def test_invalid_budgets(value: float) -> None:
    with pytest.raises(ValueError):
        a.Budgets(seconds=value)


def test_screening_is_deterministic_and_support_order_preserves_domain() -> None:
    state = a.Assembly.build(
        (stock("3001"),), np.ones((30, 30, 12), bool), frozenset(), 100, a.Work()
    )
    admission = old.Admission(frozenset(old.EXPERIMENTAL_IDS))
    limits = replace(old.DEFAULT_LIMITS, orientations=4)
    args = (state, (5, 5, 4), False, admission, "black", limits)
    first = r.screened_candidates(*args, r.CandidateExperiment(), a.Work())
    repeat = r.screened_candidates(*args, r.CandidateExperiment(), a.Work())
    supported = r.screened_candidates(*args, r.CandidateExperiment(True), a.Work())
    assert first == repeat
    assert set(first) == set(supported)
    assert set(old.candidates_near((5, 5, 4), False, admission, "black", limits)) <= set(first)
    assert {p.orientation_degrees for p in first} == {0, 90, 180, 270}
    assert len({p.position.z for p in first}) > 3


def test_screening_accounts_for_truncation_and_permissions() -> None:
    parts = (stock("3001"),)
    state = build(parts)
    work = a.Work()
    admission = old.Admission(frozenset(old.EXPERIMENTAL_IDS))
    result = r.screened_candidates(
        state,
        (2, 1, 3),
        False,
        admission,
        "black",
        old.DEFAULT_LIMITS,
        r.CandidateExperiment(screening_poses=3),
        work,
    )
    assert work.counts["screening poses"] == 3
    assert work.counts["screening truncations"] == 1
    assert (
        work.counts["screening original enumerated"]
        + work.counts["screening alternative enumerated"]
        - work.counts["screening duplicate poses"]
        == work.counts["screening poses"] + work.counts["screening uninspected poses"]
    )
    assert len(result) <= 3
    denied = replace(state, allowed=np.zeros_like(state.allowed))
    work = a.Work()
    assert not r.screened_candidates(
        denied,
        (2, 1, 3),
        False,
        admission,
        "black",
        old.DEFAULT_LIMITS,
        r.CandidateExperiment(screening_poses=3),
        work,
    )
    assert work.counts["screening rejected: material permission"] > 0


def test_screening_region_shares_and_original_anchors_outside_alternative_domain() -> None:
    state = a.Assembly.build(
        (stock("3001"),), np.ones((30, 30, 15), bool), frozenset(), 100, a.Work()
    )
    admission = old.Admission(frozenset(old.EXPERIMENTAL_IDS))
    experiment = r.CandidateExperiment(screening_poses=360)
    work = a.Work()
    outputs = [
        r.screened_candidates(
            state,
            (8 + region * 3, 8, 5),
            False,
            admission,
            "black",
            old.DEFAULT_LIMITS,
            experiment,
            work,
            region_id=region,
            region_count=3,
        )
        for region in range(3)
    ]
    assert [work.counts[f"screening poses region {i}"] for i in range(3)] == [120] * 3
    assert work.counts["screening truncations"] == 3
    for region, poses in enumerate(outputs):
        seed = (8 + region * 3, 8, 5)
        original = set(old.candidates_near(seed, False, admission, "black", old.DEFAULT_LIMITS))
        assert original <= set(poses)
        assert any(
            abs(p.position.x - seed[0]) > 1 or abs(p.position.y - seed[1]) > 1 for p in original
        )
        assert {p.brick_type.part_id for p in poses} == set(old.EXPERIMENTAL_IDS)
        assert {p.orientation_degrees for p in poses} == {0, 90, 180, 270}
        assert {p.position.z for p in poses} >= set(range(seed[2] - 3, seed[2] + 4))
    before = work.counts["screening poses"]
    assert not r.screened_candidates(
        state,
        (8, 8, 5),
        False,
        admission,
        "black",
        old.DEFAULT_LIMITS,
        experiment,
        work,
        region_id=0,
        region_count=3,
    )
    assert work.counts["screening poses"] == before


def test_screening_respects_protected_volume() -> None:
    state = a.Assembly.build(
        (stock("3001"),), np.ones((30, 30, 12), bool), frozenset(), 100, a.Work()
    )
    admission = old.Admission(frozenset(old.EXPERIMENTAL_IDS))
    pose = next(old.candidates_near((5, 5, 4), False, admission, "black", old.DEFAULT_LIMITS))
    protected = frozenset({next(iter(a.geometry(pose).coverage))})
    state = replace(state, protected=protected)
    work = a.Work()
    poses = r.screened_candidates(
        state,
        (5, 5, 4),
        False,
        admission,
        "black",
        old.DEFAULT_LIMITS,
        r.CandidateExperiment(),
        work,
    )
    assert pose not in poses
    assert work.counts["screening rejected: protected volume"] > 0
    assert work.counts["screening geometry builds"] == work.counts["screening bounds passes"]
    assert work.counts["screening material passes"] >= work.counts["screening permission passes"]


def test_support_order_uses_retained_exact_grounded_contacts_without_rejecting_others() -> None:
    state = a.Assembly.build(
        (stock("3001", x=5, y=5, z=0),),
        np.ones((20, 20, 12), bool),
        frozenset(),
        100,
        a.Work(),
    )
    admission = old.Admission(frozenset(old.EXPERIMENTAL_IDS))
    args = (state, (5, 5, 3), True, admission, "black", old.DEFAULT_LIMITS)
    unranked = r.screened_candidates(*args, r.CandidateExperiment(), a.Work())
    ranked = r.screened_candidates(*args, r.CandidateExperiment(True), a.Work())
    assert set(unranked) == set(ranked)
    first = ranked[0]
    assert 0 not in state.removed_by(first, a.Work())
    assert a.matching_vertical_connectors(
        (connector for connector, _ in state.shapes[0].studs), a.geometry(first).receivers
    )
    unsupported = next(p for p in ranked if p.position.z == 6)
    assert unsupported in unranked
    assert ranked.index(unsupported) > 0
    # A supporting owner overlapped by the primary is removed, not retained.
    overlapping = next(p for p in ranked if 0 in state.removed_by(p, a.Work()))
    assert ranked.index(overlapping) > 0


def test_support_ranking_ignores_removed_owner_and_refreshes_for_new_state(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    allowed = np.ones((20, 20, 12), bool)
    first = a.Assembly.build((stock("3001", x=5, y=5),), allowed, frozenset(), 100, a.Work())
    moved = a.Assembly.build((stock("3001", x=6, y=5),), allowed, frozenset(), 100, a.Work())
    admission = old.Admission(frozenset(old.EXPERIMENTAL_IDS))
    tail = ((5, 5, 3), True, admission, "black", old.DEFAULT_LIMITS)
    unranked = r.screened_candidates(first, *tail, r.CandidateExperiment(), a.Work())
    ranked = r.screened_candidates(first, *tail, r.CandidateExperiment(True), a.Work())
    refreshed = r.screened_candidates(moved, *tail, r.CandidateExperiment(True), a.Work())
    assert set(unranked) == set(ranked) == set(refreshed)
    assert ranked != refreshed
    monkeypatch.setattr(a.Assembly, "removed_by", lambda self, placement, work: {0})
    removed = r.screened_candidates(first, *tail, r.CandidateExperiment(True), a.Work())
    assert removed == unranked


def test_reused_screening_geometry_preserves_order_and_rechecks_permissions() -> None:
    state = a.Assembly.build(
        (stock("3001"),), np.ones((30, 30, 12), bool), frozenset(), 100, a.Work()
    )
    admission = old.Admission(frozenset(old.EXPERIMENTAL_IDS))
    experiment = r.CandidateExperiment(screening_poses=30, reuse_geometry=True)
    args = (state, (5, 5, 4), False, admission, "black", old.DEFAULT_LIMITS, experiment)
    expected = r.screened_candidates(*args, a.Work())
    cache = a.GeometryCache()
    first_work = a.Work()
    first = r.screened_candidates(*args, first_work, geometry_cache=cache)
    second_work = a.Work()
    second = r.screened_candidates(*args, second_work, geometry_cache=cache)
    assert first == second == expected
    assert second_work.counts["screening poses"] == first_work.counts["screening poses"] == 30
    assert second_work.counts["screening cache hits"] == first_work.counts["screening cache misses"]
    assert (
        second_work.counts["screening state-dependent permission checks"]
        == second_work.counts["screening cache hits"]
    )
    denied = replace(state, allowed=np.zeros_like(state.allowed))
    denied_work = a.Work()
    assert not r.screened_candidates(denied, *args[1:], denied_work, geometry_cache=cache)
    assert denied_work.counts["screening cache hits"] > 0
    assert denied_work.counts["screening rejected: material permission"] > 0
    protected = replace(state, protected=frozenset({next(iter(a.geometry(first[0]).coverage))}))
    assert first[0] not in r.screened_candidates(
        protected, *args[1:], a.Work(), geometry_cache=cache
    )
    cell = next(iter(a.geometry(first[0]).coverage))
    cavity = np.zeros((30, 30, 12), bool)
    cavity[cell[0] // 4, cell[1] // 4, cell[2] // 4 - 2] = True
    historical = a.HistoricalProtection.create(cavity, (), frozenset())
    with_cavity = replace(state, historical=historical)
    assert first[0] not in r.screened_candidates(
        with_cavity, *args[1:], a.Work(), geometry_cache=cache
    )


def test_screening_geometry_cache_is_bounded() -> None:
    state = a.Assembly.build(
        (stock("3001"),), np.ones((30, 30, 12), bool), frozenset(), 100, a.Work()
    )
    cache = a.GeometryCache()
    work = a.Work(replace(a.Budgets(), geometry_entries=2))
    admission = old.Admission(frozenset(old.EXPERIMENTAL_IDS))
    for seed in ((5, 5, 4), (9, 9, 4)):
        r.screened_candidates(
            state,
            seed,
            False,
            admission,
            "black",
            old.DEFAULT_LIMITS,
            r.CandidateExperiment(screening_poses=2, reuse_geometry=True),
            a.Work(work.limits),
            geometry_cache=cache,
        )
    assert len(cache.entries) <= 2
    assert len(cache.local) <= 2
    with pytest.raises(a.WorkLimit, match="geometry cache limit"):
        r.screened_candidates(
            state,
            (5, 5, 4),
            False,
            admission,
            "black",
            old.DEFAULT_LIMITS,
            r.CandidateExperiment(screening_poses=3, reuse_geometry=True),
            a.Work(work.limits),
            geometry_cache=cache,
        )


def test_screening_cache_keys_include_complete_pose_and_colour() -> None:
    cache = a.GeometryCache()
    work = a.Work()
    base = stock("3039", x=5, y=5, z=4)
    variants = (
        base,
        replace(base, position=GridPosition(6, 5, 4)),
        replace(base, orientation_degrees=90),
        replace(base, color="blue"),
        replace(base, brick_type=stock("54200").brick_type),
    )
    for pose in variants:
        cache.get(pose, work)
    assert len(cache.entries) == len(variants)
    assert cache.misses == len(variants)


def test_adaptive_screening_covers_regions_before_planning() -> None:
    with pytest.raises(ValueError, match="uncached B1"):
        r.CandidateExperiment(adaptive=True, reuse_geometry=True)
    state = a.Assembly.build(
        (stock("3001"),), np.ones((30, 30, 12), bool), frozenset(), 100, a.Work()
    )
    regions = (((5, 5, 4), False), ((9, 9, 4), False), ((13, 13, 4), False))
    admission = old.Admission(frozenset(old.EXPERIMENTAL_IDS))
    experiment = r.CandidateExperiment(screening_poses=90, adaptive=True)
    work = a.Work()
    domains = [
        r.enumerate_screening_poses(seed, missing, admission, "black", old.DEFAULT_LIMITS, work)
        for seed, missing in regions
    ]
    batches = r.adaptive_batches(
        state,
        regions,
        domains,
        [0] * 3,
        [[], [], []],
        admission,
        "black",
        old.DEFAULT_LIMITS,
        experiment,
        work,
        set(),
        set(),
    )
    next(batches)
    assert [work.counts[f"screening poses region {i}"] for i in range(3)] == [10, 10, 10]
    assert work.counts["screening poses"] == 30
    assert not work.counts["screening cache hits"]
    later_work = a.Work()
    later_work.counts["screening poses"] = 75
    later = r.adaptive_batches(
        state,
        regions,
        domains,
        [0] * 3,
        [[], [], []],
        admission,
        "black",
        old.DEFAULT_LIMITS,
        experiment,
        later_work,
        set(),
        set(),
    )
    next(later)
    assert [later_work.counts[f"screening poses region {i}"] for i in range(3)] == [5, 5, 5]


def test_adaptive_revisits_one_region_after_a_transaction() -> None:
    base, target, seed = fixture("54200")
    parts = tuple(base.placements.values()) + tuple(
        replace(p, position=GridPosition(p.position.x + 2, p.position.y, p.position.z))
        for p in base.placements.values()
    )
    allowed = np.ones((3, 1, 3), bool)
    index = AssemblyIndex.build(parts, allowed, expanded=True)
    frames = evidence(index, np.concatenate((target, target + (16, 0, 0))))
    result = r.reconstruct(
        parts,
        allowed,
        (((1, 0, seed[2]), False),),
        frames,
        12,
        admission=old.Admission(frozenset(("54200",))),
        candidate_experiment=r.CandidateExperiment(adaptive=True),
    )
    assert len(result.transactions) == 2
    assert [t["region"] for t in result.transactions] == [0, 0]
    identities = [
        (c["version"], c["partId"], tuple(c["position"]), c["rotation"], c["colour"])
        for c in result.candidates
    ]
    assert len(identities) == len(set(identities))
    assert result.state is not None
    result.state.audit(12, a.Work())


def test_adaptive_batches_preserve_per_region_geometry_limit() -> None:
    state = a.Assembly.build(
        (stock("3001"),), np.ones((30, 30, 12), bool), frozenset(), 100, a.Work()
    )
    regions = (((5, 5, 4), False),)
    admission = old.Admission(frozenset(old.EXPERIMENTAL_IDS))
    work = a.Work(replace(a.Budgets(), geometry_entries=2))
    domain = r.enumerate_screening_poses(
        regions[0][0], False, admission, "black", old.DEFAULT_LIMITS, work
    )
    batches = r.adaptive_batches(
        state,
        regions,
        [domain],
        [0],
        [[]],
        admission,
        "black",
        old.DEFAULT_LIMITS,
        r.CandidateExperiment(screening_poses=3, adaptive=True),
        work,
        set(),
        set(),
    )
    with pytest.raises(a.WorkLimit, match="geometry cache limit"):
        list(batches)


def test_adaptive_redistributes_unused_region_capacity() -> None:
    state = a.Assembly.build(
        (stock("3001"),), np.ones((30, 30, 12), bool), frozenset(), 100, a.Work()
    )
    regions = (((5, 5, 4), False), ((9, 9, 4), False))
    admission = old.Admission(frozenset(old.EXPERIMENTAL_IDS))
    work = a.Work()
    domain = r.enumerate_screening_poses(
        regions[1][0], False, admission, "black", old.DEFAULT_LIMITS, work
    )
    list(
        r.adaptive_batches(
            state,
            regions,
            [(), domain],
            [0, 0],
            [[], []],
            admission,
            "black",
            old.DEFAULT_LIMITS,
            r.CandidateExperiment(screening_poses=60, adaptive=True),
            work,
            set(),
            set(),
        )
    )
    assert work.counts["screening poses region 0"] == 0
    assert work.counts["screening poses region 1"] > 10
    assert work.counts["screening poses"] <= 60
    assert work.counts["adaptive redistributed inspections"] > 0


def test_adaptive_rechecks_unplanned_poses_after_state_change() -> None:
    state = a.Assembly.build(
        (stock("3001"),), np.ones((30, 30, 12), bool), frozenset(), 100, a.Work()
    )
    regions = (((5, 5, 4), False),)
    admission = old.Admission(frozenset(old.EXPERIMENTAL_IDS))
    experiment = r.CandidateExperiment(screening_poses=90, adaptive=True)
    limits = replace(old.DEFAULT_LIMITS, candidates_per_region=1)
    work = a.Work()
    domain = r.enumerate_screening_poses(regions[0][0], False, admission, "black", limits, work)
    carried: list[list[old.BrickPlacement]] = [[]]
    cursors = [0]
    batches = r.adaptive_batches(
        state,
        regions,
        [domain],
        cursors,
        carried,
        admission,
        "black",
        limits,
        experiment,
        work,
        set(),
        set(),
    )
    next(batches)
    assert carried[0]
    previous = carried[0].copy()
    resumed = r.adaptive_batches(
        state,
        regions,
        [domain],
        cursors.copy(),
        [previous.copy()],
        admission,
        "black",
        limits,
        experiment,
        a.Work(),
        set(),
        set(),
    )
    assert next(resumed)[3][0] == previous[0]
    limited_work = a.Work()
    list(
        r.adaptive_batches(
            state,
            regions,
            [domain],
            [0],
            [[]],
            admission,
            "black",
            limits,
            experiment,
            limited_work,
            set(),
            set(),
        )
    )
    assert limited_work.counts["adaptive planning truncations"] == 1
    denied = replace(state, allowed=np.zeros_like(state.allowed))
    denied_work = a.Work()
    assert not list(
        r.adaptive_batches(
            denied,
            regions,
            [domain],
            cursors,
            carried,
            admission,
            "black",
            limits,
            experiment,
            denied_work,
            set(),
            set(),
        )
    )
    assert denied_work.counts["screening rejected: material permission"] > 0


def test_adaptive_reports_regional_planning_limit_with_uninspected_poses() -> None:
    index, target, seed = fixture("54200", flat=True)
    result = r.reconstruct(
        tuple(index.placements.values()),
        index.allowed,
        ((seed, False),),
        evidence(index, target),
        12,
        admission=old.Admission(frozenset(("54200",))),
        candidate_limits=replace(old.DEFAULT_LIMITS, candidates_per_region=1),
        candidate_experiment=r.CandidateExperiment(screening_poses=90, adaptive=True),
    )
    assert not result.transactions
    assert result.work["screening poses"] < 90
    assert result.work["adaptive planning truncations"] == 1
    assert result.stop == "per-region candidate limit"
