"""Run V8.10 offline against the saved V8.9 bust and its immutable references."""

import argparse
import json
import subprocess
import sys
from collections import Counter
from dataclasses import asdict, replace
from hashlib import sha256
from itertools import combinations, islice
from pathlib import Path
from time import monotonic
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

from app.conversion.geometry_first_v8 import CELL_MM
from app.conversion.v8_outputs import model_export, voxel_surface
from app.conversion.v8_visuals import Frame, frame_lighting, shade
from app.conversion.v83_mechanics import AssemblyIndex, body_overlap
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY
from app.conversion.v83_surface import capture, delta_e, lab
from app.conversion.v84_reconstruction import pose_record
from app.conversion.v85_foundation import FOUNDATION_HEIGHT, Foundation, lift, validate_foundation
from app.conversion.v85_inspection import placement_colours
from app.conversion.v86_inspection import fidelity
from app.conversion.v86_run import _grid_bounds
from app.conversion.v87_refinement import RepairMasks, _placement
from app.conversion.v87_run import _metric_summary, _saved_placements
from app.conversion.v88_migration import SOURCE_SHA256
from app.conversion.v88_pose import adapt_legacy
from app.conversion.v88_regional import Option, _offset_options
from app.conversion.v89_experiment import BoundaryDiagnostics, Study, evaluate, run_region
from app.conversion.v89_measurements import measure_physical, region_changes
from app.conversion.v810_reconstruction import (
    ADDITIONAL_VISUAL_PARTS,
    CONSTRAINTS,
    EXTERIOR_BEAM,
    MAX_DIAGNOSTIC_PER_REPERTOIRE,
    MAX_FROZEN_TRIALS,
    MAX_PLANS,
    MAX_REMOVED,
    Exterior,
    anchor_plans,
    candidate_record,
    constraints,
    diagnostic_stock,
    exterior_options,
    exterior_triangles,
    regional_plans,
)
from app.conversion.v810_surface import (
    ADDITIONAL_PART_COST_MM,
    CAVITY_CELL_COST_MM,
    CURVATURE_WEIGHT,
    DISTANCE_WEIGHT,
    MAX_DISTANCE_PAIRS,
    MAX_LOCAL_TRIANGLES,
    NORMAL_WEIGHT_MM,
    RAY_MISMATCH_WEIGHT,
    SUPPORT_PART_COST_MM,
    WINDOW,
    Region,
    SurfaceWindow,
    authored_world,
    bounds,
    crop_triangles,
    freeze_regions,
    intersects_window,
    region_camera,
)
from scripts.run_geometry_first_v88 import _canonical, _json, _write
from scripts.v89_principal import _authentic_visual, _ground_interfaces, _passes
from scripts.v810_reporting import placement_diagram, summarize_constraints

ROOT = Path(__file__).resolve().parents[2]
STAGES = {"baseline": 100, "regions": 260, "principal": 190}
WHOLE_SECONDS = 550
HISTORICAL_REGIONS = 4
HOLDOUT_REGIONS = 6
PRINCIPAL_MIN_GAIN = 0.10
PRINCIPAL_MIN_REGIONS = 2
PRINCIPAL_TRIALS = 3


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        from hashlib import file_digest

        return file_digest(stream, "sha256").hexdigest()


def load_study(args: argparse.Namespace) -> tuple[Study, Foundation]:
    source = args.source.read_bytes()
    if sha256(source).hexdigest() != SOURCE_SHA256:
        raise ValueError("Original source SHA-256 differs from the frozen bust.")
    canonical = _json(args.baseline / "canonical-lego-model.json")
    state = _json(args.history / "run-state.json")
    state["subjectParts"] = canonical["partCount"] - state["foundationParts"]
    study = Study.load(source, args.history, state, canonical)
    with np.load(args.history / "material-classes.npz", allow_pickle=False) as archive:
        foundation = Foundation(study.foundation, archive["foundation_permission"], {}, 0)
    return study, foundation


