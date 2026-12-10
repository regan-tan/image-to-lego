"""The accepted-result path rejects tampered provenance and unreviewed colours."""

import hashlib
import json

import pytest

from scripts import export_m9a_fixture as export
from scripts.export_canonical_ldraw import provenance_hashes


def saved_result(part: str, colour: str) -> dict:
    base = {"partId": "3022", "position": [2, 2, 0], "rotation": 0, "colour": colour}
    added = {"partId": part, "position": [2, 2, 1], "rotation": 0, "colour": colour}
    return {
        "fixture": {"grid": [6, 6, 5], "protectedMicrocells": [[0, 0, 0]], "partCap": 8},
        "arms": {
            "treatment": {
                "finalPlacements": [base, added],
                "finalPartCount": 2,
                "independentFinalAudit": {"passed": True, "components": 1},
                "transactions": [{"independentAudit": "passed", "addedPlacements": [added]}],
            }
        },
    }


@pytest.mark.parametrize(("part", "colour"), [("4032", "black"), ("3941", "black")])
def test_accepted_path_rejects_unreviewed_colour(
    part: str, colour: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    content = json.dumps(saved_result(part, colour)).encode()
    monkeypatch.setitem(export.RESULTS, part, hashlib.sha256(content).hexdigest())
    with pytest.raises(ValueError, match="Unreviewed part colour"):
        export.adapt_fixture(content, part)


def test_accepted_path_rejects_invalid_provenance_and_audit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    saved = saved_result("4032", "yellow")
    content = json.dumps(saved).encode()
    with pytest.raises(ValueError, match="provenance"):
        export.adapt_fixture(content, "4032")
    saved["arms"]["treatment"]["independentFinalAudit"]["passed"] = False
    content = json.dumps(saved).encode()
    monkeypatch.setitem(export.RESULTS, "4032", hashlib.sha256(content).hexdigest())
    with pytest.raises(ValueError, match="final audit"):
        export.adapt_fixture(content, "4032")


def test_export_rejects_artifact_replaced_after_audit(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    content = json.dumps(saved_result("4032", "yellow")).encode()
    monkeypatch.setitem(export.RESULTS, "4032", hashlib.sha256(content).hexdigest())
    artifact, provenance = export.adapt_fixture(content, "4032")
    source = tmp_path / "result.json"
    source.write_bytes(content)
    record = tmp_path / "provenance.json"
    record.write_text(json.dumps(provenance), encoding="utf-8")
    provenance_hashes(artifact, record, source)
    artifact["placements"][1]["position"]["x"] = 3
    with pytest.raises(ValueError, match="does not match result"):
        provenance_hashes(artifact, record, source)
