"""Frozen source preparation and controlled V8.18 reconstruction experiments."""

import argparse
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from time import monotonic
from typing import Any

import numpy as np

from app.conversion.core import Axis, BrickPlacement, GridPosition
from app.conversion.geometry_first_v8 import CELL_MM, classify_volume, prepare_source
from app.conversion.packing_v8 import MAX_PARTS, pack_volume
from app.conversion.v83_mechanics import AssemblyIndex, eligible_parts, inside_protection
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY
from app.conversion.v83_surface import MISSING_RAY_COST_MM, apply_colour, capture
from app.conversion.v85_foundation import Foundation, build_foundation, validate_foundation
from app.conversion.v86_run import _colour
from app.conversion.v86_shell import DEFAULT_SHELL_MM, plan_shell
from app.conversion.v88_migration import SOURCE_SHA256
from app.conversion.v88_pose import adapt_legacy
from app.conversion.v89_measurements import measure_physical, physical_cell_masks
from app.conversion.v812_planning import adaptive_shell, measure_features
from app.conversion.v813_coverage import Cell, center_occupancy, placement_record
from app.conversion.v814_retiling import Restructuring, SearchBudget, regional_search
from app.conversion.v815_support import ascending_reachability
from app.conversion.v816_dependencies import (
    RouteLimits,
    Witness,
    extract_region,
    prototypes,
    route_witnesses,
)
from scripts.run_geometry_first_v88 import _json, _write
from scripts.run_geometry_first_v810 import ROOT, digest
from scripts.run_geometry_first_v812 import (
    GRID_LIMIT,
    PACKING_LIMIT,
    SAMPLING_LIMIT,
    check_memory,
    selection_failures,
)
from scripts.run_geometry_first_v813 import metrics_for
from scripts.run_geometry_first_v814 import coverage_delta, trial_index
from scripts.run_geometry_first_v815 import (
    SameScaleDemand,
    demand_for,
    material_for,
    patch_reviewer,
    validate_material,
)
from scripts.run_geometry_first_v816 import (
    HEAD_DEPTH_MAX,
    THRESHOLDS,
    recorded_stock,
    start,
    trial_region,
)
from scripts.v89_principal import _ground_interfaces
from scripts.v817_evidence import export_assessed
from scripts.v817_regional import authored_comparison

ARCHIVES = ROOT / "artifacts/v8"
CORPUS = ROOT / "artifacts/m7b-corpus"
TRANSFER_WIDTH = 32
TRANSFER_CAP = 10_000
SITE_COUNTS = {"bust": (4, 5), "duck": (3, 3), "mansion": (3, 3), "cylinder": (3, 3)}
MIN_SITE_SEPARATION = (9, 9, 13)
PREVIOUS_SITE_EXCLUSION = (4, 4, 6)
SURFACE_PRIORITY_LEVELS = 24
MAX_ARCHIVED_TRANSACTIONS_PER_SOURCE = 1
DEPTH_GAIN_EPS_MM_RAYS = 1e-7
MAX_VIEW_DEPTH_REGRESSION = 0.02
MAX_SILHOUETTE_LOSS = 0.005
MAX_NORMAL_REGRESSION_DEGREES = 1.0
MAX_COLOUR_REGRESSION_CIEDE2000 = 0.25


@dataclass(frozen=True, slots=True)
class Tier:
    budget: SearchBudget
    route: RouteLimits
    shortlist: int
    seed_count: int
    owner_expansions: int


TIERS = {
    "B-small": Tier(SearchBudget(), RouteLimits(), 650, 1, 2),
    "B-medium": Tier(
        SearchBudget((13, 13, 16), 36, 6, 1.1, 0.16),
        RouteLimits(5, 7, 420, 4, 36),
        900,
        2,
        3,
    ),
    "B-large": Tier(
        SearchBudget((16, 16, 20), 48, 6, 1.8, 0.24),
        RouteLimits(6, 9, 600, 5, 48),
        1200,
        3,
        4,
    ),
}


def source_specs(args: argparse.Namespace) -> dict[str, dict[str, Any]]:
    previous = _json(CORPUS / "manifest.json")["cases"]
    cylinder = _json(ARCHIVES / "cylinder-32/source-metadata.json")
    models = {
        row["id"]: {**row, "widthStuds": TRANSFER_WIDTH, "combinedCap": TRANSFER_CAP}
        for row in previous
        if row["id"] in {"duck", "mansion"}
    }
    models["cylinder"] = {
        "sha256": cylinder["sourceSha256"],
        "path": "synthetic-cylinder.glb",
        "provenance": "Archived offline V8 analytical cylinder",
        "characteristics": ["convex faceted curvature", "flat circular ends"],
        "upAxis": "z",
        "widthStuds": TRANSFER_WIDTH,
        "combinedCap": TRANSFER_CAP,
    }
    for key, width in (("bust", 64), ("resolution-64", 64), ("resolution-72", 72)):
        models[key] = {
            "sha256": SOURCE_SHA256,
            "widthStuds": width,
            "combinedCap": MAX_PARTS,
            "upAxis": "y",
            "provenance": "Original frozen private bust GLB",
        }
    for key, row in models.items():
        if digest(source_path(args, key, row)) != row["sha256"]:
            raise ValueError(f"Frozen source digest differs for {key}.")
    return models


