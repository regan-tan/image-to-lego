"""Run the prospectively frozen M12C.6B offline comparison."""

import argparse
import json
import subprocess
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from time import monotonic
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

from app.conversion import iterative_reconstruction as engine
from app.conversion import specialised_reconstruction as special
from app.conversion.core import Axis, BrickPlacement
from app.conversion.experimental_assembly import (
    REVIEWED_IDS,
    Assembly,
    Budgets,
    HistoricalProtection,
    Work,
    WorkLimit,
    geometry,
    permissions,
)
from app.conversion.geometry_first_v8 import prepare_source
from app.conversion.ldraw_importer import referenced_source_files
from app.conversion.packing_v8 import structural_parts
from app.conversion.part_catalogue import ALL_PARTS, PART_BY_ID
from app.conversion.part_coordinates import ldraw_source_frame, visual_offset
from app.conversion.v8_visuals import Frame, camera_for, rasterize
from app.conversion.v83_mechanics import AssemblyIndex
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY, verified
from app.conversion.v83_refinement import MIN_CHANGED_RAYS, MIN_GEOMETRY_RAY_GAIN_MM, _loss
from app.conversion.v83_surface import ORTHOGRAPHIC_VIEWS, View
from app.conversion.v84_reconstruction import RAY_DEPTH_NOISE_MM, _rectangular_shapes
from app.conversion.v85_foundation import FOUNDATION_HEIGHT, Foundation, lift, validate_foundation
from app.conversion.v88_pose import adapt_legacy
from scripts.prepare_independent_baseline import inherited_registry, select_regions
from scripts.qualify_catalogue_12c6a import OUTPUT as SYNTHETIC
from scripts.qualify_catalogue_12c6a import frames, peak_working_set
from scripts.replay_independent_baseline import replay
from scripts.run_catalogue_12b2 import ROOT, decode, json_bytes
from scripts.run_catalogue_milestone_5a import authentic_mesh
from scripts.run_catalogue_milestone_6ap2_baseline import decode as decode_baseline
from scripts.run_catalogue_milestone_6ap2_pilot import evaluate
from scripts.run_geometry_first_v88 import _canonical

CATALOGUE = ROOT / "artifacts/catalog-expansion"
OUTPUT = SYNTHETIC.parent / "m12c6b"
MODELS = ("avocado", "lantern", "BoomBox")
SENTINEL = "6141"
R0 = ("54200", "3039", "3298", "4032", "93606", "24299", "24307", "3037", "93273", "88930")
NEW = ("3747b", "98138")
ARMS = {"R0": R0, "R1": R0 + NEW[:1], "R2": R0 + NEW[1:], "R3": R0 + NEW}
COLOUR = "black"
DEPTH_ERROR_MM = 10  # Same fixed display scale as the M12C.6A sentinel.
COMPLETE = {"regions exhausted"}
SCORING_REJECTIONS = {
    "existing selection policy",
    "better local arrangement",
    "global fidelity regression",
    "cycle or duplicate transaction",
}


@dataclass
class Inputs:
    parts: tuple[BrickPlacement, ...]
    allowed: np.ndarray
    historical: HistoricalProtection | None
    regions: tuple[tuple[tuple[int, int, int], bool], ...]
    groups: tuple[dict[str, View], ...]
    foundation: frozenset[int]


def read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path: Path, value: object) -> None:
    with path.open("xb") as file:
        file.write(json_bytes(value))


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def verify(path: Path, expected: str) -> None:
    if digest(path) != expected:
        raise ValueError(f"Hash mismatch: {path}")


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=ROOT)


def hashes(files: list[Path], base: Path) -> dict[str, str]:
    return {file.relative_to(base).as_posix(): digest(file) for file in sorted(files)}


def verify_many(base: Path, pins: dict[str, str]) -> None:
    for name, expected in pins.items():
        verify(base / name, expected)


