"""Replay the frozen 80-stud assembly, then compare two offline recovery arms."""

import argparse
import json
import subprocess
import sys
from collections import Counter, deque
from dataclasses import asdict
from math import ceil
from pathlib import Path
from time import monotonic
from typing import Any

import numpy as np
from PIL import Image

from app.conversion.core import BrickPlacement
from app.conversion.geometry_first_v8 import CELL_MM, SourceGeometry, SourceVolume
from app.conversion.packing_v8 import MAX_PARTS, MechanicalResult
from app.conversion.v8_inspection import AssemblySurface
from app.conversion.v8_outputs import model_export, voxel_surface
from app.conversion.v8_visuals import VISUAL_VIEWS
from app.conversion.v83_mechanics import AssemblyIndex
from app.conversion.v83_surface import capture
from app.conversion.v85_foundation import FOUNDATION_HEIGHT, Foundation, lift, validate_foundation
from app.conversion.v85_inspection import placement_colours
from app.conversion.v86_inspection import fidelity
from app.conversion.v86_run import _colour, _coverage
from app.conversion.v86_shell import ShellPlan
from app.conversion.v87_run import _metric_summary, _saved_placements
from app.conversion.v88_migration import SOURCE_SHA256
from app.conversion.v88_pose import adapt_legacy
from app.conversion.v89_measurements import measure_physical
from app.conversion.v812_planning import Features, adaptive_shell, regional_counts
from app.conversion.v813_coverage import (
    center_occupancy,
    consolidate,
    missing_classes,
    recover,
    stock_shapes,
)
from scripts.run_geometry_first_v88 import _canonical, _json, _write
from scripts.run_geometry_first_v810 import ROOT, _working_set, baseline, digest, load_study
from scripts.run_geometry_first_v812 import (
    GATE,
    HISTORICAL_COVERAGE_TOLERANCE,
    PEAK_MEMORY_LIMIT,
    TRIANGLE_LIMIT,
    check_memory,
    prepare,
    selection_failures,
)
from scripts.v89_principal import _authentic_visual, _ground_interfaces

WIDTH = 80
VERSION = "geometry-first-v8.13"
RECTANGLE_LIMIT = 250_000
CONSOLIDATION_LIMIT = 250_000
PARTIAL_CELL = 7
STAGES = {
    "reference": 110,
    "arm-a": 160,
    "arm-b": 180,
    "arm-c": 180,
    "comparison": 180,
}
ARMS = ("arm-a", "arm-b", "arm-c")
CHECKPOINTS = (
    "human-bust-64-v89",
    "human-bust-64-v812",
    "human-bust-80-v812",
    "human-bust-96-v812",
)
CLASS_NAMES = [
    "none",
    "missing adaptive shell",
    "missing adaptive reinforcement",
    "missing historical shell outside adaptive demand",
    "missing historical reinforcement outside adaptive demand",
    "intentional cavity",
    "historically protected exterior",
    "partial body intersection",
    "full body coverage",
]


def verify_manifest(path: Path) -> int:
    rows = _json(path / "artifact-manifest.json")
    for name, row in rows.items():
        file = path / name
        if file.stat().st_size != row["bytes"] or digest(file) != row["sha256"]:
            raise ValueError(f"Archive digest mismatch: {file}")
    return len(rows)


def audit_rows(path: Path, final: tuple[BrickPlacement, ...]) -> None:
    rows = _json(path / "canonical-lego-model.json")["placements"]
    poses = tuple(adapt_legacy(p, row["colorId"]) for p, row in zip(final, rows, strict=True))
    if (
        json.loads(json.dumps(_canonical(poses, True)["placements"]))
        != _json(path / "canonical-physical-poses.json")["placements"]
    ):
        raise ValueError("Physical pose mismatch.")
    if [
        row
        for row in (path / "model.ldr").read_text(encoding="utf-8").splitlines()
        if row.startswith("1 ")
    ] != [p.type_one() for p in poses]:
        raise ValueError("LDraw pose mismatch.")
    if Counter((p.part_id, p.color_id) for p in poses) != {
        (row["partId"], row["colorId"]): row["quantity"]
        for row in _json(path / "parts-list.json")["parts"]
    }:
        raise ValueError("Inventory mismatch.")


def metrics_for(
    source: SourceGeometry,
    volume: SourceVolume,
    parts: tuple[BrickPlacement, ...],
    roi: np.ndarray,
) -> dict[str, Any]:
    discrete = voxel_surface(volume.target, TRIANGLE_LIMIT)
    bounds = np.asarray(((0, 0, 0), np.asarray(volume.target.shape) * CELL_MM))
    physical_width_mm = float(np.ptp(source.vertices_mm[:, 0]))
    metrics = {}
    for name, box in (("full", bounds), ("head", roi)):
        evidence = capture(source, parts, box, clip=name == "head")
        row = fidelity(source, parts, evidence, discrete)
        row["scaleNormalizedVisibleSymmetricDistance"] = {
            key.removesuffix("Mm"): value / physical_width_mm
            for key, value in row["visibleSurfaceDistance"].items()
            if key.endswith("Mm") and isinstance(value, (float, int))
        }
        metrics[name] = row
        del evidence
        check_memory()
    return {
        "summary": {name: _metric_summary(row) for name, row in metrics.items()},
        "candidate": metrics,
    }


