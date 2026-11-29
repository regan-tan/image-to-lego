"""Bounded depth-buffered shading and aligned depth comparisons for offline V8."""

from dataclasses import dataclass
from itertools import product

import numpy as np
from PIL import Image

from app.conversion.v8_appearance import SourceAppearance, linear_to_srgb, srgb_to_linear
from app.conversion.v8_outputs import VIEWS

VISUAL_VIEWS = {
    "front": VIEWS["front"],
    "side": VIEWS["side"],
    "rear": ((-1, 0, 0), (0, 0, 1), (0, 1, 0)),
    "top": VIEWS["top"],
    "perspective": VIEWS["perspective"],
}
OPPOSITE_SIDE = ((0, -1, 0), (0, 0, 1), (-1, 0, 0))
PREVIEW_SIZE = 800
DEPTH_SIZE = 400
PIXEL_PADDING = 24
FRAGMENT_BATCH = 65_536
EDGE_TOLERANCE = 1e-9
BACKGROUND = (236, 238, 242)
# Physical sample radii keep the depth cue comparable across crops and zooms.
CONTACT_RADII_MM = (1.1, 3.2, 6.4)
CONTACT_WEIGHTS = (0.34, 0.24, 0.14)
CONTACT_DIRECTIONS = ((1, 0), (-1, 0), (0, 1), (0, -1))

ViewAxes = tuple[tuple[int, int, int], tuple[int, int, int], tuple[int, int, int]]


@dataclass(frozen=True, slots=True)
class Camera:
    center: np.ndarray
    basis: np.ndarray
    pixels_per_mm: float
    size: int
    distance: float | None
    clip_mm: np.ndarray | None


@dataclass(frozen=True, slots=True)
class Frame:
    depth: np.ndarray
    face: np.ndarray
    weights: np.ndarray  # one barycentric triple per visible pixel, in mask order

    @property
    def visible(self) -> np.ndarray:
        return self.face >= 0


def camera_for(
    bounds_mm: np.ndarray,
    axes: ViewAxes,
    size: int,
    *,
    perspective: bool = False,
    clip: bool = False,
    scene_bounds_mm: np.ndarray | None = None,
) -> Camera:
    center = bounds_mm.mean(axis=0)
    basis = np.array(axes, dtype=float)
    basis /= np.linalg.norm(basis, axis=1)[:, None]
    corners = np.array(list(product(*bounds_mm.T)))
    local = (corners - center) @ basis.T
    distance = 2 * float(np.linalg.norm(bounds_mm[1] - bounds_mm[0])) if perspective else None
    if distance is not None:
        if scene_bounds_mm is not None:
            scene_corners = np.array(list(product(*scene_bounds_mm.T)))
            distance = max(distance, float(((scene_corners - center) @ basis[2]).max()) + 1)
        local[:, :2] *= distance / (distance - local[:, 2:3])
    span = 2 * float(np.abs(local[:, :2]).max())
    return Camera(
        center,
        basis,
        (size - 2 * PIXEL_PADDING) / span,
        size,
        distance,
        bounds_mm if clip else None,
    )


