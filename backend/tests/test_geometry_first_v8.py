"""Offline V8 geometry, construction, export, and process-bound regressions."""

import json
import struct
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import numpy as np
import pytest
import trimesh
from PIL import Image

from app.conversion import benchmark, core, v8_appearance
from app.conversion.geometry_first_v8 import (
    CELL_MM,
    CellClass,
    ResourceExhausted,
    classify_volume,
    prepare_source,
)
from app.conversion.packing_v8 import pack_volume, validate_assembly
from app.conversion.part_catalogue import PART_BY_ID
from app.conversion.v8_appearance import load_source_appearance
from app.conversion.v8_inspection import assembly_surface, resolution_diagnostics
from app.conversion.v8_outputs import _ldraw_transform, model_export, part_triangles, voxel_surface
from app.conversion.v8_visuals import (
    VISUAL_VIEWS,
    camera_for,
    compare_depth,
    frame_lighting,
    rasterize,
)
from scripts import run_geometry_first_v8


@pytest.fixture(scope="module")
def solid_glb() -> bytes:
    return benchmark.glb_bytes(trimesh.creation.box((4, 3, 2)))


@pytest.mark.parametrize("width", [16, 32, 48, 64])
def test_explicit_physical_scale_preserves_aspect_ratio(solid_glb: bytes, width: int) -> None:
    source = prepare_source(solid_glb, width_studs=width, up_axis=core.Axis.Z)
    assert CELL_MM == (8.0, 8.0, 3.2)
    np.testing.assert_allclose(source.vertices_mm.max(axis=0), [8 * width, 6 * width, 4 * width])
    assert source.grid == core.GridSize(width, width * 3 // 4, width * 5 // 4)
    if width == 64:
        volume = classify_volume(source)
        assert volume.target.shape == (64, 48, 80)
        assert volume.target.all()
        envelope = core.GridSize(64, 64, 160)
        large_grid = prepare_source(solid_glb, grid=envelope, up_axis=core.Axis.Z)
        large_volume = classify_volume(large_grid)
        assert large_grid.grid == envelope
        assert large_volume.target.shape == (64, 64, 160)
        assert large_volume.target.sum() == volume.target.size


def test_physical_units_and_explicit_envelope(solid_glb: bytes) -> None:
    source = prepare_source(solid_glb, width_mm=100)
    assert source.grid == core.GridSize(13, 7, 24)
    np.testing.assert_allclose(source.vertices_mm.max(axis=0), (100, 50, 75))
    source = prepare_source(solid_glb, grid=core.GridSize(20, 6, 80), up_axis=core.Axis.Y)
    np.testing.assert_allclose(source.vertices_mm.max(axis=0), (96, 48, 72))
    # Y-up maps +source Z into -model Y before translating by the lower bounds.
    raw = np.asarray(core._load_mesh(solid_glb).vertices)
    assert source.vertices_mm[np.argmax(raw[:, 2]), 1] == 0
    assert source.vertices_mm[np.argmax(raw[:, 1]), 2] == pytest.approx(72)


def test_resource_limits_fail_without_changing_resolution(solid_glb: bytes) -> None:
    with pytest.raises(ResourceExhausted, match="cell limit"):
        prepare_source(solid_glb, width_studs=64, max_grid_cells=1_000)
    with pytest.raises(ResourceExhausted, match="triangle limit"):
        prepare_source(solid_glb, width_studs=16, max_triangles=2)
    source = prepare_source(solid_glb, width_studs=16)
    with pytest.raises(ResourceExhausted, match="sampling work limit"):
        classify_volume(source, max_sampling_work=source.grid.cell_count * 3)


@pytest.mark.parametrize("shared_geometry", [False, True])
def test_multipart_source_keeps_scene_geometry_without_packing_textures(
    monkeypatch: pytest.MonkeyPatch,
    shared_geometry: bool,
) -> None:
    scene = trimesh.Scene()
    for index, rgb in enumerate(((240, 0, 0), (0, 0, 240))):
        mesh = trimesh.creation.box((2, 3, 4))
        material = trimesh.visual.material.PBRMaterial(  # type: ignore[no-untyped-call]
            baseColorTexture=Image.new("RGB", (2, 2), rgb)
        )
        mesh.visual = trimesh.visual.TextureVisuals(  # type: ignore[no-untyped-call]
            uv=np.repeat([[0.25, 0.75]], len(mesh.vertices), axis=0), material=material
        )
        transform = np.diag((-1, 1, 1, 1)) if index else np.eye(4)
        transform[0, 3] = 4 * index
        if shared_geometry and index:
            scene.graph.update(frame_to="box-1", geometry="box", matrix=transform)
        else:
            scene.add_geometry(
                mesh,
                geom_name="box" if not index else "second",
                node_name=f"box-{index}",
                transform=transform,
            )

    raw = trimesh.exchange.gltf.export_glb(scene)
    old = core._load_mesh(raw)

    pack = Mock(wraps=trimesh.visual.material.pack)
    monkeypatch.setattr(trimesh.visual.material, "pack", pack)
    prepared = prepare_source(raw, width_studs=6, up_axis=core.Axis.Z, source_color=True)
    pack.assert_not_called()
    coordinates = np.asarray(core._normalize_vertices(old.vertices.tolist(), core.Axis.Z))
    np.testing.assert_array_equal(prepared.vertices_mm, coordinates * (48 / 6))
    np.testing.assert_array_equal(prepared.faces, old.faces)
    assert prepared.appearance is not None
    assert prepared.appearance.status == "unsupported multiple primitives or instances"
    assert prepared.watertight
    assert core._load_mesh(raw).visual.kind == "texture"


def test_required_draco_has_explicit_source_error(solid_glb: bytes) -> None:
    length = struct.unpack_from("<I", solid_glb, 12)[0]
    header = json.loads(solid_glb[20 : 20 + length])
    header["extensionsUsed"] = ["KHR_draco_mesh_compression"]
    header["extensionsRequired"] = ["KHR_draco_mesh_compression"]
    primitive = header["meshes"][0]["primitives"][0]
    primitive["extensions"] = {
        "KHR_draco_mesh_compression": {"bufferView": 0, "attributes": {"POSITION": 0}}
    }
    header["accessors"][primitive["attributes"]["POSITION"]].pop("bufferView")
    body = json.dumps(header).encode()
    body += b" " * (-len(body) % 4)
    chunks = struct.pack("<I4s", len(body), b"JSON") + body + solid_glb[20 + length :]
    raw = solid_glb[:8] + struct.pack("<I", 12 + len(chunks)) + chunks
    with pytest.raises(core.ConversionError, match="unsupported Draco mesh compression"):
        prepare_source(raw, width_studs=16)


def test_source_byte_and_vertex_limits_still_apply(
    solid_glb: bytes, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(ResourceExhausted, match="vertex limit"):
        prepare_source(solid_glb, width_studs=16, max_vertices=2)
    monkeypatch.setattr(core, "MAX_INPUT_BYTES", len(solid_glb) - 1)
    with pytest.raises(ResourceExhausted, match="byte limit"):
        prepare_source(solid_glb, width_studs=16)


def test_volume_resolves_an_intentional_void() -> None:
    source = prepare_source(
        benchmark.glb_bytes(benchmark._ring_mesh()), width_studs=16, up_axis=core.Axis.Z
    )
    volume = classify_volume(source)
    middle = (8, source.grid.depth_studs // 2, source.grid.height_plates // 2)
    assert volume.classes[middle] == CellClass.EXTERIOR
    assert not volume.target[:, middle[1], middle[2]].all()
    assert volume.target[1, middle[1], middle[2]]
    assert not volume.target[middle]
    assert volume.observed_surface.any()


def test_open_mesh_keeps_inference_and_ambiguity_explicit() -> None:
    open_box = trimesh.creation.box((4, 3, 2))
    normals = open_box.face_normals
    open_box.update_faces((normals[:, 1] < 0.5) & (normals[:, 2] < 0.5))
    source = prepare_source(benchmark.glb_bytes(open_box), width_studs=16, up_axis=core.Axis.Z)
    volume = classify_volume(source)
    assert not source.watertight
    assert volume.classes[8, 6, 10] == CellClass.UNCERTAIN
    assert not volume.target[8, 6, 10]
    assert volume.observed_surface.any()
    assert not np.any(volume.classes == CellClass.INTERIOR)
    one_open = prepare_source(
        benchmark.glb_bytes(benchmark._open_box_mesh()), width_studs=16, up_axis=core.Axis.Z
    )
    tentative = classify_volume(one_open)
    assert np.any(tentative.classes == CellClass.INFERRED)
    assert tentative.unanimous_interior_cells == 0


@pytest.mark.parametrize("case_id", ["cylinder", "pyramid"])
def test_tapered_and_rounded_models_complete_deterministically(case_id: str) -> None:
    case = next(case for case in benchmark.synthetic_cases() if case.case_id == case_id)
    source = prepare_source(benchmark.glb_bytes(case.mesh), width_studs=16, up_axis=core.Axis.Z)
    volume = classify_volume(source)
    np.testing.assert_array_equal(volume.target, classify_volume(source).target)
    assert np.any(volume.classes == CellClass.INTERIOR)
    assert np.any(volume.classes == CellClass.EXTERIOR)
    packed = pack_volume(volume.target, max_parts=2_000)
    assert packed == pack_volume(volume.target, max_parts=2_000)
    checked = validate_assembly(packed.placements, volume.target, 2_000)
    assert checked.passed
    assert len({part.brick_type.part_id for part in packed.placements}) >= 3
    assert packed.stop_reason is None
    np.testing.assert_array_equal(checked.occupancy, volume.target)


def test_support_bridge_and_limits_leave_target_intact() -> None:
    target = np.zeros((4, 1, 4), dtype=bool)
    target[[0, 3], 0, :] = True
    target[:, 0, 3] = True
    packed = pack_volume(target, max_parts=3)
    checked = validate_assembly(packed.placements, target, 3)
    assert packed.stop_reason is None
    assert checked.passed and checked.connection_edges == 2
    assert packed.placements[-1].brick_type.part_id == "3710"
    assert not np.any(checked.occupancy[1:3, 0, :3])
    capped = pack_volume(target, max_parts=2)
    assert capped.stop_reason == "part cap" and len(capped.placements) == 2
    exhausted = pack_volume(target, max_operations=1)
    assert exhausted.stop_reason == "operation limit" and exhausted.operations == 1
    assert target.sum() == 10


def test_validator_detects_part_collisions_protection_and_floating_parts() -> None:
    part = PART_BY_ID["3024"]
    base = core.BrickPlacement(part, core.GridPosition(0, 0, 0), 0)
    floating = core.BrickPlacement(part, core.GridPosition(1, 0, 2), 0)
    allowed = np.zeros((2, 1, 3), dtype=bool)
    allowed[0, 0, 0] = True
    checked = validate_assembly((base, base, base, floating), allowed, 3)
    assert checked.collision_pairs == 3
    assert checked.exceeds_part_cap and not checked.passed
    assert checked.unsupported == checked.protected_cells_filled == 1
    assert checked.components == 2


def test_voxel_surface_deletes_shared_faces_and_uses_millimeters() -> None:
    triangles = voxel_surface(np.ones((2, 1, 1), dtype=bool), max_triangles=20)
    assert len(triangles) == 20
    np.testing.assert_allclose(triangles.max(axis=(0, 1)), [16, 8, 3.2])
    with pytest.raises(ResourceExhausted, match="preview triangle limit"):
        voxel_surface(np.ones((2, 1, 1), dtype=bool), max_triangles=19)


def test_ldraw_rotates_clockwise_around_the_actual_part_origin() -> None:
    placement = core.BrickPlacement(PART_BY_ID["3001"], core.GridPosition(2, 3, 4), 90)
    assert _ldraw_transform(placement) == "60 -56 100 0 0 1 0 1 0 -1 0 0"


def _command(source: Path, output: Path, *args: str) -> list[str]:
    return [
        sys.executable,
        run_geometry_first_v8.__file__,
        "--source",
        str(source),
        "--output-dir",
        str(output),
        "--width-studs",
        "8",
        "--up-axis",
        "z",
        *args,
    ]


def test_runner_writes_aligned_previews_and_canonical_exports(tmp_path: Path) -> None:
    case = next(case for case in benchmark.synthetic_cases() if case.case_id == "cylinder")
    source = tmp_path / "source.glb"
    source.write_bytes(benchmark.glb_bytes(case.mesh))
    output = tmp_path / "complete"
    run = subprocess.run(_command(source, output), capture_output=True, text=True, timeout=40)
    assert run.returncode == 0, (run.stdout, run.stderr)
    state = json.loads((output / "run-state.json").read_text())
    model = json.loads((output / "canonical-lego-model.json").read_text())
    bom = json.loads((output / "parts-list.json").read_text())
    ldraw = (output / "model.ldr").read_text().splitlines()
    references = [line for line in ldraw if line.startswith("1 ")]
    assert state["status"] == "completed" and state["coverage"] == 1
    assert state["mechanicalValidationPassed"]
    assert model["metadata"]["algorithmVersion"] == "geometry-first-v8"
    assert model["metadata"]["gridSize"] == {"widthStuds": 8, "depthStuds": 8, "heightPlates": 24}
    assert len(model["placements"]) == len(references) == state["partCount"] == bom["totalParts"]
    assert all(part["partColorVerified"] for part in model["placements"])
    assert sum(part["quantity"] for part in bom["parts"]) == len(references)
    metrics = json.loads((output / "fidelity-metrics.json").read_text())
    assert metrics["comparisons"]["sourceToLego"]["silhouetteIoU"]["front"] > 0.8
    assert metrics["targetToAssemblyGridIoU"] == 1.0
    assert metrics["comparisons"]["discretizedToLego"]["sampledSurfaceDistance"][
        "normalizedSymmetricMean"
    ] == pytest.approx(0)
    assert metrics["depthDifference"]["views"]["full"]["front"]["comparedPixels"] > 0
    assert (output / "completed-visual-LDraw-and-nominal-proxies.glb").read_bytes()[:4] == b"glTF"
    with Image.open(output / "silhouette-lego-front.png") as mask:
        assert mask.mode == "1" and mask.size == (320, 320)
    with Image.open(output / "lego-rear.png") as shaded:
        assert shaded.mode == "RGB" and shaded.size == (800, 800)
    for name in (
        "source-front",
        "discretized-front",
        "lego-front",
        "comparison",
        "volume-sections",
    ):
        with Image.open(output / f"{name}.png") as image:
            colors = image.getcolors(image.width * image.height)
            assert colors is not None and len(colors) > 1

    capped = tmp_path / "capped"
    run = subprocess.run(
        _command(source, capped, "--max-parts", "2"), capture_output=True, text=True, timeout=40
    )
    assert run.returncode == 1
    state = json.loads((capped / "run-state.json").read_text())
    assert state["status"] == "incomplete" and state["reason"] == "part cap", (
        state,
        run.stdout,
        run.stderr,
    )
    assert state["outcomeStage"] == "construction"
    assert state["grid"] == {"width_studs": 8, "depth_studs": 8, "height_plates": 24}
    assert not (capped / "canonical-lego-model.json").exists()
    assert (capped / "diagnostic-model.ldr").is_file()


def test_runner_replaces_state_after_transient_windows_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    state = tmp_path / "run-state.json"
    state.write_text('{"status": "running"}', encoding="utf-8")
    replace = Path.replace
    error = PermissionError("Windows denied replacement while the state file was in use.")
    error.winerror = 5
    outcomes = iter([error, None])

    def replace_once_denied(self: Path, destination: Path) -> Path:
        failure = next(outcomes)
        if failure is not None:
            raise failure
        return replace(self, destination)

    monkeypatch.setattr(Path, "replace", replace_once_denied)
    run_geometry_first_v8._write_json(state, {"status": "completed"})
    assert json.loads(state.read_text(encoding="utf-8")) == {"status": "completed"}
    assert not state.with_suffix(".tmp").exists()


def test_depth_buffer_resolves_crossing_surfaces_and_reports_missing_pixels() -> None:
    first = np.array([[[0.0, 0.0, 1.0], [8.0, 0.0, 7.0], [0.0, 8.0, 1.0]]])
    second = np.array([[[0.0, 0.0, 7.0], [8.0, 0.0, 1.0], [0.0, 8.0, 7.0]]])
    bounds = np.array([[0.0, 0.0, 0.0], [8.0, 8.0, 8.0]])
    camera = camera_for(bounds, VISUAL_VIEWS["top"], 120)
    first_frame = rasterize(first, camera)
    merged = rasterize(np.concatenate((first, second)), camera)
    assert set(merged.face[merged.visible]) == {0, 1}
    np.testing.assert_array_equal(merged.visible, first_frame.visible)
    assert compare_depth(first_frame, merged)["meanSignedMmTowardCamera"] > 0  # type: ignore[operator]

    clipped = camera_for(
        np.array([[0.0, 0.0, 0.0], [8.0, 8.0, 4.0]]), VISUAL_VIEWS["top"], 120, clip=True
    )
    only_below = rasterize(first, clipped)
    assert only_below.depth[only_below.visible].max() <= 2
    measurement = compare_depth(first_frame, only_below)
    assert measurement["missingVisiblePixels"] > 0  # type: ignore[operator]
    assert measurement["excessVisiblePixels"] == 0


def test_orthographic_lighting_reveals_a_recess_without_moving_the_surface() -> None:
    # Two adjacent top faces have identical normals and different depths.
    triangles = np.array(
        [
            [[0, 0, 1], [4, 0, 1], [0, 8, 1]],
            [[4, 0, 1], [4, 8, 1], [0, 8, 1]],
            [[4, 0, 7], [8, 0, 7], [4, 8, 7]],
            [[8, 0, 7], [8, 8, 7], [4, 8, 7]],
        ],
        dtype=float,
    )
    camera = camera_for(np.array([[0, 0, 0], [8, 8, 8]]), VISUAL_VIEWS["top"], 120)
    frame = rasterize(triangles, camera)
    light = np.zeros_like(frame.depth)
    light[frame.visible] = frame_lighting(triangles, frame, camera)
    assert frame.depth[60, 59] == -3
    assert frame.depth[60, 60] == 3
    assert light[60, 59] < light[60, 60]


def test_resolution_reports_occupied_bounds_separately_from_roi(solid_glb: bytes) -> None:
    source = prepare_source(solid_glb, width_studs=8, up_axis=core.Axis.Z)
    volume = classify_volume(source)
    occupied = np.zeros_like(volume.target)
    occupied[2:5, 2:4, 4:8] = True
    report = resolution_diagnostics(source, volume.target, occupied, (1, 1, 5, 7, 5, 9))
    assert report["gridCells"] == [8, 6, 10]
    roi = report["roi"]
    assert isinstance(roi, dict)
    assert roi["sourceSurface"] == {"boundsMm": None, "dimensionsMm": None, "equivalentCells": None}
    assert roi["target"]["dimensionsCells"] == [6, 4, 4]
    assert roi["assembly"]["boundsCells"] == [[2, 2, 5], [5, 4, 8]]
    with pytest.raises(core.ConversionError, match="ROI bounds"):
        resolution_diagnostics(source, volume.target, occupied, (1, 1, 5, 9, 5, 9))


def test_new_ldraw_meshes_leave_legacy_proxy_masks_and_enforce_triangle_budget() -> None:
    brick = core.BrickPlacement(PART_BY_ID["3002"], core.GridPosition(0, 0, 0), 90)
    occupancy = np.ones((2, 3, 3), dtype=bool)
    legacy, kinds = part_triangles((brick,), 1_000)
    assert len(legacy) == 12 and kinds == {"nominalBodyProxyParts": 1}
    detailed = assembly_surface((brick,), occupancy, 1_000)
    assert detailed.representations == ["LDraw"]
    np.testing.assert_allclose(detailed.triangles.max(axis=(0, 1)), [16, 24, 11.2])
    capped = assembly_surface((brick,), occupancy, 12)
    assert capped.representations == ["nominal proxy: triangle budget"]
    np.testing.assert_array_equal(capped.triangles, legacy)


def test_model_export_keeps_verified_colour_in_assembly_bom_and_ldraw(solid_glb: bytes) -> None:
    source = prepare_source(solid_glb, width_studs=8, up_axis=core.Axis.Z)
    volume = classify_volume(source)
    part = PART_BY_ID["3002"]
    first = core.BrickPlacement(part, core.GridPosition(0, 0, 0), 0, "red")
    second = core.BrickPlacement(part, core.GridPosition(3, 0, 0), 0, "white")
    checked = validate_assembly((first, second), volume.target, 2)
    model, bom, ldraw = model_export(source, "test", (first, second), checked, 2, 0, "incomplete")
    assert bom["parts"] == [
        {"partId": "3002", "colorId": "ldraw:15", "quantity": 1},
        {"partId": "3002", "colorId": "ldraw:4", "quantity": 1},
    ]
    assert [line.split()[1] for line in ldraw.splitlines() if line.startswith("1 ")] == ["4", "15"]
    model_parts = model["placements"]
    assert isinstance(model_parts, list)
    assert [item["colorId"] for item in model_parts] == ["ldraw:4", "ldraw:15"]
    unverified = core.BrickPlacement(part, core.GridPosition(0, 0, 0), 0, "dark_brown")
    with pytest.raises(ValueError, match="Unverified export colour"):
        model_export(source, "test", (unverified, second), checked, 2, 0, "incomplete")


def test_source_texture_applies_gltf_transform_sampler_and_linear_factor() -> None:
    image = Image.new("RGB", (2, 2))
    image.putdata([(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 255)])
    material = trimesh.visual.material.PBRMaterial(  # type: ignore[no-untyped-call]
        baseColorTexture=image
    )
    mesh = trimesh.Trimesh(
        vertices=[[0, 0, 0], [1, 0, 0], [0, 1, 1]],
        faces=[[0, 1, 2]],
        visual=trimesh.visual.TextureVisuals(uv=[[0.25, 0.75]] * 3, material=material),  # type: ignore[no-untyped-call]
        process=False,
    )
    original = benchmark.glb_bytes(mesh)
    json_size = struct.unpack_from("<I", original, 12)[0]
    header = json.loads(original[20 : 20 + json_size])
    pbr = header["materials"][0]["pbrMetallicRoughness"]
    pbr["baseColorTexture"]["extensions"] = {
        "KHR_texture_transform": {"offset": [-0.75, 0], "rotation": np.pi / 2}
    }
    pbr["baseColorFactor"] = [1, 0.25, 1, 1]
    header["samplers"] = [{"magFilter": 9728, "wrapS": 33071, "wrapT": 33648}]
    header["textures"][0]["sampler"] = 0

    def data() -> bytes:
        blob = json.dumps(header).encode()
        blob += b" " * (-len(blob) % 4)
        body = struct.pack("<I4s", len(blob), b"JSON") + blob + original[20 + json_size :]
        return original[:8] + struct.pack("<I", 12 + len(body)) + body

    transformed = data()
    appearance = prepare_source(transformed, width_studs=4, source_color=True).appearance
    assert appearance is not None
    assert appearance.status == "sampled opaque base colour texture"
    rgb = appearance.sample(np.array([0]), np.array([[0.25, 0.25, 0.5]]))
    # Rotated UV has X=-1, which clamps to the left red texel instead of wrapping.
    np.testing.assert_array_equal(rgb, [[255, 0, 0]])
    pbr["baseColorTexture"]["extensions"]["KHR_texture_transform"]["offset"] = [1, 0]
    transformed = data()
    appearance = load_source_appearance(transformed, core._load_mesh(transformed))
    rgb = appearance.sample(np.array([0]), np.array([[0.25, 0.25, 0.5]]))
    np.testing.assert_array_equal(rgb, [[0, 137, 0]])
    source = prepare_source(transformed, width_studs=4, source_color=True, surface_color=True)
    surface = source.surface_appearance
    assert surface is not None and source.appearance is not None
    assert surface.instances[0][0].image is source.appearance.image
    rgb, valid = surface.sample(np.array([0]), np.array([[0.25, 0.25, 0.5]]))
    np.testing.assert_array_equal(rgb, [[0, 137, 0]])
    np.testing.assert_array_equal(valid, [True])
    header["materials"][0]["alphaMode"] = "MASK"
    unsupported = data()
    appearance = load_source_appearance(unsupported, core._load_mesh(unsupported))
    assert appearance.sample(np.array([0]), np.array([[1, 0, 0]])) is None
    assert "unsupported alpha" in appearance.status


def test_scene_colours_follow_primitive_defaults_and_reflected_instances(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    image = Image.new("RGB", (2, 1))
    image.putdata([(255, 0, 0), (0, 255, 0)])
    material = trimesh.visual.material.PBRMaterial(baseColorTexture=image)  # type: ignore[no-untyped-call]
    mesh = trimesh.Trimesh(
        vertices=[[0, 0, 0], [1, 0, 0], [0, 1, 1]],
        faces=[[0, 1, 2]],
        visual=trimesh.visual.TextureVisuals(  # type: ignore[no-untyped-call]
            uv=[[0.25, 0.5], [0.25, 0.5], [0.75, 0.5]], material=material
        ),
        process=False,
    )
    original = benchmark.glb_bytes(mesh)
    json_size = struct.unpack_from("<I", original, 12)[0]
    header = json.loads(original[20 : 20 + json_size])
    textured = header["meshes"][0]["primitives"][0]
    uv = textured["attributes"].pop("TEXCOORD_0")
    textured["attributes"]["TEXCOORD_1"] = uv
    textured["extensions"] = {
        "KHR_materials_variants": {"mappings": [{"material": 1, "variants": [0]}]}
    }
    header["extensionsUsed"] = [
        "KHR_texture_transform",
        "KHR_materials_sheen",
        "KHR_materials_variants",
    ]
    header["extensionsRequired"] = ["KHR_texture_transform"]
    header["extensions"] = {"KHR_materials_variants": {"variants": [{"name": "Alternate"}]}}
    header["materials"][0]["extensions"] = {"KHR_materials_sheen": {"sheenColorFactor": [1, 0, 1]}}
    pbr = header["materials"][0]["pbrMetallicRoughness"]
    pbr["baseColorTexture"]["extensions"] = {"KHR_texture_transform": {"texCoord": 1}}
    pbr["baseColorFactor"] = [1, 0.25, 1, 1]
    header["samplers"] = [{"magFilter": 9728}]
    header["textures"][0]["sampler"] = 0
    header["materials"] += [
        {"pbrMetallicRoughness": {"baseColorFactor": [0, 0, 0.25, 1]}},
        {"alphaMode": "MASK"},
    ]
    header["meshes"][0]["primitives"] += [
        {**textured, "material": 1, "extensions": {}},
        {**textured, "material": 2, "extensions": {}},
    ]
    header["nodes"].append(
        {"name": "reflected", "mesh": 0, "translation": [3, 0, 0], "scale": [-1, 1, 1]}
    )
    header["scenes"][0]["nodes"].append(len(header["nodes"]) - 1)
    blob = json.dumps(header).encode()
    blob += b" " * (-len(blob) % 4)
    body = struct.pack("<I4s", len(blob), b"JSON") + blob + original[20 + json_size :]
    glb = original[:8] + struct.pack("<I", 12 + len(body)) + body
    baseline = prepare_source(glb, width_studs=8, source_color=True)
    corrected = prepare_source(glb, width_studs=8, source_color=True, surface_color=True)
    np.testing.assert_array_equal(corrected.faces, baseline.faces)
    np.testing.assert_array_equal(corrected.vertices_mm, baseline.vertices_mm)
    assert corrected.appearance == baseline.appearance
    appearance = corrected.surface_appearance
    assert appearance is not None
    assert appearance.status == "base colour available for 2/3 scene primitives"
    assert len(corrected.faces) == 6

    # Source corner 2 is green, including when the scene reverses the winding.
    # Locate it by its height in the flattened world-coordinate geometry.
    source_corners = np.argmax(corrected.vertices_mm[corrected.faces][:, :, 2], axis=1)
    order = np.array([5, 1, 2, 0, 3, 4])
    rgb, valid = appearance.sample(order, np.eye(3)[source_corners[order]])
    np.testing.assert_array_equal(valid, [False, True, False, True, True, True])
    np.testing.assert_array_equal(rgb[valid], [[0, 0, 137], [0, 137, 0], [0, 137, 0], [0, 0, 137]])
    assert appearance.instances[0][0].image is appearance.instances[3][0].image

    # Repeating a scene instance does not consume any additional decoded pixels.
    monkeypatch.setattr(v8_appearance, "MAX_TEXTURE_PIXELS", 2)
    bounded = prepare_source(glb, width_studs=8, surface_color=True).surface_appearance
    assert bounded is not None
    np.testing.assert_array_equal(bounded.sample(order, np.eye(3)[source_corners[order]])[1], valid)
    monkeypatch.setattr(v8_appearance, "MAX_TEXTURE_PIXELS", 1)
    exhausted = prepare_source(glb, width_studs=8, surface_color=True).surface_appearance
    assert exhausted is not None
    assert "pixel limit exceeded" in exhausted.status
    assert not exhausted.sample(order, np.eye(3)[source_corners[order]])[1].any()


@pytest.mark.parametrize(
    ("flag", "reason"),
    [
        ("--max-wall-seconds", "whole-process time limit"),
        ("--max-stage-seconds", "startup stage time limit"),
    ],
)
def test_runner_hard_timeout_leaves_a_terminal_record(
    tmp_path: Path, flag: str, reason: str
) -> None:
    output = tmp_path / "timeout"
    result = subprocess.run(
        _command(tmp_path / "source.glb", output, flag, "0.01"),
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.returncode == 124
    state = json.loads((output / "run-state.json").read_text())
    assert state["status"] == "resource_exhausted"
    assert state["reason"] == reason
    assert not (output / "canonical-lego-model.json").exists()


def test_supervisor_records_interruption(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    class InterruptibleProcess:
        killed = False

        def __init__(self, arguments: list[str]) -> None:
            assert arguments[-1] == "--worker"

        def wait(self, timeout: float | None = None) -> int:
            if not self.killed:
                raise KeyboardInterrupt
            return 1

        def kill(self) -> None:
            self.killed = True

    output = tmp_path / "interrupted"
    monkeypatch.setattr(sys, "argv", _command(tmp_path / "unused.glb", output)[1:])
    monkeypatch.setattr(subprocess, "Popen", InterruptibleProcess)
    assert run_geometry_first_v8.main() == 130
    assert json.loads((output / "run-state.json").read_text())["status"] == "interrupted"
