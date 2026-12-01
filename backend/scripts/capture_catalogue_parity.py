"""Capture deterministic V4 artifacts and scoped V8.4 fixtures from a backend tree.

Run with the same interpreter against an archived baseline backend and the current
backend, then compare output bytes. This does not change branches or contact services.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend-root", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--scope", choices=("v4", "v84"), required=True)
    parser.add_argument(
        "--compare-dir", type=Path, help="Require exact parity with an earlier capture."
    )
    arguments = parser.parse_args()
    backend_root = arguments.backend_root.resolve()
    if not (backend_root / "app/conversion/core.py").is_file():
        parser.error("--backend-root must contain app/conversion/core.py.")
    sys.path.insert(0, str(backend_root))
    arguments.output_dir.mkdir(parents=True, exist_ok=False)
    if arguments.scope == "v4":
        capture_v4(arguments.output_dir)
    else:
        capture_v84(arguments.output_dir)
    if arguments.compare_dir is not None:
        compare_captures(arguments.compare_dir, arguments.output_dir)


def compare_captures(before: Path, after: Path) -> None:
    previous_files = {path.name for path in before.glob("*.json")}
    current_files = {path.name for path in after.glob("*.json")}
    if not previous_files or previous_files != current_files:
        raise ValueError("Parity captures must have the same nonempty set of JSON files.")
    for name in sorted(previous_files):
        if (before / name).read_bytes() != (after / name).read_bytes():
            raise ValueError(f"Parity capture differs: {name}")
    print(f"Verified {len(previous_files)} byte-identical artifacts", flush=True)


def capture_v4(output: Path) -> None:
    from app.conversion import benchmark, core
    from app.workers.conversion_worker import serialize_lego_model

    for case in benchmark.synthetic_cases():
        model = core.convert_glb(
            benchmark.glb_bytes(case.mesh),
            core.ConversionSettings(
                target_parts=100,
                up_axis=case.up_axis,
                algorithm_version=core.SURFACE_GRID_V4,
            ),
        )
        # Includes ordered poses, colours, inventory mappings, instructions and
        # mechanical diagnostics, beyond the benchmark's aggregate metrics.
        artifact = serialize_lego_model(model)
        (output / f"{case.case_id}.json").write_bytes(artifact)
        print(f"Captured V4 {case.case_id}: {len(model.placements)} placements", flush=True)


def capture_v84(output: Path) -> None:
    import numpy as np

    from app.conversion import core
    from app.conversion.geometry_first_v8 import SourceGeometry
    from app.conversion.v8_outputs import (
        DEFAULT_MAX_PREVIEW_TRIANGLES,
        model_export,
        part_triangles,
    )
    from app.conversion.v83_mechanics import (
        AssemblyIndex,
        components,
        eligible_parts,
        validate_final,
    )
    from app.conversion.v83_surface import assembly_bodies

    parts = eligible_parts(expanded=True)
    for key in ("11477", "15068", "3040b"):
        for angle in (0, 90, 180, 270):
            # Same low-row support fixture used by test_v84_reconstruction,
            # rotated together to exercise every supported upright orientation.
            support_x, support_y = {0: (0, 0), 90: (0, 1), 180: (1, 0), 270: (0, 0)}[angle]
            if key == "15068" and angle == 180:
                support_y = 1
            if key == "15068" and angle == 270:
                support_x = 1
            placements = (
                core.BrickPlacement(parts["3024"], core.GridPosition(support_x, support_y, 0), 0),
                core.BrickPlacement(parts[key], core.GridPosition(0, 0, 1), angle),
            )
            allowed = np.ones((2, 2, 4), dtype=bool)
            index = AssemblyIndex.build(placements, allowed, expanded=True)
            mechanical, details = validate_final(index, components(index.links), 2)
            if not mechanical.passed or mechanical.connection_edges != 1:
                raise RuntimeError(f"Invalid support fixture: {key}/{angle}")
            bodies, _ = assembly_bodies(placements)
            faces = np.arange(bodies.size // 3).reshape(-1, 3)
            source = SourceGeometry(
                bodies.reshape(-1, 3), faces, faces, core.GridSize(2, 2, 4), True, {}, None
            )
            model, bom, ldraw = model_export(
                source,
                "a" * 64,
                placements,
                mechanical,
                2,
                1,
                "completed",
                refined=True,
                reconstruction=True,
            )
            triangles, representations = part_triangles(placements, DEFAULT_MAX_PREVIEW_TRIANGLES)
            record = {
                "model": model,
                "bom": bom,
                "ldraw": ldraw,
                "mechanical": details,
                "visualTrianglesMm": triangles.tolist(),
                "representations": representations,
            }
            (output / f"{key}-{angle}.json").write_text(
                json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8"
            )
            print(f"Captured V8.4 {key}/{angle}", flush=True)


if __name__ == "__main__":
    main()
