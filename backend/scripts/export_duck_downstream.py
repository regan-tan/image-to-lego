"""Export a saved, independently audited Duck B1 pose list without reconstruction."""

import argparse
import hashlib
import json
from pathlib import Path

from app.conversion.experimental_artifact import adapt_experimental_poses


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source_bytes = args.source.read_bytes()
    saved = json.loads(source_bytes)
    transactions = saved["result"]["transactions"]
    if (
        saved["model"] != "duck"
        or saved["arm"] != "B1"
        or saved["baseline"]["qualified"] is not True
        or saved["baseline"]["ordered_placements_match"] is not True
        or saved["baseline"]["audit"] != "passed"
        or saved["baseline"]["stage"] != "complete"
        or saved["finalAudit"] != "passed"
        or len(transactions) != 2
        or any(transaction["independentAudit"] != "passed" for transaction in transactions)
    ):
        raise ValueError("Expected the independently audited Duck B1 result")
    poses = saved["result"]["finalPlacements"]
    if len(poses) != 1979:
        raise ValueError("Unexpected Duck placement count")
    source_hash = saved["baseline"]["hashes"]["source"]
    artifact = adapt_experimental_poses(poses, source_hash)
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "canonical-artifact.json").write_text(
        json.dumps(artifact, indent=2) + "\n", encoding="utf-8"
    )
    (args.output / "provenance.json").write_text(
        json.dumps(
            {
                "inputSha256": hashlib.sha256(source_bytes).hexdigest(),
                "baselineHashes": saved["baseline"]["hashes"],
                "finalAudit": saved["finalAudit"],
                "transactionAudits": [t["independentAudit"] for t in transactions],
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
