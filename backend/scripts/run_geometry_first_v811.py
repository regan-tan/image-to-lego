"""Run the bounded V8.11 visibility experiment against immutable V8.9 and V8.10."""

import argparse
import json
import subprocess
import sys
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from time import monotonic
from typing import Any

import numpy as np

from app.conversion.geometry_first_v8 import CELL_MM
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY
from app.conversion.v83_surface import delta_e, lab
from app.conversion.v84_reconstruction import _ray_points
from app.conversion.v85_inspection import placement_colours
from app.conversion.v88_migration import SOURCE_SHA256
from app.conversion.v88_pose import MM_PER_LDU, adapt_legacy
from app.conversion.v88_regional import _offset_body
from app.conversion.v89_local import legacy_box
from app.conversion.v810_reconstruction import candidate_record, constraints, exterior_options
from app.conversion.v810_surface import (
    HALF_WINDOW,
    Region,
    SurfaceWindow,
    authored_world,
    bounds,
    crop_triangles,
    intersects_window,
    region_camera,
)
from app.conversion.v811_replay import (
    body_clips,
    enclosure,
    enclosure_clips,
    exact_boxes,
    independent_checks,
    inspect_material,
    map_probe,
    option_from_archive,
    physical,
    profile_clips,
)
from app.conversion.v811_visibility import (
    MAX_LOCAL_FACES,
    MAX_PAIR_TESTS,
    MAX_QUERY_POINTS,
    MAX_SOURCE_FACES,
    Limits,
    Visibility,
)
from scripts.run_geometry_first_v88 import _json, _write
from scripts.run_geometry_first_v810 import (
    ROOT,
    _working_set,
    baseline,
    digest,
    load_study,
    manifest,
    mechanism,
    summarize_region,
)
from scripts.v811_fixtures import calibration

STAGES = {"baseline": 110, "calibration": 10, "replay": 310}
MEMORY_BYTES = 850 * 1024**2
REGION_COUNT = 20
MIXED_COUNT = 98
FRESH_COUNT = 4
FRESH_STRIDE = 8
MAX_CANDIDATES = MIXED_COUNT + 5 * REGION_COUNT
MAX_FRESH_CANDIDATES = FRESH_COUNT * (96 + 5)
PRINCIPAL_GATE = {
    "minimumRegionalAuthoredDepthGainFraction": 0.10,
    "maximumLocalCiede2000Increase": 2.0,
    "maximumLocalNormalIncreaseDegrees": 3.0,
    "minimumHeadWholeAssemblyDepthGainFraction": 0.002,
    "maximumFullAssemblyDepthRegressionFraction": 0.0,
    "maximumWorstRegionDepthRegressionFraction": 0.02,
    "maximumGlobalCiede2000Increase": 0.25,
    "maximumGlobalNormalIncreaseDegrees": 1.0,
    "requiresMatchedVisibleImprovement": True,
    "requiresIndependentMaterialMechanicalAndExportAudit": True,
}


def overlap(a: np.ndarray, b: np.ndarray) -> bool:
    return bool(np.all(a[0] < b[1]) and np.all(b[0] < a[1]))


