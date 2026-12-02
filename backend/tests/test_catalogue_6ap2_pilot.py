"""Focused checks for the frozen pilot's evidence handling."""

import hashlib

import numpy as np
import pytest

from scripts import run_catalogue_milestone_6ap2_pilot as pilot
from scripts.run_catalogue_milestone_6ap2_baseline import verified_hash


def test_frozen_input_hash_mismatch_is_rejected(tmp_path):
    path = tmp_path / "frame.bin"
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="hash mismatch"):
        verified_hash(path, hashlib.sha256(b"original").hexdigest())


def test_authored_evaluation_requires_authentic_geometry(monkeypatch):
    def missing(_parts):
        raise ValueError("Missing authentic inspection geometry")

    monkeypatch.setattr(pilot, "authentic_mesh", missing)
    monkeypatch.setattr(pilot.special, "placement_triangles", lambda _: np.zeros((1, 3, 3)))
    with pytest.raises(ValueError, match="Missing authentic"):
        pilot.evaluate((object(),), ())


def test_runner_shares_settings_and_preserves_a0(monkeypatch, tmp_path):
    from types import SimpleNamespace

    part = SimpleNamespace(brick_type=SimpleNamespace(part_id="3001"))
    parts = (part,)
    protection = object()
    allowed = np.ones((1, 1, 1), bool)
    groups = ({}, {}, {}, {})
    calls = []
    audits = []

    class State:
        def audit(self, cap, work):
            audits.append(cap)

    class Result:
        placements = parts
        state = State()
        candidates = [{"region": 0, "partId": "54200", "failure": "bounds"}]

        def record(self):
            return {"candidates": self.candidates}

    def reconstruct(*args, **kwargs):
        calls.append((args, kwargs))
        return Result()

    monkeypatch.setattr(pilot, "inputs", lambda *_: ({}, parts, allowed, protection, groups))
    monkeypatch.setattr(pilot.engine, "reconstruct", reconstruct)
    monkeypatch.setattr(pilot, "evaluate", lambda *_: {"authored": "evaluated"})
    freeze = {
        "regions": {"duck": [{"seed": [0, 0, 0], "missing": False}]},
        "cap": 2500,
        "candidateColour": pilot.FROZEN_COLOUR_POLICY,
    }
    result = pilot.run_model("duck", freeze, {}, tmp_path)
    assert calls[0][0] == calls[1][0]
    assert calls[0][1]["historical"] is calls[1][1]["historical"] is protection
    assert calls[0][1]["colour"] == calls[1][1]["colour"] == "black"
    assert not calls[0][1]["admission"].part_ids
    assert calls[1][1]["admission"].part_ids == frozenset(("54200", "3039", "3298"))
    assert audits == [2500, 2500]
    assert result["arms"]["A1"]["regionsAndParts"] == {"0:54200": 1}
    assert (tmp_path / "A1-search.json").is_file()


def test_runner_rejects_changed_a0(monkeypatch, tmp_path):
    from types import SimpleNamespace

    part = SimpleNamespace(brick_type=SimpleNamespace(part_id="3001"))
    monkeypatch.setattr(pilot, "inputs", lambda *_: ({}, (part,), None, None, ({}, {}, {}, {})))
    monkeypatch.setattr(pilot.engine, "reconstruct", lambda *a, **k: SimpleNamespace(placements=()))
    freeze = {"regions": {"duck": []}, "cap": 2500, "candidateColour": pilot.FROZEN_COLOUR_POLICY}
    with pytest.raises(ValueError, match="A0 placement mismatch"):
        pilot.run_model("duck", freeze, {}, tmp_path)


def test_model_failure_does_not_block_other_model(monkeypatch, tmp_path):
    import json
    import sys

    base = tmp_path / "artifacts/catalog-expansion/milestone-6ap2"
    base.mkdir(parents=True)
    (base / "fine-intersections.json").write_text("{}")
    freeze = tmp_path / "artifacts/catalog-expansion/milestone-6ac/pilot-freeze.json"
    freeze.parent.mkdir(parents=True)
    freeze.write_text("{}")
    monkeypatch.setattr(pilot, "ROOT", tmp_path)
    monkeypatch.setattr(pilot, "BASE", base)
    monkeypatch.setattr(pilot, "EXPECTED", {"duck": (), "mansion": ()})

    def run(name, *_args):
        if name == "duck":
            raise ValueError("failure")
        return {"completed": True}

    monkeypatch.setattr(pilot, "run_model", run)
    output = tmp_path / "output"
    monkeypatch.setattr(sys, "argv", ["pilot", "--output", str(output)])
    pilot.main()
    assert "failure" in json.loads((output / "duck.json").read_text())["error"]
    assert json.loads((output / "mansion.json").read_text())["completed"]


def test_registry_rejects_incorrect_missing_and_surplus():
    from copy import deepcopy

    from app.conversion.experimental_assembly import Assembly, HistoricalProtection, Work
    from scripts.run_catalogue_milestone_6ap2_baseline import registry_from_diagnostic
    from tests.test_catalogue_6ap2_baseline import synthetic

    parts, cavity, rows = synthetic()
    wrong = deepcopy(rows)
    wrong[0]["colour"] = "white"
    with pytest.raises(ValueError, match="owner mapping"):
        registry_from_diagnostic(wrong, parts, 2, cavity)
    with pytest.raises(ValueError, match="duplicate"):
        registry_from_diagnostic(rows + [deepcopy(rows[0])], parts, 2, cavity)
    surplus = deepcopy(rows[0])
    surplus["microcell"] = [0, 0, 10]
    with pytest.raises(ValueError, match="outside validator"):
        registry_from_diagnostic(rows + [surplus], parts, 2, cavity)
    registry, _ = registry_from_diagnostic(rows[1:], parts, 2, cavity)
    protection = HistoricalProtection.create(cavity, parts, registry)
    with pytest.raises(ValueError, match="cavity stud"):
        Assembly.build(
            parts, np.ones((1, 1, 4), bool), frozenset(), 10, Work(), historical=protection
        )


def test_frozen_manifest_pin_rejects_changes(tmp_path):
    path = tmp_path / "manifest.json"
    path.write_text('{"changed": true}')
    with pytest.raises(ValueError, match="hash mismatch"):
        verified_hash(path, pilot.MANIFEST_SHA256["duck"])


def test_unknown_colour_policy_rejected(tmp_path):
    with pytest.raises(ValueError, match="unknown frozen candidate colour policy"):
        pilot.run_model("duck", {"candidateColour": "arbitrary"}, {}, tmp_path)


def test_frozen_description_is_not_a_colour_but_black_is_verified():
    from app.conversion import experimental_assembly as assembly
    from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY, verified
    from scripts.run_catalogue_milestone_5a import stock

    invalid = stock("54200")
    from dataclasses import replace

    invalid = replace(invalid, color=pilot.FROZEN_COLOUR_POLICY)
    shape = assembly.geometry(invalid)
    with pytest.raises(assembly.ColourPermissionError) as failure:
        assembly.permissions(invalid, shape, np.ones((4, 4, 4), bool), frozenset(), assembly.Work())
    assert failure.value.placement == invalid
    black = replace(invalid, color="black")
    assert REFINEMENT_COLORS_BY_KEY["black"].color_id == "ldraw:0"
    assert verified(black.brick_type, REFINEMENT_COLORS_BY_KEY["black"])
    assembly.permissions(black, shape, np.ones((4, 4, 4), bool), frozenset(), assembly.Work())
