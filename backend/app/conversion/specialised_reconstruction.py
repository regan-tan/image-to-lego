"""Bounded M5A nominal experiments; no production or historical fitting admission.

One local transaction per invocation keeps the historical index immutable. A caller
must not feed the resulting specialised assembly back into the historical fitter.
Manufactured colours and colour-neutral nominal mechanics are separate checks.
"""

from collections import Counter
from collections.abc import Iterator
from dataclasses import asdict, dataclass, field, replace
from itertools import islice
from time import monotonic

import numpy as np

from app.conversion import mixed_stock_qualification as mixed
from app.conversion import specialised_qualification as q
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.mechanical_connectors import (
    MechanicalInterfaceKind,
    matching_vertical_connectors,
)
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.physical_geometry import MicroCell
from app.conversion.v83_mechanics import AssemblyIndex, components, envelope
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY, verified
from app.conversion.v83_refinement import MIN_CHANGED_RAYS, MIN_GEOMETRY_RAY_GAIN_MM
from app.conversion.v83_surface import View
from app.conversion.v84_reconstruction import (
    MAX_REMOVED_PARTS,
    RAY_DEPTH_NOISE_MM,
    Cell,
    _triangles,
    patch_gain,
    pose_record,
    repack,
)
from app.conversion.v87_refinement import _column

EXPERIMENTAL_IDS = ("54200", "3039", "3298")
ROUND_EXPERIMENTAL_IDS = ("4032",)
ALL_EXPERIMENTAL_IDS = EXPERIMENTAL_IDS + ROUND_EXPERIMENTAL_IDS
ALL_REVIEWED_EXPERIMENTAL_IDS = ALL_EXPERIMENTAL_IDS + ("93606",)
ALL_WEDGE_EXPERIMENTAL_IDS = ALL_REVIEWED_EXPERIMENTAL_IDS + q.WEDGE_PART_IDS
M12B_SURFACE_IDS = ("3037", "93273", "88930")
CANDIDATE_IDS = ALL_WEDGE_EXPERIMENTAL_IDS + M12B_SURFACE_IDS
# Upper bound on body/contact/stud pair visits across hard gates, dependency
# graphs and the independent rebuild (stock has at most eight studs per part).
PAIR_VISITS_PER_ASSEMBLY_PAIR = 64
COUNTERPART_IDS = frozenset(
    (
        "3001",
        "3002",
        "3003",
        "3010",
        "3622",
        "3020",
        "3021",
        "3004",
        "3022",
        "3710",
        "3005",
        "3623",
        "3023",
        "3024",
    )
)
STAGES = (
    "generated",
    "deduplicated",
    "within bounds",
    "manufactured colour eligible",
    "material permission",
    "protected volume",
    "body collision",
    "stud clearance",
    "connector compatible",
    "support reachable",
    "dependency preserving",
    "within budget",
    "scored",
    "selected",
    "independently accepted",
    "final surviving",
)


@dataclass(frozen=True, slots=True)
class Admission:
    part_ids: frozenset[str] = frozenset()
    m12c: bool = False

    @property
    def ordered_stock(self) -> tuple[str, ...]:
        return CANDIDATE_IDS + q.M12C_PART_IDS if self.m12c else CANDIDATE_IDS

    def __post_init__(self) -> None:
        if not self.part_ids <= frozenset(self.ordered_stock):
            raise ValueError("Only explicitly reviewed specialised parts may be admitted.")


@dataclass(frozen=True, slots=True)
class Limits:
    regions: int = 8
    anchors: int = 24
    orientations: int = 4
    candidates_per_region: int = 96
    trials: int = 192
    validation_pairs: int = 100_000
    assembly_parts: int = 128
    grid_cells: int = 100_000
    protected_cells: int = 100_000
    raster_pixels: int = 2_000_000
    support_drop: int = 3
    support_plans: int = 6
    seconds: float = 30.0

    def __post_init__(self) -> None:
        counts = (
            self.regions,
            self.anchors,
            self.orientations,
            self.candidates_per_region,
            self.trials,
            self.validation_pairs,
            self.assembly_parts,
            self.grid_cells,
            self.protected_cells,
            self.raster_pixels,
            self.support_drop,
            self.support_plans,
        )
        if any(type(value) is not int for value in counts):
            raise ValueError("Count limits must be integers.")
        if any(value < 0 for value in (*counts, self.seconds)):
            raise ValueError("Work limits must be non-negative and finite.")
        if not np.isfinite(self.seconds) or self.orientations > 4:
            raise ValueError("Invalid deadline or quarter-turn limit.")


