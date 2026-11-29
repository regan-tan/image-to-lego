"""Run the frozen 64-stud offline construction benchmark."""

import argparse
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from shutil import copyfile
from time import monotonic
from typing import Any

import numpy as np

from app.conversion.core import BrickPlacement
from app.conversion.geometry_first_v8 import CELL_MM, prepare_source
from app.conversion.packing_v8 import MAX_PARTS, pack_volume
from app.conversion.v83_mechanics import AssemblyIndex, envelope
from app.conversion.v83_surface import capture
from app.conversion.v84_reconstruction import ranked_neighborhoods, reconstruct
from app.conversion.v85_foundation import (
    FOUNDATION_HEIGHT,
    Foundation,
    build_foundation,
    lift,
    validate_foundation,
)
from app.conversion.v86_run import _colour
from app.conversion.v86_shell import DEFAULT_SHELL_MM, plan_shell
from app.conversion.v87_run import _saved_placements
from app.conversion.v88_migration import SOURCE_SHA256
from app.conversion.v89_measurements import physical_cell_masks
from app.conversion.v812_planning import adaptive_shell
from app.conversion.v813_coverage import (
    Cell,
    center_occupancy,
    placement_record,
    recover,
    stock_shapes,
)
from app.conversion.v814_retiling import Restructuring, contacts, neighborhood, regional_search
from app.conversion.v815_support import MAX_PLANNED_PARTS, Route, intrinsic_reachability, plan_route
from scripts.run_geometry_first_v88 import _json, _write
from scripts.run_geometry_first_v810 import ROOT, _working_set, baseline, digest
from scripts.run_geometry_first_v812 import (
    GATE,
    PACKING_LIMIT,
    PEAK_MEMORY_LIMIT,
    check_memory,
    prepare,
    selection_failures,
)
from scripts.run_geometry_first_v813 import (
    RECTANGLE_LIMIT,
    audit_rows,
    checkpoint_rank,
    coverage_for,
    historical_requirements,
    metrics_for,
    verify_manifest,
)
from scripts.run_geometry_first_v814 import (
    Demand,
    coverage_delta,
    evaluate,
    save_feasibility,
    trial_index,
)
from scripts.v89_principal import _ground_interfaces

WIDTH = 64
STAGES = {
    "reference": 220,
    "regions": 300,
    "existing": 250,
    "control": 200,
    "fresh": 300,
    "refinement": 160,
    "regional-appearance": 150,
    "visuals": 320,
}
REGION_LIMIT = 3
REGION_SPACING = (5, 5, 7)
REGIONAL_GROWTH = 6
RECOVERY_BUDGET = 180
FOUNDATION_RESERVE = 700
SUPPORT_SEEDS = 24
REFINEMENT_PARTS = 24
REFINEMENT_ATTEMPTS = 90
REFINEMENT_SECONDS = 8


class SameScaleDemand(Demand):
    def requirements(self, material: dict[str, Any]) -> dict[str, Any]:
        return historical_requirements(
            material["historical"], self.old["material"]["historicalCoverage"]
        )

    @property
    def head(self) -> np.ndarray:
        mask = np.zeros_like(self.permission)
        low = np.floor(self.roi[0] / CELL_MM + 1e-8).astype(int)
        high = np.ceil(self.roi[1] / CELL_MM - 1e-8).astype(int)
        mask[tuple(slice(a, b) for a, b in zip(low, high, strict=True))] = True
        return mask


def demand_for(args: argparse.Namespace) -> SameScaleDemand:
    source, volume, features = prepare(args)
    adaptive, permission, shell = adaptive_shell(volume, features)
    old = _json(args.output / "verified-v89-baseline.json")
    with np.load(args.history / "material-classes.npz", allow_pickle=False) as past:
        if not (
            np.array_equal(shell, past["shell"])
            and np.array_equal(permission, past["shell"] | past["reinforcement"])
            and np.array_equal(adaptive.hollow, past["intentional_hollow"])
            and np.array_equal(volume.observed_surface, past["source_observed"])
            and np.array_equal(volume.target, past["permitted_material"])
        ):
            raise ValueError("Rebuilt historical material masks differ from V8.9.")
        historical = plan_shell(volume, DEFAULT_SHELL_MM)
    with np.load(args.adaptive / "material-masks.npz", allow_pickle=False) as past:
        for key, rebuilt in (
            ("permission", permission),
            ("shell", adaptive.shell),
            ("reinforcement", adaptive.reinforcement),
            ("cavity", adaptive.hollow),
            ("historical_shell", shell),
            ("feature_region", features.region_ids),
        ):
            if not np.array_equal(past[key], rebuilt):
                raise ValueError(f"V8.12-A mask mismatch: {key}")
    return SameScaleDemand(
        source,
        volume,
        features,
        adaptive,
        historical,
        permission,
        np.asarray(old["headRoiMm"]),
        old,
    )


def archived(
    path: Path, demand: SameScaleDemand, foundation_mask: np.ndarray, count: int
) -> tuple[AssemblyIndex, Foundation]:
    parts = _saved_placements(_json(path / "canonical-lego-model.json"))
    audit_rows(path, parts)
    subject = tuple(lift(p, -FOUNDATION_HEIGHT) for p in parts[:-count])
    # Freeze existing envelopes that extend into inherited historical material.
    # New work gets only the archived shell and reinforcement permission.
    permission = demand.permission.copy()
    for part in subject:
        permission[envelope(part)] = True
    return AssemblyIndex.build(subject, permission, expanded=True), Foundation(
        parts[-count:], foundation_mask, {}, 0
    )


def original(args: argparse.Namespace, demand: SameScaleDemand) -> tuple[AssemblyIndex, Foundation]:
    with np.load(args.history / "material-classes.npz", allow_pickle=False) as masks:
        return archived(args.baseline, demand, masks["foundation_permission"], 599)


def material_for(demand: Demand, occupancy: np.ndarray) -> dict[str, Any]:
    return coverage_for(demand.volume, demand.adaptive, demand.historical, occupancy, demand.roi)


def missing_components(missing: np.ndarray) -> tuple[np.ndarray, list[tuple[slice, ...]]]:
    pending = {tuple(row) for row in np.argwhere(missing).tolist()}
    labels = np.zeros(missing.shape, dtype=np.int32)
    bounds: list[tuple[slice, ...]] = []
    for seed in sorted(pending):
        if seed not in pending:
            continue
        pending.remove(seed)
        group = [seed]
        for x, y, z in group:
            for cell in (
                (x - 1, y, z),
                (x + 1, y, z),
                (x, y - 1, z),
                (x, y + 1, z),
                (x, y, z - 1),
                (x, y, z + 1),
            ):
                if cell in pending:
                    pending.remove(cell)
                    group.append(cell)
        axes = tuple(zip(*group, strict=True))
        labels[axes] = len(bounds) + 1
        bounds.append(tuple(slice(min(axis), max(axis) + 1) for axis in axes))
    return labels, bounds