def baseline(args: argparse.Namespace) -> None:
    paths = _json(args.baseline / "artifact-manifest.json")
    for name, row in paths.items():
        path = args.baseline / name
        if path.stat().st_size != row["bytes"] or digest(path) != row["sha256"]:
            raise ValueError(f"V8.9 artifact does not match its manifest: {name}")
    study, foundation = load_study(args)
    canonical = _json(args.baseline / "canonical-lego-model.json")
    previous = _json(args.history / "canonical-lego-model.json")
    count = len(study.foundation)
    if canonical["placements"][-count:] != previous["placements"][-count:]:
        raise ValueError("V8.9 historical foundation pose, order or colour changed.")
    final, mechanical, foundation_checks = validate_foundation(
        study.index, foundation, study.part_cap
    )
    historical_placements = tuple(
        lift(p, -FOUNDATION_HEIGHT) for p in _saved_placements(previous)[:-count]
    )
    historical_index = AssemblyIndex.build(
        historical_placements, study.index.allowed, expanded=True
    )
    engagements = _ground_interfaces(study.index, foundation)
    if engagements != _ground_interfaces(historical_index, foundation):
        raise ValueError("V8.9 historical foundation engagement coordinates changed.")
    physically_saved = _json(args.baseline / "canonical-physical-poses.json")
    poses = tuple(
        adapt_legacy(p, row["colorId"])
        for p, row in zip(final, canonical["placements"], strict=True)
    )
    if (
        json.loads(json.dumps(_canonical(poses, True)["placements"]))
        != physically_saved["placements"]
    ):
        raise ValueError("Saved physical poses differ from serialized authored placements.")
    ldraw = (args.baseline / "model.ldr").read_text(encoding="utf-8").splitlines()
    if [row for row in ldraw if row.startswith("1 ")] != [p.type_one() for p in poses]:
        raise ValueError("Saved exact physical poses differ from the LDraw assembly.")
    inventory = _json(args.baseline / "parts-list.json")
    if Counter((p.part_id, p.color_id) for p in poses) != {
        (row["partId"], row["colorId"]): row["quantity"] for row in inventory["parts"]
    }:
        raise ValueError("Saved inventory differs from the physical placements.")
    occupancy = mechanical.occupancy[:, :, FOUNDATION_HEIGHT:]
    cavity = int((occupancy & study.masks.hollow & ~study.masks.baseline_occupied).sum())
    protected = int((occupancy & study.protected).sum())
    saved_material = _json(args.baseline / "material-accounting.json")
    saved_mechanics = _json(args.baseline / "mechanical-validation.json")
    physical = measure_physical(study.subject, study.index.allowed.shape)
    if (
        (len(final), len(study.subject), count, study.part_cap, len(engagements))
        != (7507, 6908, 599, 10000, saved_mechanics["exactFoundationEngagements"])
        or protected != 0
        or cavity != 0
        or foundation_checks["interfaceEdges"] != 880
        or mechanical.components != 1
        or physical != saved_material["subjectSelectedPhysicalBodies"]
        or tuple(study.index.allowed.shape) != (64, 64, 160)
    ):
        raise ValueError("V8.9 reconstruction differs from the frozen baseline.")
    discrete = voxel_surface(study.index.allowed, study.max_preview_triangles)
    measurements = {
        name: fidelity(study.source, study.subject, evidence, discrete)
        for name, evidence in (("head", study.head), ("full", study.full))
    }
    saved = _json(args.baseline / "principal-fidelity-metrics.json")
    summaries = {name: _metric_summary(values) for name, values in measurements.items()}
    for name, summary in summaries.items():
        expected = saved["summary"]["v89"][name]
        if any(not np.isclose(v, expected[k], rtol=0, atol=1e-7) for k, v in summary.items()):
            raise ValueError(f"Recomputed {name} fidelity differs from the saved V8.9 checkpoint.")
    _write(
        args.output / "verified-v89-baseline.json",
        {
            "sourceSha256": SOURCE_SHA256,
            "verifiedV89ArtifactFiles": len(paths),
            "grid": study.index.allowed.shape,
            "widthMm": float(np.ptp(study.source.vertices_mm[:, 0])),
            "headWidthStuds": float(np.ptp(_head_vertices(study)[:, 0]) / CELL_MM[0]),
            "headRoiMm": study.roi.tolist(),
            "parts": len(final),
            "foundationParts": count,
            "subjectParts": len(study.subject),
            "partCap": study.part_cap,
            "remainingParts": study.part_cap - len(final),
            "mechanical": saved_mechanics,
            "material": saved_material,
            "recomputedAdditionalCavityCells": cavity,
            "recomputedProtectedOccupation": protected,
            "fidelitySummary": summaries,
            "fullPrecisionSavedFidelity": saved["v89"],
            "recomputedFrozenFidelity": measurements,
            "exportAudit": _json(args.baseline / "export-audit.json"),
            "historicalMaskSha256": {
                name: digest(args.history / name)
                for name in (
                    "material-classes.npz",
                    "assembly-occupancy.npz",
                    "boundary-evidence.npz",
                )
            },
        },
    )


def _head_vertices(study: Study) -> np.ndarray:
    points = study.source.vertices_mm
    return np.asarray(points[((points >= study.roi[0]) & (points <= study.roi[1])).all(axis=1)])


def _render(
    surface: SurfaceWindow, panels: list[tuple[str, np.ndarray, Frame]], target: Path
) -> None:
    scale = 5
    size = WINDOW * scale
    title_height = 25
    image = Image.new("RGB", (size * len(panels), size + title_height), "white")
    draw = ImageDraw.Draw(image)
    for i, (label, triangles, frame) in enumerate(panels):
        panel = shade(
            frame, frame_lighting(triangles, frame, surface.camera), np.array([149, 154, 160])
        )
        image.paste(panel.resize((size, size), Image.Resampling.NEAREST), (size * i, title_height))
        draw.text((size * i + 2, 6), label, fill="black")
    image.save(target)


