"""Offline M6A.3A occupancy reference and bounded primary-pose enumeration."""

import argparse
import json
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from itertools import product
from pathlib import Path
from time import monotonic

from PIL import Image, ImageDraw

from app.conversion import experimental_assembly as ea
from app.conversion import specialised_reconstruction as special
from app.conversion.core import BrickPlacement, GridPosition
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.v83_mechanics import envelope
from app.conversion.v84_reconstruction import pose_record
from app.conversion.v85_foundation import FOUNDATION_HEIGHT
from scripts import run_catalogue_milestone_6ap2_pilot as pilot

# Frozen before evaluation: a 3x3 horizontal square and seven heights around
# each physical seed. Heights span the reviewed three-plate support drop.
HORIZONTAL_RADIUS = 1
VERTICAL_RADIUS = 3
MAX_POSES = 2268  # 3 regions * 3 parts * 9 anchors * 7 heights * 4 turns
MAX_SECONDS = 900
MAX_OUTPUT_BYTES = 32_000_000
PROFILES = {
    "54200": (("0", ".5"), (".8", "1.7"), (".966665", "1.95"), ("1", "1.95")),
    "3039": (("0", ".5"), ("1", "3"), ("2", "3")),
    "3298": (("0", ".5"), ("2", "3"), ("3", "3")),
}


def profile_intersection(profile, x, z):
    """Exact positive area of the profile within a quarter-cell XZ rectangle."""
    xl, xr, zl, zr = F(x, 4), F(x + 1, 4), F(z, 4), F(z + 1, 4)
    for (x0, h0), (x1, h1) in zip(profile, profile[1:], strict=False):
        left, right = max(xl, x0), min(xr, x1)
        if left >= right or zr <= 0:
            continue
        # The roof is linear. Its maximum over the interval is at an endpoint.
        roof_left = h0 + (h1 - h0) * (left - x0) / (x1 - x0)
        roof_right = h0 + (h1 - h0) * (right - x0) / (x1 - x0)
        if max(roof_left, roof_right) > zl:
            return True
    return False


@lru_cache(maxsize=12)
def reference_local(part_id, angle):
    part = PART_BY_ID[part_id]
    profile = tuple((F(x), F(z)) for x, z in PROFILES[part_id])
    result = set()
    for x, y, z in product(
        range(4 * part.length_studs),
        range(4 * part.width_studs),
        range(4 * part.height_plates),
    ):
        if not profile_intersection(profile, x, z):
            continue
        if angle == 0:
            rx, ry = x, y
        elif angle == 90:
            rx, ry = y, 4 * part.length_studs - 1 - x
        elif angle == 180:
            rx, ry = 4 * part.length_studs - 1 - x, 4 * part.width_studs - 1 - y
        elif angle == 270:
            rx, ry = 4 * part.width_studs - 1 - y, x
        else:
            raise ValueError("quarter turn required")
        result.add((rx, ry, z))
    return frozenset(result)


def reference_world(placement):
    offset = (placement.position.x * 4, placement.position.y * 4, placement.position.z * 4)
    return frozenset(
        tuple(a + b for a, b in zip(cell, offset, strict=True))
        for cell in reference_local(placement.brick_type.part_id, placement.orientation_degrees)
    )


def domain(seed, part_id):
    for x, y, z, angle in product(
        range(seed[0] - HORIZONTAL_RADIUS, seed[0] + HORIZONTAL_RADIUS + 1),
        range(seed[1] - HORIZONTAL_RADIUS, seed[1] + HORIZONTAL_RADIUS + 1),
        range(seed[2] - VERTICAL_RADIUS, seed[2] + VERTICAL_RADIUS + 1),
        (0, 90, 180, 270),
    ):
        yield BrickPlacement(PART_BY_ID[part_id], GridPosition(x, y, z), angle, "black")


def pose_key(p):
    return (p.brick_type.part_id, p.position.x, p.position.y, p.position.z, p.orientation_degrees)


def within_bounds(p, shape):
    return all(s.start >= 0 and s.stop <= n for s, n in zip(envelope(p), shape, strict=True))


def overlapping_owners(p, parts):
    section = envelope(p)
    return [
        i
        for i, other in enumerate(parts)
        if all(
            a.start < b.stop and b.start < a.stop
            for a, b in zip(section, envelope(other), strict=True)
        )
    ]


def primary_status(p, shape, allowed, historical, work):
    try:
        ea.permissions(p, shape, allowed, frozenset(), work, historical=historical)
    except ValueError as error:
        return str(error)
    return "passed"


