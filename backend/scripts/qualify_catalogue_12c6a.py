"""Prospectively sealed M12C.6A offline analytic selection comparison."""

import argparse
import hashlib
import json
import subprocess
import sys
from collections import Counter
from dataclasses import asdict
from itertools import product
from pathlib import Path
from time import monotonic

import numpy as np
from PIL import Image

from app.conversion import iterative_reconstruction as engine
from app.conversion import specialised_reconstruction as special
from app.conversion.core import BrickPlacement
from app.conversion.experimental_assembly import Assembly, Budgets, Work
from app.conversion.packing_v8 import structural_parts
from app.conversion.specialised_qualification import M12C_PART_IDS, MM_SCALE
from app.conversion.v8_visuals import camera_for, rasterize
from app.conversion.v83_surface import ORTHOGRAPHIC_VIEWS, View
from app.conversion.v84_reconstruction import _rectangular_shapes, pose_record
from scripts.run_catalogue_12b2 import decode, json_bytes, placement, save
from scripts.run_catalogue_milestone_5a import authentic_mesh
from scripts.run_catalogue_milestone_6ap2_pilot import evaluate

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "artifacts/catalog-expansion/milestone-12c/m12c6a"
GRID = (7, 6, 8)
CAP = 20
PIXELS = 128
BUDGETS = Budgets(candidates=768, trials=1536, transactions=1, seconds=60)
LIMITS = special.Limits(regions=1, candidates_per_region=768)
CONTROLS = ("studded", "dependency", "rectangular")
STOCK = special.CANDIDATE_IDS


def digest(data):
    return hashlib.sha256(data).hexdigest()


def circle(x, y, radius):
    return [
        (x + radius * np.cos(t), y + radius * np.sin(t))
        for t in np.linspace(0, 2 * np.pi, 48, endpoint=False)
    ]


def rectangle(w, d):
    return [(1, 1), (1 + w, 1), (1 + w, 1 + d), (1, 1 + d)]


def prism(polygon, low, high):
    lower = [(x, y, low) for x, y in polygon]
    upper = [(x, y, high) for x, y in polygon]
    return rings(lower, upper)


def rings(lower, upper):
    triangles = []
    for i in range(1, len(lower) - 1):
        triangles.extend(((lower[0], lower[i + 1], lower[i]), (upper[0], upper[i], upper[i + 1])))
    for i in range(len(lower)):
        j = (i + 1) % len(lower)
        triangles.extend(((lower[i], lower[j], upper[j]), (lower[i], upper[j], upper[i])))
    return np.asarray(triangles) * MM_SCALE