def diagnose(
    path: Path, demand: SameScaleDemand, index: AssemblyIndex, intrinsic: np.ndarray
) -> dict[str, Any]:
    occupied = center_occupancy(index)
    maps = save_feasibility(
        path, index, demand, demand.requirements(material_for(demand, occupied))
    )
    missing = demand.permission & ~occupied
    labels, bounds = missing_components(missing)
    categories = np.zeros(missing.shape, dtype=np.uint8)
    categories[missing & ~intrinsic] = 4
    categories[missing & intrinsic & ~maps["optimisticallyReachable"]] = 3
    categories[missing & maps["optimisticallyReachable"]] = 2
    categories[missing & maps["directlyAttachable"]] = 1
    if _json(path / "attachment-feasibility.json")["proposalScan"]["limitReached"]:
        categories[categories == 3] = 5
    summary = {}
    for name, mask in (
        ("adaptiveShell", demand.adaptive.shell),
        ("adaptiveReinforcement", demand.adaptive.reinforcement),
        ("historicalShell", demand.historical.shell),
        ("historicalReinforcement", demand.historical.reinforcement),
    ):
        summary[name] = {
            scope: np.bincount(categories[missing & mask & roi], minlength=6).tolist()
            for scope, roi in (("full", np.ones_like(missing)), ("head", demand.head))
        }
    np.savez_compressed(
        path / "intrinsic-versus-fixed-layout.npz",
        classes=categories,
        intrinsic=intrinsic,
        missingComponents=labels,
        firstHit=demand.features.projected,
        head=demand.head,
        region=demand.features.region_ids,
        **maps,
    )
    _write(
        path / "reachability.json",
        {
            "classes": {
                "1": "direct in rectangular model",
                "2": "optimistic add-only path",
                "3": "intrinsic route but blocked in scanned fixed layout",
                "4": "no intrinsic ascending route in tested rectangular repertoire",
                "5": "uncertain",
            },
            "categories": summary,
        },
    )
    capacity: dict[str, dict[str, dict[str, int]]] = {}
    for scope, roi in (("full", np.ones_like(missing)), ("head", demand.head)):
        capacity[scope] = {}
        for name, target in (
            ("adaptiveShell", demand.adaptive.shell),
            ("adaptiveReinforcement", demand.adaptive.reinforcement),
        ):
            omitted = missing & target & roi
            reachable = omitted & maps["optimisticallyReachable"]
            max_cells = int(maps["maxRectangleCells"][reachable].max(initial=1))
            capacity[scope][name] = {
                "missing": int(omitted.sum()),
                "missingOutsideFixedLayoutBound": int((omitted & ~reachable).sum()),
                "optimisticPartsLowerBoundForReachableSubset": int(
                    np.ceil(int(reachable.sum()) / max_cells)
                ),
            }
    _write(path / "adaptive-capacity.json", capacity)
    return {
        "maps": maps,
        "labels": labels,
        "classes": categories,
        "intrinsic": intrinsic,
        "bounds": bounds,
    }


def freeze_regions(
    args: argparse.Namespace,
    demand: SameScaleDemand,
    index: AssemblyIndex,
    diagnosis: dict[str, Any],
) -> None:
    categories = diagnosis["classes"]
    labels = diagnosis["labels"]
    maps = diagnosis["maps"]
    curvature = demand.features.measurements["normalVariation"][demand.features.region_ids]
    sizes = np.bincount(labels.ravel())
    strata = (
        ("exposed-shell", demand.adaptive.shell & demand.features.projected & (categories == 3)),
        ("head-reinforcement", demand.adaptive.reinforcement & demand.head & (categories >= 3)),
        ("intrinsic-no-route", categories == 4),
        (
            "narrow-protrusion",
            demand.adaptive.shell & (maps["maxRectangleCells"] <= 2) & (curvature > 0.1),
        ),
        ("fragmented-stock", demand.historical.shell & (categories == 3)),
        (
            "reachable-control",
            (demand.adaptive.shell | demand.adaptive.reinforcement) & (categories <= 2),
        ),
    )
    rows: list[dict[str, Any]] = []
    for stratum, mask in strata:
        candidates = np.argwhere(mask & (labels > 0))
        ranking = sorted(
            ((int(x), int(y), int(z)) for x, y, z in candidates),
            key=lambda c: (-float(curvature[c]), -int(sizes[labels[c]]), c),
        )
        count = 0
        for cell in ranking:
            if cell[2] < 2 or any(
                np.all(np.abs(np.asarray(cell) - row["seed"]) < REGION_SPACING) for row in rows
            ):
                continue
            section, _ = neighborhood(index, cell, remove=False)
            owners = sorted(set(index.owners[section].ravel()) - {-1})
            if stratum == "fragmented-stock" and len(owners) < 6:
                continue
            rows.append(
                {
                    "stratum": stratum,
                    "seed": cell,
                    "category": int(categories[cell]),
                    "component": int(labels[cell]),
                    "firstHit": bool(demand.features.projected[cell]),
                    "normalVariation": float(curvature[cell]),
                    "holdout": count == REGION_LIMIT - 1,
                }
            )
            count += 1
            if count == REGION_LIMIT:
                break
    _write(args.output / "frozen-regions.json", rows)
    regions = []
    for number, section in enumerate(diagnosis["bounds"], start=1):
        group = labels[section] == number
        fringe = tuple(
            slice(max(0, s.start - 1), min(n, s.stop + 1))
            for s, n in zip(section, demand.permission.shape, strict=True)
        )
        owners = sorted(set(index.owners[fringe].ravel()) - {-1})
        regions.append(
            {
                "component": number,
                "bounds": [(s.start, s.stop) for s in section],
                "material": {
                    name: int((mask[section] & group).sum())
                    for name, mask in (
                        ("adaptiveShell", demand.adaptive.shell),
                        ("adaptiveReinforcement", demand.adaptive.reinforcement),
                        ("historicalShell", demand.historical.shell),
                        ("historicalReinforcement", demand.historical.reinforcement),
                    )
                },
                "reachability": np.bincount(categories[section][group], minlength=6).tolist(),
                "firstHit": int((demand.features.projected[section] & group).sum()),
                "regionalSourceNormalVariation": float(curvature[section][group].mean()),
                "optimisticMinimumParts": int(
                    np.ceil(
                        int(group.sum())
                        / max(1, int(maps["maxRectangleCells"][section][group].max()))
                    )
                ),
                "blockedOwnerCandidates": [int(i) for i in owners],
                "neighboringOwners": {
                    int(i): placement_record(index.placements[i]) for i in owners
                },
                "exactConnectorPlanesLdu": {
                    int(i): sorted(contacts(index.placements[i])) for i in owners
                },
                "nearIntentionalCavity": bool(demand.adaptive.hollow[fringe].any()),
            }
        )
    _write(args.output / "missing-material-diagnosis.json", regions)


