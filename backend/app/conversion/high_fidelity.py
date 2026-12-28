"""Bounded V8 construction from a GLB and a fresh cavity mask."""

from dataclasses import replace
from hashlib import sha256
from math import isqrt

import numpy as np

from app.conversion import core
from app.conversion.candidate_protection import CandidateProtection
from app.conversion.experimental_assembly import Assembly, HistoricalProtection, Work, WorkLimit
from app.conversion.geometry_first_v8 import (
    CELL_MM,
    SourceGeometry,
    SourceVolume,
    classify_volume,
    prepare_source,
)
from app.conversion.packing_v8 import pack_volume
from app.conversion.v83_mechanics import AssemblyIndex
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY
from app.conversion.v83_surface import apply_colour, capture
from app.conversion.v85_foundation import (
    FOUNDATION_HEIGHT,
    MAX_FOUNDATION_CELLS,
    TILE_DEPTH,
    TILE_WIDTH,
    build_foundation,
    validate_foundation,
)
from app.conversion.v86_run import _colour
from app.conversion.v86_shell import DEFAULT_SHELL_MM, ShellPlan, _route_support, plan_shell
from app.conversion.v87_boundary import surface_cells
from app.conversion.v812_planning import adaptive_shell, measure_features

# The widest candidate verified across the original successful V8 comparison models.
MAX_WIDTH_STUDS = 34
MIN_FOUNDATION_PARTS = 2  # At least one tile and one bonding plate.
MAX_GRID_CELLS = 100_000
MAX_SAMPLING_WORK = 16_000_000
MAX_PACKING_OPERATIONS = 4_000_000
# The independent audit holds two sets of quarter-cell body geometry at once.
MAX_AUDITED_BODY_CELLS = 24_000


