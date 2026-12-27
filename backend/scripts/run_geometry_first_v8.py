"""Run offline V8 on a GLB and retain diagnostics even if conversion is incomplete."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter
from dataclasses import asdict, fields
from hashlib import sha256
from math import isfinite
from pathlib import Path
from time import monotonic, sleep
from typing import Any, cast

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

DEFAULT_MAX_WALL_SECONDS = 180.0
DEFAULT_MAX_STAGE_SECONDS = 75.0
SUPERVISOR_POLL_SECONDS = 0.2
STATE_REPLACE_ATTEMPTS = 6
STATE_REPLACE_RETRY_SECONDS = 0.01
WINDOWS_FILE_IN_USE_ERRORS = {5, 32}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    scale = parser.add_mutually_exclusive_group(required=True)
    scale.add_argument("--width-studs", type=int)
    scale.add_argument("--width-mm", type=float)
    scale.add_argument("--grid", type=int, nargs=3, metavar=("WIDTH", "DEPTH", "PLATES"))
    parser.add_argument("--up-axis", choices=("x", "y", "z"), default="y")
    parser.add_argument(
        "--construction-mode", choices=("solid", "hollow-reinforced"), default="solid"
    )
    parser.add_argument("--shell-thickness-mm", type=float)
    parser.add_argument(
        "--compare-baseline", type=Path, help="Compare with a saved V8.5 subject at its own scale."
    )
    parser.add_argument("--expected-sha256")
    parser.add_argument("--max-parts", type=int)
    parser.add_argument(
        "--roi",
        type=int,
        nargs=6,
        metavar=("X0", "Y0", "Z0", "X1", "Y1", "Z1"),
        help="Inspection bounds in oriented studs, studs, plates. Upper bounds are exclusive.",
    )
    parser.add_argument("--source-color", action="store_true", help="Sample verified part colours.")
    refinement = parser.add_mutually_exclusive_group()
    refinement.add_argument("--refine-exterior", action="store_true", help="Apply offline V8.3.")
    refinement.add_argument(
        "--reconstruct-surface", action="store_true", help="Apply offline V8.4."
    )
    refinement.add_argument("--connect-foundation", action="store_true", help="Apply offline V8.5.")
    refinement.add_argument(
        "--refine-boundary", action="store_true", help="Apply offline V8.7 to saved V8.6."
    )
    parser.add_argument(
        "--reuse-baseline", type=Path, help="Reuse the previous version's assembly."
    )
    parser.add_argument("--split-attempts", type=int)
    parser.add_argument("--slope-attempts", type=int)
    parser.add_argument("--reconstruction-attempts", type=int)
    parser.add_argument(
        "--replay-reconstruction", type=Path, help="Rebuild exports from a saved V8.4 checkpoint."
    )
    parser.add_argument("--max-input-bytes", type=int)
    parser.add_argument("--max-triangles", type=int)
    parser.add_argument("--max-vertices", type=int)
    parser.add_argument("--max-grid-cells", type=int)
    parser.add_argument("--max-sampling-work", type=int)
    parser.add_argument("--max-operations", type=int)
    parser.add_argument("--max-preview-triangles", type=int)
    parser.add_argument("--max-wall-seconds", type=float, default=DEFAULT_MAX_WALL_SECONDS)
    parser.add_argument("--max-stage-seconds", type=float, default=DEFAULT_MAX_STAGE_SECONDS)
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    hollow = args.construction_mode == "hollow-reinforced"
    if any(
        not isfinite(limit) or limit <= 0
        for limit in (args.max_wall_seconds, args.max_stage_seconds)
    ):
        parser.error("Time limits must be finite and positive.")
    for name in (
        "max_parts",
        "max_input_bytes",
        "max_triangles",
        "max_vertices",
        "max_grid_cells",
        "max_sampling_work",
        "max_operations",
        "max_preview_triangles",
        "split_attempts",
        "slope_attempts",
        "reconstruction_attempts",
    ):
        value = getattr(args, name)
        if value is not None and value <= 0:
            parser.error(f"{name.replace('_', '-')} must be positive.")
    if args.expected_sha256 is not None and (
        len(args.expected_sha256) != 64
        or any(character not in "0123456789abcdef" for character in args.expected_sha256.lower())
    ):
        parser.error("Expected SHA-256 must contain 64 hexadecimal digits.")
    if args.reconstruct_surface and args.reuse_baseline is None:
        parser.error("V8.4 requires a saved V8.3 assembly via --reuse-baseline.")
    if hollow:
        if (
            (args.reuse_baseline and not args.refine_boundary)
            or args.refine_exterior
            or args.reconstruct_surface
        ):
            parser.error("Hollow construction packs a new subject before its own refinement.")
        if args.roi and args.compare_baseline:
            parser.error("The comparison maps its saved ROI onto the new grid automatically.")
    elif args.shell_thickness_mm is not None or args.compare_baseline is not None:
        parser.error("Shell thickness and comparison require hollow-reinforced mode.")
    if args.refine_boundary and (
        not hollow
        or args.reuse_baseline is None
        or args.width_studs != 64
        or args.max_parts != 10_000
        or args.expected_sha256 is None
        or args.compare_baseline
        or args.shell_thickness_mm is not None
        or args.roi
    ):
        parser.error(
            "V8.7 requires hollow-reinforced mode, a V8.6 baseline, source digest, "
            "64 studs and a 10000-part cap. Scale and ROI come from the baseline."
        )
    if (
        args.connect_foundation
        and not hollow
        and (args.reuse_baseline is None or args.expected_sha256 is None or args.max_parts is None)
    ):
        parser.error("V8.5 requires --reuse-baseline, --expected-sha256 and --max-parts.")
    if (
        args.reuse_baseline is not None
        and not (
            args.refine_exterior
            or args.reconstruct_surface
            or args.connect_foundation
            or args.refine_boundary
        )
        or not args.refine_exterior
        and (args.split_attempts or args.slope_attempts)
        or not args.reconstruct_surface
        and (args.reconstruction_attempts or args.replay_reconstruction)
    ):
        parser.error("Baseline reuse and fitting limits must match the selected refinement stage.")

    output = args.output_dir
    state_file = output / "run-state.json"
    if args.worker:
        return _convert(args, _read_state(state_file))
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        parser.error("Use a new or empty output directory to keep the run self-contained.")
    output.mkdir(parents=True, exist_ok=True)
    now = monotonic()
    state: dict[str, Any] = {
        "version": "geometry-first-v8-run-v1",
        "status": "running",
        "stage": "startup",
        "stageStartedMonotonic": now,
        "stageDurationsSeconds": {},
        "maxWallSeconds": args.max_wall_seconds,
        "maxStageSeconds": args.max_stage_seconds,
    }
    _write_json(state_file, state)
    print("V8: startup", flush=True)
    try:
        process = subprocess.Popen([sys.executable, __file__, *sys.argv[1:], "--worker"])
    except OSError as error:
        _finish(state_file, state, "failed", f"Could not launch V8 worker: {error}")
        return 1
    try:
        while True:
            try:
                current = monotonic()
                remaining = min(
                    SUPERVISOR_POLL_SECONDS,
                    now + args.max_wall_seconds - current,
                    state["stageStartedMonotonic"] + args.max_stage_seconds - current,
                )
                code = process.wait(timeout=max(0, remaining))
            except subprocess.TimeoutExpired:
                state = _read_state(state_file)
                current = monotonic()
                if current - now >= args.max_wall_seconds:
                    reason = "whole-process time limit"
                elif current - state["stageStartedMonotonic"] >= args.max_stage_seconds:
                    reason = f"{state['stage']} stage time limit"
                else:
                    continue
                process.kill()
                process.wait()
                _finish(state_file, _read_state(state_file), "resource_exhausted", reason)
                return 124
            state = _read_state(state_file)
            if state["status"] == "running":
                _finish(state_file, state, "failed", f"Worker exited unexpectedly ({code}).")
                return 1
            return code
    except KeyboardInterrupt:
        process.kill()
        process.wait()
        _finish(state_file, _read_state(state_file), "interrupted", "Keyboard interrupt.")
        return 130


def _convert(args: argparse.Namespace, state: dict[str, Any]) -> int:
    import numpy as np

    from app.conversion import core
    from app.conversion.geometry_first_v8 import (
        CELL_MM,
        DEFAULT_MAX_GRID_CELLS,
        DEFAULT_MAX_SAMPLING_WORK,
        MAX_SOURCE_VERTICES,
        CellClass,
        ResourceExhausted,
        classify_volume,
        prepare_source,
    )
    from app.conversion.packing_v8 import (
        DEFAULT_MAX_OPERATIONS,
        MAX_PARTS,
        pack_volume,
        structural_parts,
        validate_assembly,
    )
    from app.conversion.part_geometry import load_part_geometry
    from app.conversion.v8_inspection import (
        V83_RECTANGULAR_ASSETS,
        assembly_surface,
        ground_diagnostics,
        inspect_assembly,
        resolution_diagnostics,
    )
    from app.conversion.v8_outputs import (
        DEFAULT_MAX_PREVIEW_TRIANGLES,
        fidelity_metrics,
        model_export,
        part_triangles,
        render_previews,
        save_comparison,
        save_previews,
        save_volume_sections,
        voxel_surface,
    )

    output = args.output_dir
    state_file = output / "run-state.json"
    max_parts = args.max_parts or MAX_PARTS
    max_grid = args.max_grid_cells or DEFAULT_MAX_GRID_CELLS
    max_sampling = args.max_sampling_work or DEFAULT_MAX_SAMPLING_WORK
    max_operations = args.max_operations or DEFAULT_MAX_OPERATIONS
    max_preview = args.max_preview_triangles or DEFAULT_MAX_PREVIEW_TRIANGLES
    max_input = min(args.max_input_bytes or core.MAX_INPUT_BYTES, core.MAX_INPUT_BYTES)
    max_triangles = min(args.max_triangles or core.MAX_TRIANGLE_COUNT, core.MAX_TRIANGLE_COUNT)
    max_vertices = min(args.max_vertices or MAX_SOURCE_VERTICES, MAX_SOURCE_VERTICES)
    state.update(
        {
            "constructionMode": args.construction_mode,
            "requestedPartCap": args.max_parts,
            "maxParts": max_parts,
            "maxGridCells": max_grid,
            "maxSamplingWork": max_sampling,
            "maxOperations": max_operations,
            "maxPreviewTriangles": max_preview,
            "maxInputBytes": max_input,
            "maxTriangles": max_triangles,
            "maxVertices": max_vertices,
            "roiCells": args.roi,
            "sourceColorRequested": (
                args.source_color
                or args.refine_boundary
                or args.refine_exterior
                or args.reconstruct_surface
                or (args.connect_foundation and args.construction_mode == "solid")
            ),
        }
    )
    try:
        _begin(state_file, state, "mesh preparation")
        if max_parts > MAX_PARTS:
            raise ResourceExhausted(f"Part cap exceeds the V8 safety ceiling of {MAX_PARTS:,}.")
        with args.source.open("rb") as file:
            source_data = file.read(max_input + 1)
        if len(source_data) > max_input:
            raise ResourceExhausted("Input GLB exceeds the byte limit.")
        source_hash = sha256(source_data).hexdigest()
        if args.expected_sha256 is not None and source_hash != args.expected_sha256.lower():
            raise core.ConversionError("Input GLB SHA-256 does not match the expected digest.")
        grid = core.GridSize(*args.grid) if args.grid else None
        source = prepare_source(
            source_data,
            up_axis=core.Axis(args.up_axis),
            width_studs=args.width_studs,
            width_mm=args.width_mm,
            grid=grid,
            max_grid_cells=max_grid,
            max_triangles=max_triangles,
            max_vertices=max_vertices,
            source_color=bool(state["sourceColorRequested"]),
        )
        if args.connect_foundation:
            oriented = [
                core._to_lego_axes(vertex, core.Axis(args.up_axis))
                for vertex in core._load_mesh(source_data).vertices.tolist()
            ]
            state["orientedSourceMinimum"] = np.asarray(oriented).min(axis=0).tolist()
        shape = (source.grid.width_studs, source.grid.depth_studs, source.grid.height_plates)
        roi_cells = tuple(args.roi) if args.roi else None
        if roi_cells is not None and any(
            not 0 <= low < high <= dimension
            for low, high, dimension in zip(roi_cells[:3], roi_cells[3:], shape, strict=True)
        ):
            raise core.ConversionError(
                "ROI bounds must be increasing and within the selected grid."
            )
        _write_json(
            output / "source-metadata.json",
            {
                **source.metadata,
                "sourceSha256": source_hash,
                "inputBytes": len(source_data),
            },
        )
        state["sourceSha256"] = source_hash
        state["grid"] = asdict(source.grid)
        if args.refine_boundary:
            from app.conversion.v87_run import run_boundary_refinement

            status, reason = run_boundary_refinement(
                args,
                state,
                source,
                begin=lambda stage: _begin(state_file, state, stage),
                write_json=_write_json,
            )
            _finish(state_file, state, status, reason)
            return 0 if status == "completed" else 1
        _begin(state_file, state, "volume classification")
        volume = classify_volume(source, max_sampling)
        target_count = int(np.count_nonzero(volume.target))
        usable = target_count > 0 and (source.watertight or volume.unanimous_interior_cells > 0)
        _write_json(
            output / "geometry-diagnostics.json",
            {
                "gridAxes": ["xStuds", "yStuds", "zPlates"],
                "cellMm": CELL_MM,
                "grid": asdict(source.grid),
                "classKeys": {kind.name: kind.value for kind in CellClass},
                "classes": {
                    kind.name.lower(): int(np.count_nonzero(volume.classes == kind))
                    for kind in CellClass
                },
                "targetCells": target_count,
                "observedSurfaceCells": int(np.count_nonzero(volume.observed_surface)),
                "protectedCells": source.grid.cell_count - target_count,
                "unanimousInteriorCells": volume.unanimous_interior_cells,
                "usableForPacking": usable,
                "samplingWork": volume.sampling_work,
                "fractionalOccupancy": "not computed",
            },
        )
        np.savez_compressed(
            output / "geometry-classes.npz",
            classes=volume.classes,
            target=volume.target,
            observed_surface=volume.observed_surface,
            protected=~volume.target,
        )
        if args.construction_mode == "hollow-reinforced":
            from app.conversion.v86_run import run_hollow

            if not usable:
                raise core.ConversionError(
                    "Source classification could not establish a usable volume."
                )
            status, reason = run_hollow(
                args,
                state,
                source,
                volume,
                source_data,
                begin=lambda stage: _begin(state_file, state, stage),
                write_json=_write_json,
            )
            _finish(state_file, state, status, reason)
            return 0 if status == "completed" else 1
        if args.connect_foundation:
            from app.conversion.v85_run import run_foundation

            status, reason = run_foundation(
                args,
                state,
                source,
                volume,
                begin=lambda stage: _begin(state_file, state, stage),
                write_json=_write_json,
            )
            _finish(state_file, state, status, reason)
            return 0 if status == "completed" else 1

        if args.reconstruct_surface and usable:
            from app.conversion.v84_run import run_reconstruction

            status, reason = run_reconstruction(
                args,
                state,
                source,
                volume,
                output,
                begin=lambda stage: _begin(state_file, state, stage),
                write_json=_write_json,
            )
            _finish(state_file, state, status, reason)
            return 0 if status == "completed" else 1

        if args.refine_exterior and usable:
            from app.conversion.v83_run import run_refinement

            status, reason = run_refinement(
                args,
                state,
                source,
                volume,
                output,
                begin=lambda stage: _begin(state_file, state, stage),
                write_json=_write_json,
            )
            _finish(state_file, state, status, reason)
            return 0 if status == "completed" else 1

        _begin(state_file, state, "source and volume previews")
        extent_mm = [size * pitch for size, pitch in zip(volume.target.shape, CELL_MM, strict=True)]
        diag = float(np.linalg.norm(source.vertices_mm.max(axis=0)))
        source_triangles = source.vertices_mm[source.faces]
        if len(source_triangles) > max_preview:
            raise ResourceExhausted("Source mesh exceeds the preview triangle limit.")
        source_preview = render_previews(source_triangles, extent_mm, (118, 153, 190))
        save_previews(output, "source", source_preview)
        discrete_triangles = voxel_surface(volume.target, max_preview)
        discrete_preview = render_previews(discrete_triangles, extent_mm, (49, 175, 165))
        save_previews(output, "discretized", discrete_preview)
        save_volume_sections(output, volume)
        comparison = {"Source mesh": source_preview, "Discretized target": discrete_preview}
        stages = {
            "source": (source_preview, source_triangles),
            "discretized": (discrete_preview, discrete_triangles),
        }
        save_comparison(output, comparison)
        if not usable:
            _write_json(output / "fidelity-metrics.json", fidelity_metrics(stages, diag))
            _write_json(
                output / "resolution-diagnostics.json",
                resolution_diagnostics(
                    source, volume.target, np.zeros_like(volume.target), roi_cells
                ),
            )
            bounds_mm = np.array(((0, 0, 0), extent_mm))
            _write_json(
                output / "ground-diagnostics.json",
                ground_diagnostics(
                    source_triangles, volume.target, np.zeros_like(volume.target), bounds_mm
                ),
            )
            for name, (preview, _) in stages.items():
                for view, mask in preview.masks.items():
                    mask.save(output / f"silhouette-{name}-{view}.png")
            uncertainty_reason = (
                "Open source has no interior agreed on by all three axes."
                if target_count
                else "No source cells met the volume policy."
            )
            _finish(state_file, state, "failed", uncertainty_reason)
            return 1

        _begin(state_file, state, "construction")
        packed = pack_volume(volume.target, max_parts=max_parts, max_operations=max_operations)
        _write_json(
            output / "packing-diagnostics.json",
            {
                "partCount": len(packed.placements),
                "candidateEvaluations": packed.operations,
                "peakLiveCandidates": int(packed.operations > 0),
                "stopReason": packed.stop_reason,
            },
        )

        _begin(state_file, state, "mechanical validation")
        checked = validate_assembly(packed.placements, volume.target, max_parts)
        covered = int(np.count_nonzero(volume.target & checked.occupancy))
        validation = {
            field.name: getattr(checked, field.name)
            for field in fields(checked)
            if field.name != "occupancy"
        }
        _write_json(
            output / "mechanical-validation.json",
            {
                **validation,
                "passed": checked.passed,
                "stability": "not evaluated",
                "humanAssemblyFeasibility": "not evaluated",
            },
        )
        np.savez_compressed(
            output / "assembly-occupancy.npz",
            occupied=checked.occupancy,
            missing=volume.target & ~checked.occupancy,
            ground_contact=checked.occupancy[:, :, 0],
        )
        state["partCount"] = len(packed.placements)
        state["coverage"] = covered / target_count
        state["mechanicalValidationPassed"] = checked.passed
        reason = packed.stop_reason
        outcome_stage = None
        if reason or covered != target_count:
            outcome_stage = "construction"
            reason = reason or "Target cells are uncovered."
        elif not checked.passed:
            outcome_stage = "mechanical validation"
        if reason == "operation limit":
            status = "resource_exhausted"
        elif reason or not checked.passed:
            status = "incomplete"
            reason = reason or "Assembly did not pass the mechanical validation gates."
        else:
            status = "completed"

        _begin(state_file, state, "assembly export")
        prefix = "" if status == "completed" else "diagnostic-"
        if packed.placements:
            canonical, bom, ldraw = model_export(
                source,
                source_hash,
                packed.placements,
                checked,
                args.max_parts,
                packed.operations,
                status,
            )
            _write_json(output / f"{prefix}canonical-lego-model.json", canonical)
            _write_json(output / f"{prefix}parts-list.json", bom)
            (output / f"{prefix}model.ldr").write_text(ldraw, encoding="utf-8")

        _begin(state_file, state, "frozen fidelity")
        triangles, render_types = part_triangles(packed.placements, max_preview)
        lego_preview = render_previews(triangles, extent_mm, (181, 183, 185))
        render_label = "LEGO assembly" if status == "completed" else f"LEGO diagnostic ({status})"
        comparison[f"{render_label}, mesh and body proxies"] = lego_preview
        save_comparison(output, comparison)
        stages["lego"] = (lego_preview, voxel_surface(checked.occupancy, max_preview))
        for name, (preview, _) in stages.items():
            for view, mask in preview.masks.items():
                mask.save(output / f"silhouette-{name}-{view}.png")
        metrics = fidelity_metrics(stages, diag)
        # Separate the nominal envelope from the visual mesh used for silhouettes.
        metrics.update(
            {
                "legoPreviewRepresentations": render_types,
                "surfaceDistanceUsesNominalBodyEnvelope": True,
                "targetCoverage": covered / target_count,
                "missingTargetCells": target_count - covered,
                "excessOccupiedCells": checked.protected_cells_filled,
                "targetToAssemblyGridIoU": covered
                / (target_count + checked.protected_cells_filled),
                "sourceVolumetricIoU": "unavailable: no independently established reference volume",
            }
        )
        _write_json(output / "fidelity-metrics.json", metrics)

        _begin(state_file, state, "resolution and geometry audit")
        bounds_mm = np.array(((0, 0, 0), extent_mm))
        roi_mm = np.asarray(roi_cells).reshape(2, 3) * CELL_MM if roi_cells else None
        _write_json(
            output / "resolution-diagnostics.json",
            resolution_diagnostics(source, volume.target, checked.occupancy, roi_cells),
        )
        _write_json(
            output / "ground-diagnostics.json",
            ground_diagnostics(source_triangles, volume.target, checked.occupancy, bounds_mm),
        )
        visual = assembly_surface(packed.placements, checked.occupancy, max_preview)
        _write_json(
            output / "preview-geometry.json",
            {
                "catalogueAssetAvailability": {
                    part.part_id: (
                        part.part_id not in V83_RECTANGULAR_ASSETS
                        and load_part_geometry(part.part_id) is not None
                    )
                    for part in structural_parts()
                },
                "triangles": len(visual.triangles),
                "representationCounts": dict(Counter(visual.representations)),
                "exteriorRepresentationCounts": dict(
                    Counter(
                        representation
                        for representation, exterior in zip(
                            visual.representations, visual.exterior, strict=True
                        )
                        if exterior
                    )
                ),
                "representationByPlacementIndex": visual.representations,
            },
        )

        _begin(state_file, state, "shaded previews, depth and appearance")
        colored, depth, color = inspect_assembly(
            output, source, stages["lego"][1], visual, packed.placements, bounds_mm, roi_mm, status
        )
        metrics["depthDifference"] = depth
        _write_json(output / "fidelity-metrics.json", metrics)
        _write_json(output / "colour-diagnostics.json", color)
        if args.source_color and colored:
            canonical, bom, ldraw = model_export(
                source, source_hash, colored, checked, args.max_parts, packed.operations, status
            )
            _write_json(output / f"{prefix}source-color-canonical-lego-model.json", canonical)
            _write_json(output / f"{prefix}source-color-parts-list.json", bom)
            (output / f"{prefix}source-color-model.ldr").write_text(ldraw, encoding="utf-8")
        _finish(state_file, state, status, reason, outcome_stage=outcome_stage)
        return 0 if status == "completed" else 1
    except KeyboardInterrupt:
        _finish(state_file, state, "interrupted", "Keyboard interrupt.")
        return 130
    except (ResourceExhausted, MemoryError) as error:
        _finish(state_file, state, "resource_exhausted", str(error) or "Memory limit reached.")
        return 1
    except (core.ConversionError, OSError, ValueError) as error:
        _finish(state_file, state, "failed", str(error))
        return 1


def _write_json(path: Path, record: dict[str, Any]) -> None:
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(record, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    for attempt in range(STATE_REPLACE_ATTEMPTS):
        try:
            temporary.replace(path)
            return
        except PermissionError as error:
            # Windows can deny replacement while a reader has the state file open.
            if (
                getattr(error, "winerror", None) not in WINDOWS_FILE_IN_USE_ERRORS
                or attempt == STATE_REPLACE_ATTEMPTS - 1
            ):
                raise
            sleep(STATE_REPLACE_RETRY_SECONDS)


def _read_state(path: Path) -> dict[str, Any]:
    return cast(dict[str, Any], json.loads(path.read_text(encoding="utf-8")))


def _begin(path: Path, state: dict[str, Any], stage: str) -> None:
    now = monotonic()
    elapsed = now - state["stageStartedMonotonic"]
    print(f"V8: {state['stage']} finished in {elapsed:.2f}s. Starting {stage}.", flush=True)
    state["stageDurationsSeconds"][state["stage"]] = round(elapsed, 3)
    state.update({"stage": stage, "stageStartedMonotonic": now})
    _write_json(path, state)


def _finish(
    path: Path,
    state: dict[str, Any],
    status: str,
    reason: str | None,
    *,
    outcome_stage: str | None = None,
) -> None:
    state["stageDurationsSeconds"][state["stage"]] = round(
        monotonic() - state["stageStartedMonotonic"], 3
    )
    state.update(
        {"status": status, "reason": reason, "outcomeStage": outcome_stage or state["stage"]}
    )
    _write_json(path, state)
    print(f"V8: {status} at {state['stage']}{'. ' + reason if reason else ''}", flush=True)


if __name__ == "__main__":
    raise SystemExit(main())
