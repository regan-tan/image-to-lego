"""Opt-in M6A.2 assembly state. Historical indexes and fitters do not use this module.

Millimetre AABBs accelerate discovery only; reviewed continuous prisms and exact
connector pairs still decide collisions and support. Snapshots are never mutated.
"""

from collections import Counter
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field, replace
from hashlib import sha256
from itertools import product
from time import monotonic
from types import MappingProxyType

import numpy as np

from app.conversion import mixed_stock_qualification as m
from app.conversion import specialised_qualification as q
from app.conversion import specialised_reconstruction as legacy
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.mechanical_connectors import (
    MechanicalInterfaceKind as Kind,
)
from app.conversion.mechanical_connectors import (
    WorldMechanicalConnector,
    matching_vertical_connectors,
)
from app.conversion.part_coordinates import PartLocalFrame
from app.conversion.physical_geometry import MicroCell
from app.conversion.v83_mechanics import components, envelope
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY, verified
from app.conversion.v84_reconstruction import MAX_REMOVED_PARTS

LONG_RECTANGULAR_IDS = frozenset(("3009", "3008", "2456", "3007", "3666", "3460", "3795", "3034"))
REVIEWED_IDS = (
    LONG_RECTANGULAR_IDS
    | legacy.COUNTERPART_IDS
    | m.COMPATIBLE_HISTORICAL_IDS
    | frozenset(legacy.CANDIDATE_IDS)
    | frozenset(q.M12C_PART_IDS)
)
# A process-local cache cannot outlive these imported qualification definitions.
CONTRACT = "M4A-continuous-prisms+M6AC-curved-vertical-v1"
BUCKET_MM = (16.0, 16.0, 9.6)  # two studs by two studs by three plates
Bounds = tuple[tuple[float, float, float], tuple[float, float, float]]
Edge = tuple[int, int]  # lower, upper
MAX_CAVITY_STORAGE_CELLS = 2_000_000
MAX_CAVITY_MICROCELLS = 128_000_000
MAX_INHERITED_STUD_MEMBERSHIPS = 100_000


class WorkLimit(RuntimeError):
    pass


class ColourPermissionError(ValueError):
    def __init__(self, placement: BrickPlacement) -> None:
        super().__init__("manufactured colour")
        self.placement = placement


@dataclass(frozen=True, slots=True)
class Budgets:
    assembly_parts: int = 8_000
    grid_cells: int = 2_000_000
    protected_cells: int = 100_000
    protection_queries: int = 20_000_000
    geometry_entries: int = 10_000
    spatial_entries: int = 500_000
    coverage_cells: int = 5_000_000
    validation_work: int = 20_000_000
    raster_work: int = 200_000_000
    raster_pixels: int = 2_000_000
    candidates: int = 768
    trials: int = 1_536
    transactions: int = 8
    diagnostic_bytes: int = 1_000_000
    seconds: float = 120.0

    def __post_init__(self) -> None:
        for name in self.__dataclass_fields__:
            value = getattr(self, name)
            if (
                not np.isfinite(value)
                or value < 0
                or (name != "seconds" and type(value) is not int)
            ):
                raise ValueError("Budgets must be finite nonnegative counts/time.")


@dataclass(slots=True)
class Work:
    limits: Budgets = field(default_factory=Budgets)
    counts: Counter[str] = field(default_factory=Counter)
    started: float = field(default_factory=monotonic)

    def charge(self, name: str, amount: int = 1) -> None:
        self.counts[name] += amount
        if monotonic() - self.started >= self.limits.seconds:
            raise WorkLimit("cooperative deadline")
        if name == "raster work" and self.counts[name] > self.limits.raster_work:
            raise WorkLimit("raster work limit")
        if name == "protection queries" and self.counts[name] > self.limits.protection_queries:
            raise WorkLimit("protection query limit")
        if name in (
            "owner visits",
            "SAT calls",
            "clearance checks",
            "graph visits",
            "sweep visits",
            "protection queries",
        ):
            self.counts["validation work"] += amount
            if self.counts["validation work"] > self.limits.validation_work:
                raise WorkLimit("validation work limit")


