"""Offline M6A.1 matched replays and authored audit; never overwrite evidence."""

import argparse
import json
from collections import Counter
from pathlib import Path
from time import monotonic

import numpy as np

from app.conversion import mixed_stock_qualification as m
from app.conversion import specialised_reconstruction as r
from app.conversion.v8_visuals import rasterize
from app.conversion.v83_mechanics import AssemblyIndex
from app.conversion.v83_refinement import _loss
from scripts.run_catalogue_milestone_5a import (
    authentic_mesh,
    evidence,
    fixture,
    historical_reconstruct,
    stock,
    surface_metrics,
    target_prism,
)


def mixed_fixture(key: str, angle: int = 0) -> tuple[AssemblyIndex, np.ndarray]:
    """Independent target: unchanged platform/historical slope plus ideal incline."""
    x, y = (3, 0) if angle in (90, 270) else (4 - r.PART_BY_ID[key].length_studs, 1)
    parts = (
        stock("3020"),
        stock("3024", z=1),
        stock("3024", z=2),
        stock(key, x=x, y=y, z=1, angle=angle),
    )
    index = AssemblyIndex.build(parts, np.ones((4, 4, 4), bool), expanded=True)
    target = np.concatenate(
        (
            r.placement_triangles(parts[0]),
            r.placement_triangles(parts[-1]),
            target_prism(((0.0, 1.5), (1.0, 3.0)), 1),
        )
    )
    return index, target


def authored_metrics(
    parts: tuple[r.BrickPlacement, ...], frames: tuple[dict[str, r.View], ...]
) -> dict[str, object]:
    mesh = authentic_mesh(parts)
    total, rays, missing, excess = 0.0, 0, 0, 0
    per_view = {}
    for name, view in frames[0].items():
        frame = rasterize(mesh, view.camera)
        mask = frame.visible | view.source.visible
        total += float(_loss(view.source.depth[mask], frame.depth[mask]).sum())
        rays += int(mask.sum())
        missing += int((view.source.visible & ~frame.visible).sum())
        excess += int((frame.visible & ~view.source.visible).sum())
        per_view[name] = {
            "missingPixels": int((view.source.visible & ~frame.visible).sum()),
            "excessPixels": int((frame.visible & ~view.source.visible).sum()),
        }
    return {
        "geometryPolicy": "authentic authored triangles including studs and cavities",
        "sourceSurfaceLossMm": total / max(1, rays),
        "lossSumMmRays": total,
        "evaluatedRays": rays,
        "missingSilhouettePixels": missing,
        "excessSilhouettePixels": excess,
        "perViewSilhouette": per_view,
    }