def history() -> dict[str, Any]:
    batches = []
    for milestone in ("milestone-12a", "milestone-12b", "milestone-12c"):
        for manifest in sorted((CATALOGUE / milestone).rglob("evidence-sha256.json")):
            if manifest.parent.name.startswith("m12c6b"):
                continue
            pins = read(manifest)
            verify_many(manifest.parent, pins)
            batches.append(
                {
                    "path": manifest.relative_to(ROOT).as_posix(),
                    "sha256": digest(manifest),
                    "entries": len(pins),
                }
            )
    c6a = next(row for row in batches if row["path"].endswith("/m12c6a/evidence-sha256.json"))
    if c6a["entries"] != 935:
        raise ValueError("Unexpected M12C.6A seal size")
    prior = read(CATALOGUE / "milestone-12b/m12b4/historical-integrity.json")
    for pins in prior["retainedHistoricalEvidence"].values():
        verify_many(ROOT, pins)
    before = read(SYNTHETIC.parent / "m12c5/historical-tree.json")
    verify_many(ROOT, before)
    freeze = CATALOGUE / "milestone-11a/m11a2/execution-freeze.json"
    prior_m11 = read(SYNTHETIC / "checkpoint-replay/integrity-and-qualification.json")
    if digest(freeze) != prior_m11["freezeSha256"]:
        raise ValueError("M11A execution freeze differs")
    differing = {
        name: {"frozenSha256": expected, "currentSha256": digest(ROOT / name)}
        for name, expected in read(freeze)["files"].items()
        if digest(ROOT / name) != expected
    }
    if set(differing) != set(prior_m11["freezeMismatches"]):
        raise ValueError("Unexpected M11A execution-file drift")
    assets = list((ROOT / "backend/app/conversion/part_geometry_assets").glob("*.json"))
    if (len(assets), len(ALL_PARTS), len(REVIEWED_IDS)) != (53, 53, 47):
        raise ValueError("Catalogue checkpoint counts differ")
    source = ROOT / "part_geometry/ldraw_source"
    source_files = set()
    for asset in assets:
        source_files.update(
            referenced_source_files(source, ldraw_source_frame(asset.stem).ldraw_id + ".dat")
        )
    return {
        "evidenceSeals": batches,
        "m11aExecutionFreezeSha256": digest(freeze),
        "m11aCodeDrift": differing,
        "m12bRetainedCounts": {
            key: len(pins) for key, pins in prior["retainedHistoricalEvidence"].items()
        },
        "m12c5HistoricalTreeCount": len(before),
        "authoredAssets": hashes(assets, ROOT),
        "sourceClosures": hashes(list(source_files), ROOT),
        "explicitAssemblyIdentities": sorted(REVIEWED_IDS),
    }


def working_tree() -> dict[str, Any]:
    rows = git("status", "--porcelain=v1", "-z", "--untracked-files=all").decode().split("\0")
    return {
        "head": git("rev-parse", "HEAD").decode().strip(),
        "branch": git("branch", "--show-current").decode().strip(),
        "aheadBehind": git("rev-list", "--left-right", "--count", "HEAD...@{upstream}")
        .decode()
        .split(),
        "files": {
            row[3:]: {"status": row[:2], "sha256": digest(ROOT / row[3:])} for row in rows if row
        },
    }


def real_inputs(folder: Path) -> Inputs:
    stock = read(folder / "stock.json")
    subject = tuple(map(decode_baseline, stock["subject"]))
    foundation = tuple(map(decode_baseline, stock["foundation"]))
    parts = tuple(lift(p, FOUNDATION_HEIGHT) for p in subject) + foundation
    with np.load(folder / "masks.npz", allow_pickle=False) as masks:
        permission, cavity, base = masks["permission"], masks["cavity"], masks["foundation"]
    allowed = np.zeros((*base.shape[:2], permission.shape[2] + FOUNDATION_HEIGHT), bool)
    allowed[: permission.shape[0], : permission.shape[1], FOUNDATION_HEIGHT:] = permission
    allowed[:, :, :FOUNDATION_HEIGHT] = base
    saved = frozenset(
        (owner, stud, tuple(cell)) for owner, stud, cell in read(folder / "exceptions.json")
    )
    result = read(folder / "result.json")
    evidence = read(folder / "evidence.json")
    regions = tuple(
        ((x, y, z + FOUNDATION_HEIGHT), row["missing"])
        for row in evidence["regions"]
        for x, y, z in [row["seed"]]
    )
    groups: tuple[dict[str, View], ...] = ({}, {}, {}, {})
    with np.load(folder / "source-frames.npz", allow_pickle=False) as archive:
        for row in evidence["cameras"]:
            key = row["key"]
            group_index = 3 if key.startswith("whole-") else int(key.split("-")[1])
            view_name = key.split("-", 1 if group_index == 3 else 2)[-1]
            axes = ORTHOGRAPHIC_VIEWS[view_name]
            camera = camera_for(np.asarray(row["boundsMm"]), axes, row["size"])
            if (
                camera.center.tolist(),
                camera.basis.tolist(),
                camera.pixels_per_mm,
                camera.distance,
            ) != (row["center"], row["basis"], row["pixelsPerMm"], row["distance"]):
                raise ValueError(f"Saved camera differs: {key}")
            frame = Frame(*(archive[f"{key}-{kind}"] for kind in ("depth", "face", "weights")))
            groups[group_index][key] = View(camera, frame, frame)
    if result["regions"] != evidence["regions"]:
        raise ValueError("Region record mismatch")
    return Inputs(
        parts,
        allowed,
        HistoricalProtection.create(cavity, parts, saved),
        regions,
        groups,
        frozenset(range(len(subject), len(parts))),
    )