def reference(args: argparse.Namespace) -> None:
    archives = {p.name: verify_manifest(p) for p in (args.baseline, args.adaptive, args.large)}
    historical_files = _json(args.history / "artifact-manifest.json")["files"]
    if any(not (args.history / name).is_file() for name in historical_files):
        raise ValueError("V8.7 historical artifact inventory is incomplete.")
    if not (args.output / "verified-v89-baseline.json").exists():
        baseline(args)
    demand = demand_for(args)
    archived_source = prepare_source(
        args.source.read_bytes(), grid=demand.source.grid, source_color=True
    )
    if not np.array_equal(archived_source.vertices_mm, demand.source.vertices_mm):
        raise ValueError("The physical source transform differs from the frozen baseline.")
    with np.load(args.history / "material-classes.npz", allow_pickle=False) as history:
        protected = history["source_protected"]
    index, foundation = original(args, demand)
    occupied = center_occupancy(index)
    inherited = index.owners >= 0
    _, positive, _, _ = physical_cell_masks(tuple(index.placements.values()), occupied.shape)
    if (positive & protected).any():
        raise ValueError("V8.9 physical bodies intrude on historical protection.")
    final, mechanics, checks = validate_foundation(index, foundation, MAX_PARTS)
    measured_mechanics = {
        k: getattr(mechanics, k) for k in mechanics.__dataclass_fields__ if k != "occupancy"
    } | checks
    if any(demand.old["mechanical"][k] != value for k, value in measured_mechanics.items()):
        raise ValueError("V8.9 independent mechanical records changed.")
    if len(final) != 7507 or len(_ground_interfaces(index, foundation)) != 2044:
        raise ValueError("V8.9 frozen foundation records changed.")
    arm = args.output / "arm-a"
    arm.mkdir(exist_ok=True)
    material = material_for(demand, occupied)
    for scope in ("head", "full"):
        for key in ("shell", "reinforcement", "observedWithinTarget"):
            if (
                material["historical"][scope][key]
                != demand.old["material"]["historicalCoverage"][scope][key]
            ):
                raise ValueError("V8.9 historical coverage replay changed.")
    if material["retainedIntentionalCavityCells"] != 67603:
        raise ValueError("V8.9 inherited cavity measurement changed.")
    _write(arm / "material-accounting.json", material)
    _write(
        arm / "fidelity.json",
        {
            "summary": demand.old["fidelitySummary"],
            "candidate": demand.old["recomputedFrozenFidelity"],
        },
    )
    _write(
        arm / "mechanical-validation.json",
        {"passed": mechanics.passed, "exactFoundationEngagements": 2044, **measured_mechanics},
    )
    _write(
        arm / "result.json",
        {
            "parts": 7507,
            "subjectParts": 6908,
            "foundationParts": 599,
            "remainingBudget": 2493,
            "status": "incomplete frozen reference",
            "gatesFailed": selection_failures(
                demand.old["fidelitySummary"],
                demand.old["recomputedFrozenFidelity"],
                material["historical"],
                not bool(
                    ((demand.adaptive.shell | demand.adaptive.reinforcement) & ~occupied).any()
                ),
                demand.old,
            ),
        },
    )
    for filename in (
        "canonical-lego-model.json",
        "canonical-physical-poses.json",
        "model.ldr",
        "parts-list.json",
        "actual-assembly.glb",
    ):
        copyfile(args.baseline / filename, arm / filename)
    _write(
        arm / "export-audit.json",
        {
            **demand.old["exportAudit"],
            "canonicalLDrawInventoryAgree": True,
            "canonicalArtifactArchive": args.baseline.name,
        },
    )
    intrinsic = intrinsic_reachability(demand.permission)
    baseline_diagnosis = diagnose(arm, demand, index, intrinsic)
    freeze_regions(args, demand, index, baseline_diagnosis)
    np.savez_compressed(
        args.output / "common-material-masks.npz",
        historicalShell=demand.historical.shell,
        historicalReinforcement=demand.historical.reinforcement,
        adaptiveShell=demand.adaptive.shell,
        adaptiveReinforcement=demand.adaptive.reinforcement,
        observed=demand.volume.observed_surface,
        protected=protected,
        cavity=demand.adaptive.hollow,
        head=demand.head,
        permission=demand.permission,
        intrinsicReachability=intrinsic,
        inheritedEnvelopes=inherited,
        inheritedCavityCentres=occupied & demand.adaptive.hollow,
    )
    allocation = _json(args.adaptive / "part-allocation.json")
    with np.load(args.adaptive / "material-masks.npz") as past:
        archived_index, archived_foundation = archived(
            args.adaptive, demand, past["foundation"], allocation["foundation"]
        )
        actual = center_occupancy(archived_index)
        if not np.array_equal(actual, past["subject_occupied"]):
            raise ValueError("V8.12-A saved occupancy differs.")
    final, mechanics, checks = validate_foundation(archived_index, archived_foundation, MAX_PARTS)
    saved_mechanics = _json(args.adaptive / "mechanics.json")
    current = {
        k: getattr(mechanics, k) for k in mechanics.__dataclass_fields__ if k != "occupancy"
    } | checks
    if any(saved_mechanics[k] != v for k, v in current.items()):
        raise ValueError("V8.12-A independent mechanical measurements changed.")
    measured = metrics_for(
        demand.source, demand.volume, tuple(archived_index.placements.values()), demand.roi
    )
    saved = _json(args.adaptive / "fidelity.json")["summary"]
    if any(
        not np.isclose(value, saved[scope][key], rtol=0, atol=1e-7)
        for scope, values in measured["summary"].items()
        for key, value in values.items()
    ):
        raise ValueError("V8.12-A frozen fidelity differs.")
    if _json(args.large / "verified-baselines.json")["sourceSha256"] != SOURCE_SHA256:
        raise ValueError("V8.14 archive references a different source.")
    large_archives = {}
    for label in ("bridge", "compact", "support-aware"):
        archived_path = args.large / label
        saved_parts = _saved_placements(_json(archived_path / "canonical-lego-model.json"))
        audit_rows(archived_path, saved_parts)
        saved_audit = _json(archived_path / "export-audit.json")
        if not saved_audit["glbGeometryAndPaletteRoundTripVerified"]:
            raise ValueError("V8.14 archive has an unverified authored export.")
        large_archives[label] = {
            "parts": len(saved_parts),
            "mechanicalValidation": _json(archived_path / "mechanical-validation.json"),
            "archivedFidelitySummary": _json(archived_path / "fidelity.json")["summary"],
        }
    _write(
        args.output / "verified-archives.json",
        {
            "sha256": SOURCE_SHA256,
            "verifiedManifests": archives,
            "V8.12-A": {
                "parts": len(final),
                "material": material_for(demand, actual),
                "fidelity": measured,
                "mechanics": current,
                "export": _json(args.adaptive / "export-audit.json"),
            },
            "v814OnlyArchiveReplayed": True,
            "V8.14": large_archives,
        },
    )


