"""Deterministic structure, source protection and export regressions for V8.5."""

from dataclasses import replace

import numpy as np
import pytest

from app.conversion import core, v85_foundation
from app.conversion.geometry_first_v8 import ResourceExhausted, SourceGeometry
from app.conversion.v8_outputs import model_export
from app.conversion.v83_mechanics import AssemblyIndex, components, eligible_parts
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY
from app.conversion.v83_surface import apply_colour
from app.conversion.v84_parts import v84_supports
from app.conversion.v85_foundation import (
    FoundationUnavailable,
    build_foundation,
    completion,
    lift,
    validate_foundation,
)


def part(part_id: str, x: int = 0, y: int = 0, z: int = 0, angle: int = 0) -> core.BrickPlacement:
    return core.BrickPlacement(
        eligible_parts(expanded=True)[part_id], core.GridPosition(x, y, z), angle
    )


def test_disconnected_grounded_columns_share_a_foundation() -> None:
    pieces = (part("3005"), part("3024", z=3), part("3005", 7, 5), part("3024", 7, 5, 3))
    target = np.zeros((8, 6, 4), dtype=bool)
    target[0, 0] = target[7, 5] = True
    subject = AssemblyIndex.build(pieces, target, expanded=True)
    assert components(subject.links) == [{0, 1}, {2, 3}]
    foundation = build_foundation(subject, 32)
    final, mechanical, details = validate_foundation(subject, foundation, 32)
    assert mechanical.passed and mechanical.isolated == mechanical.unsupported == 0
    assert details["attachedOriginalComponents"] == 2
    assert details["attachedGroundPlacements"] == 2
    assert details["foundationComponents"] == 1
    assert final[:4] == tuple(lift(piece, 2) for piece in pieces)
    assert np.array_equal(mechanical.occupancy[:, :, 2:], target)
    assert np.array_equal(mechanical.occupancy[:, :, :2], foundation.permission)
    assert foundation.permission[:, :, 1].any() and not target[3, 2].any()
    assert np.any(foundation.permission[:, :, 1] & ~target[:, :, 0])
    assert completion(target, mechanical.occupancy[:, :, 2:], mechanical)["status"] == "completed"


def test_touching_tiles_require_staggered_bonds_and_build_deterministically() -> None:
    subject = AssemblyIndex.build(
        (part("3020"), part("3020", 4), part("3020", 4, 2)),
        np.ones((8, 4, 1), dtype=bool),
        expanded=True,
    )
    foundation = build_foundation(subject, 20)
    repeated = build_foundation(subject, 20)
    assert foundation.placements == repeated.placements
    assert foundation.contacts == repeated.contacts
    assert foundation.operations == repeated.operations
    assert np.array_equal(foundation.permission, repeated.permission)
    lower = [p for p in foundation.placements if p.position.z == 0]
    upper = [p for p in foundation.placements if p.position.z == 1]
    assert any(p.orientation_degrees == 0 for p in lower)
    assert any(p.orientation_degrees == 90 for p in lower)
    assert all(sum(v84_supports(p, q) for q in upper) == 2 for p in lower)
    assert not any(v84_supports(p, q) for p in upper for q in upper)
    validate_foundation(subject, foundation, 20)


def test_ground_placement_without_a_compatible_plane_receiver(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    subject = AssemblyIndex.build((part("3024"),), np.ones((1, 1, 1), bool), expanded=True)
    # Current eligible ground parts all have receivers. Model an unavailable interface explicitly.
    monkeypatch.setattr(v85_foundation, "_world_interfaces", lambda placement: ((), ()))
    with pytest.raises(FoundationUnavailable, match=r"ground placements \[0\]"):
        build_foundation(subject, 10)


def test_mixed_subject_survives_translation_and_ldraw_export() -> None:
    cap = apply_colour(part("11477", z=1), REFINEMENT_COLORS_BY_KEY["dark_tan"])
    pieces = (part("3024"), cap)
    target = np.ones((2, 1, 3), dtype=bool)
    subject = AssemblyIndex.build(pieces, target, expanded=True)
    foundation = build_foundation(subject, 4)
    final, mechanical, _ = validate_foundation(subject, foundation, 4)
    assert len(final) == 4 and mechanical.passed
    assert lift(final[1], -2) == cap
    geometry = SourceGeometry(
        np.empty((0, 3)), np.empty((0, 3)), np.empty((0, 3)), core.GridSize(2, 1, 3), True, {}
    )
    model, bom, ldraw = model_export(
        geometry,
        "a" * 64,
        final,
        mechanical,
        4,
        foundation.operations,
        "incomplete",
        refined=True,
        reconstruction=True,
    )
    assert model["partCount"] == bom["totalParts"] == 4
    assert model["placements"][1]["position"] == {"x": 0, "y": 0, "z": 3}
    assert model["placements"][1]["color"] == cap.color
    assert ldraw.splitlines()[3].split()[3] == "-24"
    assert ldraw.splitlines()[3].endswith("11477.dat")
    assert mechanical.occupancy.shape == (4, 2, 5)
    result = completion(target, mechanical.occupancy[:2, :1, 2:], mechanical)
    assert result["mechanicallyConnectedApproximation"]
    assert result["status"] == "incomplete" and result["missingTargetCells"]


def test_rejects_budget_and_exhaustion() -> None:
    subject = AssemblyIndex.build((part("3024"),), np.ones((1, 1, 1), bool), expanded=True)
    with pytest.raises(FoundationUnavailable, match="needs 2 parts but only 1"):
        build_foundation(subject, 2)
    with pytest.raises(ResourceExhausted, match="operation limit"):
        build_foundation(subject, 3, max_operations=1)
    candidate = build_foundation(subject, 3)
    with pytest.raises(ValueError, match="exceeds the part cap"):
        validate_foundation(subject, candidate, 2)


def test_rejects_protected_intrusion_collisions_and_unsupported_foundation() -> None:
    target = np.ones((4, 2, 1), bool)
    subject = AssemblyIndex.build((part("3024"),), target, expanded=True)
    candidate = build_foundation(subject, 10)
    # Foundation authorization is scoped beneath the original source plane.
    with pytest.raises(ValueError, match="out-of-grid"):
        validate_foundation(subject, replace(candidate, placements=(part("3024", z=2),)), 10)
    mask = candidate.permission.copy()
    mask[0, 0, 1] = False
    with pytest.raises(ValueError, match="protected-space intrusion"):
        validate_foundation(subject, replace(candidate, permission=mask), 10)
    with pytest.raises(ValueError, match="Collision"):
        validate_foundation(
            subject,
            replace(candidate, placements=(*candidate.placements, candidate.placements[0])),
            10,
        )
    mask = candidate.permission.copy()
    mask[:, :, 0] = False
    with pytest.raises(ValueError, match="unsupported or ungrounded"):
        validate_foundation(
            subject, replace(candidate, permission=mask, placements=candidate.placements[1:]), 10
        )