def mechanism(
    study: Study,
    root: Path,
    region: Region,
    window: SurfaceWindow,
    source_face_ids: np.ndarray,
    output: Path,
    number: int,
) -> tuple[dict[str, Any], list[tuple[dict[str, Any], Option]]]:
    index = study.index
    box = bounds(region, index.allowed.shape)
    scene_bounds = box * CELL_MM
    slices = tuple(slice(a, b) for a, b in box.T)
    ids = sorted(set(np.unique(index.owners[slices]).tolist()) - {-1})
    local = {
        i: crop_triangles(
            authored_world(
                root, adapt_legacy(index.placements[i], index.placements[i].color_id or "ldraw:0")
            ),
            scene_bounds,
        )
        for i in ids
    }

    def context(removed: frozenset[int], additions: list[np.ndarray]) -> np.ndarray:
        return crop_triangles(
            np.concatenate(
                [
                    np.empty((0, 3, 3)),
                    *(mesh for i, mesh in local.items() if i not in removed),
                    *additions,
                ]
            ),
            scene_bounds,
        )

    def perceptual_colour(
        option: Option, additions: list[np.ndarray], frame: Frame
    ) -> float | None:
        shared = window.source.visible & frame.visible
        if study.source.appearance is None or not shared.any():
            return None
        rgb = study.source.appearance.sample(
            source_face_ids[window.source.face[shared]],
            window.source.weights[shared[window.source.visible]],
        )
        if rgb is None:
            return None
        retained = [i for i in local if i not in option.removed]
        colours = placement_colours(tuple(index.placements[i] for i in retained) + option.upright)
        rgb_rows = [tuple(row) for row in colours]
        offset_colours = {
            colour.color_id: colour.rgb for colour in REFINEMENT_COLORS_BY_KEY.values()
        }
        rgb_rows.extend(offset_colours[p.color_id] for p in option.offset)
        triangles = [*(local[i] for i in retained), *additions]
        face_rgb = np.concatenate(
            [
                np.tile(rgb_row, (int(intersects_window(mesh, scene_bounds).sum()), 1))
                for mesh, rgb_row in zip(triangles, rgb_rows, strict=True)
            ]
        )
        return float(delta_e(lab(rgb), lab(face_rgb[frame.face[shared]])).mean())

    original_mesh = context(frozenset(), [])
    original, original_frame = window.measure(original_mesh)
    original["matchedRayMeanCiede2000"] = perceptual_colour(
        Option("baseline", frozenset(), ()), [], original_frame
    )
    diagnostic: dict[str, list[dict[str, Any]]] = {}
    details: dict[str, list[tuple[float, Exterior, np.ndarray, Frame]]] = {}
    for repertoire in ("G1", "G2", "G3"):
        diagnostic[repertoire] = []
        details[repertoire] = []
        for exterior in islice(
            exterior_options(region.cell, repertoire), MAX_DIAGNOSTIC_PER_REPERTOIRE
        ):
            mesh = exterior_triangles(root, exterior)
            removed, material = diagnostic_stock(study, exterior, mesh)
            row: dict[str, Any] = {
                "classification": "geometry-only; no export or mechanical admission",
                "candidateExterior": [asdict(p) for p in exterior.physical()],
                "suggestedOffsetAttachment": [asdict(p) for p in exterior.offset_assembly],
                "removed": [pose_record(index.placements[i]) for i in sorted(removed)],
                "mechanicalVerification": (
                    "unverified orientation or part family"
                    if repertoire == "G3"
                    else "reviewed only with the exact jumper assembly"
                    if exterior.offset_assembly
                    else "reviewed upright part; attachment not evaluated in isolation"
                ),
                "historicalPermission": material["protectedCellsTouched"] == 0,
                "additionalParts": len(exterior.physical()) - len(removed),
                **material,
            }
            if len(removed) <= MAX_REMOVED and material["intrinsicBodyClearance"]:
                assembly = context(removed, [mesh])
                metrics, frame = window.measure(assembly, added=row["additionalParts"])
                row["metrics"] = metrics
                details[repertoire].append((metrics["scoreMm"], exterior, assembly, frame))
            else:
                row["metrics"] = None
            diagnostic[repertoire].append(row)
        details[repertoire].sort(key=lambda item: item[0])
    # Mechanically reviewed candidates are scored before support stock is generated.
    beam = sorted(
        (item for k in ("G1", "G2") for item in details[k] if item[1].upright),
        key=lambda item: item[0],
    )[:EXTERIOR_BEAM]
    primaries = [value[1] for value in beam]
    for a, b in combinations([p.upright[0] for p in primaries], 2):
        if not body_overlap(a, b):
            primaries.append(Exterior("G2", (a, b)))
            break
    # B starts from a larger grid-stock footprint. C uses exterior ranking
    # first. D solves the exact reviewed jumper geometry from a proposed cap.
    stock_order = list(exterior_options(region.cell, "G1"))
    stock_order.sort(
        key=lambda part: (
            part.upright[0].brick_type.height_plates == 1,
            part.upright[0].brick_type.length_studs == 1,
        )
    )
    mixed_order = [v[1] for v in details["G2"] if v[1].offset_assembly][:EXTERIOR_BEAM]
    control, a_options = run_region(study, region.cell, region.missing, expanded=True)
    arms: dict[str, Any] = {}
    proposals: list[tuple[dict[str, Any], Option]] = []
    panels = [
        ("Original source", window.triangles, window.source),
        ("V8.9", original_mesh, original_frame),
    ]
    display = min(
        (item for rows in details.values() for item in rows),
        key=lambda item: item[0],
        default=None,
    )
    if display:
        panels.append((f"{display[1].family} geometry only", display[2], display[3]))
    best_panel: tuple[float, np.ndarray, Frame] | None = None
    for arm, order in (("A", []), ("B", stock_order), ("C", primaries), ("D", mixed_order)):
        generated = []
        pool: list[tuple[Option, int, dict[str, Any]]] = []
        if arm == "A":
            pool = [(opt, 0, constraints(study, opt)) for opt in a_options]
        else:
            enumerators = [
                iter(anchor_plans(study, p, box) if arm == "D" else regional_plans(study, p, box))
                for p in order
            ]
            # Round-robin gives each surface hypothesis a chance before spending
            # the remaining work on a single support/retile route.
            seen = set()
            while enumerators and len(generated) < MAX_PLANS:
                remaining = []
                for routes in enumerators:
                    if len(generated) >= MAX_PLANS:
                        break
                    item = next(routes, None)
                    if item is None:
                        continue
                    remaining.append(routes)
                    option, support = item
                    key = (option.removed, frozenset(option.upright), option.offset)
                    if not option.upright or key in seen:
                        generated.append(
                            {"generation": option.method if not option.upright else "duplicate"}
                        )
                        continue
                    seen.add(key)
                    review = constraints(study, option)
                    generated.append(
                        {**candidate_record(study, option), **review, "supportParts": support}
                    )
                    if review["strictlyFeasible"]:
                        pool.append((option, support, review))
                enumerators = remaining
        scored = []
        # Keep 3 historical ray evaluations per arm. For C/D the order
        # preserves the exterior beam rank, then local support order.
        for option, support, review in pool[:MAX_FROZEN_TRIALS]:
            if not review["strictlyFeasible"]:
                continue
            record = candidate_record(study, option)
            added = [
                authored_world(root, adapt_legacy(p, p.color_id or "ldraw:0"))
                for p in option.upright
            ]
            added.extend(authored_world(root, p) for p in option.offset)
            mesh = context(option.removed, added)
            metric, frame = window.measure(
                mesh,
                added=record["additionalParts"],
                support=support,
                cavity=review["newCavityCells"],
            )
            metric["matchedRayMeanCiede2000"] = perceptual_colour(option, added, frame)
            frozen = evaluate(study, option)
            depth = original["frozenCameraDepthLossMmRays"]
            score = original["scoreMm"]
            relative = (depth - metric["frozenCameraDepthLossMmRays"]) / depth if depth else 0.0
            row = {
                **record,
                **review,
                "metrics": metric,
                "historicalFrozenTrial": frozen,
                "regionalDepthGainFraction": relative,
                "regionObjectiveGainMm": score - metric["scoreMm"],
            }
            scored.append(row)
            if best_panel is None or metric["scoreMm"] < best_panel[0]:
                best_panel = (metric["scoreMm"], mesh, frame)
            if (
                arm in {"B", "C"}
                and not option.offset
                and frozen["passesFrozenGates"]
                and relative >= PRINCIPAL_MIN_GAIN
                and row["regionObjectiveGainMm"] > 0
            ):
                proposals.append((row, option))
        arms[arm] = {
            "operations": control["generatedOperations"] if arm == "A" else len(generated),
            "legacyControl": control if arm == "A" else None,
            "candidateDiagnostics": generated,
            "strictlyFeasible": control["combinedPasses"] if arm == "A" else len(pool),
            "scored": scored,
        }
    if best_panel:
        panels.append(("Best local trial", best_panel[1], best_panel[2]))
    _render(window, panels, output / f"region-{number:02d}.png")
    best = {}
    for repertoire, rows in diagnostic.items():
        measured = [row for row in rows if row["metrics"] is not None]

        def best_row(candidates: list[dict[str, Any]]) -> dict[str, Any] | None:
            return min(candidates, key=lambda item: item["metrics"]["scoreMm"], default=None)

        best[repertoire] = {
            "bestIsolatedRepertoireCandidate": best_row(measured),
            "bestHistoricalPermissionCandidate": best_row(
                [row for row in measured if row["historicalPermission"]]
            ),
        }
    return {
        "region": asdict(region),
        "windowBoundsMm": scene_bounds.tolist(),
        "baseline": original,
        "geometryOnly": diagnostic,
        "bestByNewRepertoire": best,
        "arms": arms,
        "sourceSamplePointsMm": window.samples.tolist(),
        "camera": {
            **asdict(window.camera),
            "center": window.camera.center.tolist(),
            "basis": window.camera.basis.tolist(),
            "clip_mm": scene_bounds.tolist(),
        },
    }, proposals


