"""Run bounded offline V8.14 construction experiments on the frozen 80-stud input."""

import argparse
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from time import monotonic
from typing import Any

import numpy as np

from app.conversion.geometry_first_v8 import CELL_MM, SourceGeometry, SourceVolume
from app.conversion.packing_v8 import MAX_PARTS, pack_volume
from app.conversion.v83_mechanics import AssemblyIndex, components, envelope
from app.conversion.v83_surface import capture
from app.conversion.v85_foundation import (
    FOUNDATION_HEIGHT,
    Foundation,
    build_foundation,
    lift,
    validate_foundation,
)
from app.conversion.v86_run import _colour
from app.conversion.v86_shell import ShellPlan
from app.conversion.v87_run import _saved_placements
from app.conversion.v88_migration import SOURCE_SHA256
from app.conversion.v89_measurements import measure_physical
from app.conversion.v812_planning import Features, adaptive_shell
from app.conversion.v813_coverage import Cell, center_occupancy, missing_classes, recover
from app.conversion.v814_retiling import Method, neighborhood, regional_search
from scripts.run_geometry_first_v88 import _json, _write
from scripts.run_geometry_first_v810 import ROOT, _working_set, baseline, digest
from scripts.run_geometry_first_v812 import (
    FOUNDATION_LIMIT,
    GATE,
    PACKING_LIMIT,
    PEAK_MEMORY_LIMIT,
    check_memory,
    prepare,
    selection_failures,
)
from scripts.run_geometry_first_v813 import (
    RECTANGLE_LIMIT,
    WIDTH,
    audit_rows,
    checkpoint_rank,
    coverage_for,
    export_candidate,
    historical_capacity,
    historical_requirements,
    metrics_for,
    verify_manifest,
)
from scripts.v89_principal import _ground_interfaces

VERSION = "geometry-first-v8.14"
PRINCIPAL = ("bridge", "compact", "support-aware")
STAGES = {
    "reference": 140,
    "regions": 150,
    "bridge": 180,
    "compact": 220,
    "support-aware": 260,
    "visuals": 300,
}
HEAD_THRESHOLDS = (15_054, 1_747)
FULL_THRESHOLDS = (66_601, 5_039)
REGIONS_PER_STRATUM = 3
REGION_GAP = (5, 5, 7)
REGIONAL_CONTROL_PARTS = 6


@dataclass
class Demand:
    source: SourceGeometry
    volume: SourceVolume
    features: Features
    adaptive: ShellPlan
    historical: ShellPlan
    permission: np.ndarray
    roi: np.ndarray
    old: dict[str, Any]

    def classes(self, occupied: np.ndarray) -> np.ndarray:
        return missing_classes(
            self.adaptive.shell,
            self.adaptive.reinforcement,
            self.historical.shell,
            self.permission,
            occupied,
        )

    def requirements(self, material: dict[str, Any]) -> dict[str, Any]:
        required = historical_requirements(
            material["historical"], self.old["material"]["historicalCoverage"]
        )
        for scope, values in (("full", FULL_THRESHOLDS), ("head", HEAD_THRESHOLDS)):
            if (
                tuple(
                    required[scope][name]["requiredOccupiedCells"]
                    for name in ("shell", "reinforcement")
                )
                != values
            ):
                raise ValueError("Frozen V8.12/V8.13 historical thresholds changed.")
        return required


def demand_for(args: argparse.Namespace) -> Demand:
    source, volume, features = prepare(args)
    adaptive, permission, shell = adaptive_shell(volume, features)
    historical = ShellPlan(
        shell, permission & ~shell, adaptive.hollow, adaptive.unreachable_shell, ()
    )
    old = _json(args.output / "verified-v89-baseline.json")
    return Demand(
        source,
        volume,
        features,
        adaptive,
        historical,
        permission,
        np.asarray(old["headRoiMm"]) * WIDTH / 64,
        old,
    )


def archived_index(path: Path, demand: Demand, foundation_count: int) -> AssemblyIndex:
    saved = _saved_placements(_json(path / "canonical-lego-model.json"))
    audit_rows(path, saved)
    return AssemblyIndex.build(
        tuple(lift(p, -FOUNDATION_HEIGHT) for p in saved[:-foundation_count]),
        demand.permission,
        expanded=True,
    )


