"""Offline permission-first screening using the existing reviewed coverage contract."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from time import monotonic

import numpy as np

from app.conversion import experimental_assembly as mech
from app.conversion import joint_reconstruction as joint
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.part_catalogue import PART_BY_ID
from scripts.recover_structure_m11c1 import record_pose


@dataclass(frozen=True)
class Template:
    part_id: str
    angle: int
    permission_cells: tuple[tuple[int, int, int], ...]
    receivers: tuple[tuple[float, float, float], ...]
    size: tuple[int, int, int]


def templates() -> tuple[Template, ...]:
    result = []
    for key in sorted(joint.STOCK):
        part = PART_BY_ID[key]
        # All four reviewed quarter turns, including asymmetric specialised poses.
        for angle in (0, 90, 180, 270):
            p = BrickPlacement(part, GridPosition(0, 0, 0), angle, "black")
            shape = mech.geometry(p)
            cells = tuple(sorted({(x // 4, y // 4, z // 4) for x, y, z in shape.coverage}))
            dx, dy = (
                (part.length_studs, part.width_studs)
                if angle % 180 == 0
                else (part.width_studs, part.length_studs)
            )
            result.append(
                Template(
                    key,
                    angle,
                    cells,
                    tuple(c.coordinate for c in shape.receivers),
                    (dx, dy, part.height_plates),
                )
            )
    return tuple(result)


def permission_prefilter(
    allowed: np.ndarray,
    position: GridPosition,
    offsets: tuple,
    counts: Counter,
    lookup_limit: int,
    forbidden: Counter,
) -> str | None:
    """Sound rejection: every translated cell here is required by permissions()."""
    for dx, dy, dz in offsets:
        counts["permission cell lookups"] += 1
        if counts["permission cell lookups"] > lookup_limit:
            raise mech.WorkLimit("permission lookup limit")
        cell = (position.x + dx, position.y + dy, position.z + dz)
        if not all(0 <= a < b for a, b in zip(cell, allowed.shape, strict=True)):
            return "outside physical domain"
        if not allowed[cell]:
            forbidden[cell] += 1
            return "outside original permission"
    return None


def scan(
    state: mech.Assembly,
    missing: np.ndarray,
    scope: tuple,
    limits: dict,
    started: float,
    original_target: np.ndarray | None = None,
) -> dict:
    counts: Counter = Counter()
    forbidden: Counter = Counter()
    source_points = np.argwhere(missing)
    if not len(source_points):
        return {"candidates": (), "counts": counts, "forbidden": forbidden}
    low, high = scope
    supports = []
    for owner, shape in state.shapes.items():
        for stud, _ in shape.studs:
            counts["support interfaces scanned"] += 1
            if counts["support interfaces scanned"] > limits["supportInterfaces"]:
                raise mech.WorkLimit("support interface limit")
            x, y, z = stud.coordinate
            if (
                low[0] - 4 <= x <= high[0] + 4
                and low[1] - 4 <= y <= high[1] + 4
                and low[2] <= z <= high[2]
            ):
                dist = int(np.min(np.abs(source_points - (x, y, z - 2)).sum(axis=1)))
                supports.append((dist, owner, stud.coordinate))
    supports.sort(key=lambda row: (row[0], row[1], row[2]))
    counts["potential support interfaces"] = len(supports)
    ts = templates()
    counts["template builds"] = len(ts)
    if len(ts) > limits["templateBuilds"]:
        raise mech.WorkLimit("template construction limit")
    # Round-robin identities before exploring their next receiver/rotation.
    lists = {k: [] for k in sorted(joint.STOCK)}
    for t in ts:
        for receiver in t.receivers:
            lists[t.part_id].append((t, receiver))
    alignments = []
    for i in range(max(map(len, lists.values()), default=0)):
        for key in sorted(lists):
            if i < len(lists[key]):
                alignments.append(lists[key][i])
    counts["potential alignments"] = len(supports) * len(alignments)
    seen = set()
    eligible = defaultdict(list)
    truncated = None
    for _, _, stud in supports:
        for template, receiver in alignments:
            if counts["alignment operations"] >= limits["alignmentOperations"]:
                truncated = "alignment operation limit"
                break
            if monotonic() - started >= limits["seconds"]:
                truncated = "screening deadline"
                break
            counts["alignment operations"] += 1
            difference = tuple(a - b for a, b in zip(stud, receiver, strict=True))
            if any(abs(v - round(v)) > 1e-9 for v in difference):
                counts["noninteger anchors"] += 1
                continue
            x, y, z = map(round, difference)
            dx, dy, dz = template.size
            if (
                x < low[0]
                or y < low[1]
                or z < low[2]
                or x + dx > high[0]
                or y + dy > high[1]
                or z + dz > high[2]
            ):
                counts["outside scope"] += 1
                continue
            section = missing[x : x + dx, y : y + dy, z - 2 : z - 2 + dz]
            if not section.size or not section.any():
                counts["no target opportunity"] += 1
                continue
            key = (template.part_id, template.angle, x, y, z)
            if key in seen:
                counts["duplicate poses"] += 1
                continue
            if len(seen) >= limits["uniquePoses"]:
                truncated = "unique-pose storage limit"
                break
            seen.add(key)
            counts["unique poses"] += 1
            position = GridPosition(x, y, z)
            try:
                failure = permission_prefilter(
                    state.allowed,
                    position,
                    template.permission_cells,
                    counts,
                    limits["permissionLookups"],
                    forbidden,
                )
            except mech.WorkLimit as exc:
                truncated = str(exc)
                break
            if failure:
                counts["prefilter: " + failure] += 1
                continue
            counts["prefilter survivors"] += 1
            if original_target is not None and any(
                not all(
                    0 <= value < size
                    for value, size in zip(
                        (x + ox, y + oy, z + oz - 2), original_target.shape, strict=True
                    )
                )
                or not original_target[x + ox, y + oy, z + oz - 2]
                for ox, oy, oz in template.permission_cells
            ):
                counts["survivors with non-target permitted cells"] += 1
            # Upper bound on potential gain; exact body coverage is assessed after geometry.
            gain = int(section.sum())
            eligible[template.part_id].append((-gain, x, y, z, template.angle, template))
        if truncated:
            break
    counts["unexamined alignments"] = (
        counts["potential alignments"] - counts["alignment operations"]
    )
    candidates = []
    for group in eligible.values():
        group.sort(key=lambda row: row[:5])
    for i in range(max((len(v) for v in eligible.values()), default=0)):
        for key in sorted(eligible):
            group = eligible[key]
            if i < len(group):
                _, x, y, z, angle, _ = group[i]
                candidates.append(
                    BrickPlacement(PART_BY_ID[key], GridPosition(x, y, z), angle, "black")
                )
    return {
        "candidates": tuple(candidates),
        "counts": counts,
        "forbidden": forbidden,
        "truncated": truncated,
    }


def validate_candidates(
    state: mech.Assembly,
    candidates: tuple[BrickPlacement, ...],
    missing: np.ndarray,
    witness: np.ndarray,
    camera,
    limits: dict,
    started: float,
    counts: Counter,
) -> dict:
    from app.conversion.iterative_reconstruction import measured_raster

    work = mech.Work()
    eligible = []
    conflicts = []
    stop = None
    for candidate in candidates:
        if counts["prepared geometries"] >= limits["geometryBuilds"]:
            stop = "geometry preparation limit"
            break
        if monotonic() - started >= limits["seconds"]:
            stop = "recovery deadline"
            break
        try:
            shape = mech.geometry(candidate)
            counts["prepared geometries"] += 1
            counts["occupancy memberships"] += len(shape.coverage)
            if counts["occupancy memberships"] > limits["occupancyMemberships"]:
                raise mech.WorkLimit("occupancy membership limit")
            mech.permissions(
                candidate, shape, state.allowed, state.protected, work, historical=state.historical
            )
            new = state.next_id
            edges = set()
            for owner in state.spatial.query(shape.bounds, work):
                counts["pair checks"] += 1
                if counts["pair checks"] > limits["pairChecks"]:
                    raise mech.WorkLimit("pair check limit")
                try:
                    edges.update(
                        mech.pair_edges(
                            owner,
                            new,
                            {owner: state.placements[owner], new: candidate},
                            {owner: state.shapes[owner], new: shape},
                            work,
                        )
                    )
                except ValueError as exc:
                    if len(conflicts) < limits["conflictSamples"]:
                        conflicts.append(
                            {
                                "candidate": record_pose(candidate),
                                "owner": owner,
                                "retained": record_pose(state.placements[owner]),
                                "reason": str(exc),
                            }
                        )
                    raise
            if not any(a in state.grounded and b == new for a, b in edges):
                counts["invalid support"] += 1
                continue
            if witness.any() and np.any(
                measured_raster(shape.triangles, camera, work).visible & witness
            ):
                counts["opening witness"] += 1
                continue
            cells = {(x // 4, y // 4, z // 4 - 2) for x, y, z in shape.coverage}
            gain = sum(
                1
                for x, y, z in cells
                if 0 <= x < missing.shape[0]
                and 0 <= y < missing.shape[1]
                and 0 <= z < missing.shape[2]
                and missing[x, y, z]
            )
            if gain:
                counts["mechanically eligible"] += 1
                eligible.append(
                    (
                        -gain,
                        candidate.position.z,
                        candidate.position.x,
                        candidate.position.y,
                        candidate.brick_type.part_id,
                        candidate.orientation_degrees,
                        candidate,
                    )
                )
                eligible.sort(key=lambda v: v[:-1])
                if len(eligible) > limits["retainedCandidates"]:
                    eligible.pop()
                    counts["retention discarded"] += 1
        except ValueError as exc:
            counts["full rejected: " + str(exc)] += 1
        except mech.WorkLimit as exc:
            stop = str(exc)
            break
    counts["unprepared survivors"] = len(candidates) - counts["prepared geometries"]
    return {
        "eligible": tuple(row[-1] for row in eligible),
        "conflicts": conflicts,
        "stop": stop,
        "work": dict(work.counts),
    }
