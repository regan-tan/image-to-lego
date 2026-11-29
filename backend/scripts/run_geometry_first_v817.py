"""Reproduce V8.17 against local frozen archives and the installed Studio library."""

import argparse
import subprocess
import sys
from collections import Counter
from collections.abc import Callable
from dataclasses import replace
from itertools import product
from pathlib import Path
from time import monotonic
from typing import Any

import numpy as np
from trimesh.triangles import closest_point

from app.conversion.geometry_first_v8 import CELL_MM
from app.conversion.packing_v8 import MAX_PARTS
from app.conversion.v83_mechanics import AssemblyIndex
from app.conversion.v84_reconstruction import Cell
from app.conversion.v85_foundation import Foundation, validate_foundation
from app.conversion.v88_fixture import BUCKET, Box, placement, validate_fixture
from app.conversion.v88_pose import UPRIGHT, Pose, Vector, adapt_legacy
from app.conversion.v88_regional import _offset_body, _offset_options, _replace_matching_plate
from app.conversion.v89_local import legacy_connectors, mixed_evidence
from app.conversion.v89_measurements import measure_physical, physical_cell_masks
from app.conversion.v813_coverage import center_occupancy
from app.conversion.v814_retiling import (
    MAX_CANDIDATES,
    MAX_EXTENT,
    MAX_EXTRA_PARTS,
    MAX_OWNERS,
    SOLVER_DETERMINISTIC_SECONDS,
    SOLVER_SECONDS,
)
from app.conversion.v817_lateral import SUPPORTED_ADAPTERS, strict_cells, validate_addition
from app.conversion.v817_screening import (
    ADAPTERS,
    CAP_BODIES,
    SIDE_ROTATIONS,
    box_counts,
    lateral_pairs,
    material_cells,
    rectangular_permission,
    rectangular_translations,
    shaped_body,
    shaped_centres,
    shaped_translations,
)
from scripts.run_geometry_first_v88 import _fixture, _json, _write
from scripts.run_geometry_first_v810 import ROOT, _working_set, digest
from scripts.run_geometry_first_v812 import GATE, PEAK_MEMORY_LIMIT, check_memory
from scripts.run_geometry_first_v813 import metrics_for, verify_manifest
from scripts.run_geometry_first_v815 import (
    SameScaleDemand,
    demand_for,
    material_for,
    validate_material,
)
from scripts.run_geometry_first_v816 import (
    HEAD_DEPTH_MAX,
    THRESHOLDS,
    reference,
    start,
    trial_region,
)
from scripts.v89_principal import _ground_interfaces
from scripts.v817_evidence import LEGACY_LDRAW, audit_glb, catalogue, export_assessed

ARCHIVES = ROOT / "artifacts/v8"
SUBJECT_CAP = MAX_PARTS - 599
STAGES = {"reference": 180, "freeze": 45, "study": 260, "transfer": 150, "analytic": 45}
PRINCIPAL_GATE = {
    "minimumValidatedInaccessibleBustRegions": 2,
    "minimumValidatedNonIntrinsicBustRegions": 2,
    "minimumFreshRegionalWins": 2,
    "minimumFreshAdditionalAdaptiveCentres": 8,
    "minimumDepthGainPerFreshWinMmRays": 1000,
    "maximumColorIncreaseCiede2000": 0.25,
    "requiresIndependentMechanics": True,
}
PRIOR_PILOT_SEEDS = (
    (4, 29, 9),
    (4, 30, 6),
    (4, 31, 5),
    (4, 32, 5),
    (4, 33, 4),
    (4, 33, 5),
    (4, 34, 4),
    (4, 34, 5),
    (4, 35, 8),
    (4, 36, 10),
    (4, 36, 11),
    (6, 26, 34),
    (7, 26, 22),
    (7, 39, 8),
    (8, 25, 21),
)
MAX_BOX_TRANSLATIONS = 40_000
CROSS_MODELS = ("duck", "mansion")
MAX_ACCEPTED_CONTROL_EXPORTS = 3