def fresh_regions(study: Any, old: list[Region], old_cells: list[list[int]]) -> list[Region]:
    shape = study.index.allowed.shape
    windows = [bounds(r, shape) for r in old]
    windows.extend(
        bounds(Region("", "", "", (0, 0), tuple(c), False, ()), shape) for c in old_cells
    )
    selected: list[Region] = []
    for name, view in study.head.views.items():
        for y in range(HALF_WINDOW, view.camera.size - HALF_WINDOW, FRESH_STRIDE):
            for x in range(HALF_WINDOW, view.camera.size - HALF_WINDOW, FRESH_STRIDE):
                if view.source.face[y, x] < 0:
                    continue
                p = _ray_points(view.source.depth, np.array([y]), np.array([x]), view)[0]
                cell = tuple(
                    np.floor((p - 1e-5 * view.camera.basis[2]) / CELL_MM).astype(int).tolist()
                )
                if any(a < 2 or a >= n for a, n in zip(cell, shape, strict=True)):
                    continue
                r = Region(
                    "fresh", "first unused visible grid sample", name, (y, x), cell, False, ()
                )
                box = bounds(r, shape)
                if any(overlap(box, previous) for previous in windows):
                    continue
                if any(
                    q.view == name
                    and max(abs(y - q.pixel[0]), abs(x - q.pixel[1])) <= 2 * HALF_WINDOW
                    for q in (*old, *selected)
                ):
                    continue
                selected.append(r)
                windows.append(box)
                if len(selected) == FRESH_COUNT:
                    return selected
                break
            else:
                continue
            break
    return selected


def examples(row: dict[str, Any]) -> list[tuple[str, int, dict[str, Any]]]:
    result = []
    for group, family, filter_fn in (
        ("G1", "upright rejected", lambda r: not r["historicalPermission"]),
        ("G1", "upright strict control", lambda r: r["historicalPermission"]),
        ("G2", "specialized rejected", lambda r: not r["historicalPermission"]),
        (
            "G3",
            "wing rejected",
            lambda r: (
                not r["historicalPermission"] and r["candidateExterior"][0]["part_id"] != "11477"
            ),
        ),
        (
            "G3",
            "sideways rejected",
            lambda r: (
                not r["historicalPermission"] and r["candidateExterior"][0]["part_id"] == "11477"
            ),
        ),
    ):
        eligible = [
            (i, r)
            for i, r in enumerate(row["geometryOnly"][group])
            if r["metrics"] and filter_fn(r)
        ]
        if eligible:
            ordinal, candidate = min(eligible, key=lambda pair: pair[1]["metrics"]["scoreMm"])
            result.append((family, ordinal, candidate))
    return result


