"""One bounded, offline whole-owner retiling experiment on saved handle collisions."""

import hashlib
import json
from collections import Counter
from pathlib import Path
from time import monotonic

import numpy as np

from app.conversion import experimental_assembly as mech
from app.conversion import iterative_reconstruction as engine
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.v8_visuals import camera_for, rasterize
from app.conversion.v83_mechanics import envelope
from app.conversion.v83_surface import ORTHOGRAPHIC_VIEWS, View
from scripts.permission_first_m11c1c import permission_prefilter, templates
from scripts.recover_structure_m11c1 import BASE, FEATURE, ROOT, SEAL, record_pose
from scripts.replay_independent_baseline import load_baseline
from scripts.run_catalogue_milestone_5a import authentic_mesh
from scripts.run_catalogue_milestone_6ap2_pilot import evaluate, peak_working_set_bytes

OUT = ROOT / "artifacts/catalog-expansion/milestone-11c/m11c2"
PRIOR = ROOT / "artifacts/catalog-expansion/milestone-11c/m11c1c/result.json"
OPENING = ROOT / "artifacts/catalog-expansion/milestone-11c/m11c1b/opening-witness.npz"
FRAMES = (
    ROOT / "artifacts/catalog-expansion/milestone-11c/m11c1/treatment-01/feature-source-frames.npz"
)
FREEZE = ROOT / "artifacts/catalog-expansion/milestone-11c/m11c1/treatment-01/freeze.json"
SCOPE = ((0, 17, 43), (32, 31, 76))


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def decode(record: dict) -> BrickPlacement:
    return BrickPlacement(
        PART_BY_ID[record["partId"]],
        GridPosition(*record["position"]),
        record["rotation"],
        record["colour"],
    )


def inside_scope(placement: BrickPlacement) -> bool:
    return all(
        low <= section.start and section.stop <= high
        for section, low, high in zip(envelope(placement), SCOPE[0], SCOPE[1], strict=True)
    )


def discover(
    state: mech.Assembly,
    candidate: BrickPlacement,
    work: mech.Work,
    limits: dict,
    counter: Counter,
    template_by_key: dict,
    exception_owners: set[int],
) -> dict:
    row = {"candidate": record_pose(candidate), "eligible": False}
    if not inside_scope(candidate):
        row["reason"] = "candidate outside scope"
        return row
    template = template_by_key[(candidate.brick_type.part_id, candidate.orientation_degrees)]
    prefilter = permission_prefilter(
        state.allowed,
        candidate.position,
        template.permission_cells,
        counter,
        limits["permissionLookups"],
        Counter(),
    )
    if prefilter:
        row["reason"] = "permission prefilter: " + prefilter
        return row
    shape = mech.geometry(candidate)
    counter["geometries"] += 1
    counter["coverage memberships"] += len(shape.coverage)
    if (
        counter["geometries"] > limits["geometry"]
        or counter["coverage memberships"] > limits["coverageMemberships"]
    ):
        raise mech.WorkLimit("geometry or coverage limit")
    try:
        mech.permissions(
            candidate, shape, state.allowed, state.protected, work, historical=state.historical
        )
    except ValueError as exc:
        row["reason"] = "full permission: " + str(exc)
        return row
    new = state.next_id
    conflicts = {}
    edges = set()
    for owner in state.spatial.query(shape.bounds, work):
        counter["pair checks"] += 1
        if counter["pair checks"] > limits["pairChecks"]:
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
            conflicts[owner] = str(exc)
    envelope_owners = state.removed_by(candidate, work)
    removed = envelope_owners | set(conflicts)
    dependencies = sorted({b for a, b in state.edges if a in removed and b not in removed})
    row.update(
        conflicts=[
            {"owner": i, "reason": reason, "placement": record_pose(state.placements[i])}
            for i, reason in sorted(conflicts.items())
        ],
        envelopeOwners=sorted(envelope_owners),
        removedOwners=sorted(removed),
        retainedDependents=dependencies,
        potentialSupport=[a for a, b in sorted(edges) if b == new],
    )
    if not removed:
        row["reason"] = "no intersecting owners"
        return row
    if len(removed) > limits["ownersPerTransaction"]:
        row["reason"] = "owner limit"
        return row
    if any(
        state.placements[i].position.z == 0
        or state.placements[i].brick_type.shape != "rectangular"
        or not inside_scope(state.placements[i])
        for i in removed
    ):
        row["reason"] = "owner foundation, stock, or scope"
        return row
    protected = sorted(removed & exception_owners)
    if protected:
        row["protectedOwners"] = protected
        row["reason"] = "owner carries inherited cavity exception"
        return row
    row["eligible"] = True
    return row


