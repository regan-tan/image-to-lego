from fractions import Fraction as F

import numpy as np

from app.conversion import experimental_assembly as ea
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.part_catalogue import PART_BY_ID
from scripts import run_catalogue_milestone_6a3a_a2 as diagnostic


def test_exact_reference_excludes_boundary_only_contact():
    profile = ((F(0), F(1)), (F(1), F(1)))
    assert diagnostic.profile_intersection(profile, 0, 3)
    assert not diagnostic.profile_intersection(profile, 0, 4)
    assert not diagnostic.profile_intersection(profile, 4, 0)


def test_quarter_turn_reference_maps_literal_cells():
    zero = diagnostic.reference_local("3298", 0)
    length, width = 12, 8
    for angle, transform in (
        (90, lambda x, y: (y, length - 1 - x)),
        (180, lambda x, y: (length - 1 - x, width - 1 - y)),
        (270, lambda x, y: (width - 1 - y, x)),
    ):
        expected = {(*transform(x, y), z) for x, y, z in zero}
        assert diagnostic.reference_local("3298", angle) == expected


def test_reference_matches_reviewed_geometry_at_translated_poses():
    for part_id in diagnostic.PROFILES:
        for angle in (0, 90, 180, 270):
            part = BrickPlacement(PART_BY_ID[part_id], GridPosition(3, 4, 5), angle, "black")
            assert diagnostic.reference_world(part) == ea.geometry(part).coverage


def test_domain_is_deterministic_unique_and_bounded():
    first = list(diagnostic.domain((10, 20, 30), "3298"))
    assert first == list(diagnostic.domain((10, 20, 30), "3298"))
    assert len(first) == len({diagnostic.pose_key(p) for p in first}) == 252
    assert {p.position.x for p in first} == {9, 10, 11}
    assert {p.position.z for p in first} == set(range(27, 34))
    assert {p.orientation_degrees for p in first} == {0, 90, 180, 270}


def test_primary_permission_is_not_mechanical_eligibility():
    part = BrickPlacement(PART_BY_ID["54200"], GridPosition(1, 1, 1), 0, "black")
    shape = ea.geometry(part)
    allowed = np.ones((5, 5, 5), dtype=bool)
    assert diagnostic.primary_status(part, shape, allowed, None, ea.Work()) == "passed"
    allowed[1, 1, 1] = False
    assert diagnostic.primary_status(part, shape, allowed, None, ea.Work()) == "material permission"
    # This function checks permission alone; it does not claim assembly eligibility.
