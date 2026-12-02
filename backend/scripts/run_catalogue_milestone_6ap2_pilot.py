"""Offline M6A.P2 frozen-model pilot; writes only to a fresh directory."""

import argparse
import hashlib
import json
import os
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from time import monotonic

import numpy as np

from app.conversion import iterative_reconstruction as engine
from app.conversion import specialised_reconstruction as special
from app.conversion.experimental_assembly import Assembly, Budgets, HistoricalProtection, Work
from app.conversion.v8_visuals import Camera, Frame, rasterize
from app.conversion.v83_refinement import _loss
from app.conversion.v83_surface import View
from app.conversion.v85_foundation import FOUNDATION_HEIGHT, lift
from scripts.run_catalogue_milestone_5a import authentic_mesh
from scripts.run_catalogue_milestone_6ap2_baseline import (
    EXPECTED,
    ROOT,
    audit_model,
    decode,
    registry_from_diagnostic,
    verified_hash,
)

BASE = ROOT / "artifacts/catalog-expansion/milestone-6ap2"
MANIFEST_SHA256 = {
    "duck": "8372b0ccbedf5af2fa9ac08ac7826bcf65615c8f6943089b8d8017ef012b1414",
    "mansion": "3ab960fefca21699313cc3d02ed13381cda735bcada4586474178892807a94f8",
}
FROZEN_COLOUR_POLICY = "black; retained original colours unchanged"


def peak_working_set_bytes():
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes

    class ProcessMemoryCounters(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("PageFaultCount", wintypes.DWORD),
            *[
                (name, ctypes.c_size_t)
                for name in (
                    "PeakWorkingSetSize",
                    "WorkingSetSize",
                    "QuotaPeakPagedPoolUsage",
                    "QuotaPagedPoolUsage",
                    "QuotaPeakNonPagedPoolUsage",
                    "QuotaNonPagedPoolUsage",
                    "PagefileUsage",
                    "PeakPagefileUsage",
                )
            ],
        ]

    counters = ProcessMemoryCounters()
    counters.cb = ctypes.sizeof(counters)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
    if not psapi.GetProcessMemoryInfo(
        kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb
    ):
        raise ctypes.WinError(ctypes.get_last_error())
    return int(counters.PeakWorkingSetSize)


def inputs(name, freeze, diagnostics):
    qualified = audit_model(name, freeze, diagnostics)
    if not qualified["qualified"]:
        raise ValueError(f"baseline qualification failed: {qualified}")
    previous = json.loads((BASE / "baseline-run-02/results.json").read_text())[name]
    folder = BASE / f"baseline-run-02/{name}-frames"
    manifest_path = folder / "manifest.json"
    verified_hash(manifest_path, MANIFEST_SHA256[name])
    manifest = json.loads(manifest_path.read_text())
    expected = {
        "model": name,
        "sourceSha256": freeze["pins"][name]["sourceSha256"],
        "poseSha256": freeze["pins"][name]["posesSha256"],
        "maskSha256": freeze["framesAndMasks"][name]["maskSha256"],
        "budgets": freeze["budgets"],
        "candidateLimits": freeze["candidateLimits"],
        "candidateColour": freeze["candidateColour"],
        "partCap": freeze["cap"],
        "arms": freeze["arms"],
    }
    if not previous["qualified"] or any(manifest[k] != v for k, v in expected.items()):
        raise ValueError("baseline manifest mismatch")
    if any(asdict(Budgets())[k] != v for k, v in freeze["budgets"].items()):
        raise ValueError("budget mismatch")
    if asdict(special.DEFAULT_LIMITS) != freeze["candidateLimits"]:
        raise ValueError("candidate limit mismatch")
    source = ROOT / "artifacts/v8/multi-source-v818" / name
    stock = json.loads((source / "frozen-stock.json").read_text())
    subject = tuple(decode(p) for p in stock["subject"])
    parts = tuple(lift(p, FOUNDATION_HEIGHT) for p in subject) + tuple(
        decode(p) for p in stock["foundation"]
    )
    with np.load(source / "frozen-masks.npz", allow_pickle=False) as masks:
        cavity, permission, foundation = masks["cavity"], masks["permission"], masks["foundation"]
        allowed = np.zeros(
            (foundation.shape[0], foundation.shape[1], permission.shape[2] + FOUNDATION_HEIGHT),
            bool,
        )
        allowed[: permission.shape[0], : permission.shape[1], FOUNDATION_HEIGHT:] = permission
        allowed[:, :, :FOUNDATION_HEIGHT] = foundation
        registry, _ = registry_from_diagnostic(
            diagnostics[name]["records"], parts, len(subject), cavity
        )
        protection = HistoricalProtection.create(cavity, parts, registry)
    if (
        len(registry) != EXPECTED[name][-1]
        or protection.mask_sha256 != previous["registry"]["mask_sha256"]
    ):
        raise ValueError("protection registry mismatch")
    archive = folder / "source-frames.npz"
    verified_hash(archive, manifest["sourceFramesSha256"])
    if manifest["sourceFramesSha256"] != previous["frames"]["source_frames_sha256"]:
        raise ValueError("frame archive mismatch")
    groups = [{}, {}, {}, {}]
    with np.load(archive, allow_pickle=False) as arrays:
        for row in manifest["cameras"]:
            canonical = dict(row)
            camera_hash = canonical.pop("cameraSha256")
            depth_hash = canonical.pop("sourceDepthSha256")
            if (
                hashlib.sha256(
                    json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode()
                ).hexdigest()
                != camera_hash
            ):
                raise ValueError("camera hash mismatch")
            depth = arrays[row["key"] + "-depth"]
            if hashlib.sha256(depth.tobytes()).hexdigest() != depth_hash:
                raise ValueError("depth hash mismatch")
            camera = Camera(
                np.array(row["center"]),
                np.array(row["basis"]),
                row["pixelsPerMm"],
                row["size"],
                row["distance"],
                None,
            )
            frame = Frame(depth, arrays[row["key"] + "-face"], arrays[row["key"] + "-weights"])
            key = row["key"]
            region = 3 if key.startswith("whole-") else int(key.split("-")[1])
            if region < 3:
                seed = freeze["regions"][name][region]["seed"]
                if row["seedSubject"] != seed or row["seedPhysical"] != [
                    seed[0],
                    seed[1],
                    seed[2] + FOUNDATION_HEIGHT,
                ]:
                    raise ValueError("seed mismatch")
            groups[region][key] = View(camera, frame, frame)
    if [len(group) for group in groups] != [5, 5, 5, 5]:
        raise ValueError("frame count mismatch")
    return qualified, parts, allowed, protection, tuple(groups)


