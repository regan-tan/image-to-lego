"""Offline whole-owner construction, connector lookahead and rollback regressions."""

import ctypes
import sys
from argparse import Namespace
from multiprocessing import get_context
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from app.conversion.colors import DEFAULT_COLOR
from app.conversion.core import GridSize
from app.conversion.geometry_first_v8 import ResourceExhausted, SourceGeometry
from app.conversion.packing_v8 import pack_volume, validate_assembly
from app.conversion.v83_mechanics import AssemblyIndex
from app.conversion.v85_foundation import build_foundation, validate_foundation
from app.conversion.v813_coverage import center_occupancy, missing_classes, recover, stock_shapes
from app.conversion.v814_retiling import neighborhood, regional_search
from scripts import run_geometry_first_v810, run_geometry_first_v812
from scripts.run_geometry_first_v88 import _json, _write
from scripts.run_geometry_first_v810 import ROOT
from scripts.run_geometry_first_v813 import export_candidate
from scripts.run_geometry_first_v814 import compare
from scripts.v89_principal import _ground_interfaces

CHILD_PROCESS_TIMEOUT_SECONDS = 30


def _v814_diagnostic_assembly():
    parts, allowed, shell, _, classes = layered_patch()
    index = AssemblyIndex.build(parts, allowed, expanded=True)
    report = regional_search(index, (1, 0, 2), classes, shell, 3, "cp-sat")
    assert report["status"] == "accepted"
    foundation = build_foundation(index, 100, max_footprint_cells=16, consolidate_bonds=True)
    final, mechanics, _ = validate_foundation(index, foundation, 100)
    empty = np.empty((0, 3))
    source = SourceGeometry(empty, empty, empty, GridSize(3, 1, 3), True, {})
    return source, final, mechanics


def _export_v814_diagnostic(path: str) -> None:
    source, final, mechanics = _v814_diagnostic_assembly()
    export_candidate(
        Path(path),
        Namespace(ldraw=ROOT / "part_geometry/ldraw_source"),
        source,
        final,
        mechanics,
        "incomplete diagnostic",
        1,
        version="geometry-first-v8.14",
    )


def _report_child_working_set(queue) -> None:
    queue.put(run_geometry_first_v810._working_set())


def stock(part_id):
    return next(p for p in stock_shapes() if p.part.part_id == part_id and p.angle == 0)


def test_memory_guard_rejects_a_lifetime_peak_above_its_limit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        run_geometry_first_v812,
        "_working_set",
        lambda: run_geometry_first_v812.PEAK_MEMORY_LIMIT + 1,
    )
    with pytest.raises(ResourceExhausted, match="Stage peak working set"):
        run_geometry_first_v812.check_memory()


def test_linux_vmhwm_parser_converts_kilobytes_to_bytes(tmp_path: Path) -> None:
    status = tmp_path / "status"
    status.write_text("Name:\tpython\nVmHWM:\t1536000 kB\n", encoding="utf-8")
    assert run_geometry_first_v810._linux_peak_working_set(status) == 1_572_864_000


@pytest.mark.parametrize(
    "contents",
    (
        "Name:\tpython\n",
        "VmHWM:\tnot-a-number kB\n",
        "VmHWM:\t1536000 KB\n",
        "VmHWM:\t1536000\n",
        "VmHWM:\t-1 kB\n",
    ),
)
def test_linux_vmhwm_parser_returns_none_for_malformed_data(tmp_path: Path, contents: str) -> None:
    status = tmp_path / "status"
    status.write_text(contents, encoding="utf-8")
    assert run_geometry_first_v810._linux_peak_working_set(status) is None


def test_linux_vmhwm_parser_returns_none_when_procfs_is_unavailable(tmp_path: Path) -> None:
    assert run_geometry_first_v810._linux_peak_working_set(tmp_path / "missing") is None


def test_working_set_uses_resource_fallback_when_linux_procfs_is_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fallback_peak_kib = 10_000
    resource = SimpleNamespace(
        RUSAGE_SELF=object(),
        getrusage=lambda _who: SimpleNamespace(ru_maxrss=fallback_peak_kib),
    )
    monkeypatch.setattr(run_geometry_first_v810.sys, "platform", "linux")
    monkeypatch.setattr(run_geometry_first_v810, "_linux_peak_working_set", lambda: None)
    monkeypatch.setitem(sys.modules, "resource", resource)
    assert run_geometry_first_v810._working_set() == fallback_peak_kib * 1024