def patch_reviewer(
    demand: SameScaleDemand,
    index: AssemblyIndex,
    seed: Cell,
    record: dict[str, Any],
    *,
    detailed: bool = False,
    region: tuple[slice, slice, slice] | None = None,
) -> Callable[[set[int], tuple[BrickPlacement, ...]], str | None]:
    low = np.maximum(np.asarray(seed) - (6, 6, 8), 0)
    high = np.minimum(np.asarray(seed) + (7, 7, 9), demand.permission.shape)
    if region is not None:
        low = np.minimum(low, [s.start for s in region])
        high = np.maximum(high, [s.stop for s in region])
    section = tuple(slice(int(a), int(b)) for a, b in zip(low, high, strict=True))
    local_ids = sorted(set(index.owners[section].ravel()) - {-1})
    bounds = np.asarray((low, high)) * CELL_MM

    def compare(removed: set[int], added: tuple[BrickPlacement, ...]) -> str | None:
        original = tuple(index.placements[i] for i in local_ids)
        candidate = (*[index.placements[i] for i in local_ids if i not in removed], *added)
        before = capture(demand.source, original, bounds, clip=True)
        after = capture(demand.source, candidate, bounds, clip=True, reference=before.views)
        from app.conversion.v83_surface import depth_measurement, evaluate_colours

        reports: list[dict[str, Any]] = []
        for parts, evidence in ((original, before), (candidate, after)):
            reports.append(
                {
                    "colour": evaluate_colours(parts, evidence),
                    "views": {
                        name: depth_measurement(
                            view, evidence.source_normals, evidence.body_normals
                        )
                        for name, view in evidence.views.items()
                    },
                }
            )
        record.update(before=reports[0], after=reports[1])
        if detailed:
            from app.conversion.v84_run import _surface_distances
            from app.conversion.v89_measurements import region_changes

            record["bidirectionalVisibleDistances"] = _surface_distances(
                before, after, float(np.linalg.norm(bounds[1] - bounds[0]))
            )
            if all(view.source.visible.any() for view in before.views.values()):
                record["curvatureAndRayChanges"] = region_changes(before, after)
        for name, first in reports[0]["views"].items():
            second = reports[1]["views"][name]
            if second["combinedDepthLossMm"] > first["combinedDepthLossMm"] * 1.02 + 1e-7:
                return f"regional depth tolerance ({name})"

            def silhouette(row: dict[str, Any]) -> float | None:
                union = (
                    row["comparedPixels"] + row["missingVisiblePixels"] + row["excessVisiblePixels"]
                )
                return row["comparedPixels"] / union if union else None

            iou, new_iou = silhouette(first), silhouette(second)
            if iou is not None and (
                new_iou is None or new_iou < iou - GATE["maximumSilhouetteIoUDecrease"]
            ):
                return f"regional silhouette tolerance ({name})"
            a, b = first["meanNormalAngleDegrees"], second["meanNormalAngleDegrees"]
            if a is not None and (b is None or b > a + GATE["maximumNormalIncreaseDegrees"]):
                return f"regional normal tolerance ({name})"
        a, b = (value["colour"]["meanCiede2000"] for value in reports)
        if a is not None and (b is None or b > a + GATE["maximumCiede2000Increase"]):
            return "regional colour tolerance"
        return None

    return compare


def run_patch(
    index: AssemblyIndex, demand: SameScaleDemand, seed: Cell, method: str, cap: int
) -> dict[str, Any]:
    occupied = center_occupancy(index)
    classes = demand.classes(occupied)
    if method in ("R1", "R2"):
        restructuring = None
        appearance: dict[str, Any] = {}
        if method == "R2":
            mandatory = (
                demand.adaptive.shell
                | demand.adaptive.reinforcement
                | demand.historical.shell
                | demand.volume.observed_surface
                | demand.features.projected
                | ~demand.permission
            )
            restructuring = Restructuring(
                mandatory,
                demand.historical.reinforcement,
                demand.head,
                patch_reviewer(demand, index, seed, appearance),
            )
        result = regional_search(
            index,
            seed,
            classes,
            demand.features.projected,
            cap,
            "cp-sat",
            restructuring=restructuring,
        )
        return {**result, "method": method, "appearanceReview": appearance}
    if method == "add-only":
        try:
            window, _ = neighborhood(index, seed, remove=True)
        except ValueError:
            window, _ = neighborhood(index, seed, remove=False)
        result, _ = recover(
            index,
            classes,
            demand.features.projected,
            demand.features.region_ids,
            cap,
            RECTANGLE_LIMIT,
            regional_window=window,
        )
        return {**result, "method": method}
    priority = 2 * demand.adaptive.reinforcement.astype(np.uint8)
    priority += demand.adaptive.shell * (2 + 2 * demand.features.projected.astype(np.uint8))
    priority[occupied] = 0
    route = plan_route(index, demand.permission, seed, priority, set(), fixed_layout=True)
    reason: str | None = "no bounded support route"
    if route.placements:
        reason = index.replace(set(), route.placements, cap)
    return {
        "method": method,
        "status": reason or "accepted",
        "proposals": route.proposals,
        "alternatives": route.alternatives,
        "anchor": placement_record(route.fixed_anchor) if route.fixed_anchor else None,
        "added": [placement_record(p) for p in route.placements] if reason is None else [],
    }


