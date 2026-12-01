"""Offline matched M6A.2 benchmarks. Output directories must be new.

Each arm runs in a fresh process so Windows peak working set includes all native
allocations without mixing previous arms. Targets are analytic object profiles.
"""

import argparse
import cProfile
import ctypes
import json
import pstats
import subprocess
import sys
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from time import perf_counter

import numpy as np

from app.conversion import iterative_reconstruction as r
from app.conversion import specialised_reconstruction as old
from app.conversion.experimental_assembly import Work
from app.conversion.v8_visuals import camera_for, rasterize
from app.conversion.v83_mechanics import AssemblyIndex
from app.conversion.v83_surface import ORTHOGRAPHIC_VIEWS, View
from scripts.run_catalogue_milestone_5a import stock, surface_metrics, target_prism
from scripts.run_catalogue_milestone_6a1 import authored_metrics

TIERS = (32, 128, 500, 1_000, 2_500, 5_000, 7_500)
REGIONS = (((1, 0, 3), False), ((5, 0, 3), False), ((9, 0, 3), False))


def box(low: tuple[int, int, int], high: tuple[int, int, int]) -> np.ndarray:
    # Analytic rectangular solid, independent of any catalogue or render mesh.
    vertices = np.asarray(
        [
            (x, y, z)
            for z in (low[2], high[2])
            for y in (low[1], high[1])
            for x in (low[0], high[0])
        ],
        float,
    )
    faces = (
        (0, 1, 3),
        (0, 3, 2),
        (4, 6, 7),
        (4, 7, 5),
        (0, 4, 5),
        (0, 5, 1),
        (2, 3, 7),
        (2, 7, 6),
        (0, 2, 6),
        (0, 6, 4),
        (1, 5, 7),
        (1, 7, 3),
    )
    return vertices[np.asarray(faces)] * (8, 8, 3.2)


def assembly(size: int) -> tuple[tuple[old.BrickPlacement, ...], np.ndarray, np.ndarray]:
    count = (size - 6) // 2
    foundations = tuple(stock("3023", x=2 * i) for i in range(count))
    bridges = tuple(stock("3023", x=2 * i + 1, z=1) for i in range(count - 1))
    columns = tuple(stock("3024", x=x, z=z) for x in (1, 5, 9) for z in (2, 3))
    parts = (*foundations, *bridges, *columns, stock("4286", x=13, z=2))
    assert len(parts) == size
    allowed = np.ones((2 * count + 1, 1, 6), bool)
    allowed[17, 0, 3] = False
    incline = target_prism(((0.0, 1.5), (1.0, 3.0)), 1)
    historical_object = target_prism(((0.0, 1.5), (2.0, 4.0), (3.0, 4.0)), 1)
    target = np.concatenate(
        (
            box((0, 0, 0), (2 * count, 1, 1)),
            box((1, 0, 1), (2 * count - 1, 1, 2)),
            incline + (8, 0, 3.2),
            incline + (40, 0, 3.2),
            box((9, 0, 2), (10, 1, 4)),
            historical_object + (104, 0, 3.2),
        )
    )
    return parts, allowed, target


def frames_for(
    parts: tuple[old.BrickPlacement, ...], allowed: np.ndarray, target: np.ndarray
) -> tuple[dict[str, View], ...]:
    mesh = np.concatenate([old.placement_triangles(p) for p in parts])
    frames = []
    # Same local frame and physical scale in every tier. A separate global frame
    # measures the entire long assembly; no camera is resized after acceptance.
    for bounds, pixels in (
        (np.asarray(((0, 0, 0), (160, 8, 19.2))), 160),
        (np.asarray(((0, 0, 0), np.asarray(allowed.shape) * (8, 8, 3.2))), 64),
    ):
        views = {}
        for name, axes in ORTHOGRAPHIC_VIEWS.items():
            camera = camera_for(bounds, axes, pixels)
            views[name] = View(camera, rasterize(target, camera), rasterize(mesh, camera))
        frames.append(views)
    return tuple(frames)


