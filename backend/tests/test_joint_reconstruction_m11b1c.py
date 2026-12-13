"""Checks for the saved-fixture exploratory comparison."""

import numpy as np
import pytest
import trimesh

from scripts.prepare_independent_baseline import select_regions
from scripts.run_joint_reconstruction_m11b1c import diagonal_mesh


def test_diagonal_source_matches_analytic_solid_volume() -> None:
    triangles = diagonal_mesh()
    mesh = trimesh.Trimesh(
        vertices=triangles.reshape(-1, 3),
        faces=np.arange(len(triangles) * 3).reshape(-1, 3),
        process=True,
    )
    assert mesh.is_winding_consistent
    # Lower 4x2x1 block plus a 6-square-stud triangular-clipped region, height 2.
    assert mesh.volume == pytest.approx(20 * 8 * 8 * 3.2)
    assert np.max(triangles, axis=(0, 1)).tolist() == pytest.approx([32, 16, 9.6])


def test_original_region_selector_cannot_fit_three_separated_sites() -> None:
    with pytest.raises(ValueError, match="only 1 separated residual regions"):
        select_regions(np.ones((4, 2, 4, 2)))
