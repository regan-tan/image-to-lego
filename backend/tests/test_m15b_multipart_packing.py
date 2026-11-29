from __future__ import annotations

from time import perf_counter

from app.conversion import benchmark, core
from app.conversion.buildability import analyze_buildability
from app.conversion.m15b_multipart_packing import (
    MultipartPackingLimits,
    MultipartPackingResult,
    PackingOutcome,
    _construct,
    convert_multipart_incrementally,
)
from app.conversion.physical_geometry import colliding_placement_pairs

SMALL_GRID = core.GridSize(5, 5, 6)


def _convert(
    case_id: str, *, limits: MultipartPackingLimits | None = None
) -> MultipartPackingResult:
    case = next(item for item in benchmark.synthetic_cases() if item.case_id == case_id)
    return convert_multipart_incrementally(
        benchmark.glb_bytes(case.mesh),
        grid_size=SMALL_GRID,
        limits=limits or MultipartPackingLimits(max_parts=600, max_operations=20_000),
        up_axis=case.up_axis,
    )


def test_multipart_box_is_deterministic_valid_and_uses_large_parts() -> None:
    first = _convert("box")
    second = _convert("box")

    assert first.outcome == PackingOutcome.COMPLETED
    assert first.model.placements == second.model.placements
    assert any(len(core._placement_cells(item)) > 1 for item in first.model.placements)
    assert first.diagnostics.unsupported_placements == 0
    assert first.diagnostics.physical_collision_pairs == 0
    assert first.diagnostics.protected_empty_space_violations == 0


def test_multipart_constructs_a_mechanically_supported_multi_stud_bridge() -> None:
    source = frozenset(
        {
            core.GridPosition(0, 0, 0),
            core.GridPosition(0, 0, 1),
            core.GridPosition(0, 0, 2),
            core.GridPosition(3, 0, 0),
            core.GridPosition(3, 0, 1),
            core.GridPosition(3, 0, 2),
            *(core.GridPosition(x, 0, 3) for x in range(4)),
        }
    )
    result = _construct(
        source,
        source,
        frozenset(),
        MultipartPackingLimits(max_parts=20, max_operations=10_000),
        perf_counter(),
    )
    placements = result[0]

    assert any(
        len(core._placement_cells(item)) == 4 and item.position.z == 3 for item in placements
    )
    assert analyze_buildability(placements).unsupported_placement_count == 0
    assert not colliding_placement_pairs(placements)


def test_multipart_reports_budget_exhaustion_without_invalidating_accepted_model() -> None:
    result = _convert("box", limits=MultipartPackingLimits(max_parts=1, max_operations=20_000))

    assert result.outcome == PackingOutcome.BUDGET_EXHAUSTED
    assert result.model.part_count == 1
    assert result.diagnostics.stop_reason == "hard part cap"
    assert result.diagnostics.unsupported_placements == 0


def test_multipart_reports_operation_budget_exhaustion() -> None:
    result = _convert("box", limits=MultipartPackingLimits(max_parts=600, max_operations=1))

    assert result.outcome == PackingOutcome.BUDGET_EXHAUSTED
    assert result.diagnostics.stop_reason == "operation limit"