def regional(args: argparse.Namespace) -> None:
    study, _ = load_study(args)
    original = _json(args.baseline / "region-selection.json")
    selections = freeze_regions(
        study, original["historical"][:HISTORICAL_REGIONS], original["holdout"][:HOLDOUT_REGIONS]
    )
    _write(
        args.output / "frozen-regions.json",
        {
            "sourceSha256": SOURCE_SHA256,
            "regions": [asdict(r) for r in selections],
            "historicalSelection": "first archived distinct high-error seeds",
            "holdoutSelection": "first archived holdout seeds, with unchanged parameters",
            "rayWindowsUseHistoricalPixelCenters": True,
            "operationCeilings": {
                "constructionAttemptsPerMechanicalArm": MAX_PLANS,
                "historicalFidelityTrialsPerMechanicalArm": MAX_FROZEN_TRIALS,
                "newCandidatesPerGeometricRepertoire": MAX_DIAGNOSTIC_PER_REPERTOIRE,
                "maxRemovedStockParts": MAX_REMOVED,
                "beamWidth": EXTERIOR_BEAM,
                "maxTrianglesPerLocalFrame": MAX_LOCAL_TRIANGLES,
                "maxDistancePairsPerDirection": MAX_DISTANCE_PAIRS,
            },
            "objectiveWeights": {
                "distance": DISTANCE_WEIGHT,
                "normal": NORMAL_WEIGHT_MM,
                "curvature": CURVATURE_WEIGHT,
                "additionalPart": ADDITIONAL_PART_COST_MM,
                "supportPart": SUPPORT_PART_COST_MM,
                "cavityCell": CAVITY_CELL_COST_MM,
                "rayMismatch": RAY_MISMATCH_WEIGHT,
            },
            "principalGate": {
                "minimumRelativeRegionalDepthGain": PRINCIPAL_MIN_GAIN,
                "minimumIndependentRegionsPerCohort": PRINCIPAL_MIN_REGIONS,
                "maximumWholeAssemblyTrials": PRINCIPAL_TRIALS,
            },
        },
    )
    topology = BoundaryDiagnostics(study.source)
    centers = np.asarray([r.cell for r in selections]) * CELL_MM + np.asarray(CELL_MM) / 2
    distances = topology.defect_distance(centers)
    _write(
        args.output / "source-confidence.json",
        {
            "representation": "multi-view crossing evidence and unsigned topology distance",
            "originalWatertight": study.source.watertight,
            "topology": topology.defect_counts,
            "certificate": topology.certificate,
            "sourceRepairs": [],
            "materialExceptions": 0,
            "regionalEvidence": [
                {
                    "seed": r.cell,
                    "defectDistanceMm": float(distance) if np.isfinite(distance) else None,
                    "archiveClass": int(study.boundary["evidence_class"][study.lookup[r.cell]])
                    if r.cell in study.lookup
                    else None,
                    "normalDispersion": float(1 - np.linalg.norm(normals.mean(axis=0)))
                    if len(normals := study.samples(r.cell)[1])
                    else None,
                    "sourceSide": "unknown"
                    if topology.certified is None
                    else "certified source available",
                }
                for r, distance in zip(selections, distances, strict=True)
            ],
        },
    )
    _write(
        args.output / "diagnostic-part-metadata.json",
        {
            "visualOnly": [
                {
                    "ldrawId": key,
                    "source": f"part_geometry/ldraw_source/parts/{key}.dat",
                    "sourceSha256": digest(args.ldraw / "parts" / f"{key}.dat"),
                    "orientationVerified": False,
                    "mixedCollisionModelVerified": False,
                    "manufacturedColourAdmission": [],
                    "authenticTriangles": len(
                        exterior_triangles(
                            args.ldraw,
                            next(
                                p
                                for p in exterior_options((3, 3, 8), "G3")
                                if p.physical()[0].ldraw_id == key
                            ),
                        )
                    ),
                }
                for key in ADDITIONAL_VISUAL_PARTS
            ],
            "mechanicalAdmission": "existing V8.8 exact upright jumper pair only",
            "sidewaysAdmission": False,
        },
    )
    frozen_source = study.source.vertices_mm[study.source.faces]
    windows = []
    for region in selections:
        scene_bounds = bounds(region, study.index.allowed.shape) * CELL_MM
        face_ids = np.flatnonzero(intersects_window(frozen_source, scene_bounds))
        camera = region_camera(region, study.head.views[region.view], scene_bounds)
        windows.append((SurfaceWindow.build(camera, frozen_source[face_ids]), face_ids))
    _write(
        args.output / "frozen-sampling.json",
        [
            {
                "region": asdict(region),
                "samplePointsMm": window.samples.tolist(),
                "cameraCenterMm": window.camera.center.tolist(),
                "cameraBasis": window.camera.basis.tolist(),
                "pixelsPerMm": window.camera.pixels_per_mm,
                "size": window.camera.size,
                "boundsMm": window.camera.clip_mm.tolist(),
                "sourceFaceIds": face_ids.tolist(),
            }
            for region, (window, face_ids) in zip(selections, windows, strict=True)
        ],
    )
    observations = []
    opportunities = []
    best_stock_example = None
    for number, (region, (window, face_ids)) in enumerate(zip(selections, windows, strict=True), 1):
        start = monotonic()
        row, proposals = mechanism(study, args.ldraw, region, window, face_ids, args.output, number)
        row["seconds"] = monotonic() - start
        _write(args.output / f"region-{number:02d}.json", row)
        passing = [item for item, _ in proposals]
        if passing:
            opportunities.append(
                {
                    "cohort": region.cohort,
                    "seed": region.cell,
                    "proposal": max(passing, key=lambda item: item["regionObjectiveGainMm"]),
                }
            )
        observations.append(summarize_region(row))
        for trial in row["arms"]["C"]["scored"]:
            if trial["removed"] and (
                best_stock_example is None
                or trial["regionObjectiveGainMm"] > best_stock_example[1]["regionObjectiveGainMm"]
            ):
                best_stock_example = (number, trial)
    gate = all(
        sum((entry["cohort"] == "holdout") == holdout for entry in opportunities)
        >= PRINCIPAL_MIN_REGIONS
        for holdout in (False, True)
    )
    _write(
        args.output / "regional-comparison.json",
        {
            "regions": observations,
            "principalGatePassed": gate,
            "principalOpportunities": opportunities,
        },
    )
    summarize_constraints(args.output, observations)
    if best_stock_example:
        number, trial = best_stock_example
        placement_diagram(
            args.output / "surface-first-stock-replacement.png",
            trial,
            caption=f"Bust region {number:02d} / locally tested upright stock",
        )
    anchor_fixture(study, args.output)


