"""Summaries and placement diagrams from the recorded V8.10 trials."""

from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

from app.conversion.v83_mechanics import envelope
from app.conversion.v87_refinement import _placement
from app.conversion.v88_pose import LDU_PER_PLATE, LDU_PER_STUD, MM_PER_LDU
from app.conversion.v810_reconstruction import CONSTRAINTS
from scripts.run_geometry_first_v88 import _write


def summarize_constraints(output: Path, rows: list[dict[str, Any]]) -> None:
    by_cohort: dict[str, dict[str, Any]] = {}
    for cohort in ("development", "holdout"):
        selected = [
            r for r in rows if (r["region"]["cohort"] == "holdout") == (cohort == "holdout")
        ]
        independent: Counter[str] = Counter()
        cumulative: Counter[str] = Counter()
        for row in selected:
            independent.update(row["independentFailures"])
            cumulative.update(row["cumulativePasses"])
        by_cohort[cohort] = {
            "independentFailures": {key: independent[key] for key in CONSTRAINTS},
            "cumulativePasses": {key: cumulative[key] for key in CONSTRAINTS},
        }
    gaps = []
    for number, row in enumerate(rows, 1):
        baseline = row["baseline"]["scoreMm"]
        geometric: dict[str, float] = {}
        strict: dict[str, float] = {}
        for repertoire, data in row["geometric"].items():
            score = data["bestIsolatedRepertoireCandidate"]
            if score is not None:
                geometric[repertoire] = score["metrics"]["scoreMm"]
            score = data["bestHistoricalPermissionCandidate"]
            if score is not None:
                strict[repertoire] = score["metrics"]["scoreMm"]
        mechanical = {
            arm: result["best"]["scoreMm"]
            for arm, result in row["arms"].items()
            if result["best"] is not None
        }
        best_hypothetical = min(geometric.values(), default=None)
        best_strict = min(strict.values(), default=None)
        best_feasible = min(mechanical.values(), default=None)
        gaps.append(
            {
                "regionNumber": number,
                "region": row["region"],
                "existingScoreMm": baseline,
                "bestGeometryOnlyScoreMm": best_hypothetical,
                "bestStrictExteriorScoreMm": best_strict,
                "bestLocallyFeasibleScoreMm": best_feasible,
                "integratedScoreMm": None,
                "sameDiagnosticPoolMaterialGapMm": best_strict - best_hypothetical
                if best_strict is not None and best_hypothetical is not None
                else None,
                "feasibleVsHypotheticalGapMm": best_feasible - best_hypothetical
                if best_feasible is not None and best_hypothetical is not None
                else None,
                "geometryOnlyScoresByRepertoire": geometric,
                "strictScoresByRepertoire": strict,
                "feasibleScoresByArm": mechanical,
            }
        )
    _write(
        output / "constraint-attribution.json",
        {
            "constraintOrder": CONSTRAINTS,
            "constructionTrialsByCohort": by_cohort,
            "regions": gaps,
            "interpretation": (
                "Material gaps compare the same diagnostic pool. Feasible scores also depend "
                "on candidate generation, bounded search, and extra support parts."
            ),
        },
    )


def placement_diagram(output: Path, row: dict[str, Any], *, caption: str) -> None:
    """Draw old/new stock in matched XZ and YZ sections using the exact part envelopes."""
    old, new, offsets = row["removed"], row["upright"], row["offset"]
    before = [(_placement(p["partId"], tuple(p["position"]), p["rotation"]), False) for p in old]
    after = [(_placement(p["partId"], tuple(p["position"]), p["rotation"]), True) for p in new]
    stock = {}
    for p, _ in (*before, *after):
        sx, sy, sz = envelope(p)
        stock[p] = (
            np.array((sx.start, sy.start, sz.start)) * (LDU_PER_STUD, LDU_PER_STUD, LDU_PER_PLATE),
            np.array((sx.stop, sy.stop, sz.stop)) * (LDU_PER_STUD, LDU_PER_STUD, LDU_PER_PLATE),
        )
    from app.conversion.v88_pose import PhysicalPlacement, Pose
    from app.conversion.v88_regional import _offset_body

    physical = [
        PhysicalPlacement(
            p["part_id"],
            p["ldraw_id"],
            p["color_id"],
            Pose(tuple(p["pose"]["translation"]), tuple(tuple(r) for r in p["pose"]["rotation"])),
            tuple(p["source_origin"]),
            tuple(tuple(r) for r in p["source_basis"]),
        )
        for p in offsets
    ]
    mixed = [(p.part_id, *map(np.asarray, _offset_body(p))) for p in physical]
    exact = (row.get("mixedNominalEvidence") or {}).get("engagements", [])
    contacts = [tuple(c["engagementLdu"]) for c in row["requiredRetainedInterfaces"]]
    old_contacts = np.asarray(contacts).reshape(-1, 3)
    new_contacts = np.asarray([*contacts, *(tuple(hit[2]) for hit in exact)]).reshape(-1, 3)
    clips = [v for box in stock.values() for v in box] + [v for _, a, b in mixed for v in (a, b)]
    low, high = np.min(clips, axis=0), np.max(clips, axis=0)
    size = 320
    scale = min(3.4, (size - 44) / max(high - low))
    image = Image.new("RGB", (2 * size, 2 * size + 52), "#f1f4f7")
    draw = ImageDraw.Draw(image)
    draw.text((16, 12), caption, fill="#172538")
    for axis, axes in enumerate(("XZ", "YZ")):
        for column, (label, parts) in enumerate(
            (("Removed stock", before), ("Replacement", after))
        ):
            left, top = column * size, 36 + axis * size
            draw.rectangle(
                (left + 8, top, left + size - 8, top + size - 8), fill="white", outline="#bdcad6"
            )
            draw.text((left + 20, top + 12), f"{label} / {axes}", fill="#172538")

            def project(
                point: np.ndarray, axis: int = axis, left: int = left, top: int = top
            ) -> tuple[float, float]:
                return (
                    left + 24 + float(point[axis] - low[axis]) * scale,
                    top + size - 32 - float(point[2] - low[2]) * scale,
                )

            material = [
                (p.brick_type.part_id, *stock[p], "#d1d9e3" if not added else "#a8d6ed")
                for p, added in parts
            ]
            if column:
                material.extend((part_id, a, b, "#fac589") for part_id, a, b in mixed)
            for part_id, a, b, colour in material:
                x0, y1 = project(a)
                x1, y0 = project(b)
                draw.rectangle((x0, y0, x1, y1), fill=colour, outline="#24384b")
                if y1 - y0 > 13 and x1 - x0 > 30:
                    draw.text((x0 + 3, y0 + 1), part_id, fill="#172538")
            for point in new_contacts if column else old_contacts:
                x, y = project(point)
                draw.ellipse((x - 3, y - 3, x + 3, y + 3), fill="#9c2861")
    draw.text(
        (16, 2 * size + 35),
        f"Purple: exact contact. Orange: reviewed offset body. Scale: {MM_PER_LDU:g} mm/LDU.",
        fill="#172538",
    )
    image.save(output)
