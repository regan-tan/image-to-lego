"""Frozen-region opportunity study for the V8.9 offline runner."""

from collections import Counter
from dataclasses import asdict, dataclass
from itertools import islice, product
from pathlib import Path
from typing import Any

import numpy as np
from trimesh import Trimesh
from trimesh.triangles import closest_point

from app.conversion import core
from app.conversion.geometry_first_v8 import ResourceExhausted, SourceGeometry, prepare_source
from app.conversion.v83_mechanics import AssemblyIndex, inside_protection
from app.conversion.v83_surface import SurfaceEvidence, capture, face_normals
from app.conversion.v84_reconstruction import Cell, _triangles, pose_record
from app.conversion.v85_foundation import FOUNDATION_HEIGHT, lift
from app.conversion.v86_run import _grid_bounds
from app.conversion.v87_refinement import (
    HEAD_WEIGHT,
    MAX_CAVITY_CELLS_PER_PATCH,
    MAX_RAY_TRIALS_PER_SEED,
    MAX_SHELL_CELLS_TRIMMED_PER_PATCH,
    MIN_CHANGED_RAYS,
    MIN_GAIN_MM_RAYS,
    RAY_TOLERANCE_MM,
    Placement,
    RepairMasks,
    _body_material,
    _candidate_stock,
    _inherit_colours,
    local_triangle_depth,
    seed_order,
)
from app.conversion.v87_run import _saved_placements
from app.conversion.v88_fixture import connectors
from app.conversion.v88_pose import LDU_PER_PLATE, LDU_PER_STUD, MM_PER_LDU
from app.conversion.v88_regional import (
    OPTIONS_PER_SEED,
    REGIONAL_SEEDS,
    Option,
    _offset_body,
    _offset_options,
    _offset_rejection,
    _rank,
    _replace_matching_plate,
    _upright_rejection,
)
from app.conversion.v89_boundary import ConvexBoundary, certify, intrusion_boxes, permission
from app.conversion.v89_local import joint_options, legacy_connectors, mixed_evidence

HOLDOUT_SEEDS = 24
MAX_DIAGNOSTIC_PROBES = 2_500
MAX_DISTANCE_PAIR_TESTS = 100_000_000
DEFECT_NEIGHBORHOOD_MM = 8.0


@dataclass(slots=True)
class Study:
    source: SourceGeometry
    subject: tuple[Placement, ...]
    foundation: tuple[Placement, ...]
    index: AssemblyIndex
    masks: RepairMasks
    protected: np.ndarray
    boundary: dict[str, np.ndarray]
    lookup: dict[Cell, int]
    full: SurfaceEvidence
    head: SurfaceEvidence
    roi: np.ndarray
    part_cap: int
    max_preview_triangles: int

    @classmethod
    def load(
        cls, source_bytes: bytes, baseline: Path, state: dict[str, Any], canonical: dict[str, Any]
    ) -> "Study":
        parts = _saved_placements(canonical)
        split = state["subjectParts"]
        subject = tuple(lift(p, -FOUNDATION_HEIGHT) for p in parts[:split])
        with np.load(baseline / "material-classes.npz", allow_pickle=False) as archive:
            solid, shell, reinforcement, hollow, observed, protected = (
                archive[k]
                for k in (
                    "permitted_material",
                    "shell",
                    "reinforcement",
                    "intentional_hollow",
                    "source_observed",
                    "source_protected",
                )
            )
        with np.load(baseline / "assembly-occupancy.npz", allow_pickle=False) as archive:
            occupied = archive["subject_occupied"]
        with np.load(baseline / "boundary-evidence.npz", allow_pickle=False) as archive:
            boundary = dict(archive.items())
        index = AssemblyIndex.build(subject, solid, expanded=True)
        source = prepare_source(
            source_bytes, grid=core.GridSize(**state["grid"]), source_color=True
        )
        roi = np.asarray(state["roiMm"])
        return cls(
            source,
            subject,
            parts[split:],
            index,
            RepairMasks(shell, reinforcement, hollow, observed, occupied),
            protected,
            boundary,
            {tuple(c): i for i, c in enumerate(boundary["cells"].tolist())},
            capture(source, subject, _grid_bounds(solid.shape)),
            capture(source, subject, roi, clip=True),
            roi,
            state["maxParts"],
            state["maxPreviewTriangles"],
        )

    @property
    def subject_cap(self) -> int:
        return self.part_cap - len(self.foundation)

    def samples(self, cell: Cell) -> tuple[np.ndarray, np.ndarray]:
        row = self.lookup.get(cell)
        if row is None:
            return np.empty((0, 3)), np.empty((0, 3))
        keep = self.boundary["face_ids"][row] >= 0
        return self.boundary["closest_mm"][row][keep], self.boundary["normals"][row][keep]

    def seeds(self) -> list[tuple[Cell, bool]]:
        distinct: set[Cell] = set()
        selected = []
        for cell, missing in seed_order(self.index, self.masks, self.full, self.head):
            if cell[2] > 1 and cell not in distinct:
                distinct.add(cell)
                selected.append((cell, missing))
                if len(selected) == REGIONAL_SEEDS + HOLDOUT_SEEDS:
                    break
        return selected