def replay(args: argparse.Namespace) -> None:
    calibrated = _json(args.output / "analytic-permission-validation.json")["validated"]
    study, _ = load_study(args)
    src = Visibility(study.source.vertices_mm, study.source.scan_faces)
    archived = _json(args.archive / "artifact-manifest.json")
    files = [
        "constraint-attribution.json",
        "regional-comparison.json",
        "frozen-regions.json",
        "frozen-sampling.json",
        "source-confidence.json",
        "principal-result.json",
        *(f"region-{i:02d}.json" for i in range(1, REGION_COUNT + 1)),
    ]
    for name in files:
        if digest(args.archive / name) != archived[name]["sha256"]:
            raise ValueError(f"V8.10 archive verification failed: {name}")
    rows = [_json(args.archive / name) for name in files[-REGION_COUNT:]]
    frozen = _json(args.archive / "frozen-regions.json")
    sampling = _json(args.archive / "frozen-sampling.json")
    for row, region, sample in zip(rows, frozen["regions"], sampling, strict=True):
        if (
            row["region"] != region
            or sample["region"] != region
            or row["sourceSamplePointsMm"] != sample["samplePointsMm"]
        ):
            raise ValueError("V8.10 frozen archive disagrees with a regional record.")
    old = [Region(**r["region"]) for r in rows]
    prior = _json(args.baseline / "region-selection.json")
    earlier_cells = [cell for cohort in ("historical", "holdout") for cell, _ in prior[cohort]]
    fresh = fresh_regions(study, old, earlier_cells)
    triangles = study.source.vertices_mm[study.source.faces]
    prepared = []
    for r in fresh:
        box = bounds(r, study.index.allowed.shape) * CELL_MM
        ids = np.flatnonzero(intersects_window(triangles, box))
        window = SurfaceWindow.build(
            region_camera(r, study.head.views[r.view], box), triangles[ids]
        )
        prepared.append((r, window, ids))
    _write(
        args.output / "frozen-experiment.json",
        {
            "sourceSha256": SOURCE_SHA256,
            "historicalArchiveSha256": {name: archived[name]["sha256"] for name in files},
            "visibilityCaps": {
                "facePairTests": MAX_PAIR_TESTS,
                "queries": MAX_QUERY_POINTS,
                "localFaces": MAX_LOCAL_FACES,
                "sourceFaces": MAX_SOURCE_FACES,
                "archivedCandidates": MAX_CANDIDATES,
                "freshCandidates": MAX_FRESH_CANDIDATES,
                "workingSetBytes": MEMORY_BYTES,
            },
            "calibratedPolicy": asdict(Limits()) if calibrated else None,
            "principalGate": PRINCIPAL_GATE,
            "freshRequested": FRESH_COUNT,
            "earlierExcludedSeedCount": len(earlier_cells),
            "freshSearchLimitsFromV810": frozen["operationCeilings"],
            "fidelityObjectivesFromV810": frozen["objectiveWeights"],
            "fresh": [
                {
                    "region": asdict(r),
                    "camera": {
                        "centerMm": w.camera.center.tolist(),
                        "basis": w.camera.basis.tolist(),
                        "pixelsPerMm": w.camera.pixels_per_mm,
                        "size": w.camera.size,
                        "boundsMm": (bounds(r, study.index.allowed.shape) * CELL_MM).tolist(),
                    },
                    "sourceFaceIds": i.tolist(),
                    "sourceSamplePointsMm": w.samples.tolist(),
                }
                for r, w, i in prepared
            ],
        },
    )
    fresh_reports = []
    regions = old + fresh
    for i, (r, w, ids) in enumerate(prepared, REGION_COUNT + 1):
        started = monotonic()
        result, proposals = mechanism(study, args.ldraw, r, w, ids, args.output, i)
        result["seconds"] = monotonic() - started
        _write(args.output / f"region-{i:02d}.json", result)
        fresh_reports.append(
            {**summarize_region(result), "strictQualifiedProposals": len(proposals)}
        )
        rows.append(_json(args.output / f"region-{i:02d}.json"))
        sampling.append({"sourceFaceIds": ids.tolist()})
    allowed = study.index.allowed & ~study.protected
    matrix, comparison, confidence, ledger = [], [], [], []
    for number, row in enumerate(rows, 1):
        scene = np.asarray(row["windowBoundsMm"])
        visibility = src.neighborhood(scene)
        probes: dict[tuple[float, ...], dict[str, Any]] = {}
        region = regions[number - 1]
        ids = np.asarray(sampling[number - 1]["sourceFaceIds"])
        window = SurfaceWindow.build(
            region_camera(region, study.head.views[region.view], scene), triangles[ids]
        )
        sections = tuple(slice(int(a), int(b)) for a, b in bounds(region, allowed.shape).T)
        retained_ids = sorted(set(np.unique(study.index.owners[sections]).tolist()) - {-1})
        local = {
            i: crop_triangles(
                authored_world(
                    args.ldraw,
                    adapt_legacy(
                        study.index.placements[i], study.index.placements[i].color_id or "ldraw:0"
                    ),
                ),
                scene,
            )
            for i in retained_ids
        }
        original, original_frame = window.measure(np.concatenate(list(local.values())))
        archive_rows = [
            ("mixed", i, r)
            for i, r in enumerate(row["arms"]["D"]["candidateDiagnostics"])
            if r.get("mixedNominalEvidence") is not None
        ] + examples(row)
        region_results = []
        for family, ordinal, candidate in archive_rows:
            key = f"{number:02d}/{family}/{ordinal}"
            metrics = candidate.get("metrics")
            color_delta = None
            profile_volume = None
            if family == "mixed":
                option = option_from_archive(study, candidate)
                if json.loads(json.dumps(candidate_record(study, option))) != {
                    k: candidate[k] for k in candidate_record(study, option)
                }:
                    raise ValueError(f"Archived candidate identity changed: {key}")
                check = constraints(study, option)
                if (
                    check["independent"] != candidate["independent"]
                    or json.loads(json.dumps(check["mixedNominalEvidence"]))
                    != candidate["mixedNominalEvidence"]
                ):
                    raise ValueError(f"Archived constraints changed for {key}.")
                mechanical = independent_checks(study, option, check)
                matrix.append(
                    {"candidate": key, "archiveIndependent": candidate["independent"], **mechanical}
                )
                poses = (
                    tuple(adapt_legacy(p, p.color_id or "ldraw:0") for p in option.upright)
                    + option.offset
                )
                add = [crop_triangles(authored_world(args.ldraw, p), scene) for p in poses]
                kept = [i for i in local if i not in option.removed]
                parts = [*(local[i] for i in kept), *add]
                metrics, frame = window.measure(
                    np.concatenate(parts), added=candidate["additionalParts"]
                )
                shared = window.source.visible & frame.visible
                if study.source.appearance is not None and shared.any():
                    rgb = study.source.appearance.sample(
                        ids[window.source.face[shared]],
                        window.source.weights[shared[window.source.visible]],
                    )
                    if rgb is not None:
                        offset_colors = {
                            p.color_id: p.rgb for p in REFINEMENT_COLORS_BY_KEY.values()
                        }
                        colors = [
                            *placement_colours(
                                tuple(study.index.placements[i] for i in kept) + option.upright
                            ),
                            *(offset_colors[p.color_id] for p in option.offset),
                        ]
                        rgb_faces = np.concatenate(
                            [np.tile(c, (len(m), 1)) for c, m in zip(colors, parts, strict=True)]
                        )
                        measured = float(
                            delta_e(lab(rgb), lab(rgb_faces[frame.face[shared]])).mean()
                        )
                        metrics["matchedRayMeanCiede2000"] = measured
                        color_delta = measured - row["baseline"]["matchedRayMeanCiede2000"]
                new_excess = int(
                    (frame.visible & ~original_frame.visible & ~window.source.visible).sum()
                )
                boxes = exact_boxes(option)
                clips = body_clips(boxes, allowed)
                exact = len(boxes) == len(poses)
                if not exact:
                    specialized = [
                        clip
                        for p in option.upright
                        if p.brick_type.shape != "rectangular"
                        for clip in profile_clips(p, allowed)
                    ]
                    profile_volume = sum(float(np.prod(b[1] - b[0])) for _, b in clips) + sum(
                        volume for _, _, volume in specialized
                    )
                    clips.extend((c, b) for c, b, _ in specialized)
                a_pass = candidate["independent"]["historical material permission"]
                b_pass = not clips
                cavity = candidate["newCavityCells"]
            else:
                poses = tuple(map(physical, candidate["candidateExterior"]))
                a_pass = candidate["historicalPermission"]
                if family.startswith("upright"):
                    match = next(
                        e for e in exterior_options(region.cell, "G1") if e.physical() == poses
                    )
                    boxes = [legacy_box(p) for p in match.upright]
                    clips = body_clips(boxes, allowed)
                elif family == "specialized rejected":
                    match = next(
                        e for e in exterior_options(region.cell, "G2") if e.physical() == poses
                    )
                    boxes = [_offset_body(poses[0])] if match.offset_assembly else []
                    if boxes:
                        clips = body_clips(boxes, allowed)
                    else:
                        profile = profile_clips(match.upright[0], allowed)
                        profile_volume = sum(volume for _, _, volume in profile)
                        clips = [(c, b) for c, b, _ in profile]
                else:
                    boxes = []
                    mesh = np.concatenate([authored_world(args.ldraw, p) for p in poses])
                    clips = enclosure_clips(enclosure(mesh), allowed)
                exact = bool(boxes)
                # Unreviewed enclosures supply only an upper bound. Keep the
                # original strict classification unless a reviewed box was found.
                b_pass = not clips if exact or profile_volume is not None else a_pass
                cavity = candidate["newCavityCells"]
                new_excess = None
                mechanical = {
                    "nominalMechanicalPass": False,
                    "unevaluatedChecks": ["complete attachment and mechanical transaction"],
                }
                matrix.append({"candidate": key, **mechanical})
            touched_cells = {cell for cell, _ in clips}
            uncertain_archive = sum(
                cell not in study.lookup
                or not study.boundary["triangle_intersections"][study.lookup[cell]]
                for cell in touched_cells
            )
            protected = cavity > 0 or uncertain_archive > 0
            material = inspect_material(
                visibility,
                clips,
                exact,
                [np.asarray(b) * MM_PER_LDU for b in boxes],
                protected,
                new_excess,
                probes,
                profile_volume_mm3=profile_volume,
            )
            c_pass = b_pass or (
                calibrated and material["planarPolicyReason"] == "bounded planar approximation"
            )
            gain = (
                1 - metrics["frozenCameraDepthLossMmRays"] / original["frozenCameraDepthLossMmRays"]
                if metrics and original["frozenCameraDepthLossMmRays"]
                else None
            )
            entry = {
                "candidate": key,
                "region": number,
                "cohort": {"holdout": "previously observed holdout", "fresh": "fresh"}.get(
                    region.cohort, "development"
                ),
                "family": family,
                "exactArchivedPoses": [asdict(p) for p in poses],
                "removed": candidate["removed"],
                "archivedMetrics": candidate.get("metrics"),
                "metrics": metrics,
                "relativeDepthGain": gain,
                "ciede2000Change": color_delta,
                "normalChangeDegrees": (
                    metrics["normalDiscrepancyDegrees"] - original["normalDiscrepancyDegrees"]
                    if metrics
                    and metrics["normalDiscrepancyDegrees"] is not None
                    and original["normalDiscrepancyDegrees"] is not None
                    else None
                ),
                "newExcessPixels": new_excess,
                "newCavityCells": cavity,
                "clipsWithoutArchiveCrossing": uncertain_archive,
                "material": material,
                "A": a_pass,
                "B": b_pass,
                "C": c_pass,
                "D": metrics is not None,
                "nominalMechanicalPass": mechanical["nominalMechanicalPass"],
                "admitted": c_pass and mechanical["nominalMechanicalPass"],
            }
            region_results.append(entry)
            ledger.append(entry)
        archive_probes = []
        for cell in sorted(
            study.lookup.keys()
            & {
                tuple(c)
                for c in (
                    np.argwhere(study.masks.observed[sections]) + bounds(region, allowed.shape)[0]
                ).tolist()
            }
        ):
            index = study.lookup[cell]
            if len(archive_probes) >= 24:
                break
            p = (np.asarray(cell) + 0.5) * CELL_MM
            archive_probes.append(
                {
                    "cell": cell,
                    "archiveClass": int(study.boundary["evidence_class"][index]),
                    "archiveOrientation": float(study.boundary["orientation_consistency"][index]),
                    "historicalAllowed": bool(allowed[cell]),
                    "intentionalHollow": bool(study.masks.hollow[cell]),
                    **map_probe(visibility, p),
                }
            )
        confidence.append(
            {
                "region": number,
                "boundsMm": scene.tolist(),
                "archiveProbes": archive_probes,
                "candidateProbes": list(probes.values()),
            }
        )
        comparison.append(
            {
                "region": number,
                "cohort": region_results[0]["cohort"] if region_results else region.cohort,
                "counts": count_arms(region_results),
            }
        )
        peak = _working_set()
        if peak is not None and peak > MEMORY_BYTES:
            raise MemoryError("V8.11 replay working set limit.")
    archived_ledger = [r for r in ledger if r["region"] <= REGION_COUNT]
    fresh_ledger = [r for r in ledger if r["region"] > REGION_COUNT]
    actual_mixed = [r for r in archived_ledger if r["family"] == "mixed"]
    if (
        len(actual_mixed) != MIXED_COUNT
        or len(archived_ledger) > MAX_CANDIDATES
        or len(fresh_ledger) > MAX_FRESH_CANDIDATES
    ):
        raise ValueError("V8.10 pool cardinality differs from the freeze.")
    _write(args.output / "candidate-replay.json", ledger)
    _write(
        args.output / "approximation-diagnostics.json",
        {
            "archivedByFamily": {
                family: distributions([r for r in archived_ledger if r["family"] == family])
                for family in sorted({r["family"] for r in archived_ledger})
            },
            "fresh": distributions(fresh_ledger),
            "fixtureToleranceDiagnostics": _json(
                args.output / "analytic-permission-validation.json"
            )["tolerances"],
        },
    )
    _write(args.output / "independent-mechanical-rejections.json", matrix)
    _write(args.output / "boundary-confidence-maps.json", confidence)
    _write(
        args.output / "visibility-evidence.json",
        {
            "topology": src.topology,
            "queries": src.queries,
            "facePairTests": src.pairs,
            "viewOrder": ["from -X", "from +X", "from -Y", "from +Y", "from -Z", "from +Z"],
            "rayStates": dict(
                Counter(
                    s
                    for r in confidence
                    for probe in r["candidateProbes"]
                    for s in probe["firstHitStates"]
                )
            ),
            "openingMask": (
                "The archive has no independently labeled opening mask. "
                "Unresolved and near-defect space cannot certify an exception."
            ),
        },
    )
    _write(
        args.output / "permission-ablation.json",
        {
            "allArchived": count_arms(archived_ledger),
            "fresh": count_arms(fresh_ledger),
            "byRegion": comparison,
            "mixed": count_arms(actual_mixed),
            "byCohort": {
                cohort: count_arms([r for r in ledger if r["cohort"] == cohort])
                for cohort in sorted({r["cohort"] for r in ledger})
            },
            "policyReasons": dict(Counter(r["material"]["planarPolicyReason"] for r in ledger)),
            "archivedAttribution": _json(args.archive / "constraint-attribution.json")[
                "constructionTrialsByCohort"
            ],
        },
    )
    _write(
        args.output / "fresh-evaluation.json",
        {
            "strictRegionalSearch": fresh_reports,
            "permissionReplay": [r for r in comparison if r["cohort"] == "fresh"],
        },
    )
    qualifying = [r["candidate"] for r in ledger if qualifies(r)]
    _write(
        args.output / "principal-result.json",
        {
            "selectedAssembly": "V8.9",
            "exportedNewAssembly": False,
            "eligibleNewReplayTransactions": qualifying,
            "reason": (
                "No newly admissible replay transaction met the frozen material, "
                "mechanical and regional appearance gates."
            )
            if not qualifying
            else "Replay yielded local leads; full-assembly approval has not been established.",
            "freshEvaluation": "Frozen regional search and same-pool permission replay.",
            "regionalReconstructionExamples": {
                "historicalDevelopmentRegion": 11,
                "historicalHoldoutRegion": 19,
                "freshRegionFiles": [
                    f"region-{i:02d}.json"
                    for i in range(REGION_COUNT + 1, REGION_COUNT + 1 + len(fresh_reports))
                ],
            },
        },
    )


