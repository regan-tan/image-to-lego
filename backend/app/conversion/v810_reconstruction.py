"""Bounded V8.10 exterior-first transactions with strict historical protection."""

from collections.abc import Iterator
from dataclasses import asdict, dataclass
from itertools import combinations, product
from math import prod
from pathlib import Path
from typing import Any

import numpy as np

from app.conversion.geometry_first_v8 import CELL_MM
from app.conversion.v83_mechanics import body_cells, body_overlap, eligible_parts, envelope
from app.conversion.v84_reconstruction import Cell, Placement, pose_record, repack
from app.conversion.v87_refinement import (
    MAX_SHELL_CELLS_TRIMMED_PER_PATCH,
    _body_material,
    _in_grid,
    _inherit_colours,
    _placement,
)
from app.conversion.v88_pose import (
    HALF_STUD_LDU,
    LDRAW_X_TO_LOCAL,
    LDU_PER_PLATE,
    LDU_PER_STUD,
    MM_PER_LDU,
    UPRIGHT,
    Matrix,
    PhysicalPlacement,
    Pose,
    adapt_legacy,
    compose,
    grid_to_ldu,
)
from app.conversion.v88_regional import Option, _offset_body, _offset_options
from app.conversion.v89_boundary import intrusion_boxes
from app.conversion.v89_experiment import Study
from app.conversion.v89_local import legacy_box, legacy_connectors, mixed_evidence, stock_owners
from app.conversion.v810_surface import authored_world

MAX_REMOVED = 8
MAX_ADDED = 18
MAX_PLANS = 96
MAX_FROZEN_TRIALS = 3
MAX_DIAGNOSTIC_PER_REPERTOIRE = 20
EXTERIOR_BEAM = 4
MAX_SUPPORT_LAYERS = 2
SIDEWAYS: Matrix = ((1, 0, 0), (0, 0, -1), (0, 1, 0))
DIAGONAL_PARTS = ("41769a", "41770a")
ADDITIONAL_VISUAL_PARTS = (*DIAGONAL_PARTS, "11477")

CONSTRAINTS = (
    "intrinsic body clearance",
    "historical material permission",
    "verified metadata",
    "exact connector engagement",
    "internal anchors",
    "retained geometry",
    "foundation path",
    "hollow and part budget",
)


@dataclass(frozen=True, slots=True)
class Exterior:
    family: str
    upright: tuple[Placement, ...] = ()
    geometry_only: tuple[PhysicalPlacement, ...] = ()
    offset_assembly: tuple[PhysicalPlacement, ...] = ()

    def physical(self) -> tuple[PhysicalPlacement, ...]:
        return (
            tuple(adapt_legacy(p, p.color_id or "ldraw:0") for p in self.upright)
            + self.geometry_only
        )


def exterior_options(cell: Cell, family: str) -> Iterator[Exterior]:
    """Enumerate near the visible source seed using the exact LDU pose frame."""
    x, y, z = cell
    sites = [(x, y, z + dz) for dz in (0, -1, 1, -2, 2)]
    if family == "G1":
        for site in sites:
            for part_id, angle in (("3024", 0), ("3023", 0), ("3023", 90), ("3005", 0)):
                yield Exterior(family, (_placement(part_id, site, angle),))
    elif family == "G2":
        # Interleave half-stud cap origins with slope directions so each family
        # has a fair chance within the fixed per-region diagnostic ceiling.
        for site in sites:
            for angle, key in ((0, "11477"), (180, "3040b"), (90, "15068"), (270, "4286")):
                yield Exterior(family, (_placement(key, site, angle),))
            for offset in _offset_options(site):
                yield Exterior(
                    family, geometry_only=(offset.offset[1],), offset_assembly=offset.offset
                )
    elif family == "G3":
        for site, (key, angle) in product(
            sites,
            (
                ("41769a", 0),
                ("41770a", 180),
                ("11477", 90),
                ("11477", 270),
            ),
        ):
            # Place the authentic authored anchor at a half-stud centered
            # location. These are visual poses and are outside the registry.
            frame = UPRIGHT[angle] if key in DIAGONAL_PARTS else compose(UPRIGHT[angle], SIDEWAYS)
            dx, dy, dz = grid_to_ldu(site)
            shift = -HALF_STUD_LDU if angle == 270 else HALF_STUD_LDU
            pose = Pose((dx + HALF_STUD_LDU, dy + shift, dz), frame)
            yield Exterior(
                family,
                geometry_only=(
                    PhysicalPlacement(
                        key.removesuffix("a") if key in DIAGONAL_PARTS else key,
                        key,
                        "16",
                        pose,
                        (0, 0, 0),
                        LDRAW_X_TO_LOCAL,
                    ),
                ),
            )


def _in_bounds(cell: Cell, shape: tuple[int, ...]) -> bool:
    return all(0 <= a < n for a, n in zip(cell, shape, strict=True))


