"""Controlled, offline calibration against independently known source geometry."""

from dataclasses import asdict
from typing import Any

import numpy as np
from trimesh import Trimesh, creation, util

from app.conversion.v83_mechanics import AssemblyIndex
from app.conversion.v84_reconstruction import pose_record
from app.conversion.v87_refinement import _inherit_colours, _placement
from app.conversion.v88_fixture import Box
from app.conversion.v88_regional import _offset_options
from app.conversion.v89_boundary import certify, permission
from app.conversion.v89_local import joint_options, mixed_evidence


def permission_fixtures() -> dict[str, Any]:
    box = creation.box(extents=(32, 24, 9.55))
    box.apply_translation((16, 12, 4.775))  # Analytic top plane z = 9.55 mm.
    wedge = box.copy()
    wedge.vertices[:, 2] *= 1 - wedge.vertices[:, 0] / 64
    curved = creation.icosphere(subdivisions=2, radius=12)
    curved.apply_translation((12, 12, 12))
    thin = creation.box(extents=(32, 24, 0.05))
    sheet = Trimesh(vertices=box.vertices, faces=box.faces[:2], process=False)
    open_shell = Trimesh(vertices=box.vertices, faces=box.faces[:-2], process=False)
    aperture = Trimesh(vertices=box.vertices, faces=box.faces[:-1], process=False)
    flipped = box.copy()
    flipped.faces[0] = flipped.faces[0, ::-1]
    nonmanifold = Trimesh(
        vertices=box.vertices, faces=np.vstack((box.faces, box.faces[0])), process=False
    )
    inner = creation.box(extents=(31.8, 23.8, 9.3))
    inner.apply_translation((16, 12, 4.75))
    close = util.concatenate((box, inner))
    allowed = np.ones((6, 5, 6), dtype=bool)
    allowed[1, 1, 2] = False
    empty = np.zeros_like(allowed)
    opening = empty.copy()
    opening[1, 1, 2] = True
    cap = Box((10, 20, 16), (30, 40, 24))
    overrun = Box((10, 20, 16), (30, 40, 27))
    outside = Box((20, 20, 25), (30, 40, 30))
    single_excluded = np.zeros_like(allowed)
    cases = (
        ("watertight box / legal half-stud", box, cap, allowed, empty, True, 3.2),
        ("watertight box / excessive outward", box, overrun, allowed, empty, False, None),
        ("watertight box / genuine exterior", box, outside, single_excluded, empty, False, None),
        ("watertight box / protected opening", box, cap, allowed, opening, False, None),
        ("sloped wedge", wedge, cap, allowed, empty, False, None),
        ("curved faceted source", curved, cap, allowed, empty, True, 0.0),
        ("thin enclosed shape", thin, cap, allowed, empty, False, None),
        ("thin sheet", sheet, cap, allowed, empty, False, None),
        ("open shell", open_shell, cap, allowed, empty, False, None),
        ("intentional aperture", aperture, cap, allowed, opening, False, None),
        ("closely spaced surfaces", close, cap, allowed, empty, False, None),
        ("inconsistent orientation", flipped, cap, allowed, empty, False, None),
        ("non-manifold boundary", nonmanifold, cap, allowed, empty, False, None),
        ("unknown inside/outside", open_shell, cap, allowed, empty, False, None),
    )
    rows = []
    for name, mesh, body, material, openings, expected, exact in cases:
        boundary, reason = certify(mesh)
        result = permission(body, material, boundary, openings=openings, hollow=empty)
        rows.append(
            {
                "fixture": name,
                "certificate": reason,
                "bodyLdu": body,
                "expectedPermission": expected,
                "actualPermission": result.accepted,
                "exactExteriorMm3": exact,
                **asdict(result),
                "classificationAtInteriorExteriorProbes": (
                    boundary.classify(np.array(((12, 12, 4.6), (12, 12, 30)))).tolist()
                    if boundary
                    else [None, None]
                ),
            }
        )
    false_permissions = sum(r["actualPermission"] and not r["expectedPermission"] for r in rows)
    incorrect_rejections = sum(r["expectedPermission"] and not r["actualPermission"] for r in rows)
    analytic = [r for r in rows if r["exactExteriorMm3"] is not None]
    interval_valid = all(
        r["min_exterior_mm3"] is not None
        and r["min_exterior_mm3"] - 1e-8 <= r["exactExteriorMm3"] <= r["max_exterior_mm3"] + 1e-8
        for r in analytic
    )
    uncertain = sum(r["classificationAtInteriorExteriorProbes"][0] is None for r in rows)
    return {
        "passed": not false_permissions and not incorrect_rejections and interval_valid,
        "falsePermissions": false_permissions,
        "falsePermissionRate": false_permissions / sum(not r["expectedPermission"] for r in rows),
        "incorrectRejections": incorrect_rejections,
        "incorrectRejectionRate": incorrect_rejections / sum(r["expectedPermission"] for r in rows),
        "classificationCoverage": (len(rows) - uncertain) / len(rows),
        "uncertainClassificationRate": uncertain / len(rows),
        "analyticIntrusionIntervalsValid": interval_valid,
        "maxIncorrectlyPermittedIntrusionMm": max(
            (
                r["maximum_outward_mm"] or 0
                for r in rows
                if r["actualPermission"] and not r["expectedPermission"]
            ),
            default=0,
        ),
        "fixtures": rows,
    }


def local_fixtures() -> dict[str, Any]:
    allowed = np.ones((5, 5, 8), dtype=bool)
    ground = _placement("3023", (1, 1, 0))
    anchor = _placement("3023", (1, 1, 1))
    index = AssemblyIndex.build((ground, anchor), allowed, expanded=True)
    offset = _offset_options((2, 1, 3))[0]
    clean = mixed_evidence(index, offset)
    stock = _inherit_colours(index, set(), (_placement("3024", (2, 1, 2)),))
    blocked = AssemblyIndex.build((ground, anchor, *stock), allowed, expanded=True)
    collision = mixed_evidence(blocked, offset)
    unsupported = mixed_evidence(AssemblyIndex.build((ground,), allowed, expanded=True), offset)
    replaceable = (
        _placement("3024", (1, 1, 2)),
        _placement("3024", (2, 1, 2)),
    )
    candidate_index = AssemblyIndex.build((ground, anchor, *replaceable), allowed, expanded=True)
    source = np.empty((0, 3))
    proposals = tuple(joint_options(candidate_index, (1, 1, 3), True, source, source))
    joint = next(
        (
            p
            for p in proposals
            if len(p.removed) == 2
            and candidate_index.replace(set(p.removed), p.upright, 10, commit=False) is None
        ),
        None,
    )
    return {
        "passed": bool(
            clean.passed
            and collision.body_collisions
            and unsupported.unsupported_receivers
            and joint
        ),
        "verifiedMixedPair": asdict(clean),
        "rectangularCollision": asdict(collision),
        "missingAnchors": asdict(unsupported),
        "jointReplacement": {
            "removed": [pose_record(candidate_index.placements[i]) for i in sorted(joint.removed)],
            "added": [pose_record(part) for part in joint.upright],
        }
        if joint
        else None,
    }