def coverage_for(
    volume: SourceVolume,
    adaptive: ShellPlan,
    historical: ShellPlan,
    occupancy: np.ndarray,
    roi: np.ndarray,
) -> dict[str, Any]:
    return {
        "adaptive": _coverage(volume, adaptive, occupancy, roi),
        "historical": _coverage(volume, historical, occupancy, roi),
        "retainedIntentionalCavityCells": int((adaptive.hollow & ~occupancy).sum()),
        "positiveBodyProtectedIntersections": 0,
        "additionalAuthorizedExteriorVolumeMm3": 0,
    }


def historical_requirements(coverage: dict[str, Any], old: dict[str, Any]) -> dict[str, Any]:
    requirements = {}
    for scope in ("full", "head"):
        requirements[scope] = {}
        for material in ("shell", "reinforcement"):
            current = coverage[scope][material]
            threshold = old[scope][material]["coverage"] - HISTORICAL_COVERAGE_TOLERANCE
            needed = ceil(threshold * current["cells"])
            requirements[scope][material] = {
                "referenceCoverage": old[scope][material]["coverage"],
                "minimumCoverage": threshold,
                "requiredOccupiedCells": needed,
                "currentOccupiedCells": current["cells"] - current["missing"],
                "additionalCellsNeeded": max(0, needed - current["cells"] + current["missing"]),
            }
    return requirements


def historical_capacity(path: Path, old: dict[str, Any]) -> None:
    """Lower-bound historical additions on the unchanged V8.12-B envelopes."""
    requirements = _json(path / "global-allocation.json")["historicalRequirements"]
    roi = np.asarray(old["headRoiMm"]) * WIDTH / 64 / CELL_MM
    low = np.floor(roi[0] + 1e-8).astype(int)
    high = np.ceil(roi[1] - 1e-8).astype(int)
    sections = {
        "full": (slice(None),) * 3,
        "head": tuple(slice(a, b) for a, b in zip(low, high, strict=True)),
    }
    report = {}
    with np.load(path / "missing-material-and-attachment.npz", allow_pickle=False) as maps:
        occupied = maps["historicalCellCentreOccupied"]
        reachable = maps["optimisticallyReachable"]
        capacity = maps["maxRectangleCells"]
        for scope, section in sections.items():
            report[scope] = {}
            for material in ("shell", "reinforcement"):
                selected = maps[f"historical{material.title()}"] & ~occupied
                weights = np.sort(1 / capacity[section][(selected & reachable)[section]])
                required = requirements[scope][material]["additionalCellsNeeded"]
                report[scope][material] = {
                    "requiredAdditionalCells": required,
                    "maximumReachableCellsIgnoringOverlaps": len(weights),
                    "unreachableEvenIgnoringOverlaps": max(0, required - len(weights)),
                    "optimisticPartsForRequiredCells": ceil(float(weights[:required].sum()) - 1e-9)
                    if len(weights) >= required
                    else None,
                }
    _write(path / "historical-capacity-bound.json", report)


def material_regions(
    classes: np.ndarray,
    maps: dict[str, np.ndarray],
    features: Features,
) -> tuple[list[dict[str, Any]], np.ndarray]:
    """Six-connected union regions. Demand categories are exclusive within each region."""
    cells = {tuple(row) for row in np.argwhere(classes).tolist()}
    region_map = np.zeros(classes.shape, dtype=np.int32)
    reports = []
    stock = stock_shapes()
    for seed in sorted(cells):
        if seed not in cells:
            continue
        cells.remove(seed)
        region = [seed]
        queue = deque(region)
        while queue:
            x, y, z = queue.popleft()
            for point in (
                (x - 1, y, z),
                (x + 1, y, z),
                (x, y - 1, z),
                (x, y + 1, z),
                (x, y, z - 1),
                (x, y, z + 1),
            ):
                if point in cells:
                    cells.remove(point)
                    region.append(point)
                    queue.append(point)
        points = np.asarray(region)
        chosen = tuple(points.T)
        region_map[chosen] = len(reports) + 1
        sizes = maps["maxRectangleCells"][chosen]
        footprints = int(np.bitwise_or.reduce(maps["geometricStockShapeOptions"][chosen]))
        visible = features.projected[chosen]
        bins, counts = np.unique(features.region_ids[chosen], return_counts=True)
        start, end = points.min(axis=0), points.max(axis=0) + 1
        available = np.array(
            [
                maps[key][chosen].sum()
                for key in (
                    "unreserved",
                    "rectangle",
                    "directlyAttachable",
                    "optimisticallyReachable",
                )
            ],
            dtype=int,
        )
        reports.append(
            {
                "id": len(reports) + 1,
                "cells": len(region),
                "minCellInclusive": start.tolist(),
                "maxCellExclusive": end.tolist(),
                "sourceRelativeBounds": [
                    (edge / np.asarray(classes.shape)).tolist() for edge in (start, end)
                ],
                "heightPlateHistogram": dict(Counter(points[:, 2].tolist())),
                "firstHitProjectedCells": int(visible.sum()),
                "featureBins": dict(zip(bins.tolist(), counts.tolist(), strict=True)),
                "meanNormalVariationProxy": float(
                    np.average(features.measurements["normalVariation"][bins], weights=counts)
                ),
                "meanFeatureScore": float(np.average(features.scores[bins], weights=counts)),
                "exclusiveDemandCounts": np.bincount(classes[chosen], minlength=5)[1:].tolist(),
                "principalRejectionCounts": {
                    "ground or reserved envelope": len(region) - int(available[0]),
                    "no permissible rectangle": int(available[0] - available[1]),
                    "no ascending stud route": int(available[1] - available[3]),
                },
                "directlyAttachableCells": int(available[2]),
                "mayRequireIntermediateSupportCells": int(available[3] - available[2]),
                "maxCandidateStockVolumeCells": int(sizes.max()),
                "candidateStockShapes": [
                    {"partId": spec.part.part_id, "sizeCells": spec.size, "rotation": spec.angle}
                    for i, spec in enumerate(stock)
                    if footprints & (1 << i)
                ],
                "optimisticPartLowerBoundForReachableCells": ceil(
                    float((1 / np.maximum(1, sizes[maps["optimisticallyReachable"][chosen]])).sum())
                    - 1e-9
                ),
                "fullyRecoverableByAddOnlyOptimisticModel": int(available[3]) == len(region),
            }
        )
    return reports, region_map


