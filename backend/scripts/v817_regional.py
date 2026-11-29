"""Regional measurements and transfer probes for the offline V8.17 study."""

import argparse
from collections import Counter
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from typing import Any

import numpy as np
from trimesh.triangles import closest_point

from app.conversion.core import Axis
from app.conversion.geometry_first_v8 import CELL_MM, classify_volume, prepare_source
from app.conversion.packing_v8 import pack_volume, validate_assembly
from app.conversion.v8_outputs import voxel_surface
from app.conversion.v8_visuals import DEPTH_SIZE, camera_for
from app.conversion.v83_mechanics import AssemblyIndex
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY
from app.conversion.v83_surface import (
    COLOR_DISTANCE_MM,
    MIN_NORMAL_DOT,
    ORTHOGRAPHIC_VIEWS,
    View,
    apply_colour,
    delta_e,
    depth_measurement,
    face_normals,
    lab,
)
from app.conversion.v84_reconstruction import Cell
from app.conversion.v85_foundation import Foundation, build_foundation, validate_foundation
from app.conversion.v86_shell import DEFAULT_SHELL_MM, plan_shell
from app.conversion.v87_refinement import _placement
from app.conversion.v88_fixture import BUCKET, Box
from app.conversion.v88_pose import PhysicalPlacement, Pose, adapt_legacy
from app.conversion.v89_fixtures import permission_fixtures
from app.conversion.v89_local import legacy_box, legacy_connectors
from app.conversion.v810_surface import Region, SurfaceWindow, crop_triangles, region_camera
from app.conversion.v813_coverage import center_occupancy
from app.conversion.v815_support import ascending_reachability
from app.conversion.v816_dependencies import prototypes
from app.conversion.v817_lateral import SUPPORTED_ADAPTERS, lateral_part, validate_addition
from app.conversion.v817_screening import ADAPTERS, lateral_pairs
from scripts.run_geometry_first_v88 import _canonical, _json, _write
from scripts.run_geometry_first_v810 import ROOT, digest
from scripts.run_geometry_first_v813 import metrics_for
from scripts.run_geometry_first_v815 import SameScaleDemand
from scripts.v89_principal import _ground_interfaces
from scripts.v817_evidence import COLOURS, authored, catalogue, export_assessed

SUBJECT_CAP = 9401
LOCAL_RADIUS_CELLS = (2, 2, 5)
MAX_LOCAL_OWNERS = 128
MAX_CROSS_MODEL_PROBES = 64
TRANSFER_CAP = 256
TRANSFER_SUBJECT_CAP = 160
TRANSFER_SAMPLING_WORK = 30_000_000
TRANSFORM_EPSILON_MM = 1e-7
MAX_REPLACEMENT_OWNERS = 2


def best_colour(palette: set[str], rgb: np.ndarray) -> str:
    names = sorted(palette)
    reference = lab(np.asarray([rgb]))
    candidates = lab(np.asarray([COLOURS[name].rgb for name in names]))
    return names[int(delta_e(reference, candidates).argmin())]


