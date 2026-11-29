"""Integrate and independently validate strict upright V8.9 reconstruction."""

import argparse
from collections import Counter
from dataclasses import asdict, replace
from pathlib import Path
from time import monotonic
from typing import Any

import numpy as np
import trimesh
from PIL import Image, ImageDraw

from app.conversion.geometry_first_v8 import CELL_MM, SourceVolume
from app.conversion.v8_appearance import srgb_to_linear
from app.conversion.v8_inspection import AssemblySurface
from app.conversion.v8_outputs import model_export, voxel_surface
from app.conversion.v83_mechanics import AssemblyIndex
from app.conversion.v83_surface import apply_colour, capture, choose
from app.conversion.v84_reconstruction import Cell, _ray_points
from app.conversion.v85_foundation import FOUNDATION_HEIGHT, Foundation, lift, validate_foundation
from app.conversion.v85_inspection import placement_colours, save_inspection_sheet
from app.conversion.v86_inspection import VIEWS, fidelity, select_faces
from app.conversion.v86_run import _coverage, _grid_bounds
from app.conversion.v86_shell import ShellPlan
from app.conversion.v87_inspection import LABEL_HEIGHT, comparison, error_sheet, patch_sheet
from app.conversion.v87_refinement import RAY_TOLERANCE_MM, seed_order
from app.conversion.v87_run import _metric_summary, _saved_placements
from app.conversion.v88_migration import SOURCE_SHA256, raw_triangles
from app.conversion.v88_pose import LDU_PER_PLATE, MM_PER_LDU, adapt_legacy
from app.conversion.v89_experiment import Study, run_region
from app.conversion.v89_measurements import measure_physical, region_changes
from scripts.run_geometry_first_v88 import _canonical, _json, _write

MAX_PATCHES = 6
MAX_REGIONS = 28
RESEED_RADIUS_CELLS = 3
MAX_NEW_CAVITY_CELLS = 0
SEARCH_SECONDS = 65
LOCAL_HALF_EXTENTS_MM = np.array((19.0, 28.0, 16.0))
GLB_VERTEX_TOLERANCE_METERS = 5e-8
VERSION = "geometry-first-v8.9"


def label_exports(
    canonical: dict[str, Any],
    physical: dict[str, object],
    subject_count: int,
    foundation_count: int,
) -> None:
    canonical["metadata"].update(
        algorithmVersion=VERSION,
        constructionMode="hollow-reinforced",
        hollowAcceptance="incomplete",
        boundaryPolicy="historical source protection",
        foundationCoordinates={"foundationThicknessPlates": FOUNDATION_HEIGHT},
        subjectToCanonicalTranslationStudsPlates=[0, 0, FOUNDATION_HEIGHT],
    )
    physical.update(
        algorithmVersion=VERSION,
        sourceSha256=SOURCE_SHA256,
        subjectParts=subject_count,
        foundationParts=foundation_count,
        subjectToCanonicalTranslationLdu=[0, 0, FOUNDATION_HEIGHT * LDU_PER_PLATE],
    )


def _passes(old: dict[str, Any], new: dict[str, Any]) -> bool:
    if new["head"]["normalizedDepthPercent"] >= old["head"]["normalizedDepthPercent"]:
        return False
    if (
        new["full"]["normalizedDepthPercent"]
        > old["full"]["normalizedDepthPercent"] + RAY_TOLERANCE_MM
    ):
        return False
    return all(
        new[name]["frozenDepthLossMmRays"] <= old[name]["frozenDepthLossMmRays"] + RAY_TOLERANCE_MM
        and new[name]["missingRays"] <= old[name]["missingRays"]
        for name in ("full", "head")
    )


def _ground_interfaces(index: AssemblyIndex, foundation: Foundation) -> set[tuple[Cell, int]]:
    grounded = tuple(p for p in index.placements.values() if p.position.z == 0)
    # Compare actual subject-to-foundation stud/receiver coordinates by foundation owner.
    from app.conversion.v89_local import legacy_connectors

    receivers = {
        c.position
        for part in grounded
        for c in legacy_connectors(lift(part, FOUNDATION_HEIGHT))
        if not c.male
    }
    return {
        (stud.position, owner)
        for owner, part in enumerate(foundation.placements)
        for stud in legacy_connectors(part)
        if stud.male and stud.position in receivers
    }


