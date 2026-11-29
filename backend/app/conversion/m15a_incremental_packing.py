"""Offline M15A incremental LEGO packing proof of concept.

This intentionally small experiment does not participate in ``convert_glb`` or
the public algorithm registry.  It uses one mechanically evaluated 1x1 plate
per accepted grid cell.  A cell is accepted only after its direct vertical
support is already present, so it has no recursive support search and never
enumerates the global rectangular candidate catalogue.
"""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from time import perf_counter

from app.conversion import core
from app.conversion.buildability import BuildabilityAnalysis, analyze_buildability
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.physical_geometry import colliding_placement_pairs

SCHEMA_VERSION = "m15a-incremental-packing-v1"
DEFAULT_MAX_OPERATIONS = 100_000
DEFAULT_MAX_WALL_SECONDS = 30.0
PLATE_PART_ID = "3024"


class IncrementalPackingFailure(core.ConversionError):
    """The bounded incremental construction could not form a valid model."""


@dataclass(frozen=True, slots=True)
class IncrementalPackingLimits:
    max_parts: int
    max_operations: int = DEFAULT_MAX_OPERATIONS
    max_wall_seconds: float = DEFAULT_MAX_WALL_SECONDS


@dataclass(frozen=True, slots=True)
class IncrementalPackingDiagnostics:
    source_surface_cells: int
    allowable_support_cells: int
    protected_empty_cells: int
    candidate_placements_generated: int
    candidate_placements_evaluated: int
    peak_candidate_set_size: int
    unsupported_placements: int
    physical_collision_pairs: int
    connected_component_count: int
    largest_connected_component_fraction: float
    isolated_placements: int
    protected_empty_space_violations: int
    construction_seconds: float
    validation_seconds: float


@dataclass(frozen=True, slots=True)
class IncrementalPackingResult:
    model: core.LegoModel
    diagnostics: IncrementalPackingDiagnostics