def authored_comparison(
    studio: Path,
    demand: SameScaleDemand,
    index: AssemblyIndex,
    seed: Cell,
    parts: tuple[PhysicalPlacement, ...],
    removed: frozenset[int] = frozenset(),
) -> dict[str, Any]:
    low = np.maximum(np.asarray(seed) - LOCAL_RADIUS_CELLS, 0)
    high = np.minimum(
        np.asarray(seed) + np.asarray(LOCAL_RADIUS_CELLS) + 1, demand.permission.shape
    )
    section = tuple(slice(a, b) for a, b in zip(low, high, strict=True))
    owners = sorted(set(index.owners[section].ravel().tolist()) - {-1})
    if len(owners) > MAX_LOCAL_OWNERS:
        raise ValueError("Regional authored owner limit reached.")
    original = [
        adapt_legacy(index.placements[i], index.placements[i].color_id or "ldraw:71")
        for i in owners
    ]
    next_parts = [p for i, p in zip(owners, original, strict=True) if i not in removed] + list(
        parts
    )
    box = np.asarray((low, high)) * CELL_MM
    source_all = demand.source.vertices_mm[demand.source.faces]
    source_mask = (source_all.max(axis=1) >= box[0]).all(axis=1) & (
        source_all.min(axis=1) <= box[1]
    ).all(axis=1)
    source = source_all[source_mask]
    source_ids = np.flatnonzero(source_mask)
    center_mm = (np.asarray(seed) + 0.5) * CELL_MM
    grid = np.array(((0, 0, 0), np.asarray(demand.permission.shape) * CELL_MM))
    scope = "head" if demand.head[seed] else "full"
    bounds = demand.roi if scope == "head" else grid
    views: dict[str, Any] = {}
    for name, axes in ORTHOGRAPHIC_VIEWS.items():
        reference = camera_for(bounds, axes, DEPTH_SIZE, clip=scope == "head")
        pixel_xy = (center_mm - reference.center) @ reference.basis[:2].T
        px, py = np.rint(
            pixel_xy * (reference.pixels_per_mm, -reference.pixels_per_mm)
            + (reference.size - 1) / 2
        ).astype(int)
        site = Region("regional", "authored", name, (int(py), int(px)), seed, True, ())
        camera = region_camera(site, View(reference, None, None), box)  # type: ignore[arg-type]
        window = SurfaceWindow.build(camera, source)
        rows = []
        for group in (original, next_parts):
            blocks = [crop_triangles(authored(studio, part), box) for part in group]
            triangles = np.concatenate(blocks) if blocks else np.empty((0, 3, 3))
            colours = np.repeat(
                np.asarray([COLOURS[part.color_id].rgb for part in group]),
                [len(block) for block in blocks],
                axis=0,
            )
            report, rendered = window.measure(triangles)
            source_frame = window.source
            normals = face_normals(triangles)
            depth = depth_measurement(View(camera, source_frame, rendered), window.normals, normals)
            shared = source_frame.visible & rendered.visible
            src, target = source_frame.face[shared], rendered.face[shared]
            delta = np.abs(source_frame.depth[shared] - rendered.depth[shared])
            cosine = np.einsum("ij,ij->i", window.normals[src], normals[target])
            match = (delta <= COLOR_DISTANCE_MM) & (cosine >= MIN_NORMAL_DOT)
            color = None
            if demand.source.appearance and match.any():
                barycentric = source_frame.weights[shared[source_frame.visible]][match]
                sampled = demand.source.appearance.sample(source_ids[src[match]], barycentric)
                if sampled is not None:
                    color = float(np.mean(delta_e(lab(sampled), lab(colours[target[match]]))))
            rows.append(
                {
                    **report,
                    "meanCiede2000": color,
                    "silhouetteIoU": depth["comparedPixels"] / max(1, depth["combinedRayCount"]),
                    "meanSharedRayDepthErrorMm": depth["meanAbsoluteMm"],
                    "combinedLossSum": depth["combinedLossSum"],
                }
            )
        views[name] = {"before": rows[0], "after": rows[1]}
    gain = sum(
        r["before"]["combinedLossSum"] - r["after"]["combinedLossSum"] for r in views.values()
    )
    return {"fidelityScope": scope, "views": views, "authoredDepthGainMmRays": gain}


