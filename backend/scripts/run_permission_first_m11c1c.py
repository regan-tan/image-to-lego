"""Execute the frozen permission-first Boom Box experiment once."""

import hashlib
import json
from pathlib import Path
from time import monotonic

import numpy as np

from app.conversion import experimental_assembly as mech
from app.conversion.v8_visuals import camera_for, rasterize
from app.conversion.v83_surface import ORTHOGRAPHIC_VIEWS, View
from scripts.permission_first_m11c1c import scan, validate_candidates
from scripts.recover_structure_m11c1 import BASE, FEATURE, ROOT, SEAL, audit_additions, record_pose
from scripts.replay_independent_baseline import load_baseline
from scripts.run_catalogue_milestone_5a import authentic_mesh
from scripts.run_catalogue_milestone_6ap2_pilot import evaluate, peak_working_set_bytes

OUT = ROOT / "artifacts/catalog-expansion/milestone-11c/m11c1c"
PRIOR = ROOT / "artifacts/catalog-expansion/milestone-11c/m11c1/treatment-01"
OPENING = ROOT / "artifacts/catalog-expansion/milestone-11c/m11c1b/opening-witness.npz"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    protocol = json.loads((OUT / "protocol.json").read_text())
    limits = protocol["limits"]
    if (
        digest(FEATURE) != protocol["featureSha256"]
        or digest(PRIOR / "feature-source-frames.npz") != protocol["priorLocalFramesSha256"]
        or digest(OPENING) != protocol["openingSha256"]
    ):
        raise ValueError("frozen input mismatch")
    if (OUT / "result.json").exists():
        raise FileExistsError("saved treatment exists")
    start = monotonic()
    summary, baseline, _, whole = load_baseline(
        json.loads(SEAL.read_text(encoding="utf-8-sig")), "BoomBox"
    )
    with (
        np.load(FEATURE, allow_pickle=False) as f,
        np.load(BASE / "masks.npz", allow_pickle=False) as m,
    ):
        target = m["target"].copy()
        missing = f["feature"] & target & m["permission"] & ~f["occupied"]
    with np.load(OPENING, allow_pickle=False) as a:
        witness = a["front"]
    old = json.loads((PRIOR / "freeze.json").read_text())
    bounds = np.asarray(old["cameras"]["front"]["clipMm"])
    with np.load(BASE / "source-geometry.npz", allow_pickle=False) as d:
        source = d["vertices"][d["faces"]] + (0, 0, 6.4)
    frames = {}
    with np.load(PRIOR / "feature-source-frames.npz", allow_pickle=False) as saved:
        for name, axes in ORTHOGRAPHIC_VIEWS.items():
            camera = camera_for(bounds, axes, 160, clip=True)
            frame = rasterize(source, camera)
            if not np.array_equal(
                frame.depth, saved[name + "-depth"], equal_nan=True
            ) or not np.array_equal(frame.visible, saved[name + "-visible"]):
                raise ValueError("frozen source frame mismatch")
            frames["region-handle-" + name] = View(camera, frame, frame)
    baseline_render = rasterize(
        authentic_mesh(tuple(baseline.placements.values())), frames["region-handle-front"].camera
    )
    baseline_occluded = baseline_render.visible & witness
    clear_witness = witness & ~baseline_occluded
    preflight = {
        "baseline": summary,
        "missingCells": int(missing.sum()),
        "witnessPixels": int(witness.sum()),
        "baselineWitnessOccluded": int(baseline_occluded.sum()),
        "baselineWitnessClear": int(clear_witness.sum()),
        "replaySeconds": monotonic() - start,
    }
    (OUT / "preflight.json").write_text(json.dumps(preflight, indent=2), encoding="utf-8")
    search_start = monotonic()
    record = {"status": "incomplete", "baseline": preflight}
    try:
        screening = scan(
            baseline, missing, tuple(protocol["scopeGridLifted"]), limits, search_start, target
        )
        counts = screening["counts"]
        record["screening"] = {
            "counts": dict(counts),
            "termination": screening["truncated"],
            "topForbiddenCells": [
                {"cell": list(cell), "hits": n}
                for cell, n in screening["forbidden"].most_common(40)
            ],
        }
        record["screeningSeconds"] = monotonic() - search_start
        checked = validate_candidates(
            baseline,
            screening["candidates"],
            missing,
            clear_witness,
            frames["region-handle-front"].camera,
            limits,
            search_start,
            counts,
        )
        candidates = checked["eligible"]
        record.update(
            screening={
                "counts": dict(counts),
                "termination": screening["truncated"],
                "topForbiddenCells": [
                    {"cell": list(cell), "hits": n}
                    for cell, n in screening["forbidden"].most_common(40)
                ],
            },
            mechanicalStop=checked["stop"],
            conflictSamples=checked["conflicts"],
            validationWork=checked["work"],
        )
        state = baseline
        selected = []
        attempts = 0
        work = mech.Work()
        for candidate in candidates:
            if (
                len(selected) >= limits["newPiecesPerPath"]
                or attempts >= limits["arrangements"]
                or monotonic() - search_start >= limits["seconds"]
            ):
                break
            attempts += 1
            try:
                proposal = state.propose(
                    set(), (candidate,), limits["partCap"], work, independent=False
                )
            except ValueError:
                counts["coordinated proposal rejected"] += 1
                continue
            except mech.WorkLimit as exc:
                record["proposalStop"] = str(exc)
                break
            state = proposal
            selected.append(candidate)
        record.update(
            searchSeconds=monotonic() - search_start,
            proposals=attempts,
            selected=[record_pose(p) for p in selected],
            peakWorkingSetBytes=peak_working_set_bytes(),
            openingWitnessPixels=int(witness.sum()),
        )
        if selected:
            audit_start = monotonic()
            audit_additions(baseline, state, limits["partCap"])
            parts = tuple(state.placements.values())
            final_render = rasterize(authentic_mesh(parts), frames["region-handle-front"].camera)
            newly = int((final_render.visible & clear_witness).sum())
            record.update(
                audit="passed",
                auditSeconds=monotonic() - audit_start,
                components=len(state.groups),
                totalParts=len(parts),
                retainedUnchanged=True,
                foundationUnchanged=True,
                historicalExceptionsUnchanged=(state.historical == baseline.historical),
                supportEdges=[
                    {
                        "lower": record_pose(state.placements[a]),
                        "upper": record_pose(state.placements[b]),
                    }
                    for a, b in sorted(state.edges)
                    if a >= baseline.next_id or b >= baseline.next_id
                ],
                witness={
                    "baselineOccluded": int(baseline_occluded.sum()),
                    "finalOccluded": int((final_render.visible & witness).sum()),
                    "newlyOccluded": newly,
                    "becameClear": int((baseline_occluded & ~final_render.visible).sum()),
                },
            )
            evaluation_start = monotonic()
            record["metrics"] = evaluate(parts, (frames, whole[3]))
            record["evaluationSeconds"] = monotonic() - evaluation_start
            cells = set()
            for p in selected:
                cells.update((x // 4, y // 4, z // 4 - 2) for x, y, z in mech.geometry(p).coverage)
            recovered = sum(
                1
                for x, y, z in cells
                if 0 <= x < missing.shape[0]
                and 0 <= y < missing.shape[1]
                and 0 <= z < missing.shape[2]
                and missing[x, y, z]
            )
            record.update(
                featureRecoveredCells=recovered,
                featureMissingAfter=int(missing.sum()) - recovered,
                status="audited incumbent" if newly == 0 else "invalid opening witness",
            )
        else:
            record["reason"] = "No mechanically eligible extension among prepared candidates."
    except (ValueError, mech.WorkLimit) as exc:
        record["reason"] = f"{type(exc).__name__}: {exc}"
    record["peakWorkingSetBytes"] = peak_working_set_bytes()
    data = json.dumps(record, indent=2, default=str).encode()
    if len(data) > limits["outputBytes"]:
        data = json.dumps({"status": "incomplete", "reason": "output limit"}).encode()
    (OUT / "result.json").write_bytes(data)
    print(
        json.dumps(
            {
                k: v
                for k, v in record.items()
                if k not in ("baseline", "metrics", "conflictSamples", "supportEdges")
            },
            indent=2,
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
