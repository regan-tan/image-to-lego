"""Run the frozen M11C.1B support-first Boom Box experiment once."""

import hashlib
import json
from collections import Counter
from pathlib import Path
from time import monotonic

import numpy as np

from app.conversion import experimental_assembly as mech
from app.conversion.v8_visuals import camera_for, rasterize
from app.conversion.v83_surface import ORTHOGRAPHIC_VIEWS, View
from scripts.recover_structure_m11c1 import (
    BASE,
    FEATURE,
    ROOT,
    SEAL,
    audit_additions,
    record_pose,
    supported_extensions,
)
from scripts.replay_independent_baseline import load_baseline
from scripts.run_catalogue_milestone_6ap2_pilot import evaluate, peak_working_set_bytes

OUT = ROOT / "artifacts/catalog-expansion/milestone-11c/m11c1b"
PRIOR = ROOT / "artifacts/catalog-expansion/milestone-11c/m11c1/treatment-01"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    protocol = json.loads((OUT / "protocol.json").read_text())
    limits = protocol["limits"]
    if (
        sha(FEATURE) != protocol["priorFeatureSha256"]
        or sha(PRIOR / "feature-source-frames.npz") != protocol["priorFramesSha256"]
        or sha(OUT / "opening-witness.npz") != protocol["openingWitnessSha256"]
    ):
        raise ValueError("frozen input hash mismatch")
    result_path = OUT / "result.json"
    if result_path.exists():
        raise FileExistsError("treatment result exists; do not overwrite")
    started = monotonic()
    summary, baseline, _, whole = load_baseline(
        json.loads(SEAL.read_text(encoding="utf-8-sig")), "BoomBox"
    )
    with (
        np.load(FEATURE, allow_pickle=False) as feature_data,
        np.load(BASE / "masks.npz", allow_pickle=False) as masks,
    ):
        missing = (
            feature_data["feature"]
            & masks["target"]
            & masks["permission"]
            & ~feature_data["occupied"]
        )
    with np.load(OUT / "opening-witness.npz", allow_pickle=False) as saved:
        witness = saved["front"]
    frozen = json.loads((PRIOR / "freeze.json").read_text())
    bounds = np.asarray(frozen["cameras"]["front"]["clipMm"])
    with np.load(BASE / "source-geometry.npz", allow_pickle=False) as data:
        source = data["vertices"][data["faces"]] + (0, 0, 6.4)
    frames = {}
    with np.load(PRIOR / "feature-source-frames.npz", allow_pickle=False) as saved:
        for name, axes in ORTHOGRAPHIC_VIEWS.items():
            camera = camera_for(bounds, axes, 160, clip=True)
            frame = rasterize(source, camera)
            if not np.array_equal(
                frame.depth, saved[name + "-depth"], equal_nan=True
            ) or not np.array_equal(frame.visible, saved[name + "-visible"]):
                raise ValueError("frozen local frame mismatch")
            frames["region-handle-" + name] = View(camera, frame, frame)
    camera = frames["region-handle-front"].camera
    frozen_evidence = {
        "baseline": summary,
        "openingWitnessPixels": int(witness.sum()),
        "scope": protocol["scopeGridLifted"],
        "limits": limits,
        "featureTargetMissing": int(missing.sum()),
        "inputReplaySeconds": monotonic() - started,
    }
    (OUT / "preflight.json").write_text(json.dumps(frozen_evidence, indent=2), encoding="utf-8")
    counters = Counter()
    work = mech.Work()
    state = baseline
    added = []
    attempts = 0
    search_start = monotonic()
    stop = "path limit"
    try:
        while len(added) < limits["newPiecesPerPath"] and attempts < limits["arrangements"]:
            candidates = supported_extensions(
                state,
                missing,
                tuple(protocol["scopeGridLifted"]),
                witness,
                camera,
                work,
                limits,
                counters,
                search_start,
            )
            if not candidates:
                stop = "no eligible extension in examined prefix"
                break
            accepted = False
            for candidate in candidates:
                if (
                    attempts >= limits["arrangements"]
                    or monotonic() - search_start >= limits["seconds"]
                ):
                    stop = "arrangement or time limit"
                    break
                attempts += 1
                try:
                    proposed = state.propose(
                        set(), (candidate,), limits["partCap"], work, independent=False
                    )
                except ValueError as exc:
                    counters["proposal rejected: " + str(exc)] += 1
                    continue
                shape = mech.geometry(candidate)
                for x, y, z in shape.coverage:
                    x, y, z = x // 4, y // 4, z // 4 - 2
                    if (
                        0 <= x < missing.shape[0]
                        and 0 <= y < missing.shape[1]
                        and 0 <= z < missing.shape[2]
                    ):
                        missing[x, y, z] = False
                state = proposed
                added.append(candidate)
                accepted = True
                break
            if not accepted:
                break
            if any(
                k in counters
                for k in ("generation truncated", "geometry truncated", "deadline truncated")
            ) or any(k.startswith("work limit:") for k in counters):
                stop = "search truncated after valid incumbent"
                break
    except mech.WorkLimit as exc:
        stop = "work limit: " + str(exc)
    elapsed = monotonic() - search_start
    record = {
        "status": "incomplete",
        "stop": stop,
        "searchSeconds": elapsed,
        "attempts": attempts,
        "selected": [record_pose(p) for p in added],
        "counters": dict(counters),
        "work": dict(work.counts),
        "openingWitnessPixels": int(witness.sum()),
        "peakWorkingSetBytes": peak_working_set_bytes(),
        "baseline": summary,
        "featureMissingBefore": frozen_evidence["featureTargetMissing"],
        "featureMissingAfter": int(missing.sum()),
    }
    if added:
        try:
            audit_start = monotonic()
            audit_additions(baseline, state, limits["partCap"])
            record.update(
                status="audited incumbent",
                audit="passed",
                auditSeconds=monotonic() - audit_start,
                connectedComponents=len(state.groups),
                totalParts=len(state.placements),
                retainedUnchanged=True,
                foundationUnchanged=True,
                historicalExceptionsUnchanged=(state.historical == baseline.historical),
            )
            record["supportEdges"] = [
                {
                    "lower": record_pose(state.placements[a]),
                    "upper": record_pose(state.placements[b]),
                }
                for a, b in sorted(state.edges)
                if a >= baseline.next_id or b >= baseline.next_id
            ]
            evaluate_start = monotonic()
            record["metrics"] = evaluate(tuple(state.placements.values()), (frames, whole[3]))
            record["evaluationSeconds"] = monotonic() - evaluate_start
        except (ValueError, mech.WorkLimit) as exc:
            record.update(
                status="audit or evaluation failed", reason=f"{type(exc).__name__}: {exc}"
            )
    else:
        record["reason"] = "No candidate was accepted; no S1 assembly is claimed."
    encoded = json.dumps(record, indent=2, default=str).encode()
    if len(encoded) > limits["outputBytes"]:
        result_path.write_text(
            json.dumps({"status": "incomplete", "reason": "output size limit"}), encoding="utf-8"
        )
    else:
        result_path.write_bytes(encoded)
    print(
        json.dumps(
            {k: v for k, v in record.items() if k not in ("baseline", "metrics", "supportEdges")},
            indent=2,
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