def coarse(shape: mech.Geometry, dims: tuple[int, int, int]) -> set[tuple[int, int, int]]:
    nx, ny, nz = dims
    return {
        (x // 4, y // 4, z // 4 - 2)
        for x, y, z in shape.coverage
        if 0 <= x // 4 < nx and 0 <= y // 4 < ny and 0 <= z // 4 - 2 < nz
    }


def main() -> None:
    protocol = json.loads((OUT / "protocol.json").read_text())
    limits = protocol["limits"]
    if any(
        digest(path) != protocol[key]
        for path, key in (
            (PRIOR, "priorResultSha256"),
            (FEATURE, "featureSha256"),
            (OPENING, "witnessSha256"),
            (FRAMES, "framesSha256"),
        )
    ):
        raise ValueError("frozen input hash mismatch")
    result_path = OUT / "result.json"
    if result_path.exists():
        raise FileExistsError("saved treatment exists")
    summary, state, _, whole = load_baseline(
        json.loads(SEAL.read_text(encoding="utf-8-sig")), "BoomBox"
    )
    with (
        np.load(FEATURE, allow_pickle=False) as f,
        np.load(BASE / "masks.npz", allow_pickle=False) as m,
    ):
        feature = f["feature"].copy()
        occupied = f["occupied"].copy()
        target = m["target"].copy()
    with np.load(OPENING, allow_pickle=False) as w:
        witness = w["front"]
    original_missing = feature & target & ~occupied
    # Verify that this baseline has no coarse-cell owner overlap before using local count updates.
    counts = np.zeros(target.shape, dtype=np.uint8)
    for shape in state.shapes.values():
        for cell in coarse(shape, target.shape):
            counts[cell] += 1
    if not np.array_equal(counts > 0, occupied):
        raise ValueError("baseline occupancy mismatch")
    frozen = json.loads(FREEZE.read_text())
    bounds = np.asarray(frozen["cameras"]["front"]["clipMm"])
    with np.load(BASE / "source-geometry.npz", allow_pickle=False) as a:
        source = a["vertices"][a["faces"]] + (0, 0, 6.4)
    local = {}
    with np.load(FRAMES, allow_pickle=False) as saved:
        for name, axes in ORTHOGRAPHIC_VIEWS.items():
            camera = camera_for(bounds, axes, 160, clip=True)
            frame = rasterize(source, camera)
            if not np.array_equal(
                frame.depth, saved[name + "-depth"], equal_nan=True
            ) or not np.array_equal(frame.visible, saved[name + "-visible"]):
                raise ValueError("local source frame mismatch")
            local["region-handle-" + name] = View(camera, frame, frame)
    baseline_parts = tuple(state.placements.values())
    baseline_authored = authentic_mesh(baseline_parts)
    baseline_frame = rasterize(baseline_authored, local["region-handle-front"].camera)
    clear = witness & ~baseline_frame.visible
    # Selection rules and inputs are sealed before any transaction proposal.
    samples = json.loads(PRIOR.read_text())["conflictSamples"]
    unique = {
        json.dumps(row["candidate"], sort_keys=True): decode(row["candidate"]) for row in samples
    }
    if len(unique) > limits["opportunities"]:
        raise mech.WorkLimit("opportunity limit")
    work = mech.Work()
    counter = Counter()
    exception_owners = {i for i, _, _ in state.historical.exceptions}
    template_by_key = {(t.part_id, t.angle): t for t in templates()}
    search_start = monotonic()
    opportunities = []
    stop = None
    try:
        for candidate in unique.values():
            if monotonic() - search_start > limits["searchSeconds"]:
                raise mech.WorkLimit("discovery deadline")
            row = discover(
                state, candidate, work, limits, counter, template_by_key, exception_owners
            )
            if row["eligible"]:
                row["potentialFeatureGain"] = sum(
                    1
                    for cell in coarse(mech.geometry(candidate), target.shape)
                    if original_missing[cell]
                )
            opportunities.append(row)
    except mech.WorkLimit as exc:
        stop = str(exc)
    opportunities.sort(
        key=lambda r: (
            -r.get("potentialFeatureGain", 0),
            len(r.get("removedOwners", [])),
            json.dumps(r["candidate"], sort_keys=True),
        )
    )
    (OUT / "opportunities.json").write_text(json.dumps(opportunities, indent=2), encoding="utf-8")
    proposals = []
    best = None
    best_rank = (0, 0)
    attempts = 0
    try:
        for row in opportunities:
            if stop or not row["eligible"]:
                continue
            if attempts >= limits["proposals"]:
                stop = "proposal limit"
                break
            if monotonic() - search_start > limits["searchSeconds"]:
                raise mech.WorkLimit("search deadline")
            attempts += 1
            candidate = decode(row["candidate"])
            removed = set(row["removedOwners"])
            added = engine.repack(state, candidate, removed, "black")
            entry = {"candidate": row["candidate"], "removedOwners": sorted(removed)}
            if added is None or len(added) > limits["piecesPerTransaction"]:
                entry["reason"] = "replacement piece limit"
                proposals.append(entry)
                continue
            if any(not inside_scope(piece) for piece in added):
                entry["reason"] = "replacement outside scope"
                proposals.append(entry)
                continue
            entry["added"] = [record_pose(p) for p in added]
            try:
                prospective = state.propose(
                    removed, added, limits["partCap"], work, independent=False
                )
            except ValueError as exc:
                entry["reason"] = str(exc)
                proposals.append(entry)
                continue
            after = counts.copy()
            for i in removed:
                for cell in coarse(state.shapes[i], target.shape):
                    after[cell] -= 1
            for i in range(state.next_id, prospective.next_id):
                for cell in coarse(prospective.shapes[i], target.shape):
                    after[cell] += 1
            recovered = int((original_missing & (after > 0)).sum())
            lost = int((target & ~feature & (counts > 0) & (after == 0)).sum())
            loss_feature = int((target & feature & (counts > 0) & (after == 0)).sum())
            net = recovered - loss_feature
            entry.update(
                mechanicallyValid=True,
                recoveredFeatureCells=recovered,
                lostFeatureCells=loss_feature,
                netFeatureCells=net,
                lostOutsideTargetCells=lost,
            )
            if net > 0 and lost == 0 and (net, -len(added)) > best_rank:
                best = (prospective, removed, added, entry)
                best_rank = (net, -len(added))
            proposals.append(entry)
    except mech.WorkLimit as exc:
        stop = str(exc)
    record = {
        "status": "no selected incumbent",
        "stop": stop or "recorded opportunities exhausted",
        "baseline": summary,
        "opportunityCount": len(opportunities),
        "eligibleCount": sum(r["eligible"] for r in opportunities),
        "attempts": attempts,
        "proposals": proposals,
        "counters": dict(counter),
        "work": dict(work.counts),
        "searchSeconds": monotonic() - search_start,
        "peakWorkingSetBytes": peak_working_set_bytes(),
        "baselineFeatureMissing": int(original_missing.sum()),
    }
    if best:
        final, removed, added, chosen = best
        try:
            audit_start = monotonic()
            final.audit(limits["partCap"], mech.Work())
            if len(final.groups) != 1 or any(
                final.placements.get(i) != p
                for i, p in state.placements.items()
                if i not in removed
            ):
                raise ValueError("retained owners changed or disconnected")
            parts = tuple(final.placements.values())
            rendered = rasterize(authentic_mesh(parts), local["region-handle-front"].camera)
            new_intrusions = int((rendered.visible & clear).sum())
            record.update(
                status="audited incumbent" if new_intrusions == 0 else "opening witness failure",
                audit="passed",
                auditSeconds=monotonic() - audit_start,
                chosen=chosen,
                removed=[
                    {"owner": i, "placement": record_pose(state.placements[i])}
                    for i in sorted(removed)
                ],
                added=[record_pose(p) for p in added],
                components=len(final.groups),
                totalParts=len(parts),
                opening={
                    "baselineOccluded": int((baseline_frame.visible & witness).sum()),
                    "finalOccluded": int((rendered.visible & witness).sum()),
                    "newlyOccluded": new_intrusions,
                    "becameClear": int(
                        (baseline_frame.visible & witness & ~rendered.visible).sum()
                    ),
                },
            )
            record["metrics"] = evaluate(parts, (local, whole[3]))
        except (ValueError, mech.WorkLimit) as exc:
            record.update(
                status="audit or evaluation failure", reason=f"{type(exc).__name__}: {exc}"
            )
    encoded = json.dumps(record, indent=2, default=str).encode()
    if len(encoded) > limits["outputBytes"]:
        encoded = json.dumps({"status": "incomplete", "reason": "output limit"}).encode()
    result_path.write_bytes(encoded)
    print(
        json.dumps(
            {k: v for k, v in record.items() if k not in ("baseline", "metrics", "proposals")},
            indent=2,
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