def evaluate(parts, groups):
    results = {}
    for kind in ("nominal", "authored"):
        mesh = (
            np.concatenate([special.placement_triangles(p) for p in parts])
            if kind == "nominal"
            else authentic_mesh(parts)
        )
        views = {}
        for group in groups:
            for key, view in group.items():
                rendered = rasterize(mesh, view.camera)
                a, b = view.source.visible, rendered.visible
                union = a | b
                loss = float(_loss(view.source.depth[union], rendered.depth[union]).sum())
                rays = int(union.sum())
                views[key] = {
                    "lossSumMmRays": loss,
                    "rays": rays,
                    "meanLossMm": loss / max(1, rays),
                    "missing": int((a & ~b).sum()),
                    "excess": int((b & ~a).sum()),
                    "iou": int((a & b).sum()) / max(1, rays),
                }
        results[kind] = {"views": views}
        for scope, prefix in [("local", "region-"), ("whole", "whole-")]:
            subset = [v for k, v in views.items() if k.startswith(prefix)]
            loss = sum(v["lossSumMmRays"] for v in subset)
            rays = sum(v["rays"] for v in subset)
            results[kind][scope] = {
                "lossSumMmRays": loss,
                "rays": rays,
                "meanLossMm": loss / max(1, rays),
                "missing": sum(v["missing"] for v in subset),
                "excess": sum(v["excess"] for v in subset),
            }
    return results


def run_model(name, freeze, diagnostics, folder):
    if freeze["candidateColour"] != FROZEN_COLOUR_POLICY:
        raise ValueError("unknown frozen candidate colour policy")
    baseline, parts, allowed, protection, groups = inputs(name, freeze, diagnostics)
    regions = tuple(
        ((r["seed"][0], r["seed"][1], r["seed"][2] + FOUNDATION_HEIGHT), r["missing"])
        for r in freeze["regions"][name]
    )
    output = {"baseline": baseline, "regions": regions, "arms": {}}
    for arm in ("A0", "A1"):
        start = monotonic()
        result = engine.reconstruct(
            parts,
            allowed,
            regions,
            groups[:3],
            freeze["cap"],
            admission=special.DISABLED
            if arm == "A0"
            else special.Admission(frozenset(special.EXPERIMENTAL_IDS)),
            historical=protection,
            colour="black",
        )
        elapsed = monotonic() - start
        if arm == "A0" and result.placements != parts:
            raise ValueError("A0 placement mismatch")
        start = monotonic()
        state = result.state or Assembly.build(
            result.placements, allowed, frozenset(), freeze["cap"], Work(), historical=protection
        )
        work = Work()
        state.audit(freeze["cap"], work)
        record = {
            "result": result.record(),
            "searchSeconds": elapsed,
            "finalAuditSeconds": monotonic() - start,
            "finalAuditWork": dict(work.counts),
            "finalAudit": "passed",
            "inventory": dict(Counter(p.brick_type.part_id for p in result.placements)),
            "failures": dict(Counter(str(c["failure"]) for c in result.candidates)),
            "regionsAndParts": dict(
                Counter(f"{c['region']}:{c['partId']}" for c in result.candidates)
            ),
        }
        (folder / f"{arm}-search.json").write_text(json.dumps(record, indent=2) + "\n")
        start = monotonic()
        record["metrics"] = evaluate(result.placements, groups)
        record["evaluationSeconds"] = monotonic() - start
        record["processPeakWorkingSetBytes"] = peak_working_set_bytes()
        (folder / f"{arm}.json").write_text(json.dumps(record, indent=2) + "\n")
        output["arms"][arm] = record
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=("duck", "mansion", "both"), default="both")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    freeze = json.loads(
        (ROOT / "artifacts/catalog-expansion/milestone-6ac/pilot-freeze.json").read_text()
    )
    diagnostics = json.loads((BASE / "fine-intersections.json").read_text())
    for name in EXPECTED if args.model == "both" else (args.model,):
        folder = args.output / name
        folder.mkdir()
        try:
            result = run_model(name, freeze, diagnostics, folder)
        except Exception as error:
            result = {"error": f"{type(error).__name__}: {error}"}
        (args.output / f"{name}.json").write_text(json.dumps(result, indent=2) + "\n")
        print(name, result.get("error", "complete"), flush=True)


if __name__ == "__main__":
    main()