def controlled_regions(args: argparse.Namespace) -> None:
    demand = demand_for(args)
    index, foundation = original(args, demand)
    limit = len(index.placements) + REGIONAL_GROWTH
    before = center_occupancy(index)
    starting_engagements = _ground_interfaces(index, foundation)
    rows = []
    with np.load(args.output / "arm-a/intrinsic-versus-fixed-layout.npz") as data:
        blocked = data["classes"] >= 3
    for region in _json(args.output / "frozen-regions.json"):
        for method in ("add-only", "R1", "R2", "support routes"):
            started = monotonic()
            trial = trial_index(index)
            result = run_patch(trial, demand, tuple(region["seed"]), method, limit)
            after = center_occupancy(trial)
            net = len(trial.placements) - len(index.placements)
            changed = net != 0 or result.get("status") == "accepted"
            if changed:
                _, mechanics, _ = validate_foundation(trial, foundation, MAX_PARTS)
                if _ground_interfaces(trial, foundation) != starting_engagements:
                    raise ValueError("Controlled regional trial changed foundation engagements.")
            rows.append(
                {
                    **region,
                    **result,
                    "netParts": net,
                    "coverageDelta": coverage_delta(demand, before, after),
                    "firstHitAdaptiveShellRecovered": int(
                        (after & ~before & demand.adaptive.shell & demand.features.projected).sum()
                    ),
                    "inaccessibleRecovered": int((after & ~before & blocked).sum()),
                    "seedRecovered": bool(after[tuple(region["seed"])]),
                    "mechanicalValidation": mechanics.passed if changed else "unchanged snapshot",
                    "trialSeconds": monotonic() - started,
                }
            )
        _write(args.output / "regional-comparison.json", rows)
        check_memory()
    totals = {}
    for method in ("add-only", "R1", "R2", "support routes"):
        trials = [r for r in rows if r["method"] == method and not r["holdout"]]
        totals[method] = (
            {
                name: sum(r["coverageDelta"][name] for r in trials)
                for name in (
                    "adaptiveShell",
                    "adaptiveReinforcement",
                    "historicalShell",
                    "historicalReinforcement",
                    "uniqueRequiredCells",
                )
            }
            | {
                key: sum(r[key] for r in trials)
                for key in (
                    "firstHitAdaptiveShellRecovered",
                    "inaccessibleRecovered",
                    "netParts",
                    "trialSeconds",
                )
            }
            | {"verifiedSavings": -sum(min(r["netParts"], 0) for r in trials)}
        )
    ranks = ("R1", "R2")
    chosen = max(
        ranks,
        key=lambda name: (
            totals[name]["firstHitAdaptiveShellRecovered"],
            totals[name]["inaccessibleRecovered"],
            totals[name]["adaptiveShell"] + totals[name]["adaptiveReinforcement"],
            -totals[name]["netParts"],
        ),
    )
    _write(
        args.output / "regional-selection.json", {"chosen": chosen, "selectionSetTotals": totals}
    )


def compare_regional_appearance(args: argparse.Namespace) -> None:
    demand = demand_for(args)
    index, _ = original(args, demand)
    ids = {part: key for key, part in index.placements.items()}
    stock = {(shape.part.part_id, shape.angle): shape for shape in stock_shapes()}

    def placement(row: dict[str, Any]) -> BrickPlacement:
        return stock[row["partId"], row["rotation"]].place(tuple(row["position"]), row["colour"])

    measurements = []
    for trial in _json(args.output / "regional-comparison.json"):
        started = monotonic()
        report = {"seed": trial["seed"], "method": trial["method"], "holdout": trial["holdout"]}
        materials = trial.get("added") if trial.get("status") == "accepted" else []
        removed = trial.get("removed", []) if materials else []
        if trial["method"] == "add-only":
            materials = [part["part"] for batch in trial["accepted"] for part in batch]
        local = trial.get("appearanceReview", {}).copy()
        if materials and not local:
            review = patch_reviewer(demand, index, tuple(trial["seed"]), local)
            reason = review(
                {ids[placement(part)] for part in removed}, tuple(map(placement, materials))
            )
            local["r2ToleranceCheck"] = reason or "passed"
        measurements.append(
            {
                **report,
                "changed": bool(materials),
                "status": trial.get("status", "add-only replay"),
                "appearance": local,
                "measurementSeconds": monotonic() - started,
            }
        )
        check_memory()
    _write(args.output / "regional-appearance.json", measurements)


def initial_layout(
    args: argparse.Namespace, demand: SameScaleDemand, path: Path, *, planned: bool
) -> tuple[AssemblyIndex, Foundation, int]:
    target = demand.adaptive.shell | demand.adaptive.reinforcement
    reservations: set[BrickPlacement] = set()
    records: list[tuple[Route, bool, list[int]]] = []
    priority = np.zeros_like(target, dtype=np.uint8)
    if planned:
        control_path = args.output / "lookahead-control"
        with np.load(control_path / "foundation.npz") as data:
            control, _ = archived(control_path, demand, data["permission"], int(data["count"]))
        occupied = center_occupancy(control)
        priority = 2 * demand.adaptive.reinforcement.astype(np.uint8)
        priority += demand.adaptive.shell * (2 + 2 * demand.features.projected.astype(np.uint8))
        priority[occupied] = 0
        rank_map = (
            4 * demand.features.projected.astype(np.int8)
            + 2 * demand.head
            + 2 * demand.adaptive.reinforcement
        )
        candidates = np.argwhere(priority > 0).tolist()
        candidates.sort(
            key=lambda c: (
                -int(rank_map[tuple(c)]),
                -float(demand.features.scores[demand.features.region_ids[tuple(c)]]),
                c[2],
                c[0],
                c[1],
            )
        )
        covered_seeds: list[np.ndarray] = []
        for x, y, z in candidates:
            seed: Cell = (x, y, z)
            if any(
                np.all(np.abs(np.asarray(seed) - old) < REGION_SPACING) for old in covered_seeds
            ):
                continue
            if len(records) == SUPPORT_SEEDS:
                break
            covered_seeds.append(np.asarray(seed))
            route = plan_route(
                control, demand.permission, seed, priority, reservations, fixed_layout=False
            )
            poses = set(route.placements)
            accepted = bool(poses) and len(reservations | poses) <= MAX_PLANNED_PARTS
            if accepted:
                reservations.update(poses)
            conflicts = {
                int(i)
                for part in poses
                for i in np.unique(control.owners[envelope(part)])
                if i >= 0 and control.placements[i] != part
            }
            records.append((route, accepted, sorted(conflicts)))
            check_memory()
    ordered = tuple(
        sorted(
            reservations,
            key=lambda part: (
                part.position.z,
                part.position.x,
                part.position.y,
                part.brick_type.part_id,
                part.orientation_degrees,
                part.color,
            ),
        )
    )
    packed = pack_volume(
        target,
        permission=demand.permission,
        volume_first=True,
        max_parts=MAX_PARTS - FOUNDATION_RESERVE,
        max_operations=PACKING_LIMIT,
        future_reinforcement=(demand.adaptive.reinforcement | demand.historical.reinforcement),
        reserved=ordered,
    )
    if packed.stop_reason in ("part cap", "operation limit"):
        raise ValueError(f"The initial layout is a bounded prefix: {packed.stop_reason}.")
    bounds = np.asarray(((0, 0, 0), np.asarray(demand.permission.shape) * CELL_MM))
    parts = _colour(packed.placements, capture(demand.source, packed.placements, bounds))
    index = AssemblyIndex.build(parts, demand.permission, expanded=True)
    foundation = build_foundation(
        index, MAX_PARTS, max_footprint_cells=WIDTH**2, consolidate_bonds=True
    )
    np.savez_compressed(
        path / "foundation.npz", count=len(foundation.placements), permission=foundation.permission
    )
    _write(
        path / "initial-packing.json",
        {
            "planned": planned,
            "operations": packed.operations,
            "stopReason": packed.stop_reason,
            "plannedReservations": len(ordered),
            "constructedReservations": len(packed.constructed_reservations),
            "unfulfilledReservations": [
                placement_record(p) for p in ordered if p not in packed.constructed_reservations
            ],
            "routes": [
                {
                    "seed": route.seed,
                    "alternatives": route.alternatives,
                    "proposals": route.proposals,
                    "reserved": accepted,
                    "routeCost": len(route.placements),
                    "controlOwnersConflicting": conflicts,
                    "anchor": placement_record(route.fixed_anchor) if route.fixed_anchor else None,
                    "requiredReceiverContactsLdu": [
                        sorted(point for point, male in contacts(p) if not male)
                        for p in route.dependents
                    ],
                    "parts": [placement_record(p) for p in route.placements],
                    "consumers": [placement_record(p) for p in route.dependents],
                    "constructed": accepted
                    and set(route.placements) <= set(packed.constructed_reservations),
                }
                for route, accepted, conflicts in records
            ],
        },
    )
    return index, foundation, packed.operations