def anchor_fixture(study: Study, output: Path) -> None:
    allowed = np.ones((5, 5, 8), dtype=bool)
    index = AssemblyIndex.build(
        (
            _placement("3023", (1, 1, 0)),
            _placement("3024", (1, 1, 1)),
            _placement("3024", (2, 1, 1)),
        ),
        allowed,
        expanded=True,
    )
    empty = np.zeros_like(allowed)
    fixture = replace(
        study,
        index=index,
        protected=empty.copy(),
        masks=RepairMasks(empty, empty, empty, empty, index.owners >= 0),
    )
    offset = _offset_options((2, 1, 3))[0].offset
    exterior = Exterior("G2", geometry_only=(offset[-1],), offset_assembly=offset)
    candidates = anchor_plans(fixture, exterior, np.array([[0, 0, 1], [5, 5, 7]]))
    plan = next(plan for plan, _ in candidates if plan.removed == {1, 2})
    review = constraints(fixture, plan)
    if not review["strictlyFeasible"]:
        raise ValueError("The controlled anchor fixture no longer passes the reviewed contract.")
    record = {**candidate_record(fixture, plan), **review}
    _write(
        output / "anchor-reconstruction-fixture.json",
        {
            "classification": "controlled synthetic nominal engagement fixture",
            "before": [pose_record(part) for part in index.placements.values()],
            "transaction": record,
            "ldrawTypeOneForExactOffsetParts": [p.type_one() for p in plan.offset],
        },
    )
    placement_diagram(
        output / "anchor-reconstruction-fixture.png",
        record,
        caption="Synthetic fixture / two small plates replaced by one exact jumper anchor",
    )