def baseline_audit(folder: Path, inputs: Inputs, cap: int, historical_offsets: dict) -> dict:
    result = read(folder / "result.json")
    evidence = read(folder / "evidence.json")
    source = prepare_source((folder / "original.glb").read_bytes(), up_axis=Axis.Y, width_studs=32)
    if source.metadata != result["source"] or result["status"] != "eligible":
        raise ValueError("Source preparation or archived eligibility differs")
    with np.load(folder / "source-geometry.npz", allow_pickle=False) as geom:
        if not (
            np.array_equal(source.vertices_mm, geom["vertices"])
            and np.array_equal(source.faces, geom["faces"])
        ):
            raise ValueError("Canonical source vertices or faces differ")
    parts = inputs.parts
    canonical = _canonical(tuple(adapt_legacy(p, p.color_id or "ldraw:71") for p in parts), True)
    if json.loads(json.dumps(canonical)) != read(folder / "canonical-poses.json"):
        raise ValueError("Canonical assembly poses differ")
    verify(folder / "canonical-poses.json", result["poseSha256"])
    verify(folder / "masks.npz", result["maskSha256"])
    if (len(parts), len(inputs.foundation), dict(Counter(p.brick_type.part_id for p in parts))) != (
        result["partCount"],
        result["foundationParts"],
        result["inventory"],
    ):
        raise ValueError("Starting part count or inventory differs")
    for part_id in result["inventory"]:
        if visual_offset(part_id) != tuple(historical_offsets.get(part_id, (0, 0, 0))):
            raise ValueError(f"Baseline visual offset differs: {part_id}")
    stock = read(folder / "stock.json")
    subject = tuple(map(decode_baseline, stock["subject"]))
    foundation = tuple(map(decode_baseline, stock["foundation"]))
    history_contract = inputs.historical
    if history_contract is None:
        raise ValueError("Missing historical protection")
    with np.load(folder / "masks.npz", allow_pickle=False) as masks:
        validate_foundation(
            AssemblyIndex.build(subject, masks["permission"], expanded=True),
            Foundation(foundation, masks["foundation"], {}, 0),
            cap,
        )
        if history_contract.exceptions != inherited_registry(parts, len(subject), masks["cavity"]):
            raise ValueError("Exact original exception membership differs")
    work = Work()
    state = Assembly.build(
        parts, inputs.allowed, frozenset(), cap, work, historical=history_contract
    )
    independent = Work()
    state.audit(cap, independent)
    if len(state.groups) != 1 or len(state.grounded) != len(parts):
        raise ValueError("Baseline must be one grounded assembly")
    with np.load(folder / "region-candidates.npz", allow_pickle=False) as archive:
        if select_regions(archive["scores"]) != [
            {k: row[k] for k in ("seed", "missing", "priorityMm")} for row in evidence["regions"]
        ]:
            raise ValueError("Frozen deterministic region selection differs")
    verify(folder / "source-frames.npz", evidence["framesSha256"])
    mesh = source.vertices_mm[source.faces] + (0.0, 0.0, FOUNDATION_HEIGHT * 3.2)
    with np.load(folder / "source-frames.npz", allow_pickle=False) as archive:
        keys = set()
        for group in inputs.groups:
            for key, view in group.items():
                rebuilt = rasterize(mesh, view.camera)
                for kind in ("depth", "face", "weights", "visible"):
                    name = f"{key}-{kind}"
                    keys.add(name)
                    if not np.array_equal(getattr(rebuilt, kind), archive[name]):
                        raise ValueError(f"Independent source reraster differs: {name}")
        if keys != set(archive.files) or len(keys) != 80:
            raise ValueError("Historical frame inventory differs")
    fidelity = evaluate(parts, inputs.groups)
    if fidelity != evidence["metrics"]:
        raise ValueError("Historical authored or nominal baseline metrics differ")
    return {
        "status": "eligible",
        "foundationOwners": sorted(inputs.foundation),
        "inventory": result["inventory"],
        "partCount": len(parts),
        "placements": [engine.pose_record(p) for p in parts],
        "exceptions": sorted(history_contract.exceptions),
        "edges": sorted(state.edges),
        "grounded": sorted(state.grounded),
        "auditWork": dict(independent.counts),
        "fidelity": fidelity,
        "exactRerasteredViews": len(keys) // 4,
    }


def sentinel_inputs(folder: Path, target: dict) -> Inputs:
    with np.load(folder / "6141-source.npz", allow_pickle=False) as archive:
        mesh, allowed = archive["mesh"], archive["allowed"]
        groups, record = frames(mesh, target["bounds"])
        for group in groups:
            for key, view in group.items():
                for kind in ("depth", "face", "weights"):
                    if not np.array_equal(getattr(view.source, kind), archive[f"{key}-{kind}"]):
                        raise ValueError(f"Sentinel source frame differs: {key}-{kind}")
    if record != target["frames"] or np.argwhere(allowed).tolist() != target["allowed"]:
        raise ValueError("Sentinel source or mask differs")
    if sha256(mesh.tobytes()).hexdigest() != target["sourceSha256"]:
        raise ValueError("Sentinel mesh differs")
    parts = tuple(map(decode, target["poses"]))
    retained = tuple(map(decode, target["retained"]))
    return Inputs(
        parts,
        allowed,
        None,
        ((tuple(target["seed"]), False),),
        groups,
        frozenset(i for i, p in enumerate(parts) if p in retained),
    )