DISABLED = Admission()
DEFAULT_LIMITS = Limits()


@dataclass(slots=True)
class Candidate:
    region: int
    seed: Cell
    placement: BrickPlacement
    stages: list[str] = field(default_factory=lambda: ["generated"])
    failure: str | None = None
    removed: tuple[int, ...] = ()
    retained: tuple[int, ...] = ()
    support: tuple[BrickPlacement, ...] = ()
    gain: float | None = None
    changed_rays: int = 0
    plan_failures: Counter[str] = field(default_factory=Counter)

    def record(self) -> dict[str, object]:
        p = self.placement
        valid_grid = min(p.position.x, p.position.y, p.position.z) >= 0
        occupancy_key = "positiveVolumeOccupancy"
        if p.brick_type.part_id in q.ROUND_PART_IDS + q.CURVED_PART_IDS + q.WEDGE_PART_IDS:
            occupancy_key = "positiveVolumeEnvelopeOccupancy"
        return {
            **pose_record(p),
            "region": self.region,
            "sourceSeed": self.seed,
            "stages": self.stages,
            "firstFailure": self.failure,
            "supportPlanFailures": dict(self.plan_failures),
            "removedOwners": self.removed,
            "retainedOwners": self.retained,
            "bodyPrismsMm": [v.tolist() for v in q.body_prisms_mm(p)] if valid_grid else [],
            "centreOccupancy": sorted(q.world_occupancy(p, positive_volume=False))
            if valid_grid
            else [],
            occupancy_key: sorted(q.world_occupancy(p, positive_volume=True)) if valid_grid else [],
            "interfaces": [
                {"coordinate": c.coordinate, "kind": c.interface_kind.value}
                for c in (q.qualification_connectors(p) if valid_grid else ())
            ],
            "supportStock": [pose_record(s) for s in self.support],
            "rectangularReplacementCost": len(self.support),
            "supportRequirement": "reviewed rectangular stud at underside entry plane",
            "meanGainMm": self.gain,
            "changedRays": self.changed_rays,
        }


@dataclass(slots=True)
class Result:
    placements: tuple[BrickPlacement, ...]
    candidates: list[Candidate] = field(default_factory=list)
    stop: str = "regions exhausted"
    truncations: Counter[str] = field(default_factory=Counter)
    trials: int = 0
    validation_pairs: int = 0
    rollbacks: int = 0
    seconds: float = 0.0
    constraints: dict[str, object] = field(default_factory=dict)

    def record(self) -> dict[str, object]:
        return {
            "mechanicalScope": "colour-neutral nominal; exact mould/colour unverified",
            "stopReason": self.stop,
            "truncations": dict(self.truncations),
            "replacementAttempts": self.trials,
            "validationPairReservations": self.validation_pairs,
            "rollbackCount": self.rollbacks,
            "runtimeSeconds": self.seconds,
            "constraints": self.constraints,
            "funnel": self.funnel(),
            "candidates": [c.record() for c in self.candidates],
            "finalPlacements": [pose_record(p) for p in self.placements],
        }

    def funnel(self) -> dict[str, dict[str, int]]:
        groups: dict[str, Counter[str]] = {}
        for candidate in self.candidates:
            p = candidate.placement
            key = f"{p.brick_type.part_id}/{p.orientation_degrees}/region-{candidate.region}"
            counts = groups.setdefault(key, Counter(dict.fromkeys(STAGES, 0)))
            counts.update(candidate.stages)
            if candidate.failure:
                counts[f"failure: {candidate.failure}"] += 1
        return {k: dict(v) for k, v in groups.items()}


