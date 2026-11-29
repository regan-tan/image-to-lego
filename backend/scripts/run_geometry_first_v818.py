"""Supervise the offline V8.18 multi-source reconstruction benchmark."""

import argparse
import os
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path
from time import monotonic
from typing import Any

from app.conversion.v813_coverage import center_occupancy
from scripts.run_geometry_first_v88 import _json, _write
from scripts.run_geometry_first_v810 import ROOT, _working_set, digest
from scripts.run_geometry_first_v812 import PEAK_MEMORY_LIMIT, check_memory
from scripts.run_geometry_first_v813 import verify_manifest
from scripts.run_geometry_first_v815 import demand_for
from scripts.run_geometry_first_v816 import graph_stage, start
from scripts.run_geometry_first_v817 import preflight, probe_pairs
from scripts.v817_evidence import catalogue

ARCHIVES = ROOT / "artifacts/v8"
STAGES = {
    "diagnosis": 220,
    "freeze": 220,
    "bust": 270,
    "resolution": 250,
    "duck": 155,
    "mansion": 155,
    "cylinder": 155,
    "visuals": 145,
}
REGIONAL_STAGES = {"bust", "duck", "mansion", "cylinder"}
MAX_REGIONAL_ATTEMPTS = 3
PROCESS_CLEANUP_SECONDS = 12


def diagnosis(args: argparse.Namespace) -> None:
    files = verify_manifest(args.lateral)
    preflight(args)
    graph_stage(args)
    graph = _json(args.output / "construction-dependency-graph.json")
    previous = _json(args.diagnostic / "construction-dependency-graph.json")
    if graph != previous:
        raise ValueError("Independent reconstruction of the V8.16 witness graph differs.")
    summary = _json(args.output / "dependency-summary.json")
    intrinsic = _json(args.output / "intrinsic-four-cells.json")["cells"]
    missing = summary["screenedAdaptiveOmissions"]
    with_witness = summary["cellsWithWitness"]
    if (missing, len(intrinsic), with_witness) != (943, 4, 652):
        raise ValueError("Frozen omissions, witnesses or intrinsic count changed.")
    demand = demand_for(args)
    index, foundation = start(args, demand)
    _, palette = catalogue(args.studio)
    occupied = center_occupancy(index)
    outcomes: Counter[str] = Counter()
    for row in _json(args.lateral / "regional-comparison.json"):
        current = probe_pairs(
            args, index, foundation, demand, tuple(row["seed"]), palette, occupied
        )
        for key in ("4070/3005", "87087/3005"):
            if current[key]["counts"] != row["ArmCLateral"][key]["counts"]:
                raise ValueError("V8.17 lateral rejection counts differ.")
            outcomes.update(current[key]["counts"])
    if outcomes["strictMaterialPass"] != 21 or outcomes["accepted regional comparison"]:
        raise ValueError("Frozen V8.17 rejection replay changed.")
    _write(
        args.output / "diagnosis.json",
        {
            "adaptiveOmissions": missing,
            "optimisticUprightRoutes": missing - len(intrinsic),
            "boundedDependencyWitnesses": with_witness,
            "optimisticWithoutBoundedWitness": missing - len(intrinsic) - with_witness,
            "intrinsicCells": [row["cell"] for row in intrinsic],
            "v817VerifiedManifestEntries": files,
            "v817LateralReplay": dict(outcomes),
            "v816WitnessGraphExact": True,
            "evidenceScope": "Individual routes may overlap and do not certify joint feasibility.",
        },
    )


def run_stage(args: argparse.Namespace, stage: str) -> None:
    if stage == "diagnosis":
        diagnosis(args)
        return
    from scripts import v818_benchmark

    if stage == "freeze":
        v818_benchmark.freeze(args)
    elif stage == "resolution":
        v818_benchmark.resolution(args)
    elif stage == "visuals":
        v818_benchmark.visuals(args)
    else:
        v818_benchmark.regional_case(args, stage)