def peak_memory() -> dict[str, object]:
    if sys.platform != "win32":
        return {"bytes": None, "scope": "unavailable on this platform"}

    class MemoryCounters(ctypes.Structure):
        _fields_ = [
            ("cb", ctypes.c_ulong),
            ("PageFaultCount", ctypes.c_ulong),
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

    counters = MemoryCounters()
    counters.cb = ctypes.sizeof(counters)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    psapi.GetProcessMemoryInfo.argtypes = (
        ctypes.c_void_p,
        ctypes.POINTER(MemoryCounters),
        ctypes.c_ulong,
    )
    if not psapi.GetProcessMemoryInfo(
        kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb
    ):
        return {"bytes": None, "scope": "GetProcessMemoryInfo unavailable"}
    return {
        "bytes": counters.PeakWorkingSetSize,
        "scope": "fresh process peak working set including imports, native arrays and all phases",
    }


def worker(size: int, arm: str, output: Path) -> None:
    started = perf_counter()
    parts, allowed, target = assembly(size)
    frames = frames_for(parts, allowed, target)
    construction = perf_counter() - started
    admission = old.Admission(frozenset(old.EXPERIMENTAL_IDS))
    protected = frozenset(((68, 0, 12),))
    profiler = cProfile.Profile()
    search_started = perf_counter()
    profiler.enable()
    if arm == "S0":
        historical = AssemblyIndex.build(parts, allowed, expanded=True)
        original = old.reconstruct(
            historical,
            iter(REGIONS),
            frames,
            size + 18,
            admission=admission,
            mixed_stock=True,
            protected=protected,
        )
        final = original.placements
        record = original.record()
        validation: dict[str, object] = {
            "verified": False,
            "reason": "S0 input gate returned before validation",
        }
        if original.stop != "input work limit":
            failure, _ = old.validate_trial(
                parts, (), parts, allowed, protected, size + 18, mixed_stock=True
            )
            validation = {"verified": failure is None, "failure": failure}
        accepted = int(original.stop == "single transaction accepted")
        record["generated"] = len(original.candidates)
        record["scored"] = sum(c.gain is not None for c in original.candidates)
        record["actualValidationWork"] = (
            "function-call counts in profile; reservations are separate"
        )
    else:
        indexed = r.reconstruct(
            parts,
            allowed,
            REGIONS,
            frames,
            size + 18,
            admission=admission,
            protected=protected,
            single_transaction=arm == "S1",
        )
        final = indexed.placements
        record = indexed.record()
        accepted = len(indexed.transactions)
        validation = {"verified": False, "reason": "baseline did not finish"}
        if indexed.state:
            # Final complete rebuild, in addition to the pre-publication audits.
            audit_work = Work()
            indexed.state.audit(size + 18, audit_work)
            validation = {
                "verified": True,
                "bodyCollisions": 0,
                "clearanceViolations": 0,
                "protectionViolations": 0,
                "unsupported": 0,
                "unevaluated": 0,
                "lostRetainedDependencies": 0,
                "connectedComponents": len(indexed.state.groups),
                "finalAuditWork": dict(audit_work.counts),
            }
            cache = indexed.state.cache
            record["cache"] = {
                "hits": cache.hits,
                "misses": cache.misses,
                "localHits": cache.local_hits,
                "entries": len(cache.entries),
                "localEntries": len(cache.local),
                "buildSeconds": cache.build_seconds,
            }
            record["spatialBuckets"] = len(indexed.state.spatial.bins)
            record["spatialOwnerEntries"] = sum(map(len, indexed.state.spatial.bins.values()))
            record["coverageEntries"] = sum(len(s.coverage) for s in indexed.state.shapes.values())
    profiler.disable()
    search_seconds = perf_counter() - search_started
    metric_started = perf_counter()
    nominal = [surface_metrics(final, (view,)) for view in frames]
    authored = [authored_metrics(final, (view,)) for view in frames]
    stats = pstats.Stats(profiler)
    profile = [
        {
            "file": k[0],
            "function": k[2],
            "calls": v[1],
            "selfSeconds": v[2],
            "cumulativeSeconds": v[3],
        }
        for k, v in stats.stats.items()
    ]
    result = {
        "arm": arm,
        "size": size,
        "startingParts": len(parts),
        "finalParts": len(final),
        "acceptedTransactions": accepted,
        "partCounts": dict(Counter(p.brick_type.part_id for p in final)),
        "constructionSeconds": construction,
        "searchAndFinalAuditSecondsWithProfiler": search_seconds,
        "metricSeconds": perf_counter() - metric_started,
        "nominalMetricsLocalAndGlobal": nominal,
        "authoredMetricsLocalAndGlobal": authored,
        "validation": validation,
        "result": record,
        "profile": sorted(profile, key=lambda row: -row["cumulativeSeconds"]),
        "budgets": asdict(r.DEFAULT_BUDGETS),
    }
    serialization_started = perf_counter()
    encoded = json.dumps(result, indent=2)
    result["serializationSeconds"] = perf_counter() - serialization_started
    result["serializedBytes"] = len(encoded.encode())
    result["peakMemory"] = peak_memory()
    output.write_text(json.dumps(result, indent=2) + "\n")
    print(
        size,
        arm,
        accepted,
        record.get("stop", record.get("stopReason")),
        round(search_seconds, 3),
        flush=True,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--sizes", type=int, nargs="+", default=TIERS)
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--worker-size", type=int)
    parser.add_argument("--worker-arm", choices=("S0", "S1", "S2"))
    parser.add_argument("--worker-output", type=Path)
    args = parser.parse_args()
    if args.worker_size:
        worker(args.worker_size, args.worker_arm, args.worker_output)
        return
    if args.output_dir is None or args.repeats < 1 or any(n not in TIERS for n in args.sizes):
        parser.error("Use a fresh --output-dir, supported tiers and positive repeats.")
    args.output_dir.mkdir(parents=True, exist_ok=False)
    rows = []
    for size in args.sizes:
        for arm in ("S0", "S1", "S2"):
            for repeat in range(args.repeats):
                output = args.output_dir / f"{size}-{arm}-{repeat}.json"
                completed = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "scripts.run_catalogue_milestone_6a2",
                        "--worker-size",
                        str(size),
                        "--worker-arm",
                        arm,
                        "--worker-output",
                        str(output),
                    ],
                    check=False,
                )
                if completed.returncode:
                    rows.append(
                        {
                            "size": size,
                            "arm": arm,
                            "repeat": repeat,
                            "error": f"worker exit {completed.returncode}",
                        }
                    )
                else:
                    row = json.loads(output.read_text())
                    rows.append(
                        {
                            k: row[k]
                            for k in (
                                "size",
                                "arm",
                                "startingParts",
                                "finalParts",
                                "acceptedTransactions",
                                "constructionSeconds",
                                "searchAndFinalAuditSecondsWithProfiler",
                                "peakMemory",
                                "validation",
                            )
                        }
                    )
                (args.output_dir / "summary.json").write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    main()