def archive_foundation(args: argparse.Namespace, demand: Demand) -> Foundation:
    parts = _saved_placements(_json(args.bridge / "canonical-lego-model.json"))
    allocation = _json(args.bridge / "part-allocation.json")
    with np.load(args.bridge / "material-masks.npz", allow_pickle=False) as masks:
        for key, expected in (
            ("permission", demand.permission),
            ("cavity", demand.adaptive.hollow),
            ("shell", demand.adaptive.shell),
            ("historical_shell", demand.historical.shell),
            ("reinforcement", demand.adaptive.reinforcement),
            ("feature_region", demand.features.region_ids),
        ):
            if not np.array_equal(masks[key], expected):
                raise ValueError(f"Frozen V8.12 mask changed: {key}")
        return Foundation(parts[-allocation["foundation"] :], masks["foundation"], {}, 0)


def freeze_regions(args: argparse.Namespace, demand: Demand, occupied: np.ndarray) -> None:
    with np.load(args.previous / "arm-a" / "missing-material-and-attachment.npz") as maps:
        if not np.array_equal(occupied, maps["historicalCellCentreOccupied"]):
            raise ValueError("V8.13 classification does not match V8.12 occupancy.")
        reachable = maps["optimisticallyReachable"]
        component = maps["connectedRegion"]
    head = np.zeros_like(occupied)
    low = np.floor(demand.roi[0] / CELL_MM + 1e-8).astype(int)
    high = np.ceil(demand.roi[1] / CELL_MM - 1e-8).astype(int)
    head[tuple(slice(a, b) for a, b in zip(low, high, strict=True))] = True
    regions = []
    counts = np.bincount(component.ravel())
    for name, mask in (
        (
            "projected adaptive shell with no route",
            demand.adaptive.shell & demand.features.projected & ~reachable,
        ),
        (
            "head historical and adaptive reinforcement with no route",
            demand.historical.reinforcement & demand.adaptive.reinforcement & head & ~reachable,
        ),
        ("adaptive reinforcement with no route", demand.adaptive.reinforcement & ~reachable),
        ("large historical backing component", demand.historical.reinforcement & ~head),
        (
            "reachable adaptive control",
            (demand.adaptive.shell | demand.adaptive.reinforcement) & reachable,
        ),
    ):
        candidates = np.argwhere(mask & ~occupied)
        counts_by_cell = counts[component[tuple(candidates.T)]]
        order = np.argsort(-counts_by_cell, kind="stable")
        selected = 0
        for cell in candidates[order]:
            if cell[2] < 2 or any(
                np.all(np.abs(cell - row["seed"]) < REGION_GAP) for row in regions
            ):
                continue
            seed = tuple(int(value) for value in cell)
            regions.append(
                {
                    "seed": seed,
                    "stratum": name,
                    "archiveComponent": int(component[seed]),
                    "archiveReachable": bool(reachable[seed]),
                }
            )
            selected += 1
            if selected == REGIONS_PER_STRATUM:
                break
    _write(args.output / "frozen-regions.json", regions)


