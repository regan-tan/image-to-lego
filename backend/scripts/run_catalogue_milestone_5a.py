"""Offline synthetic M5A A/B controls; refuses to overwrite evidence directories."""

import argparse
import json
from collections import Counter
from dataclasses import asdict, replace
from pathlib import Path
from textwrap import fill
from time import monotonic

import numpy as np
from PIL import Image, ImageDraw

from app.conversion import specialised_reconstruction as r
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.part_coordinates import visual_offset
from app.conversion.part_geometry import load_part_geometry
from app.conversion.v8_outputs import placement_triangles_mm
from app.conversion.v8_visuals import camera_for, rasterize
from app.conversion.v83_mechanics import AssemblyIndex, validate_final
from app.conversion.v83_refinement import _loss
from app.conversion.v83_surface import ORTHOGRAPHIC_VIEWS, View
from app.conversion.v84_reconstruction import reconstruct as historical_reconstruct

FIXTURE_PIXELS = 160


def stock(key: str, x: int = 0, y: int = 0, z: int = 0, angle: int = 0) -> BrickPlacement:
    return BrickPlacement(PART_BY_ID[key], GridPosition(x, y, z), angle, "black")


def target_prism(profile: tuple[tuple[float, float], ...], width: int) -> np.ndarray:
    """Independently specified ideal object cross-section, in stud/plate units."""
    polygon = [(0.0, 1.0), (profile[-1][0], 1.0)] + list(reversed(profile))
    vertices = np.asarray([(x, y, z) for y in (0, width) for x, z in polygon])
    n = len(polygon)
    faces = []
    for i in range(1, n - 1):
        faces.extend(((0, i + 1, i), (n, n + i, n + i + 1)))
    for i in range(n):
        j = (i + 1) % n
        faces.extend(((i, j, n + j), (i, n + j, n + i)))
    return vertices[np.asarray(faces)] * (8, 8, 3.2)


def fixture(
    key: str, *, flat: bool = False
) -> tuple[AssemblyIndex, np.ndarray, tuple[int, int, int]]:
    if key == "54200":
        baseline = (stock("3024"), stock("3024", z=1), stock("3024", z=2))
        profile, width = ((0.0, 1.5), (1.0, 3.0)), 1
    elif key == "3039":
        baseline = (stock("3022"), stock("3003", z=1))
        profile, width = ((0.0, 1.5), (1.0, 4.0), (2.0, 4.0)), 2
    elif key == "3298":
        baseline = (stock("3021"), stock("3002", z=1))
        profile, width = ((0.0, 1.5), (2.0, 4.0), (3.0, 4.0)), 2
    else:
        raise ValueError(key)
    part = PART_BY_ID[key]
    allowed = np.ones((part.length_studs, part.width_studs, part.height_plates + 1), bool)
    index = AssemblyIndex.build(baseline, allowed, expanded=True)
    target = (
        np.concatenate([r.placement_triangles(p) for p in baseline])
        if flat
        else np.concatenate((r.placement_triangles(baseline[0]), target_prism(profile, width)))
    )
    return index, target, (0, 0, part.height_plates)


def evidence(index: AssemblyIndex, target: np.ndarray) -> tuple[dict[str, View], ...]:
    before = np.concatenate([r.placement_triangles(p) for p in index.placements.values()])
    bounds = np.asarray(((0, 0, 0), np.asarray(index.allowed.shape) * (8, 8, 3.2)))
    views = {}
    for name, axes in ORTHOGRAPHIC_VIEWS.items():
        camera = camera_for(bounds, axes, FIXTURE_PIXELS)
        views[name] = View(camera, rasterize(target, camera), rasterize(before, camera))
    return (views,)