def source_path(args: argparse.Namespace, key: str, spec: dict[str, Any]) -> Path:
    if key == "bust" or key.startswith("resolution-"):
        return Path(args.source)
    parent = ARCHIVES if key == "cylinder" else CORPUS
    return parent / Path(spec["path"])


def demand_for_case(args: argparse.Namespace, key: str, spec: dict[str, Any]) -> SameScaleDemand:
    if key == "bust":
        return demand_for(args)
    path = source_path(args, key, spec)
    if digest(path) != spec["sha256"]:
        raise ValueError(f"Source changed after protocol freeze: {key}")
    source = prepare_source(
        path.read_bytes(),
        up_axis=Axis(spec["upAxis"]),
        width_studs=spec["widthStuds"],
        max_grid_cells=GRID_LIMIT,
        source_color=True,
    )
    volume = classify_volume(source, SAMPLING_LIMIT)
    features = measure_features(source, volume)
    adaptive, permission, _ = adaptive_shell(volume, features)
    historical = plan_shell(volume, DEFAULT_SHELL_MM)
    old = _json(args.output / "verified-v89-baseline.json")
    roi = (
        np.asarray(old["headRoiMm"]) * (spec["widthStuds"] / 64)
        if key.startswith("resolution-")
        else grid_bounds(permission)
    )
    return SameScaleDemand(source, volume, features, adaptive, historical, permission, roi, old)


def grid_bounds(mask: np.ndarray) -> np.ndarray:
    return np.asarray(((0, 0, 0), np.asarray(mask.shape) * CELL_MM))


def locked_pack(
    demand: SameScaleDemand, cap: int
) -> tuple[AssemblyIndex, Foundation, dict[str, Any]]:
    target = demand.adaptive.shell | demand.adaptive.reinforcement
    reinforcement = demand.adaptive.reinforcement | demand.historical.reinforcement
    # The full pack is a planning pass to establish its true ground layout.
    # Only the part-cap-constrained replay can become an experimental snapshot.
    packed = pack_volume(
        target,
        permission=demand.permission,
        max_parts=cap,
        max_operations=PACKING_LIMIT,
        volume_first=True,
        future_reinforcement=reinforcement,
    )
    ground = AssemblyIndex.build(
        tuple(p for p in packed.placements if p.position.z == 0), demand.permission, expanded=True
    )
    footprint = int(np.prod(demand.permission.shape[:2])) + 8 * sum(demand.permission.shape[:2])
    foundation = build_foundation(
        ground, cap, max_footprint_cells=footprint, consolidate_bonds=True
    )
    subject_cap = cap - len(foundation.placements)
    if len(packed.placements) > subject_cap:
        final_pack = pack_volume(
            target,
            permission=demand.permission,
            max_parts=subject_cap,
            max_operations=PACKING_LIMIT,
            volume_first=True,
            future_reinforcement=reinforcement,
        )
    else:
        final_pack = packed
    box = grid_bounds(demand.permission)
    parts = _colour(final_pack.placements, capture(demand.source, final_pack.placements, box))
    index = AssemblyIndex.build(parts, demand.permission, expanded=True)
    if [placement_record(p)["position"] for p in final_pack.placements if p.position.z == 0] != [
        placement_record(p)["position"] for p in ground.placements.values()
    ]:
        raise ValueError("Packing replay changed the planned ground layout.")
    # Ground colours are independent of the foundation geometry; the final
    # verifier checks every actual ground contact against the fixed foundation.
    validate_foundation(index, foundation, cap)
    return (
        index,
        foundation,
        {
            "unconstrainedSubjectPlan": len(packed.placements),
            "planningStopReason": packed.stop_reason,
            "planningOperations": packed.operations,
            "subjectCapAfterFoundation": subject_cap,
            "constructionStopReason": final_pack.stop_reason,
            "constructionOperations": final_pack.operations,
            "foundationOperations": foundation.operations,
        },
    )