def reference(args: argparse.Namespace) -> None:
    if digest(args.source) != SOURCE_SHA256:
        raise ValueError("Frozen input hash changed.")
    archives = {
        path.name: verify_manifest(path) for path in (args.baseline, args.bridge, args.previous)
    }
    if _json(args.bridge / "frozen-selection.json")["gate"] != GATE:
        raise ValueError("Frozen selection policy changed.")
    baseline(args)
    audit_rows(args.baseline, _saved_placements(_json(args.baseline / "canonical-lego-model.json")))
    demand = demand_for(args)
    foundation = archive_foundation(args, demand)
    count = len(foundation.placements)
    original_engagements = None
    original_ground = None
    reports = {}
    for name, path in (("V8.12-B", args.bridge), ("V8.13-B", args.previous / "arm-b")):
        index = archived_index(path, demand, count)
        final, mechanics, checks = validate_foundation(index, foundation, MAX_PARTS)
        if final != _saved_placements(_json(path / "canonical-lego-model.json")):
            raise ValueError("Archive foundation or pose order changed.")
        engagements = _ground_interfaces(index, foundation)
        ground = tuple(p for p in index.placements.values() if p.position.z == 0)
        actual = center_occupancy(index)
        if original_engagements is None:
            original_engagements, original_ground = engagements, ground
            with np.load(path / "material-masks.npz") as masks:
                if not np.array_equal(masks["subject_occupied"], actual):
                    raise ValueError("V8.12-B occupancy differs.")
            freeze_regions(args, demand, actual)
        elif engagements != original_engagements or ground != original_ground:
            raise ValueError("V8.13-B changed frozen foundation engagements or receivers.")
        material = coverage_for(
            demand.volume, demand.adaptive, demand.historical, actual, demand.roi
        )
        material_path = path / (
            "coverage.json" if name == "V8.12-B" else "material-accounting.json"
        )
        archived_material = _json(material_path)
        if any(archived_material[key] != value for key, value in material.items()):
            raise ValueError("Archive coverage mismatch.")
        checks.update(
            passed=mechanics.passed,
            exactFoundationEngagements=len(engagements),
            foundationUnchanged=True,
        )
        saved_checks = _json(
            path / ("mechanics.json" if name == "V8.12-B" else "mechanical-validation.json")
        )
        actual_checks = {
            key: getattr(mechanics, key)
            for key in mechanics.__dataclass_fields__
            if key != "occupancy"
        } | checks
        if any(actual_checks.get(key) != value for key, value in saved_checks.items()):
            raise ValueError("Archive mechanical measurements changed.")
        measured = metrics_for(
            demand.source, demand.volume, tuple(index.placements.values()), demand.roi
        )
        saved_fidelity = _json(path / "fidelity.json")["summary"]
        for scope, values in measured["summary"].items():
            if any(
                not np.isclose(value, saved_fidelity[scope][key], rtol=0, atol=1e-7)
                for key, value in values.items()
            ):
                raise ValueError("Frozen fidelity replay differs.")
        reports[name] = {
            "parts": len(final),
            "subject": len(final) - count,
            "foundation": count,
            "remainingBudget": MAX_PARTS - len(final),
            "mechanics": actual_checks,
            "material": material,
            "thresholds": demand.requirements(material),
            "fidelity": measured,
            "savedFullPrecisionSummary": saved_fidelity,
            "exportAudit": _json(path / "export-audit.json"),
        }
    _write(
        args.output / "verified-baselines.json",
        {
            "manifestsVerified": archives,
            "sourceSha256": SOURCE_SHA256,
            **reports,
            "archivedHistoricalCapacity": _json(
                args.previous / "arm-a" / "historical-capacity-bound.json"
            ),
            "archivedV812Allocation": _json(args.bridge / "part-allocation.json"),
        },
    )


def coverage_delta(demand: Demand, before: np.ndarray, after: np.ndarray) -> dict[str, int]:
    gained = after & ~before
    return {
        "adaptiveShell": int((gained & demand.adaptive.shell).sum()),
        "adaptiveReinforcement": int((gained & demand.adaptive.reinforcement).sum()),
        "historicalShell": int((gained & demand.historical.shell).sum()),
        "historicalReinforcement": int((gained & demand.historical.reinforcement).sum()),
        "uniqueRequiredCells": int((gained & demand.permission).sum()),
        "lostCellCentres": int((before & ~after).sum()),
    }


def attachment(
    index: AssemblyIndex, demand: Demand
) -> tuple[dict[str, object], dict[str, np.ndarray]]:
    return recover(
        index,
        demand.classes(center_occupancy(index)),
        demand.features.projected,
        demand.features.region_ids,
        len(index.placements),
        RECTANGLE_LIMIT,
    )


