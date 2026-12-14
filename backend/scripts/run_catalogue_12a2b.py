"""Frozen, bounded protection-aware follow-up to the M12A.2 Lantern result."""

import hashlib
import json
import sys
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from time import perf_counter

import numpy as np

from app.conversion.candidate_protection import CandidateProtection
from app.conversion.experimental_assembly import (
    Assembly,
    Budgets,
    HistoricalProtection,
    Work,
    WorkLimit,
)
from app.conversion.packing_v8 import pack_volume
from app.conversion.v83_mechanics import envelope
from app.conversion.v85_foundation import FOUNDATION_HEIGHT, lift
from scripts.run_catalogue_milestone_6ap2_baseline import decode

ROOT = Path(__file__).resolve().parents[2]
OLD = ROOT / "artifacts/catalog-expansion/milestone-12a/m12a2"
OUT = ROOT / "artifacts/catalog-expansion/milestone-12a/m12a2b"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run() -> None:
    prior = json.loads((OLD / "protocol.json").read_text())
    pins = {}
    for name in ("lantern", "avocado", "BoomBox", "WaterBottle"):
        paths = [
            OLD / name / file for file in ("prepared.npz", "prepared.json", "R0.json", "R1.json")
        ]
        pins[name] = {str(path.relative_to(ROOT)): sha(path) for path in paths}
    OUT.mkdir(parents=True, exist_ok=False)
    protocol = {
        "originalProtocolSha256": sha(OLD / "protocol.json"),
        "inputHashes": pins,
        "originalProtocol": prior,
        "auditBudgets": asdict(Budgets()),
        "candidateChecks": "sound cavity rejection then authoritative permissions; no exceptions",
        "order": ["lantern", "avocado", "BoomBox", "WaterBottle"],
        "continuation": "other models only after audited normal Lantern pair and fidelity",
    }
    (OUT / "protocol.json").write_text(json.dumps(protocol, indent=2) + "\n")
    run_model("lantern", prior, OUT)


def run_model(name: str, prior: dict, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    if any(
        (destination / filename).exists()
        for filename in ("foundation.json", "R0-P.json", "R1-P.json")
    ):
        raise FileExistsError(f"Evidence already exists: {destination}")
    info = prior["models"][name]
    for filename, expected in info["inputs"].items():
        if sha(Path(info["folder"]) / filename) != expected:
            raise ValueError(f"Frozen source input changed: {name}/{filename}")
    with np.load(OLD / name / "prepared.npz", allow_pickle=False) as data:
        target, permission, cavity, allowed, future = (
            data[k].copy() for k in ("target", "permission", "cavity", "allowed", "future")
        )
    stock = json.loads((Path(info["folder"]) / "stock.json").read_text())
    foundation = tuple(decode(row) for row in stock["foundation"])
    history = HistoricalProtection.create(cavity, foundation, frozenset())
    try:
        state = Assembly.build(
            foundation, allowed, frozenset(), Budgets().assembly_parts, Work(), historical=history
        )
        state.audit(Budgets().assembly_parts, Work())
        foundation_audit = "passed"
    except (ValueError, WorkLimit) as error:
        foundation_audit = str(error)
    (destination / "foundation.json").write_text(
        json.dumps({"audit": foundation_audit, "count": len(foundation)}, indent=2) + "\n"
    )
    if foundation_audit != "passed":
        return
    for label, config in (("R0-P", "historical"), ("R1-P", "expanded")):
        checker = CandidateProtection(allowed, cavity)
        start = perf_counter()
        packed = pack_volume(
            target,
            stock_configuration=config,
            color_key="black",  # type: ignore[arg-type]
            max_parts=prior["constructionCap"] - len(foundation),
            max_operations=prior["packingLimit"],
            permission=permission,
            volume_first=True,
            future_reinforcement=future,
            candidate_allowed=checker,
        )
        elapsed = perf_counter() - start
        subject = tuple(lift(p, FOUNDATION_HEIGHT) for p in packed.placements)
        parts = subject + foundation
        occupied = np.zeros_like(target)
        for p in packed.placements:
            occupied[envelope(p)] = True
        report = {
            "termination": packed.stop_reason or "complete",
            "operations": packed.operations,
            "seconds": elapsed,
            "target": int(target.sum()),
            "covered": int((target & occupied).sum()),
            "missing": int((target & ~occupied).sum()),
            "excess": int((occupied & ~target).sum()),
            "subject": len(subject),
            "foundation": len(foundation),
            "total": len(parts),
            "qualificationCapPassed": len(parts) <= prior["qualificationCap"],
            "identities": dict(Counter(p.brick_type.part_id for p in subject)),
            "candidateChecks": dict(checker.counts),
            "protectionWork": dict(checker.work.counts),
            "poses": [
                {
                    "partId": p.brick_type.part_id,
                    "position": [p.position.x, p.position.y, p.position.z],
                    "rotation": p.orientation_degrees,
                    "colour": p.color,
                }
                for p in parts
            ],
        }
        try:
            protection = HistoricalProtection.create(cavity, parts, frozenset())
            assembly = Assembly.build(
                parts, allowed, frozenset(), Budgets().assembly_parts, Work(), historical=protection
            )
            assembly.audit(Budgets().assembly_parts, Work())
            report["components"] = len(assembly.groups)
            if len(assembly.groups) != 1:
                raise ValueError("disconnected assembly")
            report["audit"] = "passed"
        except (ValueError, WorkLimit) as error:
            report["audit"] = str(error)
        (destination / f"{label}.json").write_text(json.dumps(report, indent=2) + "\n")
        print(
            label,
            report["termination"],
            report["audit"],
            report["total"],
            report["candidateChecks"],
            flush=True,
        )


if __name__ == "__main__":
    if len(sys.argv) == 1:
        run()
    else:
        protocol = json.loads((OUT / "protocol.json").read_text())
        lantern_arms = [json.loads((OUT / f"{arm}.json").read_text()) for arm in ("R0-P", "R1-P")]
        if not (OUT / "lantern-fidelity.json").is_file() or any(
            arm.get("audit") != "passed"
            or arm.get("components") != 1
            or arm.get("termination") not in ("complete", "uncovered target cells")
            for arm in lantern_arms
        ):
            raise ValueError("Lantern must be audited and evaluated before continuation")
        for name in sys.argv[1:]:
            if name not in ("avocado", "BoomBox", "WaterBottle"):
                raise ValueError("Unapproved continuation model")
            for path, expected in protocol["inputHashes"][name].items():
                if sha(ROOT / path) != expected:
                    raise ValueError(f"Frozen input changed: {path}")
            run_model(name, protocol["originalProtocol"], OUT / name)