def ray_priority(demand: SameScaleDemand, index: AssemblyIndex) -> np.ndarray:
    """Quantize continuous baseline first-hit depth deficits into nearby grid cells."""
    reference = capture(
        demand.source, tuple(index.placements.values()), grid_bounds(demand.permission)
    )
    raw = np.zeros(demand.permission.shape, dtype=np.uint8)
    triangles = demand.source.vertices_mm[demand.source.faces]
    for view in reference.views.values():
        source, assembly = view.source, view.assembly
        visible = source.visible
        faces = source.face[visible]
        points = np.einsum("ij,ijk->ik", source.weights, triangles[faces])
        points -= reference.source_normals[faces] * 0.4
        coords = np.floor(points / CELL_MM).astype(int)
        inside = ((coords >= 0) & (coords < raw.shape)).all(axis=1)
        error = np.full(len(points), MISSING_RAY_COST_MM)
        matched = assembly.visible[visible]
        error[matched] = np.abs(source.depth[visible][matched] - assembly.depth[visible][matched])
        value = np.rint(
            np.minimum(error, MISSING_RAY_COST_MM) * SURFACE_PRIORITY_LEVELS / MISSING_RAY_COST_MM
        ).astype(np.uint8)
        np.maximum.at(raw, tuple(coords[inside].T), value[inside])
    # Surface intersections near a grid face can land in an adjacent cell.
    # A one-face neighbour can inherit at most half the measured ray priority.
    spread = raw.copy()
    for axis in range(3):
        src = np.moveaxis(raw, axis, 0)
        out = np.moveaxis(spread, axis, 0)
        np.maximum(out[1:], src[:-1] // 2, out=out[1:])
        np.maximum(out[:-1], src[1:] // 2, out=out[:-1])
    spread[~demand.permission | center_occupancy(index)] = 0
    return spread


def choose_sites(
    demand: SameScaleDemand,
    missing: np.ndarray,
    priority: np.ndarray,
    graph: list[dict[str, Any]],
    exclusions: list[np.ndarray],
    counts: tuple[int, int],
) -> list[dict[str, Any]]:
    rows = {(r["seed"][0], r["seed"][1], r["seed"][2]): r for r in graph}
    candidates = [
        (x, y, z)
        for x, y, z in np.argwhere(missing & demand.adaptive.shell).tolist()
        if not rows or ((row := rows.get((x, y, z))) is not None and row["hasBoundedRegion"])
    ]
    candidates.sort(
        key=lambda s: (
            not bool(demand.features.projected[s]),
            -int(priority[s]),
            -float(demand.features.scores[demand.features.region_ids[s]]),
            s,
        )
    )
    selected: list[dict[str, Any]] = []
    for cohort, cap in zip(("development", "fresh"), counts, strict=True):
        chosen = 0
        for seed in candidates:
            p = np.asarray(seed)
            if any(np.all(np.abs(p - q) <= PREVIOUS_SITE_EXCLUSION) for q in exclusions):
                continue
            if any(np.all(np.abs(p - r["seed"]) < MIN_SITE_SEPARATION) for r in selected):
                continue
            selected.append(
                {
                    "seed": seed,
                    "cohort": cohort,
                    "priority": int(priority[seed]),
                    "firstHit": bool(demand.features.projected[seed]),
                    "archivedWitnessCount": len(rows[seed]["retainedAnchorWitnesses"])
                    if rows
                    else None,
                }
            )
            chosen += 1
            if chosen == cap:
                break
    return selected


def freeze(args: argparse.Namespace) -> None:
    specs = source_specs(args)
    selection = _json(args.lateral / "frozen-protocol.json")
    protocol = {
        "sources": specs,
        "tiers": {name: asdict(tier) for name, tier in TIERS.items()},
        "control": "Spatial R2 with original region, solver, and demand rules",
        "commonAcceptance": "Nominal and authored geometry, colour, silhouette and normal checks. "
        "Positive authored depth gain and all changed-view tolerances.",
        "dependencyBoundary": "Exact coordinates, polarities and retained owners in B.",
        "geometryPriority": "Continuous first-hit depth residual against the locked control.",
        "rayCameras": "Five V8 orthographic directions, 400 pixels, frozen head/full frame.",
        "resolutionPolicy": (
            "Same volume-first adaptive packing, actual foundation reserve and source-colour "
            "assignment at 64 and 72 studs. Regional changes are outside this comparison."
        ),
        "selectionRules": {
            "sampleCounts": SITE_COUNTS,
            "siteSeparation": MIN_SITE_SEPARATION,
            "priorSeedExclusion": PREVIOUS_SITE_EXCLUSION,
        },
        "regionalOnly": True,
        "promotion": selection["promotion"],
        "selected": "V8.9",
    }
    _write(args.output / "protocol-design.json", protocol)
    original_graph = _json(args.output / "construction-dependency-graph.json")
    prior = [
        np.asarray(row["seed"])
        for folder, file in (
            (args.previous, "frozen-regions.json"),
            (args.diagnostic, "frozen-regions.json"),
            (args.lateral, "frozen-protocol.json"),
        )
        for row in (
            _json(folder / file)["regions"] if folder == args.lateral else _json(folder / file)
        )
    ]
    cases = {}
    for key, spec in specs.items():
        demand = demand_for_case(args, key, spec)
        folder = args.output / key
        folder.mkdir()
        if key == "bust":
            index, foundation = start(args, demand)
            packing = {"checkpoint": "V8.15 Arm B"}
        else:
            index, foundation, packing = locked_pack(demand, spec["combinedCap"])
        occupied = center_occupancy(index)
        masks = {
            "target": demand.volume.target,
            "observed": demand.volume.observed_surface,
            "permission": demand.permission,
            "adaptiveShell": demand.adaptive.shell,
            "adaptiveReinforcement": demand.adaptive.reinforcement,
            "cavity": demand.adaptive.hollow,
            "historicalShell": demand.historical.shell,
            "historicalReinforcement": demand.historical.reinforcement,
            "subject": occupied,
            "foundation": foundation.permission,
            "roi": demand.roi,
        }
        if key in SITE_COUNTS:
            priority = ray_priority(demand, index)
            needed = (demand.adaptive.shell | demand.adaptive.reinforcement) & ~occupied
            graph = original_graph if key == "bust" else []
            sites = choose_sites(
                demand, needed, priority, graph, prior if graph else [], SITE_COUNTS[key]
            )
            masks["surfacePriority"] = priority
        else:
            sites = []
        np.savez_compressed(folder / "frozen-masks.npz", **masks)  # type: ignore[arg-type]
        if key != "bust":
            _write(
                folder / "frozen-stock.json",
                {
                    "subject": [
                        {**placement_record(p), "colorId": p.color_id}
                        for p in index.placements.values()
                    ],
                    "foundation": [
                        {**placement_record(p), "colorId": p.color_id}
                        for p in foundation.placements
                    ],
                },
            )
        cases[key] = {
            "grid": demand.permission.shape,
            "alignment": demand.source.metadata,
            "headOrFullRoiMm": demand.roi.tolist(),
            "fullGridBoundsMm": grid_bounds(demand.permission).tolist(),
            "fixedSubject": len(index.placements),
            "fixedFoundation": len(foundation.placements),
            "maskSha256": digest(folder / "frozen-masks.npz"),
            "sites": sites,
            "packing": packing,
        }
        check_memory()
    _write(args.output / "frozen-protocol.json", {**protocol, "cases": cases})


def load_case(
    args: argparse.Namespace, key: str
) -> tuple[SameScaleDemand, AssemblyIndex, Foundation, Path, dict[str, Any]]:
    protocol = _json(args.output / "frozen-protocol.json")
    spec = protocol["sources"][key]
    details = protocol["cases"][key]
    demand = demand_for_case(args, key, spec)
    folder = args.output / key
    masks = folder / "frozen-masks.npz"
    if digest(masks) != details["maskSha256"]:
        raise ValueError(f"Frozen masks changed: {key}")
    if key == "bust":
        index, foundation = start(args, demand)
    else:
        stock = _json(folder / "frozen-stock.json")

        def decode(row: dict[str, Any]) -> BrickPlacement:
            part = BrickPlacement(
                eligible_parts(expanded=True)[row["partId"]],
                GridPosition(*row["position"]),
                row["rotation"],
            )
            return (
                apply_colour(part, REFINEMENT_COLORS_BY_KEY[row["colour"]])
                if row["colorId"]
                else part
            )

        with np.load(masks, allow_pickle=False) as data:
            foundation = Foundation(
                tuple(map(decode, stock["foundation"])), data["foundation"], {}, 0
            )
        index = AssemblyIndex.build(
            tuple(map(decode, stock["subject"])), demand.permission, expanded=True
        )
    with np.load(masks, allow_pickle=False) as archive:
        for name, values in (
            ("subject", center_occupancy(index)),
            ("permission", demand.permission),
            ("adaptiveShell", demand.adaptive.shell),
            ("adaptiveReinforcement", demand.adaptive.reinforcement),
            ("historicalShell", demand.historical.shell),
            ("cavity", demand.adaptive.hollow),
            ("target", demand.volume.target),
            ("roi", demand.roi),
        ):
            if not np.array_equal(archive[name], values):
                raise ValueError(f"{key} regenerated mask differs: {name}")
    return demand, index, foundation, folder, {**spec, **details}


def save_assembly(
    args: argparse.Namespace,
    folder: Path,
    demand: SameScaleDemand,
    index: AssemblyIndex,
    foundation: Foundation,
    cap: int,
    *,
    export: bool,
) -> dict[str, Any]:
    final, mechanics, checks = validate_foundation(index, foundation, cap)
    parts = tuple(index.placements.values())
    occupied = center_occupancy(index)
    material = material_for(demand, occupied)
    material["body"] = measure_physical(parts, demand.permission.shape)
    metrics = metrics_for(demand.source, demand.volume, parts, demand.roi)
    mechanical = {
        **{k: getattr(mechanics, k) for k in mechanics.__dataclass_fields__ if k != "occupancy"},
        **checks,
        "exactFoundationEngagements": len(_ground_interfaces(index, foundation)),
    }
    if export:
        export_assessed(
            args.studio,
            folder,
            tuple(adapt_legacy(p, p.color_id or "ldraw:71") for p in final),
            len(foundation.placements),
        )
    else:
        folder.mkdir()
    _write(folder / "mechanical-validation.json", mechanical)
    _write(folder / "material-accounting.json", material)
    _write(folder / "fidelity.json", metrics)
    return {
        "parts": len(final),
        "subject": len(parts),
        "foundation": len(foundation.placements),
        "remainingBudget": cap - len(final),
        "fidelity": metrics["summary"],
        "material": material,
        "mechanics": mechanical,
    }


def authored_rejection(record: dict[str, Any]) -> str | None:
    for view, row in record["views"].items():
        before, after = row["before"], row["after"]
        if after["combinedLossSum"] > (
            before["combinedLossSum"] * (1 + MAX_VIEW_DEPTH_REGRESSION) + DEPTH_GAIN_EPS_MM_RAYS
        ):
            return f"authored depth regression ({view})"
        if after["silhouetteIoU"] + MAX_SILHOUETTE_LOSS < before["silhouetteIoU"]:
            return f"authored silhouette regression ({view})"
        for field, limit in (
            ("normalDiscrepancyDegrees", MAX_NORMAL_REGRESSION_DEGREES),
            ("meanCiede2000", MAX_COLOUR_REGRESSION_CIEDE2000),
        ):
            first, last = before[field], after[field]
            if first is not None and (last is None or last > first + limit):
                return f"authored {field} regression ({view})"
    if record["authoredDepthGainMmRays"] <= DEPTH_GAIN_EPS_MM_RAYS:
        return "no positive authored depth gain"
    return None


def review_authored(
    args: argparse.Namespace,
    demand: SameScaleDemand,
    index: AssemblyIndex,
    seed: Cell,
    removed: set[int],
    added: tuple[BrickPlacement, ...],
    report: dict[str, Any],
) -> str | None:
    # Common seed-centred crop under the previously calibrated orthographic
    # cameras. The broader nominal review covers the whole owner region.
    from app.conversion.geometry_first_v8 import ResourceExhausted

    try:
        report.update(
            authored_comparison(
                args.studio,
                demand,
                index,
                seed,
                tuple(adapt_legacy(p, p.color_id or "ldraw:71") for p in added),
                frozenset(removed),
            )
        )
    except ResourceExhausted as failure:
        return str(failure)
    return authored_rejection(report)


def frozen_witnesses(row: dict[str, Any]) -> tuple[Witness, ...]:
    return tuple(
        Witness(
            tuple(map(recorded_stock, r["poses"])),
            r["anchorOwner"],
            frozenset(r["blockingOwners"]),
            frozenset(map(tuple, r["coverageCentres"])),
        )
        for r in row["retainedAnchorWitnesses"]
    )


def trial_dependency(
    args: argparse.Namespace,
    demand: SameScaleDemand,
    index: AssemblyIndex,
    seed: Cell,
    tier: Tier,
    planes: np.ndarray,
    priority: np.ndarray,
    cap: int,
    archived_graph: dict[Cell, dict[str, Any]],
    inherited_owners: frozenset[int],
) -> tuple[AssemblyIndex, dict[str, Any]]:
    started = monotonic()
    original = center_occupancy(index)
    required = demand.adaptive.shell | demand.adaptive.reinforcement
    missing = required & ~original
    mandatory = (
        required
        | demand.historical.shell
        | demand.features.projected
        | demand.volume.observed_surface
    )
    mandatory |= ~demand.permission
    candidates = np.argwhere(missing & demand.adaptive.shell)
    radius = np.asarray(tier.budget.extent) // 3
    candidates = candidates[(np.abs(candidates - seed) <= radius).all(axis=1)]
    others: list[Cell] = [(x, y, z) for x, y, z in candidates.tolist() if (x, y, z) != seed]
    others.sort(
        key=lambda c: (
            not bool(demand.features.projected[c]),
            -int(priority[c]),
            sum(abs(a - b) for a, b in zip(c, seed, strict=True)),
            c,
        )
    )
    planned = []
    evaluations = []
    rejections: dict[str, int] = {}
    for target in (seed, *others[: tier.seed_count - 1]):
        archive = frozen_witnesses(archived_graph[target]) if target in archived_graph else ()
        active, screened = route_witnesses(
            index,
            demand.permission,
            target,
            missing,
            demand.features.projected,
            planes,
            limits=tier.route,
            rejections=rejections,
        )
        choices = list(dict.fromkeys((*archive, *active)))
        choices.sort(
            key=lambda w: (
                -sum(int(priority[c]) for c in w.demand)
                if target != seed
                else -int(seed in w.demand),
                len(w.blockers),
                len(w.parts),
                w.anchor,
            )
        )
        planned.extend(choices[: tier.route.witnesses])
        evaluations.append(
            {
                "seed": target,
                "probed": screened,
                "archivedWitnesses": len(archive),
                "newWitnesses": len(active),
                "bundlesRetained": min(tier.route.witnesses, len(choices)),
            }
        )
    extraction = extract_region(
        index,
        tuple(dict.fromkeys(planned)),
        budget=tier.budget,
        owner_expansions=tier.owner_expansions,
        excluded_owners=inherited_owners,
    )
    ledger = {
        "seed": seed,
        "routeSearch": evaluations,
        "routeRejections": rejections,
        "dependencyRegion": extraction.records,
    }
    if extraction.problem is None:
        return index, {
            **ledger,
            "status": "no bounded retained-anchor region",
            "trialSeconds": monotonic() - started,
        }

    nominal: dict[str, Any] = {}
    authored: dict[str, Any] = {}
    check_nominal = patch_reviewer(
        demand, index, seed, nominal, detailed=True, region=extraction.problem.bounds
    )

    def review(removed: set[int], added: tuple[BrickPlacement, ...]) -> str | None:
        if any(not inside_protection(p, demand.permission) for p in added):
            return "strict positive-volume permission"
        return check_nominal(removed, added) or review_authored(
            args, demand, index, seed, removed, added, authored
        )

    trial = trial_index(index)
    result = regional_search(
        trial,
        seed,
        demand.classes(original),
        demand.features.projected,
        cap,
        "cp-sat",
        restructuring=Restructuring(
            mandatory, demand.historical.reinforcement, demand.head, review, True
        ),
        region=extraction.problem,
        budget=tier.budget,
        candidate_limit=tier.shortlist,
        surface_priority=priority,
    )
    if result["status"] != "accepted":
        trial = index
    occupied = center_occupancy(trial)
    if np.any(original & mandatory & ~occupied):
        raise ValueError("A reconstruction lost mandatory coverage.")
    gained = occupied & ~original
    return trial, {
        **ledger,
        **result,
        "nominalReview": nominal,
        "authoredReview": authored,
        "coverageDelta": coverage_delta(demand, original, occupied),
        "adaptiveCentres": np.argwhere(gained & required).tolist(),
        "firstHitAdaptive": int((gained & demand.features.projected & demand.adaptive.shell).sum()),
        "trialSeconds": monotonic() - started,
    }


def verify_transaction(
    demand: SameScaleDemand,
    baseline: AssemblyIndex,
    candidate: AssemblyIndex,
    foundation: Foundation,
    cap: int,
    inherited: np.ndarray,
) -> None:
    validate_foundation(candidate, foundation, cap)
    validate_material(demand, candidate, inherited)
    old_ground = {i: p for i, p in baseline.placements.items() if p.position.z == 0}
    new_ground = {i: p for i, p in candidate.placements.items() if p.position.z == 0}
    if old_ground != new_ground or _ground_interfaces(baseline, foundation) != _ground_interfaces(
        candidate, foundation
    ):
        raise ValueError("A regional transaction altered the frozen foundation interface.")
    if not np.array_equal(
        center_occupancy(baseline) & demand.adaptive.hollow,
        center_occupancy(candidate) & demand.adaptive.hollow,
    ):
        raise ValueError("A regional transaction altered the intentional cavity.")


def regional_case(args: argparse.Namespace, key: str) -> None:
    demand, index, foundation, folder, info = load_case(args, key)
    part_cap = info["combinedCap"]
    subject_cap = part_cap - len(foundation.placements)
    locked = folder / "arm-a-locked"
    if locked.is_dir():
        baseline = {
            "parts": len(index.placements) + len(foundation.placements),
            "subject": len(index.placements),
            "foundation": len(foundation.placements),
            "remainingBudget": subject_cap - len(index.placements),
            "fidelity": _json(locked / "fidelity.json")["summary"],
            "material": _json(locked / "material-accounting.json"),
            "mechanics": _json(locked / "mechanical-validation.json"),
        }
    else:
        baseline = save_assembly(
            args, locked, demand, index, foundation, part_cap, export=key != "bust"
        )
    if key == "bust":
        for scope, old in _json(args.output / "verified-baselines.json")["V8.15 Arm B"]["fidelity"][
            "summary"
        ].items():
            if baseline["fidelity"][scope] != old:
                raise ValueError("Frozen 64-stud fidelity replay changed.")
    _, actual, _, _ = physical_cell_masks(tuple(index.placements.values()), demand.permission.shape)
    inherited = actual & ~demand.permission
    inherited_owners = frozenset(
        i for i, p in index.placements.items() if not inside_protection(p, demand.permission)
    )
    with np.load(folder / "frozen-masks.npz", allow_pickle=False) as archive:
        priority = archive["surfacePriority"]
    optimistic, planes = ascending_reachability(demand.permission, prototypes())
    graph = (
        {tuple(r["seed"]): r for r in _json(args.output / "construction-dependency-graph.json")}
        if key == "bust"
        else {}
    )
    ledger_path = folder / "regional-ledger.json"
    rows = _json(ledger_path) if ledger_path.is_file() else []
    completed = {tuple(r["seed"]) for r in rows}
    if len(rows) != len(completed) * (1 + len(TIERS)):
        raise ValueError(
            "A resumed regional record does not contain every arm for a completed site."
        )
    for site in info["sites"]:
        seed: Cell = tuple(site["seed"])
        if seed in completed:
            continue
        control, recorded = trial_region(
            index, foundation, demand, seed, "A-spatial-R2", False, True, planes, subject_cap
        )
        if control is not index:
            removed = set(index.placements) - control.placements.keys()
            added = tuple(p for i, p in control.placements.items() if i not in index.placements)
            appearance: dict[str, Any] = {}
            reason = review_authored(args, demand, index, seed, removed, added, appearance)
            recorded["authoredReview"] = appearance
            if reason:
                recorded["authoredRejection"] = reason
                recorded["status"] = "authored rejection"
                control = index
        choices = [("A-spatial-R2", control, recorded)]
        for name, tier in TIERS.items():
            alternate, review = trial_dependency(
                args,
                demand,
                index,
                seed,
                tier,
                planes,
                priority,
                subject_cap,
                graph,
                inherited_owners,
            )
            choices.append((name, alternate, review))
        for name, assembly, review in choices:
            accepted = assembly is not index
            gain = (
                review.get("authoredReview", {}).get("authoredDepthGainMmRays", 0.0)
                if accepted
                else 0.0
            )
            if accepted:
                verify_transaction(demand, index, assembly, foundation, part_cap, inherited)
            rows.append(
                {
                    **site,
                    **review,
                    "arm": name,
                    "accepted": accepted,
                    "partsNet": len(assembly.placements) - len(index.placements),
                    "acceptedAuthoredGainMmRays": gain,
                    "targetRecovered": bool(accepted and center_occupancy(assembly)[seed]),
                }
            )
        _write(ledger_path, rows)
        check_memory()
    archived = None
    accepted_rows = [r for r in rows if r["accepted"]]
    if accepted_rows:
        winner = max(accepted_rows, key=lambda r: r["acceptedAuthoredGainMmRays"])
        original_by_pose = {p: i for i, p in index.placements.items()}
        removed = {original_by_pose[recorded_stock(p)] for p in winner["removed"]}
        added = tuple(map(recorded_stock, winner["added"]))
        assembly = trial_index(index)
        failure = assembly.replace(removed, added, subject_cap)
        if failure:
            raise ValueError(f"Archive replay of an accepted transaction failed: {failure}.")
        verify_transaction(demand, index, assembly, foundation, part_cap, inherited)
        archived = {
            **{k: winner[k] for k in ("arm", "cohort", "seed")},
            "authoredRegionalGainMmRays": winner["acceptedAuthoredGainMmRays"],
            **save_assembly(
                args,
                folder / "best-regional-snapshot",
                demand,
                assembly,
                foundation,
                part_cap,
                export=True,
            ),
        }
    missing = (demand.adaptive.shell | demand.adaptive.reinforcement) & ~center_occupancy(index)
    _write(
        folder / "results.json",
        {
            "source": key,
            "baseline": baseline,
            "regionalSnapshot": archived,
            "regionalCounts": summarize(rows),
            "optimisticRectangleOmissionsReachable": int((missing & optimistic).sum()),
            "adaptiveOmissions": int(missing.sum()),
            "frozenSites": info["sites"],
        },
    )


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    totals: dict[str, Any] = {}
    for cohort in ("development", "fresh"):
        totals[cohort] = {}
        for arm in ("A-spatial-R2", *TIERS):
            chosen = [r for r in rows if r["cohort"] == cohort and r["arm"] == arm]
            success = [r for r in chosen if r["accepted"]]
            reasons: Counter[str] = Counter()
            for r in chosen:
                reasons.update(r.get("rejections", {}))
                reasons.update(r.get("routeRejections", {}))
                if "authoredRejection" in r:
                    reasons[r["authoredRejection"]] += 1
            totals[cohort][arm] = {
                "trials": len(chosen),
                "accepted": len(success),
                "uniqueAdaptiveCentres": len(
                    {tuple(c) for r in success for c in r.get("adaptiveCentres", [])}
                ),
                "authoredDepthGainMmRays": sum(r["acceptedAuthoredGainMmRays"] for r in success),
                "netParts": sum(r["partsNet"] for r in success),
                "screenedCandidates": sum(r.get("screenedCandidates", 0) for r in chosen),
                "shortlistedCandidates": sum(r.get("generatedCandidates", 0) for r in chosen),
                "offShortlist": sum(r.get("omittedByCandidateCap", 0) for r in chosen),
                "solverStatus": dict(
                    Counter(r["solverStatus"] for r in chosen if "solverStatus" in r)
                ),
                "transactionStatus": dict(Counter(r["status"] for r in chosen)),
                "rejections": dict(reasons),
            }
    return totals


def resolution(args: argparse.Namespace) -> None:
    results = {}
    for key in ("resolution-64", "resolution-72"):
        demand, index, foundation, folder, info = load_case(args, key)
        results[key] = {
            **save_assembly(
                args,
                folder / "assembly",
                demand,
                index,
                foundation,
                info["combinedCap"],
                export=True,
            ),
            "packing": info["packing"],
            "widthStuds": info["widthStuds"],
            "physicalWidthMm": info["widthStuds"] * CELL_MM[0],
            "effectiveHeadWidthStuds": demand.old["headWidthStuds"] * info["widthStuds"] / 64,
            "grid": info["grid"],
        }
        required = demand.adaptive.shell | demand.adaptive.reinforcement
        reached, _ = ascending_reachability(demand.permission, prototypes(specialized=True))
        results[key]["supportFeasibility"] = {
            "optimisticallyReachableRequiredCentres": int((required & reached).sum()),
            "requiredCentresOutsideOptimisticRepertoire": int((required & ~reached).sum()),
            "scope": "Empty-volume upper bound with exact vertical interfaces.",
        }
        check_memory()
    fresh = results["resolution-64"]
    fresh["promotionFailures"] = audit_64_candidate(
        args.output / "resolution-64/assembly",
        args.output / "verified-v89-baseline.json",
    )
    regional = args.output / "bust/best-regional-snapshot"
    if regional.is_dir():
        regional_failures = audit_64_candidate(regional, args.output / "verified-v89-baseline.json")
    else:
        regional_failures = None
    _write(
        args.output / "resolution-comparison.json",
        {
            "protocol": "Matched fresh packing at both scales, with Arm B as the locked reference.",
            **results,
            "locked-64-arm-b": _json(args.output / "bust" / "results.json")["baseline"],
            "72EligibleForFrozen64Promotion": False,
            "archivedRegional64CandidatePromotionFailures": regional_failures,
            "selectedReference": "V8.9",
        },
    )


def audit_64_candidate(folder: Path, baseline: Path) -> list[str]:
    measured = _json(folder / "fidelity.json")
    material = _json(folder / "material-accounting.json")
    mechanical = _json(folder / "mechanical-validation.json")
    audit = _json(folder / "export-audit.json")
    required = material["adaptive"]["full"]
    complete = all(
        row["missing"] == 0 for key, row in required.items() if key in ("shell", "reinforcement")
    )
    failures = selection_failures(
        measured["summary"],
        measured["candidate"],
        material["historical"],
        complete,
        _json(baseline),
    )
    if measured["summary"]["head"]["normalizedDepthPercent"] > HEAD_DEPTH_MAX:
        failures.append("absolute frozen head depth ceiling")
    for scope, minima in THRESHOLDS.items():
        for name, minimum in zip(("shell", "reinforcement"), minima, strict=True):
            row = material["historical"][scope][name]
            if row["cells"] - row["missing"] < minimum:
                failures.append(f"{scope} absolute historical {name} threshold")
    if (
        mechanical["components"] != 1
        or mechanical["unevaluated"]
        or not audit["geometryAndPaletteVerified"]
        or not audit["canonicalLDrawAndInventoryAgree"]
    ):
        failures.append("independent mechanics or exports")
    failures.append("reserved visible improvement review")
    return failures


def visuals(args: argparse.Namespace) -> None:
    from scripts.v818_visuals import render_study

    render_study(args)