def export_candidate(
    path: Path,
    args: argparse.Namespace,
    source: SourceGeometry,
    final: tuple[BrickPlacement, ...],
    mechanics: MechanicalResult,
    status: str,
    operations: int,
    *,
    version: str = VERSION,
) -> None:
    canonical, inventory, ldraw = model_export(
        source, SOURCE_SHA256, final, mechanics, MAX_PARTS, operations, status, refined=True
    )
    canonical["metadata"].update(
        algorithmVersion=version,
        coverageStatus=status,
        foundationCoordinates={"foundationThicknessPlates": FOUNDATION_HEIGHT},
    )
    colours = [row["colorId"] for row in canonical["placements"]]
    poses = tuple(adapt_legacy(part, colour) for part, colour in zip(final, colours, strict=True))
    physical = _canonical(poses, True)
    physical.update(algorithmVersion=version, coverageStatus=status)
    _write(path / "canonical-physical-poses.json", physical)
    _write(path / "canonical-lego-model.json", canonical)
    _write(path / "parts-list.json", inventory)
    label = "Geometry-first V" + version.rsplit("v", 1)[-1]
    (path / "model.ldr").write_text(
        ldraw.replace("Geometry-first V8 (", f"{label} (", 1), encoding="utf-8"
    )
    audit_rows(path, final)
    _, audit = _authentic_visual(
        final, args.ldraw, path / "actual-assembly.glb", colour_ids=colours
    )
    check_memory()
    _write(
        path / "export-audit.json",
        {**audit, "canonicalLDrawInventoryAgree": True, "diagnosticOnly": True},
    )


def write_maps(
    path: Path,
    classes: np.ndarray,
    maps: dict[str, np.ndarray],
    projected: np.ndarray,
    index: AssemblyIndex,
    region_map: np.ndarray,
    adaptive: ShellPlan,
    historical: ShellPlan,
    occupancy: np.ndarray,
) -> None:
    # Derive full/partial cell masks from reviewed nominal profiles. The
    # historical occupancy remains the independently rebuilt centre test.
    from app.conversion.v89_measurements import physical_cell_masks

    _, positive, full, _ = physical_cell_masks(tuple(index.placements.values()), occupancy.shape)
    physical = np.zeros_like(classes)
    physical[~index.allowed & ~adaptive.hollow] = 6
    physical[adaptive.hollow] = 5
    physical[positive & ~full] = PARTIAL_CELL
    physical[full] = 8
    np.savez_compressed(
        path / "missing-material-and-attachment.npz",
        demandClass=classes,
        physicalClass=physical,
        historicalCellCentreOccupied=occupancy,
        adaptiveShell=adaptive.shell,
        adaptiveReinforcement=adaptive.reinforcement,
        historicalShell=historical.shell,
        historicalReinforcement=historical.reinforcement,
        firstHitProjected=projected,
        connectedRegion=region_map,
        **maps,
    )
    # Counts are flattened along the viewing axis. Use the actual sparse map
    # for class intersections and exact per-region attachment coordinates.
    for name, selected in (
        ("missing-shell", (classes == 1) | (classes == 3)),
        ("missing-reinforcement", (classes == 2) | (classes == 4)),
        ("attachment-feasibility", classes > 0),
    ):
        panels = []
        for axis in (1, 0):
            reachable = (selected & maps["optimisticallyReachable"]).any(axis=axis)
            direct = (selected & maps["directlyAttachable"]).any(axis=axis)
            present = selected.any(axis=axis)
            colors = np.full((*present.shape, 3), 247, dtype=np.uint8)
            colors[present] = (177, 52, 56)
            colors[reachable] = (237, 161, 61)
            colors[direct] = (32, 128, 118)
            panels.append(
                Image.fromarray(colors.transpose(1, 0, 2)[::-1]).resize(
                    (present.shape[0] * 3, present.shape[1] * 3), Image.Resampling.NEAREST
                )
            )
        sheet = Image.new("RGB", (sum(p.width for p in panels) + 12, panels[0].height), "white")
        sheet.paste(panels[0], (0, 0))
        sheet.paste(panels[1], (panels[0].width + 12, 0))
        sheet.save(path / f"{name}.png")