def summarize_region(row: dict[str, Any]) -> dict[str, Any]:
    baseline_score = row["baseline"]["scoreMm"]
    arms = {}
    independent: Counter[str] = Counter()
    cumulative: Counter[str] = Counter()
    for arm, result in row["arms"].items():
        evaluated = result["scored"]
        best = min(evaluated, key=lambda item: item["metrics"]["scoreMm"], default=None)
        checked = [
            candidate for candidate in result["candidateDiagnostics"] if "independent" in candidate
        ]
        for candidate in checked:
            pass_so_far = True
            for stage, verdict in candidate["independent"].items():
                if verdict is False:
                    independent[stage] += 1
                pass_so_far = pass_so_far and verdict is True
                if pass_so_far:
                    cumulative[stage] += 1
        arms[arm] = {
            "operations": result["operations"],
            "feasible": result["strictlyFeasible"],
            "evaluated": len(evaluated),
            "frozenPasses": sum(
                item["historicalFrozenTrial"]["passesFrozenGates"] for item in evaluated
            ),
            "best": best["metrics"] if best else None,
            "bestGainMm": baseline_score - best["metrics"]["scoreMm"] if best else None,
            "bestRelativeDepthGain": best["regionalDepthGainFraction"] if best else None,
            "anchorPlansWithBothReceiversAndCap": sum(
                len(evidence["engagements"]) >= 3 and not evidence["unsupported_receivers"]
                for candidate in checked
                if (evidence := candidate["mixedNominalEvidence"])
            ),
        }
    geometric = {}
    for repertoire, candidates in row["bestByNewRepertoire"].items():
        for category, result in candidates.items():
            if result is None:
                candidate = None
            else:
                candidate = {
                    "metrics": result["metrics"],
                    "candidateExterior": result["candidateExterior"],
                }
            geometric.setdefault(repertoire, {})[category] = candidate
    return {
        "region": row["region"],
        "baseline": row["baseline"],
        "geometric": geometric,
        "arms": arms,
        "constraintOrder": CONSTRAINTS,
        "independentFailures": dict(independent),
        "cumulativePasses": dict(cumulative),
        "seconds": row["seconds"],
        "integratedCandidate": None,
    }


def preserve_checkpoint(path: Path, candidate: dict[str, Any]) -> None:
    if path.is_file():
        current = _json(path)
        if current["sourceSha256"] != candidate["sourceSha256"]:
            raise ValueError("Checkpoint source differs from the frozen source.")
        key = "normalizedDepthPercent"
        if current["summary"]["head"][key] <= candidate["summary"]["head"][key]:
            return
    _write(path, candidate)


