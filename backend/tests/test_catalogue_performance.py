"""M6A.2b exact mechanisms versus independently reconstructed references."""

from dataclasses import replace

import numpy as np
import pytest

from app.conversion import experimental_assembly as a
from app.conversion import iterative_reconstruction as r
from app.conversion import specialised_qualification as q
from app.conversion import specialised_reconstruction as old
from app.conversion.v83_mechanics import envelope
from app.conversion.v83_refinement import _loss, ray_crop
from app.conversion.v84_reconstruction import RAY_DEPTH_NOISE_MM
from scripts.run_catalogue_milestone_5a import evidence, fixture, stock


@pytest.mark.parametrize("angle", (0, 90, 180, 270))
def test_batched_sat_matches_original_at_contacts_and_subcell_offsets(angle: int) -> None:
    first = a.geometry(stock("3039", z=1, angle=angle))
    for key in sorted(a.REVIEWED_IDS):
        other = a.geometry(stock(key, z=1, angle=angle))
        for shift in ((0, 0, 0), (16 - 1e-7, 0, 0), (0, 0, 9.6), (8, 8, -1e-11)):
            for prism in (*other.bodies, *(box for _, box in other.studs)):
                for reference in first.bodies:
                    translated = prism + shift
                    assert a.prisms_overlap(reference, translated) == q._prisms_overlap(
                        reference, translated
                    )


def test_bucket_update_matches_full_rebuild_and_shares_only_immutable_sets() -> None:
    work = a.Work()
    shapes = {
        i: a.geometry(stock(key, x=2 * i, z=1, angle=(i % 4) * 90))
        for i, key in enumerate(sorted(a.REVIEWED_IDS))
    }
    original = a.SpatialIndex.build(shapes, work)
    saved = dict(original.bins)
    removed = {0, 2, 5}
    added = {
        100: a.geometry(stock("3001", x=2, angle=90)),
        101: a.geometry(stock("3298", x=8, z=1, angle=270)),
    }
    updated = original.updated(removed, added, work)
    current = {i: s for i, s in shapes.items() if i not in removed} | added
    rebuilt = a.SpatialIndex.build(current, work)
    assert updated.bins == rebuilt.bins
    assert updated.bounds == rebuilt.bounds
    assert updated.entries == rebuilt.entries == sum(map(len, updated.bins.values()))
    assert original.bins == saved

    assert any(updated.bins.get(k) is v for k, v in original.bins.items())
    for shape in current.values():
        assert updated.query(shape.bounds, work) == rebuilt.query(shape.bounds, work)
        assert updated.query((shape.bounds[1], shape.bounds[1]), work) == rebuilt.query(
            (shape.bounds[1], shape.bounds[1]), work
        )
    with pytest.raises(TypeError):
        updated.bins[(0, 0, 0)] = frozenset()  # type: ignore[index]
    with pytest.raises(a.WorkLimit, match="spatial entry"):
        original.updated(removed, added, a.Work(replace(a.Budgets(), spatial_entries=0)))
    assert original.bins == saved