def opportunity(
    inputs: Inputs, limits: special.Limits, budgets: Budgets, *, screening: bool
) -> list:
    """Baseline-only regional permission opportunity, before support planning."""
    report = []
    for seed, missing in inputs.regions:
        work = Work(budgets)
        admission = special.Admission(frozenset(NEW), m12c=True)
        poses = (
            engine.enumerate_screening_poses(seed, missing, admission, COLOUR, limits, work)
            if screening
            else special.candidates_near(seed, missing, admission, COLOUR, limits)
        )
        by_identity: dict[str, Counter[str]] = {key: Counter() for key in NEW}
        for p in poses:
            counts = by_identity[p.brick_type.part_id]
            counts["enumerated"] += 1
            try:
                permissions(
                    p, geometry(p), inputs.allowed, frozenset(), work, historical=inputs.historical
                )
            except ValueError as error:
                counts[str(error)] += 1
            else:
                counts["permission passed"] += 1
        report.append({"seed": seed, "missing": missing, "identity": by_identity})
    return report


def freeze(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=False)
    starting = working_tree()
    starting["files"].pop(Path(__file__).relative_to(ROOT).as_posix(), None)
    write(output / "starting-worktree.json", starting)
    write(output / "historical-integrity.json", history())
    m11 = CATALOGUE / "milestone-11a"
    seal_path = m11 / "m11a1d-corpus-seal.json"
    verify(
        seal_path,
        read(m11 / "m11a2/execution-freeze.json")["files"][str(seal_path.relative_to(ROOT))],
    )
    seal = read(seal_path)
    snapshot = seal["geometrySnapshot"]
    verify(ROOT / snapshot["path"], snapshot["sha256"])
    for entry in read(ROOT / snapshot["path"])["files"]:
        verify(ROOT / entry["path"], entry["sha256"])
    verify_many(ROOT, seal["protocols"])
    verify(ROOT / seal["corpus"]["path"], seal["corpus"]["sha256"])
    sources = {row["id"]: row["sha256"] for row in read(ROOT / seal["corpus"]["path"])["sources"]}
    offset_pin = seal["offsets"]
    old_offsets = git("show", "36eb79bdfe194e35b3798b6badcdfe1988dcd4fb:" + offset_pin["path"])
    if sha256(old_offsets).hexdigest() != offset_pin["sha256"]:
        raise ValueError("Original offset bytes differ from M11A pin")
    (output / "m11a-offsets.json").write_bytes(old_offsets)
    historical_offsets = json.loads(old_offsets)
    try:
        replay(seal, MODELS[0])
    except ValueError as error:
        if not str(error).startswith(f"hash mismatch: {Path(offset_pin['path']).name}:"):
            raise
        write(output / "legacy-replay.json", {"status": "blocked", "reason": str(error)})
    else:
        write(output / "legacy-replay.json", {"status": "passed"})
    synthetic = read(SYNTHETIC / "protocol.json")
    verify(SYNTHETIC / "protocol.json", read(SYNTHETIC / "protocol-sha256.json")["sha256"])
    conventional = [p.part_id for p in structural_parts()]
    retiling = [[p.part_id, angle] for p, angle, *_ in _rectangular_shapes()]
    for ids in ARMS.values():
        adm = special.Admission(frozenset(ids), m12c=True)
        if tuple(key for key in adm.ordered_stock if key in adm.part_ids) != ids:
            raise ValueError("Effective admission order differs")
    if (
        list(R0) != synthetic["orderedC0"]
        or conventional != synthetic["conventional"]
        or retiling != synthetic["retiling"]
    ):
        raise ValueError("Historical control stock or retiling order differs")
    colour = REFINEMENT_COLORS_BY_KEY[COLOUR]
    eligibility = {key: verified(PART_BY_ID[key], colour) for key in ARMS["R3"]}
    if not all(eligibility[key] for key in NEW):
        raise ValueError("New candidate manufactured-colour scope differs")
    if (
        seal["budgets"],
        seal["candidateLimits"],
        seal["candidateExperiment"],
        seal["partCap"],
        seal["candidateColour"],
    ) != (
        asdict(Budgets()),
        asdict(special.DEFAULT_LIMITS),
        asdict(engine.CandidateExperiment()),
        2500,
        COLOUR,
    ):
        raise ValueError("Historical real-model limits differ")
    protocol = {
        "arms": ARMS,
        "conventional": conventional,
        "retiling": retiling,
        "colour": COLOUR,
        "manufacturedBlackEligibility": eligibility,
        "verifiedNewCatalogueColours": {
            key: sorted(PART_BY_ID[key].verified_color_ids) for key in NEW
        },
        "real": {
            "budgets": seal["budgets"],
            "limits": seal["candidateLimits"],
            "screening": seal["candidateExperiment"],
            "cap": seal["partCap"],
        },
        "sentinel": {key: synthetic[key] for key in ("budgets", "limits", "cap")},
        "sentinelTarget": synthetic["targets"][SENTINEL],
        "thresholds": synthetic["thresholds"],
        "scoring": {
            "objective": "original nominal changed-ray gain and global loss guard",
            "minimumChangedRays": MIN_CHANGED_RAYS,
            "minimumMeanGainMm": MIN_GEOMETRY_RAY_GAIN_MM,
            "noiseMm": RAY_DEPTH_NOISE_MM,
        },
        "support": "original support and conventional retiling; no alternate support or scheduling",
        "completion": {
            "real": sorted(COMPLETE),
            "sentinel": ["regions exhausted", "transaction limit"],
        },
        "continuation": {
            "requiredModels": 2,
            "denominator": 3,
            "pass": "complete control and treatment, surviving intended identity, "
            "local gain vs R0 and non-regression vs R0 and starting baseline",
        },
        "errorMapMm": DEPTH_ERROR_MM,
        "models": {},
    }
    for name in (*MODELS, SENTINEL):
        folder = output / name / "inputs"
        folder.mkdir(parents=True)
        start = monotonic()
        try:
            if name == SENTINEL:
                target = protocol["sentinelTarget"]
                path = SYNTHETIC / "6141-source.npz"
                verify(path, target["archiveSha256"])
                copyfile(path, folder / path.name)
                inputs = sentinel_inputs(folder, target)
                limits = special.Limits(**protocol["sentinel"]["limits"])
                budgets = Budgets(**protocol["sentinel"]["budgets"])
                cap = protocol["sentinel"]["cap"]
                state = Assembly.build(
                    inputs.parts, inputs.allowed, frozenset(), cap, Work(budgets)
                )
                state.audit(cap, Work(budgets))
                if {
                    "grounded": sorted(state.grounded),
                    "edges": sorted(map(list, state.edges)),
                } != target["startingAudit"]:
                    raise ValueError("Sentinel starting mechanical record differs")
                baseline = {
                    "status": "eligible",
                    "fidelity": evaluate(inputs.parts, inputs.groups),
                    "placements": [engine.pose_record(p) for p in inputs.parts],
                    "partCount": len(inputs.parts),
                }
            else:
                pin = seal["models"][name]
                if pin["sourceSha256"] != sources[name]:
                    raise ValueError("Independent corpus source pin differs")
                verify(ROOT / pin["source"], pin["sourceSha256"])
                copyfile(ROOT / pin["source"], folder / "original.glb")
                verify_many(ROOT / pin["folder"], pin["files"])
                for filename in pin["files"]:
                    copyfile(ROOT / pin["folder"] / filename, folder / filename)
                inputs = real_inputs(folder)
                limits, budgets = special.DEFAULT_LIMITS, Budgets()
                baseline = baseline_audit(folder, inputs, seal["partCap"], historical_offsets)
            baseline["opportunity"] = opportunity(
                inputs, limits, budgets, screening=name != SENTINEL
            )
        except (ValueError, OSError, WorkLimit) as error:
            baseline = {"status": "blocked", "reason": f"{type(error).__name__}: {error}"}
        baseline["seconds"] = monotonic() - start
        write(folder.parent / "baseline.json", baseline)
        protocol["models"][name] = {
            "status": baseline["status"],
            "files": hashes([file for file in folder.parent.rglob("*") if file.is_file()], output),
        }
        print(name, baseline["status"], baseline.get("reason", ""), flush=True)
    execution = ROOT / "backend/app/conversion"
    protocol["executionFiles"] = hashes(
        [
            *execution.glob("*.py"),
            *execution.glob("*.json"),
            *execution.glob("part_geometry_assets/*.json"),
            Path(__file__).resolve(),
        ],
        ROOT,
    )
    write(output / "protocol.json", protocol)
    write(output / "protocol-sha256.json", {"sha256": digest(output / "protocol.json")})


