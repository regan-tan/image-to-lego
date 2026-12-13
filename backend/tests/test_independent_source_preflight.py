import hashlib

import pytest

from scripts.preflight_independent_sources import inspect_sources


def test_duplicate_hash_or_id_is_rejected():
    row = {"id": "one", "sha256": "same"}
    with pytest.raises(ValueError, match="Duplicate"):
        inspect_sources({"models": [row, {"id": "two", "sha256": "same"}]})
    with pytest.raises(ValueError, match="Duplicate"):
        inspect_sources({"models": [row, {"id": "one", "sha256": "different"}]})


def test_bad_hash_and_missing_file_remain_blocked(tmp_path):
    source = tmp_path / "source.glb"
    source.write_bytes(b"not a mesh")
    rows = [
        {"id": "bad-hash", "path": str(source), "sha256": "wrong", "upAxis": "y"},
        {
            "id": "missing",
            "path": str(tmp_path / "missing.glb"),
            "sha256": hashlib.sha256(b"missing").hexdigest(),
            "upAxis": "y",
        },
    ]
    result = inspect_sources({"models": rows})
    assert [row["status"] for row in result] == ["blocked", "blocked"]
    assert "SHA-256 mismatch" in result[0]["reason"]
    assert "FileNotFoundError" in result[1]["reason"]
