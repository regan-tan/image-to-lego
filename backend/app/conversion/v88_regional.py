"""Matched regional trials against the frozen V8.7 subject and cameras."""

from collections import Counter
from dataclasses import dataclass, replace
from itertools import islice
from pathlib import Path
from typing import Any

import numpy as np
from trimesh.triangles import closest_point

from app.conversion.geometry_first_v8 import prepare_source
from app.conversion.v8_outputs import QUAD_TRIANGLES, QUADS
from app.conversion.v83_mechanics import AssemblyIndex
from app.conversion.v83_surface import capture, face_normals
from app.conversion.v84_parts import _world_interfaces
from app.conversion.v84_reconstruction import Cell, _triangles, pose_record
from app.conversion.v85_foundation import FOUNDATION_HEIGHT, lift
from app.conversion.v86_run import _grid_bounds
from app.conversion.v87_refinement import (
    HEAD_WEIGHT,
    MAX_CAVITY_CELLS_PER_PATCH,
    MAX_RAY_TRIALS_PER_SEED,
    MAX_SHELL_CELLS_TRIMMED_PER_PATCH,
    MIN_CHANGED_RAYS,
    MIN_GAIN_MM_RAYS,
    RAY_TOLERANCE_MM,
    Placement,
    RepairMasks,
    _body_material,
    _candidate_stock,
    _inherit_colours,
    local_triangle_depth,
    seed_order,
)
from app.conversion.v87_run import _saved_placements
from app.conversion.v88_fixture import REGISTRY, Box, _stud_box, aligned_cap, connectors, placement
from app.conversion.v88_pose import (
    LDU_PER_PLATE,
    LDU_PER_STUD,
    MM_PER_LDU,
    UPRIGHT,
    PhysicalPlacement,
    Pose,
    grid_to_ldu,
)

REGIONAL_SEEDS = 24
OPTIONS_PER_SEED = 96
NORMAL_WEIGHT_MM = 2.0
SUPPORT_COST_MM = 0.25


@dataclass(frozen=True, slots=True)
class Option:
    method: str
    removed: frozenset[int]
    upright: tuple[Placement, ...]
    offset: tuple[PhysicalPlacement, ...] = ()

    def body_triangles(self) -> list[np.ndarray]:
        if self.offset:
            box = np.asarray(QUADS)[:, QUAD_TRIANGLES].reshape(-1, 3, 3)
            return [
                (
                    (box * (REGISTRY[p.part_id].length, LDU_PER_STUD, LDU_PER_PLATE))
                    @ np.asarray(p.pose.rotation).T
                    + p.pose.translation
                )
                * MM_PER_LDU
                for p in self.offset
            ]
        return [_triangles(part) for part in self.upright]


def _rank(option: Option, points: np.ndarray, normals: np.ndarray) -> tuple[float, ...]:
    if not len(points):
        return (float("inf"),)
    # The last offset body is the exterior cap. Upright stock starts with
    # its exterior part. Supporting stock is accounted for as material cost.
    geometry = option.body_triangles()
    primary = geometry[-1] if option.offset else geometry[0]
    nearest = closest_point(  # type: ignore[no-untyped-call]
        np.tile(primary, (len(points), 1, 1)), np.repeat(points, len(primary), axis=0)
    ).reshape(len(points), len(primary), 3)
    distance = np.linalg.norm(nearest - points[:, None], axis=2)
    cosine = np.clip(normals @ face_normals(primary).T, -1, 1)
    winner = (distance + NORMAL_WEIGHT_MM * (1 - cosine)).argmin(axis=1)
    source_to_part = float(distance[np.arange(len(points)), winner].mean())
    centroid_deltas = primary.mean(axis=1)[:, None, :] - points[None, :, :]
    part_to_source = float(np.linalg.norm(centroid_deltas, axis=2).min(axis=1).mean())
    normal_error = float((1 - cosine[np.arange(len(points)), winner]).mean())
    variation = float(1 - np.linalg.norm(normals.mean(axis=0)))
    # Give higher-curvature regions more say in normal agreement, using
    # a bounded dispersion proxy from the actual sampled surface normals.
    support_cost = max(0, len(geometry) - 1)
    additional = max(0, len(geometry) - len(option.removed))
    score = (
        source_to_part
        + part_to_source
        + NORMAL_WEIGHT_MM * (1 + variation) * normal_error
        + SUPPORT_COST_MM * (support_cost + additional)
    )
    return score, source_to_part, part_to_source, normal_error, variation


