from scripts.run_catalogue_12a2 import pair_is_comparable


def test_comparability_rejects_incomplete_audits_and_over_cap():
    good = {"termination": "complete", "audit": "passed", "qualificationCapPassed": True}
    assert pair_is_comparable(good, good)
    assert not pair_is_comparable(good, {**good, "termination": "uncovered target cells"})
    assert not pair_is_comparable(good, {**good, "audit": "failed"})
    assert not pair_is_comparable(good, {**good, "qualificationCapPassed": False})
    assert not pair_is_comparable(good, {})