def qualifies(row: dict[str, Any]) -> bool:
    return bool(
        row["admitted"]
        and not row["A"]
        and row["relativeDepthGain"] is not None
        and row["relativeDepthGain"] >= PRINCIPAL_GATE["minimumRegionalAuthoredDepthGainFraction"]
        and row["ciede2000Change"] is not None
        and row["ciede2000Change"] <= PRINCIPAL_GATE["maximumLocalCiede2000Increase"]
        and row["normalChangeDegrees"] is not None
        and row["normalChangeDegrees"] <= PRINCIPAL_GATE["maximumLocalNormalIncreaseDegrees"]
    )


def count_arms(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "candidates": len(rows),
        **{arm: sum(r[arm] for r in rows) for arm in "ABCD"},
        "nominalMechanicallyFeasible": sum(r["nominalMechanicalPass"] for r in rows),
        "composedPass": sum(r["admitted"] for r in rows),
    }


def distributions(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Keep missing measurements visible in each distribution."""
    result = {}
    for key in (
        "historicalVolumeExactNominalSumMm3",
        "historicalVolumeUpperSumMm3",
        "maxClipUnsignedSampleMm",
        "maxClipUnsignedUpperMm",
        "maxLocalNormalProjectionSampleMm",
        "multiViewFreeSpaceSampledBoxMm3",
        "unresolvedSampledBoxMm3",
        "relativeDepthGain",
        "ciede2000Change",
        "normalChangeDegrees",
    ):
        values = [v for row in rows if (v := row.get(key, row["material"].get(key))) is not None]
        result[key] = {
            "measured": len(values),
            "unavailable": len(rows) - len(values),
            "minP50P95Max": np.quantile(values, [0, 0.5, 0.95, 1]).tolist() if values else None,
        }
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--baseline", type=Path, default=ROOT / "artifacts/v8/human-bust-64-v89")
    parser.add_argument("--history", type=Path, default=ROOT / "artifacts/v8/human-bust-64-v87")
    parser.add_argument("--archive", type=Path, default=ROOT / "artifacts/v8/human-bust-64-v810")
    parser.add_argument("--ldraw", type=Path, default=ROOT / "part_geometry/ldraw_source")
    parser.add_argument("--stage", choices=STAGES, help=argparse.SUPPRESS)
    args = parser.parse_args()
    args.output = args.output.resolve()
    protected = [
        args.baseline.resolve(),
        args.history.resolve(),
        args.archive.resolve(),
        args.ldraw.resolve(),
    ]
    if any(
        args.output == p or args.output in p.parents or p in args.output.parents for p in protected
    ):
        parser.error("Output must not overlap an input archive or LDraw directory.")
    if args.stage:
        if args.stage == "calibration":
            _write(args.output / "analytic-permission-validation.json", calibration())
        else:
            {"baseline": baseline, "replay": replay}[args.stage](args)
        _write(
            args.output / f"{args.stage}-resources.json", {"peakWorkingSetBytes": _working_set()}
        )
        return 0
    args.output.mkdir(parents=True, exist_ok=True)
    if any(args.output.iterdir()):
        parser.error("Use a new empty output directory to preserve existing artifacts.")
    begin = monotonic()
    state: dict[str, Any] = {
        "selectedAssembly": "V8.9",
        "status": "running",
        "stages": {},
        "stageDeadlinesSeconds": STAGES,
        "wholeDeadlineSeconds": sum(STAGES.values()),
    }
    state_path = args.output / "run-state.json"
    for stage, seconds in STAGES.items():
        started = monotonic()
        state["stages"][stage] = {"status": "running"}
        _write(state_path, state)
        command = [
            sys.executable,
            "-m",
            "scripts.run_geometry_first_v811",
            *sys.argv[1:],
            "--stage",
            stage,
        ]
        with (args.output / f"{stage}.log").open("w", encoding="utf-8") as log:
            try:
                child = subprocess.run(
                    command, stdout=log, stderr=subprocess.STDOUT, timeout=seconds, check=False
                )
                status = "passed" if child.returncode == 0 else f"failed ({child.returncode})"
            except subprocess.TimeoutExpired:
                status = "deadline reached"
        state["stages"][stage] = {"status": status, "seconds": monotonic() - started}
        if status != "passed":
            break
    state["status"] = "finished" if status == "passed" else "incomplete"
    state["seconds"] = monotonic() - begin
    _write(state_path, state)
    manifest(args.output)
    return 0 if status == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
