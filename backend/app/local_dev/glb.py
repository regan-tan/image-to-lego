"""Validate a bounded, self-contained GLB before a local browser can open it."""

import json
import struct
from io import BytesIO
from typing import cast

from PIL import Image

from app.conversion.core import MAX_INPUT_BYTES

MAX_METADATA_BYTES = 256 * 1024
MAX_RECORDS = 2048
MAX_TEXTURE_PIXELS = 32 * 1024 * 1024
MAX_ACCESSOR_ELEMENTS = 8 * 1024 * 1024
COMPONENT_BYTES = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
COMPONENT_COUNTS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
SUPPORTED_EXTENSIONS = {"KHR_materials_unlit", "KHR_texture_transform"}


def _object(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        raise ValueError("Expected a GLB metadata object.")
    return cast(dict[str, object], value)


def _records(document: dict[str, object], field: str) -> list[dict[str, object]]:
    entries = document.get(field, [])
    if not isinstance(entries, list) or len(entries) > MAX_RECORDS:
        raise ValueError("GLB metadata exceeds the supported structure.")
    return [_object(entry) for entry in entries]


def _integer(value: object) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError("Invalid GLB metadata integer.")
    return value


def _validate_nodes(document: dict[str, object]) -> None:
    nodes = _records(document, "nodes")
    parents: dict[int, int] = {}
    for parent, node in enumerate(nodes):
        children = node.get("children", [])
        if not isinstance(children, list):
            raise ValueError("Invalid GLB scene hierarchy.")
        for child in children:
            index = _integer(child)
            if index >= len(nodes) or index in parents:
                raise ValueError("Invalid GLB scene hierarchy.")
            parents[index] = parent

    # Bound scene nesting as well as rejecting cycles in the node forest.
    max_depth = 64
    for index in range(len(nodes)):
        for _ in range(max_depth):
            if index not in parents:
                break
            index = parents[index]
        else:
            raise ValueError("GLB scene hierarchy is cyclic or too deep.")


def validate_glb(content: bytes) -> None:
    if not 28 <= len(content) <= MAX_INPUT_BYTES:
        raise ValueError("GLB file is outside the supported size bounds.")
    if struct.unpack_from("<4sII", content) != (b"glTF", 2, len(content)):
        raise ValueError("The file must have a GLB v2 header and matching length.")

    json_bytes, json_type = struct.unpack_from("<I4s", content, 12)
    binary_header = 20 + json_bytes
    if (
        json_type != b"JSON"
        or not 0 < json_bytes <= MAX_METADATA_BYTES
        or json_bytes % 4
        or binary_header + 8 > len(content)
    ):
        raise ValueError("GLB JSON metadata is invalid or too large.")
    bin_bytes, bin_type = struct.unpack_from("<I4s", content, binary_header)
    binary_start = binary_header + 8
    if bin_type != b"BIN\x00" or bin_bytes % 4 or binary_start + bin_bytes != len(content):
        raise ValueError("GLB must contain a single embedded binary chunk.")

    try:
        document = _object(json.loads(content[20:binary_header].decode("utf-8")))
    except (RecursionError, UnicodeError) as error:
        raise ValueError("GLB JSON metadata is invalid.") from error
    asset = _object(document.get("asset"))
    if asset.get("version") != "2.0" or asset.get("minVersion", "2.0") != "2.0":
        raise ValueError("GLB must declare glTF 2.0.")
    for field in ("extensionsUsed", "extensionsRequired"):
        extensions = document.get(field, [])
        if not isinstance(extensions, list) or any(
            not isinstance(extension, str) or extension not in SUPPORTED_EXTENSIONS
            for extension in extensions
        ):
            raise ValueError("GLB requires unsupported extensions.")
    if not _records(document, "meshes") or document.get("skins") or document.get("animations"):
        raise ValueError("Import a static GLB containing a mesh.")

    buffers = _records(document, "buffers")
    if len(buffers) != 1 or "uri" in buffers[0]:
        raise ValueError("External buffers and buffer URIs are unsupported.")
    declared_bytes = _integer(buffers[0].get("byteLength"))
    if not 0 <= bin_bytes - declared_bytes <= 3:
        raise ValueError("GLB buffer length does not match the binary chunk.")

    views = _records(document, "bufferViews")
    for view in views:
        start = _integer(view.get("byteOffset", 0))
        length = _integer(view.get("byteLength"))
        if _integer(view.get("buffer")) != 0 or start + length > declared_bytes:
            raise ValueError("GLB buffer view lies outside the binary chunk.")

    element_count = 0
    for accessor in _records(document, "accessors"):
        if "sparse" in accessor:
            raise ValueError("Sparse GLB accessors are unsupported.")
        view_index = _integer(accessor.get("bufferView"))
        count = _integer(accessor.get("count"))
        component_type = _integer(accessor.get("componentType"))
        shape = accessor.get("type")
        if not isinstance(shape, str) or shape not in COMPONENT_COUNTS:
            raise ValueError("Unsupported GLB accessor shape.")
        if not count or view_index >= len(views) or component_type not in COMPONENT_BYTES:
            raise ValueError("Invalid GLB accessor metadata.")
        components = COMPONENT_COUNTS[shape]
        element_count += count * components
        view = views[view_index]
        element_bytes = components * COMPONENT_BYTES[component_type]
        stride = _integer(view.get("byteStride", element_bytes))
        offset = _integer(accessor.get("byteOffset", 0))
        end = offset + (count - 1) * stride + element_bytes
        if (
            element_count > MAX_ACCESSOR_ELEMENTS
            or stride < element_bytes
            or end > _integer(view.get("byteLength"))
        ):
            raise ValueError("GLB accessors exceed the supported buffer bounds.")

    texture_pixels = 0
    for image in _records(document, "images"):
        if "uri" in image or image.get("mimeType") not in ("image/png", "image/jpeg"):
            raise ValueError("Use embedded PNG or JPEG textures without image URIs.")
        view_index = _integer(image.get("bufferView"))
        if view_index >= len(views):
            raise ValueError("GLB image buffer view does not exist.")
        view = views[view_index]
        start = binary_start + _integer(view.get("byteOffset", 0))
        end = start + _integer(view.get("byteLength"))
        with Image.open(BytesIO(content[start:end]), formats=["PNG", "JPEG"]) as texture:
            texture_pixels += texture.width * texture.height
            if (
                texture_pixels > MAX_TEXTURE_PIXELS
                or not texture.width
                or not texture.height
                or texture.get_format_mimetype() != image["mimeType"]
                or getattr(texture, "is_animated", False)
            ):
                raise ValueError("GLB textures exceed the supported bounds.")
    _validate_nodes(document)