def freeze(array: np.ndarray) -> np.ndarray:
    array.setflags(write=False)
    return array


StudMembership = tuple[int, int, MicroCell]


@dataclass(frozen=True, slots=True)
class HistoricalProtection:
    """Opt-in archived cavity and independently supplied baseline memberships.

    The bytes and original placements are immutable snapshots. Membership records
    are verified against fresh geometry when an assembly is built or audited.
    """

    shape: tuple[int, int, int]
    mask: bytes
    mask_sha256: str
    baseline: tuple[BrickPlacement, ...]
    exceptions: frozenset[StudMembership]

    def __post_init__(self) -> None:
        if (
            len(self.shape) != 3
            or any(type(n) is not int or n < 0 for n in self.shape)
            or not isinstance(self.mask, bytes)
            or np.prod(self.shape, dtype=object) != len(self.mask)
            or len(self.mask) > MAX_CAVITY_STORAGE_CELLS
            or self.mask.count(b"\x01") * 64 > MAX_CAVITY_MICROCELLS
            or self.mask.count(b"\x00") + self.mask.count(b"\x01") != len(self.mask)
            or sha256(self.mask).hexdigest() != self.mask_sha256
            or not isinstance(self.baseline, tuple)
            or not isinstance(self.exceptions, frozenset)
            or len(self.exceptions) > MAX_INHERITED_STUD_MEMBERSHIPS
        ):
            raise ValueError("invalid historical protection")

    @classmethod
    def create(
        cls,
        cavity: np.ndarray,
        baseline: tuple[BrickPlacement, ...],
        exceptions: frozenset[StudMembership],
    ) -> "HistoricalProtection":
        if cavity.ndim != 3 or cavity.dtype != bool or cavity.size > MAX_CAVITY_STORAGE_CELLS:
            raise ValueError("cavity storage limit")
        if int(np.count_nonzero(cavity)) * 64 > MAX_CAVITY_MICROCELLS:
            raise ValueError("cavity volume limit")
        if len(exceptions) > MAX_INHERITED_STUD_MEMBERSHIPS:
            raise ValueError("cavity exception limit")
        mask = cavity.tobytes(order="C")
        shape = tuple(int(n) for n in cavity.shape)
        return cls(
            (shape[0], shape[1], shape[2]),
            mask,
            sha256(mask).hexdigest(),
            tuple(baseline),
            frozenset(exceptions),
        )

    def contains(self, cell: MicroCell, work: Work) -> bool:
        work.charge("protection queries")
        x, y, z = cell[0] // 4, cell[1] // 4, cell[2] // 4 - 2
        nx, ny, nz = self.shape
        return (
            0 <= x < nx and 0 <= y < ny and 0 <= z < nz and bool(self.mask[(x * ny + y) * nz + z])
        )

    def retire(self, removed: set[int], work: Work) -> "HistoricalProtection":
        work.charge("protection queries", len(self.exceptions))
        return replace(
            self, exceptions=frozenset(e for e in self.exceptions if e[0] not in removed)
        )


@dataclass(frozen=True, slots=True)
class Geometry:
    bodies: tuple[np.ndarray, ...]
    studs: tuple[tuple[WorldMechanicalConnector, np.ndarray], ...]
    receivers: tuple[WorldMechanicalConnector, ...]
    coverage: frozenset[MicroCell]
    bounds: Bounds
    # Positive intersection with the conservative body, not measured material.
    positive_volume: frozenset[MicroCell]
    triangles: np.ndarray


