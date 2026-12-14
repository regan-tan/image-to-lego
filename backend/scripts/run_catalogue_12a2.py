"""Matched black conventional packing using sealed M11A input artifacts."""

import hashlib
import json
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from time import perf_counter

import numpy as np

from app.conversion.core import Axis
from app.conversion.experimental_assembly import Assembly, Budgets, HistoricalProtection, Work
from app.conversion.geometry_first_v8 import classify_volume, prepare_source
from app.conversion.packing_v8 import EXPANDED_PART_IDS, pack_volume, structural_parts
from app.conversion.v8_visuals import camera_for
from app.conversion.v83_mechanics import envelope
from app.conversion.v83_surface import ORTHOGRAPHIC_VIEWS
from app.conversion.v85_foundation import FOUNDATION_HEIGHT, lift
from app.conversion.v86_shell import DEFAULT_SHELL_MM, plan_shell
from scripts.run_catalogue_milestone_6ap2_baseline import decode
from scripts.run_geometry_first_v812 import GRID_LIMIT, PACKING_LIMIT, SAMPLING_LIMIT

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "artifacts/catalog-expansion/milestone-11a"
OUTPUT = ROOT / "artifacts/catalog-expansion/milestone-12a/m12a2"
NAMES = ("avocado", "lantern", "BoomBox", "WaterBottle")
CONSTRUCTION_CAP = 10000
QUALIFICATION_CAP = 2500


def pair_is_comparable(r0: dict, r1: dict) -> bool:
    """Incomplete packing or a failed audit cannot satisfy the utility gate."""
    return all(
        arm.get("termination") == "complete"
        and arm.get("audit") == "passed"
        and arm.get("qualificationCapPassed") is True
        for arm in (r0, r1)
    )


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def freeze() -> dict:
    seal_path = BASE / "m11a1d-corpus-seal.json"
    seal = json.loads(seal_path.read_text())
    corpus = json.loads((BASE / "m11a1d-corpus.json").read_text())
    models = {}
    for name in NAMES:
        row = next(r for r in corpus["sources"] if r["id"] == name)
        source = Path(row["path"])
        if digest(source) != row["sha256"]:
            raise ValueError(f"source mismatch: {name}")
        pin = seal["models"].get(name)
        folder = ROOT / pin["folder"] if pin else BASE / "m11a1d-baselines-01" / name
        paths = [
            "result.json",
            "masks.npz",
            "stock.json",
            "canonical-poses.json",
            "source-geometry.npz",
        ]
        if pin:
            paths += ["exceptions.json", "evidence.json", "source-frames.npz"]
            for key, value in pin["files"].items():
                if digest(folder / key) != value:
                    raise ValueError(f"sealed file mismatch: {name}/{key}")
        record = json.loads((folder / "result.json").read_text())
        if digest(folder / "masks.npz") != record["maskSha256"]:
            raise ValueError(f"mask mismatch: {name}")
        if digest(folder / "canonical-poses.json") != record["poseSha256"]:
            raise ValueError(f"pose mismatch: {name}")
        with np.load(folder / "masks.npz", allow_pickle=False) as masks:
            shape = masks["permission"].shape
        bounds = np.asarray(((0, 0, 0), np.asarray(shape) * (8, 8, 3.2))) + (0, 0, 6.4)
        cameras = {}
        for view, axes in ORTHOGRAPHIC_VIEWS.items():
            camera = camera_for(bounds, axes, 400)
            cameras[view] = {
                "center": camera.center.tolist(),
                "basis": camera.basis.tolist(),
                "pixelsPerMm": camera.pixels_per_mm,
                "size": camera.size,
                "distance": camera.distance,
            }
        models[name] = {
            "source": str(source),
            "sourceSha256": row["sha256"],
            "folder": str(folder),
            "historicalCount": record["partCount"],
            "inputs": {p: digest(folder / p) for p in paths},
            "historicalSeal": bool(pin),
            "frames": "saved whole frames" if pin else "source-derived cameras frozen; no raster",
            "wholeCameras": cameras,
        }
    protocol = {
        "models": models,
        "sealSha256": digest(seal_path),
        "R0": [p.part_id for p in structural_parts()],
        "R1": [p.part_id for p in structural_parts()] + list(EXPANDED_PART_IDS),
        "colour": "black subject; frozen original foundation colours",
        "score": "volume-first with original future reinforcement",
        "constructionCap": CONSTRUCTION_CAP,
        "qualificationCap": QUALIFICATION_CAP,
        "packingLimit": PACKING_LIMIT,
        "gridLimit": GRID_LIMIT,
        "samplingLimit": SAMPLING_LIMIT,
        "auditBudgets": asdict(Budgets()),
        "exceptions": "no transferred subject exceptions",
        "criteria": {
            "minimumTotalReduction": 0.05,
            "coverageDropMaxPoints": 1,
            "authoredDepthRegressionMax": 0.02,
            "perViewIouDropMax": 0.005,
        },
    }
    OUTPUT.mkdir(parents=True, exist_ok=False)
    (OUTPUT / "protocol.json").write_text(json.dumps(protocol, indent=2) + "\n")
    return protocol