def final_audit(
    inputs: Inputs, result: engine.Result, cap: int, budgets: Budgets, stock: list[str]
) -> dict:
    state = result.state
    if state is None:
        return {"status": "unavailable"}
    retained = {
        i for i, p in state.placements.items() if i < len(inputs.parts) and p == inputs.parts[i]
    }
    work = Work(budgets)
    state.audit(cap, work)
    if (
        not inputs.foundation <= retained
        or (
            inputs.historical is not None
            and any(
                p.position.z < FOUNDATION_HEIGHT and i not in inputs.foundation
                for i, p in state.placements.items()
            )
        )
        or len(state.groups) != 1
        or len(state.grounded) != len(result.placements)
        or tuple(state.placements.values()) != result.placements
        or not np.array_equal(state.allowed, inputs.allowed)
        or any(
            p.brick_type.part_id not in stock or p.color != COLOUR
            for i, p in state.placements.items()
            if i not in retained
        )
    ):
        raise ValueError(
            "Final independent audit disagrees with the frozen foundation or stock contract"
        )
    if inputs.historical is None:
        if state.historical is not None:
            raise ValueError("Unexpected sentinel protection exceptions")
        exceptions = frozenset()
    else:
        exceptions = frozenset(
            entry for entry in inputs.historical.exceptions if entry[0] in retained
        )
        if (
            state.historical is None
            or state.historical.exceptions != exceptions
            or state.historical.mask_sha256 != inputs.historical.mask_sha256
            or state.historical.baseline != inputs.parts
        ):
            raise ValueError("Exact historical cavity or exception ownership differs")
    if len(state.lineage) != len(result.transactions) or any(
        tx["independentAudit"] != "passed" for tx in result.transactions
    ):
        raise ValueError("Missing independently audited dependency transitions")
    return {
        "status": "passed",
        "work": dict(work.counts),
        "edges": sorted(state.edges),
        "grounded": sorted(state.grounded),
        "groups": [sorted(g) for g in state.groups],
        "orderedOwners": list(state.placements),
        "foundationOwners": sorted(inputs.foundation),
        "retainedExceptions": sorted(exceptions),
        "dependencyTransitionsAudited": len(state.lineage),
    }


