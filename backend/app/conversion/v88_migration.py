"""Read-only verification of the frozen V8.6 and V8.7 artifacts."""

from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from typing import Any

import numpy as np

from app.conversion import core, ldraw_importer
from app.conversion.geometry_first_v8 import SourceVolume, prepare_source
from app.conversion.part_geometry import load_part_geometry
from app.conversion.v8_outputs import placement_triangles_mm, voxel_surface
from app.conversion.v83_mechanics import AssemblyIndex, body_triangles
from app.conversion.v83_surface import capture
from app.conversion.v84_parts import _world_interfaces
from app.conversion.v85_foundation import FOUNDATION_HEIGHT, Foundation, lift, validate_foundation
from app.conversion.v86_inspection import fidelity
from app.conversion.v86_run import _coverage, _grid_bounds
from app.conversion.v86_shell import ShellPlan
from app.conversion.v87_run import _metric_summary, _saved_placements
from app.conversion.v88_pose import (
    LDU_PER_PLATE,
    LDU_PER_STUD,
    MM_PER_LDU,
    PhysicalPlacement,
    Vector,
    adapt_legacy,
    grid_to_ldu,
)

SOURCE_SHA256 = "498b297b44ba6b4fce1547454290be06d2cd6ea977e46c266ba2c7d4f00f4456"
METRIC_TOLERANCE = 1e-7
# Importer rounds coordinates to six decimal places in grid units.
VISUAL_TOLERANCE_LDU = 2e-5
GRID_LDU = np.array((LDU_PER_STUD, LDU_PER_STUD, LDU_PER_PLATE))


def raw_triangles(root: Path, ldraw_id: str) -> np.ndarray:
    resolved = root.resolve()
    name = f"{ldraw_id}.dat"
    path = ldraw_importer._resolve_reference(resolved, resolved / "parts" / name, name)
    triangles: list[tuple[ldraw_importer.Point, ldraw_importer.Point, ldraw_importer.Point]] = []
    ldraw_importer._read_file(
        resolved, path, ldraw_importer.IDENTITY, ldraw_importer.ORIGIN, False, (), triangles
    )
    return np.asarray(triangles)


def geometry_audit(
    root: Path, physical: tuple[PhysicalPlacement, ...]
) -> dict[str, dict[str, object]]:
    """Compare each legacy visual asset with its authentic exported part frame."""
    differences = {}
    for part_id, part in sorted({p.part_id: p for p in physical}.items()):
        raw = raw_triangles(root, part.ldraw_id)
        local = raw @ np.asarray(part.source_basis).T + part.source_origin
        geometry = load_part_geometry(part_id)
        if geometry is None:
            raise ValueError(f"Missing frozen visual asset for {part_id}.")
        preview = np.asarray(geometry.positions).reshape(-1, 3) * GRID_LDU
        authentic = local.reshape(-1, 3)
        # The importer emits the same vertex stream. For a symmetric mould the
        # handed axis correction can permute vertices, so compare unique geometry.
        actual = np.unique(authentic, axis=0)
        saved = np.unique(preview, axis=0)
        # Compare both directions without adding a spatial-search dependency.
        maximum = 0.0
        for left, right in ((actual, saved), (saved, actual)):
            for start in range(0, len(left), 64):
                delta = left[start : start + 64, None, :] - right[None, :, :]
                maximum = max(maximum, float(np.max(np.min(np.sum(delta**2, axis=2), axis=1))))
        differences[part_id] = {
            "equivalentVertexLocations": maximum <= VISUAL_TOLERANCE_LDU**2,
            "maxNearestVertexDiscrepancyMm": maximum**0.5 * MM_PER_LDU,
            "legacyVisualBoundsLdu": [preview.min(axis=0).tolist(), preview.max(axis=0).tolist()],
            "ldrawBoundsLdu": [authentic.min(axis=0).tolist(), authentic.max(axis=0).tolist()],
        }
    return differences


