"""Bounded geometry-aware decisions for the V8.19 offline experiment.

This module deliberately contains no renderer or persistence side effects.  The
cheap scorer works on sparse, already-captured surface observations and actual
part triangles.  Authored rendering remains the final authority.
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from math import inf

import numpy as np

from app.conversion import core
from app.conversion.geometry_first_v8 import SourceGeometry
from app.conversion.v8_outputs import placement_triangles_mm
from app.conversion.v83_mechanics import body_triangles
from app.conversion.v83_surface import ORTHOGRAPHIC_VIEWS, capture, face_normals


@dataclass(frozen=True, slots=True)
class SurfaceSample:
    """One visible source observation; ray_id prevents double credit."""

    point_mm: tuple[float, float, float]
    normal: tuple[float, float, float]
    ray_id: int
    colour: tuple[float, float, float] | None = None
    visible: bool = True


@dataclass(frozen=True, slots=True)
class CandidateContribution:
    covered_rays: tuple[int, ...]
    source_error: float
    part_error: float
    depth_residual: float
    silhouette: float
    normal_agreement: float
    colour_error: float
    support_cost: float = 0.0
    part_cost: float = 1.0

    @property
    def useful_rays(self) -> int:
        return len(self.covered_rays)


@dataclass(frozen=True, slots=True)
class GeometryScoreWeights:
    source_error: float = 1.0
    part_error: float = 0.5
    depth_residual: float = 1.0
    silhouette: float = 0.5
    normal_agreement: float = 0.25
    colour_error: float = 0.1
    support_cost: float = 0.2
    part_cost: float = 0.05
    coverage_reward: float = 0.75


DEFAULT_GEOMETRY_WEIGHTS = GeometryScoreWeights()


@dataclass(frozen=True, slots=True)
class GeometryDecision:
    score: float
    contribution: CandidateContribution
    rejected: str | None = None


def _nearest_triangle(point: np.ndarray, triangles: np.ndarray) -> tuple[float, int]:
    if len(triangles) == 0:
        return inf, -1
    centres = triangles.mean(axis=1)
    distances = np.linalg.norm(centres - point, axis=1)
    index = int(np.argmin(distances))
    return float(distances[index]), index


def cheap_candidate_contribution(
    triangles_mm: np.ndarray,
    samples: Iterable[SurfaceSample],
    *,
    claimed_rays: frozenset[int] = frozenset(),
    max_distance_mm: float = 12.8,
) -> CandidateContribution:
    """Score sparse actual triangles without rendering every candidate.

    A ray is claimed at most once.  Invisible samples and rays already claimed
    by the current partial assembly receive no credit.  This conservative
    approximation intentionally does not score hidden/internal triangles.
    """
    triangles = np.asarray(triangles_mm, dtype=float)
    normals = face_normals(triangles) if len(triangles) else np.empty((0, 3))
    covered: list[int] = []
    source_error = part_error = depth_residual = normal_loss = colour_error = 0.0
    for sample in samples:
        if not sample.visible or sample.ray_id in claimed_rays:
            continue
        point = np.asarray(sample.point_mm, dtype=float)
        distance, triangle = _nearest_triangle(point, triangles)
        if triangle < 0 or distance > max_distance_mm:
            continue
        source_normal = np.asarray(sample.normal, dtype=float)
        agreement = float(np.clip(np.dot(source_normal, normals[triangle]), -1.0, 1.0))
        covered.append(sample.ray_id)
        source_error += distance
        part_error += distance
        depth_residual += abs(float(triangles[triangle].mean(axis=0)[2] - point[2]))
        normal_loss += 1.0 - agreement
        if sample.colour is not None:
            colour_error += float(np.linalg.norm(np.asarray(sample.colour) - 0.5))
    count = max(1, len(covered))
    return CandidateContribution(
        tuple(covered),
        source_error / count,
        part_error / count,
        depth_residual / count,
        float(len(covered)),
        1.0 - normal_loss / count,
        colour_error / count,
    )


def score_contribution(
    contribution: CandidateContribution,
    *,
    weights: GeometryScoreWeights = DEFAULT_GEOMETRY_WEIGHTS,
) -> float:
    """Return a dimensionless benefit; higher is better."""
    return (
        weights.coverage_reward * contribution.useful_rays
        - weights.source_error * contribution.source_error
        - weights.part_error * contribution.part_error
        - weights.depth_residual * contribution.depth_residual
        + weights.silhouette * contribution.silhouette
        + weights.normal_agreement * contribution.normal_agreement
        - weights.colour_error * contribution.colour_error
        - weights.support_cost * contribution.support_cost
        - weights.part_cost * contribution.part_cost
    )


def geometry_decision(
    triangles_mm: np.ndarray,
    samples: Iterable[SurfaceSample],
    *,
    claimed_rays: frozenset[int] = frozenset(),
    weights: GeometryScoreWeights = DEFAULT_GEOMETRY_WEIGHTS,
) -> GeometryDecision:
    contribution = cheap_candidate_contribution(triangles_mm, samples, claimed_rays=claimed_rays)
    if not contribution.covered_rays:
        return GeometryDecision(-inf, contribution, "no visible source contribution")
    return GeometryDecision(score_contribution(contribution, weights=weights), contribution)


@dataclass(frozen=True, slots=True)
class SupportReservation:
    receiver: tuple[int, int, int]
    required_support_cells: frozenset[tuple[int, int, int]]
    part_cost: int


@dataclass(frozen=True, slots=True)
class JointPlan:
    candidate_id: str
    reservation: SupportReservation
    score: float


def choose_joint_plan(plans: Iterable[JointPlan], *, max_plans: int = 8) -> tuple[JointPlan, ...]:
    """Keep compatible exterior/support hypotheses, deterministically."""
    if max_plans <= 0:
        raise ValueError("max_plans must be positive")
    selected: list[JointPlan] = []
    used: set[tuple[int, int, int]] = set()
    for plan in sorted(plans, key=lambda item: (-item.score, item.candidate_id)):
        cells = set(plan.reservation.required_support_cells)
        if used & cells:
            continue
        selected.append(plan)
        used.update(cells)
        if len(selected) == max_plans:
            break
    return tuple(selected)


def beam_layouts(
    layouts: Iterable[tuple[tuple[str, ...], float]], *, width: int = 3
) -> tuple[tuple[tuple[str, ...], float], ...]:
    """Retain a small deterministic beam of partial layouts."""
    if width <= 0:
        raise ValueError("width must be positive")
    return tuple(sorted(layouts, key=lambda item: (-item[1], item[0]))[:width])


def rank_calibration(
    cheap: Iterable[float], authored: Iterable[float], *, top_k: int = 3
) -> dict[str, float]:
    """Compare cheap and authored ordering without requiring a renderer."""
    cheap_values, authored_values = tuple(cheap), tuple(authored)
    if len(cheap_values) != len(authored_values) or not cheap_values:
        raise ValueError("cheap and authored scores must be equally non-empty")
    cheap_order = sorted(range(len(cheap_values)), key=lambda i: (-cheap_values[i], i))
    authored_order = sorted(range(len(authored_values)), key=lambda i: (-authored_values[i], i))
    k = min(top_k, len(cheap_order))
    return {
        "rankAgreement": sum(a == b for a, b in zip(cheap_order, authored_order, strict=True))
        / len(cheap_order),
        "topKRetention": len(set(cheap_order[:k]) & set(authored_order[:k])) / k,
    }


GeometryScorer = Callable[[core.BrickPlacement], float]


def sparse_surface_samples(
    source: SourceGeometry, bounds_mm: np.ndarray, *, per_view: int = 128
) -> tuple[SurfaceSample, ...]:
    """Capture deterministic first-hit source samples for cheap initial packing."""
    if per_view <= 0:
        raise ValueError("per_view must be positive")
    evidence = capture(source, (), bounds_mm)
    triangles = source.vertices_mm[source.faces]
    normals = face_normals(triangles)
    samples: list[SurfaceSample] = []
    ray = 0
    for view_index, name in enumerate(ORTHOGRAPHIC_VIEWS):
        frame = evidence.views[name].source
        visible = np.flatnonzero(frame.visible.ravel())
        step = max(1, len(visible) // per_view)
        for pixel in visible[::step][:per_view]:
            y, x = divmod(int(pixel), frame.face.shape[1])
            face = int(frame.face[y, x])
            # Frame weights use the same row order as the flattened visible mask.
            row = int(np.searchsorted(np.flatnonzero(frame.visible.ravel()), pixel))
            point = frame.weights[row] @ triangles[face]
            samples.append(
                SurfaceSample(tuple(point), tuple(normals[face]), view_index * 1_000_000 + ray)
            )
            ray += 1
    return tuple(samples)


class GeometryPackingPolicy:
    """Stateful scorer whose accepted placements consume visible-ray credit."""

    def __init__(self, samples: tuple[SurfaceSample, ...]) -> None:
        self._samples = samples
        self._claimed: frozenset[int] = frozenset()
        self.evaluations = 0
        self.accepted = 0
        self.changed_candidates = 0

    def _decision(self, placement: core.BrickPlacement) -> GeometryDecision:
        triangles = placement_triangles_mm(placement, body_triangles(placement.brick_type.part_id))
        return geometry_decision(triangles, self._samples, claimed_rays=self._claimed)

    def score(self, placement: core.BrickPlacement) -> float:
        self.evaluations += 1
        return self._decision(placement).score

    def placement_accepted(self, placement: core.BrickPlacement) -> None:
        decision = self._decision(placement)
        if decision.rejected is None:
            self._claimed = self._claimed | frozenset(decision.contribution.covered_rays)
            self.accepted += 1

    def record(self) -> dict[str, int]:
        return {
            "geometryScoredCandidates": self.evaluations,
            "acceptedVisibleContributors": self.accepted,
            "claimedRays": len(self._claimed),
        }