def candidate_outcomes(result: engine.Result, screening: dict) -> dict:
    outcomes = {}
    for key in ARMS["R3"]:
        proposed = [row for row in result.candidates if row["partId"] == key]
        failures = Counter(str(row["failure"]) for row in proposed if row["failure"] is not None)
        trial_failures = Counter(
            trial["reason"] for row in proposed for trial in row.get("trialFailures", [])
        )
        added = {
            owner: p
            for tx in result.transactions
            for owner, p in zip(tx["addedOwners"], tx["addedPlacements"], strict=True)
            if p["partId"] == key
        }
        final = [engine.pose_record(p) for p in result.placements if p.brick_type.part_id == key]
        survivors = sorted(set(added).intersection(result.state.placements)) if result.state else []
        outcomes[key] = {
            "planningProposals": len(proposed),
            "planningRejections": failures,
            "mechanicalTrialRejections": trial_failures,
            "mechanicallyEligibleTrials": sum(
                row.get("mechanicallyEligibleTrials", 0) for row in proposed
            ),
            "scoringRejections": sum(
                n for reason, n in failures.items() if reason in SCORING_REJECTIONS
            ),
            "acceptedOwnersAndPoses": added,
            "survivingOwners": survivors,
            "removedAfterAcceptance": sorted(set(added) - set(survivors)),
            "finalPositions": final,
            "screening": screening.get(key, {}),
        }
    return outcomes