class BoundaryDiagnostics:
    def __init__(self, source: SourceGeometry) -> None:
        self.triangles = source.vertices_mm[source.scan_faces]
        self.low = self.triangles.min(axis=1)
        self.high = self.triangles.max(axis=1)
        self.normals = face_normals(self.triangles)
        self.queries = 0
        self.pair_tests = 0
        mesh = Trimesh(vertices=source.vertices_mm, faces=source.scan_faces, process=False)
        # Topology-only welding does not modify any evaluator vertices or faces.
        mesh.merge_vertices()
        edges, counts = np.unique(mesh.edges_sorted, return_counts=True, axis=0)
        self.defects = np.asarray(mesh.vertices)[edges[counts != 2]]
        self.defect_counts = {
            "boundaryEdges": int((counts == 1).sum()),
            "nonManifoldEdges": int((counts > 2).sum()),
        }
        self.certified, self.certificate = certify(mesh)

    def defect_distance(self, points: np.ndarray) -> np.ndarray:
        if not len(self.defects):
            return np.full(len(points), np.inf)
        starts = self.defects[:, 0]
        directions = self.defects[:, 1] - starts
        length_squared = np.einsum("ij,ij->i", directions, directions)
        relative = points[:, None, :] - starts
        t = np.einsum("pij,ij->pi", relative, directions) / np.maximum(length_squared, 1e-20)
        return np.asarray(
            np.linalg.norm(relative - np.clip(t, 0, 1)[..., None] * directions, axis=2).min(axis=1)
        )

    def nearest(self, point: np.ndarray) -> tuple[float, list[float], list[float]]:
        self.queries += 1
        self.pair_tests += len(self.triangles)
        if self.queries > MAX_DIAGNOSTIC_PROBES or self.pair_tests > MAX_DISTANCE_PAIR_TESTS:
            raise ResourceExhausted("V8.9 source distance budget.")
        deltas = np.maximum(np.maximum(self.low - point, point - self.high), 0)
        bound = np.einsum("ij,ij->i", deltas, deltas)
        vertex_delta = self.triangles[:, 0] - point
        upper = np.einsum("ij,ij->i", vertex_delta, vertex_delta).min()
        ids = np.flatnonzero(bound <= upper + 1e-8)
        nearest = closest_point(  # type: ignore[no-untyped-call]
            self.triangles[ids], np.broadcast_to(point, (len(ids), 3))
        )
        distances = np.linalg.norm(nearest - point, axis=1)
        row = int(distances.argmin())
        return float(distances[row]), nearest[row].tolist(), self.normals[ids[row]].tolist()


def evaluate(study: Study, option: Option, rank: tuple[float, ...] = ()) -> dict[str, Any]:
    index = study.index
    before = [_triangles(index.placements[i]) for i in sorted(option.removed)]
    after = [_triangles(p) for p in option.upright]
    if option.offset:
        after.extend(option.body_triangles())
    gains, raw, missed, excess, changed = local_triangle_depth(
        index, set(option.removed), before, after, (study.full.views, study.head.views)
    )
    additional = len(after) - len(before)
    return {
        "method": option.method,
        "upright": [pose_record(p) for p in option.upright],
        "removed": [pose_record(index.placements[i]) for i in sorted(option.removed)],
        "offsetLdu": [p.pose.translation for p in option.offset],
        "gainMmRays": gains,
        "physicalDepthGainMmRays": raw,
        "missingRayChange": missed,
        "excessRayChange": excess,
        "changedRays": changed,
        "rankingCriteria": rank if len(rank) > 1 else None,
        "additionalParts": additional,
        "passesFrozenGates": bool(
            changed >= MIN_CHANGED_RAYS
            and sum(gains) >= MIN_GAIN_MM_RAYS
            and min((*gains, *raw)) >= -RAY_TOLERANCE_MM
            and max(missed) <= 0
        ),
        "weightedGainPerAdditionalPart": (gains[0] + HEAD_WEIGHT * gains[1]) / max(1, additional),
    }