def principal(args: argparse.Namespace) -> None:
    regional_result = _json(args.output / "regional-comparison.json")
    if not regional_result["principalGatePassed"]:
        _write(
            args.output / "principal-result.json",
            {
                "selectedAssembly": "V8.9",
                "executed": False,
                "reason": "Regional evidence did not meet the frozen replication gate.",
            },
        )
        return
    from app.conversion.v83_surface import apply_colour, choose
    from app.conversion.v85_inspection import save_inspection_sheet
    from app.conversion.v86_inspection import select_faces
    from app.conversion.v87_inspection import comparison, error_sheet

    study, foundation = load_study(args)
    saved = _json(args.output / "verified-v89-baseline.json")
    initial_links = _ground_interfaces(study.index, foundation)
    full_bounds = _grid_bounds(study.index.allowed.shape)
    discrete = voxel_surface(study.index.allowed, study.max_preview_triangles)
    trials = []
    best = None
    ordered = sorted(
        regional_result["principalOpportunities"],
        key=lambda item: -item["proposal"]["regionObjectiveGainMm"],
    )
    # Whole-assembly trials are separate snapshots against the frozen V8.9
    # checkpoint. If several pass, retain the one with the best head score.
    for item in ordered[:PRINCIPAL_TRIALS]:
        record = item["proposal"]
        parts = tuple(
            apply_colour(
                _placement(row["partId"], tuple(row["position"]), row["rotation"]),
                REFINEMENT_COLORS_BY_KEY[row["colour"]],
            )
            for row in record["upright"]
        )
        option = Option(record["method"], frozenset(record["placementIdsRemoved"]), parts)
        trial = AssemblyIndex.build(study.subject, study.index.allowed, expanded=True)
        if not constraints(study, option)["strictlyFeasible"] or trial.replace(
            set(option.removed), option.upright, study.subject_cap
        ):
            trials.append({"seed": item["seed"], "outcome": "regional replay did not pass"})
            continue
        try:
            final, mechanical, checks = validate_foundation(trial, foundation, study.part_cap)
        except ValueError as failure:
            trials.append(
                {
                    "seed": item["seed"],
                    "outcome": "whole mechanical rejection",
                    "detail": str(failure),
                }
            )
            continue
        occupied = mechanical.occupancy[:, :, FOUNDATION_HEIGHT:]
        if (
            checks["interfaceEdges"] != 880
            or _ground_interfaces(trial, foundation) != initial_links
            or (occupied & study.protected).any()
            or (occupied & study.masks.hollow & (study.index.owners < 0)).any()
        ):
            trials.append(
                {"seed": item["seed"], "outcome": "whole mechanical or material rejection"}
            )
            continue
        subject = tuple(trial.placements.values())
        full = capture(study.source, subject, full_bounds, reference=study.full.views)
        head = capture(study.source, subject, study.roi, clip=True, reference=study.head.views)
        new_indexes = [i for i, part in enumerate(subject) if part in option.upright]
        samples = full.samples.for_parts(len(subject))
        recoloured = list(subject)
        for i in new_indexes:
            if len(samples[i]):
                recoloured[i] = apply_colour(
                    subject[i], choose(subject[i], samples[i], full.samples).color
                )
        subject = tuple(recoloured)
        measured = {
            name: fidelity(study.source, subject, evidence, discrete)
            for name, evidence in (("full", full), ("head", head))
        }
        summary = {name: _metric_summary(m) for name, m in measured.items()}
        passed = _passes(saved["fidelitySummary"], summary)
        trials.append(
            {
                "seed": item["seed"],
                "outcome": "passed" if passed else "fidelity rejection",
                "summary": summary,
            }
        )
        if passed and (
            best is None
            or summary["head"]["normalizedDepthPercent"] < best[0]["head"]["normalizedDepthPercent"]
        ):
            final = (*[lift(p, FOUNDATION_HEIGHT) for p in subject], *study.foundation)
            best = (summary, final, mechanical, checks, occupied, head, full, measured, item)
            preserve_checkpoint(
                args.output / "principal-checkpoint.json",
                {
                    "status": "passed whole-assembly gates pending export",
                    "sourceSha256": SOURCE_SHA256,
                    "summary": summary,
                    "region": item["seed"],
                    "placements": [pose_record(p) for p in final],
                },
            )
    if best is None:
        _write(
            args.output / "principal-result.json",
            {"selectedAssembly": "V8.9", "executed": True, "trials": trials},
        )
        return
    summary, final, mechanical, checks, occupied, head, full, measured, item = best
    canonical, inventory, ldraw = model_export(
        study.source,
        SOURCE_SHA256,
        final,
        mechanical,
        study.part_cap,
        len(trials),
        "incomplete",
        refined=True,
    )
    canonical["metadata"]["algorithmVersion"] = "geometry-first-v8.10"
    colors = [row["colorId"] for row in canonical["placements"]]
    physical = tuple(adapt_legacy(p, color) for p, color in zip(final, colors, strict=True))
    physical_document = _canonical(physical, True)
    physical_document.update(
        algorithmVersion="geometry-first-v8.10",
        sourceSha256=SOURCE_SHA256,
        subjectParts=len(final) - len(study.foundation),
        foundationParts=len(study.foundation),
    )
    if [line for line in ldraw.splitlines() if line.startswith("1 ")] != [
        p.type_one() for p in physical
    ]:
        raise ValueError("V8.10 export LDraw rows differ from canonical exact poses.")
    if Counter((p.part_id, p.color_id) for p in physical) != {
        (row["partId"], row["colorId"]): row["quantity"] for row in inventory["parts"]
    }:
        raise ValueError("V8.10 inventory differs from canonical exact poses.")
    _write(args.output / "canonical-lego-model.json", canonical)
    _write(args.output / "canonical-physical-poses.json", physical_document)
    _write(args.output / "parts-list.json", inventory)
    (args.output / "model.ldr").write_text(
        ldraw.replace("Geometry-first V8 (", "Geometry-first V8.10 (", 1), encoding="utf-8"
    )
    visual, audit = _authentic_visual(
        final, args.ldraw, args.output / "actual-assembly.glb", colour_ids=colors
    )
    _write(args.output / "export-audit.json", audit)
    _write(
        args.output / "mechanical-validation.json",
        {
            **{key: value for key, value in asdict(mechanical).items() if key != "occupancy"},
            **checks,
            "stability": "unevaluated",
            "exactFoundationEngagements": len(initial_links),
        },
    )
    _write(
        args.output / "material-accounting.json",
        {
            "protectedCells": int((occupied & study.protected).sum()),
            "retainedCavityCells": int((study.masks.hollow & ~occupied).sum()),
            "additionalCavityCells": int(
                (study.masks.hollow & occupied & (study.index.owners < 0)).sum()
            ),
            "uncoveredShellCells": int((study.masks.shell & ~occupied).sum()),
            "uncoveredReinforcementCells": int((study.masks.reinforcement & ~occupied).sum()),
            "physicalBodies": measure_physical(
                tuple(lift(p, -FOUNDATION_HEIGHT) for p in final[: -len(study.foundation)]),
                occupied.shape,
            ),
        },
    )
    _write(
        args.output / "fidelity-metrics.json",
        {
            "v89": saved["fullPrecisionSavedFidelity"],
            "v810": measured,
            "summary": summary,
            "spatialError": {
                "head": region_changes(study.head, head),
                "full": region_changes(study.full, full),
            },
        },
    )
    error_sheet(args.output / "continuous-head-error.png", study.head.views, head.views)
    from app.conversion.v86_inspection import VIEWS

    shift = FOUNDATION_HEIGHT * CELL_MM[2]
    pairs = []
    for label, directory in (("V8.7", args.history), ("V8.9", args.baseline)):
        archived = _json(directory / "canonical-lego-model.json")
        old = _saved_placements(archived)
        old_visual, _ = _authentic_visual(
            old, args.ldraw, None, colour_ids=[row["colorId"] for row in archived["placements"]]
        )
        pairs.append((label, old_visual, old))
    pairs.append(("V8.10", visual, final))
    panels = [
        (
            name,
            select_faces(mesh, np.ones(len(mesh.triangles), dtype=bool), elevation_mm=shift),
            placement_colours(parts),
        )
        for name, mesh, parts in pairs
    ]
    comparison(args.output / "head-colour.png", study.source, panels, study.roi, clip=True)
    comparison(
        args.output / "head-monochromatic.png",
        study.source,
        panels,
        study.roi,
        clip=True,
        monochrome=True,
    )
    sculpture_bounds = full_bounds.copy()
    sculpture_bounds[0, 2] -= shift
    comparison(args.output / "full-sculpture.png", study.source, panels, sculpture_bounds)
    center = (np.asarray(item["seed"]) + 0.5) * CELL_MM
    closeup = np.stack((center - np.asarray((20, 20, 13)), center + np.asarray((20, 20, 13))))
    comparison(args.output / "selected-region.png", study.source, panels, closeup, clip=True)
    cut = int(np.argmax(study.masks.hollow.sum(axis=(0, 2))))
    keep = np.asarray([p.position.y >= cut for p in final])
    save_inspection_sheet(
        args.output / "interior-cutaway.png",
        [
            (
                "V8.10 interior",
                select_faces(visual, keep[visual.part_indices]),
                placement_colours(final),
            )
        ],
        full_bounds,
        VIEWS,
    )
    _write(
        args.output / "principal-result.json",
        {
            "selectedAssembly": "V8.10",
            "executed": True,
            "trials": trials,
            "parts": len(final),
            "selectedSeed": item["seed"],
        },
    )


