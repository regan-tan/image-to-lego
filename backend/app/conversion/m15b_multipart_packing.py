"""Offline M15B bounded multi-part, support-aware LEGO packing experiment.

This module intentionally does not participate in ``convert_glb`` or the public
algorithm registry.  It grows a model from floor placements and already exposed
stud contacts.  Candidate parts are only mechanically evaluated rectangular
bricks and plates; a candidate must pass the same direct-support, collision,
and protected-space contracts as the production experiments.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from hashlib import sha256
from time import perf_counter

from app.conversion import core
from app.conversion.buildability import (
    BuildabilityAnalysis,
    analyze_buildability,
    directly_supports,
)
from app.conversion.mechanical_connectors import (
    MechanicalEvaluationStatus,
    mechanical_evaluation_status,
)
from app.conversion.part_catalogue import FITTER_PARTS, LegoPart
from app.conversion.physical_geometry import colliding_placement_pairs, physical_microcells

SCHEMA_VERSION = "m15b-multipart-incremental-packing-v1"
DEFAULT_MAX_OPERATIONS = 100_000
DEFAULT_MAX_CANDIDATES = 100_000
DEFAULT_MAX_LIVE_CANDIDATES = 2_000
DEFAULT_MAX_WALL_SECONDS = 30.0


class MultipartPackingFailure(core.ConversionError):
    """The experiment could not produce a mechanically valid approximation."""


class PackingOutcome(StrEnum):
    COMPLETED = "completed"
    INCOMPLETE = "incomplete"
    BUDGET_EXHAUSTED = "budget_exhausted"


@dataclass(frozen=True, slots=True)
class MultipartPackingLimits:
    max_parts: int
    max_operations: int = DEFAULT_MAX_OPERATIONS
    max_candidates: int = DEFAULT_MAX_CANDIDATES
    max_live_candidates: int = DEFAULT_MAX_LIVE_CANDIDATES
    max_wall_seconds: float = DEFAULT_MAX_WALL_SECONDS


@dataclass(frozen=True, slots=True)
class MultipartPackingDiagnostics:
    source_surface_cells: int
    covered_source_surface_cells: int
    coverage_fraction: float
    allowable_support_cells: int
    protected_empty_cells: int
    candidate_placements_generated: int
    candidate_placements_evaluated: int
    peak_candidate_set_size: int
    operations: int
    support_contact_contributions: int
    connectivity_contributions: int
    unsupported_placements: int
    physical_collision_pairs: int
    connected_component_count: int
    largest_connected_component_fraction: float
    isolated_placements: int
    protected_empty_space_violations: int
    construction_seconds: float
    validation_seconds: float
    stop_reason: str | None


@dataclass(frozen=True, slots=True)
class MultipartPackingResult:
    model: core.LegoModel
    diagnostics: MultipartPackingDiagnostics
    outcome: PackingOutcome


@dataclass(frozen=True, slots=True)
class _Candidate:
    placement: core.BrickPlacement
    cells: frozenset[core.GridPosition]
    newly_covered: int
    unwanted_cells: int
    support_contacts: int
    connectivity_contributions: int


def convert_multipart_incrementally(
    glb_bytes: bytes,
    *,
    grid_size: core.GridSize,
    limits: MultipartPackingLimits,
    up_axis: core.Axis = core.Axis.Y,
) -> MultipartPackingResult:
    """Build a bounded bottom-up approximation without global candidate enumeration.

    Ranking is deterministic: newly covered source cells first, then less
    unwanted allowable volume, then more direct support and component joins,
    then part efficiency and a stable placement key.  This favours local shape
    coverage over simply selecting the physically largest available part.
    """
    _validate_request(glb_bytes, grid_size, limits)
    started = perf_counter()
    mesh = core._load_mesh(glb_bytes)
    vertices = [(float(vertex[0]), float(vertex[1]), float(vertex[2])) for vertex in mesh.vertices]
    faces = [(int(face[0]), int(face[1]), int(face[2])) for face in mesh.faces]
    normalized = core._normalize_vertices(vertices, up_axis)
    occupancy = core._source_occupancy(normalized, faces, grid_size)
    protected = core._v5_protected_empty_cells(occupancy, grid_size)
    allowable = occupancy.surface_cells | occupancy.safe_interior_cells
    if not allowable:
        raise MultipartPackingFailure(
            "The source did not provide any allowable construction cells."
        )

    construction = _construct(occupancy.surface_cells, allowable, protected, limits, started)
    (
        placements,
        generated,
        evaluated,
        peak,
        operations,
        support_count,
        connection_count,
        stop_reason,
    ) = construction
    construction_seconds = perf_counter() - started
    validation_started = perf_counter()
    analysis = analyze_buildability(placements)
    collisions = colliding_placement_pairs(placements)
    protected_violations = sum(
        bool(core._placement_source_cells(placement) & protected) for placement in placements
    )
    _validate_completed_assembly(analysis, collisions, protected_violations)
    validation_seconds = perf_counter() - validation_started
    covered = (
        set().union(*(core._placement_source_cells(placement) for placement in placements))
        if placements
        else set()
    )
    coverage_count = len(covered & occupancy.surface_cells)
    coverage_fraction = coverage_count / len(occupancy.surface_cells)
    outcome = _outcome(coverage_count, len(occupancy.surface_cells), stop_reason)
    if coverage_count == 0:
        raise MultipartPackingFailure(
            "No meaningful supported source coverage could be constructed."
        )
    scaled_vertices = core._scale_vertices_to_grid(normalized, grid_size)
    diagnostics = MultipartPackingDiagnostics(
        source_surface_cells=len(occupancy.surface_cells),
        covered_source_surface_cells=coverage_count,
        coverage_fraction=coverage_fraction,
        allowable_support_cells=len(allowable),
        protected_empty_cells=len(protected),
        candidate_placements_generated=generated,
        candidate_placements_evaluated=evaluated,
        peak_candidate_set_size=peak,
        operations=operations,
        support_contact_contributions=support_count,
        connectivity_contributions=connection_count,
        unsupported_placements=analysis.unsupported_placement_count,
        physical_collision_pairs=len(collisions),
        connected_component_count=analysis.connected_component_count,
        largest_connected_component_fraction=analysis.largest_connected_component_ratio,
        isolated_placements=analysis.isolated_placement_count,
        protected_empty_space_violations=protected_violations,
        construction_seconds=construction_seconds,
        validation_seconds=validation_seconds,
        stop_reason=stop_reason,
    )
    model = core.LegoModel(
        placements=placements,
        part_count=len(placements),
        dimensions=core._model_dimensions(placements),
        metadata=core.AlgorithmMetadata(
            algorithm_version=SCHEMA_VERSION,
            source_sha256=sha256(glb_bytes).hexdigest(),
            target_parts=limits.max_parts,
            occupied_cell_count=len(covered),
            grid_size=grid_size,
            candidate_count=generated,
            occupancy_mode=core.OCCUPANCY_MODE,
            fidelity=core._fidelity_for_placements(
                scaled_vertices, faces, placements, limits.max_parts
            ),
        ),
    )
    return MultipartPackingResult(model, diagnostics, outcome)


def _construct(
    source_cells: frozenset[core.GridPosition],
    allowable_cells: frozenset[core.GridPosition],
    protected_cells: frozenset[core.GridPosition],
    limits: MultipartPackingLimits,
    started: float,
) -> tuple[tuple[core.BrickPlacement, ...], int, int, int, int, int, int, str | None]:
    parts = _evaluated_rectangular_parts()
    placements: list[core.BrickPlacement] = []
    occupied_body: set[tuple[int, int, int]] = set()
    covered: set[core.GridPosition] = set()
    generated = evaluated = peak = operations = support_count = connection_count = 0
    stop_reason: str | None = None
    while len(placements) < limits.max_parts and covered != source_cells:
        limit_reason = _limit_reason(limits, started, operations, generated)
        if limit_reason:
            stop_reason = limit_reason
            break
        candidates: list[_Candidate] = []
        for candidate in _local_candidates(placements, parts, allowable_cells):
            generated += 1
            if generated > limits.max_candidates:
                stop_reason = "candidate limit"
                break
            if len(candidates) >= limits.max_live_candidates:
                stop_reason = "live candidate-set limit"
                break
            operations += 1
            cells = core._placement_source_cells(candidate)
            if not cells.issubset(allowable_cells) or cells & protected_cells:
                continue
            body = physical_microcells(candidate)
            if body & occupied_body:
                continue
            supports = sum(directly_supports(lower, candidate) for lower in placements)
            if candidate.position.z > 0 and supports == 0:
                continue
            newly_covered = len(cells & source_cells - covered)
            if newly_covered == 0:
                continue
            evaluated += 1
            candidates.append(
                _Candidate(
                    candidate,
                    cells,
                    newly_covered,
                    len(cells - source_cells),
                    supports,
                    _component_joins(placements, candidate),
                )
            )
        peak = max(peak, len(candidates))
        if stop_reason:
            break
        if not candidates:
            stop_reason = "no legal locally supported candidate"
            break
        chosen = min(candidates, key=_candidate_order)
        placements.append(chosen.placement)
        occupied_body.update(physical_microcells(chosen.placement))
        covered.update(chosen.cells & source_cells)
        support_count += chosen.support_contacts
        connection_count += chosen.connectivity_contributions
    if len(placements) >= limits.max_parts and covered != source_cells:
        stop_reason = "hard part cap"
    return (
        tuple(placements),
        generated,
        evaluated,
        peak,
        operations,
        support_count,
        connection_count,
        stop_reason,
    )


def _local_candidates(
    placements: list[core.BrickPlacement],
    parts: tuple[LegoPart, ...],
    allowable_cells: frozenset[core.GridPosition],
) -> tuple[core.BrickPlacement, ...]:
    """Generate placements only at the floor or from exposed support contacts."""
    anchors = {(cell.x, cell.y, 0) for cell in allowable_cells if cell.z == 0}
    for placement in placements:
        top_z = placement.position.z + placement.brick_type.height_plates
        for cell in core._placement_cells(placement):
            if cell.z == top_z - 1:
                anchors.add((cell.x, cell.y, top_z))
    candidates: set[core.BrickPlacement] = set()
    for x, y, z in sorted(anchors, key=lambda item: (item[2], item[1], item[0])):
        for part in parts:
            for orientation in _orientations(part):
                length, width = _footprint(part, orientation)
                for offset_y in range(width):
                    for offset_x in range(length):
                        candidates.add(
                            core.BrickPlacement(
                                part,
                                core.GridPosition(x - offset_x, y - offset_y, z),
                                orientation,
                            )
                        )
    return tuple(sorted(candidates, key=_placement_order))


def _evaluated_rectangular_parts() -> tuple[LegoPart, ...]:
    return tuple(
        part
        for part in FITTER_PARTS
        if part.shape == "rectangular"
        and mechanical_evaluation_status(part) == MechanicalEvaluationStatus.VERIFIED
    )


def _orientations(part: LegoPart) -> tuple[int, ...]:
    return (0,) if part.length_studs == part.width_studs else (0, 90)


def _footprint(part: LegoPart, orientation: int) -> tuple[int, int]:
    if orientation == 90:
        return part.width_studs, part.length_studs
    return part.length_studs, part.width_studs


def _candidate_order(
    candidate: _Candidate,
) -> tuple[int, int, int, int, int, int, int, int, str, int]:
    placement = candidate.placement
    return (
        -candidate.newly_covered,
        candidate.unwanted_cells,
        -candidate.support_contacts,
        -candidate.connectivity_contributions,
        -len(candidate.cells),
        placement.position.z,
        placement.position.y,
        placement.position.x,
        placement.brick_type.part_id,
        placement.orientation_degrees,
    )


def _placement_order(placement: core.BrickPlacement) -> tuple[int, int, int, str, int]:
    return (
        placement.position.z,
        placement.position.y,
        placement.position.x,
        placement.brick_type.part_id,
        placement.orientation_degrees,
    )


def _component_joins(placements: list[core.BrickPlacement], candidate: core.BrickPlacement) -> int:
    return sum(
        directly_supports(placement, candidate) or directly_supports(candidate, placement)
        for placement in placements
    )


def _limit_reason(
    limits: MultipartPackingLimits, started: float, operations: int, generated: int
) -> str | None:
    if operations >= limits.max_operations:
        return "operation limit"
    if generated >= limits.max_candidates:
        return "candidate limit"
    if perf_counter() - started > limits.max_wall_seconds:
        return "wall-clock limit"
    return None


def _outcome(covered: int, total: int, stop_reason: str | None) -> PackingOutcome:
    if covered == total:
        return PackingOutcome.COMPLETED
    if stop_reason in {
        "operation limit",
        "candidate limit",
        "live candidate-set limit",
        "wall-clock limit",
        "hard part cap",
    }:
        return PackingOutcome.BUDGET_EXHAUSTED
    return PackingOutcome.INCOMPLETE


def _validate_request(
    glb_bytes: bytes, grid_size: core.GridSize, limits: MultipartPackingLimits
) -> None:
    if len(glb_bytes) > core.MAX_INPUT_BYTES:
        raise MultipartPackingFailure("GLB input exceeds the configured size limit.")
    if min(grid_size.width_studs, grid_size.depth_studs, grid_size.height_plates) < 1:
        raise MultipartPackingFailure("Grid dimensions must be positive.")
    if grid_size.cell_count > core.MAX_GRID_CELLS:
        raise MultipartPackingFailure("Grid exceeds the configured grid safety limit.")
    if (
        min(
            limits.max_parts,
            limits.max_operations,
            limits.max_candidates,
            limits.max_live_candidates,
        )
        < 1
    ):
        raise MultipartPackingFailure("All multipart construction limits must be positive.")
    if limits.max_wall_seconds <= 0:
        raise MultipartPackingFailure("The multipart wall-clock limit must be positive.")


def _validate_completed_assembly(
    analysis: BuildabilityAnalysis,
    collisions: tuple[tuple[int, int], ...],
    protected_violations: int,
) -> None:
    if analysis.unsupported_placement_count:
        raise MultipartPackingFailure("Final mechanical validation found unsupported placements.")
    if collisions:
        raise MultipartPackingFailure("Final physical validation found body collisions.")
    if protected_violations:
        raise MultipartPackingFailure("Final validation found protected empty-space violations.")