def geometry(placement: BrickPlacement) -> Geometry:
    if placement.brick_type.part_id not in REVIEWED_IDS:
        raise ValueError("unevaluated retained stock")
    m._validate_placement(placement)
    bodies = tuple(freeze(p) for p in m.body_prisms_mm(placement))
    studs = tuple((s, freeze(box)) for s, box in m.stud_clearance_boxes_mm(placement))
    vertices = np.concatenate((*bodies, *(box for _, box in studs)))
    if placement.brick_type.part_id in legacy.CANDIDATE_IDS + q.M12C_PART_IDS:
        coverage = q.world_occupancy(placement, positive_volume=True)
    else:
        # M6A.1 permission/retiling reserves complete historical envelopes.
        sx, sy, sz = envelope(placement)
        coverage = frozenset(
            product(
                range(sx.start * 4, sx.stop * 4),
                range(sy.start * 4, sy.stop * 4),
                range(sz.start * 4, sz.stop * 4),
            )
        )
    receivers = tuple(
        c for c in m.qualification_connectors(placement) if c.interface_kind == Kind.STUD_RECEIVER
    )
    positive_volume = coverage
    if placement.brick_type.part_id in m.COMPATIBLE_HISTORICAL_IDS:
        unit_box = (
            q.QualifiedBody(
                "coverage", PartLocalFrame(1, 1, 1), ((0.0, 1.0, 1.0, 1.0, 0.0),)
            ).prisms()[0]
            * q.MM_SCALE
            / 4
        )
        if placement.brick_type.part_id in m.CURVED_IDS:
            # Include the authored decimal roof overshoot above nominal height.
            coverage = coverage | m.curved_permission_cells(placement)
        positive_volume = frozenset(
            cell
            for cell in coverage
            if any(
                prisms_overlap(unit_box + np.asarray(cell) * q.MM_SCALE / 4, prism)
                for prism in bodies
            )
        )
    return Geometry(
        bodies,
        studs,
        receivers,
        coverage,
        (tuple(vertices.min(0)), tuple(vertices.max(0))),
        positive_volume,
        freeze(
            q.body_triangles_mm(placement)
            if placement.brick_type.part_id in LONG_RECTANGULAR_IDS | frozenset(q.M12C_PART_IDS)
            else legacy.placement_triangles(placement)
        ),
    )


@dataclass(slots=True)
class GeometryCache:
    """A trial forks this cache; rejection discards its entries and counters."""

    entries: dict[tuple[str, BrickPlacement], Geometry] = field(default_factory=dict)
    local: dict[tuple[str, BrickPlacement], Geometry] = field(default_factory=dict)
    hits: int = 0
    misses: int = 0
    local_hits: int = 0
    build_seconds: float = 0.0

    def fork(self) -> "GeometryCache":
        return GeometryCache(
            self.entries.copy(),
            self.local.copy(),
            self.hits,
            self.misses,
            self.local_hits,
            self.build_seconds,
        )

    def get(self, placement: BrickPlacement, work: Work) -> Geometry:
        # Validate before looking up: a counterfeit record must never hit a cache.
        if placement.brick_type.part_id not in REVIEWED_IDS:
            raise ValueError("unevaluated retained stock")
        m._validate_placement(placement)
        key = CONTRACT, placement
        if key in self.entries:
            self.hits += 1
            return self.entries[key]
        if len(self.entries) >= work.limits.geometry_entries:
            raise WorkLimit("geometry cache limit")
        started = monotonic()
        origin = replace(placement, position=GridPosition(0, 0, 0))
        local_key = CONTRACT, origin
        if local_key not in self.local:
            self.local[local_key] = geometry(origin)
        else:
            self.local_hits += 1
        base = self.local[local_key]
        offset = (placement.position.x, placement.position.y, placement.position.z)

        def translate(c: WorldMechanicalConnector) -> WorldMechanicalConnector:
            x, y, z = c.coordinate
            return replace(c, coordinate=(x + offset[0], y + offset[1], z + offset[2]))

        # Preserve the reviewed operation order: rotate in stud/plate units,
        # translate, then scale. Adding a millimetre offset to a scaled local
        # prism changes rounding at touching planes in tall stacks. Each exact
        # world pose is built once and cached; retained snapshots reuse it.
        bodies = tuple(freeze(p) for p in m.body_prisms_mm(placement))
        studs = tuple((c, freeze(box)) for c, box in m.stud_clearance_boxes_mm(placement))
        vertices = np.concatenate((*bodies, *(box for _, box in studs)))
        result = Geometry(
            bodies,
            studs,
            tuple(translate(c) for c in base.receivers),
            frozenset(
                (x + offset[0] * 4, y + offset[1] * 4, z + offset[2] * 4)
                for x, y, z in base.coverage
            ),
            (tuple(vertices.min(0)), tuple(vertices.max(0))),
            frozenset(
                (x + offset[0] * 4, y + offset[1] * 4, z + offset[2] * 4)
                for x, y, z in base.positive_volume
            ),
            freeze(
                q.body_triangles_mm(placement)
                if placement.brick_type.part_id in LONG_RECTANGULAR_IDS | frozenset(q.M12C_PART_IDS)
                else legacy.placement_triangles(placement)
            ),
        )
        self.entries[key] = result
        self.misses += 1
        self.build_seconds += monotonic() - started
        work.charge("geometry builds")
        return result