def run_arm(output: Path, protocol: dict, name: str, arm: str) -> None:
    destination = output / name / arm
    destination.mkdir()
    start = monotonic()
    folder = destination.parent / "inputs"
    real = name != SENTINEL
    row: dict[str, Any] = {"model": name, "arm": arm, "status": "failed"}
    try:
        spec = protocol["real" if real else "sentinel"]
        inputs = (
            real_inputs(folder) if real else sentinel_inputs(folder, protocol["sentinelTarget"])
        )
        budgets = Budgets(**spec["budgets"])
        limits = special.Limits(**spec["limits"])
        ids = protocol["arms"][arm]
        screening: dict[str, Counter] = {}
        original_enumerate = engine.enumerate_screening_poses
        original_permissions = engine.permissions

        def observe_enumeration(*args: Any, **kwargs: Any) -> tuple[BrickPlacement, ...]:
            poses = original_enumerate(*args, **kwargs)
            for p in poses:
                screening.setdefault(p.brick_type.part_id, Counter())["enumerated"] += 1
            return poses

        def observe_permissions(p: BrickPlacement, *args: Any, **kwargs: Any) -> None:
            counts = screening.setdefault(p.brick_type.part_id, Counter())
            counts["reached permission check"] += 1
            try:
                original_permissions(p, *args, **kwargs)
            except ValueError as error:
                counts[f"rejected: {error}"] += 1
                raise
            counts["permission passed"] += 1

        # The screening observer forwards the original results and exceptions.
        # Run each arm in its own process to isolate peak memory and instrumentation.
        from unittest.mock import patch

        with (
            patch.object(engine, "enumerate_screening_poses", observe_enumeration),
            patch.object(engine, "permissions", observe_permissions),
        ):
            result = engine.reconstruct(
                inputs.parts,
                inputs.allowed,
                inputs.regions,
                inputs.groups[: len(inputs.regions)],
                spec["cap"],
                colour=COLOUR,
                admission=special.Admission(frozenset(ids), m12c=True),
                historical=inputs.historical,
                budgets=budgets,
                candidate_limits=limits,
                candidate_experiment=engine.CandidateExperiment(**spec["screening"])
                if real
                else None,
            )
        row.update(
            result=result.record(),
            peakSearchProcessWorkingSetBytes=peak_working_set(),
            partCount=len(result.placements),
            inventory=dict(Counter(p.brick_type.part_id for p in result.placements)),
            identityOutcomes=candidate_outcomes(result, screening),
            budgetUse={
                "candidates": [result.work["candidates"], budgets.candidates],
                "trials": [result.work["trials"], budgets.trials],
                "screening": [result.work["screening poses"], spec["screening"]["screening_poses"]]
                if real
                else None,
            },
        )
        audit_start = monotonic()
        try:
            row["audit"] = final_audit(
                inputs, result, spec["cap"], budgets, protocol["conventional"] + ids
            )
        except (ValueError, WorkLimit) as error:
            row["audit"] = {"status": "failed", "reason": str(error)}
        row["audit"]["seconds"] = monotonic() - audit_start
        if row["audit"]["status"] == "passed":
            completed = result.stop in protocol["completion"]["real" if real else "sentinel"]
            row["status"] = "complete" if completed else "bounded audited incumbent"
            fidelity_started = monotonic()
            row["fidelity"] = evaluate(result.placements, inputs.groups)
            row["evaluationSeconds"] = monotonic() - fidelity_started
        else:
            row["status"] = "incomplete"
    except Exception as error:
        row["error"] = f"{type(error).__name__}: {error}"
    row["seconds"] = monotonic() - start
    row["peakProcessWorkingSetBytes"] = peak_working_set()
    write(destination / "result.json", row)
    print(
        name,
        arm,
        row["status"],
        row.get("result", {}).get("stop", row.get("error", "")),
        flush=True,
    )


def relative(before: float, after: float) -> float | None:
    return (before - after) / before if before else None


def comparison(before: dict, after: dict, thresholds: dict) -> dict:
    results = {}
    for kind in ("nominal", "authored"):
        control, treatment = before[kind], after[kind]
        results[kind] = {
            scope: relative(control[scope]["meanLossMm"], treatment[scope]["meanLossMm"])
            for scope in ("local", "whole")
        }
        results[kind]["perViewIoUDelta"] = {
            key: treatment["views"][key]["iou"] - view["iou"]
            for key, view in control["views"].items()
        }
    authored = results["authored"]
    results["localGainPass"] = (
        authored["local"] is not None and authored["local"] >= thresholds["localGain"]
    )
    results["wholeDepthPass"] = (
        after["authored"]["whole"]["meanLossMm"] == 0
        if authored["whole"] is None
        else authored["whole"] >= -thresholds["wholeRegression"]
    )
    results["allViewIoUPass"] = (
        min(authored["perViewIoUDelta"].values()) >= -thresholds["viewIoUDrop"]
    )
    return results


def visuals(destination: Path, groups: tuple[dict[str, View], ...], parts: dict) -> None:
    destination.mkdir()
    meshes = {name: authentic_mesh(assembly) for name, assembly in parts.items()}
    for group in groups:
        for key, view in group.items():
            source = view.source
            frames_by_arm = {name: rasterize(mesh, view.camera) for name, mesh in meshes.items()}
            visible_depth = source.depth[source.visible]
            low, high = (
                (float(visible_depth.min()), float(visible_depth.max()))
                if visible_depth.size
                else (0.0, 1.0)
            )
            size = view.camera.size
            heading = 20
            panels = {"source": source, **frames_by_arm}
            canvas = Image.new("RGB", (size * len(panels), size * 3 + heading), "#f4f4f4")
            draw = ImageDraw.Draw(canvas)
            for index, (label, frame) in enumerate(panels.items()):
                x = index * size
                draw.text((x + 4, 4), label, fill="black")
                shade = np.full((size, size), 20, dtype=np.uint8)
                shade[frame.visible] = np.clip(
                    45 + 200 * (frame.depth[frame.visible] - low) / max(high - low, 1e-9), 45, 245
                ).astype(np.uint8)
                canvas.paste(Image.fromarray(shade), (x, heading))
                if label == "source":
                    draw.multiline_text(
                        (4, size + heading + 4), "Depth error\n0 to 10 mm", fill="black"
                    )
                    draw.multiline_text(
                        (4, 2 * size + heading + 4),
                        "Silhouette error\nBlue missing\nRed excess",
                        fill="black",
                    )
                    continue
                both = source.visible & frame.visible
                depth_error = np.zeros((size, size), dtype=np.uint8)
                depth_error[both] = (
                    np.clip(_loss(source.depth[both], frame.depth[both]) / DEPTH_ERROR_MM, 0, 1)
                    * 255
                ).astype(np.uint8)
                canvas.paste(Image.fromarray(depth_error), (x, size + heading))
                silhouette = np.full((size, size, 3), 20, dtype=np.uint8)
                silhouette[both] = (160, 160, 160)
                silhouette[source.visible & ~frame.visible] = (40, 90, 220)
                silhouette[frame.visible & ~source.visible] = (220, 60, 60)
                canvas.paste(Image.fromarray(silhouette), (x, 2 * size + heading))
            canvas.save(destination / f"{key}.png")