def exterior_triangles(root: Path, exterior: Exterior) -> np.ndarray:
    return np.concatenate([authored_world(root, p) for p in exterior.physical()])


def _stock_cells(study: Study, exterior: Exterior, mesh: np.ndarray) -> set[Cell]:
    if exterior.upright:
        return positive_body_cells(exterior.upright)
    if exterior.offset_assembly:
        return set(_offset_body(exterior.geometry_only[0]).buckets())
    # Unreviewed visual geometry has no reviewed collision hull. Use a
    # conservative enclosure for stock reservations and permission screening.
    low = np.floor(mesh.min(axis=(0, 1)) / CELL_MM).astype(int)
    high = np.ceil(mesh.max(axis=(0, 1)) / CELL_MM).astype(int)
    x, y, z = (range(int(a), int(b)) for a, b in zip(low, high, strict=True))
    return set(product(x, y, z))


def positive_body_cells(parts: tuple[Placement, ...]) -> set[Cell]:
    cells: set[Cell] = set()
    for part in parts:
        x, y, z = envelope(part)
        local = np.argwhere(body_cells(part, positive_volume=True)) + (x.start, y.start, z.start)
        cells.update(tuple(cell) for cell in local.tolist())
    return cells


def diagnostic_stock(
    study: Study, exterior: Exterior, mesh: np.ndarray
) -> tuple[frozenset[int], dict[str, Any]]:
    index = study.index
    cells = _stock_cells(study, exterior, mesh)
    protected = {
        c
        for c in cells
        if not _in_bounds(c, index.allowed.shape) or not index.allowed[c] or study.protected[c]
    }
    removed = frozenset(
        int(index.owners[c]) for c in cells if _in_bounds(c, index.allowed.shape)
    ) - {-1}
    exact = None
    boxes = (
        tuple(legacy_box(p) for p in exterior.upright)
        if exterior.upright and all(p.brick_type.shape == "rectangular" for p in exterior.upright)
        else tuple(_offset_body(p) for p in exterior.geometry_only)
        if exterior.offset_assembly
        else ()
    )
    if boxes:
        # Actual intersection with the *historical mask*, in a reviewed
        # nominal body box. The open source mesh has no certified signed side.
        permission = index.allowed & ~study.protected
        exact = float(
            sum(
                prod(b - a for a, b in zip(*clip, strict=True))
                for body in boxes
                for clip in intrusion_boxes(body, permission).values()
            )
            * MM_PER_LDU**3
        )
    return removed, {
        "protectedCellsTouched": len(protected),
        "historicalIntersectionExactNominalMm3": exact,
        "historicalIntersectionCellVolumeUpperMm3": len(protected) * float(np.prod(CELL_MM)),
        "newCavityCells": sum(
            bool(study.masks.hollow[c] and index.owners[c] < 0)
            for c in cells
            if _in_bounds(c, index.allowed.shape)
        ),
        "intrinsicBodyClearance": not any(
            body_overlap(a, b) for a, b in combinations(exterior.upright, 2)
        ),
    }


def _cut_stock(study: Study, plan: tuple[Placement, ...], box: np.ndarray) -> set[int] | None:
    index = study.index
    if any(not _in_grid(p, index.allowed.shape) or p.position.z <= 0 for p in plan):
        return None
    removed = set().union(*(stock_owners(index, p) for p in plan))
    if len(removed) > MAX_REMOVED:
        return None
    for part in (*plan, *(index.placements[i] for i in sorted(removed))):
        sections = envelope(part)
        if part.position.z == 0 or any(
            s.start < a or s.stop > b for s, a, b in zip(sections, box[0], box[1], strict=True)
        ):
            return None
    if any(index.placements[i].brick_type.shape != "rectangular" for i in removed):
        return None
    return removed


def regional_plans(
    study: Study, exterior: Exterior, box: np.ndarray
) -> Iterator[tuple[Option, int]]:
    """Fix exterior poses first, then make stock with exact contacting planes."""
    index = study.index
    if not exterior.upright:
        return
    primary = exterior.upright
    support_choices: list[tuple[Placement, ...]] = [()]
    for part in primary:
        sx, sy, sz = envelope(part)
        for x, y in product(range(sx.start, sx.stop), range(sy.start, sy.stop)):
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                bridge = _placement(
                    "3023", (x + min(dx, 0), y + min(dy, 0), sz.start - 1), 90 if dy else 0
                )
                if index.supports(bridge, part):
                    support_choices.append((bridge,))
                    for layer in range(2, MAX_SUPPORT_LAYERS + 1):
                        foot = _placement(
                            "3023",
                            (x + min(dx, 0), y + min(dy, 0), sz.start - layer),
                            90 if dy else 0,
                        )
                        support_choices.append((bridge, foot))
    if len(primary) == 2:
        singles = support_choices[1:9:2]
        support_choices.extend(
            (*first, *second)
            for first, second in combinations(singles, 2)
            if all(a != b and not body_overlap(a, b) for a, b in product(first, second))
        )
    for support in support_choices:
        plan = (*primary, *support)
        removed = _cut_stock(study, plan, box)
        if removed is None:
            # This is still a bounded construction attempt.
            yield Option("no bounded stock plan", frozenset(), ()), len(support)
            continue
        for plates in (False, True):
            rebuilt = repack(index, plan, removed, plates_first=plates)
            yield (
                Option(
                    "surface-first upright",
                    frozenset(removed),
                    _inherit_colours(index, removed, rebuilt),
                )
                if rebuilt is not None
                else Option("retile limit", frozenset(removed), ()),
                len(support),
            )