def rasterize(triangles: np.ndarray, camera: Camera) -> Frame:
    """Resolve nearest triangles at pixel centers with bounded fragment batches."""
    projected = (triangles - camera.center) @ camera.basis.T
    if camera.distance is None:
        inverse_w = np.ones(projected.shape[:2])
        in_front = np.ones(len(projected), dtype=bool)
    else:
        w = camera.distance - projected[..., 2]
        # ROI geometry can extend behind the camera. Discard wholly out-of-ROI faces
        # before projection. The chosen camera is outside the entire ROI.
        in_front = (w > 0).all(axis=1)
        inverse_w = camera.distance / np.where(w > 0, w, 1)
    screen = projected[..., :2] * inverse_w[..., None]
    screen *= (camera.pixels_per_mm, -camera.pixels_per_mm)
    screen += (camera.size - 1) / 2
    low = np.maximum(np.ceil(screen.min(axis=1)), 0).astype(int)
    high = np.minimum(np.floor(screen.max(axis=1)), camera.size - 1).astype(int)
    if camera.clip_mm is not None:
        in_front &= (triangles.max(axis=1) >= camera.clip_mm[0]).all(axis=1)
        in_front &= (triangles.min(axis=1) <= camera.clip_mm[1]).all(axis=1)
    sides = high - low + 1
    edge_a, edge_b = screen[:, 1] - screen[:, 0], screen[:, 2] - screen[:, 0]
    det = edge_a[:, 0] * edge_b[:, 1] - edge_a[:, 1] * edge_b[:, 0]
    eligible = np.flatnonzero(in_front & (sides > 0).all(axis=1) & (np.abs(det) > EDGE_TOLERANCE))
    size = camera.size
    depth = np.full(size * size, -np.inf)
    winners = np.full(size * size, -1, dtype=np.int32)
    # Triangles with similarly sized bounding boxes amortize Python iteration.
    areas = np.prod(sides[eligible], axis=1)
    groups = np.ceil(np.log2(areas)).astype(int)
    for group in np.unique(groups):
        ids = eligible[groups == group]
        per_batch = max(1, FRAGMENT_BATCH // (1 << int(group)))
        for start in range(0, len(ids), per_batch):
            batch = ids[start : start + per_batch]
            width, height = sides[batch].T
            area = width * height
            # Large individual triangles are tiled along their flattened pixel range.
            ends = np.cumsum(area)
            for offset in range(0, int(ends[-1]), FRAGMENT_BATCH):
                index = np.arange(offset, min(offset + FRAGMENT_BATCH, ends[-1]))
                row = np.searchsorted(ends, index, side="right")
                face = batch[row]
                local = index - (ends[row] - area[row])
                x = low[face, 0] + local % width[row]
                y = low[face, 1] + local // width[row]
                weights = _weights(screen, edge_a, edge_b, det, face, x, y)
                inside = (weights >= -EDGE_TOLERANCE).all(axis=1)
                face, x, y, weights = face[inside], x[inside], y[inside], weights[inside]
                weights = _perspective_weights(weights, inverse_w[face])
                if camera.clip_mm is not None:
                    points = np.einsum("ij,ijk->ik", weights, triangles[face])
                    inside = (points >= camera.clip_mm[0] - EDGE_TOLERANCE).all(axis=1)
                    inside &= (points <= camera.clip_mm[1] + EDGE_TOLERANCE).all(axis=1)
                    face, x, y, weights = face[inside], x[inside], y[inside], weights[inside]
                samples = np.einsum("ij,ij->i", weights, projected[face, :, 2])
                pixel = y * size + x
                closer = samples > depth[pixel]
                winners[pixel[closer]] = -1
                np.maximum.at(depth, pixel, samples)
                nearest = samples == depth[pixel]
                np.maximum.at(winners, pixel[nearest], face[nearest])
    visible = np.flatnonzero(winners >= 0)
    faces = winners[visible]
    weights = _weights(screen, edge_a, edge_b, det, faces, visible % size, visible // size)
    return Frame(
        depth.reshape(size, size),
        winners.reshape(size, size),
        _perspective_weights(weights, inverse_w[faces]),
    )


def _weights(
    screen: np.ndarray,
    edge_a: np.ndarray,
    edge_b: np.ndarray,
    determinant: np.ndarray,
    faces: np.ndarray,
    x: np.ndarray,
    y: np.ndarray,
) -> np.ndarray:
    dx, dy = (np.column_stack((x, y)) - screen[faces, 0]).T
    a = (dx * edge_b[faces, 1] - dy * edge_b[faces, 0]) / determinant[faces]
    b = (edge_a[faces, 0] * dy - edge_a[faces, 1] * dx) / determinant[faces]
    return np.column_stack((1 - a - b, a, b))


def _perspective_weights(weights: np.ndarray, inverse_w: np.ndarray) -> np.ndarray:
    adjusted = weights * inverse_w
    return np.asarray(adjusted / adjusted.sum(axis=1)[:, None])


def shade(
    frame: Frame,
    lighting: np.ndarray,
    colors: np.ndarray,
    appearance: SourceAppearance | None = None,
) -> Image.Image:
    visible = frame.visible
    ids = frame.face[visible]
    base = np.broadcast_to(colors, (len(ids), 3)) if colors.ndim == 1 else colors[ids]
    if appearance is not None:
        sampled = appearance.sample(ids, frame.weights)
        if sampled is not None:
            base = sampled
    rgb = linear_to_srgb(srgb_to_linear(base / 255.0) * lighting[:, None])
    image = np.empty((*visible.shape, 3), dtype=np.uint8)
    image[:] = BACKGROUND
    image[visible] = np.rint(np.clip(rgb, 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(image)


def frame_lighting(triangles: np.ndarray, frame: Frame, camera: Camera) -> np.ndarray:
    normals = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    lengths = np.linalg.norm(normals, axis=1)
    normals /= np.maximum(lengths[:, None], np.finfo(float).tiny)
    # Face-forward normals show both sides of the supplied open mesh and LDraw triangles.
    toward = np.where(normals @ camera.basis[2] < 0, -1, 1)
    key = np.array((-0.45, 0.55, 0.70)) @ camera.basis
    fill = np.array((0.65, 0.20, 0.65)) @ camera.basis
    intensity = 0.32 + 0.56 * np.maximum(0, (normals @ key) * toward)
    intensity += 0.12 * np.maximum(0, (normals @ fill) * toward)
    visible = frame.visible
    return np.asarray(
        intensity[frame.face[visible]] * (1 - _contact_shadows(frame, camera)[visible])
    )


def _contact_shadows(frame: Frame, camera: Camera) -> np.ndarray:
    """Darken the recessed side of visible steps without changing surface geometry."""
    shadows = np.zeros_like(frame.depth)
    for radius, opacity in zip(CONTACT_RADII_MM, CONTACT_WEIGHTS, strict=True):
        pixels = max(1, round(radius * camera.pixels_per_mm))
        if pixels >= camera.size:
            continue
        for dy, dx in CONTACT_DIRECTIONS:
            shift_y, shift_x = dy * pixels, dx * pixels
            row = slice(max(0, -shift_y), min(camera.size, camera.size - shift_y))
            col = slice(max(0, -shift_x), min(camera.size, camera.size - shift_x))
            near_row = slice(row.start + shift_y, row.stop + shift_y)
            near_col = slice(col.start + shift_x, col.stop + shift_x)
            current, adjacent = frame.depth[row, col], frame.depth[near_row, near_col]
            shared = np.isfinite(current) & np.isfinite(adjacent)
            difference = np.zeros_like(current)
            np.subtract(adjacent, current, out=difference, where=shared)
            strength = np.clip((difference - radius) / radius, 0, 1) * opacity
            np.maximum(shadows[row, col], strength, out=shadows[row, col])
    return shadows


def compare_depth(reference: Frame, assembly: Frame) -> dict[str, int | float | None]:
    source, lego = reference.visible, assembly.visible
    shared = source & lego
    difference = assembly.depth[shared] - reference.depth[shared]
    absolute = np.abs(difference)
    return {
        "referencePixels": int(np.count_nonzero(source)),
        "comparedPixels": len(difference),
        "missingVisiblePixels": int(np.count_nonzero(source & ~lego)),
        "excessVisiblePixels": int(np.count_nonzero(lego & ~source)),
        "meanSignedMmTowardCamera": float(difference.mean()) if len(difference) else None,
        "meanAbsoluteMm": float(absolute.mean()) if len(absolute) else None,
        "p95AbsoluteMm": float(np.percentile(absolute, 95)) if len(absolute) else None,
    }
