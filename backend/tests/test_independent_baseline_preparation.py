import hashlib
import json
import sys
from dataclasses import replace

import numpy as np
import pytest

from app.conversion.v8_visuals import Frame
from scripts.prepare_independent_baseline import (
    CONSTRUCTION_CAP,
    QUALIFICATION_CAP,
    inherited_registry,
    main,
    prepare_model,
    residual_values,
    select_regions,
)


def test_source_hash_failure_is_retained(tmp_path):
    source = tmp_path / "source.glb"
    source.write_bytes(b"source")
    output = tmp_path / "result"
    output.mkdir()
    result = prepare_model({"id": "arbitrary", "path": str(source), "sha256": "wrong"}, output)
    assert result["status"] == "blocked"
    assert result["stage"] == "source"
    assert "SHA-256 mismatch" in result["reason"]
    assert (output / "result.json").is_file()
    assert not (output / "canonical-poses.json").exists()


def test_invalid_source_is_recorded_after_hash_check(tmp_path):
    source = tmp_path / "input.glb"
    source.write_bytes(b"not a GLB")
    output = tmp_path / "result"
    output.mkdir()
    result = prepare_model(
        {
            "id": "arbitrary",
            "path": str(source),
            "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        },
        output,
    )
    assert result["status"] == "blocked"
    assert result["stage"] == "source"


def test_empty_assembly_does_not_gain_cavity_exceptions():
    assert inherited_registry((), 0, np.ones((1, 1, 1), dtype=bool)) == frozenset()
    assert CONSTRUCTION_CAP > QUALIFICATION_CAP


def test_source_specific_inherited_memberships_match_independent_reference():
    from scripts.run_catalogue_milestone_6ap2_baseline import registry_from_diagnostic
    from tests.test_catalogue_6ap2_baseline import synthetic

    parts, cavity, rows = synthetic()
    expected, _ = registry_from_diagnostic(rows, parts, 2, cavity)
    assert inherited_registry(parts, 2, cavity) == expected
    assert inherited_registry(parts, 1, cavity) == frozenset()


def test_inherited_exception_is_bound_to_owner_and_original_pose():
    from app.conversion import experimental_assembly as assembly
    from tests.test_catalogue_6ap2_baseline import synthetic

    parts, cavity, _ = synthetic()
    registry = inherited_registry(parts, 2, cavity)
    protection = assembly.HistoricalProtection.create(cavity, parts, registry)
    allowed = np.ones((2, 2, 4), dtype=bool)
    part = parts[1]
    assembly.permissions(
        part,
        assembly.geometry(part),
        allowed,
        frozenset(),
        assembly.Work(),
        owner=1,
        historical=protection,
    )
    with pytest.raises(ValueError, match="protected cavity stud"):
        assembly.permissions(
            part,
            assembly.geometry(part),
            allowed,
            frozenset(),
            assembly.Work(),
            owner=0,
            historical=protection,
        )
    rotated = replace(part, orientation_degrees=90)
    with pytest.raises(ValueError, match="protected cavity stud"):
        assembly.permissions(
            rotated,
            assembly.geometry(rotated),
            allowed,
            frozenset(),
            assembly.Work(),
            owner=1,
            historical=protection,
        )
    from app.conversion.part_catalogue import PART_BY_ID

    for changed in (
        replace(part, color="white"),
        replace(part, brick_type=PART_BY_ID["3023"]),
    ):
        with pytest.raises(ValueError, match="protected cavity"):
            assembly.permissions(
                changed,
                assembly.geometry(changed),
                allowed,
                frozenset(),
                assembly.Work(),
                owner=1,
                historical=protection,
            )
    retired = protection.retire({1}, assembly.Work())
    with pytest.raises(ValueError, match="protected cavity stud"):
        assembly.permissions(
            part,
            assembly.geometry(part),
            allowed,
            frozenset(),
            assembly.Work(),
            owner=1,
            historical=retired,
        )


def test_depth_sign_and_visibility_classify_missing_and_excess():
    source = Frame(
        np.array([[5.0, 2.0, 4.0, -np.inf]]), np.array([[0, 0, 0, -1]]), np.zeros((3, 3))
    )
    assembly = Frame(
        np.array([[3.0, 5.0, -np.inf, 7.0]]), np.array([[0, 0, -1, 0]]), np.zeros((3, 3))
    )
    assert residual_values(source, assembly).tolist() == [[2.0, 0.0, 16.0, 0.0]]
    assert residual_values(assembly, source).tolist() == [[0.0, 3.0, 0.0, 16.0]]


def test_regions_are_deterministic_and_require_three_separated_candidates():
    scores = np.zeros((20, 20, 30, 2))
    scores[1, 1, 1, 0] = 5
    scores[10, 1, 1, 1] = 5
    scores[1, 10, 1, 0] = 5
    rows = select_regions(scores)
    assert [row["seed"] for row in rows] == [[1, 1, 1], [1, 10, 1], [10, 1, 1]]
    assert [row["missing"] for row in rows] == [True, True, False]
    assert select_regions(scores) == rows
    with pytest.raises(ValueError, match="only 1"):
        select_regions(scores[:9, :9, :])


def test_existing_output_is_never_overwritten(tmp_path, monkeypatch):
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"sources": []}), encoding="utf-8")
    output = tmp_path / "existing"
    output.mkdir()
    marker = output / "marker"
    marker.write_text("retained", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["prepare", str(manifest), str(output)])
    with pytest.raises(FileExistsError):
        main()
    assert marker.read_text(encoding="utf-8") == "retained"