def _authentic_visual(
    final: tuple[Any, ...],
    ldraw_root: Path,
    output: Path | None,
    *,
    colour_ids: list[str],
) -> tuple[Any, dict[str, Any]]:
    physical = tuple(
        adapt_legacy(part, colour) for part, colour in zip(final, colour_ids, strict=True)
    )
    meshes = {key: raw_triangles(ldraw_root, key) for key in {p.ldraw_id for p in physical}}
    triangles_by_part = []
    owners = []
    for i, part in enumerate(physical):
        # Decode the published LDraw row independently from the canonical pose transform.
        fields = part.type_one().split()
        translation = np.asarray(fields[2:5], dtype=int)
        rotation = np.asarray(fields[5:14], dtype=int).reshape(3, 3)
        world_ldraw = meshes[part.ldraw_id] @ rotation.T + translation
        world = world_ldraw[..., [0, 2, 1]].copy()
        world[..., 2] *= -1
        triangles_by_part.append(world * MM_PER_LDU)
        owners.append(np.full(len(world), i, dtype=np.int32))
    triangles = np.concatenate(triangles_by_part)
    indices = np.concatenate(owners)
    if output:
        colours = placement_colours(final)
        scene = trimesh.Scene()
        for colour, numbers in sorted(Counter(colour_ids).items()):
            chosen = np.array([value == colour for value in colour_ids])
            mask = chosen[indices]
            facets = triangles[mask] / 1000
            vertices, inverse = np.unique(facets.reshape(-1, 3), axis=0, return_inverse=True)
            # GLB is +Y up. Canonical application space is +Z up.
            vertices = vertices[:, [0, 2, 1]]
            vertices[:, 2] *= -1
            rgb = np.rint(srgb_to_linear(colours[chosen][0] / 255) * 255).astype(np.uint8)
            mesh = trimesh.Trimesh(vertices=vertices, faces=inverse.reshape(-1, 3), process=False)
            mesh.visual.vertex_colors = np.tile((*rgb, 255), (len(vertices), 1))
            scene.add_geometry(mesh, geom_name=colour, node_name=f"{colour} ({numbers} parts)")
        pending = output.with_suffix(".pending.glb")
        pending.write_bytes(trimesh.exchange.gltf.export_glb(scene))
        loaded = trimesh.load(pending, force="scene", process=False)
        if loaded.geometry.keys() != scene.geometry.keys():
            raise ValueError("Authentic GLB colour groups changed in serialization.")
        for name, expected in scene.geometry.items():
            actual = loaded.geometry[name]
            if (
                not np.array_equal(actual.faces, expected.faces)
                or not np.allclose(
                    actual.vertices, expected.vertices, atol=GLB_VERTEX_TOLERANCE_METERS, rtol=0
                )
                or not np.array_equal(actual.visual.vertex_colors, expected.visual.vertex_colors)
            ):
                raise ValueError(f"Authentic GLB geometry or palette changed for {name}.")
        pending.replace(output)
    return (
        AssemblySurface(
            triangles,
            indices,
            ["authored LDraw"] * len(physical),
            np.ones(len(physical), dtype=bool),
        ),
        {
            "parts": len(physical),
            "typeOneRows": len(physical),
            "authenticTriangles": len(triangles),
            "visualProxies": 0,
            "glbGeometryAndPaletteRoundTripVerified": output is not None,
            "inventoryPartColourRows": len(
                set(zip((p.part_id for p in physical), colour_ids, strict=True))
            ),
        },
    )


def _crop(surface: AssemblySurface, bounds: np.ndarray) -> AssemblySurface:
    keep = (surface.triangles.max(axis=1) >= bounds[0]).all(axis=1)
    keep &= (surface.triangles.min(axis=1) <= bounds[1]).all(axis=1)
    return select_faces(surface, keep)