def validate_material(
    demand: SameScaleDemand, index: AssemblyIndex, inherited_positive: np.ndarray
) -> None:
    subject = tuple(index.placements.values())
    _, positive, _, _ = physical_cell_masks(subject, demand.permission.shape)
    if not np.array_equal(positive & ~demand.permission, inherited_positive):
        raise ValueError("Construction exceeded strict positive-volume material permission.")


def principal(args: argparse.Namespace, arm: str) -> None:
    demand = demand_for(args)
    path = args.output / arm
    path.mkdir()
    existing = arm == "arm-b"
    before_path = path / "before" if arm != "lookahead-control" else path
    before_path.mkdir(exist_ok=True)
    if existing:
        index, foundation = original(args, demand)
        operations = 0
    else:
        index, foundation, operations = initial_layout(
            args, demand, before_path, planned=arm == "arm-c"
        )
    initial = tuple(index.placements.values())
    occupied = center_occupancy(index)
    grandfathered = occupied & demand.adaptive.hollow
    _, positive, _, _ = physical_cell_masks(initial, demand.permission.shape)
    inherited = positive & ~demand.permission if existing else np.zeros_like(positive)
    validate_material(demand, index, inherited)
    if not existing:
        evaluate(
            args,
            before_path,
            demand,
            index,
            foundation,
            operations,
            unchanged_foundation=False,
            version="geometry-first-v8.15",
        )
    with np.load(args.output / "common-material-masks.npz") as masks:
        intrinsic = masks["intrinsicReachability"]
    first_maps = diagnose(before_path, demand, index, intrinsic)
    if arm == "lookahead-control":
        return
    ground = tuple(p for p in initial if p.position.z == 0)
    engagements = _ground_interfaces(index, foundation)
    subject_cap = MAX_PARTS - len(foundation.placements)
    chosen = _json(args.output / "regional-selection.json")["chosen"]
    regional = []
    seeds = [tuple(row["seed"]) for row in _json(args.output / "frozen-regions.json")]
    for seed in seeds:
        snapshot = center_occupancy(index)
        if snapshot[seed]:
            continue
        result = run_patch(index, demand, seed, chosen, subject_cap)
        regional.append(
            {
                **result,
                "seed": seed,
                "delta": coverage_delta(demand, snapshot, center_occupancy(index)),
            }
        )
        check_memory()
    _write(path / "regional-replacement.json", regional)
    retiled = center_occupancy(index)
    after_stock = tuple(index.placements.values())
    stock_path = path / "after-retiling"
    stock_path.mkdir()
    stock_maps = diagnose(stock_path, demand, index, intrinsic)
    recovery_cap = min(subject_cap, len(after_stock) + RECOVERY_BUDGET)
    recovery, _ = recover(
        index,
        demand.classes(retiled),
        demand.features.projected,
        demand.features.region_ids,
        recovery_cap,
        RECTANGLE_LIMIT,
        adaptive_only=True,
    )
    parts = tuple(index.placements.values())
    gained = parts[len(after_stock) :]
    if gained:
        bounds = np.asarray(((0, 0, 0), np.asarray(demand.permission.shape) * CELL_MM))
        coloured = _colour(parts, capture(demand.source, parts, bounds))
        parts = (*after_stock, *coloured[len(after_stock) :])
        index = AssemblyIndex.build(parts, index.allowed, expanded=True)
    if (
        tuple(p for p in parts if p.position.z == 0) != ground
        or _ground_interfaces(index, foundation) != engagements
    ):
        raise ValueError("Reconstruction changed foundation receivers or exact engagements.")
    validate_material(demand, index, inherited)
    after = center_occupancy(index)
    if (occupied & (demand.adaptive.shell | demand.adaptive.reinforcement) & ~after).any():
        raise ValueError("Reconstruction lost already satisfied adaptive requirements.")
    final_maps = diagnose(path, demand, index, intrinsic)
    _write(
        path / "construction-accounting.json",
        {
            "initialSubjectParts": len(initial),
            "afterRetilingSubjectParts": len(after_stock),
            "finalSubjectParts": len(parts),
            "reservedFoundationParts": len(foundation.placements),
            "retileGrowthLimitPerWindow": REGIONAL_GROWTH,
            "adaptiveRecoveryReserve": RECOVERY_BUDGET,
            "historicalOnlyPartsAllocated": 0,
            "optionalGeometryReserveSpent": 0,
            "unspentParts": MAX_PARTS - len(parts) - len(foundation.placements),
            "retileCoverage": coverage_delta(demand, occupied, retiled),
            "recoveryCoverage": coverage_delta(demand, retiled, after),
            "newRoutesAfterRetiling": int(
                (
                    stock_maps["maps"]["optimisticallyReachable"]
                    & ~first_maps["maps"]["optimisticallyReachable"]
                ).sum()
            ),
            "newRoutesAfterRecovery": int(
                (
                    final_maps["maps"]["optimisticallyReachable"]
                    & ~first_maps["maps"]["optimisticallyReachable"]
                ).sum()
            ),
            "recovery": recovery,
        },
    )
    evaluate(
        args,
        path,
        demand,
        index,
        foundation,
        operations + int(str(recovery["proposals"])),
        unchanged_foundation=existing,
        inherited_cavity=grandfathered,
        version="geometry-first-v8.15",
    )


