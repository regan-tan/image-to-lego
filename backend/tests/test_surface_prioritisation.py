"""Deterministic source-normal, face compatibility and fair scheduling controls."""

import numpy as np
import pytest

from app.conversion import iterative_reconstruction as engine
from app.conversion import specialised_reconstruction as stock
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.experimental_assembly import Assembly, Work, WorkLimit
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.surface_prioritisation import (
    compatibility,
    face_descriptors,
    ordered_poses,
    source_samples,
)
from app.conversion.v8_visuals import Camera, Frame
from app.conversion.v83_surface import View


def view(depth: np.ndarray, visible: np.ndarray | None = None) -> View:
    size = depth.shape[0]
    camera = Camera(np.zeros(3), np.eye(3), 1.0, size, None, None)
    face = np.zeros_like(depth, dtype=np.int32) if visible is None else np.where(visible, 0, -1)
    frame = Frame(depth, face, np.empty((0, 3)))
    return View(camera, frame, frame)


def test_source_gradient_uses_physical_axes_and_ignores_invalid_stencils() -> None:
    depth = np.tile(np.arange(64, dtype=float) * 0.5, (64, 1))
    work = Work()
    points, normals = source_samples({"front": view(depth)}, work)
    expected = np.array((-0.5, 0, 1)) / np.sqrt(1.25)
    np.testing.assert_allclose(normals, np.tile(expected, (len(normals), 1)))
    assert len(points) == 16
    assert work.counts["ranking source pixels"] == 80
    depth[1, 1] = np.inf
    _, fewer = source_samples({"front": view(depth)}, Work())
    assert len(fewer) == 15
    discontinuity = np.zeros((64, 64))
    discontinuity[1, 2] = 100
    _, fewer = source_samples({"front": view(discontinuity)}, Work())
    assert len(fewer) == 15


@pytest.mark.parametrize(
    ("part", "point", "normal"),
    [
        ("3039", (2.66666667, 5.33333333, 4.26666667), (-0.70710678, 0, 0.70710678)),
        ("93606", (2.5024, 5.33333333, 2.75259236), (-0.41824387, 0, 0.90833478)),
        ("24299", (10.46666667, 4.93333333, 2.13333333), (0.89442719, -0.4472136, 0)),
        ("24307", (3.06666667, 9.86666667, 2.13333333), (-0.89442719, -0.4472136, 0)),
    ],
)
def test_reviewed_face_orientation_matches_independent_source_plane(part, point, normal) -> None:
    points, normals = np.tile(point, (3, 1)), np.tile(normal, (3, 1))
    placement = BrickPlacement(PART_BY_ID[part], GridPosition(0, 0, 0), 0, "black")
    aligned = compatibility(placement, points, normals, *face_descriptors(part, 0))
    wrong = compatibility(placement, points, normals, *face_descriptors(part, 180))
    assert aligned > 0.99
    assert aligned > wrong + 0.1
    if part == "24299":
        other = BrickPlacement(PART_BY_ID["24307"], GridPosition(0, 0, 0), 0, "black")
        assert aligned > compatibility(other, points, normals, *face_descriptors("24307", 0)) + 0.1


def test_round_robin_preserves_domain_and_surface_falls_back_without_samples() -> None:
    admission = stock.Admission(frozenset(("54200", "3039", "24299")))
    original = engine.enumerate_screening_poses(
        (3, 3, 4), False, admission, "black", stock.DEFAULT_LIMITS, Work()
    )
    balanced = ordered_poses(original, "balanced", {}, Work())
    surface = ordered_poses(original, "surface", {}, Work())
    assert len(original) == len(balanced) == len(surface)
    assert set(original) == set(balanced) == set(surface)
    assert [p.brick_type.part_id for p in balanced[:6]] == ["54200", "3039", "24299"] * 2
    assert surface == balanced
    assert ordered_poses(original, "surface", {}, Work()) == surface
    work = Work()
    flat = ordered_poses(original, "surface", {"flat": view(np.zeros((64, 64)))}, work)
    assert flat == balanced
    assert work.counts["ranking ambiguous regions"] == 1
    assert work.counts["ranking pose descriptors"] == 0


def test_modes_require_explicit_b1_and_preserve_colour_admission() -> None:
    with pytest.raises(ValueError, match="uncached B1"):
        engine.reconstruct((), np.zeros((1, 1, 1), bool), (), (), 1, scheduling_mode="balanced")
    with pytest.raises(ValueError):
        stock.Admission(frozenset({"3941"}))


def test_balanced_screening_keeps_inspection_limit_and_counts_by_identity() -> None:
    base = BrickPlacement(PART_BY_ID["3001"], GridPosition(0, 0, 0), 0, "black")
    state = Assembly.build((base,), np.ones((20, 20, 12), bool), frozenset(), 100, Work())
    admission = stock.Admission(frozenset(("54200", "3039", "3298")))
    work = Work()
    result = engine.screened_candidates(
        state,
        (5, 5, 4),
        False,
        admission,
        "black",
        stock.DEFAULT_LIMITS,
        engine.CandidateExperiment(screening_poses=6),
        work,
        scheduling_mode="balanced",
        source_views={},
    )
    assert work.counts["screening poses"] == 6
    for key in ("54200", "3039", "3298"):
        assert work.counts[f"m10 inspected v0 r0 {key}"] == 2
    assert len(result) <= 6


def test_face_comparison_work_limit_is_enforced_before_scoring() -> None:
    placement = BrickPlacement(PART_BY_ID["3039"], GridPosition(0, 0, 0), 0, "black")
    points = np.tile((2.66666667, 5.33333333, 4.26666667), (3, 1))
    normals = np.tile((-0.70710678, 0, 0.70710678), (3, 1))
    work = Work()
    work.counts["ranking face comparisons"] = 5_000_000
    with pytest.raises(WorkLimit, match="ranking face comparison"):
        compatibility(placement, points, normals, *face_descriptors("3039", 0), work)
