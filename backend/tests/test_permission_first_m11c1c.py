"""Soundness of translated permission screening for all admitted stock."""

from collections import Counter

import numpy as np
import pytest

from app.conversion import experimental_assembly as mech
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.part_catalogue import PART_BY_ID
from scripts.permission_first_m11c1c import permission_prefilter, templates


def test_translated_masks_are_sound_for_all_parts_and_rotations() -> None:
    ts = templates()
    assert len(ts) == 80
    for template in ts:
        for anchor in (GridPosition(1, 1, 2), GridPosition(-1, 0, 2), GridPosition(7, 1, 2)):
            p = BrickPlacement(PART_BY_ID[template.part_id], anchor, template.angle, "black")
            if min(anchor.x, anchor.y, anchor.z) < 0:
                with pytest.raises(ValueError, match="non-negative"):
                    mech.geometry(p)
                continue
            shape = mech.geometry(p)
            translated = {
                (x + anchor.x, y + anchor.y, z + anchor.z) for x, y, z in template.permission_cells
            }
            actual = {(x // 4, y // 4, z // 4) for x, y, z in shape.coverage}
            assert translated == actual, (template.part_id, template.angle, anchor)
            for partial in (False, True):
                allowed = np.ones((8, 8, 10), bool)
                if partial:
                    for c in actual:
                        if all(0 <= v < size for v, size in zip(c, allowed.shape, strict=True)):
                            allowed[c] = False
                            break
                outcome = permission_prefilter(
                    allowed, anchor, template.permission_cells, Counter(), 10000, Counter()
                )
                try:
                    mech.permissions(p, shape, allowed, frozenset(), mech.Work())
                    valid = True
                except ValueError:
                    valid = False
                assert outcome is None or not valid, (
                    template.part_id,
                    template.angle,
                    anchor,
                    partial,
                )


def test_screen_defers_protection_and_bounds_lookup_work() -> None:
    template = next(t for t in templates() if t.part_id == "3024" and t.angle == 0)
    anchor = GridPosition(0, 0, 2)
    allowed = np.ones((1, 1, 4), bool)
    assert (
        permission_prefilter(allowed, anchor, template.permission_cells, Counter(), 20, Counter())
        is None
    )
    p = BrickPlacement(PART_BY_ID["3024"], anchor, 0, "black")
    with pytest.raises(ValueError, match="protected"):
        mech.permissions(p, mech.geometry(p), allowed, frozenset({(0, 0, 11)}), mech.Work())
    with pytest.raises(mech.WorkLimit, match="lookup"):
        permission_prefilter(allowed, anchor, template.permission_cells, Counter(), 0, Counter())


def test_real_scale_offsets_and_foundation_height() -> None:
    allowed = np.ones((32, 34, 81), bool)
    position = GridPosition(20, 20, 65)
    for template in templates():
        placement = BrickPlacement(PART_BY_ID[template.part_id], position, template.angle, "black")
        shape = mech.geometry(placement)
        translated = {(x + 20, y + 20, z + 65) for x, y, z in template.permission_cells}
        assert translated == {(x // 4, y // 4, z // 4) for x, y, z in shape.coverage}
        assert (
            permission_prefilter(
                allowed, position, template.permission_cells, Counter(), 10000, Counter()
            )
            is None
        )
        mech.permissions(placement, shape, allowed, frozenset(), mech.Work())


def test_screen_then_mechanics_finds_supported_candidate_and_records_collision() -> None:
    from time import monotonic

    from app.conversion.v8_visuals import camera_for
    from app.conversion.v83_surface import ORTHOGRAPHIC_VIEWS
    from scripts.permission_first_m11c1c import scan, validate_candidates
    from scripts.run_catalogue_milestone_5a import stock

    parts = (stock("3024"), stock("3024", z=1))
    state = mech.Assembly.build(parts, np.ones((1, 1, 5), bool), frozenset(), 8, mech.Work())
    missing = np.zeros((1, 1, 3), bool)
    missing[0, 0, 0] = True
    limits = {
        "supportInterfaces": 100,
        "templateBuilds": 80,
        "alignmentOperations": 30000,
        "seconds": 30,
        "uniquePoses": 10000,
        "permissionLookups": 100000,
        "geometryBuilds": 1000,
        "occupancyMemberships": 100000,
        "pairChecks": 1000,
        "conflictSamples": 5,
        "retainedCandidates": 100,
    }
    started = monotonic()
    result = scan(state, missing, ((0, 0, 2), (1, 1, 4)), limits, started)
    assert stock("3024", z=2) in result["candidates"]
    camera = camera_for(np.asarray(((0, 0, 0), (8, 8, 16))), ORTHOGRAPHIC_VIEWS["front"], 32)
    counts = Counter()
    checked = validate_candidates(
        state,
        (stock("3024", z=2), stock("3024", z=1)),
        missing,
        np.zeros((32, 32), bool),
        camera,
        limits,
        started,
        counts,
    )
    assert stock("3024", z=2) in checked["eligible"]
    assert checked["conflicts"][0]["owner"] == 1
    assert checked["conflicts"][0]["reason"] == "body collision"
