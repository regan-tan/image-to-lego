"""Run the supervised, offline V8.9 experiment against the frozen GLB."""

import argparse
import os
import subprocess
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from time import monotonic
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

from app.conversion import core
from app.conversion.geometry_first_v8 import CELL_MM
from app.conversion.v88_migration import SOURCE_SHA256
from app.conversion.v88_regional import (
    OPTIONS_PER_SEED,
    REGIONAL_SEEDS,
    _offset_options,
    regional_trials,
)
from app.conversion.v89_boundary import MAX_EXTERIOR_MM3, MAX_OUTWARD_MM, MAX_TOTAL_EXTERIOR_MM3
from app.conversion.v89_experiment import (
    DEFECT_NEIGHBORHOOD_MM,
    BoundaryDiagnostics,
    Study,
    diagnose_offset,
    run_region,
)
from app.conversion.v89_fixtures import local_fixtures, permission_fixtures
from scripts.run_geometry_first_v88 import ROOT, _fixture, _json, _migration, _write

STAGE_SECONDS = {"frozen": 120, "fixtures": 25, "regional": 170, "principal": 220}
IMAGE_WIDTH, IMAGE_HEIGHT = 1050, 600


def _peak_working_set_bytes() -> int | None:
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class ProcessMemoryCounters(ctypes.Structure):
            _fields_ = [
                ("size", wintypes.DWORD),
                ("faults", wintypes.DWORD),
                ("peak_working_set", ctypes.c_size_t),
                ("remaining_counters", ctypes.c_size_t * 7),
            ]

        get_process = ctypes.WinDLL("kernel32").GetCurrentProcess
        get_process.restype = wintypes.HANDLE
        read_memory = ctypes.WinDLL("psapi").GetProcessMemoryInfo
        read_memory.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(ProcessMemoryCounters),
            wintypes.DWORD,
        ]
        read_memory.restype = wintypes.BOOL
        counters = ProcessMemoryCounters()
        counters.size = ctypes.sizeof(counters)
        if read_memory(get_process(), ctypes.byref(counters), counters.size):
            return int(counters.peak_working_set)
    elif sys.platform in {"linux", "darwin"}:
        import resource

        multiplier = 1 if sys.platform == "darwin" else 1024
        return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss) * multiplier
    return None