def save_feasibility(
    path: Path, index: AssemblyIndex, demand: Demand, requirements: dict[str, Any]
) -> dict[str, Any]:
    occupied = center_occupancy(index)
    diagnostics, maps = attachment(index, demand)
    np.savez_compressed(
        path / "missing-material-and-attachment.npz",
        historicalCellCentreOccupied=occupied,
        historicalShell=demand.historical.shell,
        historicalReinforcement=demand.historical.reinforcement,
        adaptiveShell=demand.adaptive.shell,
        adaptiveReinforcement=demand.adaptive.reinforcement,
        intentionalCavity=demand.adaptive.hollow,
        permission=demand.permission,
        demandClass=demand.classes(occupied),
        **maps,
    )
    _write(path / "global-allocation.json", {"historicalRequirements": requirements})
    historical_capacity(path, demand.old)
    report = {}
    for key, mask in (
        ("adaptiveShell", demand.adaptive.shell),
        ("adaptiveReinforcement", demand.adaptive.reinforcement),
        ("historicalShell", demand.historical.shell),
        ("historicalReinforcement", demand.historical.reinforcement),
    ):
        missing = mask & ~occupied
        report[key] = {
            "missing": int(missing.sum()),
            "direct": int((missing & maps["directlyAttachable"]).sum()),
            "optimistic": int((missing & maps["optimisticallyReachable"]).sum()),
        }
    _write(path / "attachment-feasibility.json", {"proposalScan": diagnostics, "classes": report})
    return maps


def controlled_regions(args: argparse.Namespace) -> None:
    demand = demand_for(args)
    foundation = archive_foundation(args, demand)
    index = archived_index(args.bridge, demand, len(foundation.placements))
    parts = tuple(index.placements.values())
    before = center_occupancy(index)
    classes = demand.classes(before)
    frozen = _json(args.output / "frozen-regions.json")
    rows = []
    for region in frozen:
        seed: Cell = tuple(region["seed"])
        for method in ("add-only", "greedy", "cp-sat"):
            started = monotonic()
            trial = trial_index(index)
            if method == "add-only":
                # Use the same expanded whole-owner window as both replacement arms.
                try:
                    box, _ = neighborhood(trial, seed, remove=True)
                except ValueError:
                    box, _ = neighborhood(trial, seed, remove=False)
                result, maps = recover(
                    trial,
                    classes,
                    demand.features.projected,
                    demand.features.region_ids,
                    len(parts) + REGIONAL_CONTROL_PARTS,
                    RECTANGLE_LIMIT,
                    regional_window=box,
                )
                result.update(
                    method=method,
                    seed=seed,
                    netParts=len(trial.placements) - len(parts),
                    seedDirect=bool(maps["directlyAttachable"][seed]),
                    seedOptimistic=bool(maps["optimisticallyReachable"][seed]),
                )
            else:
                result = regional_search(
                    trial,
                    seed,
                    classes,
                    demand.features.projected,
                    len(parts) + REGIONAL_CONTROL_PARTS,
                    method,
                )
            after = center_occupancy(trial)
            if len(trial.placements) != len(parts) or result.get("status") == "accepted":
                validate_foundation(trial, foundation, MAX_PARTS)
            rows.append(
                {
                    **region,
                    **result,
                    "coverageDelta": coverage_delta(demand, before, after),
                    "seedRecovered": bool(after[seed]),
                    "trialSeconds": monotonic() - started,
                }
            )
        _write(args.output / "regional-comparison.json", rows)
        check_memory()
    totals = {}
    for method in ("add-only", "greedy", "cp-sat"):
        trials = [r for r in rows if r["method"] == method]
        totals[method] = {
            "adaptiveRecovered": sum(
                r["coverageDelta"]["adaptiveShell"] + r["coverageDelta"]["adaptiveReinforcement"]
                for r in trials
            ),
            "seedRecovered": sum(r["seedRecovered"] for r in trials),
            "netParts": sum(r.get("netParts", 0) for r in trials),
            "partsSavedInSavingTransactions": -sum(min(0, r.get("netParts", 0)) for r in trials),
            "seconds": sum(r["trialSeconds"] for r in trials),
        }
    chosen = max(
        ("greedy", "cp-sat"),
        key=lambda name: (
            totals[name]["adaptiveRecovered"],
            totals[name]["seedRecovered"],
            -totals[name]["netParts"],
        ),
    )
    _write(
        args.output / "regional-selection.json",
        {"chosen": chosen, "totals": totals, "pool": "demand-and-support shortlist"},
    )