def surface_metrics(
    parts: tuple[BrickPlacement, ...], frames: tuple[dict[str, View], ...]
) -> dict[str, object]:
    mesh = np.concatenate([r.placement_triangles(p) for p in parts])
    total, rays, missing, excess = 0.0, 0, 0, 0
    for view in frames[0].values():
        frame = rasterize(mesh, view.camera)
        mask = frame.visible | view.source.visible
        total += float(_loss(view.source.depth[mask], frame.depth[mask]).sum())
        rays += int(mask.sum())
        missing += int((view.source.visible & ~frame.visible).sum())
        excess += int((frame.visible & ~view.source.visible).sum())
    return {
        "partCounts": dict(Counter(p.brick_type.part_id for p in parts)),
        "sourceSurfaceLossMm": total / max(rays, 1),
        "lossSumMmRays": total,
        "evaluatedRays": rays,
        "missingSilhouettePixels": missing,
        "excessSilhouettePixels": excess,
    }


def metrics(
    parts: tuple[BrickPlacement, ...],
    frames: tuple[dict[str, View], ...],
    baseline: tuple[BrickPlacement, ...] | None = None,
) -> dict[str, object]:
    r.q.validate_fixture(parts)
    changes = None
    if baseline is not None:
        retained = set(baseline) & set(parts)
        old_edges = {
            (lower, upper)
            for lower in baseline
            for upper in baseline
            if (lower in retained or upper in retained) and r.q.nominal_contact(lower, upper)
        }
        new_edges = {
            (lower, upper)
            for lower in parts
            for upper in parts
            if (lower in retained or upper in retained) and r.q.nominal_contact(lower, upper)
        }
        lost_directions = 0
        for p in retained:
            had_lower = any(upper == p for _, upper in old_edges)
            has_lower = any(upper == p for _, upper in new_edges)
            had_upper = any(lower == p for lower, _ in old_edges)
            has_upper = any(lower == p for lower, _ in new_edges)
            lost_directions += int(had_lower and not has_lower) + int(had_upper and not has_upper)
        changes = {
            "removedAttachmentEdges": len(old_edges - new_edges),
            "addedAttachmentEdges": len(new_edges - old_edges),
            "lostRetainedSupportDirections": lost_directions,
        }
    return {
        **surface_metrics(parts, frames),
        "collisionPairs": 0,
        "unsupported": 0,
        "unevaluated": 0,
        "protectedViolations": 0,
        "connectedComponents": len(r.components(r.nominal_links(parts))),
        "retainedDependencyChanges": changes,
    }


def historical_controls(
    index: AssemblyIndex, target: np.ndarray, seed: r.Cell
) -> dict[str, object]:
    """Also exercise the real unchanged historical pass before optional admission."""
    arms = {}
    for name, ids in (("A0", ()), ("A1", r.EXPERIMENTAL_IDS)):
        local = AssemblyIndex.build(tuple(index.placements.values()), index.allowed, expanded=True)
        frames = evidence(local, target)
        history = historical_reconstruct(
            local,
            iter(((seed, False),)),
            frames,
            12,
            r.DEFAULT_LIMITS.trials,
            monotonic() + r.DEFAULT_LIMITS.seconds,
        )
        refined_frames = evidence(local, target)
        result = r.reconstruct(
            local, iter(((seed, False),)), refined_frames, 12, admission=r.Admission(frozenset(ids))
        )
        if any(p.brick_type.part_id in r.EXPERIMENTAL_IDS for p in result.placements):
            mechanical = metrics(
                result.placements, refined_frames, tuple(local.placements.values())
            )
        else:
            validated, details = validate_final(local, r.components(index.links), 12)
            mechanical = {"historicalValidatorPassed": validated.passed, "details": details}
        arms[name] = {
            "historicalPass": history.record(),
            "experimentalPass": result.record(),
            "surfaceMetrics": surface_metrics(result.placements, refined_frames),
            "mechanicalValidation": mechanical,
        }
    return arms