def intersects(a: Bounds, b: Bounds) -> bool:
    # Closed bounds retain touching interfaces and exact bucket boundaries.
    return all(x <= v and u <= y for x, y, u, v in zip(a[0], a[1], b[0], b[1], strict=True))


def buckets(bounds: Bounds) -> Iterator[tuple[int, int, int]]:
    low = np.floor(np.asarray(bounds[0]) / BUCKET_MM).astype(int)
    high = np.floor(np.asarray(bounds[1]) / BUCKET_MM).astype(int)
    yield from product(*(range(int(a), int(b) + 1) for a, b in zip(low, high, strict=True)))


@dataclass(frozen=True, slots=True)
class SpatialIndex:
    bins: Mapping[tuple[int, int, int], frozenset[int]]
    bounds: Mapping[int, Bounds]
    entries: int

    @classmethod
    def build(cls, shapes: Mapping[int, Geometry], work: Work) -> "SpatialIndex":
        bins: dict[tuple[int, int, int], set[int]] = {}
        entries = 0
        for owner, shape in shapes.items():
            for bucket in buckets(shape.bounds):
                entries += 1
                if entries > work.limits.spatial_entries:
                    raise WorkLimit("spatial entry limit")
                bins.setdefault(bucket, set()).add(owner)
            work.charge("index owners")
        work.charge("index rebuilds")
        return cls(
            MappingProxyType({k: frozenset(v) for k, v in bins.items()}),
            MappingProxyType({k: v.bounds for k, v in shapes.items()}),
            entries,
        )

    def updated(
        self, removed: set[int], added: Mapping[int, Geometry], work: Work
    ) -> "SpatialIndex":
        # Copy mapping references, sharing immutable untouched memberships. Only
        # buckets touched by this transaction allocate replacement owner sets.
        bins = dict(self.bins)
        bounds = dict(self.bounds)
        entries = self.entries
        for owner in sorted(removed):
            for bucket in buckets(bounds.pop(owner)):
                members = bins[bucket] - {owner}
                entries -= 1
                if members:
                    bins[bucket] = members
                else:
                    del bins[bucket]
                work.charge("index membership changes")
        for owner, shape in added.items():
            bounds[owner] = shape.bounds
            for bucket in buckets(shape.bounds):
                entries += 1
                if entries > work.limits.spatial_entries:
                    raise WorkLimit("spatial entry limit")
                bins[bucket] = bins.get(bucket, frozenset()) | {owner}
                work.charge("index membership changes")
        work.charge("index updates")
        return SpatialIndex(MappingProxyType(bins), MappingProxyType(bounds), entries)

    def query(self, bounds: Bounds, work: Work) -> tuple[int, ...]:
        owners: set[int] = set()
        for bucket in buckets(bounds):
            members = self.bins.get(bucket, ())
            work.charge("owner visits", len(members))
            owners.update(members)
        return tuple(i for i in sorted(owners) if intersects(bounds, self.bounds[i]))