def evaluate(
    args: argparse.Namespace,
    path: Path,
    demand: Demand,
    index: AssemblyIndex,
    foundation: Foundation,
    operations: int,
    *,
    unchanged_foundation: bool,
    inherited_cavity: np.ndarray | None = None,
    version: str = VERSION,
) -> dict[str, Any]:
    final, mechanics, checks = validate_foundation(index, foundation, MAX_PARTS)
    subject = tuple(index.placements.values())
    occupied = center_occupancy(index)
    cavity = occupied & demand.adaptive.hollow
    if np.any(cavity if inherited_cavity is None else cavity & ~inherited_cavity):
        raise ValueError("Intentional cavity was occupied.")
    if not np.array_equal(
        occupied, mechanics.occupancy[: occupied.shape[0], : occupied.shape[1], FOUNDATION_HEIGHT:]
    ):
        raise ValueError("Independent mechanical cell-centre occupancy differs.")
    material = coverage_for(demand.volume, demand.adaptive, demand.historical, occupied, demand.roi)
    material["body"] = measure_physical(subject, demand.permission.shape)
    material["fragmentation"] = {
        "nominalPartCellCounts": dict(
            Counter(np.prod([s.stop - s.start for s in envelope(p)]).item() for p in subject)
        ),
        "subjectConnectorGroupsBeforeFoundation": len(components(index.links)),
        "missingHistoricalCellCentres": int((demand.permission & ~occupied).sum()),
    }
    historical = demand.requirements(material)
    measured = metrics_for(demand.source, demand.volume, subject, demand.roi)
    complete = not np.any((demand.adaptive.shell | demand.adaptive.reinforcement) & ~occupied)
    failures = selection_failures(
        measured["summary"],
        measured["candidate"],
        material["historical"],
        bool(complete),
        demand.old,
    )
    report = {
        "status": "coverage-complete diagnostic" if complete else "incomplete diagnostic",
        "parts": len(final),
        "subjectParts": len(subject),
        "foundationParts": len(foundation.placements),
        "remainingBudget": MAX_PARTS - len(final),
        "gatesFailed": failures,
        "visibleReviewRequiredForPromotion": True,
    }
    _write(path / "fidelity.json", measured)
    _write(
        path / "mechanical-validation.json",
        {
            **{
                key: getattr(mechanics, key)
                for key in mechanics.__dataclass_fields__
                if key != "occupancy"
            },
            **checks,
            "passed": mechanics.passed,
            "foundationUnchanged": unchanged_foundation,
            "exactFoundationEngagements": len(_ground_interfaces(index, foundation)),
        },
    )
    _write(path / "material-accounting.json", material)
    _write(path / "global-allocation.json", {"historicalRequirements": historical})
    export_candidate(
        path, args, demand.source, final, mechanics, report["status"], operations, version=version
    )
    _write(path / "result.json", report)
    return report


def measure_capacity_only_retiling(args: argparse.Namespace) -> None:
    """Test whether released stock alone is feasible in the same frozen regions."""
    demand = demand_for(args)
    foundation = archive_foundation(args, demand)
    source_index = archived_index(args.bridge, demand, len(foundation.placements))
    classes = demand.classes(center_occupancy(source_index))
    rows = []
    for region in _json(args.output / "frozen-regions.json"):
        index = trial_index(source_index)
        row = regional_search(
            index,
            tuple(region["seed"]),
            classes,
            demand.features.projected,
            len(index.placements),
            "cp-sat",
            require_savings=True,
        )
        if row["status"] == "accepted":
            validate_foundation(index, foundation, MAX_PARTS)
        rows.append({**region, **row})
        _write(args.output / "capacity-only-regional-retiling.json", rows)
        check_memory()


def trial_index(index: AssemblyIndex) -> AssemblyIndex:
    """Share frozen permission and isolate all mutable transaction state."""
    return AssemblyIndex(
        index.owners.copy(),
        index.placements.copy(),
        {owner: linked.copy() for owner, linked in index.links.items()},
        index.lineage.copy(),
        index.allowed,
        index.next_id,
        expanded=True,
    )