def authentic_mesh(parts: tuple[BrickPlacement, ...]) -> np.ndarray:
    meshes = []
    for p in parts:
        visual = load_part_geometry(p.brick_type.part_id)
        if visual is None:
            raise ValueError("Missing authentic inspection geometry")
        local = np.asarray(visual.positions).reshape(-1, 3)
        local = local + visual_offset(p.brick_type.part_id)
        triangles = local[np.asarray(visual.indices).reshape(-1, 3)]
        meshes.append(placement_triangles_mm(p, triangles))
    return np.concatenate(meshes)


def inspection(
    path: Path,
    index: AssemblyIndex,
    target: np.ndarray,
    result: r.Result,
    frames: tuple[dict[str, View], ...],
) -> None:
    camera = frames[0]["front"].camera
    panels = [
        ("Ideal target", target),
        ("Rectangular baseline", authentic_mesh(tuple(index.placements.values()))),
        ("Accepted final (authentic)", authentic_mesh(result.placements)),
    ]
    valid = [c for c in result.candidates if "within bounds" in c.stages]
    if valid:
        shown = next((c for c in valid if c.failure), valid[0])
        panels.append(
            (
                f"Proposed {shown.placement.orientation_degrees}:\n"
                f"{fill(shown.failure or 'accepted', 25)}",
                authentic_mesh((shown.placement,)),
            )
        )
    canvas = Image.new("RGB", (FIXTURE_PIXELS * len(panels), FIXTURE_PIXELS + 128), "white")
    draw = ImageDraw.Draw(canvas)
    for column, (label, mesh) in enumerate(panels):
        frame = rasterize(mesh, camera)
        pixels = np.full((FIXTURE_PIXELS, FIXTURE_PIXELS, 3), 242, np.uint8)
        pixels[frame.visible] = (55, 105, 155)
        canvas.paste(Image.fromarray(pixels), (column * FIXTURE_PIXELS, 48))
        draw.text((column * FIXTURE_PIXELS + 3, 4), label, fill="black")
    accepted = [c for c in result.candidates if "final surviving" in c.stages]
    if accepted:
        candidate = accepted[0]
        lo, hi = r.q.body_bounds_mm(candidate.placement)
        points = (np.asarray((lo, hi)) - camera.center) @ camera.basis[:2].T
        pixels = points * (camera.pixels_per_mm, -camera.pixels_per_mm) + (camera.size - 1) / 2
        left, right = sorted(pixels[:, 0])
        top, bottom = sorted(pixels[:, 1])
        draw.rectangle((left, top + 48, right, bottom + 48), outline="orange", width=2)
        for p in result.placements:
            for connector in r.q.qualification_connectors(p):
                point = np.asarray(connector.coordinate) * r.q.MM_SCALE
                xy = (point - camera.center) @ camera.basis[:2].T
                x, y = xy * (camera.pixels_per_mm, -camera.pixels_per_mm) + (camera.size - 1) / 2
                x, y = x + 2 * FIXTURE_PIXELS, y + 48
                draw.ellipse((x - 2, y - 2, x + 2, y + 2), fill="green")
    draw.text(
        (3, FIXTURE_PIXELS + 56),
        f"Generated {len(result.candidates)}; "
        f"scored {sum('scored' in c.stages for c in result.candidates)}; "
        f"accepted {len(accepted)}.\nOrange: candidate region; green: nominal interfaces.",
        fill="black",
    )
    draw.text(
        (3, FIXTURE_PIXELS + 96),
        "Final assembly: nominal collision / stud clearance / grounding validated.\n"
        "See JSON for full rejection funnel. Mechanical strength is unverified.",
        fill="black",
    )
    canvas.save(path)


