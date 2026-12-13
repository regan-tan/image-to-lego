"""One whole-fixture region, existing B1 engine; offline and explicitly invoked."""

import argparse
import hashlib
import json
from dataclasses import asdict
from pathlib import Path
from time import monotonic

import numpy as np

from app.conversion import experimental_assembly as mechanical
from app.conversion import iterative_reconstruction as engine
from app.conversion import joint_reconstruction as joint
from app.conversion import specialised_reconstruction as special
from app.conversion.v8_visuals import camera_for, rasterize
from app.conversion.v83_refinement import _loss
from app.conversion.v83_surface import ORTHOGRAPHIC_VIEWS, View
from scripts.run_catalogue_milestone_5a import authentic_mesh
from scripts.run_catalogue_milestone_6ap2_pilot import peak_working_set_bytes
from scripts.run_joint_reconstruction_m11b1c import decode

ROOT = Path(__file__).resolve().parents[2]
C = ROOT / "artifacts/catalog-expansion/milestone-11b/m11b1c/retry"
B = ROOT / "artifacts/catalog-expansion/milestone-11b/m11b1b"
REGION = (((2, 1, 2), True),)
DOMAIN = (4, 2, 4)
CAP = 8
IDS = frozenset(("54200", "3039", "3298", "93606", "24299", "24307"))
MAX_TRIANGLES = 100_000
MAX_FRAMES = 5
MAX_PIXELS = 160 * 160 * MAX_FRAMES
MAX_OUTPUT_BYTES = 4_000_000
EVALUATION_SECONDS = 60.0