def diagnose_offset(
    study: Study, proposed: Option, diagnostic: BoundaryDiagnostics, cell: Cell, ordinal: int
) -> dict[str, Any]:
    index = study.index
    option = _replace_matching_plate(proposed, index)
    first = _offset_rejection(option, index, study.masks, study.subject_cap)
    mechanics = mixed_evidence(index, option)
    mixed_body = [_offset_body(p) for p in option.offset]
    intersections = []
    all_cells = set().union(*(set(body.buckets()) for body in mixed_body))
    for part, body in zip(option.offset, mixed_body, strict=True):
        for c, clip in intrusion_boxes(body, index.allowed).items():
            low, high = np.asarray(clip) * MM_PER_LDU
            lower, closest, normal = diagnostic.nearest((low + high) / 2)
            row = study.lookup.get(c)
            defects = float(diagnostic.defect_distance(np.array([(low + high) / 2]))[0])
            intersections.append(
                {
                    "partId": part.part_id,
                    "cell": c,
                    "clipLdu": clip,
                    "nominalBodyVolumeMm3": float(np.prod(high - low)),
                    "unsignedCenterDistanceMm": lower,
                    "sourcePointMm": closest,
                    "sourceFaceNormal": normal,
                    "unsignedMaxBoundsMm": [lower, lower + float(np.linalg.norm(high - low) / 2)],
                    "defectDistanceFromClipCenterMm": defects if np.isfinite(defects) else None,
                    "sourceEvidenceClass": int(study.boundary["evidence_class"][row])
                    if row is not None
                    else None,
                    "permission": "unknown" if row is not None else "unobserved",
                }
            )
    cap_low, cap_high = np.asarray(mixed_body[-1]) * MM_PER_LDU
    corners = np.asarray(list(product(*zip(cap_low, cap_high, strict=True))))
    cap_distances = [diagnostic.nearest(p)[0] for p in corners]
    bounded = {
        c
        for c in all_cells
        if all(0 <= coord < size for coord, size in zip(c, index.allowed.shape, strict=True))
    }
    cavity = sum(bool(study.masks.hollow[c] and index.owners[c] < 0) for c in bounded)
    shell = sum(bool(study.masks.shell[c] and index.owners[c] < 0) for c in bounded)
    body_owners = {int(index.owners[c]) for c in bounded} - {-1} - option.removed
    anchor_rows = []
    anchor_owners: set[int] = set()
    for receiver in connectors("15573", option.offset[0].pose)[1:]:
        x, y, z = receiver.position
        c = (x // LDU_PER_STUD, y // LDU_PER_STUD, z // LDU_PER_PLATE - 1)
        if all(0 <= v < n for v, n in zip(c, index.allowed.shape, strict=True)):
            owner = int(index.owners[c])
        else:
            owner = -1
        anchor = index.placements.get(owner)
        if anchor is not None:
            anchor_owners.add(owner)
        anchor_rows.append(
            {
                "receiverLdu": receiver.position,
                "owner": owner,
                "part": pose_record(anchor) if anchor else None,
                "exactLegacyStud": bool(
                    anchor and any(c.mates(receiver) for c in legacy_connectors(anchor))
                ),
                "sectionReviewedPair": bool(anchor and anchor.brick_type.part_id == "3023"),
            }
        )
    reasons = []
    if all_cells - bounded:
        reasons.append("out of bounds")
    if intersections:
        reasons.extend(("historical material protection", "continuous side unknown"))
    if mechanics.body_collisions:
        reasons.append("nominal body collision")
    if mechanics.reserved_conflicts:
        reasons.append("retained specialized reserve")
    if mechanics.uncertain_clearance:
        reasons.append("unverified stud clearance")
    if mechanics.unsupported_receivers:
        reasons.append("missing reviewed anchor engagement")
    if mechanics.lost_external_engagements:
        reasons.append("lost external attachment")
    if not shell:
        reasons.append("no historical shell recovered")
    return {
        "candidate": ordinal,
        "seed": cell,
        "firstV88Rejection": first,
        "independentReasons": reasons,
        "mixedEvidence": asdict(mechanics),
        "physicalPoses": [asdict(p) for p in option.offset],
        "primaryPartId": "3024",
        "supportPartId": "15573",
        "protectedClips": intersections,
        "anchorGeometry": anchor_rows,
        "matchingPlateSwaps": sorted(option.removed),
        "alternativeStockOwners": [
            {"owner": i, "part": pose_record(index.placements[i])}
            for i in sorted(body_owners | anchor_owners)
        ],
        "additionalParts": 2 - len(option.removed),
        "fixtureVerifiedColour": "ldraw:0",
        "newCavityCellsTouched": cavity,
        "capUnsignedCornerMaximumMm": max(cap_distances),
        "capUnsignedMaximumUpperMm": max(cap_distances)
        + float(np.linalg.norm(cap_high - cap_low) / 2),
        "signedOutwardExtentMm": None,
        "hypothetical": {
            "classification": "materially or mechanically unaccepted, never exported",
            **evaluate(study, option),
        },
    }


def _identity(option: Option) -> tuple[object, ...]:
    return option.removed, frozenset(option.upright), frozenset(option.offset)


def run_region(
    study: Study,
    cell: Cell,
    missing: bool,
    *,
    expanded: bool,
    certified: ConvexBoundary | None = None,
    openings: np.ndarray | None = None,
    hard_forbidden: np.ndarray | None = None,
) -> tuple[dict[str, Any], list[Option]]:
    if certified is not None and (openings is None or hard_forbidden is None):
        raise ValueError("Experimental evaluation requires independently reviewed material masks.")
    index, masks = study.index, study.masks
    points, normals = study.samples(cell)
    offsets = _offset_options(cell) if missing else ()
    options: dict[tuple[object, ...], Option] = {}
    failure = Counter[str]()
    raw_count = 0
    reserved = len(offsets)
    if expanded:
        # Allocate half the options to the matched control repertoire.
        reserved += OPTIONS_PER_SEED // 2
    for method, removed, stock in islice(
        _candidate_stock(index, cell, missing, points, normals), OPTIONS_PER_SEED - reserved
    ):
        raw_count += 1
        if not stock:
            failure[method] += 1
            continue
        candidate = Option(method, frozenset(removed), _inherit_colours(index, removed, stock))
        options.setdefault(_identity(candidate), candidate)
    for offset in offsets:
        raw_count += 1
        candidate = _replace_matching_plate(offset, index)
        options.setdefault(_identity(candidate), candidate)
    if expanded:
        for candidate in islice(
            joint_options(index, cell, missing, points, normals, offsets),
            OPTIONS_PER_SEED - raw_count,
        ):
            raw_count += 1
            options.setdefault(_identity(candidate), candidate)
    passing = []
    diagnostics = []
    mechanical_passes = material_passes = 0
    for option in options.values():
        reasons: list[str] = []
        mixed = None
        new_cavity = 0
        intrusion = 0.0
        if option.offset:
            old_reason = _offset_rejection(option, index, masks, study.subject_cap)
            mixed = mixed_evidence(index, option)
            material = not any(
                intrusion_boxes(_offset_body(p), index.allowed) for p in option.offset
            )
            if certified is not None and openings is not None:
                used = 0.0
                material = True
                for p in option.offset:
                    result = permission(
                        _offset_body(p),
                        index.allowed,
                        certified,
                        openings=openings,
                        hollow=masks.hollow,
                        hard_forbidden=hard_forbidden,
                        spent_mm3=used,
                    )
                    used += result.max_exterior_mm3 or 0
                    material &= result.accepted
                intrusion = used
            if not material:
                reasons.append("protected space")
            if mixed.body_collisions:
                reasons.append("body collision")
            if mixed.reserved_conflicts:
                reasons.append("reserved body envelope")
            if mixed.uncertain_clearance:
                reasons.append("unverified stud clearance")
            if mixed.unsupported_receivers:
                reasons.append("unsupported physical receivers")
            if mixed.lost_external_engagements:
                reasons.append("lost external attachment")
            mechanical = mixed.passed
            if option.upright:
                # Ground new stock independently of the offset pieces. Then
                # the two exact jumper receivers and cap engagement extend
                # that path. Neither check mutates the reference assembly.
                stock_failure = index.replace(
                    set(option.removed),
                    option.upright,
                    study.subject_cap - len(option.offset),
                    commit=False,
                )
                if stock_failure:
                    mechanical = False
                    reasons.append(stock_failure)
                previous = _body_material(
                    tuple(index.placements[i] for i in sorted(option.removed))
                )
                stock_cells = _body_material(option.upright)
                offset_cells = set().union(*(set(_offset_body(p).buckets()) for p in option.offset))
                cells = stock_cells | offset_cells
                # Partial offset coverage cannot substitute whole stock.
                lost = previous - stock_cells
                if any(masks.reinforcement[c] for c in lost):
                    reasons.append("would remove planned reinforcement")
                if int(sum(bool(masks.shell[c]) for c in lost)) > MAX_SHELL_CELLS_TRIMMED_PER_PATCH:
                    reasons.append("shell trim limit")
                if sum(bool(masks.observed[c]) for c in stock_cells - previous) < sum(
                    bool(masks.observed[c]) for c in lost
                ):
                    reasons.append("would regress historical observed coverage")
                new_cavity = sum(
                    bool(masks.hollow[c])
                    for c in cells - previous
                    if all(0 <= v < n for v, n in zip(c, index.allowed.shape, strict=True))
                    and index.owners[c] < 0
                )
                if new_cavity > MAX_CAVITY_CELLS_PER_PATCH:
                    reasons.append("cavity limit")
            elif (
                old_reason
                and (old_reason != "protected space" or not material)
                and old_reason not in reasons
            ):
                reasons.append(old_reason)
        else:
            material = all(inside_protection(p, index.allowed) for p in option.upright)
            why = _upright_rejection(option, index, masks, cell, missing, study.subject_cap)
            mechanical = (
                material
                and index.replace(
                    set(option.removed), option.upright, study.subject_cap, commit=False
                )
                is None
            )
            previous = _body_material(tuple(index.placements[i] for i in sorted(option.removed)))
            after = _body_material(option.upright)
            new_cavity = sum(bool(masks.hollow[c]) for c in after - previous) if material else 0
            if why:
                reasons.append(why)
        if material:
            material_passes += 1
        if mechanical:
            mechanical_passes += 1
        diagnostics.append(
            {
                "method": option.method,
                "materialPass": material,
                "mechanicalPass": mechanical,
                "reasons": reasons,
                "firstRejected": reasons[0] if reasons else None,
                "removedParts": len(option.removed),
                "addedParts": len(option.upright) + len(option.offset),
                "newCavityCells": new_cavity,
                "experimentalExteriorUpperMm3": intrusion,
                "mixedEvidence": asdict(mixed) if mixed else None,
            }
        )
        if reasons:
            failure[reasons[0]] += 1
        else:
            passing.append((_rank(option, points, normals), option))
    passing.sort(key=lambda scored: scored[0])
    # Preserve one slot for a different construction family if both are feasible.
    if expanded and passing:
        family = passing[0][1].method.startswith("joint")
        alternate = next(
            (i for i, (_, p) in enumerate(passing) if p.method.startswith("joint") != family), None
        )
        if alternate is not None and alternate >= MAX_RAY_TRIALS_PER_SEED:
            passing.insert(MAX_RAY_TRIALS_PER_SEED - 1, passing.pop(alternate))
    chosen = passing[:MAX_RAY_TRIALS_PER_SEED]
    evaluated = [evaluate(study, option, rank) for rank, option in chosen]
    return {
        "seed": cell,
        "missingShell": missing,
        "generatedOperations": raw_count,
        "uniqueConstructedOptions": len(options),
        "materialPasses": material_passes,
        "mechanicalPasses": mechanical_passes,
        "combinedPasses": len(passing),
        "firstRejections": dict(failure),
        "candidateDiagnostics": diagnostics,
        "evaluated": evaluated,
    }, [option for _, option in chosen]
