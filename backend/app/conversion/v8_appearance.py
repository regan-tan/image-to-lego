"""Bounded glTF base-colour sampling shared by Classic and High Fidelity."""

import json
import struct
from contextlib import closing
from dataclasses import dataclass, replace
from io import BytesIO
from typing import Any

import numpy as np
import trimesh
from PIL import Image

MAX_TEXTURE_PIXELS = 4_194_304
WRAP_MODES = {33071, 33648, 10497}  # clamp, mirrored repeat, repeat
MAX_APPEARANCE_INSTANCES = 256
TEXTURE_TRANSFORM = "KHR_texture_transform"
BASE_COLOUR_EXTENSIONS = {"KHR_materials_unlit", "KHR_materials_sheen"}
REQUIRED_APPEARANCE_EXTENSIONS = {TEXTURE_TRANSFORM, "KHR_materials_unlit"}

# Classic finishes all face sampling before placement colouring. Account for
# decoder scratch, Pillow source/RGB images and NumPy export at 16 bytes/pixel.
CLASSIC_TEXTURE_PIXEL_BUFFER_BYTES = 80 * 1024 * 1024
CLASSIC_TEXTURE_BYTES_PER_PIXEL = 16
CLASSIC_MAX_TEXTURE_EDGE = 8192
CLASSIC_MAX_DECODE_PIXELS = 20 * 1024 * 1024
CLASSIC_MAX_ENCODED_TEXTURE_BYTES = 16 * 1024 * 1024
CLASSIC_MAX_TEXTURE_IMAGES = 64
CLASSIC_MAX_SAMPLE_FACES = 500_000
CLASSIC_MAX_SAMPLE_VERTICES = 1_500_000
CLASSIC_SAMPLE_BATCH_FACES = 8192


class _TextureBudgetExceeded(Exception):
    """The scene cannot be sampled within the decoded texture budget."""


def srgb_to_linear(rgb: np.ndarray) -> np.ndarray:
    return np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(rgb: np.ndarray) -> np.ndarray:
    return np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * rgb ** (1 / 2.4) - 0.055)


@dataclass(frozen=True, slots=True)
class SourceAppearance:
    status: str
    factor: tuple[float, ...] | None = None
    face_uv: np.ndarray | None = None
    image: np.ndarray | None = None
    wrap: tuple[int, int] = (10497, 10497)
    nearest: bool = False
    face_vertex_rgb: np.ndarray | None = None
    image_index: int | None = None

    def sample(self, faces: np.ndarray, weights: np.ndarray) -> np.ndarray | None:
        if self.factor is None:
            return None
        if self.image is None or self.face_uv is None:
            linear = np.broadcast_to(self.factor, (len(faces), 3))
        else:
            uv = np.einsum("ij,ijk->ik", weights, self.face_uv[faces])
            size = np.array(self.image.shape[1::-1])
            # Normalize before converting to integer texel indices even for large UVs.
            for axis, mode in enumerate(self.wrap):
                if mode == 33071:
                    uv[:, axis] = np.clip(uv[:, axis], 0, 1)
                else:
                    uv[:, axis] %= 2 if mode == 33648 else 1
            xy = uv * size
            if self.nearest:
                indices = np.floor(xy).astype(int)
                linear = self._texels(indices)
            else:
                xy -= 0.5
                lower = np.floor(xy).astype(int)
                dx, dy = (xy - lower).T
                linear = (
                    self._texels(lower) * ((1 - dx) * (1 - dy))[:, None]
                    + self._texels(lower + (1, 0)) * (dx * (1 - dy))[:, None]
                    + self._texels(lower + (0, 1)) * ((1 - dx) * dy)[:, None]
                    + self._texels(lower + (1, 1)) * (dx * dy)[:, None]
                )
            linear = linear * self.factor
        if self.face_vertex_rgb is not None:
            linear = linear * np.einsum("ij,ijk->ik", weights, self.face_vertex_rgb[faces])
        return np.rint(linear_to_srgb(np.clip(linear, 0, 1)) * 255).astype(np.uint8)

    def _texels(self, indices: np.ndarray) -> np.ndarray:
        assert self.image is not None
        for axis, (size, mode) in enumerate(zip(self.image.shape[1::-1], self.wrap, strict=True)):
            if mode == 33071:
                indices[:, axis] = np.clip(indices[:, axis], 0, size - 1)
            elif mode == 33648:
                wrapped = indices[:, axis] % (2 * size)
                indices[:, axis] = np.minimum(wrapped, 2 * size - 1 - wrapped)
            else:
                indices[:, axis] %= size
        return srgb_to_linear(self.image[indices[:, 1], indices[:, 0]] / 255.0)


