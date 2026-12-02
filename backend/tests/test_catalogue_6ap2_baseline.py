import hashlib
import json
import sys
from copy import deepcopy
from itertools import product

import numpy as np
import pytest

from scripts import run_catalogue_milestone_6ap2_baseline as runner
from scripts.run_catalogue_milestone_5a import stock


def synthetic():
    parts = (stock("3024"), stock("3024", z=1))
    cavity = np.ones((1, 1, 1), dtype=bool)
    rows = [
        {
            "validatorMember": True,
            "owner": 1,
            "partId": "3024",
            "position": [0, 0, 1],
            "rotation": 0,
            "colour": "black",
            "studIndex": 0,
            "studCoordinate": [0.5, 0.5, 2.0],
            "microcell": [x, y, z],
        }
        for x, y, z in product(range(4), range(4), (8, 9))
    ]
    return parts, cavity, rows


def test_hash_verification(tmp_path):
    source = tmp_path / "source"
    source.write_bytes(b"frozen")
    assert runner.verified_hash(source, hashlib.sha256(b"frozen").hexdigest())
    with pytest.raises(ValueError, match="hash mismatch"):
        runner.verified_hash(source, "0" * 64)


def test_registry_identity_and_foundation_translation():
    parts, cavity, rows = synthetic()
    registry, counts = runner.registry_from_diagnostic(rows, parts, 2, cavity)
    assert len(registry) == 32 and counts == {"positive": 32}
    assert (1, 0, (0, 0, 8)) in registry
    assert runner.exact_stud_bounds(parts[1], 0) == ((16, 16, 64), (64, 64, 80))
    with pytest.raises(ValueError, match="foundation stud"):
        runner.registry_from_diagnostic(rows, parts, 1, cavity)


@pytest.mark.parametrize(
    "field,value,match",
    [
        ("owner", 0, "owner mapping"),
        ("position", [1, 0, 1], "owner mapping"),
        ("colour", "white", "owner mapping"),
        ("studIndex", 9, "unmatched stud"),
        ("studCoordinate", [1.5, 0.5, 2.0], "stud identity"),
        ("microcell", [0, 0, 7], "outside cavity"),
    ],
)
def test_mismatched_records_rejected(field, value, match):
    parts, cavity, rows = synthetic()
    rows[0][field] = value
    with pytest.raises(ValueError, match=match):
        runner.registry_from_diagnostic(rows, parts, 2, cavity)


def test_duplicate_and_surplus_rejected_and_missing_detected_by_full_validation():
    from app.conversion import experimental_assembly as a

    parts, cavity, rows = synthetic()
    with pytest.raises(ValueError, match="duplicate"):
        runner.registry_from_diagnostic(rows + [deepcopy(rows[0])], parts, 2, cavity)
    bad = deepcopy(rows[0])
    bad["microcell"] = [0, 0, 10]
    with pytest.raises(ValueError, match="outside validator"):
        runner.registry_from_diagnostic(rows + [bad], parts, 2, cavity)
    registry, _ = runner.registry_from_diagnostic(rows[1:], parts, 2, cavity)
    protection = a.HistoricalProtection.create(cavity, parts, registry)
    with pytest.raises(ValueError, match="cavity stud"):
        a.Assembly.build(
            parts, np.ones((1, 1, 4), bool), frozenset(), 10, a.Work(), historical=protection
        )


def test_model_failure_is_reported_without_raising():
    result = runner.audit_model("duck", {}, {})
    assert not result["qualified"]
    assert result["stage"] == "input verification"
    assert "KeyError" in result["error"]


def test_main_attempts_both_models_and_saves_each_result(tmp_path, monkeypatch):
    evidence = tmp_path / "artifacts" / "catalog-expansion"
    (evidence / "milestone-6ac").mkdir(parents=True)
    (evidence / "milestone-6ap2").mkdir()
    (evidence / "milestone-6ac" / "pilot-freeze.json").write_text("{}")
    (evidence / "milestone-6ap2" / "fine-intersections.json").write_text("{}")
    attempted = []

    def audit(name, freeze, diagnostics):
        attempted.append(name)
        return {"model": name, "qualified": False, "stage": "synthetic failure"}

    monkeypatch.setattr(runner, "ROOT", tmp_path)
    monkeypatch.setattr(runner, "audit_model", audit)
    output = tmp_path / "results"
    monkeypatch.setattr(sys, "argv", ["runner", "--output", str(output)])
    runner.main()
    assert attempted == ["duck", "mansion"]
    results = json.loads((output / "results.json").read_text())
    assert results["duck"]["stage"] == results["mansion"]["stage"] == "synthetic failure"
    assert (output / "duck.json").exists() and (output / "mansion.json").exists()