def anchor_plans(study: Study, exterior: Exterior, box: np.ndarray) -> Iterator[tuple[Option, int]]:
    """Build the support at the actual jumper receiver plane, including a lower route."""
    if not exterior.offset_assembly:
        return
    index = study.index
    jumper, cap = exterior.offset_assembly
    low = _offset_body(jumper).low
    x, y, z = low[0] // LDU_PER_STUD, low[1] // LDU_PER_STUD, low[2] // LDU_PER_PLATE
    angle = 90 if jumper.pose.rotation == UPRIGHT[90] else 0
    anchor = _placement("3023", (x, y, z - 1), angle)
    reserve = _placement("3023", (x, y, z), angle)
    # Use the stock under either receiver as alternative bearing routes.
    feet = ((x, y), (x, y + 1) if angle else (x + 1, y))
    for support in ((), *[(_placement("3024", (a, b, z - 2)),) for a, b in feet]):
        stock = (anchor, reserve, *support)
        removed = _cut_stock(study, stock, box)
        if removed is None or any(
            not _in_bounds(c, index.allowed.shape)
            or (index.owners[c] >= 0 and int(index.owners[c]) not in removed)
            for c in _offset_body(cap).buckets()
        ):
            yield Option("no bounded offset stock plan", frozenset(), ()), 1 + len(support)
            continue
        for plates in (False, True):
            rebuilt = repack(index, stock, removed, plates_first=plates)
            if rebuilt is None:
                yield Option("offset retile limit", frozenset(removed), ()), 1 + len(support)
                continue
            yield (
                Option(
                    "surface-first exact jumper",
                    frozenset(removed),
                    _inherit_colours(index, removed, tuple(p for p in rebuilt if p != reserve)),
                    (jumper, cap),
                ),
                1 + len(support),
            )


