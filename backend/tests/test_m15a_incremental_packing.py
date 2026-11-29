from __future__ import annotations

import pytest

from app.conversion import benchmark, core
from app.conversion.m15a_incremental_packing import (
    IncrementalPackingFailure,
    IncrementalPackingLimits,
    IncrementalPackingResult,
    convert_incrementally,
)

SMALL_GRID = core.GridSize(5, 5, 6)


def _convert(
    case_id: str, *, max_parts: int = 600, grid: core.GridSize = SMALL_GRID
) -> IncrementalPackingResult:
    case = next(item for item in benchmark.synthetic_cases() if item.case_id == case_id)
    return convert_incrementally(
        benchmark.glb_bytes(case.mesh),
        grid_size=grid,
        limits=IncrementalPackingLimits(max_parts=max_parts, max_operations=20_000),
        up_axis=case.up_axis,
    )


def test_incremental_rectangular_solid_is_deterministic_and_mechanically_valid() -> None:
    first = _convert("box")
    second = _convert("box")

    assert first.model.placements == second.model.placements
    assert first.model.part_count <= 600
    assert first.diagnostics.unsupported_placements == 0
    assert first.diagnostics.physical_collision_pairs == 0
    assert first.diagnostics.protected_empty_space_violations == 0


@pytest.mark.parametrize("case_id", ("sphere", "pyramid"))
def test_incremental_prototype_fails_explicitly_for_unbuildable_feature_fixtures(
    case_id: str,
) -> None:
    with pytest.raises(IncrementalPackingFailure, match="direct-support column"):
        _convert(case_id)


def test_incremental_prototype_preserves_a_small_opening_fixture() -> None:
    result = _convert("ring")

    assert result.model.part_count > 0
    assert result.diagnostics.candidate_placements_generated >= result.model.part_count
    assert result.diagnostics.peak_candidate_set_size == 1
    assert result.diagnostics.protected_empty_space_violations == 0


def test_incremental_prototype_fails_explicitly_when_the_hard_cap_is_too_small() -> None:
    with pytest.raises(IncrementalPackingFailure, match="hard part cap"):
        _convert("box", max_parts=1)


def test_incremental_prototype_has_a_bounded_operation_failure() -> None:
    case = next(item for item in benchmark.synthetic_cases() if item.case_id == "box")

    with pytest.raises(IncrementalPackingFailure, match="operation limit"):
        convert_incrementally(
            benchmark.glb_bytes(case.mesh),
            grid_size=SMALL_GRID,
            limits=IncrementalPackingLimits(max_parts=600, max_operations=1),
            up_axis=case.up_axis,
        )
