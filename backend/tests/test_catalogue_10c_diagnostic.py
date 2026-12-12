"""Independent checks for the M10C full-frame diagnostic."""

import numpy as np

from app.conversion.v8_visuals import camera_for, rasterize
from app.conversion.v83_refinement import ray_crop
from app.conversion.v83_surface import ORTHOGRAPHIC_VIEWS, View
from scripts.run_catalogue_milestone_5a import authentic_mesh, stock
from scripts.run_catalogue_milestone_10c import full_scores


def test_full_scores_uses_changed_rays_and_regional_gate() -> None:
    camera = camera_for(np.asarray(((0, 0, 0), (8, 8, 8))), ORTHOGRAPHIC_VIEWS["front"], 16)
    mesh = authentic_mesh((stock("3024"),))
    frame = rasterize(mesh, camera)
    view = View(camera, frame, frame)
    groups = tuple({"front": view} for _ in range(4))
    old = [[frame.depth.copy()] for _ in groups]
    new = [[frame.depth.copy()] for _ in groups]
    visible = np.argwhere(frame.visible)
    assert len(visible) >= 6
    for region in range(3):
        for y, x in visible[:6]:
            old[region][0][y, x] -= 1.0
    scored = full_scores(old, new, groups)
    assert scored["changedRays"] == 18
    assert np.isclose(scored["meanGainMm"], 1.0)
    assert scored["policyPass"]
    y, x = visible[0]
    new[1][0][y, x] += 10
    assert not full_scores(old, new, groups)["policyPass"]


def test_full_authored_render_reveals_retained_part_in_local_crop() -> None:
    bottom = stock("3024")
    top = stock("3024", z=1)
    before = authentic_mesh((bottom, top))
    after = authentic_mesh((bottom,))
    changed_mesh = authentic_mesh((top,))
    bounds = np.asarray(((0, 0, 0), (8, 8, 6.4)))
    camera = camera_for(bounds, ORTHOGRAPHIC_VIEWS["top"], 80)
    full_before = rasterize(before, camera).depth
    full_after = rasterize(after, camera).depth
    crop = ray_crop(changed_mesh, camera)
    assert crop is not None
    window, crop_camera = crop
    crop_before = rasterize(before, crop_camera).depth
    crop_after = rasterize(after, crop_camera).depth
    assert np.isfinite(full_after).any()
    assert np.allclose(crop_before, full_before[window], atol=1e-6)
    assert np.allclose(crop_after, full_after[window], atol=1e-6)
    changed_full = ~np.isclose(full_before, full_after, rtol=0, atol=1e-6)
    changed_crop = ~np.isclose(crop_before, crop_after, rtol=0, atol=1e-6)
    assert changed_full.sum() == changed_crop.sum() > 0
