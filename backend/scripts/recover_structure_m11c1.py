"""Explicit, bounded addition-only recovery of the frozen Boom Box handle."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from time import monotonic

import numpy as np
from PIL import Image

from app.conversion import experimental_assembly as mech
from app.conversion import joint_reconstruction as joint
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.v8_visuals import camera_for, rasterize
from app.conversion.v83_refinement import _loss
from app.conversion.v83_surface import ORTHOGRAPHIC_VIEWS, View
from scripts.replay_independent_baseline import load_baseline
from scripts.run_catalogue_milestone_5a import authentic_mesh
from scripts.run_catalogue_milestone_6ap2_pilot import evaluate, peak_working_set_bytes
from scripts.run_structure_first_m11c1 import BASE, ROOT, SEAL

PROTOCOL = ROOT / "artifacts/catalog-expansion/milestone-11c/m11c1/protocol.json"
FEATURE = ROOT / "artifacts/catalog-expansion/milestone-11c/m11c1/trace-01/feature.npz"
TRACE = ROOT / "artifacts/catalog-expansion/milestone-11c/m11c1/trace-01/trace.json"


def candidates(missing: np.ndarray, limit: int, scan_limit: int) -> tuple[BrickPlacement, ...]:
    result = []
    operations = 0
    for x, y, z in np.argwhere(missing).tolist():
        for key in sorted(joint.STOCK):
            part = PART_BY_ID[key]
            angles = (
                (0, 90, 180, 270)
                if key in joint.SPECIALISED_STOCK
                else ((0,) if part.length_studs == part.width_studs else (0, 90))
            )
            for angle in angles:
                operations += 1
                if operations > scan_limit:
                    raise mech.WorkLimit("candidate enumeration limit")
                dx, dy = (
                    (part.length_studs, part.width_studs)
                    if angle % 180 == 0
                    else (part.width_studs, part.length_studs)
                )
                high = (x + dx, y + dy, z + part.height_plates)
                if any(a > b for a, b in zip(high, missing.shape, strict=True)):
                    continue
                if not missing[x : high[0], y : high[1], z : high[2]].all():
                    continue
                result.append(BrickPlacement(part, GridPosition(x, y, z + 2), angle, "black"))
                if len(result) > limit:
                    raise mech.WorkLimit("retained candidate limit")
    return tuple(result)


def record_pose(p: BrickPlacement) -> dict:
    return {
        "partId": p.brick_type.part_id,
        "position": [p.position.x, p.position.y, p.position.z],
        "rotation": p.orientation_degrees,
        "colour": p.color,
    }


def audit_additions(before: mech.Assembly, after: mech.Assembly, cap: int) -> None:
    after.audit(cap, mech.Work())
    if len(after.groups) != 1 or any(
        after.placements.get(i) != placement for i, placement in before.placements.items()
    ):
        raise ValueError("retained assembly changed or disconnected")


def search(state: mech.Assembly, universe: tuple[BrickPlacement, ...], limits: dict) -> dict:
    start = monotonic()
    work = mech.Work()
    shapes = {}
    viable = []
    roots = []
    pair_checks = 0
    rejected: Counter[str] = Counter()
    for candidate in universe:
        if monotonic() - start > limits["seconds"]:
            raise mech.WorkLimit("candidate preparation deadline")
        try:
            shape = mech.geometry(candidate)
            mech.permissions(
                candidate, shape, state.allowed, state.protected, work, historical=state.historical
            )
            placements = dict(state.placements)
            owner = state.next_id
            placements[owner] = candidate
            mapping = dict(state.shapes)
            mapping[owner] = shape
            support = set()
            for neighbour in state.spatial.query(shape.bounds, work):
                pair_checks += 1
                if pair_checks > limits["pairChecks"]:
                    raise mech.WorkLimit("retained pair check limit")
                support.update(mech.pair_edges(neighbour, owner, placements, mapping, work))
            shapes[len(viable)] = shape
            viable.append(candidate)
            if any(b == owner for _, b in support):
                roots.append(len(viable) - 1)
        except ValueError as exc:
            rejected[str(exc)] += 1
    if len(viable) > limits["retainedCandidates"]:
        raise mech.WorkLimit("viable candidate limit")
    # Only evaluated on demand; this is not claimed to be a complete conflict graph.
    attempts = 0
    best = None
    best_score = (-1, 0)
    capped = False
    candidate_pairs = 0
    for root in roots:
        paths = [(root,)]
        for child in range(len(viable)):
            if viable[child].position.z <= viable[root].position.z:
                continue
            if not mech.intersects(shapes[root].bounds, shapes[child].bounds):
                continue
            candidate_pairs += 1
            if pair_checks + candidate_pairs > limits["pairChecks"]:
                raise mech.WorkLimit("candidate pair check limit")
            try:
                edges = mech.pair_edges(
                    root, child, {root: viable[root], child: viable[child]}, shapes, work
                )
            except ValueError:
                continue
            if (root, child) in edges:
                paths.append((root, child))
        # Coordinated paths are considered before singleton paths.
        paths.sort(key=lambda p: (-len(p), p))
        for path in paths:
            if attempts >= limits["arrangements"]:
                capped = True
                break
            if monotonic() - start > limits["seconds"]:
                raise mech.WorkLimit("search deadline")
            attempts += 1
            added = tuple(viable[i] for i in path)
            try:
                proposed = state.propose(set(), added, limits["partCap"], work, independent=False)
            except ValueError as exc:
                rejected[str(exc)] += 1
                continue
            cells = {
                tuple(value // 4 for value in cell) for i in path for cell in shapes[i].coverage
            }
            score = (len(cells), -len(path))
            if score > best_score:
                best_score = score
                best = (added, proposed)
        if capped:
            break
    return {
        "state": best[1] if best else state,
        "added": best[0] if best else (),
        "universe": len(universe),
        "viable": len(viable),
        "roots": len(roots),
        "pairChecks": pair_checks + candidate_pairs,
        "attempts": attempts,
        "termination": "arrangement limit" if capped else "candidate paths exhausted",
        "rejections": dict(rejected),
        "work": dict(work.counts),
        "seconds": monotonic() - start,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    protocol = json.loads(PROTOCOL.read_text())
    limits = protocol["limits"]
    summary, state, _, groups = load_baseline(
        json.loads(SEAL.read_text(encoding="utf-8-sig")), "BoomBox"
    )
    trace = json.loads(TRACE.read_text())
    with np.load(FEATURE, allow_pickle=False) as data:
        feature, occupied = data["feature"], data["occupied"]
    with np.load(BASE / "masks.npz", allow_pickle=False) as masks:
        missing = feature & masks["target"] & masks["permission"] & ~occupied
    if int(feature.sum()) > limits["featureCells"]:
        raise mech.WorkLimit("feature size limit")
    # Freeze the exact feature, local cameras and source frames before proposing recovery.
    with np.load(BASE / "source-geometry.npz", allow_pickle=False) as data:
        triangles = data["vertices"][data["faces"]] + (0, 0, 6.4)
    bounds = np.asarray(trace["boundsMmUnlifted"]) + (0, 0, 6.4)
    local = {}
    frames = {}
    cameras = {}
    for name, axes in ORTHOGRAPHIC_VIEWS.items():
        camera = camera_for(bounds, axes, 160, clip=True)
        frame = rasterize(triangles, camera)
        local["region-handle-" + name] = View(camera, frame, frame)
        frames[name + "-depth"] = frame.depth
        frames[name + "-visible"] = frame.visible
        cameras[name] = {
            "center": camera.center.tolist(),
            "basis": camera.basis.tolist(),
            "pixelsPerMm": camera.pixels_per_mm,
            "size": camera.size,
            "clipMm": bounds.tolist(),
        }
    np.savez_compressed(args.output / "feature-source-frames.npz", **frames)
    manifest = {
        "protocol": protocol,
        "baseline": summary,
        "featureSha256": hashlib.sha256(FEATURE.read_bytes()).hexdigest(),
        "sourceFramesSha256": hashlib.sha256(
            (args.output / "feature-source-frames.npz").read_bytes()
        ).hexdigest(),
        "cameras": cameras,
        "openingWitness": "unavailable",
    }
    (args.output / "freeze.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    base_parts = tuple(state.placements.values())
    metrics0 = evaluate(base_parts, (local, groups[3]))
    record = {"status": "incomplete", "S0": metrics0, "trace": trace}
    try:
        universe = candidates(missing, limits["retainedCandidates"], limits["candidateEnumeration"])
        result = search(state, universe, limits)
        final = result.pop("state")
        added = result.pop("added")
        record["search"] = {**result, "selected": [record_pose(p) for p in added]}
        audit_additions(state, final, limits["partCap"])
        final_parts = tuple(final.placements.values())
        metrics1 = evaluate(final_parts, (local, groups[3]))
        new_cells = set()
        for p in added:
            for x, y, z in mech.geometry(p).coverage:
                new_cells.add((x // 4, y // 4, z // 4 - 2))
        recovered = sum(
            1
            for x, y, z in new_cells
            if 0 <= x < missing.shape[0]
            and 0 <= y < missing.shape[1]
            and 0 <= z < missing.shape[2]
            and missing[x, y, z]
        )
        record.update(
            status="complete",
            audit="passed",
            components=len(final.groups),
            foundationUnchanged=True,
            removedOwners=[],
            addedCount=len(added),
            featureRecoveredCells=recovered,
            featureMissingAfter=int(missing.sum()) - recovered,
            S1=metrics1,
            peakWorkingSetBytes=peak_working_set_bytes(),
        )
        # Fixed local and whole front depth and error comparisons use existing rasterization.
        meshes = [authentic_mesh(base_parts), authentic_mesh(final_parts)]
        for label, view in (
            ("local", local["region-handle-front"]),
            ("whole", groups[3]["whole-front"]),
        ):
            renders = [rasterize(mesh, view.camera) for mesh in meshes]
            canvas = np.zeros((view.camera.size, view.camera.size * 3, 3), dtype=np.uint8)
            for index, frame in enumerate([view.source, *renders]):
                image = np.zeros((*frame.visible.shape, 3), dtype=np.uint8)
                image[frame.visible] = 180
                if index:
                    union = view.source.visible | frame.visible
                    loss = np.zeros(union.shape)
                    loss[union] = _loss(view.source.depth[union], frame.depth[union])
                    image[:, :, 0] = np.clip(loss / 20 * 255, 0, 255).astype(np.uint8)
                    image[:, :, 1] = np.clip((1 - loss / 20) * 160, 0, 160).astype(np.uint8) * union
                canvas[:, index * view.camera.size : (index + 1) * view.camera.size] = image
            Image.fromarray(canvas).save(args.output / (label + "-front.png"))
    except (ValueError, mech.WorkLimit) as exc:
        record["reason"] = f"{type(exc).__name__}: {exc}"
    encoded = json.dumps(record, indent=2, default=str).encode()
    if len(encoded) > limits["outputBytes"]:
        raise mech.WorkLimit("output limit")
    (args.output / "result.json").write_bytes(encoded)
    print(
        json.dumps({k: v for k, v in record.items() if k not in ("S0", "S1", "trace")}, indent=2),
        flush=True,
    )


if __name__ == "__main__":
    main()


def projected_opening(visible: np.ndarray) -> np.ndarray:
    """Largest enclosed source-background component; a projected ray witness only."""
    from collections import deque

    background = ~visible
    seen = np.zeros_like(background)
    enclosed = []
    height, width = background.shape
    for y in range(height):
        for x in range(width):
            if not background[y, x] or seen[y, x]:
                continue
            queue = deque([(y, x)])
            seen[y, x] = True
            points = []
            boundary = False
            while queue:
                row, column = queue.popleft()
                points.append((row, column))
                boundary |= row == 0 or column == 0 or row == height - 1 or column == width - 1
                for r, c in (
                    (row - 1, column),
                    (row + 1, column),
                    (row, column - 1),
                    (row, column + 1),
                ):
                    if 0 <= r < height and 0 <= c < width and background[r, c] and not seen[r, c]:
                        seen[r, c] = True
                        queue.append((r, c))
            if not boundary:
                enclosed.append(points)
    witness = np.zeros_like(background)
    if enclosed:
        points = max(enclosed, key=len)
        witness[tuple(np.asarray(points).T)] = True
    return witness


def receiver_templates() -> tuple[tuple[BrickPlacement, tuple[float, float, float]], ...]:
    templates = []
    for key in sorted(joint.STOCK):
        part = PART_BY_ID[key]
        angles = (
            (0, 90, 180, 270)
            if key in joint.SPECIALISED_STOCK
            else ((0,) if part.length_studs == part.width_studs else (0, 90))
        )
        for angle in angles:
            p = BrickPlacement(part, GridPosition(0, 0, 0), angle, "black")
            for receiver in mech.geometry(p).receivers:
                templates.append((p, receiver.coordinate))
    return tuple(templates)


def supported_extensions(
    state: mech.Assembly,
    missing: np.ndarray,
    scope: tuple,
    witness: np.ndarray,
    camera,
    work: mech.Work,
    limits: dict,
    counters: Counter,
    started: float,
) -> list[BrickPlacement]:
    """Align reviewed receivers with retained studs and verify each retained pair."""
    from app.conversion.iterative_reconstruction import measured_raster

    missing_points = np.argwhere(missing)
    if not len(missing_points):
        return []
    supports = []
    low, high = scope
    for owner, shape in state.shapes.items():
        for stud, _ in shape.studs:
            x, y, z = stud.coordinate
            if (
                low[0] - 4 <= x <= high[0] + 4
                and low[1] - 4 <= y <= high[1] + 4
                and low[2] <= z <= high[2]
            ):
                distance = int(np.min(np.abs(missing_points - (x, y, z - 2)).sum(axis=1)))
                supports.append((distance, owner, stud))
    supports.sort(key=lambda v: (v[0], v[1], v[2].coordinate))
    counters["available interfaces"] += len(supports)
    templates = receiver_templates()
    counters["potential alignments"] += len(supports) * len(templates)
    start_operations = counters["generation operations"]
    seen = set()
    retained = []
    for _, _owner, stud in supports:
        for template, receiver in templates:
            if counters["generation operations"] >= limits["generationOperations"]:
                counters["generation truncated"] += 1
                counters["unexamined alignments"] += len(supports) * len(templates) - (
                    counters["generation operations"] - start_operations
                )
                return [p for _, p in sorted(retained, key=lambda row: row[0])]
            if monotonic() - started > limits["seconds"]:
                counters["deadline truncated"] += 1
                return [p for _, p in sorted(retained, key=lambda row: row[0])]
            counters["generation operations"] += 1
            delta = np.asarray(stud.coordinate) - np.asarray(receiver)
            if not np.allclose(delta, np.round(delta), atol=1e-9, rtol=0):
                counters["noninteger anchors"] += 1
                continue
            x, y, z = (int(n) for n in np.round(delta))
            part = template.brick_type
            dx, dy = (
                (part.length_studs, part.width_studs)
                if template.orientation_degrees % 180 == 0
                else (part.width_studs, part.length_studs)
            )
            if (
                x < low[0]
                or y < low[1]
                or z < low[2]
                or x + dx > high[0]
                or y + dy > high[1]
                or z + part.height_plates > high[2]
            ):
                counters["outside scope"] += 1
                continue
            section = missing[x : x + dx, y : y + dy, z - 2 : z - 2 + part.height_plates]
            if section.size == 0 or not section.any():
                counters["no target opportunity"] += 1
                continue
            placement = BrickPlacement(
                part, GridPosition(x, y, z), template.orientation_degrees, "black"
            )
            if placement in seen:
                counters["duplicates"] += 1
                continue
            seen.add(placement)
            counters["generated poses"] += 1
            if counters["geometry builds"] >= limits["geometryBuilds"]:
                counters["geometry truncated"] += 1
                counters["unexamined alignments"] += len(supports) * len(templates) - (
                    counters["generation operations"] - start_operations
                )
                return [p for _, p in sorted(retained, key=lambda row: row[0])]
            try:
                shape = mech.geometry(placement)
                counters["geometry builds"] += 1
                counters["occupancy memberships"] += len(shape.coverage)
                if counters["occupancy memberships"] > limits["occupancyMemberships"]:
                    raise mech.WorkLimit("occupancy membership limit")
                mech.permissions(
                    placement,
                    shape,
                    state.allowed,
                    state.protected,
                    work,
                    historical=state.historical,
                )
                new_id = state.next_id
                edges = set()
                for neighbour in state.spatial.query(shape.bounds, work):
                    counters["pair checks"] += 1
                    if counters["pair checks"] > limits["pairChecks"]:
                        raise mech.WorkLimit("pair check limit")
                    edges.update(
                        mech.pair_edges(
                            neighbour,
                            new_id,
                            {neighbour: state.placements[neighbour], new_id: placement},
                            {neighbour: state.shapes[neighbour], new_id: shape},
                            work,
                        )
                    )
                if not any(b == new_id and a in state.grounded for a, b in edges):
                    counters["unsupported"] += 1
                    continue
                if witness.any() and np.any(
                    measured_raster(shape.triangles, camera, work).visible & witness
                ):
                    counters["opening projection"] += 1
                    continue
                covered = {(cx // 4, cy // 4, cz // 4 - 2) for cx, cy, cz in shape.coverage}
                gain = sum(
                    1
                    for a, b, c in covered
                    if 0 <= a < missing.shape[0]
                    and 0 <= b < missing.shape[1]
                    and 0 <= c < missing.shape[2]
                    and missing[a, b, c]
                )
                if not gain:
                    counters["no material gain"] += 1
                    continue
                counters["mechanically eligible"] += 1
                rank = (
                    -gain,
                    placement.position.z,
                    placement.position.x,
                    placement.position.y,
                    part.part_id,
                    placement.orientation_degrees,
                )
                retained.append((rank, placement))
                if len(retained) > limits["retainedCandidates"]:
                    retained.sort(key=lambda row: row[0])
                    retained.pop()
                    counters["retention discarded"] += 1
            except ValueError as exc:
                counters["rejected: " + str(exc)] += 1
            except mech.WorkLimit as exc:
                counters["work limit: " + str(exc)] += 1
                return [p for _, p in sorted(retained, key=lambda row: row[0])]
    retained.sort(key=lambda row: row[0])
    return [p for _, p in retained]