def patch_comparisons(
    output: Path,
    source: Any,
    head_panels: list[Any],
    patches: list[dict[str, Any]],
    roi: np.ndarray,
) -> None:
    for number, patch in enumerate(patches, 1):
        center = (np.asarray(patch["seed"]) + 0.5) * CELL_MM
        local = np.stack(
            (
                np.maximum(center - LOCAL_HALF_EXTENTS_MM, roi[0]),
                np.minimum(center + LOCAL_HALF_EXTENTS_MM, roi[1]),
            )
        )
        panels = [
            (label, _crop(surface, local), colours) for label, surface, colours in head_panels
        ]
        comparison(output / f"reconstruction-patch-{number}.png", source, panels, local, clip=True)


def _inspection(output: Path, study: Study, initial_head: Any, head_panels: list[Any]) -> None:
    error_path = output / "continuous-head-error.png"
    error_sheet(error_path, initial_head.views, study.head.views)
    with Image.open(error_path) as file:
        image = file.copy()
    draw = ImageDraw.Draw(image)
    size = next(iter(initial_head.views.values())).camera.size
    for row, revision in enumerate(("V8.7", "V8.9")):
        y = row * (size + LABEL_HEIGHT)
        draw.rectangle((0, y, image.width - 1, y + LABEL_HEIGHT - 1), fill="white")
        for col, view in enumerate(initial_head.views):
            draw.text((col * size + 4, y + 6), f"{revision} / {view}", fill="black")
    image.save(error_path)
    view = initial_head.views["front"]
    ys, xs = np.nonzero(view.source.visible & view.assembly.visible)
    points = _ray_points(view.source.depth, ys, xs, view)
    errors = np.abs(view.source.depth[ys, xs] - view.assembly.depth[ys, xs])
    bottom, top = study.roi[:, 2]
    bounds_by_band = []
    for name, lower, upper in (
        ("crown", 0.8, 1.0),
        ("upper-front", 0.6, 0.8),
        ("mid-front", 0.4, 0.6),
        ("lower-front", 0.2, 0.4),
        ("base-of-head", 0, 0.2),
    ):
        within = (points[:, 2] >= bottom + lower * (top - bottom)) & (
            points[:, 2] <= bottom + upper * (top - bottom)
        )
        if not within.any():
            continue
        top_errors = within & (errors >= np.quantile(errors[within], 0.98))
        center = np.median(points[top_errors], axis=0)
        local = np.stack(
            (
                np.maximum(center - LOCAL_HALF_EXTENTS_MM, study.roi[0]),
                np.minimum(center + LOCAL_HALF_EXTENTS_MM, study.roi[1]),
            )
        )
        bounds_by_band.append(
            {"band": name, "boundsMm": local.tolist(), "highErrorRayCount": int(top_errors.sum())}
        )
        local_panels = [
            (label, _crop(surface, local), colours) for label, surface, colours in head_panels
        ]
        comparison(
            output / f"closeup-{name}.png",
            study.source,
            local_panels,
            local,
            clip=True,
            crown=name == "crown",
        )
    _write(output / "closeup-selection.json", bounds_by_band)