def test_windows_working_set_uses_peak_working_set_size(monkeypatch: pytest.MonkeyPatch) -> None:
    expected = 123_456_789

    def get_process_memory_info(_handle, pointer, _size) -> int:
        pointer._obj.peak = expected
        return 1

    monkeypatch.setattr(run_geometry_first_v810.sys, "platform", "win32")
    monkeypatch.setattr(
        ctypes,
        "windll",
        SimpleNamespace(psapi=SimpleNamespace(GetProcessMemoryInfo=get_process_memory_info)),
        raising=False,
    )
    assert run_geometry_first_v810._working_set() == expected


@pytest.mark.skipif(sys.platform != "linux", reason="requires Linux procfs")
def test_linux_spawned_child_uses_its_own_procfs_peak() -> None:
    context = get_context("spawn")
    queue = context.Queue()
    child = context.Process(target=_report_child_working_set, args=(queue,))
    child.start()
    child.join(CHILD_PROCESS_TIMEOUT_SECONDS)
    try:
        assert child.exitcode == 0
        peak = queue.get(timeout=1)
    finally:
        if child.is_alive():
            child.terminate()
            child.join()
        queue.close()
    assert peak is not None
    assert peak <= run_geometry_first_v812.PEAK_MEMORY_LIMIT


def test_neighborhood_expands_to_include_a_whole_part_crossing_the_window():
    plate = stock("3710")
    parts = tuple(plate.place((3, 0, z), DEFAULT_COLOR) for z in range(2))
    allowed = np.ones((8, 2, 3), dtype=bool)
    index = AssemblyIndex.build(parts, allowed, expanded=True)
    box, owners = neighborhood(index, (1, 0, 2), remove=True)
    assert owners == {1}
    assert box[0].stop == 7
    assert box[2].start == 1
    assert 0 not in owners


def layered_patch():
    single = stock("3024")
    ground = stock("3023").place((0, 0, 0), DEFAULT_COLOR)
    parts = (
        ground,
        *(single.place(cell, DEFAULT_COLOR) for cell in ((0, 0, 1), (1, 0, 1), (0, 0, 2))),
    )
    allowed = np.zeros((3, 1, 3), dtype=bool)
    allowed[:2, 0, :] = True
    shell = np.zeros_like(allowed)
    shell[1, 0, 2] = True
    reinforcement = allowed & ~shell
    occupied = center_occupancy(AssemblyIndex.build(parts, allowed, expanded=True))
    classes = missing_classes(shell, reinforcement, shell, allowed, occupied)
    return parts, allowed, shell, reinforcement, classes


@pytest.mark.parametrize("exact,require_savings", [(True, False), (False, False), (True, True)])
def test_cp_sat_retains_external_receiver_and_retiles_multiple_parts_at_cap(exact, require_savings):
    parts, allowed, shell, reinforcement, classes = layered_patch()
    shell_before, reinforcement_before, permission_before = (
        shell.copy(),
        reinforcement.copy(),
        allowed.copy(),
    )
    reports = []
    for _ in range(2):
        index = AssemblyIndex.build(parts, allowed, expanded=True)
        foundation = build_foundation(index, 100, max_footprint_cells=16, consolidate_bonds=True)
        engagements = _ground_interfaces(index, foundation)
        report = regional_search(
            index,
            (1, 0, 2),
            classes,
            shell,
            3,
            "cp-sat",
            exact=exact,
            require_savings=require_savings,
        )
        assert report["status"] == "accepted"
        assert len(report["removed"]) == 3 and len(report["added"]) == 2
        assert report["netParts"] == -1
        assert report["preservedExternalEngagements"] == report["requiredExternalEngagements"] == 2
        assert report["adaptiveRecovered"] == 1
        assert index.placements[0] == parts[0]
        assert np.array_equal(center_occupancy(index), allowed)
        assert not center_occupancy(index)[2].any()
        assert _ground_interfaces(index, foundation) == engagements
        assert validate_foundation(index, foundation, 100)[1].passed
        reports.append(report["added"])
    assert reports[0] == reports[1]
    assert np.array_equal(shell_before, shell)
    assert np.array_equal(reinforcement_before, reinforcement)
    assert np.array_equal(permission_before, allowed)


def test_resource_exhaustion_and_unsupported_arrangement_roll_back():
    parts, allowed, shell, _, classes = layered_patch()
    index = AssemblyIndex.build(parts, allowed, expanded=True)
    owners, links = index.owners.copy(), {i: set(values) for i, values in index.links.items()}
    report = regional_search(index, (1, 0, 2), classes, shell, 4, "cp-sat", candidate_limit=1)
    assert report["status"] == "candidate limit"
    unsupported = stock("3024").place((1, 0, 2), DEFAULT_COLOR)
    assert index.replace({2, 3}, (unsupported,), 4) == "lost direct support"
    protected = stock("3024").place((2, 0, 2), DEFAULT_COLOR)
    assert index.replace({2, 3}, (protected,), 4) == "protected space"
    assert np.array_equal(index.owners, owners)
    assert index.links == links
    assert tuple(index.placements.values()) == parts