def _offset_options(cell: Cell) -> tuple[Option, ...]:
    x, y, z = cell
    options = []
    for angle, anchors in (
        (0, ((x - 1, y), (x, y))),
        (90, ((x, y - 1), (x, y))),
    ):
        for anchor_x, anchor_y in anchors:
            corner = grid_to_ldu((anchor_x, anchor_y + (2 if angle else 0), z - 1))
            jumper = placement("15573", Pose(corner, UPRIGHT[angle]))
            options.append(Option("half-stud", frozenset(), (), (jumper, aligned_cap(jumper))))
    return tuple(options)


def _offset_body(part: PhysicalPlacement) -> Box:
    size = REGISTRY[part.part_id].length
    return Box((0, 0, 0), (size, LDU_PER_STUD, LDU_PER_PLATE)).transformed(part.pose)


def _replace_matching_plate(option: Option, index: AssemblyIndex) -> Option:
    """Permit swapping a same-footprint 3023 with no attached upper stock."""
    body = _offset_body(option.offset[0])
    cells = tuple(body.buckets())
    if any(
        coord < 0 or coord >= extent
        for cell in cells
        for coord, extent in zip(cell, index.allowed.shape, strict=True)
    ):
        return option
    owners = {int(index.owners[cell]) for cell in cells}
    if len(owners) != 1 or -1 in owners:
        return option
    owner = owners.pop()
    existing = index.placements[owner]
    if (
        existing.brick_type.part_id != "3023"
        or existing.position.z == 0
        or any(index.placements[n].position.z >= existing.position.z for n in index.links[owner])
    ):
        return option
    # Same nominal footprint and exact end-stud validation preserve every
    # external downward engagement that the replaced plate used.
    if _body_material((existing,)) != set(cells):
        return option
    return replace(option, removed=frozenset({owner}))


