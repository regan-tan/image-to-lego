import json

import numpy as np
import pytest

from app.conversion import experimental_assembly as ea
from scripts import run_catalogue_milestone_6a3a_a3 as a3
from scripts.run_catalogue_milestone_5a import stock


def row(region=0, part="54200", x=0, z=1, rotation=0):
    return {
        "region": region,
        "partId": part,
        "position": [x, 0, z],
        "rotation": rotation,
        "colour": "black",
    }


def test_schedule_deduplicates_across_regions_and_is_deterministic():
    rows = [row(0), row(2), row(0, "3039"), row(1, "3298"), row(0, x=1, rotation=90)]
    ordered = a3.schedule(rows)
    assert ordered == a3.schedule(list(reversed(rows)))
    assert len(ordered) == 4
    assert next(r for r in ordered if r["partId"] == "54200" and r["position"][0] == 0)[
        "regions"
    ] == [0, 2]
    assert {r["partId"] for r in ordered[:3]} == {"54200", "3039", "3298"}
    with pytest.raises(ValueError, match="duplicate region"):
        a3.schedule([row(), row()])


def test_saved_pose_rejects_invalid_colour_rotation_and_position():
    for changed in ({"colour": "red"}, {"rotation": 45}, {"position": [0, 1, True]}):
        with pytest.raises(ValueError, match="invalid saved pose"):
            a3.placement(row() | changed)


def test_checkpoint_round_trip_and_identity_mismatch(tmp_path):
    path = tmp_path / "checkpoint.json"
    poses = a3.schedule([row()])
    config = {"hashes": {"input": "abc"}}
    checkpoint = a3.load_checkpoint(path, config, poses)
    checkpoint["results"]["0"] = {"status": "completed", "trials": []}
    a3.save(path, checkpoint)
    assert a3.load_checkpoint(path, config, poses) == checkpoint
    with pytest.raises(ValueError, match="mismatch"):
        a3.load_checkpoint(path, {"hashes": {"input": "changed"}}, poses)
    with pytest.raises(ValueError, match="mismatch"):
        a3.load_checkpoint(path, config, a3.schedule([row(x=1)]))
    assert json.loads(path.read_text())["results"]["0"]["status"] == "completed"


def test_saved_pose_permission_mismatch_is_rejected():
    parts = (stock("3024"),)
    state = ea.Assembly.build(parts, np.ones((5, 5, 6), bool), frozenset(), 10, ea.Work())
    bad = row(x=1) | {"overlappingOwners": [0]}
    with pytest.raises(ValueError, match="overlap mismatch"):
        a3.verify_saved([bad], state, ea.Work())
    bad["position"] = [9, 0, 1]
    with pytest.raises(ValueError, match="primary pose mismatch"):
        a3.verify_saved([bad], state, ea.Work())


def test_failed_trial_does_not_change_baseline_and_budget_interrupt_preserves_progress(monkeypatch):
    parts = (stock("3024"), stock("3024", z=1))
    state = ea.Assembly.build(parts, np.ones((5, 5, 6), bool), frozenset(), 10, ea.Work())
    before = tuple(state.placements.values())
    saved = []
    p = a3.placement(row(z=1))

    def fail(*args, **kwargs):
        raise ea.WorkLimit("test budget")

    monkeypatch.setattr(a3.engine, "repack", fail)
    with pytest.raises(ea.WorkLimit, match="test budget"):
        a3.evaluate_pose(
            state, p, (), 10, ea.Work(), 0, {}, lambda value: saved.append(value.copy())
        )
    assert saved and saved[-1]["status"] == "incomplete"
    assert tuple(state.placements.values()) == before
    assert state.version == 0


def test_eligible_trial_audit_and_failure_isolation(monkeypatch):
    from scripts.run_catalogue_milestone_5a import evidence, fixture

    index, target, _ = fixture("3039")
    parts = tuple(index.placements.values())
    state = ea.Assembly.build(parts, index.allowed, frozenset(), 12, ea.Work())
    work = ea.Work()
    frames, _, _ = a3.engine.refresh(state, evidence(index, target), work)
    baseline = tuple(state.placements.values())
    limits = {"trials": 0, "audits": 0, "representativeAudits": 0, "authored": 0, "groups": ()}
    monkeypatch.setattr(a3.engine, "patch_gain", lambda *args: (0.0, 0, [0.0]))
    result = a3.evaluate_pose(
        state, a3.placement(row(part="3039", z=1)), frames, 12, work, 0, limits, lambda _: None
    )
    eligible = [trial for trial in result["trials"] if trial.get("incremental") == "passed"]
    assert result["status"] == "completed"
    assert eligible and eligible[0]["audit"]["status"] == "passed"
    assert not eligible[0]["score"]["selectionPass"]
    assert tuple(state.placements.values()) == baseline
    assert state.version == 0


def test_audit_failure_is_recorded_without_claiming_verification(monkeypatch):
    from scripts.run_catalogue_milestone_5a import evidence, fixture

    index, target, _ = fixture("3039")
    parts = tuple(index.placements.values())
    state = ea.Assembly.build(parts, index.allowed, frozenset(), 12, ea.Work())
    work = ea.Work()
    frames, _, _ = a3.engine.refresh(state, evidence(index, target), work)
    limits = {"trials": 0, "audits": 0, "representativeAudits": 0, "authored": 0, "groups": ()}
    monkeypatch.setattr(a3.engine, "patch_gain", lambda *args: (0.0, 0, [0.0]))

    def reject(*args):
        raise ValueError("independent failure")

    monkeypatch.setattr(ea.Assembly, "audit", reject)
    result = a3.evaluate_pose(
        state, a3.placement(row(part="3039", z=1)), frames, 12, work, 0, limits, lambda _: None
    )
    eligible = [trial for trial in result["trials"] if trial.get("incremental") == "passed"]
    assert eligible[0]["audit"] == {"status": "rejected", "reason": "independent failure"}
    assert tuple(state.placements.values()) == parts