def verify_migration(
    source_bytes: bytes,
    baseline: Path,
    previous: Path,
    ldraw_root: Path,
    artifacts: dict[str, Any],
) -> tuple[PhysicalPlacement, ...]:
    """Verify the exact legacy adapter, frozen mechanics/material and fixed-frame fidelity."""
    canonical, prior, state, metrics = (
        artifacts[key] for key in ("canonical", "prior", "state", "metrics")
    )
    digest = sha256(source_bytes).hexdigest()
    if {digest, state["sourceSha256"], canonical["metadata"]["sourceSha256"]} != {SOURCE_SHA256}:
        raise ValueError("Source does not match the frozen V8.7 SHA-256.")
    placements = _saved_placements(canonical)
    rows = canonical["placements"]
    physical = tuple(
        adapt_legacy(placement, row["colorId"])
        for placement, row in zip(placements, rows, strict=True)
    )
    split = state["subjectParts"]
    if rows[split:] != prior["placements"][len(prior["placements"]) - state["foundationParts"] :]:
        raise ValueError("Foundation differs from the frozen V8.6 placements.")
    if canonical["metadata"]["subjectToCanonicalTranslationStudsPlates"] != [
        0,
        0,
        FOUNDATION_HEIGHT,
    ]:
        raise ValueError("Unexpected frozen foundation translation.")
    saved_lines = (baseline / "model.ldr").read_text().splitlines()
    if [line for line in saved_lines if line.startswith("1 ")] != [p.type_one() for p in physical]:
        raise ValueError("Physical poses disagree with the saved LDraw export.")
    counts = Counter((p.part_id, p.color_id) for p in physical)
    inventory = artifacts["inventory"]
    if inventory["totalParts"] != len(physical) or counts != {
        (r["partId"], r["colorId"]): r["quantity"] for r in inventory["parts"]
    }:
        raise ValueError("Physical inventory differs from the saved inventory.")

    studs: dict[Vector, set[int]] = defaultdict(set)
    receivers: dict[Vector, set[int]] = defaultdict(set)
    maximum_body_delta = 0.0
    for part_index, (legacy, part) in enumerate(zip(placements, physical, strict=True)):
        body = body_triangles(part.part_id)
        migrated = (
            (body * GRID_LDU) @ np.asarray(part.pose.rotation).T + part.pose.translation
        ) * MM_PER_LDU
        delta = np.max(np.abs(migrated - placement_triangles_mm(legacy, body)))
        maximum_body_delta = max(maximum_body_delta, float(delta))
        local = core.BrickPlacement(legacy.brick_type, core.GridPosition(0, 0, 0), 0)
        for local_set, world_set, index_by_coord in zip(
            _world_interfaces(local), _world_interfaces(legacy), (studs, receivers), strict=True
        ):
            locations = {part.pose.point(grid_to_ldu(c.coordinate)) for c in local_set}
            if locations != {grid_to_ldu(c.coordinate) for c in world_set}:
                raise ValueError("Physical connector transform differs from legacy transform.")
            for coord in locations:
                index_by_coord[coord].add(part_index)
    if maximum_body_delta > METRIC_TOLERANCE:
        raise ValueError("Migrated nominal exterior differs from the fixed evaluator geometry.")
    edges = {
        (lower, upper)
        for coord, lowers in studs.items()
        for lower in lowers
        for upper in receivers.get(coord, ())
    }

    with np.load(baseline / "material-classes.npz", allow_pickle=False) as data:
        solid, protected, observed = (
            data[k] for k in ("permitted_material", "source_protected", "source_observed")
        )
        shell, reinforcement, cavity = (
            data[k] for k in ("shell", "reinforcement", "intentional_hollow")
        )
        permission = data["foundation_permission"]
    with np.load(previous / "shell-plan.npz", allow_pickle=False) as data:
        for key, saved in (
            ("solid", solid),
            ("source_protected", protected),
            ("observed_surface", observed),
            ("shell", shell),
            ("reinforcement", reinforcement),
            ("intentional_hollow", cavity),
        ):
            if not np.array_equal(data[key], saved):
                raise ValueError(f"Historical V8.6 and V8.7 {key} masks disagree.")
        plan = ShellPlan(shell, reinforcement, cavity, data["unreachable_shell"], ())
    with np.load(previous / "geometry-classes.npz", allow_pickle=False) as data:
        classes = data["classes"]
    subject = tuple(lift(p, -FOUNDATION_HEIGHT) for p in placements[:split])
    index = AssemblyIndex.build(subject, solid, expanded=True)
    foundation = Foundation(placements[split:], permission, {}, 0)
    final, mechanics, checks = validate_foundation(index, foundation, state["maxParts"])
    interface_edges = sum(lower >= split > upper for lower, upper in edges)
    if (
        final != placements
        or len(edges) != mechanics.connection_edges
        or interface_edges != checks["interfaceEdges"]
        or len(edges) != artifacts["mechanical"]["connection_edges"]
        or interface_edges != artifacts["mechanical"]["interfaceEdges"]
    ):
        raise ValueError("Physical connector graph disagrees with the frozen foundation assembly.")
    with np.load(baseline / "assembly-occupancy.npz", allow_pickle=False) as data:
        if not np.array_equal(data["occupied"], mechanics.occupancy):
            raise ValueError("Independent occupancy differs from the saved assembly.")
        occupied = data["subject_occupied"]
        if not np.array_equal(occupied, mechanics.occupancy[:, :, FOUNDATION_HEIGHT:]):
            raise ValueError("Saved subject occupancy differs from the independent rebuild.")
    roi = np.asarray(state["roiMm"])
    coverage = _coverage(SourceVolume(classes, solid, observed, 0, 0), plan, occupied, roi)
    if coverage != artifacts["coverage"]:
        raise ValueError("Recomputed coverage differs from saved V8.7 coverage.")

    grid = core.GridSize(**state["grid"])
    source = prepare_source(source_bytes, grid=grid, source_color=True)
    discrete = voxel_surface(solid, state["maxPreviewTriangles"])
    summary = {}
    for region, bounds in (("full", _grid_bounds(solid.shape)), ("head", roi)):
        recaptured = capture(source, subject, bounds, clip=region == "head")
        recovered = fidelity(source, subject, recaptured, discrete)
        calculated, saved = _metric_summary(recovered), _metric_summary(metrics["v87"][region])
        for key, value in saved.items():
            if not np.isclose(calculated[key], value, atol=METRIC_TOLERANCE, rtol=METRIC_TOLERANCE):
                raise ValueError(f"Frozen {region} metric changed for {key}.")
        for view, ray in metrics["v87"][region]["sourceToLego"].items():
            if not np.isclose(
                recovered["sourceToLego"][view]["meanNormalAngleDegrees"],
                ray["meanNormalAngleDegrees"],
                atol=METRIC_TOLERANCE,
                rtol=METRIC_TOLERANCE,
            ):
                raise ValueError(f"Frozen {region} view normal discrepancy changed for {view}.")
        summary[region] = calculated
    artifacts["verification"] = {
        "sourceSha256": digest,
        "partCount": len(physical),
        "foundationParts": len(physical) - split,
        "remainingParts": state["maxParts"] - len(physical),
        "foundationInterfaceEdges": interface_edges,
        "connectorEdges": len(edges),
        "components": mechanics.components,
        "historicalObservedCells": int(observed.sum()),
        "historicalProtectedIntrusionCells": int((protected & occupied).sum()),
        "originalCavityCells": int(cavity.sum()),
        "retainedCavityCells": int((cavity & ~occupied).sum()),
        "physicalLegacyEvaluatorMaxDeltaMm": maximum_body_delta,
        "inventoryRows": len(counts),
        "ldrawType1RowsMatched": len(physical),
        "frozenMetricTolerance": METRIC_TOLERANCE,
        "frozenMetrics": summary,
        "coverage": coverage,
        "visualGeometry": geometry_audit(ldraw_root, physical),
    }
    return physical