@dataclass(frozen=True, slots=True)
class SceneAppearance:
    status: str
    face_ends: np.ndarray
    instances: tuple[tuple[SourceAppearance, bool], ...] = ()

    def sample(self, faces: np.ndarray, weights: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Return RGB and a validity mask in request order. Invalid RGB is unused."""
        if len(self.instances) == 1 and len(faces):
            appearance, reversed_winding = self.instances[0]
            sampled = appearance.sample(faces, weights[:, ::-1] if reversed_winding else weights)
            if sampled is not None:
                return sampled, np.ones(len(faces), dtype=bool)
        rgb = np.zeros((len(faces), 3), dtype=np.uint8)
        valid = np.zeros(len(faces), dtype=bool)
        if len(self.instances) <= 1 or not len(faces):
            return rgb, valid
        instance_ids = np.searchsorted(self.face_ends, faces, side="right")
        order = np.argsort(instance_ids, kind="stable")
        starts = np.searchsorted(instance_ids[order], np.arange(len(self.instances) + 1))
        for i, (appearance, reversed_winding) in enumerate(self.instances):
            rows = order[starts[i] : starts[i + 1]]
            if not len(rows) or appearance.factor is None:
                continue
            start = self.face_ends[i - 1] if i else 0
            local_weights = weights[rows]
            if reversed_winding:
                local_weights = local_weights[:, ::-1]
            sampled = appearance.sample(faces[rows] - start, local_weights)
            assert sampled is not None
            rgb[rows] = sampled
            valid[rows] = True
        return rgb, valid


def load_scene_appearance(
    glb: bytes,
    scene: trimesh.Scene,
    flattened: trimesh.Trimesh,
    planning_appearance: SourceAppearance | None = None,
) -> SceneAppearance:
    """Load resident scene textures for High Fidelity's arbitrary sample queries."""
    return _bind_scene_appearance(glb, scene, flattened, planning_appearance)


def sample_classic_face_colors(
    glb: bytes, scene: trimesh.Scene, flattened: trimesh.Trimesh
) -> tuple[str, tuple[np.ndarray, np.ndarray] | None]:
    """Sample Classic centroids in face order with at most one decoded image resident."""
    face_count = len(flattened.faces)
    if (
        face_count > CLASSIC_MAX_SAMPLE_FACES
        or len(flattened.vertices) > CLASSIC_MAX_SAMPLE_VERTICES
    ):
        return "Classic appearance sample limit exceeded", None

    encoded_images: dict[int, memoryview] = {}
    appearance = _bind_scene_appearance(glb, scene, flattened, deferred_images=encoded_images)
    if not appearance.instances:
        return appearance.status, None
    if (
        len(encoded_images) > CLASSIC_MAX_TEXTURE_IMAGES
        or sum(map(len, encoded_images.values())) > CLASSIC_MAX_ENCODED_TEXTURE_BYTES
    ):
        return "Classic encoded texture work limit exceeded", None

    groups: dict[int | None, list[tuple[int, int, SourceAppearance]]] = {}
    start = 0
    for end, (primitive, _) in zip(appearance.face_ends, appearance.instances, strict=True):
        if primitive.factor is not None:
            # Centroid weights are equal, so reflected winding needs no reordering.
            groups.setdefault(primitive.image_index, []).append((start, int(end), primitive))
        start = int(end)
    rgb = np.zeros((face_count, 3), dtype=np.uint8)
    valid = np.zeros(face_count, dtype=bool)

    remaining = CLASSIC_MAX_DECODE_PIXELS
    texture: Image.Image | None
    for index, encoded in sorted(encoded_images.items()):
        try:
            with closing(Image.open(BytesIO(encoded), formats=("PNG", "JPEG"))) as texture:
                pixels = texture.width * texture.height
                if (
                    max(texture.size) > CLASSIC_MAX_TEXTURE_EDGE
                    or pixels * CLASSIC_TEXTURE_BYTES_PER_PIXEL > CLASSIC_TEXTURE_PIXEL_BUFFER_BYTES
                ):
                    return "Classic individual texture limit exceeded", None
                if pixels > remaining:
                    # Discard all votes, including material-only votes and earlier images.
                    return "Classic cumulative texture decode limit exceeded", None
                remaining -= pixels
                if getattr(texture, "is_animated", False):
                    continue
                image = np.asarray(texture.convert("RGB"))
        except Image.DecompressionBombError:
            return "Classic individual texture limit exceeded", None
        except (IndexError, OSError, OverflowError, SyntaxError, ValueError, struct.error):
            # Unsupported or unreadable images contribute no votes, as on the resident path.
            continue
        finally:
            # close() frees the pixel core; drop metadata before opening the next image.
            texture = None
        _sample_classic_group(groups[index], image, rgb, valid)
        del image

    _sample_classic_group(groups.get(None, []), None, rgb, valid)
    return appearance.status, (rgb, valid)


def _sample_classic_group(
    ranges: list[tuple[int, int, SourceAppearance]],
    image: np.ndarray | None,
    rgb: np.ndarray,
    valid: np.ndarray,
) -> None:
    for start, end, primitive in ranges:
        sampler = replace(primitive, image=image)
        for first in range(start, end, CLASSIC_SAMPLE_BATCH_FACES):
            last = min(first + CLASSIC_SAMPLE_BATCH_FACES, end)
            faces = np.arange(first - start, last - start)
            weights = np.full((len(faces), 3), 1 / 3)
            colors = sampler.sample(faces, weights)
            assert colors is not None
            rgb[first:last] = colors
            valid[first:last] = True


def _bind_scene_appearance(
    glb: bytes,
    scene: trimesh.Scene,
    flattened: trimesh.Trimesh,
    planning_appearance: SourceAppearance | None = None,
    *,
    deferred_images: dict[int, memoryview] | None = None,
) -> SceneAppearance:
    """Bind primitive samplers to the same ordered face ranges as scene.dump()."""
    try:
        json_length, chunk_type = struct.unpack_from("<I4s", glb, 12)
        if chunk_type != b"JSON":
            raise ValueError("Invalid GLB header.")
        end = 20 + json_length
        header = json.loads(glb[20:end])
        if set(header.get("extensionsRequired", [])) - REQUIRED_APPEARANCE_EXTENSIONS:
            return SceneAppearance("unsupported required appearance extension", np.empty(0))
        binary = memoryview(b"")
        if end < len(glb):
            length, kind = struct.unpack_from("<I4s", glb, end)
            if kind != b"BIN\x00" or end + 8 + length > len(glb):
                raise ValueError("Invalid GLB binary chunk.")
            binary = memoryview(glb)[end + 8 : end + 8 + length]
        # The pinned trimesh GLB loader emits one geometry per triangle primitive,
        # in GLB order. Decline mixed/unknown modes rather than guessing ownership.
        primitives = [primitive for mesh in header["meshes"] for primitive in mesh["primitives"]]
        names = scene.graph.nodes_geometry
        if len(names) > MAX_APPEARANCE_INSTANCES or len(primitives) > MAX_APPEARANCE_INSTANCES:
            return SceneAppearance("appearance instance limit exceeded", np.empty(0))
        if len(primitives) != len(scene.geometry) or any(
            primitive.get("mode", 4) != 4 for primitive in primitives
        ):
            return SceneAppearance("unsupported primitive association", np.empty(0))
        used = {scene.graph[node][1] for node in names}
        # The incumbent sampler only reads a texture for a single primitive and
        # instance. Both samplers then reference the same default base colour image.
        shared_rgb = (
            planning_appearance.image
            if planning_appearance is not None and len(primitives) == len(names) == 1
            else None
        )
        images: dict[int, np.ndarray | None] = {}
        samplers = {}
        for (name, geometry), primitive in zip(scene.geometry.items(), primitives, strict=True):
            if name not in used:
                continue
            if not isinstance(geometry, trimesh.Trimesh):
                raise ValueError("Unsupported scene geometry.")
            samplers[name] = _primitive_appearance(
                header,
                binary,
                primitive,
                geometry,
                images,
                shared_rgb,
                deferred_images=deferred_images,
            )
        instances = []
        ends = []
        face_end = 0
        vertex_start = 0
        for node in names:
            _, name = scene.graph[node]
            geometry = scene.geometry[name]
            face_start = face_end
            face_end += len(geometry.faces)
            ends.append(face_end)
            # Reflected instances may have their corners reversed by scene.dump.
            local_faces = flattened.faces[face_start:face_end] - vertex_start
            mirrored = not np.array_equal(local_faces, geometry.faces)
            if mirrored and not np.array_equal(local_faces, geometry.faces[:, ::-1]):
                return SceneAppearance("unsupported flattened face order", np.empty(0))
            instances.append((samplers[name], mirrored))
            vertex_start += len(geometry.vertices)
        if face_end != len(flattened.faces) or vertex_start != len(flattened.vertices):
            return SceneAppearance("unsupported flattened geometry", np.empty(0))
        supported = sum(appearance.factor is not None for appearance in samplers.values())
        status = f"base colour available for {supported}/{len(samplers)} scene primitives"
        return SceneAppearance(status, np.asarray(ends), tuple(instances))
    except _TextureBudgetExceeded:
        # A prefix of the textures can be unrepresentative of the visible model.
        return SceneAppearance("aggregate base colour texture pixel limit exceeded", np.empty(0))
    except (
        AttributeError,
        KeyError,
        IndexError,
        OverflowError,
        TypeError,
        ValueError,
        struct.error,
    ):
        return SceneAppearance("invalid or unreadable scene appearance", np.empty(0))


def _record(records: list[Any], index: int) -> Any:
    if not isinstance(index, int) or not 0 <= index < len(records):
        raise ValueError("Invalid GLB record index.")
    return records[index]


def _view(header: dict[str, Any], binary: memoryview, index: int) -> tuple[Any, memoryview]:
    view = _record(header["bufferViews"], index)
    start = view.get("byteOffset", 0)
    end = start + view["byteLength"]
    if (
        view["buffer"] != 0
        or header["buffers"][0].get("uri") is not None
        or view.get("extensions")
        or not 0 <= start <= end <= len(binary)
    ):
        raise ValueError("Unsupported GLB buffer view.")
    return view, binary[start:end]


def _embedded_rgb(
    header: dict[str, Any],
    binary: memoryview,
    index: int,
    images: dict[int, np.ndarray | None],
    shared_rgb: np.ndarray | None,
) -> np.ndarray | None:
    if index not in images:
        image = _record(header["images"], index)
        images[index] = None
        if image.get("uri") is not None or image.get("extensions"):
            return None
        _, encoded = _view(header, binary, image["bufferView"])
        remaining = MAX_TEXTURE_PIXELS - sum(
            pixels.shape[0] * pixels.shape[1] for pixels in images.values() if pixels is not None
        )
        with Image.open(BytesIO(encoded), formats=("PNG", "JPEG")) as texture:
            if texture.width * texture.height > remaining:
                raise _TextureBudgetExceeded
            if shared_rgb is not None and shared_rgb.shape == (texture.height, texture.width, 3):
                images[index] = shared_rgb
            else:
                images[index] = np.asarray(texture.convert("RGB"))
    return images[index]


def _float_accessor(
    header: dict[str, Any],
    binary: memoryview,
    accessor: dict[str, Any],
    count: int,
    components: int,
) -> np.ndarray:
    if accessor["count"] != count or "sparse" in accessor or accessor.get("extensions"):
        raise ValueError("Unsupported GLB appearance accessor.")
    component = accessor["componentType"]
    dtype: np.dtype
    if component == 5126 and not accessor.get("normalized", False):
        dtype, divisor = np.dtype("<f4"), 1
    elif component == 5121 and accessor.get("normalized") is True:
        dtype, divisor = np.dtype("u1"), 255
    elif component == 5123 and accessor.get("normalized") is True:
        dtype, divisor = np.dtype("<u2"), 65535
    else:
        raise ValueError("Unsupported GLB appearance accessor encoding.")
    view, data = _view(header, binary, accessor["bufferView"])
    return (
        np.ndarray(
            (count, components),
            dtype=dtype,
            buffer=data,
            offset=accessor.get("byteOffset", 0),
            strides=(view.get("byteStride", components * dtype.itemsize), dtype.itemsize),
        ).astype(float)
        / divisor
    )


def _primitive_appearance(
    header: dict[str, Any],
    binary: memoryview,
    primitive: dict[str, Any],
    mesh: trimesh.Trimesh,
    images: dict[int, np.ndarray | None],
    shared_rgb: np.ndarray | None,
    *,
    deferred_images: dict[int, memoryview] | None,
) -> SourceAppearance:
    try:
        if primitive.get("extensions", {}).keys() - {"KHR_materials_variants"}:
            return SourceAppearance("unsupported primitive extension")
        attrs = primitive["attributes"]
        if "COLOR_0" in attrs and deferred_images is None:
            return SourceAppearance("unsupported vertex colour multiplier")
        material_id = primitive.get("material")
        if material_id is None and "COLOR_0" not in attrs:
            return SourceAppearance("missing material")
        # With no selected variant, glTF uses the primitive's material index.
        material = _record(header["materials"], material_id) if material_id is not None else {}
        if material.get("alphaMode", "OPAQUE") != "OPAQUE":
            return SourceAppearance("unsupported alpha mode")
        if material.get("extensions", {}).keys() - BASE_COLOUR_EXTENSIONS:
            return SourceAppearance("unsupported material extension")
        pbr = material.get("pbrMetallicRoughness", {})
        factor = tuple(float(value) for value in pbr.get("baseColorFactor", (1, 1, 1, 1)))
        if len(factor) != 4 or not all(0 <= component <= 1 for component in factor):
            return SourceAppearance("invalid base colour factor")
        vertex_rgb = None
        if "COLOR_0" in attrs:
            accessor = _record(header["accessors"], attrs["COLOR_0"])
            components = {"VEC3": 3, "VEC4": 4}[accessor["type"]]
            colors = _float_accessor(header, binary, accessor, len(mesh.vertices), components)
            if not np.all((colors >= 0) & (colors <= 1)):
                return SourceAppearance("invalid vertex colour values")
            vertex_rgb = colors[:, :3][mesh.faces]
        info = pbr.get("baseColorTexture")
        if info is None:
            if deferred_images is not None:
                return SourceAppearance(
                    "opaque base colour", factor[:3], face_vertex_rgb=vertex_rgb
                )
            if "baseColorFactor" in pbr:
                return SourceAppearance("explicit base colour factor", factor[:3])
            return SourceAppearance("missing texture and explicit base colour")
        extensions = info.get("extensions", {})
        if extensions.keys() - {TEXTURE_TRANSFORM}:
            return SourceAppearance("unsupported texture-info extension")
        transform = extensions.get(TEXTURE_TRANSFORM, {})
        uv_set = transform.get("texCoord", info.get("texCoord", 0))
        accessor = _record(header["accessors"], attrs[f"TEXCOORD_{uv_set}"])
        if accessor["type"] != "VEC2":
            return SourceAppearance("unsupported texture coordinates")
        uv = _float_accessor(header, binary, accessor, len(mesh.vertices), 2)
        # glTF image coordinates are top-left. Apply scale, then rotation, then offset.
        rotation = float(transform.get("rotation", 0))
        cos, sin = np.cos(rotation), np.sin(rotation)
        uv = (uv * transform.get("scale", (1, 1))) @ np.array(((cos, sin), (-sin, cos)))
        uv += transform.get("offset", (0, 0))
        if not np.all(np.isfinite(uv)):
            return SourceAppearance("non-finite texture coordinates")
        texture = _record(header["textures"], info["index"])
        if texture.get("extensions"):
            return SourceAppearance("unsupported texture extension")
        sampler_id = texture.get("sampler")
        sampler = _record(header["samplers"], sampler_id) if sampler_id is not None else {}
        wrap = (sampler.get("wrapS", 10497), sampler.get("wrapT", 10497))
        mag_filter = sampler.get("magFilter", 9729)
        if not set(wrap) <= WRAP_MODES or mag_filter not in (9728, 9729):
            return SourceAppearance("unsupported texture sampler")
        image_index = texture["source"]
        face_uv = uv[mesh.faces]
        image = None
        if deferred_images is None:
            image = _embedded_rgb(header, binary, image_index, images, shared_rgb)
            if image is None:
                return SourceAppearance("unsupported embedded texture")
        elif image_index not in deferred_images:
            record = _record(header["images"], image_index)
            if record.get("uri") is not None or record.get("extensions"):
                return SourceAppearance("unsupported embedded texture")
            _, encoded = _view(header, binary, record["bufferView"])
            deferred_images[image_index] = encoded
        return SourceAppearance(
            "sampled opaque base colour texture",
            factor[:3],
            face_uv,
            image,
            wrap,
            mag_filter == 9728,
            vertex_rgb,
            image_index if deferred_images is not None else None,
        )
    except (
        AttributeError,
        KeyError,
        IndexError,
        OverflowError,
        TypeError,
        ValueError,
        OSError,
        Image.DecompressionBombError,
    ):
        return SourceAppearance("invalid or unreadable base colour data")


def load_source_appearance(glb: bytes, mesh: Any) -> SourceAppearance:
    """Incumbent colour evidence used by shell planning and offline experiments."""
    try:
        json_length, chunk_type = struct.unpack_from("<I4s", glb, 12)
        if chunk_type != b"JSON":
            return SourceAppearance("unsupported GLB header")
        header = json.loads(glb[20 : 20 + json_length])
        meshes = header["meshes"]
        instances = [node for node in header.get("nodes", []) if "mesh" in node]
        if len(meshes) != 1 or len(meshes[0]["primitives"]) != 1 or len(instances) != 1:
            return SourceAppearance("unsupported multiple primitives or instances")
        primitive = meshes[0]["primitives"][0]
        if "COLOR_0" in primitive["attributes"]:
            return SourceAppearance("unsupported vertex colour multiplier")
        if "material" not in primitive:
            return SourceAppearance("missing material")
        material = header["materials"][primitive["material"]]
        if material.get("alphaMode", "OPAQUE") != "OPAQUE" or material.get("extensions"):
            return SourceAppearance("unsupported alpha mode or material extension")
        pbr = material.get("pbrMetallicRoughness", {})
        factor = tuple(float(value) for value in pbr.get("baseColorFactor", (1, 1, 1, 1)))
        if len(factor) != 4 or not all(0 <= component <= 1 for component in factor):
            return SourceAppearance("invalid base colour factor")
        info = pbr.get("baseColorTexture")
        if info is None:
            if "baseColorFactor" in pbr:
                return SourceAppearance("missing texture; explicit base colour factor", factor[:3])
            return SourceAppearance("missing texture and explicit base colour")
        extensions = info.get("extensions", {})
        if extensions.keys() - {"KHR_texture_transform"}:
            return SourceAppearance("unsupported texture-info extension")
        transform = extensions.get("KHR_texture_transform", {})
        if transform.get("texCoord", info.get("texCoord", 0)) != 0:
            return SourceAppearance("unsupported texture coordinate set")
        texture = header["textures"][info["index"]]
        if texture.get("extensions"):
            return SourceAppearance("unsupported texture extension")
        image = getattr(getattr(mesh.visual, "material", None), "baseColorTexture", None)
        uv = np.array(getattr(mesh.visual, "uv", None), dtype=float, copy=True)
        if not isinstance(image, Image.Image) or uv.shape != (len(mesh.vertices), 2):
            return SourceAppearance("missing decoded texture or TEXCOORD_0")
        if image.width * image.height > MAX_TEXTURE_PIXELS:
            return SourceAppearance("texture pixel limit exceeded")
        # trimesh flips V for its UV convention. Restore glTF's top-left coordinates
        # before applying KHR_texture_transform: offset + rotation * scale * UV.
        uv[:, 1] = 1 - uv[:, 1]
        rotation = float(transform.get("rotation", 0))
        cos, sin = np.cos(rotation), np.sin(rotation)
        uv = (uv * transform.get("scale", (1, 1))) @ np.array(((cos, sin), (-sin, cos)))
        uv += transform.get("offset", (0, 0))
        if not np.all(np.isfinite(uv)):
            return SourceAppearance("non-finite texture coordinates")
        sampler_id = texture.get("sampler")
        sampler = header["samplers"][sampler_id] if sampler_id is not None else {}
        wrap = (sampler.get("wrapS", 10497), sampler.get("wrapT", 10497))
        mag_filter = sampler.get("magFilter", 9729)
        if not set(wrap) <= WRAP_MODES or mag_filter not in (9728, 9729):
            return SourceAppearance("unsupported texture sampler")
        return SourceAppearance(
            "sampled opaque base colour texture",
            factor[:3],
            uv[np.asarray(mesh.faces)],
            np.asarray(image.convert("RGB")),
            wrap,
            mag_filter == 9728,
        )
    except (KeyError, IndexError, TypeError, ValueError, OSError, struct.error):
        return SourceAppearance("invalid or unreadable base colour data")