def run_arm(args: argparse.Namespace, arm: str) -> None:
    path = args.output / arm
    path.mkdir()
    source, volume, features = prepare(args)
    archive = args.archive / CHECKPOINTS[2]
    saved = _json(archive / "canonical-lego-model.json")
    saved_parts = _saved_placements(saved)
    allocation = _json(archive / "part-allocation.json")
    count = allocation["foundation"]
    initial = tuple(lift(part, -FOUNDATION_HEIGHT) for part in saved_parts[:-count])
    saved_preflight = _json(archive / "preflight.json")
    projected = saved_preflight["selectedLayout"] == "projected"
    adaptive, permission, historical_shell = adaptive_shell(
        volume, features, projected_only=projected
    )
    historical = ShellPlan(
        historical_shell,
        permission & ~historical_shell,
        adaptive.hollow,
        adaptive.unreachable_shell,
        (),
    )
    old = _json(args.output / "verified-v89-baseline.json")
    roi = np.asarray(old["headRoiMm"]) * WIDTH / 64
    index = AssemblyIndex.build(initial, permission, expanded=True)
    occupancy = center_occupancy(index)
    with np.load(archive / "material-masks.npz", allow_pickle=False) as masks:
        for key, value in (
            ("permission", permission),
            ("cavity", adaptive.hollow),
            ("shell", adaptive.shell),
            ("historical_shell", historical_shell),
            ("reinforcement", adaptive.reinforcement),
            ("feature_region", features.region_ids),
            ("subject_occupied", occupancy),
        ):
            if not np.array_equal(masks[key], value):
                raise ValueError(f"Reconstructed {key} mask differs from the archive.")
        foundation = Foundation(saved_parts[-count:], masks["foundation"], {}, 0)
    original_engagements = _ground_interfaces(index, foundation)
    original_ground = tuple(p for p in initial if p.position.z == 0)
    base_coverage = coverage_for(volume, adaptive, historical, occupancy, roi)
    if base_coverage != _json(archive / "coverage.json"):
        raise ValueError("Reconstructed V8.12-B coverage differs from archive.")
    classes = missing_classes(
        adaptive.shell, adaptive.reinforcement, historical_shell, permission, occupancy
    )
    cap = MAX_PARTS - count
    if arm == "arm-c":
        equivalent = consolidate(index, cap, CONSOLIDATION_LIMIT)
        if not np.array_equal(center_occupancy(index), occupancy):
            raise ValueError("Consolidation changed historical occupancy.")
        backing = consolidate(
            index,
            cap,
            CONSOLIDATION_LIMIT,
            backing=~(features.projected | volume.observed_surface | adaptive.shell),
        )
        _write(
            path / "consolidation-candidates.json",
            {
                "equivalent": equivalent,
                "additiveNonProjectedBacking": backing,
                "accepted": [*equivalent["accepted"], *backing["accepted"]],
            },
        )
    after_stock = center_occupancy(index)
    stock = tuple(index.placements.values())
    if arm != "arm-a":
        recovery, maps = recover(
            index, classes, features.projected, features.region_ids, cap, RECTANGLE_LIMIT
        )
        _write(path / "coverage-recovery-transactions.json", recovery)
    else:
        # Zero additional slots makes a read-only feasibility query over the same proposals.
        recovery, maps = recover(
            index,
            classes,
            features.projected,
            features.region_ids,
            len(index.placements),
            RECTANGLE_LIMIT,
        )
        reports, region_map = material_regions(classes, maps, features)
        write_maps(
            path,
            classes,
            maps,
            features.projected,
            index,
            region_map,
            adaptive,
            historical,
            occupancy,
        )
        _write(
            path / "missing-material-classification.json",
            {
                "demandClasses": CLASS_NAMES[:5],
                "physicalClasses": CLASS_NAMES,
                "connectedRegionCount": len(reports),
                "regions": reports,
            },
        )
    parts = tuple(index.placements.values())
    if len(parts) > len(stock):
        bounds = np.asarray(((0, 0, 0), np.asarray(volume.target.shape) * CELL_MM))
        recoloured = _colour(parts, capture(source, parts, bounds))
        parts = (*stock, *recoloured[len(stock) :])
        index = AssemblyIndex.build(parts, permission, expanded=True)

    if tuple(p for p in parts if p.position.z == 0) != original_ground:
        raise ValueError("Foundation receivers changed.")
    engagements = _ground_interfaces(index, foundation)
    if engagements != original_engagements:
        raise ValueError("Exact foundation engagement changed.")
    final, mechanics, checks = validate_foundation(index, foundation, MAX_PARTS)
    actual = mechanics.occupancy[: permission.shape[0], : permission.shape[1], FOUNDATION_HEIGHT:]
    if np.any(occupancy & ~actual) or np.any(actual & adaptive.hollow):
        raise ValueError("Recovery lost occupied material or consumed intentional cavity.")
    coverage = coverage_for(volume, adaptive, historical, actual, roi)
    physical = measure_physical(parts, permission.shape)
    _write(
        path / "material-accounting.json",
        {
            **coverage,
            "body": physical,
            "newlyCoveredHistoricalCells": int((actual & ~occupancy).sum()),
            "newlyCoveredByStockReplacement": int((after_stock & ~occupancy).sum()),
            "recoveredByExclusiveClass": np.bincount(classes[actual & ~occupancy], minlength=5)[
                1:
            ].tolist(),
        },
    )
    mechanics_report = {
        **{key: getattr(mechanics, key) for key in asdict(mechanics) if key != "occupancy"},
        **checks,
        "passed": mechanics.passed and not mechanics.isolated,
        "exactFoundationEngagements": len(engagements),
        "foundationUnchanged": True,
    }
    _write(path / "mechanical-validation.json", mechanics_report)
    np.savez_compressed(
        path / "recovered-material.npz", recovered=actual & ~occupancy, occupied=actual
    )
    counts = regional_counts(features, parts)
    _write(
        path / "global-allocation.json",
        {
            "total": len(final),
            "foundationReserve": count,
            "subjectCap": cap,
            "originalSubject": len(initial),
            "postConsolidationSubject": len(stock),
            "recoveryReserve": cap - len(stock),
            "recoverySpent": len(parts) - len(stock),
            "unspent": MAX_PARTS - len(final),
            "optionalRefinementParts": 0,
            "byRegion": counts,
            "initialMissingByRegion": np.bincount(features.region_ids[classes > 0]).tolist(),
            "remainingMissingByRegion": np.bincount(
                features.region_ids[(classes > 0) & ~actual]
            ).tolist(),
            "historicalRequirements": historical_requirements(
                coverage["historical"], old["material"]["historicalCoverage"]
            ),
        },
    )
    _write(
        path / "part-budget-feasibility.json",
        {
            "proposalLimitReached": recovery["limitReached"],
            "exclusiveClasses": {
                CLASS_NAMES[cls]: {
                    "missingAtBaseline": int((classes == cls).sum()),
                    "nominalGridVolumeMm3": float((classes == cls).sum() * np.prod(CELL_MM)),
                    "immediatelyAttachable": int(
                        ((classes == cls) & maps["directlyAttachable"]).sum()
                    ),
                    "reachableIgnoringProposalOverlap": int(
                        ((classes == cls) & maps["optimisticallyReachable"]).sum()
                    ),
                    "remainingAfterRecovery": int(((classes == cls) & ~actual).sum()),
                    "capacityWeightedOptimisticPartLowerBound": ceil(
                        float(
                            (
                                1
                                / maps["maxRectangleCells"][
                                    (classes == cls) & maps["optimisticallyReachable"]
                                ]
                            ).sum()
                        )
                        - 1e-9
                    ),
                }
                for cls in range(1, 5)
            },
            "boundScope": "add-only stock and frozen receivers; each class bound is non-additive",
            "maxNominalStockCellVolume": int(maps["maxRectangleCells"].max()),
        },
    )
    measured = metrics_for(source, volume, parts, roi)
    _write(path / "fidelity.json", measured)
    complete = not np.any((adaptive.shell | adaptive.reinforcement) & ~actual)
    failures = selection_failures(
        measured["summary"], measured["candidate"], coverage["historical"], bool(complete), old
    )
    status = "adaptive complete diagnostic" if complete else "incomplete diagnostic"
    if arm == "arm-a":
        if final != saved_parts:
            raise ValueError("Baseline replay changed a canonical placement.")
        audit_rows(archive, final)
        for scope, values in measured["summary"].items():
            frozen = _json(archive / "fidelity.json")["summary"][scope]
            if any(
                not np.isclose(value, frozen[key], rtol=0, atol=1e-7)
                for key, value in values.items()
            ):
                raise ValueError(f"Recomputed {scope} metrics changed from the archived baseline.")
        frozen_mechanics = _json(archive / "mechanics.json")
        if mechanics_report != {**frozen_mechanics, "foundationUnchanged": True}:
            raise ValueError("Archived mechanical measurements changed.")
        _write(
            path / "verified-baseline.json",
            {
                "archivedAssembly": archive.name,
                "archiveManifest": digest(archive / "artifact-manifest.json"),
                "poseInventoryAndLDrawVerified": True,
                "masksIndependentlyReconstructed": True,
                "matchedFidelityRecomputed": True,
                "parts": allocation,
                "savedFullPrecisionFidelity": _json(archive / "fidelity.json"),
                "archivedExportAudit": _json(archive / "export-audit.json"),
            },
        )
        historical_capacity(path, old)
        # Keep the verified original bytes and original diagnostic labels.
        from shutil import copyfile

        for name in (
            "canonical-physical-poses.json",
            "canonical-lego-model.json",
            "model.ldr",
            "parts-list.json",
            "actual-assembly.glb",
            "export-audit.json",
        ):
            copyfile(archive / name, path / name)
    else:
        export_candidate(path, args, source, final, mechanics, status, int(recovery["proposals"]))
    _write(
        path / "result.json",
        {
            "status": status,
            "parts": len(final),
            "gatesFailed": failures,
            "visibleReviewRequiredForPromotion": True,
        },
    )