def convert_incrementally(
    glb_bytes: bytes,
    *,
    grid_size: core.GridSize,
    limits: IncrementalPackingLimits,
    up_axis: core.Axis = core.Axis.Y,
) -> IncrementalPackingResult:
    """Construct a bounded, support-first plate assembly from a GLB source.

    Surface cells are the requested geometry.  Safe interior cells are only
    available to make vertical support columns; protected exterior cells are
    never candidates.  An unsupported overhang fails rather than triggering a
    support-chain search or inventing material outside the source volume.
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
        raise IncrementalPackingFailure(
            "The source did not provide any allowable construction cells."
        )

    placements, generated, evaluated = _construct_support_first(
        occupancy.surface_cells,
        allowable,
        limits,
        started,
    )
    construction_seconds = perf_counter() - started
    validation_started = perf_counter()
    analysis = analyze_buildability(placements)
    collisions = colliding_placement_pairs(placements)
    protected_violations = sum(
        bool(core._placement_source_cells(placement) & protected) for placement in placements
    )
    _validate_completed_assembly(analysis, collisions, protected_violations)
    validation_seconds = perf_counter() - validation_started
    scaled_vertices = core._scale_vertices_to_grid(normalized, grid_size)
    diagnostics = IncrementalPackingDiagnostics(
        source_surface_cells=len(occupancy.surface_cells),
        allowable_support_cells=len(allowable),
        protected_empty_cells=len(protected),
        candidate_placements_generated=generated,
        candidate_placements_evaluated=evaluated,
        peak_candidate_set_size=1,
        unsupported_placements=analysis.unsupported_placement_count,
        physical_collision_pairs=len(collisions),
        connected_component_count=analysis.connected_component_count,
        largest_connected_component_fraction=analysis.largest_connected_component_ratio,
        isolated_placements=analysis.isolated_placement_count,
        protected_empty_space_violations=protected_violations,
        construction_seconds=construction_seconds,
        validation_seconds=validation_seconds,
    )
    model = core.LegoModel(
        placements=placements,
        part_count=len(placements),
        dimensions=core._model_dimensions(placements),
        metadata=core.AlgorithmMetadata(
            algorithm_version=SCHEMA_VERSION,
            source_sha256=sha256(glb_bytes).hexdigest(),
            target_parts=limits.max_parts,
            occupied_cell_count=len(placements),
            grid_size=grid_size,
            candidate_count=generated,
            occupancy_mode=core.OCCUPANCY_MODE,
            fidelity=core._fidelity_for_placements(
                scaled_vertices, faces, placements, limits.max_parts
            ),
        ),
    )
    return IncrementalPackingResult(model, diagnostics)


def _construct_support_first(
    surface_cells: frozenset[core.GridPosition],
    allowable_cells: frozenset[core.GridPosition],
    limits: IncrementalPackingLimits,
    started: float,
) -> tuple[tuple[core.BrickPlacement, ...], int, int]:
    plate = PART_BY_ID[PLATE_PART_ID]
    required = set(surface_cells)
    selected: set[core.GridPosition] = set()
    placements: list[core.BrickPlacement] = []
    generated = 0
    evaluated = 0

    for surface_cell in sorted(surface_cells, key=lambda cell: (cell.z, cell.y, cell.x)):
        column = _required_support_column(surface_cell, selected, allowable_cells)
        for cell in column:
            _check_limits(limits, started, len(placements), evaluated)
            generated += 1
            evaluated += 1
            if cell in selected:
                continue
            placement = core.BrickPlacement(plate, cell, 0)
            if cell.z > 0:
                lower = core.BrickPlacement(plate, core.GridPosition(cell.x, cell.y, cell.z - 1), 0)
                if lower.position not in selected:
                    raise IncrementalPackingFailure(
                        "Incremental construction lost a direct supporter."
                    )
            selected.add(cell)
            placements.append(placement)
            if len(placements) > limits.max_parts:
                raise IncrementalPackingFailure(
                    "Incremental construction exceeded the hard part cap."
                )
        required.discard(surface_cell)

    if required:
        raise IncrementalPackingFailure(
            "Incremental construction left source surface cells uncovered."
        )
    return tuple(placements), generated, evaluated


def _required_support_column(
    surface_cell: core.GridPosition,
    selected: set[core.GridPosition],
    allowable_cells: frozenset[core.GridPosition],
) -> tuple[core.GridPosition, ...]:
    pending: list[core.GridPosition] = []
    cell = surface_cell
    while cell not in selected:
        if cell not in allowable_cells:
            raise IncrementalPackingFailure(
                "No allowable direct-support column exists for a source surface cell."
            )
        pending.append(cell)
        if cell.z == 0:
            break
        cell = core.GridPosition(cell.x, cell.y, cell.z - 1)
    return tuple(reversed(pending))


def _check_limits(
    limits: IncrementalPackingLimits, started: float, part_count: int, operations: int
) -> None:
    if operations >= limits.max_operations:
        raise IncrementalPackingFailure("Incremental construction exceeded its operation limit.")
    if part_count >= limits.max_parts:
        raise IncrementalPackingFailure("Incremental construction reached the hard part cap.")
    if perf_counter() - started > limits.max_wall_seconds:
        raise IncrementalPackingFailure("Incremental construction exceeded its wall-clock limit.")


def _validate_request(
    glb_bytes: bytes, grid_size: core.GridSize, limits: IncrementalPackingLimits
) -> None:
    if len(glb_bytes) > core.MAX_INPUT_BYTES:
        raise IncrementalPackingFailure("GLB input exceeds the configured size limit.")
    if min(grid_size.width_studs, grid_size.depth_studs, grid_size.height_plates) < 1:
        raise IncrementalPackingFailure("Grid dimensions must be positive.")
    if grid_size.cell_count > core.MAX_GRID_CELLS:
        raise IncrementalPackingFailure("Grid exceeds the configured grid safety limit.")
    if limits.max_parts < 1:
        raise IncrementalPackingFailure("The hard part cap must be positive.")
    if limits.max_operations < 1 or limits.max_wall_seconds <= 0:
        raise IncrementalPackingFailure(
            "Incremental operation and wall-clock limits must be positive."
        )


def _validate_completed_assembly(
    analysis: BuildabilityAnalysis,
    collisions: tuple[tuple[int, int], ...],
    protected_violations: int,
) -> None:
    if analysis.unsupported_placement_count:
        raise IncrementalPackingFailure("Final mechanical validation found unsupported placements.")
    if collisions:
        raise IncrementalPackingFailure("Final physical validation found body collisions.")
    if protected_violations:
        raise IncrementalPackingFailure("Final validation found protected empty-space violations.")