def manifest(output: Path) -> None:
    _write(
        output / "artifact-manifest.json",
        {
            path.name: {"bytes": path.stat().st_size, "sha256": digest(path)}
            for path in sorted(output.iterdir())
            if path.is_file()
            and path.suffix not in {".tmp"}
            and path.name != "artifact-manifest.json"
        },
    )


def _linux_peak_working_set(status_path: Path = Path("/proc/self/status")) -> int | None:
    """Return this process image's Linux peak RSS from procfs, in bytes."""
    try:
        status = status_path.read_text(encoding="utf-8")
    except OSError:
        return None

    for line in status.splitlines():
        name, separator, value = line.partition(":")
        if name != "VmHWM" or not separator:
            continue
        fields = value.split()
        if len(fields) != 2 or fields[1] != "kB":
            return None
        try:
            kilobytes = int(fields[0])
        except ValueError:
            return None
        return kilobytes * 1024 if kilobytes >= 0 else None
    return None


def _working_set() -> int | None:
    """Return a process-lifetime peak working set in bytes when available."""
    if sys.platform == "linux":
        # Procfs reports the current process image's high-water RSS. If it is
        # unavailable, retain the normalized getrusage fallback used elsewhere.
        procfs_peak = _linux_peak_working_set()
        if procfs_peak is not None:
            return procfs_peak
    if sys.platform != "win32":
        import resource

        factor = 1 if sys.platform == "darwin" else 1024
        return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * factor)
    import ctypes
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("faults", wintypes.DWORD),
            ("peak", ctypes.c_size_t),
            ("working", ctypes.c_size_t),
            *(("unused" + str(i), ctypes.c_size_t) for i in range(6)),
        ]

    counts = Counters()
    counts.cb = ctypes.sizeof(counts)
    return (
        int(counts.peak)
        if ctypes.windll.psapi.GetProcessMemoryInfo(
            wintypes.HANDLE(-1), ctypes.byref(counts), counts.cb
        )
        else None
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, default=ROOT / "artifacts/v8/human-bust-64-v89")
    parser.add_argument("--history", type=Path, default=ROOT / "artifacts/v8/human-bust-64-v87")
    parser.add_argument("--ldraw", type=Path, default=ROOT / "part_geometry/ldraw_source")
    parser.add_argument("--stage", choices=STAGES, help=argparse.SUPPRESS)
    args = parser.parse_args()
    args.output = args.output.resolve()
    artifacts = [p.resolve() for p in (args.baseline, args.history)]
    if any(
        args.output == p or p in args.output.parents or args.output in p.parents for p in artifacts
    ):
        parser.error("Output must be separate from all historical artifact directories.")
    if args.stage:
        {"baseline": baseline, "regions": regional, "principal": principal}[args.stage](args)
        _write(
            args.output / f"{args.stage}-resources.json", {"peakWorkingSetBytes": _working_set()}
        )
        return 0
    args.output.mkdir(parents=True, exist_ok=True)
    if any(args.output.iterdir()):
        parser.error("Use a new empty output directory to preserve past runs.")
    begin = monotonic()
    state: dict[str, Any] = {
        "selectedAssembly": "V8.9",
        "status": "running",
        "stageDeadlinesSeconds": STAGES,
        "wholeDeadlineSeconds": WHOLE_SECONDS,
        "stages": {},
    }
    _write(args.output / "run-state.json", state)
    for stage, seconds in STAGES.items():
        started = monotonic()
        state["stages"][stage] = {"status": "running"}
        _write(args.output / "run-state.json", state)
        with (args.output / f"{stage}.log").open("w", encoding="utf-8") as log:
            try:
                child = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "scripts.run_geometry_first_v810",
                        str(args.source),
                        "--output",
                        str(args.output),
                        "--baseline",
                        str(args.baseline),
                        "--history",
                        str(args.history),
                        "--ldraw",
                        str(args.ldraw),
                        "--stage",
                        stage,
                    ],
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    timeout=min(seconds, max(1, WHOLE_SECONDS - (started - begin))),
                    check=False,
                )
                status = "passed" if child.returncode == 0 else f"failed ({child.returncode})"
            except subprocess.TimeoutExpired:
                status = "deadline reached"
        state["stages"][stage] = {"status": status, "seconds": monotonic() - started}
        if status != "passed":
            break
    principal_result = args.output / "principal-result.json"
    state["status"] = "finished" if status == "passed" else "incomplete"
    if principal_result.is_file():
        state["selectedAssembly"] = _json(principal_result)["selectedAssembly"]
    state["seconds"] = monotonic() - begin
    _write(args.output / "run-state.json", state)
    manifest(args.output)
    return 0 if status == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
