import hashlib
from dataclasses import asdict
from types import SimpleNamespace

import pytest

from app.conversion import iterative_reconstruction as engine
from app.conversion import specialised_reconstruction as special
from app.conversion.experimental_assembly import Budgets
from scripts import run_independent_treatment as runner


def test_baseline_arm_does_not_invoke_reconstruction(tmp_path, monkeypatch):
    seal = tmp_path / "seal.json"
    seal.write_text("{}", encoding="utf-8")
    manifest = {
        "arms": {key: list(value) for key, value in runner.ARMS.items()},
        "budgets": asdict(Budgets()),
        "limits": asdict(special.DEFAULT_LIMITS),
        "candidateExperiment": asdict(engine.CandidateExperiment()),
        "candidateColour": "black",
        "partCap": 2500,
        "surfaceArm": "D",
        "supportAware": False,
        "selection": "original nominal",
        "seal": str(seal),
        "sealSha256": hashlib.sha256(seal.read_bytes()).hexdigest(),
    }
    part = SimpleNamespace(brick_type=SimpleNamespace(part_id="3024"))
    state = SimpleNamespace(placements={0: part})
    monkeypatch.setattr(runner, "load_baseline", lambda *_: ({}, state, (), ()))
    monkeypatch.setattr(runner, "evaluate", lambda *_: {"whole": "fixed"})

    def fail(*_args, **_kwargs):
        raise AssertionError("baseline arm invoked reconstruction")

    monkeypatch.setattr(runner.engine, "reconstruct", fail)
    result = runner.run(manifest, "model", "A", tmp_path)
    assert result["status"] == "complete"
    assert result["inventory"] == {"3024": 1}
    manifest["sealSha256"] = "invalid"
    with pytest.raises(ValueError, match="seal hash"):
        runner.run(manifest, "model", "A", tmp_path)


@pytest.mark.parametrize("arm", ["B", "C", "D"])
def test_treatment_dispatch_preserves_baseline_and_records_incomplete(tmp_path, monkeypatch, arm):
    seal = tmp_path / "seal.json"
    seal.write_text("{}", encoding="utf-8")
    manifest = {
        "arms": {key: list(value) for key, value in runner.ARMS.items()},
        "budgets": asdict(Budgets()),
        "limits": asdict(special.DEFAULT_LIMITS),
        "candidateExperiment": asdict(engine.CandidateExperiment()),
        "candidateColour": "black",
        "partCap": 2500,
        "surfaceArm": "D",
        "supportAware": False,
        "selection": "original nominal",
        "seal": str(seal),
        "sealSha256": hashlib.sha256(seal.read_bytes()).hexdigest(),
    }
    part = SimpleNamespace(brick_type=SimpleNamespace(part_id="3024"))
    state = SimpleNamespace(placements={0: part}, allowed=object(), historical=object())
    regions, groups = (((0, 0, 2), True),), ({}, {}, {}, {})
    monkeypatch.setattr(runner, "load_baseline", lambda *_: ({}, state, regions, groups))
    monkeypatch.setattr(runner.engine, "enumerate_screening_poses", lambda *_: ())
    calls = []

    def interrupted(*args, **kwargs):
        calls.append((args, kwargs))
        return SimpleNamespace(state=None, candidates=[], record=lambda: {"stop": "deadline"})

    monkeypatch.setattr(runner.engine, "reconstruct", interrupted)
    result = runner.run(manifest, "model", arm, tmp_path)
    args, kwargs = calls[0]
    assert args[:5] == ((part,), state.allowed, regions, groups[:3], 2500)
    assert kwargs["historical"] is state.historical
    assert kwargs["admission"].part_ids == frozenset(runner.ARMS[arm])
    assert kwargs["colour"] == "black"
    assert kwargs["scheduling_mode"] == ("surface" if arm == "D" else None)
    assert "support_aware" not in kwargs
    assert result["status"] == "incomplete" and result["result"]["stop"] == "deadline"


def test_audit_failure_retains_search_record(tmp_path, monkeypatch):
    seal = tmp_path / "seal.json"
    seal.write_text("{}", encoding="utf-8")
    manifest = {
        "arms": {key: list(value) for key, value in runner.ARMS.items()},
        "budgets": asdict(Budgets()),
        "limits": asdict(special.DEFAULT_LIMITS),
        "candidateExperiment": asdict(engine.CandidateExperiment()),
        "candidateColour": "black",
        "partCap": 2500,
        "surfaceArm": "D",
        "supportAware": False,
        "selection": "original nominal",
        "seal": str(seal),
        "sealSha256": hashlib.sha256(seal.read_bytes()).hexdigest(),
    }
    part = SimpleNamespace(brick_type=SimpleNamespace(part_id="3024"))
    state = SimpleNamespace(placements={0: part}, allowed=object(), historical=object())
    monkeypatch.setattr(runner, "load_baseline", lambda *_: ({}, state, (), ({}, {}, {}, {})))
    monkeypatch.setattr(runner.engine, "enumerate_screening_poses", lambda *_: ())

    def fail(*_args):
        raise ValueError("audit injection")

    failed = SimpleNamespace(audit=fail)
    monkeypatch.setattr(
        runner.engine,
        "reconstruct",
        lambda *_a, **_k: SimpleNamespace(
            state=failed, candidates=[], record=lambda: {"stop": "limit"}
        ),
    )
    result = runner.run(manifest, "model", "B", tmp_path)
    assert result["status"] == "incomplete" and result["audit"] == "failed"
    assert result["result"]["stop"] == "limit" and "audit injection" in result["error"]