def checkpoint_rank(row: dict[str, Any]) -> tuple[Any, ...]:
    material = row["material"]
    adaptive = material["adaptive"]["full"]
    historical_deficit = sum(
        values["additionalCellsNeeded"]
        for scope in row["historicalRequirements"].values()
        for values in scope.values()
    )
    depth = row["fidelity"]["summary"]
    appearance_failures = sum("coverage" not in gate for gate in row["result"]["gatesFailed"])
    return (
        appearance_failures,
        adaptive["shell"]["missing"] + adaptive["reinforcement"]["missing"],
        historical_deficit,
        depth["head"]["normalizedDepthPercent"],
        depth["full"]["normalizedDepthPercent"],
        row["result"]["parts"],
    )


def compare_checkpoints(output: Path) -> dict[str, Any]:
    rows = {}
    for arm in ARMS:
        path = output / arm
        if not (path / "result.json").exists():
            continue
        rows[arm] = {
            "result": _json(path / "result.json"),
            "material": _json(path / "material-accounting.json"),
            "mechanics": _json(path / "mechanical-validation.json"),
            "export": _json(path / "export-audit.json"),
            "fidelity": _json(path / "fidelity.json"),
            "historicalRequirements": _json(path / "global-allocation.json")[
                "historicalRequirements"
            ],
        }
    eligible = [
        arm
        for arm, row in rows.items()
        if row["mechanics"]["passed"]
        and row["export"]["canonicalLDrawInventoryAgree"]
        and row["export"]["glbGeometryAndPaletteRoundTripVerified"]
    ]
    best = min(eligible, key=lambda arm: checkpoint_rank(rows[arm]), default=None)
    report = {
        "bestDiagnostic": best,
        "selectedReference": "V8.9",
        "promotion": "retained reference; frozen gates and visual review required",
        "arms": rows,
    }
    _write(output / "controlled-comparison.json", report)
    return report