def sweep_pairs(shapes: Mapping[int, Geometry], work: Work) -> Iterator[tuple[int, int]]:
    """Independent complete closed-AABB sweep; no spatial hash/incremental state."""
    active: list[int] = []
    for owner in sorted(shapes, key=lambda k: (shapes[k].bounds[0][0], k)):
        bounds = shapes[owner].bounds
        active = [i for i in active if shapes[i].bounds[1][0] >= bounds[0][0]]
        for other in active:
            work.charge("sweep visits")
            if intersects(bounds, shapes[other].bounds):
                yield min(owner, other), max(owner, other)
        active.append(owner)


def prisms_overlap(first: np.ndarray, second: np.ndarray) -> bool:
    """Reviewed SAT, batching only cross products; axis order/math are unchanged.

    The original qualification function remains the exhaustive reference. No
    axes are deduplicated and scalar projection/roundoff decisions stay exact.
    """
    if np.any(
        np.minimum(first.max(axis=0), second.max(axis=0))
        <= np.maximum(first.min(axis=0), second.min(axis=0))
    ):
        return False
    faces = np.asarray(q._FACES)
    edges = np.asarray(q._EDGES)
    first_edges = first[edges[:, 1]] - first[edges[:, 0]]
    second_edges = second[edges[:, 1]] - second[edges[:, 0]]
    axes = np.concatenate(
        (
            np.cross(
                first[faces[:, 1]] - first[faces[:, 0]], first[faces[:, 2]] - first[faces[:, 0]]
            ),
            np.cross(
                second[faces[:, 1]] - second[faces[:, 0]], second[faces[:, 2]] - second[faces[:, 0]]
            ),
            np.cross(first_edges[:, None, :], second_edges[None, :, :]).reshape(-1, 3),
        )
    )
    for axis in axes:
        length = float(np.linalg.norm(axis))
        if length == 0:
            continue
        projection_a, projection_b = first @ (axis / length), second @ (axis / length)
        separation = min(projection_a.max(), projection_b.max()) - max(
            projection_a.min(), projection_b.min()
        )
        if separation < -q.SEPARATION_ROUNDOFF_MM or separation == 0:
            return False
    return True


def overlap(a: np.ndarray, b: np.ndarray, work: Work) -> bool:
    work.charge("SAT calls")
    return prisms_overlap(a, b)


def pair_edges(
    a: int,
    b: int,
    placements: Mapping[int, BrickPlacement],
    shapes: Mapping[int, Geometry],
    work: Work,
) -> set[Edge]:
    first, second = shapes[a], shapes[b]
    if any(overlap(p, other, work) for p in first.bodies for other in second.bodies):
        raise ValueError("body collision")
    specialised = all(placements[i].brick_type.part_id in m.SPECIALISED_IDS for i in (a, b))
    edges: set[Edge] = set()
    for lower, upper in ((a, b), (b, a)):
        source, target = shapes[lower], shapes[upper]
        contact = not specialised and bool(
            matching_vertical_connectors((c for c, _ in source.studs), target.receivers)
        )
        if contact:
            edges.add((lower, upper))
        for stud, box in source.studs:
            work.charge("clearance checks")
            if any(overlap(box, prism, work) for prism in target.bodies) and (
                not contact or not matching_vertical_connectors((stud,), target.receivers)
            ):
                raise ValueError("stud clearance")
    return edges