def run_principal(args: argparse.Namespace, source: bytes) -> int:
    output = args.output
    state, canonical, frozen = (
        _json(args.baseline / name)
        for name in ("run-state.json", "canonical-lego-model.json", "fidelity-metrics.json")
    )
    study = Study.load(source, args.baseline, state, canonical)
    initial, initial_full, initial_head = study.subject, study.full, study.head
    with np.load(args.baseline / "material-classes.npz", allow_pickle=False) as masks:
        foundation = Foundation(study.foundation, masks["foundation_permission"], {}, 0)
    frozen_interfaces = _ground_interfaces(study.index, foundation)
    old = {name: _metric_summary(m) for name, m in frozen["v87"].items()}
    bounds = _grid_bounds(study.index.allowed.shape)
    discrete = voxel_surface(study.index.allowed, study.max_preview_triangles)
    opportunities = sorted(
        _json(output / "principal-opportunities.json"),
        key=lambda item: -item["trial"]["weightedGainPerAdditionalPart"],
    )
    pending = [(tuple(r["seed"]), r["missingShell"]) for r in opportunities]
    seen: set[tuple[Cell, bool]] = set()
    accepted = []
    trials = 0
    start = monotonic()
    summary = old
    metrics = frozen["v87"]
    checkpoint_path = output / "principal-checkpoint.json"
    if args.resume_principal and checkpoint_path.is_file():
        checkpoint = _json(checkpoint_path)
        if checkpoint["sourceSha256"] != SOURCE_SHA256:
            raise ValueError("Checkpoint source differs from the frozen fixture.")
        saved = _saved_placements(checkpoint)
        if saved[-len(study.foundation) :] != study.foundation:
            raise ValueError("Checkpoint foundation changed.")
        subject = tuple(lift(p, -FOUNDATION_HEIGHT) for p in saved[: -len(study.foundation)])
        study.index = AssemblyIndex.build(subject, study.index.allowed, expanded=True)
        if _ground_interfaces(study.index, foundation) != frozen_interfaces:
            raise ValueError("Checkpoint ground interfaces changed.")
        study.full = capture(study.source, subject, bounds, reference=initial_full.views)
        study.head = capture(
            study.source, subject, study.roi, clip=True, reference=initial_head.views
        )
        metrics = {
            name: fidelity(study.source, subject, evidence, discrete)
            for name, evidence in (("full", study.full), ("head", study.head))
        }
        summary = {name: _metric_summary(m) for name, m in metrics.items()}
        for name in summary:
            for key, value in summary[name].items():
                if not np.isclose(value, checkpoint["summary"][name][key], rtol=0, atol=1e-6):
                    raise ValueError(f"Checkpoint fidelity changed for {name} / {key}.")
        if not _passes(old, summary):
            raise ValueError("Checkpoint failed the frozen fidelity gate.")
        accepted = checkpoint["locallyAndGloballyValidatedPatches"]
        trials = checkpoint.get("regionsTried")
        pending = []
    while pending and trials < MAX_REGIONS and len(accepted) < MAX_PATCHES:
        if monotonic() - start > SEARCH_SECONDS:
            break
        cell, missing = pending.pop(0)
        if (cell, missing) in seen:
            continue
        seen.add((cell, missing))
        trials += 1
        result, options = run_region(study, cell, missing, expanded=True)
        ranked = sorted(
            zip(result["evaluated"], options, strict=True),
            key=lambda item: -item[0]["weightedGainPerAdditionalPart"],
        )
        for detail, option in ranked:
            if (
                option.method != "joint upright"
                or option.offset
                or not detail["passesFrozenGates"]
                or detail["gainMmRays"][1] <= 0
            ):
                continue
            # Rebuild into a candidate snapshot. Failure discards the entire
            # transaction, including placements, ownership, links and colours.
            trial = AssemblyIndex.build(
                tuple(study.index.placements.values()), study.index.allowed, expanded=True
            )
            renumber = dict(zip(study.index.placements, trial.placements, strict=True))
            if trial.replace(
                {renumber[i] for i in option.removed}, option.upright, study.subject_cap
            ):
                continue
            _, mechanics, checks = validate_foundation(trial, foundation, study.part_cap)
            if (
                checks["interfaceEdges"] != 880
                or _ground_interfaces(trial, foundation) != frozen_interfaces
            ):
                continue
            occupancy = mechanics.occupancy[:, :, FOUNDATION_HEIGHT:]
            if (
                occupancy & study.masks.hollow & ~study.masks.baseline_occupied
            ).sum() > MAX_NEW_CAVITY_CELLS or (occupancy & study.protected).any():
                continue
            subject = tuple(trial.placements.values())
            full = capture(study.source, subject, bounds, reference=initial_full.views)
            head = capture(
                study.source, subject, study.roi, clip=True, reference=initial_head.views
            )
            rows = full.samples.for_parts(len(subject))
            unchanged = set(study.index.placements.values())
            subject = tuple(
                apply_colour(part, choose(part, rows[i], full.samples).color)
                if part not in unchanged and len(rows[i])
                else part
                for i, part in enumerate(subject)
            )
            measured = {
                name: fidelity(study.source, subject, evidence, discrete)
                for name, evidence in (("full", full), ("head", head))
            }
            candidate_summary = {name: _metric_summary(m) for name, m in measured.items()}
            if not _passes(summary, candidate_summary):
                continue
            study.index = AssemblyIndex.build(subject, study.index.allowed, expanded=True)
            study.full, study.head = full, head
            metrics, summary = measured, candidate_summary
            accepted.append({**detail, "seed": cell, "wholeAssemblyMetrics": summary})
            _write(
                output / "principal-checkpoint.json",
                {
                    "locallyAndGloballyValidatedPatches": accepted,
                    "summary": summary,
                    "sourceSha256": SOURCE_SHA256,
                    "regionsTried": trials,
                    "status": "checkpoint pending export",
                    "placements": [
                        {
                            "partId": p.brick_type.part_id,
                            "position": asdict(p.position),
                            "orientationDegrees": p.orientation_degrees,
                            "color": p.color,
                        }
                        for p in (*[lift(p, FOUNDATION_HEIGHT) for p in subject], *study.foundation)
                    ],
                },
            )
            fresh_masks = replace(study.masks, baseline_occupied=occupancy)
            refreshed = [
                (candidate, gap)
                for candidate, gap in seed_order(study.index, fresh_masks, full, head)
                if candidate[2] > 1
                and max(abs(a - b) for a, b in zip(candidate, cell, strict=True))
                <= RESEED_RADIUS_CELLS
                and (candidate, gap) not in seen
            ][:MAX_REGIONS]
            pending = refreshed + pending
            break
    if not accepted:
        _write(
            output / "principal-result.json",
            {
                "selectedAssembly": "V8.7",
                "regionsTried": trials,
                "reason": "No proposed joint patch passed independent full-assembly gates.",
            },
        )
        return 2
    final, mechanical, checks = validate_foundation(study.index, foundation, study.part_cap)
    occupied = mechanical.occupancy[:, :, FOUNDATION_HEIGHT:]
    if (occupied & study.protected).any() or (
        occupied & study.masks.hollow & ~study.masks.baseline_occupied
    ).any():
        raise ValueError("Selected checkpoint violates protected material or hollow reservation.")
    canonical, inventory, ldraw = model_export(
        study.source,
        SOURCE_SHA256,
        final,
        mechanical,
        study.part_cap,
        trials,
        "incomplete",
        refined=True,
    )
    colours = [row["colorId"] for row in canonical["placements"]]
    physical = tuple(
        adapt_legacy(part, colour) for part, colour in zip(final, colours, strict=True)
    )
    type_ones = [row for row in ldraw.splitlines() if row.startswith("1 ")]
    if type_ones != [p.type_one() for p in physical]:
        raise ValueError("Canonical pose and LDraw export differ.")
    if Counter((p.part_id, p.color_id) for p in physical) != {
        (row["partId"], row["colorId"]): row["quantity"] for row in inventory["parts"]
    }:
        raise ValueError("Canonical physical pose and inventory differ.")
    if (
        canonical["placements"][-len(study.foundation) :]
        != _json(args.baseline / "canonical-lego-model.json")["placements"][
            -len(study.foundation) :
        ]
    ):
        raise ValueError("Serialized foundation changed.")
    physical_document = _canonical(physical, True)
    label_exports(
        canonical, physical_document, len(final) - len(study.foundation), len(study.foundation)
    )
    _write(output / "canonical-physical-poses.json", physical_document)
    _write(output / "canonical-lego-model.json", canonical)
    _write(output / "parts-list.json", inventory)
    (output / "model.ldr").write_text(
        ldraw.replace("Geometry-first V8 (", "Geometry-first V8.9 (", 1), encoding="utf-8"
    )
    _write(
        output / "mechanical-validation.json",
        {
            **{k: v for k, v in asdict(mechanical).items() if k != "occupancy"},
            **checks,
            "exactFoundationEngagements": len(frozen_interfaces),
            "loadBearingStability": "unevaluated",
        },
    )
    masks = study.masks
    with np.load(args.previous / "shell-plan.npz", allow_pickle=False) as prior:
        unreachable = prior["unreachable_shell"]
    plan = ShellPlan(masks.shell, masks.reinforcement, masks.hollow, unreachable, ())
    coverage = _coverage(
        SourceVolume(np.zeros_like(occupied), study.index.allowed, masks.observed, 0, 0),
        plan,
        occupied,
        study.roi,
    )
    _write(
        output / "material-accounting.json",
        {
            "historicalCoverage": coverage,
            "historicProtectedOccupied": int((occupied & study.protected).sum()),
            "additionalCavityCells": int(
                (occupied & masks.hollow & ~masks.baseline_occupied).sum()
            ),
            "intentionalHollowCellsRetained": int((masks.hollow & ~occupied).sum()),
            "experimentallyAuthorizedExteriorMm3": 0,
            "partCap": study.part_cap,
            "wholeCellOccupancyUsesV87CentreConvention": True,
            "subjectBaselinePhysicalBodies": measure_physical(initial, occupied.shape),
            "subjectSelectedPhysicalBodies": measure_physical(
                tuple(study.index.placements.values()), occupied.shape
            ),
        },
    )
    _write(
        output / "principal-fidelity-metrics.json",
        {"v87": frozen["v87"], "v89": metrics, "summary": {"v87": old, "v89": summary}},
    )
    visual, audit = _authentic_visual(
        final, args.ldraw_root, output / "actual-assembly.glb", colour_ids=colours
    )
    _write(output / "export-audit.json", audit)
    old_parts = (*(lift(p, FOUNDATION_HEIGHT) for p in initial), *study.foundation)
    old_colours = [
        row["colorId"] for row in _json(args.baseline / "canonical-lego-model.json")["placements"]
    ]
    old_visual, _ = _authentic_visual(old_parts, args.ldraw_root, None, colour_ids=old_colours)
    shift = FOUNDATION_HEIGHT * float(CELL_MM[2])
    paired = (
        ("V8.7", old_visual, old_parts, len(initial)),
        ("V8.9", visual, final, len(study.index.placements)),
    )
    head_panels = [
        (
            label,
            _crop(
                select_faces(mesh, mesh.part_indices < subject_count, elevation_mm=shift), study.roi
            ),
            placement_colours(parts),
        )
        for label, mesh, parts, subject_count in paired
    ]
    comparison(output / "head-colour.png", study.source, head_panels, study.roi, clip=True)
    comparison(
        output / "head-monochromatic.png",
        study.source,
        head_panels,
        study.roi,
        clip=True,
        monochrome=True,
    )
    full_panels = [
        (
            label,
            select_faces(mesh, np.ones(len(mesh.triangles), dtype=bool), elevation_mm=shift),
            placement_colours(parts),
        )
        for label, mesh, parts, _ in paired
    ]
    full_bounds = bounds.copy()
    full_bounds[0, 2] -= shift
    comparison(output / "full-sculpture.png", study.source, full_panels, full_bounds)
    _inspection(output, study, initial_head, head_panels)
    _write(
        output / "supplemental-geometric-metrics.json",
        {
            "head": region_changes(initial_head, study.head),
            "full": region_changes(initial_full, study.full),
        },
    )
    patch_sheet(
        output / "before-after-local.png", head_panels, [p["seed"] for p in accepted][:3], study.roi
    )
    patch_comparisons(output, study.source, head_panels, accepted, study.roi)
    cut_y = int(np.argmax(masks.hollow.sum(axis=(0, 2))))
    keep = np.asarray([part.position.y >= cut_y for part in final])
    save_inspection_sheet(
        output / "interior-cutaway.png",
        [
            (
                f"Cut at Y={cut_y}",
                select_faces(visual, keep[visual.part_indices]),
                placement_colours(final),
            )
        ],
        bounds,
        VIEWS,
    )
    _write(
        output / "principal-result.json",
        {
            "selectedAssembly": "V8.9",
            "parts": len(final),
            "acceptedPatches": accepted,
            "regionsTried": trials,
            "summary": {"v87": old, "v89": summary},
        },
    )
    return 0