def render_comparison(
    args: argparse.Namespace,
    *,
    only: str | None = None,
    additional: tuple[str, Path] | None = None,
    destination: Path | None = None,
    replacement_seed: tuple[int, int, int] | None = None,
) -> None:
    from PIL import ImageDraw

    from app.conversion.v8_visuals import camera_for, frame_lighting, rasterize, shade
    from app.conversion.v85_inspection import PREVIEW_PIXELS

    winner = _json(args.output / "controlled-comparison.json")["bestDiagnostic"]
    study, _ = load_study(args)
    mesh = study.source.vertices_mm[study.source.faces]
    indices = np.arange(len(mesh))
    appearance = study.source.appearance
    rgb = appearance.sample(indices, np.full((len(mesh), 3), 1 / 3)) if appearance else None
    if rgb is None:
        rgb = np.full((len(mesh), 3), 170)
    full = np.array((mesh.min(axis=(0, 1)), mesh.max(axis=(0, 1))))
    full[0, 2] -= FOUNDATION_HEIGHT * CELL_MM[2]
    with np.load(args.output / winner / "recovered-material.npz", allow_pickle=False) as data:
        recovered = data["recovered"]
    with np.load(
        args.output / "arm-a" / "missing-material-and-attachment.npz", allow_pickle=False
    ) as data:
        demand = data["demandClass"]
        exterior = data["firstHitProjected"] & (demand > 0)
    recovered_map = Image.new("RGB", (640, 656), "white")
    recovered_draw = ImageDraw.Draw(recovered_map)
    for column, (axis, label) in enumerate(
        ((1, "Front / rear projection"), (0, "Side projection"))
    ):
        shell = (recovered & ((demand == 1) | (demand == 3))).any(axis=axis)
        reinforcement = (recovered & ((demand == 2) | (demand == 4))).any(axis=axis)
        pixels = np.full((*shell.shape, 3), 247, dtype=np.uint8)
        pixels[shell] = (32, 128, 118)
        pixels[reinforcement] = (91, 92, 173)
        pixels[shell & reinforcement] = (66, 63, 78)
        panel = Image.fromarray(pixels.transpose(1, 0, 2)[::-1]).resize(
            (320, 600), Image.Resampling.NEAREST
        )
        recovered_draw.text((column * 320 + 8, 8), label, fill="black")
        recovered_map.paste(panel, (column * 320, 30))
    recovered_draw.text(
        (8, 638), "Teal: shell   Violet: reinforcement   Dark: both in projection", fill="black"
    )
    if only is None and additional is None:
        recovered_map.save(args.output / "recovered-shell-and-reinforcement.png")
    rng = np.asarray(recovered.shape)
    grids = np.ogrid[: rng[0], : rng[1], : rng[2]]
    # Zoom to the most affected exposed spatial bins within the lower band
    # and the broad middle/lower lateral band. Construction uses no such crops.
    active = recovered & exterior
    middle = (grids[2] >= rng[2] / 7) & (grids[2] < rng[2] / 2)
    lower = grids[2] < rng[2] / 7
    upper_lateral = (
        (grids[2] >= 0.32 * rng[2])
        & (grids[2] < 0.55 * rng[2])
        & ((grids[0] < rng[0] * 0.275) | (grids[0] > rng[0] * 0.725))
    )
    sections = {
        "matched-full": (full, ("front", "side", "rear", "perspective"), False),
        "matched-head": (study.roi, ("front", "side", "perspective"), True),
        "interior-cutaway": (full, ("perspective", "rear"), False),
    }
    for name, mask in (
        ("lower-edge", lower),
        ("shoulder-band", middle),
        ("upper-shoulder", upper_lateral),
    ):
        points = np.argwhere(exterior & mask)
        if len(points):
            coarse = points // (8, 8, 20)
            bins, counts = np.unique(coarse, axis=0, return_counts=True)
            peak = bins[np.argmax(counts)] * (8, 8, 20)
            box = np.array((peak - (6, 7, 7), peak + (14, 15, 27)))
            sections[name] = (box * CELL_MM * 64 / WIDTH, ("front", "rear", "perspective"), True)

    if winner == "arm-c":
        examples = _json(args.output / winner / "consolidation-candidates.json")["accepted"]
        if examples:
            peak = np.asarray(examples[0]["added"]["position"])
            box = np.array((peak - (2, 2, 4), peak + (7, 7, 8))) * CELL_MM * 64 / WIDTH
            sections["stock-consolidation"] = (box, ("front", "perspective"), True)
    if active.any():
        points = np.argwhere(active)
        coarse = points // (8, 8, 20)
        bins, counts = np.unique(coarse, axis=0, return_counts=True)
        peak = bins[np.argmax(counts)] * (8, 8, 20)
        box = np.array((peak - (6, 7, 7), peak + (14, 15, 27)))
        sections["recovered-exterior"] = (
            box * CELL_MM * 64 / WIDTH,
            ("front", "perspective"),
            True,
        )
    if replacement_seed is not None:
        peak = np.asarray(replacement_seed)
        box = np.array((peak - (5, 5, 7), peak + (6, 6, 8))) * CELL_MM * 64 / WIDTH
        sections["regional-stock-replacement"] = (box, ("front", "perspective"), True)
    if only is not None:
        sections = {only: sections[only]}
    if additional is not None:
        # The first four authored rows use these exact cameras and crops.
        sections.pop("recovered-exterior", None)
    height = PREVIEW_PIXELS + 24
    panels = {
        name: Image.new(
            "RGB", (PREVIEW_PIXELS * len(views), height * (5 if additional else 4)), "white"
        )
        for name, (_, views, _) in sections.items()
    }
    reused = set()
    if additional:
        for name, sheet in panels.items():
            archived = args.output / f"{name}.png"
            if archived.is_file() and name != "regional-stock-replacement":
                with Image.open(archived) as image:
                    if image.size == (sheet.width, 4 * height):
                        sheet.paste(image, (0, 0))
                        reused.add(name)
    rows = (
        ("Continuous source", None),
        ("V8.9 reference", args.baseline),
        ("V8.12-B checkpoint", args.output / "arm-a"),
        (f"V8.13 {winner} diagnostic", args.output / winner),
    )
    if additional:
        rows = (*rows, additional)
    for row, (label, path) in enumerate(rows):
        if row < 4 and len(reused) == len(sections):
            continue
        if path is None:
            surface = AssemblySurface(mesh, indices, [], np.empty(0))
            colours = rgb
        else:
            saved = _json(path / "canonical-lego-model.json")
            parts = _saved_placements(saved)
            surface, _ = _authentic_visual(
                parts,
                args.ldraw,
                None,
                colour_ids=[p["colorId"] for p in saved["placements"]],
            )
            surface.triangles[..., 2] -= FOUNDATION_HEIGHT * CELL_MM[2]
            if row >= 2:
                surface.triangles[:] *= 64 / WIDTH
            colours = placement_colours(parts)
        for name, (bounds, views, clip) in sections.items():
            if row < 4 and name in reused:
                continue
            sheet = panels[name]
            draw = ImageDraw.Draw(sheet)
            triangles = surface.triangles
            owners = surface.part_indices
            if clip or name == "interior-cutaway":
                if name == "interior-cutaway":
                    keep = (triangles[..., 1] <= full[:, 1].mean()).all(axis=1)
                else:
                    keep = (triangles.max(axis=1) >= bounds[0]).all(axis=1)
                    keep &= (triangles.min(axis=1) <= bounds[1]).all(axis=1)
                triangles, owners = triangles[keep], owners[keep]
            for column, view in enumerate(views):
                camera = camera_for(
                    bounds,
                    VISUAL_VIEWS[view],
                    PREVIEW_PIXELS,
                    perspective=view == "perspective",
                    clip=clip,
                )
                frame = rasterize(triangles, camera)
                image = shade(frame, frame_lighting(triangles, frame, camera), colours[owners])
                x, y = PREVIEW_PIXELS * column, height * row
                draw.text((x + 7, y + 5), f"{label} / {view}", fill="black")
                sheet.paste(image, (x, y + 24))
            del triangles, owners
        del surface
        check_memory()
    for name, sheet in panels.items():
        sheet.save((destination or args.output) / f"{name}.png")