def test_future_connector_plane_keeps_a_legal_bridge_for_an_overhang():
    allowed = np.zeros((2, 1, 3), dtype=bool)
    allowed[0, 0, :] = True
    allowed[1, 0, 1] = True
    demand = np.zeros_like(allowed)
    demand[0, 0, 0] = demand[1, 0, 1] = True
    reinforcement = np.zeros_like(allowed)
    reinforcement[0, 0, 1] = True
    compact = pack_volume(demand, permission=allowed, volume_first=True)
    future = pack_volume(demand, permission=allowed, future_reinforcement=reinforcement)
    assert compact.stop_reason == "uncovered target cells"
    assert future.stop_reason is None
    mechanics = validate_assembly(future.placements, allowed, 2)
    assert mechanics.passed
    assert np.all(mechanics.occupancy[demand | reinforcement])


def test_adaptive_recovery_reserves_capacity_and_accepts_shared_support():
    allowed = np.zeros((4, 1, 3), dtype=bool)
    allowed[:3, 0, 0] = True
    allowed[:4, 0, 1] = True
    allowed[3, 0, 2] = True
    ground = stock("3623").place((0, 0, 0), DEFAULT_COLOR)
    index = AssemblyIndex.build((ground,), allowed, expanded=True)
    classes = np.zeros_like(allowed, dtype=np.uint8)
    classes[:4, 0, 1] = 4
    classes[3, 0, 2] = 1
    recovery, maps = recover(index, classes, classes == 1, classes, 3, 100, adaptive_only=True)
    assert not maps["directlyAttachable"][3, 0, 2]
    assert maps["optimisticallyReachable"][3, 0, 2]
    assert len(recovery["accepted"]) == 1
    assert len(recovery["accepted"][0]) == 2
    assert center_occupancy(index)[3, 0, 2]


def test_comparison_preserves_verified_checkpoint_over_regression_and_failed_export(tmp_path):
    metrics = {"head": {"normalizedDepthPercent": 0.6}, "full": {"normalizedDepthPercent": 1.0}}
    record = {
        "material": {
            "adaptive": {"full": {"shell": {"missing": 3}, "reinforcement": {"missing": 2}}}
        },
        "historicalRequirements": {},
        "fidelity": {"summary": metrics},
        "result": {"gatesFailed": ["adaptive coverage"], "parts": 9},
    }
    changed = {
        **record,
        "material": {
            "adaptive": {"full": {"shell": {"missing": 0}, "reinforcement": {"missing": 0}}}
        },
        "result": {"gatesFailed": ["head silhouette"], "parts": 8},
    }
    for arm, data in (("bridge", record), ("compact", changed), ("support-aware", changed)):
        path = tmp_path / arm
        path.mkdir()
        _write(path / "result.json", data["result"])
        _write(path / "material-accounting.json", data["material"])
        _write(path / "fidelity.json", data["fidelity"])
        _write(path / "global-allocation.json", {"historicalRequirements": {}})
        _write(path / "mechanical-validation.json", {"passed": True})
        _write(
            path / "export-audit.json",
            {
                "canonicalLDrawInventoryAgree": True,
                "glbGeometryAndPaletteRoundTripVerified": arm != "support-aware",
            },
        )
    assert compare(Namespace(output=tmp_path))["bestDiagnostic"] == "bridge"
    assert _json(tmp_path / "principal-comparison.json")["selectedReference"] == "V8.9"


def test_v814_diagnostic_export_agrees_on_poses_inventory_and_authored_glb(tmp_path):
    # Export in a fresh process so its peak only covers the diagnostic work.
    export = get_context("spawn").Process(target=_export_v814_diagnostic, args=(str(tmp_path),))
    export.start()
    export.join(CHILD_PROCESS_TIMEOUT_SECONDS)
    try:
        if export.is_alive():
            export.terminate()
            export.join()
            pytest.fail("V8.14 diagnostic export exceeded the child-process timeout.")
        assert export.exitcode == 0
    finally:
        if export.is_alive():
            export.terminate()
            export.join()
    audit = _json(tmp_path / "export-audit.json")
    _, final, _ = _v814_diagnostic_assembly()
    assert audit["parts"] == len(final)
    assert audit["canonicalLDrawInventoryAgree"]
    assert audit["glbGeometryAndPaletteRoundTripVerified"]
    poses = _json(tmp_path / "canonical-physical-poses.json")
    assert poses["algorithmVersion"] == "geometry-first-v8.14"
    assert poses["coverageStatus"] == "incomplete diagnostic"
