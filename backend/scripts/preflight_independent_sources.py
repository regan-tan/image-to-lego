"""Inspect frozen source identities before independent benchmark preparation."""

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from app.conversion.core import Axis, ConversionError
from app.conversion.geometry_first_v8 import prepare_source


def inspect_sources(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    """Reject duplicate identities and report failures without running treatments."""
    models = manifest["models"]
    ids = [model["id"] for model in models]
    hashes = [model["sha256"] for model in models]
    if len(ids) != len(set(ids)) or len(hashes) != len(set(hashes)):
        raise ValueError("Duplicate model ID or source hash")
    results = []
    for model in models:
        result: dict[str, Any] = {"id": model["id"], "status": "blocked"}
        try:
            source = Path(model["path"]).read_bytes()
            if hashlib.sha256(source).hexdigest() != model["sha256"]:
                raise ValueError("Source SHA-256 mismatch")
            geometry = prepare_source(
                source, up_axis=Axis(model["upAxis"]), width_studs=32, source_color=True
            )
            result.update(status="source preflight passed", metadata=geometry.metadata)
        except (OSError, ValueError, ConversionError) as error:
            result["reason"] = f"{type(error).__name__}: {error}"
        results.append(result)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8-sig"))
    results = inspect_sources(manifest)
    with args.output.open("x", encoding="utf-8") as output:
        json.dump({"models": results, "baselinePrepared": False}, output, indent=2)
        output.write("\n")


if __name__ == "__main__":
    main()