def compare_preflight(args: argparse.Namespace) -> None:
    records = {}
    for name in CHECKPOINTS[1:]:
        report = _json(args.archive / name / "preflight.json")
        layouts = report["layouts"]
        feasible = [r for r in layouts if r["fitsBudget"]]
        # Projection-only demand uses a different denominator. Preserve it
        # as a diagnostic fallback and compare mandatory coverage only on
        # feasible trials evaluated with the same demand.
        common = [r for r in feasible if not r["projectionOnly"]]
        objectives = (
            "missingAdaptiveShell",
            "missingAdaptiveReinforcement",
            "missingHistoricalTarget",
            "missingProjectedCells",
            "totalParts",
        )
        preference = sorted(
            common,
            key=lambda r: (
                r["missingAdaptiveShell"] + r["missingAdaptiveReinforcement"],
                *(r[key] for key in objectives[2:]),
            ),
        )
        pareto = [
            row["layout"]
            for row in common
            if not any(
                all(alt[k] <= row[k] for k in objectives)
                and any(alt[k] < row[k] for k in objectives)
                for alt in common
            )
        ]
        records[name] = {
            "archivedSelection": report["selectedLayout"],
            "coverageAwareOrderOnCommonDemand": [row["layout"] for row in preference],
            "paretoLayoutsOnCommonDemand": pareto,
            "continuousGeometryAvailableForAlternatives": False,
            "layouts": [
                {key: value for key, value in row.items() if key != "regions"}
                | {
                    "eligibility": (
                        "capped search prefix or exceeds combined cap"
                        if not row["fitsBudget"]
                        else "unmatched adaptive denominator"
                        if row["projectionOnly"]
                        else "comparable adaptive denominator"
                    )
                }
                for row in layouts
            ],
        }
    _write(args.output / "preflight-layout-comparison.json", records)