def evaluate_model(output: Path, protocol: dict, name: str) -> None:
    folder = output / name
    baseline = read(folder / "baseline.json")
    if baseline["status"] != "eligible":
        write(folder / "comparison.json", baseline)
        return
    inputs = (
        sentinel_inputs(folder / "inputs", protocol["sentinelTarget"])
        if name == SENTINEL
        else real_inputs(folder / "inputs")
    )
    runs = {arm: read(folder / arm / "result.json") for arm in ARMS}
    control = runs["R0"]
    results = {}
    parts = {"baseline": inputs.parts}
    for arm, run in runs.items():
        row = {"status": run["status"]}
        if "fidelity" in run:
            thresholds = protocol["thresholds"]
            row["vsBaseline"] = comparison(baseline["fidelity"], run["fidelity"], thresholds)
            if "fidelity" in control and arm != "R0":
                delta = comparison(control["fidelity"], run["fidelity"], thresholds)
                row["vsR0"] = delta
                safe = all(
                    row[key][check]
                    for key in ("vsBaseline", "vsR0")
                    for check in ("wholeDepthPass", "allViewIoUPass")
                )
                eligible = run["status"] == control["status"] == "complete"
                row["qualifiedIdentities"] = {
                    key: eligible
                    and safe
                    and delta["localGainPass"]
                    and bool(run["identityOutcomes"][key]["survivingOwners"])
                    for key in NEW
                    if key in ARMS[arm]
                }
                row["combinedPass"] = (
                    all(row["qualifiedIdentities"].values()) if arm == "R3" else None
                )
                if name == SENTINEL:
                    row["harmfulStudlessSubstitution"] = (
                        bool(run["identityOutcomes"]["98138"]["survivingOwners"])
                        and delta["authored"]["local"] is not None
                        and delta["authored"]["local"] < 0
                        and not (delta["wholeDepthPass"] and delta["allViewIoUPass"])
                    )
            # All current poses are black or default nominal on these frozen assemblies.
            # Render from the engine pose rows, using the original typed poses for the baseline.
            parts[arm] = tuple(map(decode, run["result"]["finalPlacements"]))
        results[arm] = row
    write(folder / "comparison.json", results)
    visuals(folder / "visuals", inputs.groups, parts)
    print(name, "comparison and visuals saved", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "run", "arm", "evaluate", "seal", "verify"))
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--model", choices=(*MODELS, SENTINEL))
    parser.add_argument("--arm", choices=tuple(ARMS))
    args = parser.parse_args()
    output = args.output.resolve()
    if args.action == "freeze":
        freeze(output)
        return
    if args.action == "verify":
        verify_many(output, read(output / "evidence-sha256.json"))
        history()
        return
    verify(output / "protocol.json", read(output / "protocol-sha256.json")["sha256"])
    protocol = read(output / "protocol.json")
    verify_many(ROOT, protocol["executionFiles"])
    names = (args.model,) if args.model else (SENTINEL, *MODELS)
    for name in names:
        model = protocol["models"][name]
        verify_many(output, model["files"])
        if args.action == "arm":
            if args.arm is None or args.model is None or model["status"] != "eligible":
                raise ValueError("An eligible model and arm are required")
            run_arm(output, protocol, name, args.arm)
        elif args.action == "run" and model["status"] == "eligible":
            for arm in ARMS:
                subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "scripts.run_catalogue_12c6b",
                        "arm",
                        "--output",
                        str(output),
                        "--model",
                        name,
                        "--arm",
                        arm,
                    ],
                    check=True,
                )
        elif args.action == "evaluate":
            evaluate_model(output, protocol, name)
    if args.action == "seal":
        inventories = working_tree()
        starting = read(output / "starting-worktree.json")
        if (inventories["branch"], inventories["head"]) != (starting["branch"], starting["head"]):
            raise ValueError("Branch or HEAD changed")
        changed = {
            key: val
            for key, val in inventories["files"].items()
            if starting["files"].get(key) != val
        }
        missing = set(starting["files"]) - set(inventories["files"])
        write(
            output / "final-worktree.json",
            {"cumulative": inventories, "incremental": changed, "missing": sorted(missing)},
        )
        write(output / "final-historical-integrity.json", history())
        write(
            output / "evidence-sha256.json",
            hashes([file for file in output.rglob("*") if file.is_file()], output),
        )


if __name__ == "__main__":
    main()
