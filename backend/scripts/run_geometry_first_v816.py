"""Replay the frozen 64-stud sculpture and test dependency-driven retiling offline."""

import argparse
import subprocess
import sys
from collections import Counter
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from time import monotonic
from typing import Any

import numpy as np

from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.geometry_first_v8 import CELL_MM
from app.conversion.packing_v8 import MAX_PARTS
from app.conversion.v83_mechanics import (
    AssemblyIndex,
    body_cells,
    envelope,
    inside_protection,
    neighbors,
)
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY
from app.conversion.v83_surface import apply_colour
from app.conversion.v85_foundation import Foundation, validate_foundation
from app.conversion.v88_migration import SOURCE_SHA256
from app.conversion.v89_measurements import physical_cell_masks
from app.conversion.v813_coverage import Cell, Section, center_occupancy, placement_record
from app.conversion.v814_retiling import (
    MAX_CANDIDATES,
    MAX_EXTENT,
    MAX_EXTRA_PARTS,
    MAX_OWNERS,
    SOLVER_DETERMINISTIC_SECONDS,
    SOLVER_SECONDS,
    contacts,
    neighborhood,
    regional_search,
)
from app.conversion.v815_support import ascending_reachability
from app.conversion.v816_dependencies import (
    MAX_BRANCHES,
    MAX_DEPTH,
    MAX_OWNER_EXPANSIONS,
    MAX_ROUTES,
    MAX_TRIAL_POSES,
    blocking_owners,
    extract_region,
    near_cell,
    prototypes,
    route_witnesses,
    supports_at,
)
from scripts.run_geometry_first_v88 import _json, _write
from scripts.run_geometry_first_v810 import ROOT, _working_set, digest
from scripts.run_geometry_first_v812 import GATE, PEAK_MEMORY_LIMIT, check_memory
from scripts.run_geometry_first_v813 import checkpoint_rank, metrics_for, verify_manifest
from scripts.run_geometry_first_v814 import attachment, coverage_delta, evaluate, trial_index
from scripts.run_geometry_first_v815 import (
    SameScaleDemand,
    archived,
    demand_for,
    diagnose,
    material_for,
    original,
    patch_reviewer,
    validate_material,
)
from scripts.v89_principal import _ground_interfaces

WIDTH = 64
STAGES = {"reference": 180, "graph": 220, "regions": 260, "principal": 190, "visuals": 240}
THRESHOLDS = {"full": (39948, 2626), "head": (9293, 971)}
HEAD_DEPTH_MAX = 0.7161721780731636
MAX_COHORT_PER_STRATUM = 2
MIN_FRESH_EXCESS_RECOVERY = 8
MIN_FRESH_GROUP_WINS = 2
MAX_PRINCIPAL_GROUPS = 14
MAX_PRINCIPAL_GROWTH = 84
MODES = (
    ("spatial-R1", False, False),
    ("spatial-R2", False, True),
    ("dependency-R1", True, False),
    ("dependency-R2", True, True),
)


def start(args: argparse.Namespace, demand: SameScaleDemand) -> tuple[AssemblyIndex, Foundation]:
    with np.load(args.history / "material-classes.npz", allow_pickle=False) as data:
        return archived(args.previous / "arm-b", demand, data["foundation_permission"], 599)