def placement_triangles(placement: BrickPlacement) -> np.ndarray:
    if placement.brick_type.part_id in CANDIDATE_IDS + q.M12C_PART_IDS:
        return q.body_triangles_mm(placement)
    return _triangles(placement)


def candidates_near(
    seed: Cell,
    missing: bool,
    admission: Admission,
    colour: str,
    limits: Limits,
) -> Iterator[BrickPlacement]:
    """Same local envelope-covering anchors as V8.4; all four directional turns."""
    for key in admission.ordered_stock:
        if key not in admission.part_ids:
            continue
        part = PART_BY_ID[key]
        anchors: set[Cell] = set()
        for angle in q.QUARTER_TURNS[: limits.orientations]:
            dx, dy = part.length_studs, part.width_studs
            if angle in (90, 270):
                dx, dy = dy, dx
            for i in range(dx):
                for j in range(dy):
                    anchor = (
                        seed[0] - i,
                        seed[1] - j,
                        seed[2] - (0 if missing else part.height_plates - 1),
                    )
                    if anchor not in anchors and len(anchors) >= limits.anchors:
                        continue
                    anchors.add(anchor)
                    yield BrickPlacement(part, GridPosition(*anchor), angle, colour)


def support_plans(
    placement: BrickPlacement,
    retained: tuple[BrickPlacement, ...],
    limits: Limits,
    *,
    mixed_stock: bool = False,
) -> Iterator[tuple[BrickPlacement, ...]]:
    geometry = mixed if mixed_stock else q
    yield ()
    if any(geometry.nominal_contact(lower, placement) for lower in retained):
        return
    # Reuse V8.7's bounded rectangular column construction. No floating bridge
    # inference: every plan is independently checked against the actual assembly.
    for receiver in q.qualification_connectors(placement):
        if receiver.interface_kind != MechanicalInterfaceKind.STUD_RECEIVER:
            continue
        x, y, top = receiver.coordinate
        for drop in range(1, min(limits.support_drop, int(top)) + 1):
            column = _column(int(x - 0.5), int(y - 0.5), int(top) - drop, int(top))
            if column[0].position.z == 0 or any(
                geometry.nominal_contact(lower, column[0]) for lower in retained
            ):
                yield column