def _plot(
    path: Path, title: str, cells: np.ndarray, classes: np.ndarray, legend: list[str]
) -> None:
    image = Image.new("RGB", (IMAGE_WIDTH, IMAGE_HEIGHT), "#f4f2ed")
    draw = ImageDraw.Draw(image)
    palette = ("#8f939a", "#2c7f77", "#a24d3d", "#7649a3", "#275b92")
    draw.text((24, 18), title, fill="#182023")
    for i, label in enumerate(legend):
        x = 24 + i * (IMAGE_WIDTH - 48) // len(legend)
        draw.rectangle((x, 43, x + 11, 54), fill=palette[i])
        draw.text((x + 17, 43), label, fill="#182023")
    for view, horizontal in enumerate((0, 1)):
        origin = 20 + view * (IMAGE_WIDTH // 2)
        draw.text((origin, 75), ("X / height", "Y / height")[view], fill="#182023")
        xy = (cells * CELL_MM)[:, [horizontal, 2]]
        for (x, y), code in zip(xy, classes, strict=True):
            xp, yp = origin + float(x) * 0.92, 575 - float(y) * 0.92
            draw.ellipse((xp - 1, yp - 1, xp + 2, yp + 2), fill=palette[code])
    image.save(path)


def _fixtures(args: argparse.Namespace) -> int:
    boundary, local = permission_fixtures(), local_fixtures()
    _write(args.output / "synthetic-permission-validation.json", boundary)
    _write(args.output / "synthetic-mixed-reconstruction.json", local)
    authentic_fixture_passed = _fixture(args)
    return 0 if boundary["passed"] and local["passed"] and authentic_fixture_passed else 2


def _intrusion_figure(output: Path) -> None:
    material = _json(output / "material-accounting.json")
    results = _json(output / "principal-result.json")
    matrix = _json(output / "v88-candidate-rejection-matrix.json")
    historical = sorted({tuple(clip["cell"]) for row in matrix for clip in row["protectedClips"]})
    selected = [row["seed"] for row in results["acceptedPatches"]]
    title = (
        f"V8.9 selected assembly | {material['historicProtectedOccupied']} protected cells occupied"
        f" | {material['experimentallyAuthorizedExteriorMm3']} mm3 authorized"
    )
    _plot(
        output / "boundary-intrusion.png",
        title,
        np.asarray([*historical, *selected]),
        np.asarray([0] * len(historical) + [1] * len(selected)),
        ["Hypothetical V8.8 protected clip", "V8.9 accepted patch seed"],
    )


def _summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    evaluated = [trial for row in rows for trial in row["evaluated"]]
    passed = [trial for trial in evaluated if trial["passesFrozenGates"]]
    first: Counter[str] = Counter()
    independent: Counter[str] = Counter()
    for row in rows:
        first.update(row["firstRejections"])
        independent.update(
            reason for candidate in row["candidateDiagnostics"] for reason in candidate["reasons"]
        )
    unique = sum(row["uniqueConstructedOptions"] for row in rows)
    material = sum(row["materialPasses"] for row in rows)
    mechanical = sum(row["mechanicalPasses"] for row in rows)
    return {
        "regions": len(rows),
        "generatedOperations": sum(row["generatedOperations"] for row in rows),
        "uniqueConstructedOptions": unique,
        "materialPasses": material,
        "materialPassRate": material / max(1, unique),
        "mechanicalPasses": mechanical,
        "mechanicalPassRate": mechanical / max(1, unique),
        "combinedPasses": sum(row["combinedPasses"] for row in rows),
        "firstRejections": dict(first),
        "independentRejections": dict(independent),
        "successfulMultiPartStockConfigurations": sum(
            len(candidate["reasons"]) == 0 and candidate["removedParts"] >= 2
            for row in rows
            for candidate in row["candidateDiagnostics"]
        ),
        "successfulHalfStudConfigurations": sum(
            len(candidate["reasons"]) == 0 and "half-stud" in candidate["method"]
            for row in rows
            for candidate in row["candidateDiagnostics"]
        ),
        "rayEvaluations": len(evaluated),
        "frozenGatePasses": len(passed),
        "cappedGainQuantilesMmRays": (
            np.quantile(
                [r["gainMmRays"] for r in evaluated], [0, 0.25, 0.5, 0.75, 1], axis=0
            ).tolist()
            if evaluated
            else []
        ),
        "netPiecesAcrossIndependentAcceptedTrials": sum(r["additionalParts"] for r in passed),
    }


def _regional(args: argparse.Namespace, source: bytes) -> int:
    started_stage = monotonic()
    output = args.output
    state, canonical = (
        _json(args.baseline / name) for name in ("run-state.json", "canonical-lego-model.json")
    )
    saved = _json(args.v88 / "regional-ablation.json")
    replay = regional_trials(
        source,
        args.baseline,
        {
            "state": state,
            "canonical": canonical,
            "grid": core.GridSize(**state["grid"]),
        },
    )
    # JSON normalizes tuple-valued fields. Historical quantities and trial order
    # must agree exactly. Floating-point scores use the frozen absolute tolerance.
    _write(output / "v88-regional-replay.json", replay)
    reproduced = _json(output / "v88-regional-replay.json")
    for old, new in zip(saved["trials"], reproduced["trials"], strict=True):
        for field in (
            "seed",
            "missingShell",
            "arm",
            "generated",
            "offsetRejections",
            "mechanicallyAndMaterialFeasible",
            "uprightRejections",
            "matchingPlateSwaps",
        ):
            if old[field] != new[field]:
                raise ValueError(f"V8.8 replay diverged at {old['seed']} / {old['arm']} / {field}.")
        for a, b in zip(old["evaluated"], new["evaluated"], strict=True):
            for key in ("gainMmRays", "physicalDepthGainMmRays", "rankingCriteria"):
                if a[key] is None and b[key] is None:
                    continue
                np.testing.assert_allclose(a[key], b[key], rtol=0, atol=1e-6)
            for key in (
                "method",
                "upright",
                "offsetLdu",
                "removed",
                "missingRayChange",
                "excessRayChange",
                "changedRays",
                "passesFrozenGates",
            ):
                if a[key] != b[key]:
                    raise ValueError(f"V8.8 evaluated configuration diverged for {key}.")
    study = Study.load(source, args.baseline, state, canonical)
    seeds = study.seeds()
    old_regions = [r for r in saved["trials"] if r["arm"] == "rankedWithHalfStud"]
    if [list(cell) for cell, _ in seeds[:REGIONAL_SEEDS]] != [r["seed"] for r in old_regions]:
        raise ValueError("The regenerated historical region order differs.")
    _write(
        output / "region-selection.json",
        {
            "criterion": "V8.7 frozen error rankings, distinct seeds in original order",
            "historical": seeds[:REGIONAL_SEEDS],
            "holdout": seeds[REGIONAL_SEEDS:],
        },
    )
    diagnostic = BoundaryDiagnostics(study.source)
    cells = study.boundary["cells"]
    defect_distance = np.concatenate(
        [
            diagnostic.defect_distance((cells[start : start + 512] + 0.5) * CELL_MM)
            for start in range(0, len(cells), 512)
        ]
    )
    confidence = study.boundary["evidence_class"]
    near_defect = defect_distance <= DEFECT_NEIGHBORHOOD_MM
    _write(
        output / "boundary-classification.json",
        {
            "certificate": diagnostic.certificate,
            "signedClassification": "all unknown",
            "archiveSummary": _json(args.baseline / "boundary-evidence.json"),
            "sourceTopology": study.source.metadata["topology"],
            "diagnosticRebuiltEdges": diagnostic.defect_counts,
            "indexedCells": len(cells),
            "locallyCoherentVisibleCrossingCells": int((confidence == 3).sum()),
            "orientationDisagreementCells": int((confidence == 4).sum()),
            "within8MmOfOpenOrNonManifoldEdge": int(near_defect.sum()),
            "openingIntent": "unclassified. Historical protection applies to every excluded cell.",
            "maxOutwardMm": MAX_OUTWARD_MM,
            "maxExteriorPerBodyMm3": MAX_EXTERIOR_MM3,
            "maxTotalExteriorMm3": MAX_TOTAL_EXTERIOR_MM3,
        },
    )
    np.savez_compressed(
        output / "boundary-local-diagnostics.npz",
        cells=cells,
        archived_confidence=confidence,
        defect_distance_mm=defect_distance,
        inside_outside_unknown=study.boundary["inside_outside_unknown"],
    )
    _plot(
        output / "boundary-confidence.png",
        "V8.9 unsigned surface evidence | side unknown",
        cells,
        np.where(near_defect, 2, np.where(confidence == 3, 1, 0)),
        ["Uncertain evidence", "Coherent visible crossing", "Near topology defect"],
    )
    matrix = []
    for cell, missing in seeds[:REGIONAL_SEEDS]:
        for option in _offset_options(cell) if missing else ():
            matrix.append(diagnose_offset(study, option, diagnostic, cell, len(matrix) + 1))
    if len(matrix) != 48:
        raise ValueError("Expected all 48 original physical candidates.")
    _write(output / "v88-candidate-rejection-matrix.json", matrix)
    _write(
        output / "v88-rejection-replay-report.json",
        {
            "v88RegionalOutcomesReproduced": True,
            "historicalRegions": len(old_regions),
            "candidates": len(matrix),
            "firstReasons": dict(Counter(r["firstV88Rejection"] for r in matrix)),
            "independentReasons": dict(
                Counter(reason for r in matrix for reason in r["independentReasons"])
            ),
            "hypotheticalFrozenFidelityPasses": sum(
                r["hypothetical"]["passesFrozenGates"] for r in matrix
            ),
            "nearestPointProbes": diagnostic.queries,
            "distanceAabbTests": diagnostic.pair_tests,
        },
    )
    _plot(
        output / "v88-rejection-map.png",
        "V8.8 proposed half-stud cap positions | none installed",
        np.asarray([r["physicalPoses"][1]["pose"]["translation"] for r in matrix]) * 0.4 / CELL_MM,
        np.asarray([2 if r["mixedEvidence"]["body_collisions"] else 1 for r in matrix]),
        ["Reserved", "Other rejection", "Nominal body collision"],
    )
    arm_regions: dict[str, list[dict[str, Any]]] = {"A": [], "B": []}
    arm_seconds = dict.fromkeys(arm_regions, 0.0)
    for cell, missing in seeds:
        for key, expanded in (("A", False), ("B", True)):
            started = monotonic()
            row, _ = run_region(study, cell, missing, expanded=expanded)
            seconds = monotonic() - started
            row["seconds"] = seconds
            arm_seconds[key] += seconds
            arm_regions[key].append(row)
    for control, old in zip(arm_regions["A"][:REGIONAL_SEEDS], old_regions, strict=True):
        if control["combinedPasses"] != old["mechanicallyAndMaterialFeasible"]:
            raise ValueError("V8.9 arm A changed the historical feasibility control.")
    holdout = {key: rows[REGIONAL_SEEDS:] for key, rows in arm_regions.items()}
    historical = {key: rows[:REGIONAL_SEEDS] for key, rows in arm_regions.items()}
    gate = {
        "status": "gated",
        "reason": diagnostic.certificate,
        "generatedOperations": 0,
        "rayEvaluations": 0,
    }
    for name, cohort in (
        ("regional-ablation.json", historical),
        ("previously-untested-regions.json", holdout),
    ):
        _write(
            output / name,
            {
                "candidateBudgetPerRegion": OPTIONS_PER_SEED,
                "rayBudgetPerRegion": 3,
                "armDescriptions": {
                    "A": "strict / restricted",
                    "B": "strict / joint",
                    "C": "experimental / restricted",
                    "D": "experimental / joint",
                },
                "arms": {
                    **{
                        key: {"status": "evaluated", "summary": _summary(rows), "regions": rows}
                        for key, rows in cohort.items()
                    },
                    "C": gate,
                    "D": gate,
                },
                "totalArmSecondsBothCohorts": arm_seconds,
            },
        )
    opportunities = [
        {"seed": b["seed"], "missingShell": b["missingShell"], "trial": trial}
        for a, b in zip(arm_regions["A"], arm_regions["B"], strict=True)
        for trial in b["evaluated"]
        if trial["method"] == "joint upright"
        and trial["passesFrozenGates"]
        and trial["gainMmRays"][1] > 0
        and trial["weightedGainPerAdditionalPart"]
        > max(
            (r["weightedGainPerAdditionalPart"] for r in a["evaluated"] if r["passesFrozenGates"]),
            default=0,
        )
        + 1e-6
    ]
    _write(output / "principal-opportunities.json", opportunities)
    _write(
        output / "regional-resources.json",
        {
            "wallSeconds": monotonic() - started_stage,
            "peakWorkingSetBytes": _peak_working_set_bytes(),
            "nearestPointProbes": diagnostic.queries,
            "triangleAabbTests": diagnostic.pair_tests,
            "armWallSeconds": arm_seconds,
        },
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--baseline", type=Path, default=ROOT / "artifacts/v8/human-bust-64-v87")
    parser.add_argument("--previous", type=Path, default=ROOT / "artifacts/v8/human-bust-64-v86")
    parser.add_argument("--v88", type=Path, default=ROOT / "artifacts/v8/human-bust-64-v88")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/v8/human-bust-64-v89")
    parser.add_argument("--ldraw-root", type=Path, default=ROOT / "part_geometry/ldraw_source")
    parser.add_argument("--stage", choices=tuple(STAGE_SECONDS), help=argparse.SUPPRESS)
    parser.add_argument(
        "--resume-principal",
        action="store_true",
        help="Revalidate a saved principal checkpoint and refresh its exports.",
    )
    args = parser.parse_args()
    output = args.output.resolve()
    for old in (args.baseline.resolve(), args.previous.resolve(), args.v88.resolve()):
        if old.is_relative_to(output) or output.is_relative_to(old):
            parser.error("The output directory must be separate from all historical inputs.")
    if args.source.resolve().is_relative_to(output):
        parser.error("The source input must be separate from output.")
    output.mkdir(parents=True, exist_ok=True)
    if args.stage:
        if args.stage == "fixtures":
            return _fixtures(args)
        if args.source.stat().st_size > core.MAX_INPUT_BYTES:
            raise ValueError("Source exceeds configured byte limit.")
        source = args.source.read_bytes()
        if sha256(source).hexdigest() != SOURCE_SHA256:
            raise ValueError("Source differs from the frozen fixture.")
        if args.stage == "frozen":
            return 0 if _migration(args) else 2
        if args.stage == "regional":
            return _regional(args, source)
        from scripts.v89_principal import run_principal

        return run_principal(args, source)
    if any(output.iterdir()) and not args.resume_principal:
        parser.error("Choose an empty output directory so an earlier checkpoint stays intact.")
    state: dict[str, Any] = {
        "selectedAssembly": "V8.7",
        "stageDeadlinesSeconds": STAGE_SECONDS,
        "peakMemoryBytes": None,
        "stages": {},
    }
    stages = STAGE_SECONDS
    if args.resume_principal:
        state = _json(output / "run-state.json")
        required = ("frozen", "fixtures", "regional")
        if any(state["stages"].get(key, {}).get("status") != "passed" for key in required):
            parser.error("Principal resume requires completed frozen, fixture and regional stages.")
        if state["stages"].get("principal", {}).get("status") not in {
            "failed",
            "deadline exceeded",
            "passed",
        }:
            parser.error("A previous principal attempt is required.")
        manifest = _json(output / "artifact-manifest.json")
        for name in (
            "fidelity-metrics.json",
            "principal-opportunities.json",
            "region-selection.json",
            "principal-checkpoint.json",
        ):
            if name == "principal-checkpoint.json" and not (output / name).is_file():
                continue
            if sha256((output / name).read_bytes()).hexdigest() != manifest[name]["sha256"]:
                parser.error(f"Principal input differs from the saved manifest: {name}")
        state.setdefault("previousRunDurationsSeconds", []).append(state.pop("seconds"))
        earlier_attempt = state.pop("previousPrincipalAttempt", None)
        previous = state.setdefault("previousPrincipalAttempts", [])
        if earlier_attempt:
            previous.append(earlier_attempt)
        previous.append(state["stages"].pop("principal"))
        stages = {"principal": STAGE_SECONDS["principal"]}
    started_run = monotonic()
    for stage, limit in stages.items():
        if stage in {"regional", "principal"} and any(
            result["status"] != "passed" for result in state["stages"].values()
        ):
            state["stages"][stage] = {"status": "gated by preceding stage"}
            continue
        if stage == "principal" and not _json(output / "principal-opportunities.json"):
            state["stages"][stage] = {
                "status": "gated",
                "reason": "No joint option improved on its strict control and reduced head loss.",
            }
            continue
        began = monotonic()
        state["stages"][stage] = {"status": "running"}
        _write(output / "run-state.json", state)
        env = {**os.environ, "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"}
        log_name = (
            f"{stage}-retry-{len(state['previousPrincipalAttempts'])}.log"
            if args.resume_principal
            else f"{stage}.log"
        )
        with (output / log_name).open("w", encoding="utf-8") as log:
            try:
                result = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "scripts.run_geometry_first_v89",
                        *sys.argv[1:],
                        "--stage",
                        stage,
                    ],
                    check=False,
                    timeout=limit,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    env=env,
                )
                status = {0: "passed", 2: "validation gate failed"}.get(result.returncode, "failed")
            except subprocess.TimeoutExpired:
                status = "deadline exceeded"
        state["stages"][stage] = {"status": status, "seconds": round(monotonic() - began, 3)}
        _write(output / "run-state.json", state)
    if (output / "principal-result.json").is_file():
        state["selectedAssembly"] = _json(output / "principal-result.json")["selectedAssembly"]
        if (
            state["selectedAssembly"] == "V8.9"
            and state["stages"]["principal"]["status"] == "passed"
        ):
            _intrusion_figure(output)
    state["seconds"] = round(monotonic() - started_run, 3)
    _write(output / "run-state.json", state)
    _write(
        output / "artifact-manifest.json",
        {
            item.relative_to(output).as_posix(): {
                "sha256": sha256(item.read_bytes()).hexdigest(),
                "bytes": item.stat().st_size,
            }
            for item in sorted(output.rglob("*"))
            if item.is_file() and item != output / "artifact-manifest.json"
        },
    )
    return 0 if state["stages"]["principal"]["status"] in {"passed", "gated"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
