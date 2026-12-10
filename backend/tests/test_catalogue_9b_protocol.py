"""Contract checks for the matched M9B stock and frozen pilot limits."""

import json
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from app.conversion import iterative_reconstruction as engine
from app.conversion import specialised_reconstruction as special
from app.conversion.experimental_assembly import Budgets
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.v83_palette import REFINEMENT_COLORS_BY_KEY, verified
from scripts import run_catalogue_milestone_6ap2_pilot as pilot
from scripts import run_catalogue_milestone_9b as runner


def test_stock_ablation_and_black_colour_policy() -> None:
    original = {"54200", "3039", "3298"}
    assert set(runner.STOCK["A"]) == original
    assert set(runner.STOCK["B"]) == original | {"93606"}
    assert set(runner.STOCK["C"]) == original | {"24299", "24307"}
    assert set(runner.STOCK["D"]) == original | {"93606", "24299", "24307"}
    black = REFINEMENT_COLORS_BY_KEY["black"]
    for stock in runner.STOCK.values():
        assert special.Admission(frozenset(stock)).part_ids == frozenset(stock)
        assert all(verified(PART_BY_ID[part], black) for part in stock)
        assert not {"4032", "3941"}.intersection(stock)
    assert not verified(PART_BY_ID["4032"], black)
    assert not verified(PART_BY_ID["3941"], black)


def test_b1_defaults_are_unmodified() -> None:
    experiment = engine.CandidateExperiment()
    assert asdict(experiment) == {
        "support_priority": False,
        "screening_poses": 2268,
        "reuse_geometry": False,
        "adaptive": False,
    }
    assert Budgets().seconds == 120
    assert special.DEFAULT_LIMITS.candidates_per_region == 96


def test_frozen_metric_aggregates_rays_not_view_means(monkeypatch: pytest.MonkeyPatch) -> None:
    def view(values: list[float]) -> SimpleNamespace:
        source = SimpleNamespace(
            depth=np.array([values], dtype=float), visible=np.ones((1, len(values)), bool)
        )
        rendered = SimpleNamespace(depth=np.zeros((1, len(values))), visible=source.visible)
        return SimpleNamespace(source=source, camera=rendered)

    monkeypatch.setattr(pilot.special, "placement_triangles", lambda _: np.zeros((1, 3, 3)))
    monkeypatch.setattr(pilot, "authentic_mesh", lambda _: np.zeros((1, 3, 3)))
    monkeypatch.setattr(pilot, "rasterize", lambda _mesh, camera: camera)
    groups = (
        {"region-0-front": view([1])},
        {"region-1-front": view([3, 3, 3])},
        {},
        {"whole-front": view([2, 2])},
    )
    result = pilot.evaluate((object(),), groups)
    for kind in ("nominal", "authored"):
        assert result[kind]["local"]["meanLossMm"] == pytest.approx(2.5)
        assert result[kind]["whole"]["meanLossMm"] == pytest.approx(2)


def test_existing_output_is_never_overwritten(tmp_path: Path) -> None:
    sentinel = tmp_path / "keep.txt"
    sentinel.write_text("unchanged", encoding="utf-8")
    with pytest.raises(FileExistsError):
        runner.run("duck", "A", tmp_path)
    assert sentinel.read_text(encoding="utf-8") == "unchanged"


@pytest.mark.parametrize("audit_fails", [False, True])
def test_incomplete_search_and_failed_audit_are_recorded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, audit_fails: bool
) -> None:
    freeze_path = tmp_path / "artifacts/catalog-expansion/milestone-6ac/pilot-freeze.json"
    freeze_path.parent.mkdir(parents=True)
    freeze_path.write_text(
        json.dumps(
            {
                "candidateColour": runner.FROZEN_COLOUR_POLICY,
                "cap": 2500,
                "regions": {"duck": [{"seed": [0, 0, 0], "missing": False}]},
            }
        )
    )
    (tmp_path / "fine-intersections.json").write_text("{}")
    monkeypatch.setattr(runner, "ROOT", tmp_path)
    monkeypatch.setattr(runner, "BASE", tmp_path)
    monkeypatch.setattr(runner, "inputs", lambda *_: ({}, (), None, None, ()))
    monkeypatch.setattr(engine, "enumerate_screening_poses", lambda *_: ())
    monkeypatch.setattr(runner, "peak_working_set_bytes", lambda: None)

    class FailedAudit:
        def audit(self, *_args: object) -> None:
            raise ValueError("audit failed")

    result = SimpleNamespace(
        state=FailedAudit() if audit_fails else None,
        stop="cooperative deadline",
        record=lambda: {"stop": "cooperative deadline"},
    )
    monkeypatch.setattr(engine, "reconstruct", lambda *_args, **_kwargs: result)
    output = tmp_path / "output"
    with pytest.raises(ValueError):
        runner.run("duck", "A", output)
    incomplete = json.loads((output / "incomplete.json").read_text())
    assert incomplete["result"]["stop"] == "cooperative deadline"
    assert incomplete["finalAudit"] == (
        "failed" if audit_fails else "not performed: no auditable state"
    )
    assert not (output / "result.json").exists()
