"""Append an authored V8.14 assembly to the matched frozen inspection views."""

import argparse
from typing import Any

import numpy as np

from app.conversion.core import BrickPlacement
from app.conversion.geometry_first_v8 import CELL_MM
from app.conversion.v83_mechanics import envelope
from app.conversion.v83_surface import capture, depth_measurement, evaluate_colours
from app.conversion.v85_foundation import FOUNDATION_HEIGHT, lift
from app.conversion.v87_run import _saved_placements
from app.conversion.v813_coverage import placement_record, stock_shapes
from scripts.run_geometry_first_v88 import _json, _write
from scripts.run_geometry_first_v812 import check_memory, prepare
from scripts.run_geometry_first_v813 import render_comparison


def measure_regional_appearance(args: argparse.Namespace) -> None:
    source, _, features = prepare(args)
    archived = _json(args.bridge / "canonical-lego-model.json")
    count = _json(args.bridge / "part-allocation.json")["foundation"]
    original = tuple(lift(p, -FOUNDATION_HEIGHT) for p in _saved_placements(archived)[:-count])

    def key(row: dict[str, Any]) -> tuple[Any, ...]:
        return row["partId"], tuple(row["position"]), row["rotation"], row["colour"]

    original_by_pose = {key(placement_record(p)): p for p in original}
    stock = {(p.part.part_id, p.angle): p for p in stock_shapes()}

    def decode(row: dict[str, Any]) -> BrickPlacement:
        pose = key(row)
        if pose in original_by_pose:
            return original_by_pose[pose]
        part_id, position, rotation, colour = pose
        return stock[part_id, rotation].place(position, colour)

    rows = []
    before = None
    for row in _json(args.output / "regional-comparison.json"):
        seed = tuple(row["seed"])
        removed = row.get("removed", []) if row.get("status") == "accepted" else []
        added = row.get("added", [])
        if row["method"] == "add-only":
            added = [item["part"] for transaction in row["accepted"] for item in transaction]
        if not added:
            rows.append({"seed": seed, "method": row["method"], "poseChanged": False})
            continue
        peak = np.asarray(seed)
        low, high = peak - (5, 5, 7), peak + (6, 6, 8)
        bounds = np.asarray((low, high)) * CELL_MM
        local = tuple(
            p
            for p in original
            if all(
                s.start < b and a < s.stop for s, a, b in zip(envelope(p), low, high, strict=True)
            )
        )
        removed_parts = {decode(p) for p in removed}
        after = (*[p for p in local if p not in removed_parts], *(decode(p) for p in added))
        if before is None or before[0] != seed:
            before = seed, capture(source, local, bounds, clip=True)
        original_evidence = before[1]
        candidate_evidence = capture(
            source, after, bounds, clip=True, reference=original_evidence.views
        )
        comparison = {}
        for name, parts, evidence in (
            ("before", local, original_evidence),
            ("after", after, candidate_evidence),
        ):
            comparison[name] = {
                "colour": evaluate_colours(parts, evidence),
                "views": {
                    view: depth_measurement(frame, evidence.source_normals, evidence.body_normals)
                    for view, frame in evidence.views.items()
                },
            }
        rows.append({"seed": seed, "method": row["method"], "poseChanged": True, **comparison})
        check_memory()
    _write(args.output / "regional-appearance.json", rows)
    spatial = {}
    for path in sorted(args.output.rglob("missing-material-and-attachment.npz")):
        with np.load(path, allow_pickle=False) as archive:
            occupied = archive["historicalCellCentreOccupied"]
            direct, optimistic = archive["directlyAttachable"], archive["optimisticallyReachable"]
            classes = {}
            for name in (
                "adaptiveShell",
                "adaptiveReinforcement",
                "historicalShell",
                "historicalReinforcement",
            ):
                omitted = archive[name] & ~occupied
                classes[name] = {
                    label: np.bincount(
                        features.region_ids[mask], minlength=len(features.scores)
                    ).tolist()
                    for label, mask in (
                        ("missing", omitted),
                        ("direct", omitted & direct),
                        ("optimistic", omitted & optimistic),
                        ("firstHitProjected", omitted & features.projected),
                    )
                }
            spatial[path.parent.relative_to(args.output).as_posix()] = classes
    _write(args.output / "material-by-feature-region.json", spatial)


def render(args: argparse.Namespace, winner: str | None) -> None:
    if winner is None:
        raise ValueError("No independently validated V8.14 assembly is available.")
    path = args.output / winner
    archived_args = argparse.Namespace(**vars(args))
    archived_args.output = args.previous
    render_comparison(
        archived_args,
        additional=(f"V8.14 {winner} diagnostic", path),
        destination=args.output,
    )
    examples = []
    for arm in ("bridge", "compact", "support-aware"):
        folder = args.output / arm
        if (folder / "result.json").exists():
            examples.extend(
                (arm, row)
                for row in _json(folder / "regional-replacement.json")
                if row["status"] == "accepted"
            )
    if examples:
        # V8.12-B is an existing row in the comparison and the exact
        # before-state for bridge repairs.
        arm, replacement = min(
            examples, key=lambda example: (example[0] != "bridge", example[1]["netParts"])
        )
        render_comparison(
            archived_args,
            only="regional-stock-replacement",
            additional=(f"V8.14 {arm} diagnostic", args.output / arm),
            destination=args.output,
            replacement_seed=tuple(replacement["seed"]),
        )
        _write(args.output / "regional-stock-replacement.json", {"arm": arm, **replacement})
    measure_regional_appearance(args)
