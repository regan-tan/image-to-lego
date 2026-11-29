"""Feature and material budgets for the offline adaptive reconstruction."""

from collections import Counter
from dataclasses import dataclass

import numpy as np

from app.conversion.core import BrickPlacement
from app.conversion.geometry_first_v8 import CELL_MM, SourceGeometry, SourceVolume
from app.conversion.v83_mechanics import envelope
from app.conversion.v86_shell import DEFAULT_SHELL_MM, ShellPlan, _route_support, plan_shell

# Source-relative spatial bins. The long axis gets more bins when the model is tall.
REGIONS_ACROSS_WIDTH = 6
MAX_REGIONS_PER_AXIS = 24
DETAIL_QUANTILE = 0.75


@dataclass(frozen=True, slots=True)
class Features:
    region_ids: np.ndarray
    scores: np.ndarray
    measurements: dict[str, np.ndarray]
    detail: np.ndarray
    projected: np.ndarray


def measure_features(source: SourceGeometry, volume: SourceVolume) -> Features:
    """Bin area-weighted normal and colour variation and projected prominence."""
    shape = volume.target.shape
    extent = np.asarray(shape) * CELL_MM
    regions = tuple(
        np.clip(np.ceil(extent / (extent[0] / REGIONS_ACROSS_WIDTH)), 1, MAX_REGIONS_PER_AXIS)
        .astype(int)
        .tolist()
    )
    grid = np.ogrid[: shape[0], : shape[1], : shape[2]]
    axes = tuple((axis * n // size) for axis, n, size in zip(grid, regions, shape, strict=True))
    region_ids = np.ravel_multi_index(axes, regions)
    triangles = source.vertices_mm[source.faces]
    centroids = triangles.mean(axis=1)
    cells = np.clip(np.floor(centroids / CELL_MM).astype(int), 0, np.asarray(shape) - 1)
    region = region_ids[tuple(cells.T)]
    cross = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    area = np.linalg.norm(cross, axis=1)
    count = int(np.prod(regions))
    totals = np.bincount(region, weights=area, minlength=count)
    denominator = np.where(totals > 0, totals, 1)
    normals = np.stack(
        [np.bincount(region, weights=cross[:, axis], minlength=count) for axis in range(3)],
        axis=1,
    )
    variation = np.where(totals > 0, 1 - np.linalg.norm(normals, axis=1) / denominator, 0)
    colour = np.zeros(count)
    if source.appearance is not None:
        rgb = source.appearance.sample(np.arange(len(region)), np.full((len(region), 3), 1 / 3))
        if rgb is not None:
            for channel in (rgb / 255).T:
                mean = np.bincount(region, weights=area * channel, minlength=count) / denominator
                square = (
                    np.bincount(region, weights=area * channel**2, minlength=count) / denominator
                )
                colour += np.maximum(square - mean**2, 0)
    visible = np.zeros(shape, dtype=bool)
    for axis in range(3):
        solid = np.moveaxis(volume.target, axis, 0)
        seen = np.moveaxis(visible, axis, 0)
        rays = solid.any(axis=0)
        i, j = np.nonzero(rays)
        seen[solid.argmax(axis=0)[i, j], i, j] = True
        last = len(solid) - 1 - solid[::-1].argmax(axis=0)
        seen[last[i, j], i, j] = True
    projected = np.bincount(region_ids[visible], minlength=count)
    observed = np.bincount(region_ids[volume.observed_surface & volume.target], minlength=count)
    prominence = projected / max(int(projected.max()), 1)
    complexity = observed / max(int(observed.max()), 1)
    # Omit bins with no source evidence. Foundation demand has its own reservation.
    scores = variation + np.sqrt(colour) + prominence + complexity
    threshold = np.quantile(scores[scores > 0], DETAIL_QUANTILE) if np.any(scores > 0) else np.inf
    measurements = {
        "normalVariation": variation,
        "colourVariation": np.sqrt(colour),
        "projectedProminence": prominence,
        "observedComplexity": complexity,
    }
    return Features(region_ids, scores, measurements, scores >= threshold, visible)


def adaptive_shell(
    volume: SourceVolume, features: Features, *, projected_only: bool = False
) -> tuple[ShellPlan, np.ndarray, np.ndarray]:
    """Keep the exposed boundary and route reinforcement inside historical permission."""
    historical = plan_shell(volume, DEFAULT_SHELL_MM)
    permission = historical.shell | historical.reinforcement
    solid = volume.target
    boundary = np.zeros_like(solid)
    for axis in range(3):
        line = np.moveaxis(solid, axis, 0)
        exposed = np.moveaxis(boundary, axis, 0)
        exposed[0] |= line[0]
        exposed[-1] |= line[-1]
        exposed[1:] |= line[1:] & ~line[:-1]
        exposed[:-1] |= line[:-1] & ~line[1:]
    observed_detail = volume.observed_surface & features.detail[features.region_ids]
    shell = ((features.projected if projected_only else boundary) | observed_detail) & permission
    required, reachable = _route_support(permission, shell)
    reinforcement = required & ~shell
    return (
        ShellPlan(shell, reinforcement, historical.hollow, shell & ~reachable, (1, 1, 1)),
        permission,
        historical.shell,
    )


def regional_counts(features: Features, placements: tuple[BrickPlacement, ...]) -> Counter[int]:
    counts: Counter[int] = Counter()
    for part in placements:
        section = envelope(part)
        center = tuple((axis.start + axis.stop - 1) // 2 for axis in section)
        counts[int(features.region_ids[center])] += 1
    return counts


def detail_budgets(features: Features, stock: Counter[int], remaining: int) -> dict[int, int]:
    """Apportion the optional reserve by feature score and existing stock demand."""
    if remaining < 0:
        raise ValueError("Detail reserve cannot exceed the global part budget.")
    weights = {
        region: features.scores[region] * count
        for region, count in stock.items()
        if features.detail[region]
    }
    total = sum(weights.values())
    if not total:
        return {}
    quotas = {region: remaining * weight / total for region, weight in weights.items()}
    allocation = {region: int(quota) for region, quota in quotas.items()}
    order = sorted(quotas, key=lambda region: (allocation[region] - quotas[region], region))
    for region in order[: remaining - sum(allocation.values())]:
        allocation[region] += 1
    return allocation