def negative_controls() -> dict[str, object]:
    mask = np.ones((4, 3, 7), bool)
    cases = {
        "retained-body-collision": (stock("3022"), stock("3039", z=1), stock("3005", z=1)),
        "wrong-mating-plane": (stock("3005", x=1), stock("3039", z=2)),
        "unsupported-counterpart": (stock("4286"), stock("54200", z=3)),
        "cheese-top-support": (stock("3024"), stock("54200", z=1), stock("3024", z=3)),
        "3039-roof-support": (stock("3022"), stock("3039", z=1), stock("3024", z=4)),
        "3298-roof-support": (stock("3021"), stock("3298", z=1), stock("3024", z=4)),
        "specialised-mating": (stock("3022"), stock("3039", z=1), stock("54200", x=1, z=4)),
        "incorrect-orientation": (replace(stock("54200"), orientation_degrees=45),),
    }
    results: dict[str, object] = {}
    for name, parts in cases.items():
        failure, passed = r.validate_trial((), (), parts, mask, frozenset(), 12)
        if failure is None:
            raise AssertionError(f"Negative control accepted: {name}")
        results[name] = {
            "failure": failure,
            "passedStages": passed,
            "proposed": [r.pose_record(p) for p in parts],
            "installed": False,
        }
    try:
        r.Admission(frozenset(("50950",)))
    except ValueError as error:
        results["50950-admission"] = {"failure": str(error), "installed": False}
    else:
        raise AssertionError("50950 admission did not fail closed")
    # Empty elevated local region: a valid baseline exists, while new stock is
    # screened independently against material, protected volume and part limits.
    index = AssemblyIndex.build((stock("3024"),), np.ones((1, 1, 4), bool), expanded=True)
    target = np.concatenate(
        (r.placement_triangles(stock("3024")), target_prism(((0.0, 2.5), (1.0, 4.0)), 1))
    )
    frames = evidence(index, target)
    for name in ("no-legal-support", "protected-volume", "candidate-budget", "part-budget"):
        allowed = index.allowed.copy()
        if name == "no-legal-support":
            allowed[0, 0, 1] = False
        local = AssemblyIndex.build((stock("3024"),), allowed, expanded=True)
        protected = frozenset(((0, 0, 8),)) if name == "protected-volume" else frozenset()
        limits = r.Limits(trials=0) if name == "candidate-budget" else r.DEFAULT_LIMITS
        result = r.reconstruct(
            local,
            iter((((0, 0, 2), True),)),
            frames,
            2 if name == "part-budget" else 12,
            admission=r.Admission(frozenset(("54200",))),
            protected=protected,
            limits=limits,
        )
        if result.placements != tuple(local.placements.values()):
            raise AssertionError(f"Negative control installed: {name}")
        results[name] = result.record()
    # A complete rollback after passing mechanics but failing unchanged selection.
    flat, flat_target, seed = fixture("54200", flat=True)
    result = r.reconstruct(
        flat,
        iter(((seed, False),)),
        evidence(flat, flat_target),
        12,
        admission=r.Admission(frozenset(("54200",))),
    )
    results["selection-rollback"] = result.record()
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=False)
    results = {}
    for key in r.EXPERIMENTAL_IDS:
        for flat in (False, True):
            name = f"{key}-{'flat' if flat else 'incline'}"
            index, target, seed = fixture(key, flat=flat)
            frames = evidence(index, target)
            baseline = tuple(index.placements.values())
            arms = {}
            for arm, ids in (
                ("A0", ()),
                ("A1", r.EXPERIMENTAL_IDS),
                *((f"only-{k}", (k,)) for k in r.EXPERIMENTAL_IDS),
            ):
                result = r.reconstruct(
                    index, iter(((seed, False),)), frames, 12, admission=r.Admission(frozenset(ids))
                )
                arms[arm] = {
                    **result.record(),
                    "metrics": metrics(result.placements, frames, baseline),
                }
                if arm == "A1":
                    inspection(args.output_dir / f"{name}.png", index, target, result, frames)
            results[name] = {
                "before": metrics(baseline, frames, baseline),
                "arms": arms,
                "seed": seed,
                "targetTrianglesMm": target.tolist(),
                "matchedHistoricalControls": historical_controls(index, target, seed),
            }
            print(name, arms["A1"]["metrics"], flush=True)
    (args.output_dir / "results.json").write_text(
        json.dumps(
            {
                "limits": asdict(r.DEFAULT_LIMITS),
                "fixtures": results,
                "negativeControls": negative_controls(),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