def fixture(name):
    # Independent ideal outlines and dimensions; no authored asset is used for source geometry.
    w, d, h, base, top = {
        "3070b": (1, 1, 1, "3024", "3024"),
        "6141": (1, 1, 1, "3024", "3024"),
        "3062b": (1, 1, 3, "3024", "3005"),
        "30357": (3, 3, 1, "3024", "3024"),
        "43722": (3, 2, 1, "3024", "3024"),
        "43723": (3, 2, 1, "3024", "3024"),
        "3068b": (2, 2, 1, "3022", "3022"),
        "3069b": (2, 1, 1, "3023", "3023"),
        "14769": (2, 2, 1, "3022", "3022"),
        "3063b": (2, 2, 3, "3022", "3003"),
        "3747b": (3, 2, 3, "3021", "3002"),
        "98138": (1, 1, 1, "3024", "3024"),
        "studded": (2, 2, 1, "3022", "3022"),
        "dependency": (2, 2, 1, "3022", "3022"),
        "rectangular": (2, 2, 3, "3022", "3003"),
    }[name]
    if base == "3024" and w * d > 1:
        # One connected foundation through conventional plates across each row.
        base_parts = tuple(placement("3623", 1, y, 0) for y in range(1, d + 1))
        # Join adjacent foundation rows via upper conventional crosswise plates.
        upper = (
            tuple(placement("3023", x, 1, 1) for x in range(1, w + 1))
            if d == 2
            else (
                placement("3623", 1, 1, 1),
                placement("3623", 2, 1, 1),
                placement("3623", 3, 1, 1),
            )
        )
        upper = tuple(BrickPlacement(p.brick_type, p.position, 90, p.color) for p in upper)
    else:
        base_parts = (placement(base, 1, 1, 0),)
        upper = (placement(top, 1, 1, 1),)
    if name == "3747b":
        p = placement("3023", 3, 1, 0)
        base_parts = (BrickPlacement(p.brick_type, p.position, 90, p.color),)
    initial = base_parts + upper
    polygon = rectangle(w, d)
    if name in ("6141", "3062b", "98138", "14769"):
        polygon = circle(1 + w / 2, 1 + d / 2, w / 2)
    elif name in ("30357", "3063b"):
        radius = 2 if name == "30357" else 1.5
        centre = (1 + w - radius, 1 + d - radius)
        polygon = [
            (1, 1),
            (1 + w, 1),
            *[
                (centre[0] + radius * np.cos(t), centre[1] + radius * np.sin(t))
                for t in np.linspace(0, np.pi / 2, 25)
            ],
            (1, 1 + d),
        ]
    elif name in ("43722", "43723"):
        polygon = (
            [(1, 1), (4, 1), (4, 2), (1, 3)]
            if name == "43722"
            else [(1, 1), (4, 1), (4, 3), (1, 2)]
        )
    meshes = [prism([(3, 1), (4, 1), (4, 3), (3, 3)] if name == "3747b" else rectangle(w, d), 0, 1)]
    if name == "3747b":
        polygon = rectangle(w, d)
        meshes.append(
            rings(
                [(x, y, 3.5 if x == 1 else 1) for x, y in polygon], [(x, y, 4) for x, y in polygon]
            )
        )
    else:
        meshes.append(prism(polygon, 1, 1 + h))
    if name in ("studded", "dependency", "rectangular", "6141", "3062b"):
        for x, y in product(range(w), range(d)):
            meshes.append(prism(circle(1.5 + x, 1.5 + y, 0.3), 1 + h, 1 + h + 0.5))
    retained = []
    if name == "dependency":
        cap = placement("3024", 1, 1, 2)
        initial += (cap,)
        retained.append(pose_record(cap))
        meshes.append(prism(rectangle(1, 1), 2, 3))
    allowed = np.zeros(GRID, bool)
    allowed[1 : 1 + w, 1 : 1 + d, 0 : 2 + h] = True
    mesh = np.concatenate(meshes)
    return (
        initial,
        mesh,
        allowed,
        retained,
        (1 + w // 2, 1 + d // 2, h),
        ((1, 1, 1), (1 + w, 1 + d, h + 2)),
    )


def frames(mesh, bounds):
    groups = []
    records = {}
    for prefix, extent in (("region-0", bounds), ("whole", ((0, 0, 0), GRID))):
        group = {}
        for name, axes in ORTHOGRAPHIC_VIEWS.items():
            key = f"{prefix}-{name}"
            camera = camera_for(np.asarray(extent) * MM_SCALE, axes, PIXELS, clip=prefix != "whole")
            frame = rasterize(mesh, camera)
            group[key] = View(camera, frame, frame)
            records[key] = {
                "center": camera.center.tolist(),
                "basis": camera.basis.tolist(),
                "scale": camera.pixels_per_mm,
                "clip": None if camera.clip_mm is None else camera.clip_mm.tolist(),
                "depth": digest(frame.depth.tobytes()),
                "face": digest(frame.face.tobytes()),
                "weights": digest(frame.weights.tobytes()),
            }
        groups.append(group)
    return tuple(groups), records


def freeze(output):
    output.mkdir(parents=True, exist_ok=False)
    targets = {}
    for name in (*M12C_PART_IDS, *CONTROLS):
        initial, mesh, allowed, retained, seed, bounds = fixture(name)
        state = Assembly.build(initial, allowed, frozenset(), CAP, Work(BUDGETS))
        state.audit(CAP, Work(BUDGETS))
        groups, records = frames(mesh, bounds)
        with (output / f"{name}-source.npz").open("xb") as file:
            np.savez_compressed(
                file,
                mesh=mesh,
                allowed=allowed,
                **{
                    f"{key}-{kind}": getattr(view.source, kind)
                    for group in groups
                    for key, view in group.items()
                    for kind in ("depth", "face", "weights")
                },
            )
        targets[name] = {
            "poses": [pose_record(p) for p in initial],
            "retained": retained,
            "seed": seed,
            "bounds": bounds,
            "allowed": np.argwhere(allowed).tolist(),
            "protected": [],
            "cavity": [],
            "sourceSha256": digest(mesh.tobytes()),
            "frames": records,
            "archiveSha256": digest((output / f"{name}-source.npz").read_bytes()),
            "startingAudit": {"grounded": sorted(state.grounded), "edges": sorted(state.edges)},
        }
    protocol = {
        "targets": targets,
        "orderedC0": STOCK,
        "orderedC1": {k: STOCK + (k,) for k in M12C_PART_IDS},
        "orderedC2": STOCK + M12C_PART_IDS,
        "conventional": [p.part_id for p in structural_parts()],
        "retiling": [(p.part_id, a) for p, a, *_ in _rectangular_shapes()],
        "colour": "black",
        "grid": GRID,
        "cap": CAP,
        "pixels": PIXELS,
        "budgets": asdict(BUDGETS),
        "limits": asdict(LIMITS),
        "thresholds": {"localGain": 0.05, "wholeRegression": 0.01, "viewIoUDrop": 0.005},
        "zeroBaseline": "zero loss cannot improve; non-regression requires zero treatment loss",
        "repeats": 2,
        "scoring": "unchanged engine nominal body changed-ray gain; authored evaluation separate",
        "aggregate": {
            "armsPerRepeat": 42,
            "maxCandidates": 42 * 2 * 768,
            "maxTrials": 42 * 2 * 1536,
            "maxSearchSeconds": 42 * 2 * 60,
            "maxDiagnosticBytes": 42 * 2 * BUDGETS.diagnostic_bytes,
        },
    }
    save(output / "protocol.json", protocol)
    save(
        output / "protocol-sha256.json", {"sha256": digest((output / "protocol.json").read_bytes())}
    )


def run(output, profile_arm=None):
    protocol = json.loads((output / "protocol.json").read_bytes())
    if (
        digest((output / "protocol.json").read_bytes())
        != json.loads((output / "protocol-sha256.json").read_bytes())["sha256"]
    ):
        raise ValueError("Protocol seal mismatch")
    runs = output / ("memory" if profile_arm else "runs")
    if profile_arm is None:
        runs.mkdir()
    for name, target in protocol["targets"].items():
        if profile_arm and name != profile_arm[0]:
            continue
        source = output / f"{name}-source.npz"
        if digest(source.read_bytes()) != target["archiveSha256"]:
            raise ValueError("Source archive mismatch")
        with np.load(source) as data:
            mesh, allowed = data["mesh"], data["allowed"]
        groups, record = frames(mesh, target["bounds"])
        if json_bytes(record) != json_bytes(target["frames"]):
            raise ValueError("Source frame mismatch")
        initial = tuple(map(decode, target["poses"]))
        arms = {"C0": protocol["orderedC0"], "C2": protocol["orderedC2"]}
        if name in M12C_PART_IDS:
            arms["C1"] = protocol["orderedC1"][name]
        for arm, ids in arms.items():
            if profile_arm and arm != profile_arm[1]:
                continue
            for repeat in range(1 if profile_arm else protocol["repeats"]):
                started = monotonic()
                try:
                    result = engine.reconstruct(
                        initial,
                        allowed,
                        ((tuple(target["seed"]), False),),
                        groups[:1],
                        CAP,
                        admission=special.Admission(frozenset(ids), m12c=True),
                        budgets=BUDGETS,
                        candidate_limits=LIMITS,
                    )
                    audit = Work(BUDGETS)
                    state = Assembly.build(result.placements, allowed, frozenset(), CAP, audit)
                    state.audit(CAP, audit)
                    poses = [pose_record(p) for p in result.placements]
                    occupied = set().union(*(s.positive_volume for s in state.shapes.values()))
                    row = {
                        "result": result.record(),
                        "audit": {
                            "passed": True,
                            "grounded": sorted(state.grounded),
                            "edges": sorted(state.edges),
                            "groups": [sorted(g) for g in state.groups],
                            "work": dict(audit.counts),
                            "retainedPreserved": all(p in poses for p in target["retained"]),
                        },
                        "partCount": len(poses),
                        "inventory": dict(Counter(p.brick_type.part_id for p in result.placements)),
                        "occupiedMicrocells": len(occupied),
                        "fidelity": evaluate(result.placements, groups),
                        "rejects": dict(
                            Counter(
                                str(c.get("failure")) for c in result.candidates if c.get("failure")
                            )
                        ),
                    }
                    if repeat == 0 and profile_arm is None:
                        authored = authentic_mesh(result.placements)
                        for group in groups:
                            for key, view in group.items():
                                frame = rasterize(authored, view.camera)
                                img = np.zeros((PIXELS, PIXELS * 3, 3), np.uint8)
                                for index, f in enumerate((view.source, frame)):
                                    img[:, index * PIXELS : (index + 1) * PIXELS] = np.where(
                                        f.visible, 160, 20
                                    )[..., None]
                                both = view.source.visible & frame.visible
                                error = np.zeros((PIXELS, PIXELS))
                                error[both] = np.minimum(
                                    255, np.abs(view.source.depth[both] - frame.depth[both]) * 25.5
                                )
                                panel = img[:, 2 * PIXELS :]
                                panel[..., 0] = np.where(
                                    frame.visible & ~view.source.visible, 255, error
                                )
                                panel[..., 2] = np.where(
                                    view.source.visible & ~frame.visible, 255, error
                                )
                                Image.fromarray(img).save(runs / f"{name}-{arm}-{key}.png")
                except (ValueError, RuntimeError) as error:
                    row = {"failure": str(error), "audit": {"passed": False}}
                row["seconds"] = monotonic() - started
                if profile_arm:
                    reference = json.loads((output / "runs" / f"{name}-{arm}-0.json").read_bytes())
                    row = {
                        "peakWorkingSetBytes": peak_working_set(),
                        "seconds": row["seconds"],
                        "matchesOriginal": stable_record(row) == stable_record(reference),
                    }
                save(runs / f"{name}-{arm}-{repeat}.json", row)
                print(name, arm, repeat, row.get("inventory", row.get("failure")), flush=True)


def stable_record(row):
    row = json.loads(json.dumps(row))
    row.pop("seconds")
    row.get("result", {}).pop("timings", None)
    return row


def peak_working_set():
    if sys.platform == "win32":
        import ctypes as ct
        from ctypes import wintypes

        class Counters(ct.Structure):
            # PROCESS_MEMORY_COUNTERS holds two DWORDs and eight SIZE_Ts.
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("faults", wintypes.DWORD),
                ("peak", ct.c_size_t),
                ("other", ct.c_size_t * 7),
            ]

        counters = Counters()
        counters.cb = ct.sizeof(counters)
        query = ct.windll.psapi.GetProcessMemoryInfo
        query.argtypes = (wintypes.HANDLE, ct.POINTER(Counters), wintypes.DWORD)
        if not query(wintypes.HANDLE(-1), ct.byref(counters), counters.cb):
            raise OSError("Could not read peak working set")
        return counters.peak
    import resource

    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak if sys.platform == "darwin" else peak * 1024