def verified_interfaces(
    study: Study, option: Option
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Preserve exact old stud contacts to retained part owners with correct pair metadata."""
    index = study.index
    required: set[tuple[int, Cell, bool]] = set()
    for owner in option.removed:
        old = index.placements[owner]
        for other in index.links[owner] - option.removed:
            for contact in legacy_connectors(index.placements[other]):
                if any(contact.mates(mate) for mate in legacy_connectors(old)):
                    required.add((other, contact.position, contact.male))
    met: set[tuple[int, Cell, bool]] = set()
    for other, position, male in required:
        retained = index.placements[other]
        for new in option.upright:
            lower, upper = (retained, new) if male else (new, retained)
            if index.supports(lower, upper) and any(
                c.position == position and c.male != male for c in legacy_connectors(new)
            ):
                met.add((other, position, male))
                break

    def records(contacts: set[tuple[int, Cell, bool]]) -> list[dict[str, Any]]:
        return [
            {
                "retainedPart": pose_record(index.placements[i]),
                "engagementLdu": p,
                "retainedStud": m,
            }
            for i, p, m in sorted(contacts)
        ]

    return records(required), records(required - met)


def constraints(study: Study, option: Option) -> dict[str, Any]:
    """Collect independent findings before composing the ordered acceptance gates."""
    index = study.index
    added = option.upright
    old = tuple(index.placements[i] for i in sorted(option.removed))
    bounded = all(_in_grid(p, index.allowed.shape) for p in added)
    metadata = eligible_parts(expanded=True)
    reviewed = all(
        p.brick_type == metadata.get(p.brick_type.part_id) and p.orientation_degrees in UPRIGHT
        for p in added
    )
    intrinsic = not any(body_overlap(a, b) for a, b in combinations(added, 2))
    new_cells: set[Cell] = set()
    if bounded and reviewed:
        new_cells = _body_material(added)
    positive_cells = positive_body_cells(added) if bounded and reviewed else set()
    recognized_offsets = tuple(p.part_id for p in option.offset) in ((), ("15573", "3024"))
    if option.offset and recognized_offsets:
        offset_cells = {c for p in option.offset for c in _offset_body(p).buckets()}
        new_cells.update(offset_cells)
        positive_cells.update(offset_cells)
    old_cells = _body_material(old)
    unauthorized = [
        c
        for c in sorted(positive_cells)
        if not _in_bounds(c, index.allowed.shape) or not index.allowed[c] or study.protected[c]
    ]
    lost = old_cells - new_cells
    new = new_cells - old_cells
    in_grid = all(_in_bounds(c, index.allowed.shape) for c in new_cells)
    cavity = sum(
        bool(study.masks.hollow[c] and index.owners[c] < 0)
        for c in positive_cells
        if _in_bounds(c, index.allowed.shape)
    )
    cap = len(index.placements) - len(old) + len(added) + len(option.offset) <= study.subject_cap
    stock_bounds = (
        bounded and reviewed and bool(added) and len(added) + len(option.offset) <= MAX_ADDED
    )
    stock_bounds &= not any(p.position.z == 0 for p in (*old, *added))
    reason = (
        index.replace(set(option.removed), added, study.subject_cap, commit=False)
        if stock_bounds
        else "stock limit"
    )
    retained = (
        set().union(*(stock_owners(index, p) for p in added)) - option.removed if bounded else set()
    )
    required, missing = verified_interfaces(study, option) if stock_bounds else ([], [])
    mixed = None
    if option.offset and recognized_offsets:
        try:
            mixed = mixed_evidence(index, option)
        except ValueError:
            reviewed = False
    mixed_pass = not option.offset or bool(mixed and mixed.passed)
    if mixed:
        intrinsic &= not _offset_body(option.offset[0]).overlaps(_offset_body(option.offset[1]))
        intrinsic &= not any(peer >= index.next_id for _, peer in mixed.body_collisions)
    # Count contact routes independently of early material and part-cap failures.
    local_stock = tuple(
        index.placements[i]
        for i in sorted(
            (
                set().union(*(index.links[i] for i in option.removed))
                | {i for p in added if bounded for i in stock_owners_below(study, p)}
            )
            - option.removed
        )
    )
    anchors = all(
        any(index.supports(p, q) for p in (*local_stock, *added) if p != q) for q in added
    )
    if mixed:
        anchors &= not mixed.unsupported_receivers
    reinforcement = any(study.masks.reinforcement[c] for c in lost)
    shell = int(sum(bool(study.masks.shell[c]) for c in lost))
    observed_delta = (
        (
            int(sum(bool(study.masks.observed[c]) for c in new))
            - int(sum(bool(study.masks.observed[c]) for c in lost))
        )
        if in_grid
        else None
    )
    gates = (
        intrinsic,
        not unauthorized and in_grid and bounded,
        reviewed
        and recognized_offsets
        and reason not in {"ineligible part configuration", "unverified part colour"},
        not missing
        and (not mixed or not (mixed.uncertain_clearance or mixed.lost_external_engagements)),
        anchors,
        not retained and (not mixed or not (mixed.body_collisions or mixed.reserved_conflicts)),
        (reason is None and mixed_pass) if reason not in {"protected space", "part cap"} else None,
        stock_bounds
        and cap
        and cavity == 0
        and not reinforcement
        and shell <= MAX_SHELL_CELLS_TRIMMED_PER_PATCH
        and observed_delta is not None
        and observed_delta >= 0,
    )
    return {
        "independent": dict(zip(CONSTRAINTS, gates, strict=True)),
        "firstNotPassed": next(
            (name for name, passed in zip(CONSTRAINTS, gates, strict=True) if passed is not True),
            None,
        ),
        "independentFailures": [
            name for name, passed in zip(CONSTRAINTS, gates, strict=True) if passed is False
        ],
        "strictlyFeasible": all(gates) and reason is None and mixed_pass,
        "legacyTransactionRejection": reason,
        "requiredRetainedInterfaces": required,
        "missingRetainedInterfaces": missing,
        "mixedNominalEvidence": asdict(mixed) if mixed else None,
        "unauthorizedCells": unauthorized,
        "newCavityCells": cavity,
        "lostShellCells": shell,
        "observedCellDelta": observed_delta,
        "retainedReserveConflicts": sorted(retained),
    }


def stock_owners_below(study: Study, part: Placement) -> set[int]:
    x, y, z = envelope(part)
    if z.start <= 0:
        return set()
    return set(np.unique(study.index.owners[x, y, z.start - 1]).tolist()) - {-1}


def candidate_record(study: Study, option: Option) -> dict[str, Any]:
    return {
        "method": option.method,
        "removed": [pose_record(study.index.placements[i]) for i in sorted(option.removed)],
        "placementIdsRemoved": sorted(option.removed),
        "upright": [pose_record(p) for p in option.upright],
        "offset": [asdict(p) for p in option.offset],
        "additionalParts": len(option.upright) + len(option.offset) - len(option.removed),
    }