def _offset_rejection(
    option: Option, index: AssemblyIndex, masks: RepairMasks, cap: int
) -> str | None:
    """Validate regional trials against retained integer structural stock.

    These trials reserve every positive-volume body cell. The two jumper
    ends must engage known flat legacy studs. Any retained material in the
    cap stud's sweep is conservatively rejected.
    """
    if len(index.placements) + len(option.offset) - len(option.removed) > cap:
        return "part cap"
    material = set()
    for part in option.offset:
        for cell in _offset_body(part).buckets():
            if not all(
                0 <= coord < count for coord, count in zip(cell, index.allowed.shape, strict=True)
            ):
                return "out of bounds"
            if not index.allowed[cell]:
                return "protected space"
            owner = int(index.owners[cell])
            if owner >= 0 and owner not in option.removed:
                return "retained body or reserved envelope"
            if owner < 0:
                material.add(cell)
    if sum(bool(masks.hollow[cell]) for cell in material) > MAX_CAVITY_CELLS_PER_PATCH:
        return "cavity limit"
    if not any(masks.shell[cell] for cell in material):
        return "no historical shell recovered"
    jumper, cap_part = option.offset
    jumper_stud, *receivers = connectors(jumper.part_id, jumper.pose)
    _, cap_receiver = connectors(cap_part.part_id, cap_part.pose)
    if not jumper_stud.mates(cap_receiver):
        return "misaligned offset cap"
    for receiver in receivers:
        x, y, z = receiver.position
        if z <= 0:
            return "would change the foundation interface"
        owner = int(index.owners[x // LDU_PER_STUD, y // LDU_PER_STUD, z // LDU_PER_PLATE - 1])
        if owner < 0:
            return "missing paired anchor studs"
        supporting = index.placements[owner]
        if supporting.brick_type.shape != "rectangular":
            return "unreviewed anchor geometry"
        studs, _ = _world_interfaces(supporting)
        if receiver.position not in {grid_to_ldu(stud.coordinate) for stud in studs}:
            return "missing paired anchor studs"
    # Both candidate bodies sit within the jumper's two-cell footprint. Cap
    # stud clearance checks every cell its radius can reach at the next level.
    cap_stud, _ = connectors(cap_part.part_id, cap_part.pose)
    for cell in _stud_box(cap_stud).buckets():
        if cell[2] >= index.allowed.shape[2] or index.owners[cell] >= 0:
            return "unverified cap stud clearance"
    return None


def _upright_rejection(
    option: Option, index: AssemblyIndex, masks: RepairMasks, cell: Cell, missing: bool, cap: int
) -> str | None:
    removed = set(option.removed)
    rejection = index.replace(removed, option.upright, cap, commit=False)
    if rejection:
        return rejection
    previous = _body_material(tuple(index.placements[i] for i in sorted(removed)))
    occupied = _body_material(option.upright)
    new, lost = occupied - previous, previous - occupied
    lost_shell = sum(bool(masks.shell[c]) for c in lost)
    if any(masks.reinforcement[c] for c in lost):
        return "would remove planned reinforcement"
    if sum(bool(masks.hollow[c]) for c in new) > MAX_CAVITY_CELLS_PER_PATCH:
        return "cavity limit"
    if lost_shell > MAX_SHELL_CELLS_TRIMMED_PER_PATCH:
        return "shell trim limit"
    if missing and (cell not in new or sum(bool(masks.shell[c]) for c in new) <= lost_shell):
        return "does not recover seeded shell"
    if sum(bool(masks.observed[c]) for c in new) < sum(bool(masks.observed[c]) for c in lost):
        return "would regress historical observed coverage"
    return None


def regional_trials(source_bytes: bytes, baseline: Path, records: dict[str, Any]) -> dict[str, Any]:
    state = records["state"]
    subject = tuple(
        lift(p, -FOUNDATION_HEIGHT)
        for p in _saved_placements(records["canonical"])[: state["subjectParts"]]
    )
    with np.load(baseline / "material-classes.npz", allow_pickle=False) as data:
        solid, shell, reinforcement, hollow, observed = (
            data[k]
            for k in (
                "permitted_material",
                "shell",
                "reinforcement",
                "intentional_hollow",
                "source_observed",
            )
        )
    with np.load(baseline / "assembly-occupancy.npz", allow_pickle=False) as data:
        occupied = data["subject_occupied"]
    with np.load(baseline / "boundary-evidence.npz", allow_pickle=False) as data:
        evidence_lookup = {tuple(cell): i for i, cell in enumerate(data["cells"].tolist())}
        closest, normals, face_ids = (data[k] for k in ("closest_mm", "normals", "face_ids"))
    masks = RepairMasks(shell, reinforcement, hollow, observed, occupied)
    index = AssemblyIndex.build(subject, solid, expanded=True)
    source = prepare_source(source_bytes, grid=records["grid"], source_color=True)
    full = capture(source, subject, _grid_bounds(solid.shape))
    head = capture(source, subject, np.asarray(state["roiMm"]), clip=True)
    frames = (full.views, head.views)
    cap = state["maxParts"] - state["foundationParts"]
    results: list[dict[str, Any]] = []
    seeds = (
        (cell, missing) for cell, missing in seed_order(index, masks, full, head) if cell[2] > 1
    )
    for cell, missing in islice(seeds, REGIONAL_SEEDS):
        row = evidence_lookup.get(cell)
        if row is None:
            points = source_normals = np.empty((0, 3))
        else:
            keep = face_ids[row] >= 0
            points, source_normals = closest[row][keep], normals[row][keep]
        upright: dict[Option, None] = {}
        seen: set[tuple[frozenset[int], frozenset[Placement]]] = set()
        rejected = Counter[str]()
        options = 0
        # Reserve the same per-seed operation cap for all arms, including the
        # four possible jumper anchor directions in the expanded arm.
        offset = _offset_options(cell) if missing else ()
        for method, removed, stock in islice(
            _candidate_stock(index, cell, missing, points, source_normals),
            OPTIONS_PER_SEED - len(offset),
        ):
            options += 1
            if not stock:
                rejected[method] += 1
                continue
            option = Option(method, frozenset(removed), _inherit_colours(index, removed, stock))
            identity = option.removed, frozenset(stock)
            if identity in seen:
                rejected["duplicate proposal"] += 1
                continue
            seen.add(identity)
            why = _upright_rejection(option, index, masks, cell, missing, cap)
            if why:
                rejected[why] += 1
            else:
                upright[option] = None
        eligible_offset = []
        offset_rejections = Counter[str]()
        matching_plate_swaps = 0
        for proposed in offset:
            option = _replace_matching_plate(proposed, index)
            matching_plate_swaps += bool(option.removed)
            why = _offset_rejection(option, index, masks, cap)
            if why:
                offset_rejections[why] += 1
            else:
                eligible_offset.append(option)
        ranks = {
            option: _rank(option, points, source_normals) for option in (*upright, *eligible_offset)
        }
        orders = {
            "legacyOrder": list(upright),
            "rankedUpright": sorted(upright, key=ranks.__getitem__),
            "rankedWithHalfStud": sorted((*upright, *eligible_offset), key=ranks.__getitem__),
        }
        scores: dict[Option, dict[str, Any]] = {}
        for name, sequence in orders.items():
            evaluated = []
            for option in sequence[:MAX_RAY_TRIALS_PER_SEED]:
                if option not in scores:
                    before = [_triangles(index.placements[i]) for i in sorted(option.removed)]
                    gains, raw, missed, excess, changed = local_triangle_depth(
                        index, set(option.removed), before, option.body_triangles(), frames
                    )
                    passed = (
                        changed >= MIN_CHANGED_RAYS
                        and sum(gains) >= MIN_GAIN_MM_RAYS
                        and min((*gains, *raw)) >= -RAY_TOLERANCE_MM
                        and max(missed) <= 0
                    )
                    cost = max(1, len(option.upright) + len(option.offset) - len(option.removed))
                    scores[option] = {
                        "method": option.method,
                        "upright": [pose_record(p) for p in option.upright],
                        "offsetLdu": [p.pose.translation for p in option.offset],
                        "removed": [
                            pose_record(index.placements[i]) for i in sorted(option.removed)
                        ],
                        "gainMmRays": gains,
                        "physicalDepthGainMmRays": raw,
                        "missingRayChange": missed,
                        "excessRayChange": excess,
                        "changedRays": changed,
                        "rankingCriteria": ranks[option] if len(ranks[option]) > 1 else None,
                        "passesFrozenGates": passed,
                        "weightedGainPerAdditionalPart": (gains[0] + HEAD_WEIGHT * gains[1]) / cost,
                    }
                evaluated.append(scores[option])
            results.append(
                {
                    "seed": cell,
                    "missingShell": missing,
                    "arm": name,
                    "generated": options + (len(offset) if name == "rankedWithHalfStud" else 0),
                    "mechanicallyAndMaterialFeasible": len(sequence),
                    "uprightRejections": dict(rejected),
                    "offsetGenerated": len(offset) if name == "rankedWithHalfStud" else 0,
                    "offsetFeasible": len(eligible_offset) if name == "rankedWithHalfStud" else 0,
                    "matchingPlateSwaps": matching_plate_swaps
                    if name == "rankedWithHalfStud"
                    else 0,
                    "offsetRejections": dict(offset_rejections)
                    if name == "rankedWithHalfStud"
                    else {},
                    "evaluated": evaluated,
                }
            )
    qualifying_half_stud = 0
    for i in range(0, len(results), 3):
        _, ranked_upright, expanded = results[i : i + 3]
        best_upright = max(
            (
                trial["weightedGainPerAdditionalPart"]
                for trial in ranked_upright["evaluated"]
                if trial["passesFrozenGates"]
            ),
            default=0.0,
        )
        qualifying_half_stud += sum(
            trial["method"] == "half-stud"
            and trial["passesFrozenGates"]
            and trial["weightedGainPerAdditionalPart"] > best_upright + RAY_TOLERANCE_MM
            for trial in expanded["evaluated"]
        )
    return {
        "regionalSeeds": REGIONAL_SEEDS,
        "optionsPerSeed": OPTIONS_PER_SEED,
        "raysPerSeed": MAX_RAY_TRIALS_PER_SEED,
        "qualifyingHalfStudAlternatives": qualifying_half_stud,
        "trials": results,
    }