def cell_center(cell: Cell) -> Vector:
    x, y, z = (v * unit + unit // 2 for v, unit in zip(cell, BUCKET, strict=True))
    return x, y, z


def preflight(args: argparse.Namespace) -> None:
    reference(args)
    prior = args.diagnostic
    manifests = verify_manifest(prior)
    if _json(args.output / "intrinsic-four-cells.json") != _json(
        prior / "intrinsic-four-cells.json"
    ):
        raise ValueError("Four-cell replay changed.")
    with (
        np.load(args.output / "intrinsic-planes.npz", allow_pickle=False) as current,
        np.load(prior / "intrinsic-planes.npz", allow_pickle=False) as old,
    ):
        if set(current.files) != set(old.files) or any(
            not np.array_equal(current[k], old[k]) for k in current.files
        ):
            raise ValueError("Optimistic upright reachability planes changed.")
    exports = {}
    for label, folder in (("V8.9", args.baseline), ("V8.15 Arm B", args.previous / "arm-b")):
        lines = [
            row
            for row in (folder / "model.ldr").read_text(encoding="utf-8").splitlines()
            if row.startswith("1 ")
        ]
        exports[label] = audit_glb(
            args.studio, lines, folder / "actual-assembly.glb", offline_adapters=False
        )
    _write(
        args.output / "checkpoint-audit.json",
        {
            "v816ManifestFileCount": manifests,
            "v816FourCellAndConnectorPlaneReplayExact": True,
            "v816RegionalDecision": _json(prior / "regional-decision.json"),
            "v816PromotionAudit": _json(prior / "promotion-policy-audit.json"),
            "independentAuthoredGlbAudit": exports,
            "partCap": MAX_PARTS,
            "physicalWidthMm": 512,
            "effectiveHeadWidthStuds": _json(args.output / "verified-v89-baseline.json")[
                "headWidthStuds"
            ],
        },
    )


def freeze(args: argparse.Namespace) -> None:
    demand = demand_for(args)
    graph = _json(args.diagnostic / "construction-dependency-graph.json")
    if len(graph) != 943 or sum(r["hasBoundedRegion"] for r in graph) != 652:
        raise ValueError("V8.16 graph counts changed.")
    known = _json(args.output / "intrinsic-four-cells.json")["cells"]
    selected = [
        {"seed": r["cell"], "cohort": "known", "stratum": "intrinsic upright omission"}
        for r in known
    ]
    previous = [
        np.asarray(r["seed"])
        for folder in (args.previous, args.diagnostic)
        for r in _json(folder / "frozen-regions.json")
    ]
    previous.extend(np.asarray(seed) for seed in PRIOR_PILOT_SEEDS)
    previous.extend(
        np.asarray(r["seed"]) * 0.8
        for r in _json(ARCHIVES / "human-bust-80-v814/frozen-regions.json")
    )
    candidates = []
    for row in graph:
        seed = tuple(row["seed"])
        coord = np.asarray(seed)
        x, y, z = seed
        neighbors = sum(
            bool(demand.permission[n])
            for n in (
                (x - 1, y, z),
                (x + 1, y, z),
                (x, y - 1, z),
                (x, y + 1, z),
                (x, y, z - 1),
                (x, y, z + 1),
            )
            if all(0 <= a < b for a, b in zip(n, demand.permission.shape, strict=True))
        )
        if any(np.all(np.abs(coord - past) <= (4, 4, 6)) for past in previous):
            continue
        candidates.append(
            {
                **row,
                "permittedFaceNeighbors": neighbors,
                "underneathPermitted": z > 0 and bool(demand.permission[x, y, z - 1]),
            }
        )
    kinds: dict[str, Callable[[dict[str, Any]], bool]] = {
        "narrow protrusion": lambda r: (
            r["shell"] and r["projected"] and r["permittedFaceNeighbors"] <= 3
        ),
        "high curvature": lambda r: r["shell"] and r["curvature"] >= 0.25,
        "high terminal feature": lambda r: r["shell"] and r["seed"][2] >= 120,
        "overhang": lambda r: r["shell"] and r["projected"] and not r["underneathPermitted"],
        "missing reinforcement": lambda r: not r["shell"],
        "exposed shell": lambda r: r["shell"] and r["projected"],
        "no retained upright witness": lambda r: not r["hasBoundedRegion"] and r["shell"],
    }
    misses = []
    for cohort in ("development", "fresh"):
        for name, qualifies in kinds.items():
            for row in sorted(candidates, key=lambda r: (-r["curvature"], r["seed"])):
                if qualifies(row) and not any(
                    np.all(np.abs(np.asarray(row["seed"]) - other["seed"]) < (9, 9, 13))
                    for other in selected
                ):
                    selected.append(
                        {
                            "seed": row["seed"],
                            "cohort": cohort,
                            "stratum": name,
                            "uprightWitness": row["hasBoundedRegion"],
                            "curvature": row["curvature"],
                            "permittedFaceNeighbors": row["permittedFaceNeighbors"],
                        }
                    )
                    break
            else:
                misses.append({"cohort": cohort, "stratum": name})
    corpus = ROOT / "artifacts/m7b-corpus"
    selected_sources = [
        r for r in _json(corpus / "manifest.json")["cases"] if r["id"] in CROSS_MODELS
    ]
    if {r["id"] for r in selected_sources} != set(CROSS_MODELS) or any(
        digest(corpus / row["path"]) != row["sha256"] for row in selected_sources
    ):
        raise ValueError("Frozen cross-model inputs differ from local provenance.")
    _write(
        args.output / "frozen-protocol.json",
        {
            "regions": selected,
            "unfilledStrata": misses,
            "sourceSelection": selected_sources,
            "transferWidthStuds": 16,
            "baseline": "immutable V8.15 Arm B for every bust trial",
            "priorSampleExclusion": [4, 4, 6],
            "minimumSeparationRule": [9, 9, 13],
            "developmentExploration": "Population-level body and anchor-presence pilot. "
            "Printed examples excluded. No mechanics or fidelity outcomes.",
            "armA": "V8.16 spatial R2 implementation with inherited bounds",
            "armB": "Same upright base plus four reviewed alternatives at a target seed",
            "armC": "Same upright base plus selected exact add-only lateral pairs",
            "armCSearchScope": "whole-grid 87087/4070 upright anchor and directed 3005 leaf, "
            "one pair per trial, two-owner bounded exact swap, no new ground interfaces",
            "commonSpatialLimits": {
                "owners": MAX_OWNERS,
                "extent": MAX_EXTENT,
                "candidates": MAX_CANDIDATES,
                "growth": MAX_EXTRA_PARTS,
                "solverSeconds": SOLVER_SECONDS,
                "solverDeterministicSeconds": SOLVER_DETERMINISTIC_SECONDS,
            },
            "diagnosticTranslationCapPerPartAndSite": MAX_BOX_TRANSLATIONS,
            "promotion": {
                **GATE,
                "historicalThresholds": THRESHOLDS,
                "headMaximum": HEAD_DEPTH_MAX,
            },
            "principalGate": PRINCIPAL_GATE,
            "maximumSeparateUprightControlExports": MAX_ACCEPTED_CONTROL_EXPORTS,
        },
    )


def fixtures(
    args: argparse.Namespace, metadata: dict[str, Any], palette: dict[str, set[str]]
) -> dict[str, Any]:
    base = args.output / "fixtures"
    base.mkdir()
    _fixture(argparse.Namespace(output=base, ldraw_root=LEGACY_LDRAW))
    report: dict[str, Any] = {}
    for family in sorted(SUPPORTED_ADAPTERS):
        geometry = (family, "3005")
        if any(not metadata["receiverSections"][name]["passed"] for name in geometry):
            raise ValueError(f"Unverified source clearance for {family}.")
        permission = np.ones((6, 6, 8), dtype=bool)
        from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY
        from app.conversion.v83_surface import apply_colour
        from app.conversion.v87_refinement import _placement

        ground = apply_colour(_placement("3024", (2, 2, 0)), REFINEMENT_COLORS_BY_KEY["black"])
        index = AssemblyIndex.build((ground,), permission, expanded=True)
        for angle, rotation in UPRIGHT.items():
            origin = Box((0, 0, 0), (20, 20, 24)).transformed(Pose((0, 0, 0), rotation)).low
            anchor_pose = Pose((40 - origin[0], 40 - origin[1], 8), rotation)
            options = (
                (replace(a, color_id="ldraw:0"), replace(b, color_id="ldraw:0"))
                for x, y in product(range(1, 4), repeat=2)
                for a, b, _ in lateral_pairs(family, "3005", cell_center((x, y, 2)))
                if a.pose == anchor_pose
            )
            pair = next(options)
            cells, audit = validate_addition(pair, index, permission, palette, subject_cap=3)
            direct = validate_addition(
                pair, index, permission, palette, subject_cap=3, independent_scan=True
            )
            if (cells, audit) != direct:
                raise ValueError("Fixture independent spatial replay differed.")
            report[f"{family}/{angle}"] = audit
            if angle == 0:
                path = base / family
                export_assessed(args.studio, path, (adapt_legacy(ground, "ldraw:0"), *pair), 1)
                _write(path / "mechanical-validation.json", audit)
                _write(
                    path / "material-accounting.json",
                    {
                        "positiveVolumeSubjectCells": sorted(cells),
                        "partCap": 3,
                        "totalParts": 3,
                        "immutableGroundParts": 1,
                    },
                )
                if family == "4070":
                    anchor, cap = pair
                    x, y, z = cap.pose.translation
                    blocked = permission.copy()
                    blocked[2, 1, 2] = False
                    color = REFINEMENT_COLORS_BY_KEY["black"]
                    obstruction = tuple(
                        apply_colour(_placement("3024", (2, 0, plate)), color) for plate in range(4)
                    )
                    checks = (
                        (
                            "misalignment",
                            (anchor, replace(cap, pose=Pose((x + 1, y, z), cap.pose.rotation))),
                            index,
                            permission,
                            3,
                            "exactly oppose",
                        ),
                        (
                            "body collision",
                            (anchor, replace(cap, pose=Pose((x, y + 1, z), cap.pose.rotation))),
                            index,
                            permission,
                            3,
                            "body collision",
                        ),
                        (
                            "incompatible direction",
                            (anchor, replace(cap, pose=Pose(cap.pose.translation))),
                            index,
                            permission,
                            3,
                            "sideways exterior pose",
                        ),
                        (
                            "unsupported/disconnected",
                            pair,
                            AssemblyIndex.build((), permission, expanded=True),
                            permission,
                            3,
                            "upright anchor",
                        ),
                        (
                            "unverified bracket receiver",
                            (replace(anchor, part_id="99207", ldraw_id="99207"), cap),
                            index,
                            permission,
                            3,
                            "receiver geometry",
                        ),
                        ("protected space", pair, index, blocked, 3, "strict material"),
                        ("cap failure", pair, index, permission, 2, "part cap"),
                        (
                            "stud sweep",
                            pair,
                            AssemblyIndex.build((ground, *obstruction), permission, expanded=True),
                            permission,
                            7,
                            "stud/body clearance",
                        ),
                    )
                    negative = {}
                    for key, proposed, retained, allowed, cap_limit, expected in checks:
                        try:
                            validate_addition(
                                proposed, retained, allowed, palette, subject_cap=cap_limit
                            )
                        except ValueError as failure:
                            if expected not in str(failure):
                                raise
                            negative[key] = str(failure)
                        else:
                            raise ValueError(f"Expected rejection: {key}")
                    report["negativeFixtures"] = negative
    foundation = placement("3024", Pose((0, 0, 0)))
    upper = placement("3024", Pose((0, 0, 8)))
    report["ordinary upright"] = validate_fixture(
        (foundation, upper), np.ones((1, 1, 2), dtype=bool), (foundation,), cap=2
    )
    report["half-stud"] = _json(base / "synthetic-mechanics.json")
    _write(args.output / "mechanical-fixtures.json", report)
    return report


def upright_bounds(allowed: np.ndarray, cells: set[Vector]) -> bool:
    return all(
        all(0 <= v < n for v, n in zip(c, allowed.shape, strict=True)) and allowed[c] for c in cells
    )


def diagnostic_shapes(
    centre: Vector, permission: np.ndarray, prohibited: np.ndarray, reservations: np.ndarray
) -> dict[str, Any]:
    result = {}
    for part, body in CAP_BODIES.items():
        counts: Counter[str] = Counter()
        for rotation in SIDE_ROTATIONS:
            translations = rectangular_translations(body, rotation, centre)
            counts["centreCoveringPoses"] += len(translations)
            inside, legal = rectangular_permission(body, rotation, translations, prohibited)
            _, clear = rectangular_permission(body, rotation, translations, reservations)
            counts.update(
                inGrid=int(inside.sum()),
                permitted=int(legal.sum()),
                reservationClear=int((legal & clear).sum()),
            )
        if counts["centreCoveringPoses"] > MAX_BOX_TRANSLATIONS:
            raise ValueError("Frozen diagnostic translation cap exceeded.")
        result[f"sideways {part}"] = dict(counts)
    for part in ("11477", "41769", "41770"):
        box, prisms = shaped_body(part)
        counts = Counter()
        for rotation in SIDE_ROTATIONS if part == "11477" else UPRIGHT.values():
            for tx, ty, tz in shaped_translations(box, rotation, centre):
                pose = Pose((int(tx), int(ty), int(tz)), rotation)
                if not shaped_centres(prisms, pose, np.asarray(centre)):
                    continue
                counts["centreCoveringPoses"] += 1
                cells = set(material_cells(box, pose, prisms))
                counts["permitted"] += int(upright_bounds(permission, cells))
        result[part] = dict(counts)
    return result


def study(args: argparse.Namespace) -> None:
    protocol = _json(args.output / "frozen-protocol.json")
    metadata, palette = catalogue(args.studio)
    _write(args.output / "candidate-part-metadata.json", metadata)
    fixtures(args, metadata, palette)
    demand = demand_for(args)
    index, foundation = start(args, demand)
    protected = demand.permission
    _, positive, _, _ = physical_cell_masks(tuple(index.placements.values()), protected.shape)
    inherited = positive & ~protected
    occupied = center_occupancy(index)
    rooms = box_counts(~protected)
    reservations = box_counts(index.owners >= 0)
    with np.load(args.output / "intrinsic-planes.npz", allow_pickle=False) as data:
        planes = data["rectangularPlanes"]
    inspect_intrinsic(args, demand, index)
    control_exports = 0
    rows = []
    for site in protocol["regions"]:
        seed: Cell = tuple(site["seed"])
        centre = cell_center(seed)
        diagnostic = diagnostic_shapes(centre, protected, rooms, reservations)
        offset: list[dict[str, Any]] = []
        for proposal in _offset_options(seed):
            proposal = _replace_matching_plate(proposal, index)
            try:
                strict_cells(map(_offset_body, proposal.offset), protected)
            except ValueError as failure:
                offset.append({"status": str(failure)})
                continue
            evidence = mixed_evidence(index, proposal)
            offset.append(
                {
                    "status": "local mechanics passed" if evidence.passed else "rejected",
                    "clearance": evidence.uncertain_clearance,
                    "conflicts": evidence.body_collisions,
                    "envelopeConflicts": evidence.reserved_conflicts,
                    "missingReceivers": evidence.unsupported_receivers,
                    "lostExternalEngagements": evidence.lost_external_engagements,
                }
            )
        alternatives = probe_pairs(args, index, foundation, demand, seed, palette, occupied)
        trial, control = trial_region(
            index, foundation, demand, seed, "spatial-R2", False, True, planes, SUBJECT_CAP
        )
        if trial is not index:
            validate_material(demand, trial, inherited)
            if control_exports < MAX_ACCEPTED_CONTROL_EXPORTS:
                name = "upright-control-" + "-".join(map(str, seed))
                archive_upright_control(args, name, trial, foundation, demand)
                control_exports += 1
                control["separateRegionalControlExport"] = name
        rows.append(
            {
                **site,
                "pointLdu": centre,
                "ArmA": control,
                "ArmBOffsets": offset,
                "ArmCLateral": alternatives,
                "geometryDiagnostics": diagnostic,
            }
        )
        _write(args.output / "regional-comparison.json", rows)
        check_memory()
    regional_decision(args.output, rows)
    population_diagnostic(args, demand, index, palette)


def inspect_intrinsic(
    args: argparse.Namespace, demand: SameScaleDemand, index: AssemblyIndex
) -> None:
    results = []
    for record in _json(args.output / "intrinsic-four-cells.json")["cells"]:
        seed = np.asarray(record["cell"])
        start = np.maximum(seed - (2, 2, 4), 0)
        stop = np.minimum(seed + (3, 3, 5), demand.permission.shape)
        scope = tuple(slice(a, b) for a, b in zip(start, stop, strict=True))
        owners = sorted(set(index.owners[scope].ravel().tolist()) - {-1})
        triangles = []
        for row in record["sourceTriangles"]:
            vertices = demand.source.vertices_mm[demand.source.faces[row["faceIndex"]]]
            p = np.asarray(row["pointMm"])
            closest = closest_point(vertices.reshape(1, 3, 3), p.reshape(1, 3))[0]  # type: ignore[no-untyped-call]
            if not np.allclose(p, closest, atol=1e-7, rtol=0):
                raise ValueError("Frozen surface sample disagrees with its original triangle.")
            triangles.append({**row, "originalVerticesMm": vertices.tolist()})
        results.append(
            {
                "cell": record["cell"],
                "sourceTriangles": triangles,
                "regionFloorsMm": (start * CELL_MM).tolist(),
                "regionCeilingsMm": (stop * CELL_MM).tolist(),
                "permissionCellCentres": (np.argwhere(demand.permission[scope]) + start).tolist(),
                "retainedOwnerInterfaces": {
                    i: {
                        "groundImmutable": index.placements[i].position.z == 0,
                        "partId": index.placements[i].brick_type.part_id,
                        "interfaces": [c._asdict() for c in legacy_connectors(index.placements[i])],
                    }
                    for i in owners
                },
            }
        )
    _write(args.output / "four-location-source-and-attachment.json", results)


def archive_upright_control(
    args: argparse.Namespace,
    name: str,
    index: AssemblyIndex,
    foundation: Foundation,
    demand: SameScaleDemand,
) -> None:
    final, mechanics, checks = validate_foundation(index, foundation, MAX_PARTS)
    folder = args.output / name
    parts = tuple(adapt_legacy(p, p.color_id or "ldraw:71") for p in final)
    export_assessed(args.studio, folder, parts, len(foundation.placements))
    subject = tuple(index.placements.values())
    _write(
        folder / "mechanical-validation.json",
        {
            **{
                k: getattr(mechanics, k) for k in mechanics.__dataclass_fields__ if k != "occupancy"
            },
            **checks,
            "exactFoundationEngagements": len(_ground_interfaces(index, foundation)),
            "scope": "separate whole-snapshot validation of one upright regional transaction",
        },
    )
    _write(
        folder / "material-accounting.json",
        {
            **material_for(demand, center_occupancy(index)),
            "body": measure_physical(subject, demand.permission.shape),
        },
    )
    _write(folder / "fidelity.json", metrics_for(demand.source, demand.volume, subject, demand.roi))


def population_diagnostic(
    args: argparse.Namespace,
    demand: SameScaleDemand,
    index: AssemblyIndex,
    palette: dict[str, set[str]],
) -> None:
    """Explain add-only limits outside the frozen cohorts without fitting or promotion."""
    graph = _json(args.diagnostic / "construction-dependency-graph.json")
    rows = {}
    for part in sorted(SUPPORTED_ADAPTERS):
        counts: Counter[str] = Counter()
        for row in graph:
            seed = tuple(row["seed"])
            for adapter, cap, bodies in lateral_pairs(part, "3005", cell_center(seed)):
                counts["generated"] += 1
                if not upright_bounds(demand.permission, {c for b in bodies for c in b.buckets()}):
                    continue
                counts["strictMaterialPass"] += 1
                pair = replace(adapter, color_id="ldraw:0"), replace(cap, color_id="ldraw:0")
                try:
                    validate_addition(
                        pair, index, demand.permission, palette, subject_cap=SUBJECT_CAP
                    )
                except ValueError as error:
                    counts[str(error)] += 1
                else:
                    counts["mechanicalPass"] += 1
        rows[part] = dict(counts)
        check_memory()
    _write(
        args.output / "population-add-only-diagnostic.json",
        {
            "scope": "943 frozen adaptive omissions, individual extensions only, "
            "overlapping seed proposals counted per seed. Excluded from promotion.",
            "families": rows,
        },
    )


def regional_decision(output: Path, rows: list[dict[str, Any]]) -> None:
    successful = []
    fresh_wins = []
    extra: set[Cell] = set()
    for row in rows:
        accepted = [
            candidate
            for family in row["ArmCLateral"].values()
            for candidate in family["strictTrials"]
            if candidate.get("regionalAcceptance")
        ]
        if not accepted:
            continue
        best = max(
            accepted, key=lambda r: (len(r["adaptiveCentres"]), r["authoredDepthGainMmRays"])
        )
        successful.append(row)
        upright = {tuple(cell) for cell in row["ArmA"].get("adaptiveCentres", [])}
        lateral = {tuple(cell) for cell in best["adaptiveCentres"]}
        if (
            row["cohort"] == "fresh"
            and len(lateral) > len(upright)
            and best["authoredDepthGainMmRays"]
            >= PRINCIPAL_GATE["minimumDepthGainPerFreshWinMmRays"]
        ):
            fresh_wins.append(row["seed"])
            extra.update(lateral - upright)
    counts = {
        "minimumValidatedInaccessibleBustRegions": len(successful),
        "minimumValidatedNonIntrinsicBustRegions": sum(r["cohort"] != "known" for r in successful),
        "minimumFreshRegionalWins": len(fresh_wins),
        "minimumFreshAdditionalAdaptiveCentres": len(extra),
    }
    failures = [name for name, value in counts.items() if value < PRINCIPAL_GATE[name]]
    _write(
        output / "principal-decision.json",
        {
            "gatePassed": not failures,
            "runPrincipal": False,
            "selected": "V8.9",
            "preservedCheckpoint": "V8.15 Arm B",
            "failedGateConditions": failures,
            "gateCounts": counts,
            "gate": PRINCIPAL_GATE,
            "freshWinSeeds": fresh_wins,
        },
    )
    if not failures:
        raise ValueError("The frozen principal gate passed and requires the live combined trial.")


def probe_pairs(
    args: argparse.Namespace,
    index: AssemblyIndex,
    foundation: Foundation,
    demand: SameScaleDemand,
    seed: Cell,
    palette: dict[str, set[str]],
    occupied: np.ndarray,
) -> dict[str, Any]:
    from scripts.v817_regional import assess_pair

    results = {}
    centre = cell_center(seed)
    for adapter_id, cap_id in product(ADAPTERS, CAP_BODIES):
        counts: Counter[str] = Counter()
        probes = []
        diagnostic_samples: list[dict[str, Any]] = []
        for adapter, cap, bodies in lateral_pairs(adapter_id, cap_id, centre):
            counts["geometryCentreCovering"] += 1
            touched = {c for b in bodies for c in b.buckets()}
            if not upright_bounds(demand.permission, touched):
                counts["strictMaterialRejected"] += 1
                if len(diagnostic_samples) < 3:
                    diagnostic_samples.append(
                        {
                            "adapterTranslationLdu": adapter.pose.translation,
                            "adapterRotation": adapter.pose.rotation,
                            "capTranslationLdu": cap.pose.translation,
                            "forbiddenBodyCells": sorted(
                                cell
                                for cell in touched
                                if not upright_bounds(demand.permission, {cell})
                            ),
                            "candidateReceiverLdu": adapter.pose.point(
                                ADAPTERS[adapter_id].upright_receivers[0]
                            ),
                        }
                    )
                continue
            counts["strictMaterialPass"] += 1
            owners = sorted({int(index.owners[c]) for c in touched} - {-1})
            if owners:
                counts["overlappingReservedCells"] += 1
            if any(index.placements[o].position.z == 0 for o in owners):
                counts["immutableGroundReservation"] += 1
            if adapter_id not in SUPPORTED_ADAPTERS or cap_id != "3005":
                counts["diagnosticOnly"] += 1
                continue
            record = assess_pair(
                args, index, foundation, demand, seed, palette, occupied, adapter, cap, bodies
            )
            counts[record["status"]] += 1
            probes.append({"bodiesLdu": bodies, "retainedReservationOwners": owners, **record})
        results[f"{adapter_id}/{cap_id}"] = {
            "counts": dict(counts),
            "strictTrials": probes,
            "sampleStrictRejections": diagnostic_samples,
        }
    return results


def transfer(args: argparse.Namespace) -> None:
    from scripts.v817_regional import transfer_study

    transfer_study(args)


def analytic(args: argparse.Namespace) -> None:
    from scripts.v817_regional import analytic_transfer

    analytic_transfer(args)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--studio", type=Path, default=Path("C:/Program Files/Studio 2.0"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--stage", choices=tuple(STAGES), help=argparse.SUPPRESS)
    args = parser.parse_args()
    args.source, args.studio, args.output = (
        x.resolve() for x in (args.source, args.studio, args.output)
    )
    args.width = 64
    args.baseline = ARCHIVES / "human-bust-64-v89"
    args.history = ARCHIVES / "human-bust-64-v87"
    args.adaptive = ARCHIVES / "human-bust-64-v812"
    args.previous = ARCHIVES / "human-bust-64-v815"
    args.diagnostic = ARCHIVES / "human-bust-64-v816"
    if any(
        args.output == path or path in args.output.parents or args.output in path.parents
        for path in (
            args.baseline,
            args.history,
            args.adaptive,
            args.previous,
            args.diagnostic,
            args.source,
            args.studio,
        )
    ):
        parser.error("Output must be separate from frozen inputs.")
    state_path = args.output / "run-state.json"
    actions = {
        "reference": preflight,
        "freeze": freeze,
        "study": study,
        "transfer": transfer,
        "analytic": analytic,
    }
    if args.stage:
        if _json(state_path)["stages"].get(args.stage, {}).get("status") != "running":
            parser.error("Run this stage through the supervisor.")
        started = monotonic()
        try:
            actions[args.stage](args)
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
    if any(args.output.iterdir()):
        parser.error("Use an empty output directory to preserve earlier experiments.")
    state: dict[str, Any] = {
        "status": "running",
        "selected": "V8.9",
        "stages": {},
        "stageWallLimitsSeconds": STAGES,
        "stagePeakMemoryCheckpointBytes": PEAK_MEMORY_LIMIT,
    }
    for stage, timeout in STAGES.items():
        state["stages"][stage] = {"status": "running"}
        _write(state_path, state)
        with (args.output / f"{stage}.log").open("x", encoding="utf-8") as log:
            try:
                child = subprocess.run(
                    [
                        sys.executable,
                        "-B",
                        "-m",
                        "scripts.run_geometry_first_v817",
                        str(args.source),
                        "--studio",
                        str(args.studio),
                        "--output",
                        str(args.output),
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
                status = "stage deadline reached"
        resources = args.output / f"{stage}-resources.json"
        state["stages"][stage] = {
            "status": status,
            **(_json(resources) if resources.exists() else {}),
        }
        _write(state_path, state)
        if status != "passed":
            break
    state["status"] = (
        "finished"
        if len(state["stages"]) == len(STAGES)
        and all(s["status"] == "passed" for s in state["stages"].values())
        else "partial"
    )
    _write(state_path, state)
    manifest = args.output / "artifact-manifest.json"
    _write(
        manifest,
        {
            p.relative_to(args.output).as_posix(): {"bytes": p.stat().st_size, "sha256": digest(p)}
            for p in sorted(args.output.rglob("*"))
            if p.is_file() and p != manifest and p.suffix != ".tmp"
        },
    )
    return 0 if state["status"] == "finished" else 1


if __name__ == "__main__":
    raise SystemExit(main())