def replacement_barrier(
    index: AssemblyIndex,
    mandatory: np.ndarray,
    bodies: tuple[Box, ...],
    pair: tuple[PhysicalPlacement, PhysicalPlacement],
    palette: dict[str, set[str]],
) -> dict[str, Any]:
    """Screen whole-owner swaps without sacrificing exact retained engagements."""
    touched = {cell for b in bodies for cell in b.buckets()}
    owners = {int(index.owners[c]) for c in touched} - {-1}
    conflicts = sorted(
        i for i in owners if any(b.overlaps(legacy_box(index.placements[i])) for b in bodies)
    )
    if not conflicts:
        return {"status": "no nominal owner swap required"}
    if any(index.placements[i].position.z == 0 for i in conflicts):
        return {"status": "immutable ground", "owners": conflicts}
    if len(conflicts) > MAX_REPLACEMENT_OWNERS:
        return {"status": "whole-owner budget", "owners": conflicts}
    if any(index.placements[i].brick_type.shape != "rectangular" for i in conflicts):
        return {"status": "specialized owner reservation", "owners": conflicts}
    lost = []
    for owner in conflicts:
        for cell in legacy_box(index.placements[owner]).buckets():
            point = tuple(v * s + s // 2 for v, s in zip(cell, BUCKET, strict=True))
            if mandatory[cell] and not any(
                all(lo <= v < hi for lo, hi, v in zip(*b, point, strict=True)) for b in bodies
            ):
                lost.append(cell)
    if lost:
        return {
            "status": "mandatory centres need replacement stock",
            "owners": conflicts,
            "requiredCentresLost": sorted(set(lost)),
            "lostCentresInPartiallyOccupiedCells": sorted(set(lost) & touched),
        }
    adapter = lateral_part(pair[0], palette)
    upright_receiver = next(c for c in adapter.connectors if not c.male)
    lost_contacts = []
    for owner in conflicts:
        for outside in index.links[owner] - set(conflicts):
            for external in legacy_connectors(index.placements[outside]):
                if not external.mates(upright_receiver) and any(
                    external.mates(c) for c in legacy_connectors(index.placements[owner])
                ):
                    lost_contacts.append((owner, outside, external.position))
    if lost_contacts:
        return {
            "status": "exact retained contacts lost",
            "owners": conflicts,
            "removedEngagements": sorted(set(lost_contacts)),
        }
    return {"status": "eligible for independent whole-owner trial", "owners": conflicts}


def assess_pair(
    args: argparse.Namespace,
    index: AssemblyIndex,
    foundation: Foundation,
    demand: SameScaleDemand,
    seed: Cell,
    palette: dict[str, set[str]],
    occupied: np.ndarray,
    adapter: PhysicalPlacement,
    cap: PhysicalPlacement,
    bodies: tuple[Box, ...],
) -> dict[str, Any]:
    # Use the closest point of an actual nearby source triangle for colour.
    source = demand.source.vertices_mm[demand.source.faces]
    p = (np.asarray(seed) + 0.5) * CELL_MM
    candidates = np.flatnonzero(
        (source.max(axis=1) >= p - CELL_MM).all(axis=1)
        & (source.min(axis=1) <= p + CELL_MM).all(axis=1)
    )
    rgb = np.asarray(COLOURS["ldraw:71"].rgb)
    if len(candidates) and demand.source.appearance:
        local = source[candidates]
        locations = closest_point(local, np.broadcast_to(p, (len(local), 3)))  # type: ignore[no-untyped-call]
        i = np.linalg.norm(locations - p, axis=1).argmin()
        tri = local[i]
        weights = np.linalg.lstsq(
            np.vstack((tri.T, np.ones(3))), np.append(locations[i], 1), rcond=None
        )[0]
        sampled = demand.source.appearance.sample(candidates[i : i + 1], weights.reshape(1, 3))
        if sampled is not None:
            rgb = sampled[0]
    parts = tuple(
        replace(part, color_id=best_colour(palette[part.part_id], rgb)) for part in (adapter, cap)
    )
    pair = parts[0], parts[1]
    record: dict[str, Any] = {"poses": _canonical(pair, False)["placements"]}
    retained = index
    removed: frozenset[int] = frozenset()
    try:
        cells, local_mechanics = validate_addition(
            pair, index, demand.permission, palette, subject_cap=SUBJECT_CAP
        )
    except ValueError as error:
        report = {**record, "status": str(error)}
        if "retained body" in str(error):
            mandatory = (
                demand.adaptive.shell
                | demand.adaptive.reinforcement
                | demand.historical.shell
                | demand.volume.observed_surface
                | demand.features.projected
                | ~demand.permission
            ) & occupied
            report["ownerSwap"] = replacement_barrier(index, mandatory, bodies, pair, palette)
            if report["ownerSwap"]["status"] == "eligible for independent whole-owner trial":
                removed = frozenset(report["ownerSwap"]["owners"])
                retained = AssemblyIndex.build(
                    tuple(p for i, p in index.placements.items() if i not in removed),
                    index.allowed,
                    expanded=True,
                )
                try:
                    validate_foundation(
                        retained, foundation, SUBJECT_CAP + len(foundation.placements)
                    )
                    if _ground_interfaces(retained, foundation) != _ground_interfaces(
                        index, foundation
                    ):
                        raise ValueError("immutable exact ground engagements changed")
                    cells, local_mechanics = validate_addition(
                        pair, retained, demand.permission, palette, subject_cap=SUBJECT_CAP
                    )
                except ValueError as rejection:
                    report["ownerSwap"]["mechanicalRejection"] = str(rejection)
                    return report
                record["ownerSwap"] = report["ownerSwap"]
            else:
                return report
        else:
            return report
    independent_cells, independent_mechanics = validate_addition(
        pair, retained, demand.permission, palette, subject_cap=SUBJECT_CAP, independent_scan=True
    )
    if (cells, local_mechanics) != (independent_cells, independent_mechanics):
        raise ValueError("Lateral spatial verification mismatch.")
    centres = [
        c
        for c in sorted(cells)
        if not occupied[c]
        and any(
            all(lo <= k * s + s // 2 < hi for k, s, lo, hi in zip(c, BUCKET, *b, strict=True))
            for b in bodies
        )
    ]
    adaptive = [c for c in centres if demand.adaptive.shell[c] or demand.adaptive.reinforcement[c]]
    appearance = authored_comparison(args.studio, demand, index, seed, pair, removed)
    appearance_rejections = []
    for view, outcomes in appearance["views"].items():
        before, after = outcomes["before"], outcomes["after"]
        if after["combinedLossSum"] > before["combinedLossSum"] * 1.02 + TRANSFORM_EPSILON_MM:
            appearance_rejections.append(f"{view} depth")
        if after["silhouetteIoU"] < before["silhouetteIoU"] - 0.005:
            appearance_rejections.append(f"{view} silhouette")
        first, last = before["normalDiscrepancyDegrees"], after["normalDiscrepancyDegrees"]
        if first is not None and (last is None or last > first + 1):
            appearance_rejections.append(f"{view} normals")
        first, last = before["meanCiede2000"], after["meanCiede2000"]
        if first is not None and (last is None or last > first + 0.25):
            appearance_rejections.append(f"{view} colour")
    accepted = (
        not appearance_rejections and appearance["authoredDepthGainMmRays"] > 0 and seed in adaptive
    )
    return {
        **record,
        "status": "accepted regional comparison" if accepted else "authored appearance gate",
        "localAndIndependentAttachment": independent_mechanics,
        "wholeSnapshotNominalMechanicalPass": True,
        "targetRecoveredInCandidate": seed in centres,
        "regionalAcceptance": accepted,
        "appearanceRejections": appearance_rejections,
        "addedCentres": centres,
        "adaptiveCentres": adaptive,
        "firstHitAdaptive": sum(bool(demand.features.projected[c]) for c in adaptive),
        "partCost": 2 - len(removed),
        **appearance,
    }


def transfer_study(args: argparse.Namespace) -> None:
    protocol = _json(args.output / "frozen-protocol.json")
    corpus = ROOT / "artifacts/m7b-corpus"
    records = []
    for item in protocol["sourceSelection"]:
        original = corpus / item["path"]
        if digest(original) != item["sha256"]:
            raise ValueError("Cross-model source hash changed.")
        source = prepare_source(
            original.read_bytes(),
            width_studs=protocol["transferWidthStuds"],
            up_axis=Axis.Y,
            source_color=True,
        )
        volume = classify_volume(source, TRANSFER_SAMPLING_WORK)
        bound = transfer_bounds(volume.target, volume.observed_surface)
        details: dict[str, Any] = {**item, **bound}
        plan = plan_shell(volume, DEFAULT_SHELL_MM)
        target = plan.shell | plan.reinforcement
        packed = pack_volume(target, max_parts=TRANSFER_SUBJECT_CAP)
        index = AssemblyIndex.build(packed.placements, target, expanded=True)
        try:
            foundation = build_foundation(index, TRANSFER_CAP)
            final, mechanics, checks = validate_foundation(index, foundation, TRANSFER_CAP)
        except ValueError as error:
            details["lockedBaseline"] = {
                "status": "not mechanically admitted",
                "reason": str(error),
                "attemptedSubjectParts": len(packed.placements),
                "combinedCap": TRANSFER_CAP,
            }
        else:
            model_path = args.output / f"transfer-{item['id']}"
            physical = tuple(adapt_legacy(p, p.color_id or "ldraw:71") for p in final)
            export_assessed(args.studio, model_path, physical, len(foundation.placements))
            occupancy = center_occupancy(index)
            metric = metrics_for(
                source,
                volume,
                packed.placements,
                np.asarray(((0, 0, 0), np.asarray(target.shape) * CELL_MM)),
            )["candidate"]["full"]
            content = {
                "parts": len(final),
                "subjectParts": len(packed.placements),
                "foundationParts": len(foundation.placements),
                "combinedCap": TRANSFER_CAP,
                "requiredShellCentres": int(plan.shell.sum()),
                "coveredShellCentres": int((occupancy & plan.shell).sum()),
                "requiredReinforcementCentres": int(plan.reinforcement.sum()),
                "coveredReinforcementCentres": int((occupancy & plan.reinforcement).sum()),
                "remainedCavityCentres": int((plan.hollow & ~occupancy).sum()),
                "packOperations": packed.operations,
                "packingStopReason": packed.stop_reason,
            }
            _write(model_path / "fidelity.json", metric)
            _write(model_path / "material-accounting.json", content)
            _write(
                model_path / "mechanical-validation.json",
                {
                    **{
                        key: getattr(mechanics, key)
                        for key in mechanics.__dataclass_fields__
                        if key != "occupancy"
                    },
                    **checks,
                },
            )
            details["lockedBaseline"] = {
                "status": "mechanically validated",
                "archive": model_path.name,
                **content,
                "fullDepthLossPercent": metric["comparableCombinedLossFractionOfWidthPerUnionRay"]
                * 100,
                "meanCiede2000": metric["colour"]["meanCiede2000"],
            }
        details["expandedTrial"] = {
            "scope": "same snapshot, only exposed centres outside the optimistic upright bound",
            "candidatesWithAnchor": sum(
                n
                for row in bound["candidates"]
                for key, n in row["counts"].items()
                if key.endswith("with optimistic upright anchor")
            ),
        }
        records.append(details)
    _write(
        args.output / "transfer-geometry.json",
        {
            "scope": "Optimistic empty-volume and exact candidate-anchor comparison, "
            "before competing placements, palette, physical clearance or complete assembly.",
            "sameWidthStuds": protocol["transferWidthStuds"],
            "combinedPartCap": TRANSFER_CAP,
            "modelResults": records,
            "analyticShapePermissionControls": permission_fixtures(),
        },
    )


def transfer_bounds(allowed: np.ndarray, observed: np.ndarray) -> dict[str, Any]:
    reachable, planes = ascending_reachability(allowed, prototypes(specialized=True))
    candidates = np.argwhere(allowed & observed & ~reachable)
    sampled = (
        candidates[
            np.linspace(
                0, len(candidates) - 1, min(len(candidates), MAX_CROSS_MODEL_PROBES), dtype=int
            )
        ]
        if len(candidates)
        else candidates
    )
    cases = []
    for x, y, z in sampled.tolist():
        center = (20 * x + 10, 20 * y + 10, 8 * z + 4)
        counts: Counter[str] = Counter()
        for family in sorted(SUPPORTED_ADAPTERS):
            for adapter, _, bodies in lateral_pairs(family, "3005", center):
                counts[f"{family} sampled poses"] += 1
                vectors = [c for b in bodies for c in b.buckets()]
                if any(
                    not all(0 <= a < n for a, n in zip(c, allowed.shape, strict=True))
                    or not allowed[c]
                    for c in vectors
                ):
                    continue
                counts[f"{family} strict permitted"] += 1
                ax, ay, az = adapter.pose.point(ADAPTERS[family].upright_receivers[0])
                if az > 0 and planes[ax // 20, ay // 20, az // 8]:
                    counts[f"{family} with optimistic upright anchor"] += 1
        cases.append({"cell": (x, y, z), "counts": dict(counts)})
    return {
        "grid": allowed.shape,
        "permittedCentres": int(allowed.sum()),
        "uprightOptimisticCovered": int((reachable & allowed).sum()),
        "observedRequiredCentres": int((observed & allowed).sum()),
        "observedOutsideUprightBound": len(candidates),
        "lateralProbeCount": len(cases),
        "candidates": cases,
    }


def analytic_transfer(args: argparse.Namespace) -> None:
    """Matched upright and lateral builds for a small, prescribed analytic cantilever."""
    _, palette = catalogue(args.studio)
    cap = 3
    allowed = np.zeros((6, 6, 8), dtype=bool)
    allowed[2, 2, :4] = True
    allowed[2, 1, 1:4] = True
    footing = apply_colour(
        _placement("3024", (2, 2, 0)), REFINEMENT_COLORS_BY_KEY["light_bluish_gray"]
    )
    packed = pack_volume(allowed, max_parts=cap, reserved=(footing,))
    audit = validate_assembly(packed.placements, allowed, cap)
    if not audit.passed or sum(p.position.z == 0 for p in packed.placements) != 1:
        raise ValueError("Analytic upright control failed independent mechanical verification.")
    ground = next(p for p in packed.placements if p.position.z == 0)
    if ground.brick_type.part_id != "3024":
        raise ValueError("Analytic control changed the shared one-cell footing.")
    base = AssemblyIndex.build((ground,), allowed, expanded=True)
    anchor, cap_part, bodies = next(
        row
        for row in lateral_pairs("4070", "3005", (50, 30, 20))
        if row[0].pose == Pose((40, 40, 8))
    )
    color = ground.color_id or "ldraw:71"
    pair = replace(anchor, color_id=color), replace(cap_part, color_id=color)
    touched, mechanics = validate_addition(pair, base, allowed, palette, subject_cap=cap)
    if validate_addition(pair, base, allowed, palette, subject_cap=cap, independent_scan=True) != (
        touched,
        mechanics,
    ):
        raise ValueError("Analytic lateral mechanics disagreed on independent replay.")
    protected = allowed.copy()
    protected[2, 1, 2] = False
    try:
        validate_addition(pair, base, protected, palette, subject_cap=cap)
    except ValueError as rejection:
        if "strict material" not in str(rejection):
            raise
        opening = str(rejection)
    else:
        raise ValueError("Analytic intentional opening was occupied.")

    arms = {
        "upright": tuple(adapt_legacy(p, p.color_id or color) for p in packed.placements),
        "expanded": (adapt_legacy(ground, color), *pair),
    }
    occupied = {
        "upright": int(audit.occupancy.sum()),
        "expanded": 1
        + sum(
            any(
                all(lo <= v * s + s // 2 < hi for v, s, lo, hi in zip(c, BUCKET, *b, strict=True))
                for b in bodies
            )
            for c in touched
        ),
    }
    scene = voxel_surface(allowed, 512)
    source_versions = {"rectangular overhang": scene}
    sloped = scene.copy()
    # A continuous sub-plate taper leaves the independent grid permission fixed.
    sloped[..., 2] -= np.clip((16.0 - sloped[..., 1]) / 8.0, 0, 1) * (
        sloped[..., 2] / (4 * CELL_MM[2])
    )
    source_versions["sloped narrow overhang"] = sloped
    box = np.stack((scene.min(axis=(0, 1)), scene.max(axis=(0, 1))))
    reports = {}
    for kind, source in source_versions.items():
        metrics = {}
        for arm, parts in arms.items():
            authored_mesh = np.concatenate([authored(args.studio, p) for p in parts])
            rows = {}
            for view, axes in ORTHOGRAPHIC_VIEWS.items():
                camera = camera_for(box, axes, 160)
                window = SurfaceWindow.build(camera, source)
                row, image = window.measure(authored_mesh)
                shared = int((window.source.visible & image.visible).sum())
                union = int((window.source.visible | image.visible).sum())
                rows[view] = {**row, "silhouetteIoU": shared / max(1, union)}
            metrics[arm] = {
                "authoredDepthLossMmRays": sum(
                    v["frozenCameraDepthLossMmRays"] for v in rows.values()
                ),
                "matchedViews": rows,
            }
        reports[kind] = metrics
    for arm, parts in arms.items():
        folder = args.output / f"analytic-{arm}"
        export_assessed(args.studio, folder, parts, 1)
        _write(
            folder / "material-accounting.json",
            {
                "totalParts": len(parts),
                "partCap": cap,
                "requiredCentres": int(allowed.sum()),
                "coveredCentres": occupied[arm],
                "sharedImmutableFooting": 1,
            },
        )
        _write(
            folder / "mechanical-validation.json",
            {
                "nominalPassed": True,
                **(mechanics if arm == "expanded" else {}),
                "foundationConnectedComponents": 1,
            },
        )
        _write(folder / "fidelity.json", {shape: values[arm] for shape, values in reports.items()})
    _write(
        args.output / "analytic-transfer.json",
        {
            "scope": "Controlled synthetic comparison of one shared footing at a 3-part cap.",
            "coverage": occupied,
            "intentionallyOpenedCellRejection": opening,
            "analyticSourceTriangleHashes": {
                name: sha256(np.asarray(mesh, dtype="<f8").tobytes()).hexdigest()
                for name, mesh in source_versions.items()
            },
            "cases": reports,
        },
    )
