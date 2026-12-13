"""Bounded offline joint selection over an explicit set of reviewed placements."""

from dataclasses import dataclass
from time import monotonic

import numpy as np
from ortools.sat.python import cp_model

from app.conversion import experimental_assembly as mech
from app.conversion import specialised_qualification as qual
from app.conversion.core import BrickPlacement
from app.conversion.physical_geometry import MicroCell

MAX_CANDIDATES = 512
MAX_DOMAIN_CELLS = 256
MAX_PAIRS = 130_816
MAX_MEMBERSHIPS = 500_000
MAX_SUPPORT_EDGES = 130_816
MAX_VARIABLES = 501_000
MAX_CONSTRAINTS = 700_000
PREPARATION_SECONDS = 60.0
SOLVER_SECONDS = 60.0
CONVENTIONAL_STOCK = frozenset(
    (
        "3001",
        "3002",
        "3003",
        "3010",
        "3622",
        "3004",
        "3020",
        "3021",
        "3022",
        "3710",
        "3005",
        "3623",
        "3023",
        "3024",
    )
)
SPECIALISED_STOCK = frozenset(("54200", "3039", "3298", "93606", "24299", "24307"))
STOCK = CONVENTIONAL_STOCK | SPECIALISED_STOCK


@dataclass(frozen=True)
class Result:
    status: str
    placements: tuple[BrickPlacement, ...]
    objective: float | None
    bound: float | None
    primary: int | None
    conflicts: int
    support_edges: int
    variables: int
    constraints: int
    audit_error: str | None
    incomplete_reason: str | None = None


def identity(p: BrickPlacement) -> tuple[str, str, int, int, int, int]:
    return (
        p.brick_type.part_id,
        p.color,
        p.position.x,
        p.position.y,
        p.position.z,
        p.orientation_degrees,
    )


def occupancy(p: BrickPlacement, shape: mech.Geometry) -> frozenset[MicroCell]:
    if p.brick_type.part_id in SPECIALISED_STOCK:
        return qual.world_occupancy(p, positive_volume=False)
    return shape.coverage


def solve(
    foundation: tuple[BrickPlacement, ...],
    candidates: tuple[BrickPlacement, ...],
    allowed: np.ndarray,
    protected: frozenset[MicroCell],
    target: frozenset[MicroCell],
    cap: int,
    *,
    fixed_selection: tuple[bool, ...] | None = None,
    require_slope: bool = False,
) -> Result:
    try:
        return _solve(
            foundation,
            candidates,
            allowed,
            protected,
            target,
            cap,
            fixed_selection=fixed_selection,
            require_slope=require_slope,
        )
    except mech.WorkLimit as exc:
        return Result("INCOMPLETE", (), None, None, None, 0, 0, 0, 0, None, str(exc))