def sha(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def region() -> tuple[tuple[tuple[int, int, int], bool], ...]:
    return REGION


def audit_final(baseline, final):
    if not final or final[0] != baseline[0] or len(final) > CAP:
        raise ValueError("foundation or part cap violated")
    checked = mechanical.Assembly.build(
        final, np.ones(DOMAIN, bool), frozenset(), CAP, mechanical.Work()
    )
    checked.audit(CAP, mechanical.Work())
    if len(checked.groups) != 1:
        raise ValueError("final assembly disconnected")
    return checked


def evaluate(parts, frames):
    started = monotonic()
    if len(parts) > CAP or len(frames) > MAX_FRAMES:
        raise mechanical.WorkLimit("evaluation parts or frame limit")
    models = {
        "nominal": np.concatenate([special.placement_triangles(p) for p in parts]),
        "authored": authentic_mesh(parts),
    }
    if any(len(mesh) > MAX_TRIANGLES for mesh in models.values()):
        raise mechanical.WorkLimit("evaluation triangle limit")
    views = {}
    for name, view in frames.items():
        views[name] = {}
        for kind, mesh in models.items():
            if monotonic() - started > EVALUATION_SECONDS:
                raise mechanical.WorkLimit("evaluation deadline")
            frame = rasterize(mesh, view.camera)
            union = view.source.visible | frame.visible
            loss = _loss(view.source.depth[union], frame.depth[union])
            views[name][kind] = {
                "sum": float(loss.sum()),
                "rays": int(union.sum()),
                "depth": float(loss.sum() / max(1, union.sum())),
                "missing": int((view.source.visible & ~frame.visible).sum()),
                "excess": int((frame.visible & ~view.source.visible).sum()),
                "iou": float((view.source.visible & frame.visible).sum() / max(1, union.sum())),
            }
    pooled = {
        kind: sum(v[kind]["sum"] for v in views.values())
        / max(1, sum(v[kind]["rays"] for v in views.values()))
        for kind in models
    }
    return {"pooled": pooled, "views": views, "seconds": monotonic() - started}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-name", default="run")
    name = parser.parse_args().run_name
    if not name or not all(c.isalnum() or c in "-_" for c in name):
        raise ValueError("invalid run name")
    output = ROOT / "artifacts/catalog-expansion/milestone-11b/m11b1d" / name
    output.mkdir(parents=True, exist_ok=False)
    frozen = json.loads((C / "freeze.json").read_text())
    source_bytes = (C / "source-frames.npz").read_bytes()
    old_bytes = (B / "results.json").read_bytes()
    protocol_bytes = (B / "protocol.json").read_bytes()
    if (
        sha(source_bytes) != frozen["sourceFramesSha256"]
        or sha(old_bytes) != frozen["originalResultsSha256"]
        or sha(protocol_bytes) != frozen["protocolSha256"]
    ):
        raise ValueError("saved evidence hash mismatch")
    rows = json.loads(old_bytes)
    protocol = json.loads(protocol_bytes)
    baselines = {r["fixture"]: r for r in rows if r["arm"] == "J0"}
    for name, row in baselines.items():
        if (
            sha(json.dumps(row["placements"], sort_keys=True).encode())
            != frozen["poseHashes"][f"{name}-J0"]
        ):
            raise ValueError("baseline pose hash mismatch")
    manifest = {
        "region": REGION,
        "boundsMm": [[0, 0, 0], [32, 16, 12.8]],
        "regionRule": "one centre seed; missing=True; whole fixture frames",
        "baselineHashes": {name: frozen["poseHashes"][f"{name}-J0"] for name in baselines},
        "sourceArchiveSha256": frozen["sourceFramesSha256"],
        "stock": sorted(IDS),
        "cap": CAP,
        "colour": "black",
        "candidateExperiment": asdict(engine.CandidateExperiment()),
        "candidateLimits": asdict(special.DEFAULT_LIMITS),
        "budgets": asdict(mechanical.Budgets()),
        "evaluation": {
            "maxTriangles": MAX_TRIANGLES,
            "maxFrames": MAX_FRAMES,
            "maxPixels": MAX_PIXELS,
            "seconds": EVALUATION_SECONDS,
            "outputBytes": MAX_OUTPUT_BYTES,
        },
    }
    (output / "freeze.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    records = []
    with np.load(C / "source-frames.npz", allow_pickle=False) as archive:
        for name in ("incline", "curve", "diagonal", "flat"):
            started = monotonic()
            record = {"fixture": name, "status": "incomplete"}
            try:
                source = archive[name + "-mesh"]
                if (
                    len(source) > MAX_TRIANGLES
                    or sha(source.tobytes()) != frozen["sourceMeshHashes"][name]
                ):
                    raise mechanical.WorkLimit("source mesh hash or size")
                baseline = decode(baselines[name])
                allowed = np.ones(DOMAIN, bool)
                initial = mechanical.Assembly.build(
                    baseline, allowed, frozenset(), CAP, mechanical.Work()
                )
                initial.audit(CAP, mechanical.Work())
                if len(initial.groups) != 1:
                    raise ValueError("baseline disconnected")
                frames = {}
                for view_name, axes in ORTHOGRAPHIC_VIEWS.items():
                    camera = camera_for(np.asarray(((0, 0, 0), (32, 16, 12.8))), axes, 160)
                    source_frame = rasterize(source, camera)
                    if not np.array_equal(
                        source_frame.depth, archive[f"{name}-{view_name}-depth"], equal_nan=True
                    ) or not np.array_equal(
                        source_frame.visible, archive[f"{name}-{view_name}-visible"]
                    ):
                        raise ValueError("saved source frame mismatch")
                    frames[view_name] = View(camera, source_frame, source_frame)
                if (
                    len(frames) > MAX_FRAMES
                    or sum(v.source.depth.size for v in frames.values()) > MAX_PIXELS
                ):
                    raise mechanical.WorkLimit("frame or pixel limit")
                result = engine.reconstruct(
                    baseline,
                    allowed,
                    region(),
                    (frames,),
                    CAP,
                    admission=special.Admission(IDS),
                    protected=frozenset(),
                    colour="black",
                    candidate_experiment=engine.CandidateExperiment(),
                )
                record.update(
                    stop=result.stop,
                    work=dict(result.work),
                    timings=result.timings,
                    transactions=result.transactions,
                    candidateCount=len(result.candidates),
                    placements=[engine.pose_record(p) for p in result.placements],
                )
                if result.state is None:
                    raise mechanical.WorkLimit("B1 returned no audited state: " + result.stop)
                final = result.placements
                checked = audit_final(baseline, final)
                body = frozenset().union(
                    *(joint.occupancy(p, mechanical.geometry(p)) for p in final)
                )
                target = frozenset(map(tuple, protocol["targets"][name]))
                record.update(
                    status="complete",
                    audit="passed",
                    components=len(checked.groups),
                    primary=len(body ^ target),
                    evaluation=evaluate(final, frames),
                    partCount=len(final),
                    specialised=[
                        engine.pose_record(p) for p in final if p.brick_type.part_id in IDS
                    ],
                )
            except (ValueError, mechanical.WorkLimit, OSError) as exc:
                record["reason"] = f"{type(exc).__name__}: {exc}"
            record["totalSeconds"] = monotonic() - started
            record["peakWorkingSetBytes"] = peak_working_set_bytes()
            records.append(record)
            encoded = json.dumps(records, indent=2, default=str).encode()
            if len(encoded) > MAX_OUTPUT_BYTES:
                raise mechanical.WorkLimit("output allocation limit")
            (output / "results.json").write_bytes(encoded)
            print(
                name,
                record["status"],
                record.get("stop"),
                record.get("reason"),
                record.get("primary"),
                flush=True,
            )


if __name__ == "__main__":
    main()