def principal(args: argparse.Namespace, arm: str) -> None:
    path = args.output / arm
    path.mkdir()
    demand = demand_for(args)
    original_foundation = arm == "bridge"
    operations = 0
    if original_foundation:
        foundation = archive_foundation(args, demand)
        index = archived_index(args.bridge, demand, len(foundation.placements))
    else:
        preflight = next(
            row
            for row in _json(args.bridge / "preflight.json")["layouts"]
            if row["layout"] == "compact"
        )
        future = arm == "support-aware"
        # Reserve the archived 80-stud foundation provisionally. The actual
        # independently rebuilt foundation is counted before any export.
        reserve = preflight["foundationParts"]
        packed = pack_volume(
            demand.adaptive.shell | demand.adaptive.reinforcement,
            permission=demand.permission,
            volume_first=True,
            max_parts=MAX_PARTS - reserve,
            max_operations=PACKING_LIMIT,
            future_reinforcement=(demand.adaptive.reinforcement | demand.historical.reinforcement)
            if future
            else None,
        )
        operations = packed.operations
        if packed.stop_reason in ("part cap", "operation limit"):
            raise ValueError(
                f"Initial subject ended as a capped packing prefix: {packed.stop_reason}"
            )
        bounds = np.asarray(((0, 0, 0), np.asarray(demand.permission.shape) * CELL_MM))
        parts = _colour(packed.placements, capture(demand.source, packed.placements, bounds))
        index = AssemblyIndex.build(parts, demand.permission, expanded=True)
        foundation = build_foundation(
            index, MAX_PARTS, max_footprint_cells=FOUNDATION_LIMIT, consolidate_bonds=True
        )
        if not future and (
            len(parts) != preflight["subjectParts"]
            or len(foundation.placements) != reserve
            or packed.stop_reason != preflight["stopReason"]
        ):
            raise ValueError("Compact packing or foundation differs from archived preflight.")
        _write(
            path / "initial-packing.json",
            {
                "archivedCompactReproduced": not future,
                "futureConnectorScoring": future,
                "operations": operations,
                "stopReason": packed.stop_reason,
                "subjectParts": len(parts),
                "foundationParts": len(foundation.placements),
            },
        )

    initial = tuple(index.placements.values())
    ground = tuple(p for p in initial if p.position.z == 0)
    engagements = _ground_interfaces(index, foundation)
    before = center_occupancy(index)
    cap = MAX_PARTS - len(foundation.placements)
    before_path = path / "before"
    before_path.mkdir()
    initial_material = coverage_for(
        demand.volume, demand.adaptive, demand.historical, before, demand.roi
    )
    before_maps = save_feasibility(
        before_path, index, demand, demand.requirements(initial_material)
    )
    if not original_foundation:
        if arm == "compact" and any(
            initial_material["adaptive"]["full"][name]["missing"] != preflight[field]
            for name, field in (
                ("shell", "missingAdaptiveShell"),
                ("reinforcement", "missingAdaptiveReinforcement"),
            )
        ):
            raise ValueError("Reproduced compact adaptive omissions differ from preflight.")
        evaluate(
            args, before_path, demand, index, foundation, operations, unchanged_foundation=False
        )
    else:
        _write(before_path / "material-accounting.json", initial_material)

    method: Method = _json(args.output / "regional-selection.json")["chosen"]
    regional = []
    for region in _json(args.output / "frozen-regions.json"):
        seed: Cell = tuple(region["seed"])
        if center_occupancy(index)[seed]:
            continue
        result = regional_search(
            index,
            seed,
            demand.classes(center_occupancy(index)),
            demand.features.projected,
            cap,
            method,
        )
        regional.append({**region, **result})
        check_memory()
    _write(path / "regional-replacement.json", regional)
    retiled = center_occupancy(index)
    stock_path = path / "after-retiling"
    stock_path.mkdir()
    stock_material = coverage_for(
        demand.volume, demand.adaptive, demand.historical, retiled, demand.roi
    )
    stock_maps = save_feasibility(stock_path, index, demand, demand.requirements(stock_material))
    stock = tuple(index.placements.values())
    classes = demand.classes(retiled)
    recovery, _ = recover(
        index,
        classes,
        demand.features.projected,
        demand.features.region_ids,
        cap,
        RECTANGLE_LIMIT,
        adaptive_only=True,
    )
    operations += int(recovery["proposals"])  # type: ignore[call-overload]
    parts = tuple(index.placements.values())
    if len(parts) > len(stock):
        bounds = np.asarray(((0, 0, 0), np.asarray(demand.permission.shape) * CELL_MM))
        coloured = _colour(parts, capture(demand.source, parts, bounds))
        parts = (*stock, *coloured[len(stock) :])
        index = AssemblyIndex.build(parts, demand.permission, expanded=True)

    if (
        tuple(p for p in parts if p.position.z == 0) != ground
        or _ground_interfaces(index, foundation) != engagements
    ):
        raise ValueError("A regional edit changed the frozen ground interface.")
    after = center_occupancy(index)
    if np.any(before & ~after):
        raise ValueError("Regional reconstruction or recovery lost occupied cell centres.")
    newly_reachable = (
        stock_maps["optimisticallyReachable"] & ~before_maps["optimisticallyReachable"]
    )
    _write(
        path / "construction-accounting.json",
        {
            "initialStock": len(initial),
            "afterRetilingStock": len(stock),
            "finalStock": len(parts),
            "netRetilingParts": len(stock) - len(initial),
            "retilingCoverage": coverage_delta(demand, before, retiled),
            "recoveryCoverage": coverage_delta(demand, retiled, after),
            "newlyReachableUnfilledAdaptive": int(
                (newly_reachable & ((classes == 1) | (classes == 2))).sum()
            ),
            "newlyReachableUnfilledHistoricalReinforcement": int(
                (newly_reachable & demand.historical.reinforcement & ~retiled).sum()
            ),
            "recovery": recovery,
            "acceptedReplacementParts": sum(len(row.get("added", [])) for row in regional),
            "removedReplacementParts": sum(
                len(row.get("removed", [])) for row in regional if row["status"] == "accepted"
            ),
            "retainedGroundAndFoundationEngagements": len(engagements),
        },
    )
    final_material = coverage_for(
        demand.volume, demand.adaptive, demand.historical, after, demand.roi
    )
    save_feasibility(path, index, demand, demand.requirements(final_material))
    evaluate(
        args, path, demand, index, foundation, operations, unchanged_foundation=original_foundation
    )


