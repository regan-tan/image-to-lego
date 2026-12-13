import hashlib
from dataclasses import asdict

import pytest

from app.conversion.experimental_assembly import Budgets
from app.conversion.iterative_reconstruction import CandidateExperiment
from app.conversion.specialised_reconstruction import DEFAULT_LIMITS
from scripts.replay_independent_baseline import replay


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.mark.parametrize(
    "changed",
    [
        "source",
        "canonical-poses.json",
        "masks.npz",
        "exceptions.json",
        "evidence.json",
        "source-frames.npz",
    ],
)
def test_replay_rejects_changed_pinned_artifacts(tmp_path, changed):
    source = tmp_path / "source.glb"
    source.write_bytes(b"frozen source")
    snapshot = tmp_path / "snapshot.json"
    snapshot.write_text('{"files": []}', encoding="utf-8")
    offsets = tmp_path / "offsets.json"
    offsets.write_text("{}", encoding="utf-8")
    folder = tmp_path / "model"
    folder.mkdir()
    files = {
        "canonical-poses.json",
        "stock.json",
        "masks.npz",
        "exceptions.json",
        "source-geometry.npz",
        "region-candidates.npz",
        "source-frames.npz",
        "evidence.json",
        "result.json",
    }
    for name in files:
        (folder / name).write_bytes(b"frozen")
    seal = {
        "budgets": asdict(Budgets()),
        "candidateLimits": asdict(DEFAULT_LIMITS),
        "candidateExperiment": asdict(CandidateExperiment()),
        "candidateColour": "black",
        "partCap": 2500,
        "protocols": {},
        "geometrySnapshot": {"path": str(snapshot), "sha256": digest(snapshot)},
        "offsets": {"path": str(offsets), "sha256": digest(offsets)},
        "models": {
            "model": {
                "source": str(source),
                "sourceSha256": digest(source),
                "folder": str(folder),
                "files": {n: digest(folder / n) for n in files},
            }
        },
    }
    target = source if changed == "source" else folder / changed
    target.write_bytes(b"modified")
    with pytest.raises(ValueError, match="hash mismatch"):
        replay(seal, "model")


def test_replay_rejects_changed_work_limit():
    with pytest.raises(ValueError, match="experimental contract"):
        replay(
            {
                "budgets": {},
                "candidateLimits": {},
                "candidateExperiment": {},
                "candidateColour": "black",
                "partCap": 2500,
            },
            "model",
        )