def measured(
    result: r.Result, index: AssemblyIndex, frames: tuple[dict[str, r.View], ...]
) -> dict[str, object]:
    parts = result.placements
    historical = tuple(index.placements.values())
    # Independent audit scope is identical for all three arms; it does not grant
    # fitting admission to H0/H1 or relabel historical validation as stud-aware.
    try:
        m.validate_fixture(parts)
    except ValueError as error:
        validation: dict[str, object] = {"verified": False, "limitation": str(error)}
    else:
        validation = {
            "verified": True,
            "bodyCollisions": 0,
            "studClearanceViolations": 0,
            "unsupported": 0,
            "unevaluated": 0,
            "connectedComponents": len(r.components(r.nominal_links(parts, mixed_stock=True))),
        }
        validation["scope"] = "independent M6A.1 nominal body/stud/grounding audit"
        failure, _ = r.validate_trial(
            historical, (), parts, index.allowed, frozenset(), 12, mixed_stock=True
        )
        validation["completeConstraintFailure"] = failure
    old_edges = {
        (a, b) for a in historical for b in historical if a != b and m.nominal_contact(a, b)
    }
    new_edges = {(a, b) for a in parts for b in parts if a != b and m.nominal_contact(a, b)}
    retained = set(historical) & set(parts)
    authored_candidates = []
    for candidate in result.candidates:
        if "scored" not in candidate.stages:
            continue
        # A scored proposal has passed mechanics; inspect its actual support
        # arrangement, rather than rendering the proposed slope in isolation.
        proposal = tuple(index.placements[i] for i in candidate.retained) + (
            candidate.placement,
            *candidate.support,
        )
        authored_candidates.append(
            {
                "partId": candidate.placement.brick_type.part_id,
                "rotation": candidate.placement.orientation_degrees,
                "conservativeChangedRayGainMm": candidate.gain,
                "selected": "independently accepted" in candidate.stages,
                "authoredVisualMetrics": authored_metrics(proposal, frames),
            }
        )
    return {
        **result.record(),
        "conservativeMetrics": surface_metrics(parts, frames),
        "authoredVisualMetrics": authored_metrics(parts, frames),
        "authoredScoredCandidates": authored_candidates,
        "mechanicalValidation": validation,
        "protectedVolume": "empty protected set in these replay fixtures",
        "retainedDependencies": {
            "removedEdges": len(old_edges - new_edges),
            "addedEdges": len(new_edges - old_edges),
            "lostRetainedDirections": sum(
                int(any(b == p for _, b in old_edges) and not any(b == p for _, b in new_edges))
                + int(any(a == p for a, _ in old_edges) and not any(a == p for a, _ in new_edges))
                for p in retained
            ),
        },
        "identityFunnel": {
            key: dict(
                Counter(
                    stage
                    for c in result.candidates
                    if c.placement.brick_type.part_id == key
                    for stage in c.stages
                )
            )
            for key in r.EXPERIMENTAL_IDS
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=False)
    replays = {}
    rectangular = {}
    for key in r.EXPERIMENTAL_IDS:
        for flat in (False, True):
            name = f"{key}-{'flat' if flat else 'incline'}"
            original, target, seed = fixture(key, flat=flat)
            local = AssemblyIndex.build(
                tuple(original.placements.values()), original.allowed, expanded=True
            )
            history = historical_reconstruct(
                local,
                iter(((seed, False),)),
                evidence(local, target),
                12,
                r.DEFAULT_LIMITS.trials,
                monotonic() + r.DEFAULT_LIMITS.seconds,
            )
            frames = evidence(local, target)
            arms = {}
            for arm, mixed, ids in (
                ("H0", False, ()),
                ("H1", False, r.EXPERIMENTAL_IDS),
                ("H2", True, r.EXPERIMENTAL_IDS),
            ):
                result = r.reconstruct(
                    local,
                    iter(((seed, False),)),
                    frames,
                    12,
                    admission=r.Admission(frozenset(ids)),
                    mixed_stock=mixed,
                )
                arms[arm] = measured(result, local, frames)
            replays[name] = {
                "historicalPass": history.record(),
                "arms": arms,
                "targetTrianglesMm": target.tolist(),
                "seed": seed,
            }
            rectangular[name] = {}
            for arm, mixed in (("M5A", False), ("M6A1", True)):
                original_frames = evidence(original, target)
                result = r.reconstruct(
                    original,
                    iter(((seed, False),)),
                    original_frames,
                    12,
                    admission=r.Admission(frozenset(r.EXPERIMENTAL_IDS)),
                    mixed_stock=mixed,
                )
                rectangular[name][arm] = measured(result, original, original_frames)
            print(
                name,
                {k: v["conservativeMetrics"]["sourceSurfaceLossMm"] for k, v in arms.items()},
                flush=True,
            )
    coexistence = {}
    for key in sorted(m.HISTORICAL_IDS):
        for angle in r.q.QUARTER_TURNS:
            index, target = mixed_fixture(key, angle)
            frames = evidence(index, target)
            result = r.reconstruct(
                index,
                iter((((0, 0, 2), False),)),
                frames,
                12,
                admission=r.Admission(frozenset(("54200",))),
                mixed_stock=True,
            )
            if not any("final surviving" in c.stages for c in result.candidates):
                raise AssertionError(f"No generated mixed installation: {key}/{angle}")
            coexistence[f"{key}/{angle}"] = measured(result, index, frames)
    (args.output_dir / "results.json").write_text(
        json.dumps(
            {
                "matchedHistorical": replays,
                "rectangularControls": rectangular,
                "mixedCoexistence": coexistence,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