def exterior_refinement(args: argparse.Namespace) -> None:
    demand = demand_for(args)
    parent = args.output / "arm-b"
    solution = args.output / "arm-b/refined"
    original_index, foundation = original(args, demand)
    index, _ = archived(parent, demand, foundation.permission, len(foundation.placements))
    start = tuple(index.placements.values())
    occupied = center_occupancy(index)
    bounds = np.asarray(((0, 0, 0), np.asarray(demand.permission.shape) * CELL_MM))
    full = capture(demand.source, start, bounds)
    head = capture(demand.source, start, demand.roi, clip=True)
    head_mask = demand.head
    seeds = (
        (cell, is_gap)
        for cell, is_gap in ranked_neighborhoods(index, demand.volume.observed_surface, full, head)
        if head_mask[cell]
    )
    report = reconstruct(
        index,
        seeds,
        (full.views, head.views),
        min(MAX_PARTS - len(foundation.placements), len(start) + REFINEMENT_PARTS),
        REFINEMENT_ATTEMPTS,
        monotonic() + REFINEMENT_SECONDS,
        retain_material=(demand.adaptive.reinforcement | demand.historical.reinforcement),
    )
    del full, head
    record = report.record()
    record["status"] = "no eligible geometric change"
    if not report.accepted:
        _write(parent / "exterior-refinement.json", record)
        return
    after = center_occupancy(index)
    mandatory = demand.permission | demand.volume.observed_surface
    if (occupied & mandatory & ~after).any():
        record["status"] = "rolled back: covered material loss"
        _write(parent / "exterior-refinement.json", record)
        return
    _, original_positive, _, _ = physical_cell_masks(
        tuple(original_index.placements.values()), demand.permission.shape
    )
    validate_material(demand, index, original_positive & ~demand.permission)
    parts = tuple(index.placements.values())
    coloured = _colour(parts, capture(demand.source, parts, bounds))
    start_set = set(start)
    parts = tuple(
        p if p in start_set else colour for p, colour in zip(parts, coloured, strict=True)
    )
    index = AssemblyIndex.build(parts, index.allowed, expanded=True)
    if tuple(p for p in parts if p.position.z == 0) != tuple(
        p for p in start if p.position.z == 0
    ) or _ground_interfaces(index, foundation) != _ground_interfaces(original_index, foundation):
        raise ValueError("Exterior refinement changed the frozen foundation interface.")
    solution.mkdir()
    evaluate(
        args,
        solution,
        demand,
        index,
        foundation,
        report.attempts,
        unchanged_foundation=True,
        inherited_cavity=occupied & demand.adaptive.hollow,
        version="geometry-first-v8.15",
    )
    record["status"] = "evaluated as a separate checkpoint"
    _write(parent / "exterior-refinement.json", record)