def validate_trial(
    baseline: tuple[BrickPlacement, ...],
    retained: tuple[BrickPlacement, ...],
    added: tuple[BrickPlacement, ...],
    allowed: np.ndarray,
    protected: frozenset[MicroCell],
    cap: int,
    *,
    mixed_stock: bool = False,
) -> tuple[str | None, list[str]]:
    """Ordered hard gates, followed by independent complete assembly validation."""
    geometry = mixed if mixed_stock else q
    historical = mixed.COMPATIBLE_HISTORICAL_IDS if mixed_stock else frozenset()
    passed: list[str] = []
    trial = retained + added
    if any(
        p.brick_type.part_id not in COUNTERPART_IDS | frozenset(CANDIDATE_IDS) | historical
        for p in trial
    ):
        return "unevaluated retained stock", passed
    try:
        for p in trial:
            geometry._validate_placement(p)
    except ValueError:
        return "identity or pose", passed
    if any(
        s.start < 0 or s.stop > n
        for p in added
        for s, n in zip(envelope(p), allowed.shape, strict=True)
    ):
        return "bounds", passed
    for p in added:
        color = REFINEMENT_COLORS_BY_KEY.get(p.color)
        if (
            color is None
            or p.color_id not in (None, color.color_id)
            or not verified(p.brick_type, color)
        ):
            return "manufactured colour", passed
    passed.append("manufactured colour eligible")
    cells: set[MicroCell] = set()
    for p in added:
        if p.brick_type.part_id in CANDIDATE_IDS:
            cells.update(q.world_occupancy(p, positive_volume=True))
        elif mixed_stock and p.brick_type.part_id in mixed.CURVED_IDS:
            cells.update(mixed.curved_permission_cells(p))
        else:
            sx, sy, sz = envelope(p)
            cells.update(
                (x, y, z)
                for x in range(sx.start * 4, sx.stop * 4)
                for y in range(sy.start * 4, sy.stop * 4)
                for z in range(sz.start * 4, sz.stop * 4)
            )
    if any(
        not all(0 <= v // 4 < n for v, n in zip(c, allowed.shape, strict=True))
        or not allowed[tuple(v // 4 for v in c)]
        for c in cells
    ):
        return "material permission", passed
    passed.append("material permission")
    if cells & protected:
        return "protected volume", passed
    # Protect interface volumes too, using the same conservative stud boxes.
    for p in added:
        for _, box in geometry.stud_clearance_boxes_mm(p):
            low = np.floor(box.min(axis=0) / q.MM_SCALE * 4).astype(int)
            high = np.ceil(box.max(axis=0) / q.MM_SCALE * 4).astype(int)
            if any(
                all(a <= v < b for a, v, b in zip(low, cell, high, strict=True))
                for cell in protected
            ):
                return "protected stud volume", passed
    passed.append("protected volume")
    if any(geometry.bodies_overlap(p, other) for i, p in enumerate(trial) for other in trial[:i]):
        return "body collision", passed
    passed.append("body collision")
    for p in trial:
        for stud, box in geometry.stud_clearance_boxes_mm(p):
            for other in trial:
                if p is other:
                    continue
                if any(q._prisms_overlap(box, prism) for prism in geometry.body_prisms_mm(other)):
                    receivers = (
                        c
                        for c in geometry.qualification_connectors(other)
                        if c.interface_kind == MechanicalInterfaceKind.STUD_RECEIVER
                    )
                    if not matching_vertical_connectors(
                        (stud,), receivers
                    ) or not geometry.nominal_contact(p, other):
                        return "stud clearance", passed
    passed.extend(("stud clearance", "connector compatible"))
    grounded: set[int] = set()
    for i in sorted(range(len(trial)), key=lambda k: trial[k].position.z):
        p = trial[i]
        if p.brick_type.part_id in CANDIDATE_IDS and p.position.z == 0:
            return "support unreachable", passed
        if p.position.z == 0 or any(geometry.nominal_contact(trial[j], p) for j in grounded):
            grounded.add(i)
        else:
            return "support unreachable", passed
    passed.append("support reachable")
    removed = tuple(p for p in baseline if p not in retained)
    if any(p.brick_type.part_id in mixed.CURVED_IDS for p in removed):
        return "curved historical owner removal unreviewed", passed
    for p in retained:
        for old in removed:
            for lower, upper, direction in ((old, p, True), (p, old, False)):
                if geometry.nominal_contact(lower, upper) and not any(
                    geometry.nominal_contact(new, p)
                    if direction
                    else geometry.nominal_contact(p, new)
                    for new in added
                ):
                    return "retained dependency", passed
    before_links = nominal_links(baseline, mixed_stock=mixed_stock)
    after_groups = components(nominal_links(trial, mixed_stock=mixed_stock))
    for group in components(before_links):
        survivors = {trial.index(baseline[i]) for i in group if baseline[i] in retained}
        if survivors and not any(survivors <= connected for connected in after_groups):
            return "retained component split", passed
    added_ids = set(range(len(retained), len(trial)))
    if added_ids and not any(added_ids <= group for group in after_groups):
        return "fragmented replacement paths", passed
    if (
        retained
        and added_ids
        and not any(
            added_ids <= group and any(i < len(retained) for i in group) for group in after_groups
        )
    ):
        return "replacement disconnected from retained assembly", passed
    passed.append("dependency preserving")
    if len(trial) > cap:
        return "part budget", passed
    passed.append("within budget")
    return None, passed


def nominal_links(
    placements: tuple[BrickPlacement, ...], *, mixed_stock: bool = False
) -> dict[int, set[int]]:
    geometry = mixed if mixed_stock else q
    links: dict[int, set[int]] = {i: set() for i in range(len(placements))}
    for i, p in enumerate(placements):
        for j, other in enumerate(placements[:i]):
            if geometry.nominal_contact(p, other) or geometry.nominal_contact(other, p):
                links[i].add(j)
                links[j].add(i)
    return links


def reconstruct(
    index: AssemblyIndex,
    regions: Iterator[tuple[Cell, bool]],
    evidence: tuple[dict[str, View], ...],
    cap: int,
    *,
    admission: Admission = DISABLED,
    colour: str = "black",
    protected: frozenset[MicroCell] = frozenset(),
    limits: Limits = DEFAULT_LIMITS,
    mixed_stock: bool = False,
) -> Result:
    """Return a new assembly or the exact original baseline; never mutate index."""
    if admission.m12c:
        raise ValueError("M12C selection requires the independent iterative assembly engine.")
    geometry = mixed if mixed_stock else q
    historical = mixed.COMPATIBLE_HISTORICAL_IDS if mixed_stock else frozenset()
    started = monotonic()
    baseline = tuple(index.placements.values())
    result = Result(baseline)
    if not admission.part_ids:
        result.stop = "admission disabled"
        return result
    pixels = sum(v.source.depth.size for region in evidence for v in region.values())
    if (
        len(baseline) > limits.assembly_parts
        or index.allowed.size > limits.grid_cells
        or len(protected) > limits.protected_cells
        or pixels > limits.raster_pixels
    ):
        result.stop = "input work limit"
        return result
    if any(p.brick_type.part_id not in COUNTERPART_IDS | historical for p in baseline):
        result.stop = "unevaluated retained stock"
        return result
    result.constraints = {
        "partCap": cap,
        "limits": asdict(limits),
        "materialGridShape": index.allowed.shape,
        "materialForbiddenCells": np.argwhere(~index.allowed).tolist(),
        "protectedMicrocells": sorted(protected),
        "permissionRule": "all positive-volume microcells require their coarse material cell",
        "admittedParts": sorted(admission.part_ids),
    }
    if mixed_stock:
        try:
            geometry.validate_fixture(baseline)
        except ValueError as error:
            result.stop = f"unverified mixed baseline: {error}"
            return result
    else:
        geometry.validate_fixture(baseline)
    baseline_failure, _ = validate_trial(
        baseline, (), baseline, index.allowed, protected, cap, mixed_stock=mixed_stock
    )
    if baseline_failure:
        raise ValueError(f"Invalid baseline: {baseline_failure}")
    if limits.orientations < len(q.QUARTER_TURNS):
        result.truncations["orientation limit"] += 1
    full_anchor_count = max(
        (
            p.length_studs * p.width_studs
            if limits.orientations < 2
            else 2 * p.length_studs * p.width_studs - min(p.length_studs, p.width_studs) ** 2
        )
        for p in (PART_BY_ID[k] for k in admission.part_ids)
    )
    if limits.anchors < full_anchor_count:
        result.truncations["anchor limit"] += 1
    seen: set[BrickPlacement] = set()
    for region_id, (seed, missing) in enumerate(islice(regions, limits.regions + 1)):
        if region_id == limits.regions:
            result.stop = "region limit"
            break
        best: tuple[float, Candidate, tuple[BrickPlacement, ...]] | None = None
        options = candidates_near(seed, missing, admission, colour, limits)
        for number, p in enumerate(options):
            if number >= limits.candidates_per_region:
                result.truncations["candidates per region"] += 1
                break
            if result.trials >= limits.trials or monotonic() - started >= limits.seconds:
                result.stop = "trial limit" if result.trials >= limits.trials else "deadline"
                break
            candidate = Candidate(region_id, seed, p)
            result.candidates.append(candidate)
            if p in seen:
                candidate.failure = "duplicate"
                continue
            seen.add(p)
            candidate.stages.append("deduplicated")
            if any(
                s.start < 0 or s.stop > n
                for s, n in zip(envelope(p), index.allowed.shape, strict=True)
            ):
                candidate.failure = "bounds"
                continue
            candidate.stages.append("within bounds")
            removed = set(np.unique(index.owners[envelope(p)]).tolist()) - {-1}
            candidate.removed = tuple(sorted(removed))
            candidate.retained = tuple(i for i in index.placements if i not in removed)
            if len(removed) > MAX_REMOVED_PARTS or any(
                index.placements[i].position.z == 0 for i in removed
            ):
                candidate.failure = "foundation or removal limit"
                continue
            if removed and not any(removed <= group for group in components(index.links)):
                candidate.failure = "disconnected removed owners"
                continue
            # Retiling uses whole envelopes, not historical body coverage. Permit
            # historical removal only when the primary fully covers each owner;
            # partial historical remnants require a separately reviewed retiler.
            if any(
                index.placements[i].brick_type.part_id in historical
                and not all(
                    a.start <= b.start and b.stop <= a.stop
                    for a, b in zip(envelope(p), envelope(index.placements[i]), strict=True)
                )
                for i in removed
            ):
                candidate.failure = "partial historical owner removal"
                continue
            retained = tuple(index.placements[i] for i in candidate.retained)
            repacked = repack(index, (p,), removed, plates_first=False)
            if repacked is None:
                candidate.failure = "repack limit"
                continue
            repacked = tuple(replace(stock, color=colour) for stock in repacked)
            last_failure = "support unreachable"
            plans = support_plans(p, retained + repacked[1:], limits, mixed_stock=mixed_stock)
            for plan_id, support in enumerate(islice(plans, limits.support_plans + 1)):
                if plan_id >= limits.support_plans:
                    result.truncations["support plan limit"] += 1
                    last_failure = "support plan limit"
                    break
                trial_added = repacked + tuple(replace(stock, color=colour) for stock in support)
                work = (
                    PAIR_VISITS_PER_ASSEMBLY_PAIR
                    * (len(baseline) + len(retained) + len(trial_added)) ** 2
                )
                if (
                    result.validation_pairs + work > limits.validation_pairs
                    or result.trials >= limits.trials
                ):
                    last_failure = "validation work limit"
                    result.stop = last_failure
                    break
                result.validation_pairs += work
                result.trials += 1
                if monotonic() - started >= limits.seconds:
                    last_failure = "deadline"
                    result.stop = last_failure
                    break
                failure, passed = validate_trial(
                    baseline,
                    retained,
                    trial_added,
                    index.allowed,
                    protected,
                    cap,
                    mixed_stock=mixed_stock,
                )
                if failure:
                    result.rollbacks += 1
                    candidate.plan_failures[failure] += 1
                    if len(passed) >= len(candidate.stages) - 3:
                        last_failure = failure
                        candidate.stages = candidate.stages[:3] + passed
                    continue
                candidate.stages = candidate.stages[:3] + passed
                candidate.support = trial_added[1:]
                mean, rays, regional = patch_gain(
                    index,
                    removed,
                    trial_added,
                    evidence,
                    triangles=placement_triangles,
                )
                candidate.stages.append("scored")
                candidate.gain, candidate.changed_rays = mean, rays
                if (
                    rays < MIN_CHANGED_RAYS
                    or mean < MIN_GEOMETRY_RAY_GAIN_MM
                    or not regional
                    or min(regional) < -RAY_DEPTH_NOISE_MM
                ):
                    last_failure = "existing selection policy"
                    result.rollbacks += 1
                    break
                if best is None or sum(regional) > best[0]:
                    if best is not None:
                        best[1].failure = "better local arrangement"
                    best = sum(regional), candidate, retained + trial_added
                else:
                    last_failure = "better local arrangement"
                break
            if best is None or best[1] is not candidate:
                candidate.failure = last_failure
            if result.stop != "regions exhausted":
                break
        if best is not None:
            _, selected, trial = best
            selected.stages.append("selected")
            try:
                geometry.validate_fixture(trial)
            except ValueError as error:
                selected.failure = f"independent validation: {error}"
                result.rollbacks += 1
            else:
                selected.stages.extend(("independently accepted", "final surviving"))
                result.placements = trial
                if result.stop != "regions exhausted":
                    result.truncations[result.stop] += 1
                result.stop = "single transaction accepted"
                break
        if result.stop != "regions exhausted":
            break
    result.seconds = monotonic() - started
    return result
