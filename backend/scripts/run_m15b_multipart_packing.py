"""Run the bounded offline M15B multi-part incremental packing experiment."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.conversion import core  # noqa: E402
from app.conversion.m15b_multipart_packing import (  # noqa: E402
    DEFAULT_MAX_CANDIDATES,
    DEFAULT_MAX_LIVE_CANDIDATES,
    DEFAULT_MAX_OPERATIONS,
    DEFAULT_MAX_WALL_SECONDS,
    MultipartPackingFailure,
    MultipartPackingLimits,
    PackingOutcome,
    convert_multipart_incrementally,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--grid", type=int, nargs=3, metavar=("WIDTH", "DEPTH", "HEIGHT"), required=True
    )
    parser.add_argument("--max-parts", type=int, required=True)
    parser.add_argument("--max-operations", type=int, default=DEFAULT_MAX_OPERATIONS)
    parser.add_argument("--max-candidates", type=int, default=DEFAULT_MAX_CANDIDATES)
    parser.add_argument("--max-live-candidates", type=int, default=DEFAULT_MAX_LIVE_CANDIDATES)
    parser.add_argument("--max-wall-seconds", type=float, default=DEFAULT_MAX_WALL_SECONDS)
    arguments = parser.parse_args()
    if not arguments.source.is_file():
        print("Source path must name a readable GLB file.", file=sys.stderr)
        return 2
    source = arguments.source.read_bytes()
    preflight = {
        "schemaVersion": "m15b-multipart-packing-run-state-v1",
        "status": "running",
        "sourceSha256": sha256(source).hexdigest(),
        "grid": asdict(core.GridSize(*arguments.grid)),
        "maxParts": arguments.max_parts,
        "maxOperations": arguments.max_operations,
        "maxCandidates": arguments.max_candidates,
        "maxLiveCandidates": arguments.max_live_candidates,
        "maxWallSeconds": arguments.max_wall_seconds,
    }
    _write(arguments.output, preflight)
    print("M15B: source loaded; generating local supported candidates.", flush=True)
    try:
        result = convert_multipart_incrementally(
            source,
            grid_size=core.GridSize(*arguments.grid),
            limits=MultipartPackingLimits(
                max_parts=arguments.max_parts,
                max_operations=arguments.max_operations,
                max_candidates=arguments.max_candidates,
                max_live_candidates=arguments.max_live_candidates,
                max_wall_seconds=arguments.max_wall_seconds,
            ),
        )
    except KeyboardInterrupt:
        _write(arguments.output, {**preflight, "status": "interrupted"})
        print("M15B: interrupted; run-state record was retained.", file=sys.stderr)
        return 130
    except MultipartPackingFailure as error:
        _write(arguments.output, {**preflight, "status": "failed", "failureReason": str(error)})
        print(f"M15B: construction failed: {error}", file=sys.stderr)
        return 1
    record = {
        **preflight,
        "status": result.outcome.value,
        "actualPartCount": result.model.part_count,
        "fidelity": asdict(result.model.metadata.fidelity),
        "diagnostics": asdict(result.diagnostics),
    }
    _write(arguments.output, record)
    print(
        f"M15B: {result.outcome.value} with {result.model.part_count} parts, "
        f"surface coverage {result.diagnostics.coverage_fraction:.3f}.",
        flush=True,
    )
    return 0 if result.outcome == PackingOutcome.COMPLETED else 1


def _write(path: Path, record: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