def point_available(point: Cell, planes: np.ndarray) -> bool:
    from app.conversion.v88_pose import LDU_PER_PLATE, LDU_PER_STUD

    x, y, z = point
    return bool(planes[x // LDU_PER_STUD, y // LDU_PER_STUD, z // LDU_PER_PLATE])


def intrinsic_cells(
    args: argparse.Namespace,
    demand: SameScaleDemand,
    index: AssemblyIndex,
    rectangular: np.ndarray,
    mixed: np.ndarray,
    planes: np.ndarray,
) -> None:
    stock = prototypes(specialized=True)
    missing = demand.adaptive.shell & ~rectangular
    with np.load(args.history / "boundary-evidence.npz", allow_pickle=False) as archive:
        surface = dict(archive.items())
    lookup = {tuple(row): i for i, row in enumerate(surface["cells"].tolist())}
    head = demand.head
    rows = []
    for x, y, z in np.argwhere(missing).tolist():
        cell = (x, y, z)
        center = (np.asarray(cell) + 0.5) * CELL_MM
        candidates = []
        for part in near_cell(cell, stock):
            receivers = [point for point, male in sorted(contacts(part)) if not male]
            result = {
                **placement_record(part),
                "reviewedSpecialized": part.brick_type.shape != "rectangular",
                "receiverPositionsLdu": receivers,
            }
            section = envelope(part)
            if any(
                s.start < 0 or s.stop > n
                for s, n in zip(section, demand.permission.shape, strict=True)
            ):
                result["outcome"] = "outside frozen grid"
            elif not inside_protection(part, demand.permission):
                result["outcome"] = "positive-volume body exceeds permission"
                forbidden = body_cells(part, positive_volume=True) & ~demand.permission[section]
                result["forbiddenBodyCells"] = (
                    np.argwhere(forbidden) + [s.start for s in section]
                ).tolist()
            else:
                body, envelope_only = blocking_owners(index, part)
                result["existingBodyConflicts"] = sorted(body)
                result["existingEnvelopeOnlyConflicts"] = sorted(envelope_only)
                result["support"] = [
                    {
                        "receiverLdu": receiver,
                        "reachableStud": point_available(receiver, planes),
                        "geometricStudProposals": len(set(supports_at(receiver, stock))),
                        "permittedSupportPoses": [
                            {
                                **placement_record(lower),
                                "ascending": any(
                                    point_available(point, planes)
                                    for point, male in contacts(lower)
                                    if not male
                                ),
                            }
                            for lower in dict.fromkeys(supports_at(receiver, stock))
                            if inside_protection(lower, demand.permission)
                            and index.supports(lower, part)
                        ],
                    }
                    for receiver in receivers
                ]
                result["outcome"] = (
                    "reachable in optimistic model"
                    if any(point_available(r, planes) for r in receivers)
                    else "no ascending route to any exact receiver"
                )
            candidates.append(result)
        at = lookup.get(cell)
        correspondence = []
        if at is not None:
            for sample, face in enumerate(surface["face_ids"][at].tolist()):
                if face >= 0:
                    correspondence.append(
                        {
                            "faceIndex": face,
                            "pointMm": surface["closest_mm"][at, sample].tolist(),
                            "distanceMm": float(surface["distance_mm"][at, sample]),
                            "normal": surface["normals"][at, sample].tolist(),
                        }
                    )
        counts = Counter(row["outcome"] for row in candidates)
        rows.append(
            {
                "cell": cell,
                "centreMm": center.tolist(),
                "sourceRelativeToWidth": (center / 512).tolist(),
                "head": bool(head[cell]),
                "adaptiveShell": True,
                "adaptiveReinforcement": bool(demand.adaptive.reinforcement[cell]),
                "historicalShell": bool(demand.historical.shell[cell]),
                "historicalReinforcement": bool(demand.historical.reinforcement[cell]),
                "observed": bool(demand.volume.observed_surface[cell]),
                "permission": bool(demand.permission[cell]),
                "firstHit": bool(demand.features.projected[cell]),
                "regionalSourceNormalVariation": float(
                    demand.features.measurements["normalVariation"][
                        demand.features.region_ids[cell]
                    ]
                ),
                "archivedNormalConsistency": float(surface["orientation_consistency"][at])
                if at is not None and np.isfinite(surface["orientation_consistency"][at])
                else None,
                "sourceTriangles": correspondence,
                "neighbors": {
                    i: placement_record(index.placements[i])
                    for i in sorted(
                        neighbors(index.owners, (slice(x, x + 1), slice(y, y + 1), slice(z, z + 1)))
                    )
                },
                "reachableWithReviewedMixedStock": bool(mixed[cell]),
                "candidateCounts": dict(counts),
                "candidates": candidates,
            }
        )
    _write(
        args.output / "intrinsic-four-cells.json",
        {
            "counts": {"rectangular": len(prototypes()), "reviewedMixed": len(stock)},
            "scope": (
                "all translations of admitted upright integer-grid rotation profiles "
                "with exact vertical engagement"
            ),
            "assumptions": [
                "any permitted receiver on the floor",
                "mutually competing bodies may overlap",
                "strict positive-volume permission",
                "reviewed cell-centre coverage",
            ],
            "cells": rows,
        },
    )


def reference(args: argparse.Namespace) -> None:
    if digest(args.source) != SOURCE_SHA256:
        raise ValueError("Source digest differs from frozen V8.9.")
    manifests = {p.name: verify_manifest(p) for p in (args.baseline, args.previous, args.adaptive)}
    verified = _json(args.previous / "verified-v89-baseline.json")
    if verified["sourceSha256"] != SOURCE_SHA256:
        raise ValueError("Reference source mismatch.")
    _write(args.output / "verified-v89-baseline.json", verified)
    demand = demand_for(args)
    with np.load(args.previous / "common-material-masks.npz", allow_pickle=False) as data:
        for key, rebuilt_mask in (
            ("historicalShell", demand.historical.shell),
            ("historicalReinforcement", demand.historical.reinforcement),
            ("adaptiveShell", demand.adaptive.shell),
            ("adaptiveReinforcement", demand.adaptive.reinforcement),
            ("observed", demand.volume.observed_surface),
            ("permission", demand.permission),
            ("head", demand.head),
            ("cavity", demand.adaptive.hollow),
        ):
            if not np.array_equal(data[key], rebuilt_mask):
                raise ValueError(f"V8.15 common mask mismatch: {key}")
        old_reach = data["intrinsicReachability"]
        protected = data["protected"]
        inherited_cavity = data["inheritedCavityCentres"]
    rectangular, rect_planes = ascending_reachability(demand.permission, prototypes())
    mixed, mixed_planes = ascending_reachability(demand.permission, prototypes(specialized=True))
    if not np.array_equal(rectangular, old_reach):
        raise ValueError("Rectangular intrinsic result changed.")
    np.savez_compressed(
        args.output / "intrinsic-planes.npz",
        rectangular=rectangular,
        rectangularPlanes=rect_planes,
        mixed=mixed,
        mixedPlanes=mixed_planes,
    )
    base, foundation = original(args, demand)
    index, same_foundation = start(args, demand)
    if foundation.placements != same_foundation.placements or _ground_interfaces(
        base, foundation
    ) != _ground_interfaces(index, same_foundation):
        raise ValueError("Arm B foundation interface changed.")
    if verified["grid"] != [64, 64, 160] or verified["widthMm"] != 512.0:
        raise ValueError("Source scale is not the frozen V8.9 scale.")
    previous_policy = _json(args.previous / "frozen-selection.json")
    if (
        previous_policy["gate"] != GATE
        or previous_policy["exactHeadDepthThresholdPercent"] != HEAD_DEPTH_MAX
    ):
        raise ValueError("Original promotion policy changed.")
    diagnostics = args.output / "arm-b-baseline"
    diagnostics.mkdir()
    fixed = diagnose(diagnostics, demand, index, rectangular)
    remaining = (demand.adaptive.shell | demand.adaptive.reinforcement) & ~center_occupancy(index)
    if (
        int(remaining.sum()),
        int((remaining & rectangular).sum()),
        int((remaining & fixed["maps"]["optimisticallyReachable"]).sum()),
    ) != (943, 939, 0):
        raise ValueError("Arm B reachability differs from the frozen diagnosis.")
    intrinsic_cells(args, demand, index, rectangular, mixed, mixed_planes)

    report = {}
    for label, path, trial, baseplate, wanted_parts in (
        ("V8.9", args.previous / "arm-a", base, foundation, 7507),
        ("V8.15 Arm B", args.previous / "arm-b", index, same_foundation, 7534),
    ):
        full, mechanics, checks = validate_foundation(trial, baseplate, MAX_PARTS)
        saved = _json(path / "mechanical-validation.json")
        actual = {
            k: getattr(mechanics, k) for k in mechanics.__dataclass_fields__ if k != "occupancy"
        } | checks
        if len(full) != wanted_parts or any(saved[k] != v for k, v in actual.items()):
            raise ValueError(f"{label} mechanical replay mismatch.")
        occupied, positive, _, _ = physical_cell_masks(
            tuple(trial.placements.values()), demand.permission.shape
        )
        if (positive & protected).any() or not np.array_equal(
            occupied & demand.adaptive.hollow, inherited_cavity
        ):
            raise ValueError(f"{label} protected or inherited cavity mismatch.")
        material = material_for(demand, occupied)
        saved_material = _json(path / "material-accounting.json")
        if any(saved_material[k] != v for k, v in material.items()):
            raise ValueError(f"{label} mask coverage mismatch.")
        required = demand.requirements(material)
        for scope, minimum in THRESHOLDS.items():
            if (
                tuple(
                    required[scope][key]["requiredOccupiedCells"]
                    for key in ("shell", "reinforcement")
                )
                != minimum
            ):
                raise ValueError("Historical threshold changed.")
        fidelity = metrics_for(
            demand.source, demand.volume, tuple(trial.placements.values()), demand.roi
        )
        saved_fidelity = _json(path / "fidelity.json")
        for scope, values in fidelity["summary"].items():
            if any(
                not np.isclose(v, saved_fidelity["summary"][scope][k], atol=1e-7, rtol=0)
                for k, v in values.items()
            ):
                raise ValueError(f"{label} frozen fidelity mismatch.")
            for view, measurements in fidelity["candidate"][scope]["sourceToLego"].items():
                first = measurements["meanNormalAngleDegrees"]
                expected = saved_fidelity["candidate"][scope]["sourceToLego"][view][
                    "meanNormalAngleDegrees"
                ]
                if first != expected:
                    raise ValueError(f"{label} per-view normal mismatch.")
        report[label] = {
            "parts": wanted_parts,
            "subject": len(trial.placements),
            "foundation": len(baseplate.placements),
            "mechanics": {
                **actual,
                "exactFoundationEngagements": len(_ground_interfaces(trial, baseplate)),
            },
            "material": saved_material,
            "thresholds": required,
            "fidelity": saved_fidelity,
            "export": _json(path / "export-audit.json"),
        }
        check_memory()
    with np.load(args.previous / "arm-c/before/foundation.npz", allow_pickle=False) as data:
        alternate, alternate_foundation = archived(
            args.previous / "arm-c", demand, data["permission"], int(data["count"])
        )
    _, alternate_mechanics, _ = validate_foundation(alternate, alternate_foundation, MAX_PARTS)
    if not alternate_mechanics.passed:
        raise ValueError("Arm C archive failed independent mechanics.")
    report["V8.15 Arm C"] = {
        k: _json(args.previous / "arm-c" / name)
        for k, name in (
            ("result", "result.json"),
            ("fidelity", "fidelity.json"),
            ("material", "material-accounting.json"),
            ("export", "export-audit.json"),
        )
    }
    _write(
        args.output / "verified-baselines.json",
        {
            "sourceSha256": SOURCE_SHA256,
            "manifests": manifests,
            "headRoiMm": demand.roi.tolist(),
            **report,
        },
    )


def frozen_policy(args: argparse.Namespace) -> None:
    _write(
        args.output / "frozen-policy.json",
        {
            "promotion": GATE,
            "headDepthMaximumPercent": HEAD_DEPTH_MAX,
            "historicalMinimumOccupied": THRESHOLDS,
            "adaptiveTotals": [16846, 4084],
            "widthStuds": WIDTH,
            "partCap": MAX_PARTS,
            "stageSeconds": STAGES,
            "peakMemoryBytes": PEAK_MEMORY_LIMIT,
            "regionalLimits": {
                "owners": MAX_OWNERS,
                "extent": MAX_EXTENT,
                "candidates": MAX_CANDIDATES,
                "growth": MAX_EXTRA_PARTS,
                "solverSeconds": SOLVER_SECONDS,
                "solverDeterministicSeconds": SOLVER_DETERMINISTIC_SECONDS,
            },
            "graphLimits": {
                "depth": MAX_DEPTH,
                "branches": MAX_BRANCHES,
                "posesPerOmission": MAX_TRIAL_POSES,
                "routeAlternatives": MAX_ROUTES,
                "ownerExpansionPasses": MAX_OWNER_EXPANSIONS,
            },
            "ranking": (
                "first-hit adaptive recovery, then continuous depth, previously "
                "inaccessible adaptive recovery and fewer parts"
            ),
            "commonTolerance": "V8.15 local depth, colour, silhouette and normal limits",
            "principalGate": {
                "minimumFreshAdditionalInaccessibleAdaptive": MIN_FRESH_EXCESS_RECOVERY,
                "minimumFreshGroupWins": MIN_FRESH_GROUP_WINS,
                "alsoRequiresNonnegativeLocalDepthGain": True,
                "groups": MAX_PRINCIPAL_GROUPS,
                "growth": MAX_PRINCIPAL_GROWTH,
            },
        },
    )


def graph_stage(args: argparse.Namespace) -> None:
    demand = demand_for(args)
    index, _ = start(args, demand)
    with np.load(args.output / "intrinsic-planes.npz") as data:
        planes, rect = data["rectangularPlanes"], data["rectangular"]
    with np.load(args.output / "arm-b-baseline/intrinsic-versus-fixed-layout.npz") as data:
        fixed = data["optimisticallyReachable"]
    occupied = center_occupancy(index)
    missing = (demand.adaptive.shell | demand.adaptive.reinforcement) & ~occupied
    frozen_policy(args)
    head = demand.head
    graph: list[dict[str, Any]] = []
    for x, y, z in np.argwhere(missing).tolist():
        seed = (x, y, z)
        if rect[seed]:
            routes, inspected = route_witnesses(
                index, demand.permission, seed, missing, demand.features.projected, planes
            )
        else:
            routes, inspected = (), 0
        region = extract_region(index, routes)
        graph.append(
            {
                "seed": seed,
                "projected": bool(demand.features.projected[seed]),
                "shell": bool(demand.adaptive.shell[seed]),
                "head": bool(head[seed]),
                "curvature": float(
                    demand.features.measurements["normalVariation"][
                        demand.features.region_ids[seed]
                    ]
                ),
                "screenedRoutePoses": inspected,
                "hasBoundedRegion": region.problem is not None,
                "retainedAnchorWitnesses": [r.record(index) for r in routes],
                "dependencyRegion": region.records,
            }
        )
        if len(graph) % 64 == 0:
            check_memory()
    _write(args.output / "construction-dependency-graph.json", graph)

    old_seeds = [tuple(row["seed"]) for row in _json(args.previous / "frozen-regions.json")]
    old_large = ROOT / "artifacts/v8/human-bust-80-v814/frozen-regions.json"
    old_seeds.extend(tuple(int(i * 0.8) for i in row["seed"]) for row in _json(old_large))
    selected: list[dict[str, Any]] = []
    by_strength = sorted(
        graph,
        key=lambda row: (
            not row["hasBoundedRegion"],
            not row["projected"],
            -len(row["dependencyRegion"].get("unionPossibleDemand", [])),
            -row["curvature"],
            row["seed"],
        ),
    )
    strata: tuple[tuple[str, Callable[[dict[str, Any]], bool]], ...] = (
        ("exposed-adaptive-shell", lambda r: r["shell"] and r["projected"]),
        ("head-reinforcement", lambda r: r["head"] and not r["shell"]),
        ("shared-support", lambda r: bool(r["dependencyRegion"].get("sharedCandidateStock"))),
        (
            "narrow-feature",
            lambda r: (
                r["shell"]
                and r["curvature"] >= 0.1
                and len(r["dependencyRegion"].get("unionPossibleDemand", ())) <= 4
            ),
        ),
        ("fragmented-stock", lambda r: len(r["dependencyRegion"].get("owners", [])) >= 6),
        (
            "previously-inaccessible",
            lambda r: not r["projected"] and len(r["retainedAnchorWitnesses"]) >= 2,
        ),
    )
    for name, predicate in strata:
        chosen = 0
        for row in by_strength:
            sx, sy, sz = row["seed"]
            seed = (sx, sy, sz)
            if not rect[seed] or not predicate(row):
                continue
            if any(np.all(np.abs(np.asarray(seed) - old) < (4, 4, 5)) for old in old_seeds):
                continue
            if any(
                np.all(np.abs(np.asarray(seed) - other["seed"]) < MAX_EXTENT) for other in selected
            ):
                continue
            selected.append(
                {"seed": seed, "stratum": name, "cohort": "development" if chosen == 0 else "fresh"}
            )
            chosen += 1
            if chosen == MAX_COHORT_PER_STRATUM:
                break
    for row in graph:
        sx, sy, sz = row["seed"]
        seed = (sx, sy, sz)
        if not rect[seed]:
            selected.append(
                {"seed": seed, "stratum": "intrinsic-no-route", "cohort": "known-diagnostic"}
            )
    for control_seed in np.argwhere(fixed & demand.historical.shell & ~occupied).tolist()[:2]:
        selected.append(
            {
                "seed": control_seed,
                "stratum": "reachable-historical-control",
                "cohort": "known-diagnostic",
            }
        )
    _write(args.output / "frozen-regions.json", selected)
    _write(
        args.output / "dependency-summary.json",
        {
            "screenedAdaptiveOmissions": len(graph),
            "cellsWithWitness": sum(bool(row["retainedAnchorWitnesses"]) for row in graph),
            "cellsWithOwnerRegion": sum(row["hasBoundedRegion"] for row in graph),
            "totalScreenedRoutePoses": sum(row["screenedRoutePoses"] for row in graph),
            "priorSourcesExcludedFromFresh": len(old_seeds),
            "cohorts": dict(Counter(row["cohort"] for row in selected)),
        },
    )


def trial_region(
    index: AssemblyIndex,
    foundation: Foundation,
    demand: SameScaleDemand,
    seed: Cell,
    method: str,
    dependency: bool,
    r2: bool,
    planes: np.ndarray,
    part_cap: int,
    *,
    review_scope: Section | None = None,
) -> tuple[AssemblyIndex, dict[str, Any]]:
    from app.conversion.v814_retiling import Restructuring

    started = monotonic()
    original = center_occupancy(index)
    required = demand.adaptive.shell | demand.adaptive.reinforcement
    mandatory = (
        required
        | demand.historical.shell
        | demand.volume.observed_surface
        | demand.features.projected
        | ~demand.permission
    )
    classes = demand.classes(original)
    region = None
    dependency_record = {}
    if dependency:
        routes, screened = route_witnesses(
            index, demand.permission, seed, required & ~original, demand.features.projected, planes
        )
        extracted = extract_region(index, routes)
        dependency_record = {"routePosesScreened": screened, **extracted.records}
        if extracted.problem is None:
            return index, {
                "method": method,
                "status": "no bounded owner region",
                "dependencies": dependency_record,
                "trialSeconds": monotonic() - started,
            }
        region = extracted.problem
    try:
        scope, _ = (
            neighborhood(index, seed, remove=True)
            if region is None
            else (region.bounds, region.owners)
        )
    except ValueError:
        scope, _ = neighborhood(index, seed, remove=False)
    report: dict[str, Any] = {}
    review = patch_reviewer(
        demand, index, seed, report, detailed=True, region=review_scope or scope
    )
    rule = (
        Restructuring(mandatory, demand.historical.reinforcement, demand.head, review)
        if r2
        else None
    )
    trial = trial_index(index)
    result = regional_search(
        trial,
        seed,
        classes,
        demand.features.projected,
        part_cap,
        "cp-sat",
        restructuring=rule,
        region=region,
    )
    proposed_parts = result.get("added", [])
    raw_depth_gain = 0.0
    if result["status"] == "accepted":
        removed = set(index.placements) - trial.placements.keys()
        added = tuple(p for i, p in trial.placements.items() if i not in index.placements)
        reason = None if r2 else review(removed, added)
        if report:
            raw_depth_gain = sum(
                data["combinedLossSum"] - report["after"]["views"][view]["combinedLossSum"]
                for view, data in report["before"]["views"].items()
            )
        if reason or raw_depth_gain < -1e-7:
            result["status"] = reason or "local continuous depth regression"
            result["mechanicallyValidIncumbentRejectedByAppearance"] = True
            trial = index
        else:
            _, mechanical, _ = validate_foundation(trial, foundation, MAX_PARTS)
            if not mechanical.passed or _ground_interfaces(trial, foundation) != _ground_interfaces(
                index, foundation
            ):
                raise ValueError(
                    "Trial changed exact ground engagement or failed whole-assembly checks."
                )
    else:
        trial = index
    actual = center_occupancy(trial)
    gained = actual & ~original
    if (original & mandatory & ~actual).any():
        raise ValueError("Accepted transaction lost mandatory material.")
    return trial, {
        **result,
        "method": method,
        "dependencies": dependency_record,
        "candidateAppearance": report,
        "candidateDepthGainMmRays": raw_depth_gain,
        "proposedAdded": proposed_parts,
        "added": proposed_parts if trial is not index else [],
        "wholeAssemblyValidated": trial is not index,
        "netParts": len(trial.placements) - len(index.placements),
        "coverageDelta": coverage_delta(demand, original, actual),
        "firstHitAdaptive": int((gained & demand.adaptive.shell & demand.features.projected).sum()),
        "adaptiveCentres": np.argwhere(gained & required).tolist(),
        "trialSeconds": monotonic() - started,
    }


def regional_comparison(args: argparse.Namespace) -> None:
    demand = demand_for(args)
    index, foundation = start(args, demand)
    with np.load(args.output / "intrinsic-planes.npz") as data:
        planes, intrinsic = data["rectangularPlanes"], data["rectangular"]
    with np.load(args.output / "arm-b-baseline/intrinsic-versus-fixed-layout.npz") as data:
        unavailable = ~data["optimisticallyReachable"] & intrinsic
    frozen = _json(args.output / "frozen-regions.json")
    owner_bounds = {
        tuple(row["seed"]): row["dependencyRegion"].get("bounds")
        for row in _json(args.output / "construction-dependency-graph.json")
    }
    rows = []
    for sample in frozen:
        seed = tuple(sample["seed"])
        try:
            scope, _ = neighborhood(index, seed, remove=True)
        except ValueError:
            scope, _ = neighborhood(index, seed, remove=False)
        extracted_bounds = owner_bounds.get(seed)
        if extracted_bounds:
            a, b, c = (
                slice(min(s.start, lo), max(s.stop, hi))
                for s, (lo, hi) in zip(scope, extracted_bounds, strict=True)
            )
            scope = (a, b, c)
        for mode, dependency, r2 in MODES:
            _, result = trial_region(
                index,
                foundation,
                demand,
                seed,
                mode,
                dependency,
                r2,
                planes,
                len(index.placements) + MAX_EXTRA_PARTS,
                review_scope=scope,
            )
            unseen = sum(unavailable[tuple(cell)] for cell in result.get("adaptiveCentres", []))
            rows.append({**sample, **result, "previouslyInaccessibleAdaptive": int(unseen)})
        _write(args.output / "regional-comparison.json", rows)
        check_memory()
    totals: dict[str, dict[str, Any]] = {}
    for cohort in ("development", "fresh", "known-diagnostic"):
        totals[cohort] = {}
        for mode, _, _ in MODES:
            trials = [row for row in rows if row["cohort"] == cohort and row["method"] == mode]
            totals[cohort][mode] = {
                "trials": len(trials),
                "validated": sum(row.get("wholeAssemblyValidated", False) for row in trials),
                "netParts": sum(row.get("netParts", 0) for row in trials),
                "verifiedSavings": -sum(min(0, row.get("netParts", 0)) for row in trials),
                "firstHitAdaptive": sum(row.get("firstHitAdaptive", 0) for row in trials),
                "inaccessibleAdaptive": sum(
                    row["previouslyInaccessibleAdaptive"] for row in trials
                ),
                "depthGainMmRays": sum(
                    row.get("candidateDepthGainMmRays", 0)
                    for row in trials
                    if row.get("wholeAssemblyValidated")
                ),
                "coverage": {
                    key: sum(row.get("coverageDelta", {}).get(key, 0) for row in trials)
                    for key in (
                        "adaptiveShell",
                        "adaptiveReinforcement",
                        "historicalShell",
                        "historicalReinforcement",
                        "uniqueRequiredCells",
                    )
                },
                "solver": dict(Counter(row.get("solverStatus", "no model") for row in trials)),
                "seconds": sum(row["trialSeconds"] for row in trials),
            }
    development = totals["development"]
    selected = max(
        ("dependency-R1", "dependency-R2"),
        key=lambda mode: (
            development[mode]["firstHitAdaptive"],
            development[mode]["depthGainMmRays"],
            development[mode]["inaccessibleAdaptive"],
            -development[mode]["netParts"],
        ),
    )
    test = totals["fresh"]
    spatial = max(("spatial-R1", "spatial-R2"), key=lambda m: test[m]["inaccessibleAdaptive"])
    excess = test[selected]["inaccessibleAdaptive"] - test[spatial]["inaccessibleAdaptive"]
    wins = 0
    for sample in frozen:
        if sample["cohort"] != "fresh":
            continue
        matching = {
            row["method"]: row
            for row in rows
            if row["seed"] == sample["seed"] or tuple(row["seed"]) == tuple(sample["seed"])
        }
        wins += int(
            matching[selected]["previouslyInaccessibleAdaptive"]
            > max(
                matching[key]["previouslyInaccessibleAdaptive"]
                for key in ("spatial-R1", "spatial-R2")
            )
        )
    _write(
        args.output / "regional-decision.json",
        {
            "chosenOnDevelopment": selected,
            "strongestSpatialByFreshRecovery": spatial,
            "freshAdditionalInaccessibleAdaptive": excess,
            "freshGroupWins": wins,
            "runPrincipal": excess >= MIN_FRESH_EXCESS_RECOVERY
            and wins >= MIN_FRESH_GROUP_WINS
            and test[selected]["depthGainMmRays"] >= 0,
            "totals": totals,
        },
    )


def principal(args: argparse.Namespace) -> None:
    decision = _json(args.output / "regional-decision.json")
    if not decision["runPrincipal"]:
        _write(
            args.output / "principal-decision.json",
            {
                "status": "stopped at frozen fresh-region threshold",
                "selected": "V8.9",
                "bestEvaluatedPrincipal": "V8.15 Arm B",
                "newlyReachableAdaptive": 0,
            },
        )
        return
    demand = demand_for(args)
    index, foundation = start(args, demand)
    original_index, original_foundation = original(args, demand)
    start_engagements = _ground_interfaces(index, foundation)
    original_ground = tuple(p for p in index.placements.values() if p.position.z == 0)
    before = center_occupancy(index)
    _, inherited, _, _ = physical_cell_masks(
        tuple(original_index.placements.values()), demand.permission.shape
    )
    with np.load(args.output / "intrinsic-planes.npz") as data:
        planes, intrinsic = data["rectangularPlanes"], data["rectangular"]
    with np.load(args.output / "arm-b-baseline/intrinsic-versus-fixed-layout.npz") as data:
        fixed_before = data["optimisticallyReachable"]
    graph = _json(args.output / "construction-dependency-graph.json")
    accepted = []
    attempts: list[dict[str, Any]] = []
    cap = min(MAX_PARTS - len(foundation.placements), len(index.placements) + MAX_PRINCIPAL_GROWTH)
    pending = [row for row in graph if row["hasBoundedRegion"]]
    for _ in range(MAX_PRINCIPAL_GROUPS):
        current = center_occupancy(index)
        pending = [row for row in pending if not current[tuple(row["seed"])]]
        if not pending:
            break
        row = min(
            pending,
            key=lambda r: (
                not r["projected"],
                not r["head"],
                -sum(not current[tuple(c)] for c in r["dependencyRegion"]["unionPossibleDemand"]),
                -r["curvature"],
                r["seed"],
            ),
        )
        pending.remove(row)
        seed = tuple(row["seed"])
        # Try exact preservation first when the selected policy supports it.
        # A failed exact solve may make demand redistribution worth its second model.
        candidate, result = trial_region(
            index,
            foundation,
            demand,
            seed,
            "dependency-R1",
            True,
            False,
            planes,
            min(cap, len(index.placements) + MAX_EXTRA_PARTS),
        )
        if candidate is index and decision["chosenOnDevelopment"] == "dependency-R2":
            candidate, fallback = trial_region(
                index,
                foundation,
                demand,
                seed,
                "dependency-R2",
                True,
                True,
                planes,
                min(cap, len(index.placements) + MAX_EXTRA_PARTS),
            )
            result = {**fallback, "exactAttempt": result}
        attempts.append({**result, "seed": seed})
        if candidate is not index:
            validate_material(demand, candidate, inherited & ~demand.permission)
            if (
                _ground_interfaces(candidate, foundation) != start_engagements
                or tuple(p for p in candidate.placements.values() if p.position.z == 0)
                != original_ground
                or foundation.placements != original_foundation.placements
            ):
                raise ValueError("Live reconstruction changed the permanent foundation boundary.")
            index = candidate
            accepted.append({**result, "seed": seed})
            # Atomic pose checkpoint after every validated transaction. Subsequent
            # searches rebuild current missing priorities and use current owner IDs.
            _write(
                args.output / f"live-checkpoint-{len(accepted):02d}.json",
                {
                    "accepted": len(accepted),
                    "subject": [placement_record(p) for p in index.placements.values()],
                    "foundation": [placement_record(p) for p in foundation.placements],
                },
            )
        _write(args.output / "principal-transactions.json", attempts)
        check_memory()
    if not accepted:
        _write(
            args.output / "principal-decision.json",
            {
                "status": "no validated transaction on live checkpoint",
                "selected": "V8.9",
                "bestEvaluatedPrincipal": "V8.15 Arm B",
                "attempts": len(attempts),
            },
        )
        return
    path = args.output / "dependency-reconstruction"
    path.mkdir()
    result = evaluate(
        args,
        path,
        demand,
        index,
        foundation,
        len(attempts),
        unchanged_foundation=True,
        inherited_cavity=before & demand.adaptive.hollow,
        version="geometry-first-v8.16",
    )
    maps = diagnose(path, demand, index, intrinsic)["maps"]
    after = center_occupancy(index)
    missing = (demand.adaptive.shell | demand.adaptive.reinforcement) & ~after
    compare = {}
    for label, directory in (("V8.15 Arm B", args.previous / "arm-b"), (path.name, path)):
        compare[label] = checkpoint_rank(
            {
                "result": _json(directory / "result.json"),
                "material": _json(directory / "material-accounting.json"),
                "fidelity": _json(directory / "fidelity.json"),
                "historicalRequirements": _json(directory / "global-allocation.json")[
                    "historicalRequirements"
                ],
            }
        )
    _write(
        args.output / "principal-decision.json",
        {
            "status": "validated diagnostic checkpoint",
            "selected": "V8.9",
            "bestEvaluatedPrincipal": min(compare, key=compare.__getitem__),
            "diagnosticRanks": compare,
            "result": result,
            "coverageDelta": coverage_delta(demand, before, after),
            "netParts": result["parts"] - 7534,
            "accepted": len(accepted),
            "newlyReachableAdaptive": int(
                (missing & maps["optimisticallyReachable"] & ~fixed_before).sum()
            ),
        },
    )


def audit_policy(args: argparse.Namespace) -> None:
    demand = demand_for(args)
    index, _ = start(args, demand)
    occupied = center_occupancy(index)
    masks = {
        "adaptiveShell": demand.adaptive.shell,
        "adaptiveReinforcement": demand.adaptive.reinforcement,
        "historicalShell": demand.historical.shell,
        "historicalReinforcement": demand.historical.reinforcement,
    }
    audit: dict[str, dict[str, dict[str, int]]] = {}
    head = demand.head
    for scope, roi in (("full", np.ones_like(occupied)), ("head", head)):
        audit[scope] = {}
        for name, mask in masks.items():
            scoped = mask & roi
            audit[scope][name] = {
                "total": int(scoped.sum()),
                "firstHitProjected": int((scoped & demand.features.projected).sum()),
                "observedInSourceTarget": int((scoped & demand.volume.observed_surface).sum()),
                "missing": int((scoped & ~occupied).sum()),
                "missingFirstHit": int((scoped & demand.features.projected & ~occupied).sum()),
            }
    strict, optimistic_with_fixed_anchors = {}, {}
    retained = tuple(index.placements.values())
    anchored, _ = ascending_reachability(
        demand.permission, prototypes(specialized=True), retained=retained
    )
    with np.load(args.output / "intrinsic-planes.npz") as data:
        mixed = data["mixed"]
    for seed in np.argwhere(demand.adaptive.shell & ~mixed).tolist():
        key = ", ".join(map(str, seed))
        strict[key] = False
        optimistic_with_fixed_anchors[key] = bool(anchored[tuple(seed)])
    _write(
        args.output / "promotion-policy-audit.json",
        {
            "policyUnchanged": True,
            "checkpoint": "V8.15 Arm B",
            "coverageAndProjection": audit,
            "noRouteWithReviewedStrictEmptyVolume": strict,
            "reachabilityWithAllExistingStudsAvailable": optimistic_with_fixed_anchors,
            "interpretation": {
                "visualGeometry": (
                    "Orthographic occupancy measures exposure. Frozen depth, silhouette, "
                    "normals and perceptual colour measure distinct appearance effects."
                ),
                "selectedReinforcement": (
                    "Backing counts track the chosen mask. Load capacity and nominal "
                    "connectivity require independent measurements."
                ),
                "nominalMechanics": "Reviewed clearance, stud planes and foundation grounding.",
                "physicalAdequacy": (
                    "Physical pull, bending, tipping and construction-sequence tests across shapes."
                ),
            },
            "futurePolicyEvidence": [
                "blind multi-model study with held-out geometry and fixed source-relative cameras",
                "foundation/load-path failure cases and independently reviewed physical tolerances",
                "physical samples tested for tipping, clutch and assembly order",
                "prospective thresholds and preserved results under both policies",
            ],
        },
    )


def recorded_stock(row: dict[str, Any]) -> BrickPlacement:
    template = next(
        part
        for part in prototypes()
        if part.brick_type.part_id == row["partId"] and part.orientation_degrees == row["rotation"]
    )
    return apply_colour(
        replace(template, position=GridPosition(*row["position"])),
        REFINEMENT_COLORS_BY_KEY[row["colour"]],
    )


def audit_regional_reachability(
    args: argparse.Namespace,
    demand: SameScaleDemand,
    index: AssemblyIndex,
    rows: list[dict[str, Any]],
) -> None:
    required = demand.adaptive.shell | demand.adaptive.reinforcement
    owners = {part: owner for owner, part in index.placements.items()}
    _, old_positive, _, _ = physical_cell_masks(
        tuple(index.placements.values()), demand.permission.shape
    )
    reports = []
    results_by_pose: dict[tuple[frozenset[int], tuple[BrickPlacement, ...]], dict[str, Any]] = {}
    for row in rows:
        if not row.get("wholeAssemblyValidated"):
            continue
        removed = frozenset(owners[recorded_stock(part)] for part in row["removed"])
        added = tuple(recorded_stock(part) for part in row["added"])
        key = (removed, added)
        if key not in results_by_pose:
            trial = trial_index(index)
            rejection = trial.replace(set(removed), added, len(index.placements) + MAX_EXTRA_PARTS)
            if rejection is not None:
                raise ValueError(f"Saved validated transaction failed exact replay: {rejection}")
            validate_material(demand, trial, old_positive & ~demand.permission)
            _, maps = attachment(trial, demand)
            reachable = required & ~center_occupancy(trial) & maps["optimisticallyReachable"]
            # The independently verified Arm B baseline has zero such routes.
            results_by_pose[key] = {
                "newlyReachableStillMissingAdaptive": np.argwhere(reachable).tolist(),
                "newlyReachableShell": int((reachable & demand.adaptive.shell).sum()),
                "newlyReachableReinforcement": int(
                    (reachable & demand.adaptive.reinforcement).sum()
                ),
                "strictPositiveVolumeReplay": "passed",
            }
        reports.append({"seed": row["seed"], "method": row["method"], **results_by_pose[key]})
        check_memory()
    _write(args.output / "regional-reachability.json", reports)


def visual_stage(args: argparse.Namespace) -> None:
    from scripts.v815_visuals import render

    audit_policy(args)
    rows = _json(args.output / "regional-comparison.json")
    demand = demand_for(args)
    index, _ = start(args, demand)
    audit_regional_reachability(args, demand, index, rows)
    successful = [
        r for r in rows if r["method"].startswith("dependency") and r.get("wholeAssemblyValidated")
    ]
    best = max(
        successful,
        key=lambda row: (
            row["firstHitAdaptive"],
            row["candidateDepthGainMmRays"],
            row["previouslyInaccessibleAdaptive"],
        ),
        default=None,
    )
    paths = [
        ("Continuous source", None),
        ("V8.9 selected reference", args.baseline),
        ("V8.15 Arm B / incomplete", args.previous / "arm-b"),
    ]
    principal_path = args.output / "dependency-reconstruction"
    if (principal_path / "result.json").exists():
        paths.append(("V8.16 dependency reconstruction", principal_path))
    chosen_seed = best["seed"] if best is not None else [27, 23, 158]
    render(
        args, {"bestExisting": None, "bestFresh": None}, assembly_rows=paths, crop_seed=chosen_seed
    )
    regional_visuals(args, index, best)


def regional_visuals(
    args: argparse.Namespace, index: AssemblyIndex, best: dict[str, Any] | None
) -> None:
    from PIL import Image, ImageDraw

    from app.conversion.v8_visuals import VISUAL_VIEWS, camera_for, frame_lighting, rasterize, shade
    from app.conversion.v85_inspection import placement_colours
    from scripts.v89_principal import _authentic_visual
    from scripts.v815_visuals import LABEL_HEIGHT, PIXELS, patch_box

    graph = _json(args.output / "construction-dependency-graph.json")
    if best is None:
        row = max(
            (r for r in graph if r["hasBoundedRegion"]),
            key=lambda r: (
                r["projected"],
                len(r["dependencyRegion"].get("unionPossibleDemand", [])),
            ),
        )
        group = row["dependencyRegion"]
    else:
        group = best["dependencies"]
        row = best
    cells = group.get("unionPossibleDemand", [])
    owners = group.get("owners", {})
    routes = group.get("routes", [])
    points = [
        row["seed"],
        *cells,
        *(owner["pose"]["position"] for owner in owners.values()),
        *(p["position"] for route in routes for p in (route["anchorPose"], *route["poses"])),
    ]
    low_points = np.min(points, axis=0)
    high_points = np.max(points, axis=0)
    centre = (high_points + low_points) / 2
    scale = min(28.0, 286.0 / max(1, (high_points - low_points).max()))
    canvas = Image.new("RGB", (760, 420), "white")
    ink = ImageDraw.Draw(canvas)
    ink.text((13, 10), "Dependency witness for selected group (planning geometry)", fill="black")
    for column, axis in enumerate((0, 1)):

        def xy(cell: list[int], column: int = column, axis: int = axis) -> tuple[float, float]:
            return column * 380 + 190 + (cell[axis] - centre[axis]) * scale, 225 - (
                cell[2] - centre[2]
            ) * scale

        ink.text((13 + 380 * column, 32), ("X/Z elevation", "Y/Z elevation")[column], fill="black")
        for owner in owners.values():
            x, y = xy(owner["pose"]["position"])
            ink.rectangle((x - 9, y - 9, x + 9, y + 9), fill="#a4563e")
        for route in routes:
            polyline = [
                xy(route["anchorPose"]["position"]),
                *(xy(p["position"]) for p in route["poses"]),
            ]
            ink.line(polyline, fill="#24717d", width=3)
            for x, y in polyline:
                ink.ellipse((x - 4, y - 4, x + 4, y + 4), fill="#24717d")
        for cell in cells:
            x, y = xy(cell)
            ink.ellipse((x - 5, y - 5, x + 5, y + 5), outline="#24155c", width=2)
    ink.text(
        (13, 394),
        "Rust: owner origins   Teal: supported route   Purple: potential demand",
        fill="black",
    )
    canvas.save(args.output / "dependency-group.png")
    if best is None:
        _write(
            args.output / "visual-example.json",
            {
                "status": "no validated dependency-driven regional transaction",
                "shownWitnessSeed": row["seed"],
            },
        )
        return

    removed = {recorded_stock(pose) for pose in best["removed"]}
    if not removed <= set(index.placements.values()):
        raise ValueError("Local example does not replay against archived Arm B owners.")
    crop = patch_box(best["seed"])
    low, high = crop / CELL_MM
    before = tuple(
        p
        for p in index.placements.values()
        if all(s.start < b and a < s.stop for s, a, b in zip(envelope(p), low, high, strict=True))
    )
    after = (*[p for p in before if p not in removed], *(recorded_stock(p) for p in best["added"]))
    row_height = PIXELS + LABEL_HEIGHT
    tile = Image.new("RGB", (2 * PIXELS, 2 * row_height), "white")
    draw = ImageDraw.Draw(tile)
    for col, (label, parts) in enumerate(
        (("V8.15 Arm B", before), (best["method"] + " / validated regional trial", after))
    ):
        surface, _ = _authentic_visual(
            parts,
            args.ldraw,
            None,
            colour_ids=[REFINEMENT_COLORS_BY_KEY[p.color].color_id for p in parts],
        )
        for row_index, view in enumerate(("rear", "perspective")):
            camera = camera_for(
                crop, VISUAL_VIEWS[view], PIXELS, clip=True, perspective=view == "perspective"
            )
            frame = rasterize(surface.triangles, camera)
            image = shade(
                frame,
                frame_lighting(surface.triangles, frame, camera),
                placement_colours(parts)[surface.part_indices],
            )
            y = row_index * row_height
            draw.text((col * PIXELS + 6, y + 5), f"{label} / {view}", fill="black")
            tile.paste(image, (col * PIXELS, y + LABEL_HEIGHT))
    tile.save(args.output / "dependency-before-and-after.png")
    _write(args.output / "visual-example.json", best)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--reuse-verified-preflight", action="store_true")
    parser.add_argument("--stage", choices=STAGES, help=argparse.SUPPRESS)
    args = parser.parse_args()
    args.source = args.source.resolve()
    args.output = args.output.resolve()
    archives = ROOT / "artifacts/v8"
    args.baseline = archives / "human-bust-64-v89"
    args.history = archives / "human-bust-64-v87"
    args.adaptive = archives / "human-bust-64-v812"
    args.previous = archives / "human-bust-64-v815"
    args.ldraw = ROOT / "part_geometry/ldraw_source"
    args.width = WIDTH
    for path in (
        args.baseline,
        args.history,
        args.adaptive,
        args.previous,
        args.ldraw,
        args.source,
    ):
        if args.output == path or path in args.output.parents or args.output in path.parents:
            parser.error("Output must be separate from frozen inputs.")
    state_path = args.output / "run-state.json"
    operations = {
        "reference": reference,
        "graph": graph_stage,
        "regions": regional_comparison,
        "principal": principal,
        "visuals": visual_stage,
    }
    if args.stage:
        if _json(state_path)["stages"].get(args.stage, {}).get("status") != "running":
            parser.error("The supervisor must authorize each stage.")
        started = monotonic()
        try:
            operations[args.stage](args)
            check_memory()
        finally:
            _write(
                args.output / f"{args.stage}-resources.json",
                {
                    "seconds": monotonic() - started,
                    "peakWorkingSetBytes": _working_set(),
                },
            )
        return 0

    args.output.mkdir(parents=True, exist_ok=True)
    state: dict[str, Any] = {"status": "running", "selected": "V8.9", "stages": {}}
    if args.reuse_verified_preflight:
        if state_path.exists() or digest(args.source) != SOURCE_SHA256:
            parser.error("Reuse requires the frozen source and no previous supervisor run.")
        markers = {
            "reference": "verified-baselines.json",
            "graph": "dependency-summary.json",
            "regions": "regional-decision.json",
        }
        for name, marker in markers.items():
            if (
                not (args.output / marker).is_file()
                or not (args.output / f"{name}-resources.json").is_file()
            ):
                break
            state["stages"][name] = {
                "status": "passed",
                "reused": True,
                **_json(args.output / f"{name}-resources.json"),
            }
        if state["stages"].get("reference") is None:
            parser.error("Verified replay output is missing.")
    elif any(args.output.iterdir()):
        parser.error("Use a new empty output path to preserve previous experiments.")
    for stage, limit in STAGES.items():
        if stage in state["stages"]:
            continue
        start_time = monotonic()
        state["stages"][stage] = {"status": "running"}
        _write(state_path, state)
        with (args.output / f"{stage}.log").open("x", encoding="utf-8") as log:
            try:
                child = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "scripts.run_geometry_first_v816",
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
                status = "passed" if child.returncode == 0 else f"failed ({child.returncode})"
            except subprocess.TimeoutExpired:
                status = "stage deadline reached"
        state["stages"][stage] = {"status": status, "seconds": monotonic() - start_time}
        _write(state_path, state)
        if status != "passed":
            break
    state["status"] = (
        "finished"
        if len(state["stages"]) == len(STAGES)
        and all(stage["status"] == "passed" for stage in state["stages"].values())
        else "partial"
    )
    state["seconds"] = sum(stage.get("seconds", 0) for stage in state["stages"].values())
    _write(state_path, state)
    manifest = args.output / "artifact-manifest.json"
    _write(
        manifest,
        {
            path.relative_to(args.output).as_posix(): {
                "bytes": path.stat().st_size,
                "sha256": digest(path),
            }
            for path in sorted(args.output.rglob("*"))
            if path.is_file() and path != manifest and path.suffix != ".tmp"
        },
    )
    return 0 if state["status"] == "finished" else 1


if __name__ == "__main__":
    raise SystemExit(main())
