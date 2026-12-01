"""Fresh-process P0/P1 measurements; run this file directly for frozen P0 imports.

P0 uses the preserved backend tree, not monkeypatches of the optimized algorithm.
Search profiles and unprofiled measurements must be run separately.
"""

import argparse
import cProfile
import hashlib
import json
import pstats
import sys
from collections import Counter
from dataclasses import asdict, replace
from pathlib import Path
from time import perf_counter

import numpy as np

REPOSITORY = Path(__file__).resolve().parents[2]
EVIDENCE = REPOSITORY / "artifacts/catalog-expansion/milestone-6a2b"


def compact():
    from scripts.run_catalogue_milestone_5a import stock, target_prism
    from scripts.run_catalogue_milestone_6a2 import REGIONS, box

    parts = tuple(stock("3023", x=2 * x, y=y) for y in range(20) for x in range(12))
    parts += tuple(stock("3023", x=2 * x + 1, y=y, z=1) for y in range(20) for x in range(11))
    parts += tuple(stock("3023", x=0 if y % 2 == 0 else 23, y=y, z=1, angle=90) for y in range(19))
    parts += tuple(stock("3024", x=x, z=z) for x in (1, 5, 9) for z in (2, 3))
    parts += (stock("4286", x=13, z=2),)
    parts += tuple(stock("3024", x=10, y=10, z=z) for z in range(2, 16))
    allowed = np.ones((24, 20, 17), bool)
    allowed[17, 0, 3] = False
    incline = target_prism(((0.0, 1.5), (1.0, 3.0)), 1)
    historical = target_prism(((0.0, 1.5), (2.0, 4.0), (3.0, 4.0)), 1)
    target = np.concatenate(
        (
            box((0, 0, 0), (24, 20, 1)),
            box((0, 0, 1), (23, 20, 2)),
            box((23, 1, 1), (24, 19, 2)),
            incline + (8, 0, 3.2),
            incline + (40, 0, 3.2),
            box((9, 0, 2), (10, 1, 4)),
            historical + (104, 0, 3.2),
            box((10, 10, 2), (11, 11, 16)),
        )
    )
    return parts, allowed, target, REGIONS, frozenset(((68, 0, 12),))