def verify_failures(name, allowed, historical):
    path = (
        pilot.ROOT
        / f"artifacts/catalog-expansion/milestone-6a3a/partial-{name}-01/material-failures.json"
    )
    records = json.loads(path.read_text())["records"]
    cache = {}
    classifications = Counter()
    disagreements = []
    for row in records:
        p = row["placement"]
        part = BrickPlacement(
            PART_BY_ID[p["partId"]], GridPosition(*p["position"]), p["rotation"], p["colour"]
        )
        key = pose_key(part)
        if key not in cache:
            reference = reference_world(part)
            actual = ea.geometry(part).coverage
            missing, extra = reference - actual, actual - reference
            cache[key] = (reference, missing, extra)
            if missing or extra:
                disagreements.append(
                    {
                        "pose": p,
                        "referenceOnly": sorted(missing),
                        "implementationOnly": sorted(extra),
                    }
                )
        reference, _, _ = cache[key]
        cells = row["cells"]
        if not cells or any(
            c["coarse"] != [v // 4 for v in c["micro"]]
            or allowed[tuple(c["coarse"])]
            or c["historicalCavity"] != historical.contains(tuple(c["micro"]), ea.Work())
            for c in cells
        ):
            raise ValueError("recorded failed cell does not match frozen mask/frame")
        actual = reference - cache[key][1] | cache[key][2]
        failed = {cell for cell in actual if not allowed[tuple(v // 4 for v in cell)]}
        if failed != {tuple(c["micro"]) for c in cells}:
            raise ValueError("recorded failure cells are incomplete")
        genuine = any(tuple(c["micro"]) in reference for c in cells)
        classifications[
            "positive forbidden body" if genuine else "no independently positive failed cell"
        ] += 1
    return {
        "trials": len(records),
        "uniquePoses": len(cache),
        "classification": dict(classifications),
        "disagreements": disagreements,
    }


def render_cross_sections(name, folder, rows, parts, allowed, historical):
    """Draw physical XZ slices through actual rejected and feasible poses."""
    failures = json.loads(
        (
            pilot.ROOT
            / "artifacts/catalog-expansion/milestone-6a3a"
            / f"partial-{name}-01/material-failures.json"
        ).read_text()
    )["records"]
    for part_id in special.EXPERIMENTAL_IDS:
        rejected = next(row for row in failures if row["placement"]["partId"] == part_id)
        feasible = next(
            (
                row
                for row in rows
                if row["partId"] == part_id
                and row["materialAndProtectionValid"]
                and not row["originalStream"]
            ),
            None,
        )
        for kind, row in (("rejected", rejected), ("feasible", feasible)):
            if row is None:
                continue
            pose = row["placement"] if kind == "rejected" else row
            p = BrickPlacement(
                PART_BY_ID[part_id], GridPosition(*pose["position"]), pose["rotation"], "black"
            )
            body = reference_world(p)
            y = row["cells"][0]["micro"][1] if kind == "rejected" else min(c[1] for c in body)
            section = envelope(p)
            x0, x1 = section[0].start * 4 - 4, section[0].stop * 4 + 4
            z0, z1 = section[2].start * 4 - 4, section[2].stop * 4 + 4
            scale, margin = 8, 42
            canvas = Image.new(
                "RGB", (max(600, (x1 - x0) * scale + margin * 2), (z1 - z0) * scale + 100), "white"
            )
            draw = ImageDraw.Draw(canvas)

            for x, z in product(range(x0, x1), range(z0, z1)):
                coarse = (x // 4, y // 4, z // 4)
                inside = all(0 <= v < n for v, n in zip(coarse, allowed.shape, strict=True))
                permitted = inside and bool(allowed[coarse])
                cavity = historical.contains((x, y, z), ea.Work())
                color = (225, 241, 225) if permitted else (235, 235, 235)
                if cavity:
                    color = (185, 155, 210)
                if (x, y, z) in body:
                    color = (65, 145, 210) if permitted else (225, 65, 65)
                draw.rectangle(
                    (
                        margin + (x - x0) * scale,
                        margin + (z1 - z - 1) * scale,
                        margin + (x - x0 + 1) * scale - 1,
                        margin + (z1 - z) * scale - 1,
                    ),
                    fill=color,
                )
            for stock in parts:
                if stock.brick_type.shape != "rectangular":
                    continue
                a, b, c = envelope(stock)
                if (
                    not b.start * 4 <= y < b.stop * 4
                    or a.stop * 4 <= x0
                    or a.start * 4 >= x1
                    or c.stop * 4 <= z0
                    or c.start * 4 >= z1
                ):
                    continue
                left = margin + (max(a.start * 4, x0) - x0) * scale
                right = margin + (min(a.stop * 4, x1) - x0) * scale
                top = margin + (z1 - min(c.stop * 4, z1)) * scale
                bottom = margin + (z1 - max(c.start * 4, z0)) * scale
                draw.rectangle((left, top, right, bottom), outline=(20, 20, 20), width=1)
            draw.text(
                (4, 4),
                f"{name} {part_id} {kind} anchor={pose['position']} rot={pose['rotation']} y={y}/4",
                fill="black",
            )
            draw.text(
                (4, canvas.height - 46),
                "green permitted | gray forbidden | purple cavity",
                fill="black",
            )
            draw.text(
                (4, canvas.height - 28),
                "blue body | red forbidden body | black stock outlines",
                fill="black",
            )
            canvas.save(folder / f"{name}-{part_id}-{kind}.png")


def run(name, folder, freeze, diagnostics):
    started = monotonic()
    if freeze["candidateLimits"]["support_drop"] != VERTICAL_RADIUS:
        raise ValueError("frozen support-drop scope changed")
    _, parts, allowed, historical, _ = pilot.inputs(name, freeze, diagnostics)
    failure_check = verify_failures(name, allowed, historical)
    work = ea.Work(ea.Budgets(seconds=MAX_SECONDS, protection_queries=20_000_000))
    cache = ea.GeometryCache()
    rows, counts = [], Counter()
    inspected = 0
    for region, info in enumerate(freeze["regions"][name]):
        seed = tuple(info["seed"][:2]) + (info["seed"][2] + FOUNDATION_HEIGHT,)
        originals = {
            pose_key(p)
            for p in special.candidates_near(
                seed,
                info["missing"],
                special.Admission(frozenset(special.EXPERIMENTAL_IDS)),
                "black",
                special.DEFAULT_LIMITS,
            )
        }
        for part_id in special.EXPERIMENTAL_IDS:
            seen = set()
            for p in domain(seed, part_id):
                key = pose_key(p)
                if key in seen:
                    continue
                seen.add(key)
                inspected += 1
                if inspected > MAX_POSES or monotonic() - started > MAX_SECONDS:
                    raise RuntimeError("diagnostic pose/time limit exceeded")
                valid_bounds = within_bounds(p, allowed.shape)
                status = "bounds"
                owners = []
                if valid_bounds:
                    shape = cache.get(p, work)
                    status = primary_status(p, shape, allowed, historical, work)
                    owners = overlapping_owners(p, parts)
                expected_statuses = {
                    "bounds",
                    "manufactured colour",
                    "material permission",
                    "passed",
                    "protected volume",
                    "protected stud volume",
                    "protected cavity body volume",
                    "protected cavity stud volume",
                }
                if status not in expected_statuses:
                    raise ValueError(f"unexpected primary permission condition: {status}")
                material = status not in ("bounds", "manufactured colour", "material permission")
                protected = status == "passed"
                original = key in originals
                row = {
                    "region": region,
                    **pose_record(p),
                    "boundsValid": valid_bounds,
                    "primaryStatus": status,
                    "manufacturedColourValid": None
                    if not valid_bounds
                    else status != "manufactured colour",
                    "materialValid": material,
                    "materialAndProtectionValid": protected,
                    "originalStream": original,
                    "overlappingOwners": owners,
                    "potentialSupport": "not evaluated",
                    "mechanicallyEligible": "not evaluated",
                }
                rows.append(row)
                prefix = (region, part_id)
                counts[(*prefix, "inspected")] += 1
                counts[(*prefix, "bounds")] += valid_bounds
                counts[(*prefix, "material")] += material
                counts[(*prefix, "protected")] += protected
                counts[(*prefix, "overlooked")] += protected and not original
                counts[(*prefix, "overlapping")] += protected and bool(owners)
    summary = [
        {
            "region": region,
            "partId": part,
            **{
                field: counts[(region, part, field)]
                for field in (
                    "inspected",
                    "bounds",
                    "material",
                    "protected",
                    "overlooked",
                    "overlapping",
                )
            },
        }
        for region in range(3)
        for part in special.EXPERIMENTAL_IDS
    ]
    result = {
        "model": name,
        "limits": {
            "poses": MAX_POSES,
            "seconds": MAX_SECONDS,
            "outputBytes": MAX_OUTPUT_BYTES,
            "protectionQueries": work.limits.protection_queries,
        },
        "failureReference": failure_check,
        "summary": summary,
        "poses": rows,
        "work": dict(work.counts),
        "elapsedSeconds": monotonic() - started,
    }
    render_cross_sections(name, folder, rows, parts, allowed, historical)
    encoded = json.dumps(result, separators=(",", ":"))
    if len(encoded.encode()) > MAX_OUTPUT_BYTES:
        raise RuntimeError("diagnostic output limit exceeded")
    (folder / f"{name}.json").write_text(encoded + "\n")
    print(name, json.dumps({"failures": failure_check, "summary": summary}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=("duck", "mansion"), required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    freeze = json.loads(
        (pilot.ROOT / "artifacts/catalog-expansion/milestone-6ac/pilot-freeze.json").read_text()
    )
    diagnostics = json.loads((pilot.BASE / "fine-intersections.json").read_text())
    run(args.model, args.output, freeze, diagnostics)


if __name__ == "__main__":
    main()