def manifest(output: Path) -> None:
    path = output / "artifact-manifest.json"
    _write(
        path,
        {
            p.relative_to(output).as_posix(): {"bytes": p.stat().st_size, "sha256": digest(p)}
            for p in sorted(output.rglob("*"))
            if p.is_file() and p != path and p.suffix != ".tmp"
        },
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--studio", type=Path, default=Path("C:/Program Files/Studio 2.0"))
    parser.add_argument("--stage", choices=tuple(STAGES), help=argparse.SUPPRESS)
    parser.add_argument(
        "--resume", action="store_true", help="Reuse passed stages and preserve failed attempts."
    )
    args = parser.parse_args()
    args.source, args.output, args.studio = (
        p.resolve() for p in (args.source, args.output, args.studio)
    )
    args.width = 64
    args.baseline = ARCHIVES / "human-bust-64-v89"
    args.history = ARCHIVES / "human-bust-64-v87"
    args.adaptive = ARCHIVES / "human-bust-64-v812"
    args.previous = ARCHIVES / "human-bust-64-v815"
    args.diagnostic = ARCHIVES / "human-bust-64-v816"
    args.lateral = ARCHIVES / "human-bust-64-v817"
    args.ldraw = ROOT / "part_geometry/ldraw_source"
    for path in (
        args.source,
        args.baseline,
        args.history,
        args.adaptive,
        args.previous,
        args.diagnostic,
        args.lateral,
        args.studio,
        args.ldraw,
    ):
        if args.output == path or path in args.output.parents or args.output in path.parents:
            parser.error("Use a separate experimental output directory.")
    state_path = args.output / "run-state.json"
    if args.stage:
        if _json(state_path)["stages"].get(args.stage, {}).get("status") != "running":
            parser.error("A supervisor must mark the stage running.")
        t = monotonic()
        try:
            run_stage(args, args.stage)
            check_memory()
        finally:
            _write(
                args.output / f"{args.stage}-resources.json",
                {"seconds": monotonic() - t, "peakWorkingSetBytes": _working_set()},
            )
        return 0
    args.output.mkdir(parents=True, exist_ok=True)
    if args.resume:
        verify_manifest(args.output)
        state = _json(state_path)
        if digest(args.source) != state["sourceSha256"]:
            parser.error("Resume requires the same source.")
        if any(
            s["status"] != "passed"
            and (name not in REGIONAL_STAGES or s["status"] != "deadline reached")
            for name, s in state["stages"].items()
        ):
            parser.error("Use a separate directory after a failed stage to preserve its evidence.")
    else:
        if any(args.output.iterdir()):
            parser.error("Use an empty output directory.")
        state = {"stages": {}, "selected": "V8.9", "sourceSha256": digest(args.source)}
    state.update(status="running", deadlinesSeconds=STAGES, memoryCheckpointBytes=PEAK_MEMORY_LIMIT)
    for stage, limit in STAGES.items():
        if state["stages"].get(stage, {}).get("status") == "passed":
            continue
        if supervise(args, state, stage, limit) != "passed":
            break
    state["status"] = (
        "finished"
        if len(state["stages"]) == len(STAGES)
        and all(s["status"] == "passed" for s in state["stages"].values())
        else "partial"
    )
    _write(state_path, state)
    manifest(args.output)
    return 0 if state["status"] == "finished" else 1


def supervise(args: argparse.Namespace, state: dict[str, Any], stage: str, limit: int) -> str:
    log_path = args.output / f"{stage}.log"
    resource = args.output / f"{stage}-resources.json"
    attempts = state.setdefault("earlierAttempts", {}).setdefault(stage, [])
    pending = state["stages"].get(stage)
    ledger = args.output / stage / "regional-ledger.json"
    maximum = MAX_REGIONAL_ATTEMPTS if stage in REGIONAL_STAGES else 1
    while len(attempts) < maximum:
        if pending is not None:
            if pending["status"] != "deadline reached" or stage not in REGIONAL_STAGES:
                return str(pending["status"])
            target = args.output / "attempts" / f"{stage}-{len(attempts) + 1}"
            target.mkdir(parents=True, exist_ok=True)
            for file in (log_path, resource):
                if file.exists():
                    file.replace(target / file.name)
            if ledger.exists():
                shutil.copyfile(ledger, target / ledger.name)
            attempts.append(pending)
            if len(attempts) == maximum:
                return "deadline reached"
        state["stages"][stage] = {"status": "running"}
        _write(args.output / "run-state.json", state)
        t = monotonic()
        with log_path.open("x", encoding="utf-8") as log:
            try:
                child = subprocess.Popen(
                    [
                        sys.executable,
                        "-B",
                        "-m",
                        "scripts.run_geometry_first_v818",
                        str(args.source),
                        "--output",
                        str(args.output),
                        "--studio",
                        str(args.studio),
                        "--stage",
                        stage,
                    ],
                    stdout=log,
                    stderr=subprocess.STDOUT,
                )
                exit_code = child.wait(timeout=limit)
                status = "passed" if not exit_code else f"failed ({exit_code})"
            except subprocess.TimeoutExpired as deadline:
                # On Windows a .venv executable can launch another Python
                # process that still owns the log and output after the shim exits.
                if os.name == "nt":
                    stopped = subprocess.run(
                        ["taskkill", "/PID", str(child.pid), "/T", "/F"],
                        stdout=log,
                        stderr=subprocess.STDOUT,
                        timeout=PROCESS_CLEANUP_SECONDS,
                        check=False,
                    )
                    if stopped.returncode and child.poll() is None:
                        raise RuntimeError(
                            "Could not stop the timed-out Python process tree."
                        ) from deadline
                else:
                    child.kill()
                child.wait(timeout=PROCESS_CLEANUP_SECONDS)
                status = "deadline reached"
        pending = {
            "status": status,
            "supervisorWallSeconds": monotonic() - t,
            **(_json(resource) if resource.exists() else {}),
        }
        state["stages"][stage] = pending
        _write(args.output / "run-state.json", state)
        if status != "deadline reached" or stage not in REGIONAL_STAGES or not ledger.is_file():
            return status
    return "deadline reached"


if __name__ == "__main__":
    raise SystemExit(main())