def many_regions():
    """Frozen analytic targets on a connected, alternating two-layer plate raft.

    Eight distributed seeds: six incline targets, a flat control and a protected
    attractive bevel. Retained slopes and the raft's cross-row bridges are fixed.
    Targets use ideal extruded profiles, never imported authored LEGO meshes.
    """
    from scripts.run_catalogue_milestone_5a import stock, target_prism
    from scripts.run_catalogue_milestone_6a2 import box

    parts = tuple(stock("3023", x=2 * x, y=y) for y in range(20) for x in range(12))
    parts += tuple(stock("3023", x=2 * x + 1, y=y, z=1) for y in range(20) for x in range(11))
    parts += tuple(stock("3023", x=0 if y % 2 == 0 else 23, y=y, z=1, angle=90) for y in range(19))
    targets = [
        box((0, 0, 0), (24, 20, 1)),
        box((0, 0, 1), (23, 20, 2)),
        box((23, 1, 1), (24, 19, 2)),
    ]
    regions = []
    # Length, width and ideal roof are independent analytic object definitions.
    specs = (
        (1, 1, 1, 0),
        (2, 2, 2, 90),
        (3, 2, 3, 180),
        (1, 1, 1, 270),
        (2, 2, 2, 180),
        (3, 2, 3, 90),
    )
    for n, (length, width, kind, angle) in enumerate(specs):
        x, y = 2 + (n % 3) * 7, 2 + (n // 3) * 8
        height = 2 if kind == 1 else 3
        if kind == 1:
            parts += (stock("3024", x=x, y=y, z=2), stock("3024", x=x, y=y, z=3))
            profile = ((0.0, 1.5), (1.0, 3.0))
        elif kind == 2:
            parts += (stock("3003", x=x, y=y, z=2, angle=angle),)
            profile = ((0.0, 1.5), (1.0, 4.0), (2.0, 4.0))
        else:
            parts += (stock("3002", x=x, y=y, z=2, angle=angle),)
            profile = ((0.0, 1.5), (2.0, 4.0), (3.0, 4.0))
        mesh = target_prism(profile, width).copy()
        # Rotate analytic XY counterclockwise within its positive footprint.
        # The scorer chooses the matching catalogue orientation independently.
        px, py = mesh[..., 0].copy(), mesh[..., 1].copy()
        if angle == 90:
            mesh[..., 0], mesh[..., 1] = width * 8 - py, px
        elif angle == 180:
            mesh[..., 0], mesh[..., 1] = length * 8 - px, width * 8 - py
        elif angle == 270:
            mesh[..., 0], mesh[..., 1] = py, length * 8 - px
        targets.append(mesh + (x * 8, y * 8, 3.2))
        regions.append(((x, y, 2 + height - 1), False))
    for x, y, flat in ((2, 17, True), (9, 17, False)):
        parts += (stock("3024", x=x, y=y, z=2), stock("3024", x=x, y=y, z=3))
        targets.append(
            box((x, y, 2), (x + 1, y + 1, 4))
            if flat
            else target_prism(((0.0, 1.5), (1.0, 3.0)), 1) + (x * 8, y * 8, 3.2)
        )
        regions.append(((x, y, 3), False))
    for key, x, y, length in (("3040b", 16, 17, 2), ("4286", 19, 17, 3)):
        parts += (stock(key, x=x, y=y, z=2),)
        targets.append(
            target_prism(((0.0, 1.5), (length - 1.0, 4.0), (float(length), 4.0)), 1)
            + (x * 8, y * 8, 3.2)
        )
    # An upper retained plate makes the last attractive bevel mechanically
    # invalid: removing its support cannot be repaired by a studless cheese.
    parts += (stock("3024", x=9, y=17, z=4),)
    parts += tuple(stock("3024", x=22, y=10, z=z) for z in range(2, 10))
    targets.append(box((22, 10, 2), (23, 11, 10)))
    # Adjacent empty protected space also rejects prospective overhangs.
    protected = frozenset(((40, 68, 12),))
    allowed = np.ones((24, 20, 11), bool)
    allowed[10, 17, 3] = False
    return parts, allowed, np.concatenate(targets), tuple(regions), protected


def run(args):
    backend = EVIDENCE / "p0/backend" if args.arm == "P0" else REPOSITORY / "backend"
    sys.path.insert(0, str(backend))
    from app.conversion import iterative_reconstruction as r
    from app.conversion import specialised_reconstruction as old
    from app.conversion.experimental_assembly import Budgets, Work
    from app.conversion.v8_visuals import camera_for, rasterize
    from app.conversion.v83_surface import ORTHOGRAPHIC_VIEWS, View
    from scripts.run_catalogue_milestone_5a import surface_metrics
    from scripts.run_catalogue_milestone_6a1 import authored_metrics
    from scripts.run_catalogue_milestone_6a2 import REGIONS, assembly, frames_for, peak_memory

    started = perf_counter()
    if args.workload.startswith("small-"):
        from scripts.run_catalogue_milestone_5a import evidence, fixture

        _, key, flat = args.workload.split("-")
        index, target, seed = fixture(key, flat=flat == "flat")
        parts, allowed = tuple(index.placements.values()), index.allowed
        regions, protected = ((seed, False),), frozenset()
        frames = evidence(index, target)
    elif args.workload.startswith("mixed-"):
        from scripts.run_catalogue_milestone_5a import evidence
        from scripts.run_catalogue_milestone_6a1 import mixed_fixture

        _, key, angle = args.workload.split("-")
        index, target = mixed_fixture(key, int(angle))
        parts, allowed = tuple(index.placements.values()), index.allowed
        regions, protected = (((0, 0, 2), False),), frozenset()
        frames = evidence(index, target)
    elif args.workload == "many":
        parts, allowed, target, regions, protected = many_regions()
        mesh = np.concatenate([old.placement_triangles(p) for p in parts])
        frames = []
        # Fixed resolving local diagnostics also serve as fixed selection evidence.
        # Existing evaluator, thresholds, pixel size and objective are unchanged.
        for (x, y, _z), _ in regions:
            views = {}
            bounds = np.asarray(
                ((max(0, x - 1) * 8, max(0, y - 1) * 8, 0), ((x + 5) * 8, (y + 5) * 8, 22.4))
            )
            for name, axes in ORTHOGRAPHIC_VIEWS.items():
                camera = camera_for(bounds, axes, 160)
                views[name] = View(camera, rasterize(target, camera), rasterize(mesh, camera))
            frames.append(views)
        frames = tuple(frames)
    elif args.workload == "compact":
        parts, allowed, target, regions, protected = compact()
        frames = frames_for(parts, allowed, target)
    else:
        parts, allowed, target = assembly(int(args.workload))
        regions, protected = REGIONS, frozenset(((68, 0, 12),))
        frames = frames_for(parts, allowed, target)
    cap = len(parts) + 18
    fingerprint = hashlib.sha256(
        json.dumps(
            {
                "parts": [old.pose_record(p) for p in parts],
                "target": target.tolist(),
                "regions": regions,
                "protected": sorted(protected),
                "allowed": allowed.tolist(),
            },
            sort_keys=True,
        ).encode()
    ).hexdigest()
    # Controlled equivalence experiments deliberately remove operational stops;
    # these runs never contribute to default-budget performance claims.
    budgets = (
        replace(
            Budgets(),
            seconds=3600,
            candidates=10_000,
            trials=20_000,
            raster_work=5_000_000_000,
            validation_work=200_000_000,
            diagnostic_bytes=20_000_000,
        )
        if args.controlled
        else Budgets()
    )
    construction = perf_counter() - started
    profiler = cProfile.Profile() if args.profile else None
    if profiler:
        profiler.enable()
    search_started = perf_counter()
    result = r.reconstruct(
        parts,
        allowed,
        regions,
        frames,
        cap,
        admission=old.Admission(frozenset(old.EXPERIMENTAL_IDS)),
        protected=protected,
        budgets=budgets,
    )
    search_seconds = perf_counter() - search_started
    audit_started = perf_counter()
    audit = Work(replace(budgets, seconds=120))
    if result.state:
        result.state.audit(cap, audit)
    audit_seconds = perf_counter() - audit_started
    if profiler:
        profiler.disable()
    metrics = {}
    if args.metrics:
        for name, placements in (("before", parts), ("after", result.placements)):
            metrics[name] = {
                "nominal": [surface_metrics(placements, (v,)) for v in frames],
                "authored": [authored_metrics(placements, (v,)) for v in frames],
            }
    record = result.record()
    report = {
        "arm": args.arm,
        "workload": args.workload,
        "profiled": args.profile,
        "controlled": args.controlled,
        "inputHash": fingerprint,
        "startingParts": len(parts),
        "finalParts": len(result.placements),
        "acceptedTransactions": len(result.transactions),
        "generatedCandidates": len(result.candidates),
        "mechanicallyEligibleCandidates": sum(
            "meanGainMm" in candidate or candidate["failure"] == "cycle or duplicate transaction"
            for candidate in result.candidates
        ),
        "scoredCandidates": result.work["scored candidates"],
        "partCounts": dict(Counter(p.brick_type.part_id for p in result.placements)),
        "constructionSeconds": construction,
        "searchSeconds": search_seconds,
        "finalAuditSeconds": audit_seconds,
        "wallSeconds": perf_counter() - started,
        "verified": result.state is not None,
        "finalAuditWork": dict(audit.counts),
        "budgets": asdict(budgets),
        "result": record,
        "metrics": metrics,
        "failureCounts": dict(Counter(str(c["failure"]) for c in result.candidates)),
        "cameraSourceHash": hashlib.sha256(
            b"".join(
                view.camera.center.tobytes()
                + view.camera.basis.tobytes()
                + repr((view.camera.size, view.camera.pixels_per_mm, view.camera.distance)).encode()
                + view.source.depth.tobytes()
                for region in frames
                for view in region.values()
            )
        ).hexdigest(),
        "candidateLimits": asdict(old.DEFAULT_LIMITS),
        "execution": {"python": sys.version, "numpy": np.__version__, "platform": sys.platform},
    }
    if result.state:
        cache = result.state.cache
        report["cache"] = {
            "hits": cache.hits,
            "misses": cache.misses,
            "localHits": cache.local_hits,
            "entries": len(cache.entries),
            "buildSeconds": cache.build_seconds,
        }
    if profiler:
        report["profile"] = [
            {
                "file": k[0],
                "line": k[1],
                "function": k[2],
                "calls": v[1],
                "selfSeconds": v[2],
                "inclusiveSeconds": v[3],
            }
            for k, v in pstats.Stats(profiler).stats.items()
        ]
    serialization = perf_counter()
    encoded = json.dumps(report, indent=2)
    report["diagnosticBytes"] = len(encoded.encode())
    report["serializationSeconds"] = perf_counter() - serialization
    report["peakMemory"] = peak_memory()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as stream:
        json.dump(report, stream, indent=2)
    print(
        args.arm,
        args.workload,
        len(result.transactions),
        result.stop,
        round(search_seconds, 3),
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arm", choices=("P0", "P1"), required=True)
    parser.add_argument("--workload", default="500")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--profile", action="store_true")
    parser.add_argument("--controlled", action="store_true")
    parser.add_argument("--metrics", action="store_true")
    run(parser.parse_args())