def profile(output):
    destination = output / "memory"
    destination.mkdir()
    arms = sorted((output / "runs").glob("*-0.json"))
    if len(arms) != 42:
        raise ValueError("Expected 42 frozen arm records")
    save(
        destination / "protocol.json",
        {
            "sourceProtocol": digest((output / "protocol.json").read_bytes()),
            "arms": [path.stem.removesuffix("-0") for path in arms],
            "perProcessLimitSeconds": 90,
            "method": "One fresh process per arm, sequential, excluding PNG writing. "
            "Process peak includes imports and evaluation.",
        },
    )
    for path in arms:
        case, arm, _ = path.stem.split("-")
        try:
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "scripts.qualify_catalogue_12c6a",
                    "run",
                    "--output",
                    str(output),
                    "--profile-arm",
                    case,
                    arm,
                ],
                check=True,
                timeout=90,
            )
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
            save(destination / path.name, {"failure": str(error)})


def compare(output):
    from scripts.qualify_catalogue_12b3 import export_fixture

    protocol = json.loads((output / "protocol.json").read_bytes())
    runs = output / "runs"
    thresholds = protocol["thresholds"]

    def read(name, arm, repeat):
        return json.loads((runs / f"{name}-{arm}-{repeat}.json").read_bytes())

    def gain(before, after):
        return (before - after) / before if before else None

    def assess(name, arm):
        baseline, treatment = read(name, "C0", 0), read(name, arm, 0)
        if "failure" in baseline or "failure" in treatment:
            return {"passed": False, "failure": treatment.get("failure", baseline.get("failure"))}
        a, b = (row["fidelity"]["authored"] for row in (baseline, treatment))
        local, whole = (
            gain(a[scope]["meanLossMm"], b[scope]["meanLossMm"]) for scope in ("local", "whole")
        )
        delta = {key: b["views"][key]["iou"] - value["iou"] for key, value in a["views"].items()}
        gates = {
            "audit": treatment["audit"]["passed"],
            "retained": treatment["audit"]["retainedPreserved"],
            "partCap": treatment["partCount"] <= protocol["cap"],
            "singleGroundedComponent": len(treatment["audit"]["groups"]) == 1
            and len(treatment["audit"]["grounded"]) == treatment["partCount"],
            "repeat": stable_record(treatment) == stable_record(read(name, arm, 1))
            and stable_record(baseline) == stable_record(read(name, "C0", 1)),
            "whole": whole >= -thresholds["wholeRegression"]
            if whole is not None
            else b["whole"]["meanLossMm"] == 0,
            "silhouette": min(delta.values()) >= -thresholds["viewIoUDrop"],
        }
        if name in CONTROLS:
            gates["unchanged"] = (
                treatment["result"]["finalPlacements"] == baseline["result"]["finalPlacements"]
            )
        else:
            gates["selectedSurvived"] = treatment["inventory"].get(name, 0) > 0
            gates["local"] = local is not None and local >= thresholds["localGain"]
        return {
            "passed": all(gates.values()),
            "gates": gates,
            "localAuthoredGain": local,
            "wholeAuthoredGain": whole,
            "minimumIoUDelta": min(delta.values()),
            "perViewIoUDelta": delta,
            "inventory": treatment["inventory"],
            "baselineLocalAuthored": a["local"]["meanLossMm"],
            "treatmentLocalAuthored": b["local"]["meanLossMm"],
            "baselineWholeAuthored": a["whole"]["meanLossMm"],
            "treatmentWholeAuthored": b["whole"]["meanLossMm"],
        }

    controls = {key: assess(key, "C2") for key in CONTROLS}
    cases = {key: {arm: assess(key, arm) for arm in ("C1", "C2")} for key in M12C_PART_IDS}
    controls_pass = all(row["passed"] for row in controls.values())
    downstream = output / "downstream"
    downstream.mkdir()
    exports = {}
    for key, arms in cases.items():
        for arm, row in arms.items():
            if "gates" not in row:
                continue
            row["gates"]["controls"] = controls_pass
            row["passed"] = row["passed"] and controls_pass
            if row["passed"]:
                source = runs / f"{key}-{arm}-0.json"
                result = read(key, arm, 0)
                name = f"{key}-{arm}"
                exports[name] = export_fixture(
                    downstream / name,
                    result["result"]["finalPlacements"],
                    source,
                    "automatic M12C.6A",
                    result["audit"],
                )
    save(downstream / "fixtures.json", exports)
    save(output / "comparisons.json", {"controls": controls, "identities": cases})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "run", "compare", "profile"))
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--profile-arm", nargs=2, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.action == "run":
        run(args.output.resolve(), args.profile_arm)
    else:
        {"freeze": freeze, "compare": compare, "profile": profile}[args.action](
            args.output.resolve()
        )