def compare_principals(args: argparse.Namespace) -> dict[str, Any]:
    rows = {}
    for label in ("arm-a", "arm-b", "arm-b/refined", "lookahead-control", "arm-c/before", "arm-c"):
        path = args.output / label
        if not (path / "result.json").is_file():
            continue
        rows[label] = {
            "result": _json(path / "result.json"),
            "material": _json(path / "material-accounting.json"),
            "fidelity": _json(path / "fidelity.json"),
            "mechanics": _json(path / "mechanical-validation.json"),
            "export": _json(path / "export-audit.json"),
            "historicalRequirements": _json(path / "global-allocation.json")[
                "historicalRequirements"
            ],
        }
    valid = [
        key
        for key, row in rows.items()
        if row["mechanics"]["passed"]
        and row["export"]["canonicalLDrawInventoryAgree"]
        and row["export"]["glbGeometryAndPaletteRoundTripVerified"]
    ]
    best_fresh = min(
        (key for key in valid if key.startswith("arm-c")),
        key=lambda key: checkpoint_rank(rows[key]),
        default=None,
    )
    best = min(
        (key for key in valid if key != "arm-a"),
        key=lambda key: checkpoint_rank(rows[key]),
        default=None,
    )
    best_existing = min(
        (key for key in valid if key.startswith("arm-b")),
        key=lambda key: checkpoint_rank(rows[key]),
        default=None,
    )
    comparisons = {
        "arms": rows,
        "bestDiagnostic": best,
        "bestFresh": best_fresh,
        "bestExisting": best_existing,
        "selected": "V8.9",
        "promotionRequiresVisibleReview": True,
    }
    _write(args.output / "principal-comparison.json", comparisons)
    if "lookahead-control" in rows and "arm-c/before" in rows:
        control_path = args.output / "lookahead-control/missing-material-and-attachment.npz"
        planned_path = args.output / "arm-c/before/missing-material-and-attachment.npz"
        if control_path.exists() and planned_path.exists():
            with np.load(control_path) as control, np.load(planned_path) as planned:
                before = control["historicalCellCentreOccupied"]
                after = planned["historicalCellCentreOccupied"]
                adaptive = planned["adaptiveShell"] | planned["adaptiveReinforcement"]
                became_reachable = (
                    planned["optimisticallyReachable"] & ~control["optimisticallyReachable"]
                )
                initial_comparison = {
                    "newAdaptiveCentres": int((adaptive & after & ~before).sum()),
                    "lostAdaptiveCentres": int((adaptive & before & ~after).sum()),
                    "netAdaptiveCentres": int((adaptive & after).sum() - (adaptive & before).sum()),
                    "additionalUnfilledAdaptiveWithRoutes": int(
                        (adaptive & ~after & ~before & became_reachable).sum()
                    ),
                    "netParts": rows["arm-c/before"]["result"]["parts"]
                    - rows["lookahead-control"]["result"]["parts"],
                    "control": rows["lookahead-control"]["fidelity"]["summary"],
                    "planned": rows["arm-c/before"]["fidelity"]["summary"],
                }
            _write(args.output / "initial-layout-comparison.json", initial_comparison)
    return comparisons


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--reuse-verified-reference", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--stage", choices=STAGES, help=argparse.SUPPRESS)
    args = parser.parse_args()
    args.output = args.output.resolve()
    archives = ROOT / "artifacts/v8"
    args.baseline = archives / "human-bust-64-v89"
    args.history = archives / "human-bust-64-v87"
    args.adaptive = archives / "human-bust-64-v812"
    args.large = archives / "human-bust-80-v814"
    args.ldraw = ROOT / "part_geometry/ldraw_source"
    args.width = WIDTH
    for archived_input in (
        args.baseline,
        args.history,
        args.adaptive,
        args.large,
        args.ldraw,
        args.source.resolve(),
    ):
        if (
            args.output == archived_input
            or args.output in archived_input.parents
            or archived_input in args.output.parents
        ):
            parser.error("Output overlaps a benchmark input.")
    state_path = args.output / "run-state.json"
    if args.stage:
        if _json(state_path)["stages"].get(args.stage, {}).get("status") != "running":
            parser.error("The supervisor must authorize each stage.")
        started = monotonic()
        try:
            if args.stage == "reference":
                reference(args)
            elif args.stage == "regions":
                controlled_regions(args)
            elif args.stage == "refinement":
                exterior_refinement(args)
            elif args.stage == "regional-appearance":
                compare_regional_appearance(args)
            elif args.stage == "visuals":
                from scripts.v815_visuals import render

                render(args, compare_principals(args))
            else:
                arm = {"control": "lookahead-control", "fresh": "arm-c", "existing": "arm-b"}[
                    args.stage
                ]
                principal(args, arm)
            check_memory()
        finally:
            _write(
                args.output / f"{args.stage}-resources.json",
                {"seconds": monotonic() - started, "peakWorkingSetBytes": _working_set()},
            )
        return 0

    args.output.mkdir(parents=True, exist_ok=True)
    state: dict[str, Any]
    if args.resume:
        state = _json(state_path)
        if (
            state["status"] not in ("partial", "finished")
            or all(state["stages"].get(stage, {}).get("status") == "passed" for stage in STAGES)
            or digest(args.source) != SOURCE_SHA256
        ):
            parser.error("Resume requires a partial run with the frozen input.")
        attempt = 1
        while (args.output / f"interrupted-attempt-{attempt}").exists():
            attempt += 1
        archive = args.output / f"interrupted-attempt-{attempt}"
        archive.mkdir()
        for filename in ("run-state.json", "artifact-manifest.json"):
            (args.output / filename).replace(archive / filename)
        for stage in tuple(state["stages"]):
            if state["stages"][stage]["status"] == "passed":
                continue
            del state["stages"][stage]
            outputs = {
                "reference": (
                    "arm-a",
                    "common-material-masks.npz",
                    "frozen-regions.json",
                    "missing-material-diagnosis.json",
                    "verified-archives.json",
                    "verified-v89-baseline.json",
                ),
                "regions": ("regional-comparison.json", "regional-selection.json"),
                "existing": ("arm-b",),
                "control": ("lookahead-control",),
                "fresh": ("arm-c",),
                "refinement": ("arm-b/refined", "arm-b/exterior-refinement.json"),
                "regional-appearance": ("regional-appearance.json",),
                "visuals": tuple(path.name for path in args.output.glob("*.png")),
            }.get(stage, ())
            for filename in (f"{stage}.log", f"{stage}-resources.json", *outputs):
                path = args.output / filename
                if path.exists():
                    destination = archive / filename
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    path.replace(destination)
        state["status"] = "running"
    elif args.reuse_verified_reference:
        if state_path.exists() or _json(args.output / "verified-archives.json")["sha256"] != digest(
            args.source
        ):
            parser.error(
                "Reuse requires a standalone verified reference and no prior supervisor run."
            )
        state = {
            "status": "running",
            "stages": {"reference": {"status": "passed", "reused": True}},
        }
    else:
        if any(args.output.iterdir()):
            parser.error("Use a new empty output directory.")
        state = {"status": "running", "stages": {}}
    started = monotonic()
    for stage, limit in STAGES.items():
        baseline_path = args.output / "verified-v89-baseline.json"
        policy = args.output / "frozen-selection.json"
        if baseline_path.exists() and not policy.exists():
            frozen = _json(baseline_path)
            head = frozen["fidelitySummary"]["head"]["normalizedDepthPercent"]
            _write(
                policy,
                {
                    "gate": GATE,
                    "widthStuds": WIDTH,
                    "partCap": MAX_PARTS,
                    "exactHeadDepthThresholdPercent": head
                    * (1 - GATE["minimumRelativeHeadDepthGain"]),
                    "diagnosticRanking": "V8.13 frozen ranking",
                    "stageSeconds": STAGES,
                    "peakMemoryLimitBytes": PEAK_MEMORY_LIMIT,
                },
            )
        if stage in state["stages"]:
            continue
        if stage in ("existing", "fresh", "regional-appearance") and (
            state["stages"]["regions"]["status"] != "passed"
        ):
            continue
        if stage == "fresh" and state["stages"]["control"]["status"] != "passed":
            continue
        if stage == "refinement" and state["stages"].get("existing", {}).get("status") != "passed":
            continue
        stage_started = monotonic()
        state["stages"][stage] = {"status": "running"}
        _write(state_path, state)
        with (args.output / f"{stage}.log").open("x", encoding="utf-8") as log:
            try:
                result = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "scripts.run_geometry_first_v815",
                        str(args.source),
                        "--output",
                        str(args.output),
                        "--stage",
                        stage,
                    ],
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    timeout=limit,
                    check=False,
                )
                status = "passed" if result.returncode == 0 else f"failed ({result.returncode})"
            except subprocess.TimeoutExpired:
                status = "deadline reached"
        state["stages"][stage] = {"status": status, "seconds": monotonic() - stage_started}
        _write(state_path, state)
        if stage == "reference" and status != "passed":
            break
        if stage in ("existing", "control", "fresh", "refinement"):
            compare_principals(args)
    state["status"] = (
        "finished"
        if all(state["stages"].get(stage, {}).get("status") == "passed" for stage in STAGES)
        else "partial"
    )
    state["latestInvocationSeconds"] = monotonic() - started
    state["seconds"] = sum(row.get("seconds", 0) for row in state["stages"].values())
    _write(state_path, state)
    _write(
        args.output / "artifact-manifest.json",
        {
            p.relative_to(args.output).as_posix(): {"bytes": p.stat().st_size, "sha256": digest(p)}
            for p in sorted(args.output.rglob("*"))
            if p.is_file() and p.suffix != ".tmp" and p != args.output / "artifact-manifest.json"
        },
    )
    return 0 if state["status"] == "finished" else 1


if __name__ == "__main__":
    raise SystemExit(main())
