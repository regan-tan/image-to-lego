"""Analytic calibration, evaluated before the bust replay."""

from dataclasses import replace
from typing import Any

import numpy as np
import trimesh

from app.conversion.v88_pose import MM_PER_LDU
from app.conversion.v88_regional import _offset_body, _offset_options
from app.conversion.v89_fixtures import local_fixtures
from app.conversion.v811_visibility import EPSILON_MM, TOLERANCES_MM, Limits, Visibility, permission


def calibration() -> dict[str, Any]:
    slab = trimesh.creation.box(extents=(60, 60, 20))
    slab.apply_translation((0, 0, -10))
    vertices, faces = np.asarray(slab.vertices), np.asarray(slab.faces)
    normals = np.asarray(slab.face_normals)
    roof = normals[:, 2] > 0.9
    open_sides = abs(normals[:, 0]) < 0.9
    rotation = np.array(((1, 0, -1), (0, np.sqrt(2), 0), (1, 0, 1))) / np.sqrt(2)
    sloped = vertices @ rotation.T
    curve = trimesh.creation.icosphere(subdivisions=3, radius=20)
    base = np.array(((-4.0, -4.0, -3.2), (4.0, 4.0, 0.4)))
    narrow = base.copy()
    narrow[0, :2], narrow[1, :2] = (-1, -1), (1, 1)
    long = base.copy()
    long[1, 2] = 4
    inconsistent = faces.copy()
    inconsistent[np.flatnonzero(roof)[0]] = inconsistent[np.flatnonzero(roof)[0], ::-1]
    repeated = np.vstack((faces, faces[roof][:1]))
    near_sheet = np.vstack((vertices, vertices + (0, 0, 1.5)))
    close_faces = np.vstack((faces, faces[roof] + len(vertices)))
    occluding_vertices = np.vstack((vertices, vertices + (0, 0, 35)))
    aperture = trimesh.creation.annulus(r_min=3, r_max=25, height=10, sections=32)
    aperture_vertices = np.asarray(aperture.vertices) - (0, 0, 5)
    sloped_box = np.array(((0.0, -1.0, -1.0), (1.0, 1.0, 0.0)))
    sharp_box = base + (29, 0, 0)
    cap = np.asarray(_offset_body(_offset_options((2, 1, 3))[0].offset[-1])) * MM_PER_LDU
    cap -= (*(cap[:, :2].mean(axis=0) - (4, 0)), cap[1, 2] - 0.4)
    cases = [
        ("flat over coarse boundary", vertices, faces, base, False, 0, 0.4, 25.6, True),
        ("sloped plane", sloped, faces, sloped_box, False, 0, 0.0, 0.0, True),
        (
            "sloped crossing",
            sloped,
            faces,
            sloped_box + (0, 0, 0.4),
            False,
            0,
            0.4 / np.sqrt(2),
            0.16,
            True,
        ),
        ("watertight small clip", vertices, faces, narrow, False, 0, 0.4, 1.6, True),
        (
            "open but locally observed",
            vertices,
            faces[open_sides],
            narrow,
            False,
            0,
            0.4,
            1.6,
            True,
        ),
        ("thin sheet", vertices, faces[roof], narrow, False, 0, None, None, False),
        (
            "intentional aperture improves score",
            aperture_vertices,
            np.asarray(aperture.faces),
            base,
            True,
            0,
            None,
            None,
            False,
        ),
        (
            "unlabelled aperture",
            aperture_vertices,
            np.asarray(aperture.faces),
            base,
            False,
            0,
            None,
            None,
            False,
        ),
        ("protected cavity", vertices, faces, narrow, True, 0, None, None, False),
        ("closely spaced sheets", near_sheet, close_faces, narrow, False, 0, None, None, False),
        (
            "occluded by an upper sheet",
            occluding_vertices,
            close_faces,
            narrow,
            False,
            0,
            None,
            None,
            False,
        ),
        ("flipped winding", vertices, inconsistent, narrow, False, 0, None, None, False),
        ("non-manifold edge", vertices, repeated, narrow, False, 0, None, None, False),
        ("sharp convex edge", vertices, faces, sharp_box, False, 0, None, None, False),
        (
            "sharp concave rim",
            aperture_vertices,
            np.asarray(aperture.faces),
            narrow + (3, 0, 0),
            False,
            0,
            None,
            None,
            False,
        ),
        (
            "smooth curved patch",
            np.asarray(curve.vertices),
            np.asarray(curve.faces),
            narrow + (0, 0, 20),
            False,
            0,
            None,
            None,
            False,
        ),
        ("excessive outward protrusion", vertices, faces, long, False, 0, 4.0, 256.0, False),
        ("adds excess rays", vertices, faces, narrow, False, 1, 0.4, 1.6, False),
        (
            "ambiguous hypothesis improves score",
            vertices,
            faces[roof],
            narrow,
            False,
            None,
            None,
            None,
            False,
        ),
        (
            "half-stud cap nominal body on exact jumper fixture",
            vertices,
            faces,
            cap,
            False,
            0,
            0.4,
            25.6,
            True,
        ),
        (
            "1.2 mm diagnostic crossing",
            vertices,
            faces,
            narrow + (0, 0, 0.8),
            False,
            0,
            1.2,
            4.8,
            True,
        ),
        (
            "2.6 mm diagnostic crossing",
            vertices,
            faces,
            narrow + (0, 0, 2.2),
            False,
            0,
            2.6,
            10.4,
            True,
        ),
    ]
    rows = []
    for name, points, triangles, box, protected, excess, depth, volume, intended in cases:
        evidence = Visibility(points, triangles)
        neighborhood = evidence.neighborhood(box)
        patch = neighborhood.planar_patch(box)
        results = {}
        for tolerance in TOLERANCES_MM:
            limits = replace(Limits(), deviation_mm=tolerance)
            reason, measured_depth, measured_volume = permission(
                patch, box, protected=protected, excess_rays=excess, limits=limits
            )
            expected = bool(intended and depth is not None and depth <= tolerance + EPSILON_MM)
            results[str(tolerance)] = {
                "expectedPass": expected,
                "passed": reason == "bounded planar approximation",
                "reason": reason,
                "maxDeviationMm": measured_depth,
                "exteriorVolumeMm3": measured_volume,
            }
        rows.append(
            {
                "fixture": name,
                "analyticMaxOutwardMm": depth,
                "analyticExteriorVolumeMm3": volume,
                "boundedPatch": patch is not None,
                "observationsAtCenter": [
                    hit.state for hit in neighborhood.observe(box.mean(axis=0))
                ],
                "results": results,
            }
        )
    diagnostics = {}
    for tolerance in TOLERANCES_MM:
        observed = [row["results"][str(tolerance)] for row in rows]
        false = [i for i, row in enumerate(observed) if row["passed"] and not row["expectedPass"]]
        rejected = sum(row["expectedPass"] and not row["passed"] for row in observed)
        errors = [
            abs(value["exteriorVolumeMm3"] - row["analyticExteriorVolumeMm3"])
            for row, value in zip(rows, observed, strict=True)
            if value["exteriorVolumeMm3"] is not None
            and row["analyticExteriorVolumeMm3"] is not None
        ]
        diagnostics[str(tolerance)] = {
            "falsePermissions": len(false),
            "falsePermissionRate": len(false) / sum(not row["expectedPass"] for row in observed),
            "incorrectRejections": rejected,
            "incorrectRejectionRate": rejected / sum(row["expectedPass"] for row in observed),
            "uncertainClassificationRate": sum(not row["boundedPatch"] for row in rows) / len(rows),
            "boundaryCoverage": sum(row["boundedPatch"] for row in rows) / len(rows),
            "maxFalseAuthorizedDeviationMm": max(
                (observed[i]["maxDeviationMm"] or 0 for i in false), default=0
            ),
            "knownUnauthorizedVolumeMm3": sum(observed[i]["exteriorVolumeMm3"] or 0 for i in false),
            "maxAnalyticVolumeErrorMm3": max(errors, default=None),
            "preservedKnownOpenings": not observed[6]["passed"] and not observed[7]["passed"],
        }
    chosen = diagnostics[str(Limits().deviation_mm)]
    mixed = local_fixtures()
    return {
        "fixtures": rows,
        "tolerances": diagnostics,
        "mechanicalControl": mixed,
        "validated": (
            chosen["falsePermissions"] == 0
            and chosen["incorrectRejections"] == 0
            and chosen["preservedKnownOpenings"]
            and chosen["maxAnalyticVolumeErrorMm3"] < 1e-6
            and mixed["passed"]
        ),
    }