def _solve(
    foundation: tuple[BrickPlacement, ...],
    candidates: tuple[BrickPlacement, ...],
    allowed: np.ndarray,
    protected: frozenset[MicroCell],
    target: frozenset[MicroCell],
    cap: int,
    *,
    fixed_selection: tuple[bool, ...] | None,
    require_slope: bool,
) -> Result:
    """Never truncate candidate or compatibility work; independently audit incumbents."""
    started = monotonic()
    if allowed.size > MAX_DOMAIN_CELLS:
        raise mech.WorkLimit("fixture domain limit")
    pair_count = len(candidates) * (len(candidates) - 1) // 2 + len(foundation) * len(candidates)
    if len(candidates) > MAX_CANDIDATES or pair_count > MAX_PAIRS:
        raise mech.WorkLimit("candidate or pair limit")
    if len(target) > MAX_MEMBERSHIPS:
        raise mech.WorkLimit("target sample limit")
    if len({identity(p) for p in foundation + candidates}) != len(foundation) + len(candidates):
        raise ValueError("duplicate placement identity")
    if any(
        p.brick_type.part_id not in STOCK or p.color != "black" for p in foundation + candidates
    ):
        raise ValueError("unapproved stock or colour")
    if any(p.brick_type.part_id not in CONVENTIONAL_STOCK for p in foundation):
        raise ValueError("foundation must be conventional")
    if any(p.position.z <= 0 for p in candidates):
        raise ValueError("selectable placement on ground")
    work = mech.Work()
    base = mech.Assembly.build(foundation, allowed, protected, cap, work)
    if len(base.groups) != 1:
        raise ValueError("foundation must be connected")
    placements = dict(enumerate(foundation + candidates))
    shapes = {}
    for i, p in placements.items():
        if monotonic() - started > PREPARATION_SECONDS:
            raise mech.WorkLimit("preparation deadline")
        shapes[i] = mech.geometry(p)
    nbase = len(foundation)
    model = cp_model.CpModel()
    selected = [model.new_bool_var(f"part_{i}") for i in range(len(candidates))]
    if fixed_selection is not None:
        if len(fixed_selection) != len(candidates):
            raise ValueError("selection length mismatch")
        for variable, value in zip(selected, fixed_selection, strict=True):
            model.add(variable == int(value))
    if require_slope:
        model.add(
            sum(selected[i] for i, p in enumerate(candidates) if p.brick_type.part_id == "54200")
            >= 1
        )
    model.add(sum(selected) + nbase <= cap)
    for i in range(nbase, len(placements)):
        try:
            mech.permissions(placements[i], shapes[i], allowed, protected, work)
        except ValueError:
            model.add(selected[i - nbase] == 0)
    supports: dict[int, list[int]] = {i: [] for i in range(nbase, len(placements))}
    conflicts = edges = 0
    for i in range(len(placements)):
        for j in range(max(i + 1, nbase), len(placements)):
            if monotonic() - started > PREPARATION_SECONDS:
                raise mech.WorkLimit("preparation deadline")
            if not mech.intersects(shapes[i].bounds, shapes[j].bounds):
                continue
            try:
                pair = mech.pair_edges(i, j, placements, shapes, work)
            except ValueError:
                conflicts += 1
                if i < nbase:
                    model.add(selected[j - nbase] == 0)
                else:
                    model.add(selected[i - nbase] + selected[j - nbase] <= 1)
                continue
            for lower, upper in pair:
                if upper >= nbase:
                    if placements[lower].position.z >= placements[upper].position.z:
                        raise ValueError("support must rise strictly")
                    supports[upper].append(lower)
                    edges += 1
                    if edges > MAX_SUPPORT_EDGES:
                        raise mech.WorkLimit("support edge limit")
    for upper, lower_parts in supports.items():
        if not any(i < nbase for i in lower_parts):
            model.add(selected[upper - nbase] <= sum(selected[i - nbase] for i in lower_parts))
    covers: dict[MicroCell, list[int]] = {}
    fixed: set[MicroCell] = set()
    memberships = 0
    for i, p in placements.items():
        if monotonic() - started > PREPARATION_SECONDS:
            raise mech.WorkLimit("preparation deadline")
        cells = occupancy(p, shapes[i])
        memberships += len(cells)
        if memberships > MAX_MEMBERSHIPS:
            raise mech.WorkLimit("occupancy membership limit")
        if i < nbase:
            fixed.update(cells)
        else:
            for cell in cells:
                covers.setdefault(cell, []).append(i - nbase)
    errors: list[cp_model.LinearExpr | int] = []
    for cell in sorted(target | fixed | covers.keys()):
        if cell in fixed:
            if cell not in target:
                errors.append(1)
        elif cell in covers:
            covered = model.new_bool_var(f"cell_{cell[0]}_{cell[1]}_{cell[2]}")
            model.add_max_equality(covered, [selected[i] for i in covers[cell]])
            errors.append(1 - covered if cell in target else covered)
        elif cell in target:
            errors.append(1)
    primary_expr = sum(errors)
    model.minimize(primary_expr * (len(candidates) + 1) + sum(selected))
    if len(model.proto.variables) > MAX_VARIABLES or len(model.proto.constraints) > MAX_CONSTRAINTS:
        raise mech.WorkLimit("model size limit")
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = SOLVER_SECONDS
    solver.parameters.max_deterministic_time = SOLVER_SECONDS
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = 0
    status = solver.solve(model)
    result_parts: tuple[BrickPlacement, ...] = ()
    primary = None
    audit_error = None
    objective = bound = None
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        result_parts = foundation + tuple(
            p for i, p in enumerate(candidates) if solver.value(selected[i])
        )
        objective = solver.objective_value
        bound = solver.best_objective_bound
        primary = int(solver.value(primary_expr))
        try:
            audited = mech.Assembly.build(result_parts, allowed, protected, cap, mech.Work())
            audited.audit(cap, mech.Work())
            if len(audited.groups) != 1:
                raise ValueError("assembly disconnected")
        except (ValueError, mech.WorkLimit) as exc:
            audit_error = str(exc)
    return Result(
        solver.status_name(status),
        result_parts,
        objective,
        bound,
        primary,
        conflicts,
        edges,
        len(model.proto.variables),
        len(model.proto.constraints),
        audit_error,
    )
