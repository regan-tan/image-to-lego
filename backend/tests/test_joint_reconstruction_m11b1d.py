"""Small-assembly B1 adapter contract."""

import pytest

from app.conversion import experimental_assembly as mech
from app.conversion import iterative_reconstruction as engine
from app.conversion import specialised_reconstruction as special
from scripts.run_catalogue_milestone_5a import stock
from scripts.run_joint_reconstruction_m11b1d import CAP, DOMAIN, IDS, audit_final, evaluate, region


def test_region_and_existing_b1_configuration() -> None:
    assert region() == (((2, 1, 2), True),)
    assert all(
        0 <= coordinate < size for coordinate, size in zip(region()[0][0], DOMAIN, strict=True)
    )
    assert frozenset(("54200", "3039", "3298", "93606", "24299", "24307")) == IDS
    assert special.Admission(IDS).part_ids == IDS
    experiment = engine.CandidateExperiment()
    assert (
        not experiment.support_priority
        and not experiment.adaptive
        and not experiment.reuse_geometry
    )


def test_preserves_foundation_and_cap() -> None:
    foundation = stock("3020")
    baseline = (foundation, stock("3021", x=1, z=1))
    assert audit_final(baseline, baseline).placements[0] == foundation
    with pytest.raises(ValueError, match="foundation or part cap"):
        audit_final(baseline, (stock("3022"),))
    with pytest.raises(ValueError, match="foundation or part cap"):
        audit_final(baseline, baseline + (stock("3024", z=1),) * CAP)


def test_evaluation_limit_has_explicit_failure() -> None:
    with pytest.raises(mech.WorkLimit, match="evaluation parts or frame limit"):
        evaluate((stock("3024"),) * (CAP + 1), {})