def test_over_cap_construction_is_recorded_without_trimming(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from scripts import prepare_independent_baseline as runner
    from scripts.run_catalogue_milestone_5a import stock

    source_file = tmp_path / "source.glb"
    source_file.write_bytes(b"fixture")
    output = tmp_path / "out"
    output.mkdir()
    source = SimpleNamespace(metadata={}, vertices_mm=np.zeros((3, 3)), faces=np.array([[0, 1, 2]]))
    volume = SimpleNamespace(target=np.ones((1, 1, 1), dtype=bool))
    adaptive = SimpleNamespace(
        hollow=volume.target, shell=volume.target, reinforcement=volume.target
    )
    index = SimpleNamespace(placements=dict(enumerate([stock("3024")] * 2501)))
    foundation = SimpleNamespace(placements=(), permission=volume.target)
    called_caps = []
    monkeypatch.setattr(runner, "prepare_source", lambda *_a, **_k: source)
    monkeypatch.setattr(runner, "classify_volume", lambda *_: volume)
    monkeypatch.setattr(runner, "measure_features", lambda *_: None)
    monkeypatch.setattr(runner, "adaptive_shell", lambda *_: (adaptive, volume.target, None))
    monkeypatch.setattr(runner, "plan_shell", lambda *_: None)
    monkeypatch.setattr(runner, "grid_bounds", lambda *_: np.zeros((2, 3)))
    monkeypatch.setattr(runner, "SameScaleDemand", lambda *_: None)

    def construct(_demand, cap):
        called_caps.append(cap)
        return index, foundation, {"constructionStopReason": "fixture"}

    monkeypatch.setattr(runner, "locked_pack", construct)
    monkeypatch.setattr(runner, "lift", lambda part, _height: part)
    monkeypatch.setattr(runner, "adapt_legacy", lambda part, _colour: part)
    monkeypatch.setattr(runner, "_canonical", lambda parts, _legacy: {"partCount": len(parts)})
    result = runner.prepare_model(
        {
            "id": "sample",
            "path": str(source_file),
            "sha256": hashlib.sha256(source_file.read_bytes()).hexdigest(),
        },
        output,
    )
    assert called_caps == [10000]
    assert result["status"] == "blocked" and result["partCount"] == 2501
    assert result["stage"] == "qualification part cap"
    assert len(json.loads((output / "stock.json").read_text())["subject"]) == 2501