def write_manifest(output: Path) -> None:
    rows = {}
    paths = list(output.iterdir())
    for arm in ARMS:
        arm_path = output / arm
        if arm_path.is_dir():
            paths.extend(arm_path.iterdir())
    for path in sorted(paths):
        if path.is_file() and path.name != "artifact-manifest.json" and path.suffix != ".tmp":
            rows[path.relative_to(output).as_posix()] = {
                "bytes": path.stat().st_size,
                "sha256": digest(path),
            }
    _write(output / "artifact-manifest.json", rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--stage", choices=STAGES, help=argparse.SUPPRESS)
    args = parser.parse_args()
    args.output = args.output.resolve()
    args.archive = ROOT / "artifacts/v8"
    args.baseline = args.archive / CHECKPOINTS[0]
    args.history = args.archive / "human-bust-64-v87"
    args.ldraw = ROOT / "part_geometry/ldraw_source"
    args.width = WIDTH
    protected_paths = [
        args.source,
        args.history,
        args.ldraw,
        *(args.archive / p for p in CHECKPOINTS),
    ]
    for path in protected_paths:
        resolved = path.resolve()
        if (
            args.output == resolved
            or args.output in resolved.parents
            or resolved in args.output.parents
        ):
            parser.error("Output must be independent of archives, source and authored geometry.")
    state_path = args.output / "run-state.json"
    if args.stage:
        if _json(state_path)["stages"].get(args.stage, {}).get("status") != "running":
            parser.error("The supervisor must authorize each stage.")
        try:
            if args.stage == "reference":
                if digest(args.source) != SOURCE_SHA256:
                    raise ValueError("Source hash differs from the frozen input.")
                frozen = {name: verify_manifest(args.archive / name) for name in CHECKPOINTS}
                if _json(args.archive / CHECKPOINTS[2] / "frozen-selection.json")["gate"] != GATE:
                    raise ValueError("The V8.12 selection policy changed.")
                _write(args.output / "verified-archive-digests.json", frozen)
                baseline(args)
                compare_preflight(args)
            elif args.stage == "comparison":
                render_comparison(args)
            else:
                run_arm(args, args.stage)
            check_memory()
        finally:
            _write(
                args.output / f"{args.stage}-resources.json",
                {"peakWorkingSetBytes": _working_set()},
            )
        return 0

    args.output.mkdir(parents=True, exist_ok=True)
    if any(args.output.iterdir()):
        parser.error("Use a new empty output directory.")
    _write(
        args.output / "frozen-selection.json",
        {
            "sourceSha256": SOURCE_SHA256,
            "widthStuds": WIDTH,
            "maxParts": MAX_PARTS,
            "gate": GATE,
            "stageDeadlinesSeconds": STAGES,
            "workingSetLimitBytes": PEAK_MEMORY_LIMIT,
            "proposalLimits": {"recovery": RECTANGLE_LIMIT, "consolidation": CONSOLIDATION_LIMIT},
            "diagnosticRanking": [
                "fewest frozen appearance gate failures",
                "fewest missing adaptive cells",
                "least historical deficit across frozen scopes",
                "least head normalized depth loss",
                "least full normalized depth loss",
                "fewest parts",
            ],
        },
    )
    started = monotonic()
    state: dict[str, Any] = {"status": "running", "stages": {}}
    _write(state_path, state)
    for stage, timeout in STAGES.items():
        if stage == "comparison" and not (args.output / "arm-a" / "result.json").exists():
            break
        stage_start = monotonic()
        state["stages"][stage] = {"status": "running"}
        _write(state_path, state)
        with (args.output / f"{stage}.log").open("x", encoding="utf-8") as log:
            try:
                child = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "scripts.run_geometry_first_v813",
                        *sys.argv[1:],
                        "--stage",
                        stage,
                    ],
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    timeout=timeout,
                    check=False,
                )
                status = "passed" if child.returncode == 0 else f"failed ({child.returncode})"
            except subprocess.TimeoutExpired:
                status = "deadline reached"
        state["stages"][stage] = {"status": status, "seconds": monotonic() - stage_start}
        if status == "passed" and stage in ARMS:
            state["bestDiagnostic"] = compare_checkpoints(args.output)["bestDiagnostic"]
        if status != "passed" and stage in ("reference", "arm-a"):
            break
        _write(state_path, state)
    complete = len(state["stages"]) == len(STAGES) and all(
        row["status"] == "passed" for row in state["stages"].values()
    )
    state["status"] = "finished" if complete else "partial"
    state["seconds"] = monotonic() - started
    _write(state_path, state)
    write_manifest(args.output)
    return 0 if complete else 1


if __name__ == "__main__":
    raise SystemExit(main())