def prepare_model(name: str, info: dict) -> None:
    folder = Path(info["folder"])
    destination = OUTPUT / name
    destination.mkdir()
    raw = Path(info["source"]).read_bytes()
    source = prepare_source(
        raw, up_axis=Axis.Y, width_studs=32, max_grid_cells=GRID_LIMIT, source_color=True
    )
    volume = classify_volume(source, SAMPLING_LIMIT)
    historical = plan_shell(volume, DEFAULT_SHELL_MM)
    with np.load(folder / "masks.npz", allow_pickle=False) as masks:
        permission, cavity, base = (masks[k].copy() for k in ("permission", "cavity", "foundation"))
        shell, reinforcement = masks["shell"].copy(), masks["reinforcement"].copy()
        if not np.array_equal(volume.target, masks["target"]):
            raise ValueError("reconstructed source target differs from saved mask")
    target = shell | reinforcement
    future = reinforcement | historical.reinforcement
    stock = json.loads((folder / "stock.json").read_text())
    foundation = tuple(decode(p) for p in stock["foundation"])
    allowed = np.zeros(
        (base.shape[0], base.shape[1], permission.shape[2] + FOUNDATION_HEIGHT), bool
    )
    allowed[: permission.shape[0], : permission.shape[1], FOUNDATION_HEIGHT:] = permission
    allowed[:, :, :FOUNDATION_HEIGHT] = base
    prep = {
        "targetCells": int(target.sum()),
        "permissionCells": int(permission.sum()),
        "futureReinforcementSha256": hashlib.sha256(future.tobytes()).hexdigest(),
        "foundationParts": len(foundation),
        "targetReconstructed": True,
    }
    (destination / "prepared.json").write_text(json.dumps(prep, indent=2) + "\n")
    np.savez_compressed(
        destination / "prepared.npz",
        target=target,
        permission=permission,
        cavity=cavity,
        base=base,
        allowed=allowed,
        future=future,
    )


def model_run(name: str, info: dict) -> None:
    folder = Path(info["folder"])
    destination = OUTPUT / name
    with np.load(destination / "prepared.npz", allow_pickle=False) as data:
        target, permission, cavity, allowed, future = (
            data[k].copy() for k in ("target", "permission", "cavity", "allowed", "future")
        )
    stock = json.loads((folder / "stock.json").read_text())
    foundation = tuple(decode(p) for p in stock["foundation"])
    for label, config in (("R0", "historical"), ("R1", "expanded")):
        result = {"status": "incomplete", "configuration": label}
        try:
            start = perf_counter()
            packed = pack_volume(
                target,
                stock_configuration=config,
                color_key="black",  # type: ignore[arg-type]
                max_parts=CONSTRUCTION_CAP - len(foundation),
                max_operations=PACKING_LIMIT,
                permission=permission,
                volume_first=True,
                future_reinforcement=future,
            )
            result["packingSeconds"] = perf_counter() - start
            result["operations"] = packed.operations
            result["termination"] = packed.stop_reason or "complete"
            subject = tuple(lift(p, FOUNDATION_HEIGHT) for p in packed.placements)
            parts = subject + foundation
            occupied = np.zeros_like(target)
            for p in packed.placements:
                occupied[envelope(p)] = True
            result.update(
                targetCells=int(target.sum()),
                covered=int((target & occupied).sum()),
                missing=int((target & ~occupied).sum()),
                excess=int((occupied & ~target).sum()),
                subjectParts=len(subject),
                foundationParts=len(foundation),
                totalParts=len(parts),
                inventory=dict(Counter(p.brick_type.part_id for p in subject)),
                qualificationCapPassed=len(parts) <= QUALIFICATION_CAP,
                poses=[
                    {
                        "partId": p.brick_type.part_id,
                        "position": [p.position.x, p.position.y, p.position.z],
                        "rotation": p.orientation_degrees,
                        "colour": p.color,
                    }
                    for p in parts
                ],
            )
            result["stage"] = "independent audit"
            start = perf_counter()
            protection = HistoricalProtection.create(cavity, parts, frozenset())
            state = Assembly.build(
                parts, allowed, frozenset(), Budgets().assembly_parts, Work(), historical=protection
            )
            state.audit(Budgets().assembly_parts, Work())
            result["auditSeconds"] = perf_counter() - start
            result["audit"] = "passed"
            result["components"] = len(state.groups)
            result["status"] = "mechanically audited; fidelity not evaluated"
        except Exception as error:
            result["failure"] = f"{type(error).__name__}: {error}"
        (destination / f"{label}.json").write_text(json.dumps(result, indent=2) + "\n")
        print(
            name,
            label,
            result.get("totalParts"),
            result.get("termination"),
            result.get("failure"),
            flush=True,
        )


def main() -> None:
    protocol = freeze()
    prepared = []
    for name, info in protocol["models"].items():
        try:
            prepare_model(name, info)
            prepared.append(name)
            print(name, "inputs prepared", flush=True)
        except Exception as error:
            print(name, "preparation blocked", type(error).__name__, str(error), flush=True)
            (OUTPUT / f"{name}-blocked.json").write_text(
                json.dumps(
                    {"status": "blocked", "reason": f"{type(error).__name__}: {error}"}, indent=2
                )
            )
    for name in prepared:
        model_run(name, protocol["models"][name])
    summary = {}
    for name in prepared:
        arms = [json.loads((OUTPUT / name / f"{arm}.json").read_text()) for arm in ("R0", "R1")]
        summary[name] = {"comparable": pair_is_comparable(*arms), "fidelityEvaluated": False}
    (OUTPUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main()
