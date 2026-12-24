"""Regression coverage for the explicitly enabled experimental candidate scope."""

import numpy as np
import pytest

from app.conversion import specialised_qualification as qualification
from app.conversion import specialised_reconstruction as selection
from app.conversion.experimental_assembly import geometry


def test_opt_in_appends_qualified_ids_and_reuses_reviewed_body_rasters() -> None:
    ids = frozenset(selection.CANDIDATE_IDS + qualification.M12C_PART_IDS)
    admission = selection.Admission(ids, m12c=True)
    limits = selection.Limits()
    baseline = tuple(
        selection.candidates_near(
            (3, 3, 3),
            False,
            selection.Admission(frozenset(selection.CANDIDATE_IDS)),
            "black",
            limits,
        )
    )
    extended = tuple(selection.candidates_near((3, 3, 3), False, admission, "black", limits))
    assert extended[: len(baseline)] == baseline
    new = extended[len(baseline) :]
    assert tuple(dict.fromkeys(p.brick_type.part_id for p in new)) == qualification.M12C_PART_IDS
    for identity in qualification.M12C_PART_IDS:
        pose = next(p for p in new if p.brick_type.part_id == identity)
        np.testing.assert_array_equal(selection.placement_triangles(pose), geometry(pose).triangles)


@pytest.mark.parametrize("identity", ("60474", "3941", "15573", "50950"))
def test_unqualified_identity_stays_excluded_even_with_opt_in(identity: str) -> None:
    with pytest.raises(ValueError, match="explicitly reviewed specialised parts"):
        selection.Admission(frozenset({identity}), m12c=True)