def permissions(
    placement: BrickPlacement,
    shape: Geometry,
    allowed: np.ndarray,
    protected: frozenset[MicroCell],
    work: Work,
    *,
    owner: int | None = None,
    historical: HistoricalProtection | None = None,
    seen: set[StudMembership] | None = None,
) -> None:
    if any(
        s.start < 0 or s.stop > n for s, n in zip(envelope(placement), allowed.shape, strict=True)
    ):
        raise ValueError("bounds")
    if placement.brick_type.part_id in m.CURVED_IDS and any(
        high > count * unit
        for high, count, unit in zip(shape.bounds[1], allowed.shape, q.MM_SCALE, strict=True)
    ):
        # The authored decimal roof fringe can exceed the nominal envelope.
        raise ValueError("bounds")
    colour = REFINEMENT_COLORS_BY_KEY.get(placement.color)
    if (
        colour is None
        or placement.color_id not in (None, colour.color_id)
        or not verified(placement.brick_type, colour)
    ):
        raise ColourPermissionError(placement)
    if any(
        not all(0 <= value // 4 < size for value, size in zip(cell, allowed.shape, strict=True))
        or not allowed[tuple(value // 4 for value in cell)]
        for cell in shape.coverage
    ):
        raise ValueError("material permission")
    if shape.coverage & protected:
        raise ValueError("protected volume")
    for _, box in shape.studs:
        low = np.floor(box.min(0) / q.MM_SCALE * 4).astype(int)
        high = np.ceil(box.max(0) / q.MM_SCALE * 4).astype(int)
        if placement.brick_type.part_id in ("3063b", "3747b"):
            # These newly reviewed structural studs reserve their complete
            # clearance boxes; historical material contracts stay frozen.
            for cell in product(*(range(int(a), int(b)) for a, b in zip(low, high, strict=True))):
                if (
                    any(v // 4 < 0 or v // 4 >= n for v, n in zip(cell, allowed.shape, strict=True))
                    or not allowed[tuple(v // 4 for v in cell)]
                ):
                    raise ValueError("stud material permission")
        for cell in protected:
            work.charge("graph visits")
            if all(a <= v < b for a, v, b in zip(low, cell, high, strict=True)):
                raise ValueError("protected stud volume")
    if historical is not None:
        for cell in shape.coverage:
            if historical.contains(cell, work):
                raise ValueError("protected cavity body volume")
        for stud_index, (_, box) in enumerate(shape.studs):
            low = np.floor(box.min(0) / q.MM_SCALE * 4).astype(int)
            high = np.ceil(box.max(0) / q.MM_SCALE * 4).astype(int)
            for x, y, z in product(
                *(range(int(a), int(b)) for a, b in zip(low, high, strict=True))
            ):
                cell = (x, y, z)
                if historical.contains(cell, work):
                    if owner is None or owner >= len(historical.baseline) or owner < 0:
                        raise ValueError("protected cavity stud volume")
                    record = (owner, stud_index, cell)
                    if (
                        placement != historical.baseline[owner]
                        or record not in historical.exceptions
                    ):
                        raise ValueError("protected cavity stud volume")
                    if seen is not None:
                        seen.add(record)


def graph_state(
    placements: Mapping[int, BrickPlacement], edges: frozenset[Edge], work: Work
) -> tuple[frozenset[int], tuple[frozenset[int], ...]]:
    links: dict[int, set[int]] = {i: set() for i in placements}
    lower: dict[int, set[int]] = {i: set() for i in placements}
    for a, b in edges:
        work.charge("graph visits")
        links[a].add(b)
        links[b].add(a)
        lower[b].add(a)
    grounded: set[int] = set()
    for i in sorted(placements, key=lambda k: (placements[k].position.z, k)):
        work.charge("graph visits", 1 + len(lower[i]))
        p = placements[i]
        if p.position.z == 0 and p.brick_type.part_id in legacy.CANDIDATE_IDS + q.M12C_PART_IDS:
            raise ValueError("support unreachable")
        if p.position.z == 0 or lower[i] & grounded:
            grounded.add(i)
        else:
            raise ValueError("support unreachable")
    return frozenset(grounded), tuple(frozenset(g) for g in components(links))


@dataclass(frozen=True, slots=True)
class Assembly:
    placements: Mapping[int, BrickPlacement]
    shapes: Mapping[int, Geometry]
    spatial: SpatialIndex
    edges: frozenset[Edge]
    grounded: frozenset[int]
    groups: tuple[frozenset[int], ...]
    allowed: np.ndarray
    protected: frozenset[MicroCell]
    historical: HistoricalProtection | None
    cache: GeometryCache
    next_id: int
    version: int = 0
    lineage: tuple[tuple[tuple[int, ...], tuple[int, ...]], ...] = ()

    @classmethod
    def build(
        cls,
        parts: tuple[BrickPlacement, ...],
        allowed: np.ndarray,
        protected: frozenset[MicroCell],
        cap: int,
        work: Work,
        *,
        historical: HistoricalProtection | None = None,
    ) -> "Assembly":
        if not parts or len(parts) > min(cap, work.limits.assembly_parts):
            raise ValueError("input part limit")
        if (
            allowed.ndim != 3
            or allowed.dtype != bool
            or allowed.size > work.limits.grid_cells
            or len(protected) > work.limits.protected_cells
        ):
            raise ValueError("input permission limit")
        cache = GeometryCache()
        placements = dict(enumerate(parts))
        shapes = {i: cache.get(p, work) for i, p in placements.items()}
        check_coverage(shapes, work)
        if historical is not None and historical.baseline != parts:
            raise ValueError("historical baseline mismatch")
        edges, grounded, groups = complete_validation(
            placements, shapes, allowed, protected, work, historical
        )
        return cls(
            MappingProxyType(placements),
            MappingProxyType(shapes),
            SpatialIndex.build(shapes, work),
            edges,
            grounded,
            groups,
            freeze(allowed.copy()),
            protected,
            historical,
            cache,
            len(parts),
        )

    def removed_by(self, placement: BrickPlacement, work: Work) -> set[int]:
        section = envelope(placement)
        bounds: Bounds = (
            tuple(s.start * unit for s, unit in zip(section, q.MM_SCALE, strict=True)),
            tuple(s.stop * unit for s, unit in zip(section, q.MM_SCALE, strict=True)),
        )
        return {
            i
            for i in self.spatial.query(bounds, work)
            if all(
                a.start < b.stop and b.start < a.stop
                for a, b in zip(section, envelope(self.placements[i]), strict=True)
            )
        }

    def propose(
        self,
        removed: set[int],
        added: tuple[BrickPlacement, ...],
        cap: int,
        work: Work,
        *,
        independent: bool = True,
    ) -> "Assembly":
        if not removed <= self.placements.keys():
            raise ValueError("stale removed owner")
        if len(removed) > MAX_REMOVED_PARTS or any(
            self.placements[i].position.z == 0 for i in removed
        ):
            raise ValueError("foundation or removal limit")
        if any(
            self.placements[i].brick_type.part_id in m.COMPATIBLE_HISTORICAL_IDS
            and (
                not added
                or not all(
                    a.start <= b.start and b.stop <= a.stop
                    for a, b in zip(envelope(added[0]), envelope(self.placements[i]), strict=True)
                )
            )
            for i in removed
        ):
            raise ValueError("partial historical owner removal")
        if any(self.placements[i].brick_type.part_id in m.CURVED_IDS for i in removed):
            raise ValueError("curved historical owner removal unreviewed")
        if len(self.placements) - len(removed) + len(added) > min(cap, work.limits.assembly_parts):
            raise ValueError("part budget")
        cache = self.cache.fork()
        placements = {i: p for i, p in self.placements.items() if i not in removed}
        shapes = {i: s for i, s in self.shapes.items() if i not in removed}
        added_ids = set(range(self.next_id, self.next_id + len(added)))
        for i, p in zip(sorted(added_ids), added, strict=True):
            shape = cache.get(p, work)
            permissions(
                p, shape, self.allowed, self.protected, work, owner=i, historical=self.historical
            )
            placements[i], shapes[i] = p, shape
        check_coverage(shapes, work)
        edges = {e for e in self.edges if not removed.intersection(e)}
        for i in sorted(added_ids):
            # Every new/new pair and every new/retained interaction is checked.
            neighbours = set(self.spatial.query(shapes[i].bounds, work)) - removed
            neighbours.update(
                j for j in added_ids if j < i and intersects(shapes[i].bounds, shapes[j].bounds)
            )
            for j in sorted(neighbours):
                edges.update(pair_edges(i, j, placements, shapes, work))
        frozen_edges = frozenset(edges)
        grounded, groups = graph_state(placements, frozen_edges, work)
        dependencies(self, removed, added_ids, frozen_edges, groups, work)
        prospective = Assembly(
            MappingProxyType(placements),
            MappingProxyType(shapes),
            self.spatial.updated(removed, {i: shapes[i] for i in sorted(added_ids)}, work),
            frozen_edges,
            grounded,
            groups,
            self.allowed,
            self.protected,
            self.historical.retire(removed, work) if self.historical is not None else None,
            cache,
            self.next_id + len(added),
            self.version + 1,
            (*self.lineage, (tuple(sorted(removed)), tuple(sorted(added_ids)))),
        )
        if independent:
            prospective.audit(cap, work)
        return prospective

    def audit(self, cap: int, work: Work) -> None:
        """Rebuild geometry/permissions/pairs/graphs, trusting no snapshot geometry."""
        if len(self.placements) > cap:
            raise ValueError("part budget")
        rebuilt = GeometryCache()
        shapes = {i: rebuilt.get(p, work) for i, p in self.placements.items()}
        edges, grounded, groups = complete_validation(
            self.placements, shapes, self.allowed, self.protected, work, self.historical
        )
        if edges != self.edges or grounded != self.grounded or set(groups) != set(self.groups):
            raise ValueError("independent state disagreement")
        work.charge("independent audits")


def check_coverage(shapes: Mapping[int, Geometry], work: Work) -> None:
    if sum(len(s.coverage) for s in shapes.values()) > work.limits.coverage_cells:
        raise WorkLimit("coverage memory limit")


def complete_validation(
    placements: Mapping[int, BrickPlacement],
    shapes: Mapping[int, Geometry],
    allowed: np.ndarray,
    protected: frozenset[MicroCell],
    work: Work,
    historical: HistoricalProtection | None = None,
) -> tuple[frozenset[Edge], frozenset[int], tuple[frozenset[int], ...]]:
    seen: set[StudMembership] = set()
    for i, p in placements.items():
        permissions(
            p, shapes[i], allowed, protected, work, owner=i, historical=historical, seen=seen
        )
    if historical is not None and seen != historical.exceptions:
        raise ValueError("historical exception disagreement")
    edges: set[Edge] = set()
    for a, b in sweep_pairs(shapes, work):
        edges.update(pair_edges(a, b, placements, shapes, work))
    frozen_edges = frozenset(edges)
    grounded, groups = graph_state(placements, frozen_edges, work)
    return frozen_edges, grounded, groups


def dependencies(
    before: Assembly,
    removed: set[int],
    added: set[int],
    edges: frozenset[Edge],
    groups: tuple[frozenset[int], ...],
    work: Work,
) -> None:
    incoming = {b for a, b in edges if a in added}
    outgoing = {a for a, b in edges if b in added}
    for a, b in before.edges:
        work.charge("graph visits")
        if a in removed and b not in removed and b not in incoming:
            raise ValueError("retained dependency")
        if b in removed and a not in removed and a not in outgoing:
            raise ValueError("retained dependency")
    group_by_owner = {i: n for n, group in enumerate(groups) for i in group}
    for group in before.groups:
        survivors = group - removed
        work.charge("graph visits", len(survivors))
        if len({group_by_owner[i] for i in survivors}) > 1:
            raise ValueError("retained component split")
    if len({group_by_owner[i] for i in added}) > 1:
        raise ValueError("fragmented replacement paths")
    if (
        added
        and len(before.placements) > len(removed)
        and not any(added <= group and group - added for group in groups)
    ):
        raise ValueError("replacement disconnected from retained assembly")


def exhaustive_neighbours(shapes: Mapping[int, Geometry]) -> set[tuple[int, int]]:
    """Small-fixture discovery oracle, independent of both sweep and hashing."""
    return {
        (a, b)
        for a in shapes
        for b in shapes
        if a < b and intersects(shapes[a].bounds, shapes[b].bounds)
    }
