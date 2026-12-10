"""Adapt the two frozen M9A reconstruction results after a fresh independent audit."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.experimental_artifact import adapt_experimental_poses
from app.conversion.experimental_assembly import Assembly, Work
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.part_coordinates import ldraw_source_frame
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY, verified

# Hashes of the existing, frozen synthetic result files; no private source is embedded.
RESULTS = {
    "4032": "8afd0d715a4e4ecd38c0c2a58b01cdc56b0ac153de1249c3df4db69b1b5c4b83",
    "93606": "f2a010c6072445c7ebb3b74ce86493e2446e8475b5c03c030789a740f9b37077",
}


def adapt_fixture(source_bytes: bytes, expected_part: str) -> tuple[dict, dict]:
    source_hash = hashlib.sha256(source_bytes).hexdigest()
    if RESULTS.get(expected_part) != source_hash:
        raise ValueError("Result does not match the frozen fixture provenance")
    saved = json.loads(source_bytes)
    fixture, arm = saved["fixture"], saved["arms"]["treatment"]
    poses, transactions = arm["finalPlacements"], arm["transactions"]
    if (
        len(poses) != 2
        or arm["finalPartCount"] != 2
        or arm["independentFinalAudit"] != {"passed": True, "components": 1}
        or len(transactions) != 1
        or transactions[0]["independentAudit"] != "passed"
        or len(transactions[0]["addedPlacements"]) != 1
        or transactions[0]["addedPlacements"][0] not in poses
        or transactions[0]["addedPlacements"][0]["partId"] != expected_part
    ):
        raise ValueError("Result lacks the expected accepted transaction and final audit")
    artifact = adapt_experimental_poses(poses, source_hash)
    parts = []
    for pose in poses:
        part = PART_BY_ID[pose["partId"]]
        color = REFINEMENT_COLORS_BY_KEY[pose["colour"]]
        frame = ldraw_source_frame(part.part_id)
        if not verified(part, color) or frame.ldraw_id != part.ldraw_id:
            raise ValueError("Unreviewed part colour or source identity")
        parts.append(
            BrickPlacement(part, GridPosition(*pose["position"]), pose["rotation"], color.key)
        )
    grid = tuple(fixture["grid"])
    protected = frozenset(tuple(cell) for cell in fixture["protectedMicrocells"])
    state = Assembly.build(
        tuple(parts), np.ones(grid, dtype=bool), protected, fixture["partCap"], Work()
    )
    state.audit(fixture["partCap"], Work())
    provenance = {
        "inputSha256": source_hash,
        "baselineHashes": {"source": source_hash},
        "sourceMeaning": (
            "SHA-256 of the frozen synthetic result; original target has no separate recorded hash"
        ),
        "finalAudit": "passed",
        "transactionAudits": ["passed"],
        "freshIndependentAudit": "passed",
        "expectedPart": expected_part,
    }
    return artifact, provenance


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--part", choices=tuple(RESULTS), required=True)
    args = parser.parse_args()
    artifact, provenance = adapt_fixture(args.source.read_bytes(), args.part)
    args.output.mkdir(parents=True, exist_ok=False)
    for name, value in (("canonical-artifact.json", artifact), ("provenance.json", provenance)):
        (args.output / name).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