def compare(args: argparse.Namespace) -> dict[str, Any]:
    rows = {}
    for arm in PRINCIPAL:
        for label in (arm, f"{arm}/before"):
            path = args.output / label
            if not (path / "result.json").exists():
                continue
            rows[label] = {
                "result": _json(path / "result.json"),
                "material": _json(path / "material-accounting.json"),
                "historicalRequirements": _json(path / "global-allocation.json")[
                    "historicalRequirements"
                ],
                "mechanics": _json(path / "mechanical-validation.json"),
                "export": _json(path / "export-audit.json"),
                "fidelity": _json(path / "fidelity.json"),
            }
    eligible = [
        name
        for name, row in rows.items()
        if row["mechanics"]["passed"]
        and row["export"]["canonicalLDrawInventoryAgree"]
        and row["export"]["glbGeometryAndPaletteRoundTripVerified"]
    ]
    best = min(eligible, key=lambda name: checkpoint_rank(rows[name]), default=None)
    result = {
        "bestDiagnostic": best,
        "selectedReference": "V8.9",
        "promotionRequiresFrozenGatesAndVisualReview": True,
        "arms": rows,
    }
    _write(args.output / "principal-comparison.json", result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--stage", choices=STAGES, help=argparse.SUPPRESS)
    parser.add_argument("--resume-after-reference", action="store_true")
    args = parser.parse_args()
    args.output = args.output.resolve()
    archive = ROOT / "artifacts/v8"
    args.baseline = archive / "human-bust-64-v89"
    args.history = archive / "human-bust-64-v87"
    args.bridge = archive / "human-bust-80-v812"
    args.previous = archive / "human-bust-80-v813/aligned-stock"
    args.ldraw = ROOT / "part_geometry/ldraw_source"
    args.width = WIDTH
    for path in (archive, args.ldraw, args.source.resolve()):
        if args.output == path or args.output in path.parents:
            parser.error("Use a new output directory independent of archived inputs.")
    for path in (args.previous.parent, args.bridge, args.baseline, args.history, args.ldraw):
        if args.output == path or path in args.output.parents:
            parser.error("Output overlaps a previous archive or authored data.")
    state_path = args.output / "run-state.json"
    if args.stage:
        if _json(state_path)["stages"].get(args.stage, {}).get("status") != "running":
            parser.error("The supervisor must authorize each stage.")
        try:
            if args.stage == "reference":
                reference(args)
            elif args.stage == "regions":
                controlled_regions(args)
            elif args.stage == "visuals":
                from scripts.v814_visuals import render

                measure_capacity_only_retiling(args)
                render(args, compare(args)["bestDiagnostic"])
            else:
                principal(args, args.stage)
            check_memory()
        finally:
            _write(
                args.output / f"{args.stage}-resources.json",
                {"peakWorkingSetBytes": _working_set()},
            )
        return 0

    args.output.mkdir(parents=True, exist_ok=True)
    if args.resume_after_reference:
        state = _json(state_path)
        previous_stages = state["stages"]
        if (
            state["status"] != "partial"
            or set(previous_stages) != {"reference", "regions"}
            or previous_stages["reference"]["status"] != "passed"
            or digest(args.source) != SOURCE_SHA256
        ):
            parser.error("Resume requires a verified reference and an incomplete regional pilot.")
        pilot = args.output / "unfiltered-regional-pilot"
        pilot.mkdir()
        for name in (
            "run-state.json",
            "regions.log",
            "regional-comparison.json",
            "artifact-manifest.json",
        ):
            path = args.output / name
            if path.is_file():
                path.rename(pilot / name)
        state = {"status": "running", "stages": {"reference": previous_stages["reference"]}}
    else:
        if any(args.output.iterdir()):
            parser.error("Use a new empty output directory.")
        state = {"status": "running", "stages": {}}
    _write(
        args.output / "frozen-selection.json",
        {
            "sourceSha256": SOURCE_SHA256,
            "widthStuds": WIDTH,
            "partCap": MAX_PARTS,
            "stageSeconds": STAGES,
            "workingSetLimitBytes": PEAK_MEMORY_LIMIT,
            "gate": GATE,
            "reference": "V8.9",
            "diagnosticRanking": "V8.13 frozen ranking",
        },
    )
    started = monotonic()
    for stage, timeout in STAGES.items():
        if stage in state["stages"]:
            continue
        if stage == "support-aware":
            rows = compare(args)["arms"]
            if any(not row["result"]["gatesFailed"] for row in rows.values()):
                state["stages"][stage] = {"status": "skipped; regional arm passed numeric gates"}
                _write(state_path, state)
                continue
        if stage == "visuals" and not state.get("bestDiagnostic"):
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
                        "scripts.run_geometry_first_v814",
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
        if stage in PRINCIPAL:
            state["bestDiagnostic"] = compare(args)["bestDiagnostic"]
        _write(state_path, state)
        if stage in ("reference", "regions") and status != "passed":
            break
    state["status"] = (
        "finished"
        if len(state["stages"]) == len(STAGES)
        and all(
            row["status"] == "passed" or row["status"].startswith("skipped")
            for row in state["stages"].values()
        )
        else "partial"
    )
    state["seconds"] = monotonic() - started
    _write(state_path, state)
    _write(
        args.output / "artifact-manifest.json",
        {
            path.relative_to(args.output).as_posix(): {
                "bytes": path.stat().st_size,
                "sha256": digest(path),
            }
            for path in sorted(args.output.rglob("*"))
            if path.is_file() and path.suffix != ".tmp"
        },
    )
    return 0 if state["status"] == "finished" else 1


if __name__ == "__main__":
    raise SystemExit(main())