def _foundation_fits(grid: core.GridSize) -> bool:
    width = ((grid.width_studs + TILE_WIDTH - 1) // TILE_WIDTH) * TILE_WIDTH
    depth = ((grid.depth_studs + TILE_DEPTH - 1) // TILE_DEPTH) * TILE_DEPTH
    return width * depth <= MAX_FOUNDATION_CELLS


def plan_construction(source: SourceGeometry, volume: SourceVolume) -> tuple[ShellPlan, np.ndarray]:
    shell, permission, _ = adaptive_shell(volume, measure_features(source, volume))
    shell_cells = int(np.count_nonzero(shell.shell))
    unreachable = int(np.count_nonzero(shell.unreachable_shell))
    if shell_cells and unreachable * 2 <= shell_cells:
        return shell, permission

    # When the centre scans leave most of the shell without a path to ground,
    # recover cells that actually touch the mesh. Keep the original cavity
    # mask and do not infer any new interior.
    crossings = surface_cells(
        source.vertices_mm[source.scan_faces],
        permission.shape,
        MAX_SAMPLING_WORK - volume.sampling_work,
    )
    recovered = crossings & ~permission & ~shell.hollow
    permission = permission | recovered
    surface = shell.shell | recovered
    required, reachable = _route_support(permission, surface)
    shell = replace(
        shell,
        shell=surface,
        reinforcement=required & ~surface,
        unreachable_shell=surface & ~reachable,
    )
    return shell, permission


def convert_high_fidelity(glb: bytes, settings: core.ConversionSettings) -> core.LegoModel:
    cap = settings.max_parts
    if cap is None:
        raise core.ConversionError("High fidelity requires a maximum part count.")
    subject_cap = cap - MIN_FOUNDATION_PARTS
    if subject_cap < 1:
        raise core.ConversionError("High-fidelity conversion needs parts for the subject and base.")
    # Shell demand grows roughly with surface area. Use the existing width and piece
    # ceilings as a conservative starting point. Packing still checks the actual cost.
    max_subject_parts = core.HIGH_FIDELITY_MAX_PARTS - MIN_FOUNDATION_PARTS
    budget_width = max(1, isqrt(MAX_WIDTH_STUDS**2 * subject_cap // max_subject_parts))
    source = prepare_source(
        glb,
        up_axis=settings.up_axis,
        width_studs=budget_width,
        max_grid_cells=MAX_GRID_CELLS,
        # Preserve the incumbent shell detail input. Corrected samples only recolour
        # the fixed placements after packing.
        source_color=True,
        surface_color=True,
        fit_grid=_foundation_fits,
    )
    if source.grid.width_studs < budget_width:
        resolution_reason = "geometry-limit"
    elif budget_width < MAX_WIDTH_STUDS:
        resolution_reason = "piece-budget"
    else:
        resolution_reason = "width-ceiling"
    volume = classify_volume(source, MAX_SAMPLING_WORK)
    shell, permission = plan_construction(source, volume)
    demand = shell.shell | shell.reinforcement
    reinforcement = shell.reinforcement | plan_shell(volume, DEFAULT_SHELL_MM).reinforcement
    checker = CandidateProtection(
        np.pad(permission, ((0, 0), (0, 0), (FOUNDATION_HEIGHT, 0))), shell.hollow
    )
    packed = pack_volume(
        demand,
        permission=permission,
        max_parts=subject_cap,
        max_operations=MAX_PACKING_OPERATIONS,
        volume_first=True,
        future_reinforcement=reinforcement,
        candidate_allowed=checker,
    )
    if packed.stop_reason not in (None, "uncovered target cells"):
        raise core.ConversionError("High-fidelity packing exceeded its limits.")
    if not packed.placements:
        raise core.ConversionError(
            "High fidelity found no buildable ground contact. "
            "Check the model's up axis and whether it has a connected base."
        )
    bounds = np.asarray(((0, 0, 0), np.asarray(permission.shape) * CELL_MM))
    subject = _colour(packed.placements, capture(source, packed.placements, bounds))
    try:
        index = AssemblyIndex.build(subject, permission, expanded=True)
        foundation = build_foundation(index, cap, consolidate_bonds=True)
        final, mechanics, _ = validate_foundation(index, foundation, cap)
        occupied = int(np.count_nonzero(mechanics.occupancy))
        if occupied > MAX_AUDITED_BODY_CELLS:
            raise core.ConversionError("High-fidelity assembly exceeds the audit geometry limit.")
        placements = tuple(
            part
            if part.color_id is not None
            else apply_colour(part, REFINEMENT_COLORS_BY_KEY[part.color])
            for part in final
        )
        width, depth, base_height = foundation.permission.shape
        sx, sy, sz = permission.shape
        allowed = np.zeros((width, depth, base_height + sz), bool)
        allowed[:sx, :sy, base_height:] = permission
        allowed[:, :, :base_height] = foundation.permission
        # The validator binds its cavity mask to the current poses. Fresh
        # construction has no grandfathered stud memberships.
        protection = HistoricalProtection.create(shell.hollow, placements, frozenset())
        assembly = Assembly.build(
            placements, allowed, frozenset(), cap, Work(), historical=protection
        )
        assembly.audit(cap, Work())
        if len(assembly.groups) != 1 or len(assembly.grounded) != len(placements):
            raise ValueError("The final assembly must form one grounded component.")
    except core.ConversionError:
        raise
    except (ValueError, WorkLimit) as error:
        raise core.ConversionError(
            "High-fidelity assembly failed foundation or mechanical audit."
        ) from error

    vertices = source.vertices_mm / CELL_MM + (0, 0, FOUNDATION_HEIGHT)
    fidelity = core._fidelity_for_placements(
        [(float(x), float(y), float(z)) for x, y, z in vertices],
        [(int(a), int(b), int(c)) for a, b, c in source.faces],
        placements,
        settings.target_parts,
    )
    return core.LegoModel(
        placements=placements,
        part_count=len(placements),
        dimensions=core._model_dimensions(placements),
        metadata=core.AlgorithmMetadata(
            algorithm_version=core.HIGH_FIDELITY_V8,
            source_sha256=sha256(glb).hexdigest(),
            target_parts=settings.target_parts,
            occupied_cell_count=occupied,
            grid_size=source.grid,
            candidate_count=packed.operations,
            occupancy_mode="v8-adaptive-shell-protected",
            fidelity=fidelity,
            high_fidelity=core.HighFidelityStats(
                max_parts=cap,
                target_cells=int(demand.sum()),
                missing_target_cells=int(
                    np.count_nonzero(demand & ~mechanics.occupancy[:sx, :sy, base_height:])
                ),
                foundation_parts=len(foundation.placements),
                resolution_reason=resolution_reason,
            ),
        ),
    )