def test_complete_audit_traverses_rebuilt_graph_once(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []
    original = a.graph_state

    def counted(placements, edges, work):
        calls.append(frozenset(edges))
        return original(placements, edges, work)

    monkeypatch.setattr(a, "graph_state", counted)
    state = a.Assembly.build(
        (stock("3024"), stock("3024", z=1)), np.ones((1, 1, 3), bool), frozenset(), 12, a.Work()
    )
    assert len(calls) == 1
    state.audit(12, a.Work())
    assert calls == [state.edges, state.edges]


LONG_DIMENSIONS = {
    "3009": (6, 1, 3),
    "3008": (8, 1, 3),
    "2456": (6, 2, 3),
    "3007": (8, 2, 3),
    "3666": (6, 1, 1),
    "3460": (8, 1, 1),
    "3795": (6, 2, 1),
    "3034": (8, 2, 1),
}


def nominal_box_triangles(key: str, angle: int) -> np.ndarray:
    # Independent box faces in local units, then the documented clockwise pose.
    length, width, height = LONG_DIMENSIONS[key]
    corners = [
        (x, y, z)
        for x, y, z in (
            (0, 0, 0),
            (0, 0, 1),
            (0, 1, 1),
            (0, 1, 0),
            (1, 0, 0),
            (1, 1, 0),
            (1, 1, 1),
            (1, 0, 1),
        )
    ]
    faces = ((0, 1, 2, 3), (4, 5, 6, 7), (0, 4, 7, 1), (3, 2, 6, 5), (0, 3, 5, 4), (1, 7, 6, 2))
    points = []
    for x, y, z in corners:
        x, y, z = x * length, y * width, z * height
        x, y = {0: (x, y), 90: (y, length - x), 180: (length - x, width - y), 270: (width - y, x)}[
            angle
        ]
        points.append(((x + 3) * 8, (y + 2) * 8, (z + 5) * 3.2))
    return np.asarray(
        [
            [points[i] for i in triangle]
            for face in faces
            for triangle in ((face[0], face[1], face[2]), (face[0], face[2], face[3]))
        ]
    )


@pytest.mark.parametrize("key", sorted(a.REVIEWED_IDS))
def test_cached_mesh_is_exact_and_readonly(key: str) -> None:
    cache = a.GeometryCache()
    for angle in (0, 90, 180, 270):
        placement = stock(key, x=3, y=2, z=5, angle=angle)
        geometry = cache.get(placement, a.Work())
        if key in LONG_DIMENSIONS:
            part = placement.brick_type
            assert (part.length_studs, part.width_studs, part.height_plates) == LONG_DIMENSIONS[key]
            expected = nominal_box_triangles(key, angle)
            # The two valid triangulations may choose different face diagonals.
            for axis in range(3):
                for boundary in (expected[..., axis].min(), expected[..., axis].max()):
                    face = geometry.triangles[
                        np.all(np.isclose(geometry.triangles[..., axis], boundary), axis=1)
                    ]
                    reference = expected[np.all(np.isclose(expected[..., axis], boundary), axis=1)]
                    assert len(face) == len(reference) == 2
                    np.testing.assert_allclose(
                        np.array(sorted(set(map(tuple, face.reshape(-1, 3))))),
                        np.array(sorted(set(map(tuple, reference.reshape(-1, 3))))),
                        rtol=0,
                        atol=1e-12,
                    )
                    shared = set(map(tuple, face[0])) & set(map(tuple, face[1]))
                    assert len(shared) == 2
                    diagonal = np.array(tuple(shared))
                    assert np.count_nonzero(diagonal[0] != diagonal[1]) == 2
        elif key in q.M12C_PART_IDS:
            np.testing.assert_array_equal(geometry.triangles, q.body_triangles_mm(placement))
        else:
            assert np.array_equal(geometry.triangles, old.placement_triangles(placement))
        assert cache.get(placement, a.Work()) is geometry
        assert not geometry.triangles.flags.writeable


def original_patch_gain(state, removed, added, frames):
    """Frozen M6A.2 slab loop; deliberately does not use vectorized discovery."""
    before = [old.placement_triangles(state.placements[i]) for i in sorted(removed)]
    after = [old.placement_triangles(p) for p in added]
    mesh = np.concatenate((*before, *after))
    low = np.maximum(0, np.floor(mesh.min(axis=(0, 1)) / q.MM_SCALE).astype(int) - 1)
    high = np.ceil(mesh.max(axis=(0, 1)) / q.MM_SCALE).astype(int) + 1
    rays, regional = 0, []
    for region in frames:
        gain = 0.0
        for view in region.values():
            crop = ray_crop(mesh, view.camera)
            if crop is None:
                continue
            window, camera = crop
            axis = int(np.argmax(np.abs(camera.basis[2])))
            retained = [
                old.placement_triangles(p)
                for i, p in state.placements.items()
                if i not in removed
                and all(
                    a == axis or s.start < high[a] and low[a] < s.stop
                    for a, s in enumerate(envelope(p))
                )
            ]
            base = r.depth(retained, camera, a.Work()) if retained else -np.inf
            previous = (
                np.maximum(base, r.depth(before, camera, a.Work()))
                if before
                else np.broadcast_to(base, (camera.size, camera.size))
            )
            following = np.maximum(base, r.depth(after, camera, a.Work()))
            changed = ~np.isclose(previous, following, rtol=0, atol=RAY_DEPTH_NOISE_MM)
            source = view.source.depth[window][changed]
            gain += float(
                (_loss(source, previous[changed]) - _loss(source, following[changed])).sum()
            )
            rays += int(changed.sum())
        regional.append(gain)
    return sum(regional) / max(1, rays), rays, regional


@pytest.mark.parametrize("key", old.EXPERIMENTAL_IDS)
def test_exact_slab_scores_and_full_refresh_including_revealed_retained_geometry(key: str) -> None:
    index, target, _ = fixture(key)
    parts = tuple(index.placements.values())
    frames = evidence(index, target)
    state = a.Assembly.build(parts, index.allowed, frozenset(), 12, a.Work())
    added = (stock(key, z=1),)
    removed = set(state.placements) - {0}
    assert r.patch_gain(state, removed, added, frames, a.Work()) == original_patch_gain(
        state, removed, added, frames
    )
    # Removing the occluder must expose the retained base, including face owners.
    trial = state.propose(removed, added, 12, a.Work())
    refreshed, _, owners = r.refresh(trial, frames, a.Work())
    triangle_owners = np.concatenate(
        [np.full(len(old.placement_triangles(p)), i) for i, p in trial.placements.items()]
    )
    for region, owner_region in zip(refreshed, owners, strict=True):
        for name, view in region.items():
            expected = r.render(tuple(trial.placements.values()), view, a.Work())
            assert np.array_equal(view.assembly.depth, expected.depth)
            assert np.array_equal(view.assembly.face, expected.face)
            assert np.array_equal(
                owner_region[name][expected.visible],
                triangle_owners[expected.face[expected.visible]],
            )
