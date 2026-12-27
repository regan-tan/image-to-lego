"""Validate a bounded, self-contained GLB before a local browser can open it."""

import json
import struct
from enum import StrEnum
from io import BytesIO
from math import isfinite
from typing import cast

from PIL import Image

from app.conversion.core import MAX_INPUT_BYTES

MAX_METADATA_BYTES = 256 * 1024
MAX_RECORDS = 2048
MAX_TEXTURE_PIXELS = 32 * 1024 * 1024
MAX_ACCESSOR_ELEMENTS = 8 * 1024 * 1024
COMPONENT_BYTES = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
COMPONENT_COUNTS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
UNLIT = "KHR_materials_unlit"
TEXTURE_TRANSFORM = "KHR_texture_transform"
SHEEN = "KHR_materials_sheen"
VARIANTS = "KHR_materials_variants"
SUPPORTED_REQUIRED_EXTENSIONS = {UNLIT, TEXTURE_TRANSFORM}
REVIEWED_OPTIONAL_EXTENSIONS = {SHEEN, VARIANTS}
ADMITTED_EXTENSIONS = SUPPORTED_REQUIRED_EXTENSIONS | REVIEWED_OPTIONAL_EXTENSIONS
MATERIAL_PATH = ("materials", None)
PRIMITIVE_PATH = ("meshes", None, "primitives", None)
SHEEN_TEXTURE_FIELDS = ("sheenColorTexture", "sheenRoughnessTexture")
TEXTURE_INFO_PATHS = (
    {MATERIAL_PATH + (field,) for field in ("normalTexture", "occlusionTexture", "emissiveTexture")}
    | {
        MATERIAL_PATH + ("pbrMetallicRoughness", field)
        for field in ("baseColorTexture", "metallicRoughnessTexture")
    }
    | {MATERIAL_PATH + ("extensions", SHEEN, field) for field in SHEEN_TEXTURE_FIELDS}
)


class GlbImportIssue(StrEnum):
    INVALID_GLB = "invalid_glb"
    UNSUPPORTED_EXTENSIONS = "unsupported_extensions"
    EXTERNAL_RESOURCES = "external_resources"
    RESOURCE_LIMIT = "resource_limit"
    INTEGRITY_FAILURE = "integrity_failure"


class GlbValidationError(ValueError):
    def __init__(self, issue: GlbImportIssue, message: str) -> None:
        super().__init__(message)
        self.issue = issue


def _object(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        raise ValueError("Expected a GLB metadata object.")
    return cast(dict[str, object], value)


def _records(document: dict[str, object], field: str) -> list[dict[str, object]]:
    entries = document.get(field, [])
    if not isinstance(entries, list):
        raise ValueError("Expected a GLB metadata array.")
    if len(entries) > MAX_RECORDS:
        raise GlbValidationError(GlbImportIssue.RESOURCE_LIMIT, "Too many GLB metadata records.")
    return [_object(entry) for entry in entries]


def _integer(value: object) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError("Invalid GLB metadata integer.")
    return value


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("GLB JSON contains duplicate properties.")
    return result


def _extension_names(document: dict[str, object], field: str) -> set[str]:
    if field not in document:
        return set()
    names = document[field]
    if not isinstance(names, list) or not names:
        raise ValueError("Invalid GLB extension declaration.")
    if any(not isinstance(name, str) or not name.strip() for name in names):
        raise ValueError("Invalid GLB extension name.")
    result = set(names)
    if len(result) != len(names):
        raise ValueError("Duplicate GLB extension name.")
    return result


def _extension_fields(payload: dict[str, object], *fields: str) -> None:
    if "uri" in payload:
        raise GlbValidationError(GlbImportIssue.EXTERNAL_RESOURCES, "GLB URI is forbidden.")
    if payload.keys() - {"extensions", "extras", *fields}:
        raise ValueError("Unexpected GLB extension property.")


def _validate_sheen(payload: dict[str, object], texture_count: int) -> None:
    _extension_fields(payload, "sheenColorFactor", "sheenRoughnessFactor", *SHEEN_TEXTURE_FIELDS)
    color = payload.get("sheenColorFactor", [0, 0, 0])
    if not isinstance(color, list) or len(color) != 3:
        raise ValueError("Invalid GLB sheen color.")
    for factor in (*color, payload.get("sheenRoughnessFactor", 0)):
        if type(factor) not in (int, float) or not 0 <= factor <= 1:
            raise ValueError("Invalid GLB sheen factor.")
    for field in SHEEN_TEXTURE_FIELDS:
        if field in payload:
            info = _object(payload[field])
            _extension_fields(info, "index", "texCoord")
            if _integer(info.get("index")) >= texture_count:
                raise ValueError("GLB sheen texture does not exist.")
            _integer(info.get("texCoord", 0))


def _validate_texture_transform(payload: dict[str, object]) -> None:
    _extension_fields(payload, "offset", "scale", "rotation", "texCoord")
    for field in ("offset", "scale"):
        if field in payload:
            vector = payload[field]
            if not isinstance(vector, list) or len(vector) != 2:
                raise ValueError("Invalid GLB texture transform vector.")
            if any(type(value) not in (int, float) or not isfinite(value) for value in vector):
                raise ValueError("Invalid GLB texture transform value.")
    rotation = payload.get("rotation", 0)
    if (
        not isinstance(rotation, (int, float))
        or isinstance(rotation, bool)
        or not isfinite(rotation)
    ):
        raise ValueError("Invalid GLB texture rotation.")
    _integer(payload.get("texCoord", 0))


def _validate_extensions(document: dict[str, object]) -> None:
    used = _extension_names(document, "extensionsUsed")
    required = _extension_names(document, "extensionsRequired")
    if not required <= used:
        raise ValueError("Required GLB extensions must also be declared as used.")
    if required - SUPPORTED_REQUIRED_EXTENSIONS or used - ADMITTED_EXTENSIONS:
        raise GlbValidationError(
            GlbImportIssue.UNSUPPORTED_EXTENSIONS, "Unsupported GLB extensions."
        )

    materials = _records(document, "materials")
    textures = _records(document, "textures")
    variant_count = 0
    root_extensions = _object(document.get("extensions", {}))
    if VARIANTS in root_extensions:
        payload = _object(root_extensions[VARIANTS])
        _extension_fields(payload, "variants")
        variants = _records(payload, "variants")
        if not variants:
            raise ValueError("GLB variants must define at least one variant.")
        for variant in variants:
            _extension_fields(variant, "name")
            if not isinstance(variant.get("name"), str):
                raise ValueError("GLB variants must have names.")
        variant_count = len(variants)

    # Check extension objects even when a loader would ignore them or their declaration.
    # Extras are opaque application data. None represents an element of an array.
    def visit(value: object, path: tuple[str | None, ...]) -> None:
        if isinstance(value, list):
            for entry in value:
                visit(entry, (*path, None))
            return
        if not isinstance(value, dict):
            return
        extensions = _object(value.get("extensions", {}))
        for name, body in extensions.items():
            if name not in ADMITTED_EXTENSIONS:
                raise GlbValidationError(
                    GlbImportIssue.UNSUPPORTED_EXTENSIONS, "Unsupported GLB extension object."
                )
            if name not in used:
                raise ValueError("GLB extension object is missing its declaration.")
            payload = _object(body)
            if name == SHEEN and path == MATERIAL_PATH:
                if UNLIT in extensions:
                    raise ValueError("GLB sheen cannot be combined with an unlit material.")
                _validate_sheen(payload, len(textures))
            elif name == VARIANTS and path == PRIMITIVE_PATH:
                _extension_fields(payload, "mappings")
                mappings = _records(payload, "mappings")
                if not mappings:
                    raise ValueError("GLB variant mappings must not be empty.")
                mapped: set[int] = set()
                for mapping in mappings:
                    _extension_fields(mapping, "material", "variants")
                    if _integer(mapping.get("material")) >= len(materials):
                        raise ValueError("GLB variant material does not exist.")
                    indices = mapping.get("variants")
                    if not isinstance(indices, list) or not indices or len(indices) > variant_count:
                        raise ValueError("Invalid GLB variant indices.")
                    for index in indices:
                        index = _integer(index)
                        if index >= variant_count or index in mapped:
                            raise ValueError("GLB variant index is missing or repeated.")
                        mapped.add(index)
            elif name == TEXTURE_TRANSFORM and path in TEXTURE_INFO_PATHS:
                _validate_texture_transform(payload)
            elif name == UNLIT and path == MATERIAL_PATH:
                _extension_fields(payload)
            elif not (name == VARIANTS and not path):
                raise ValueError("GLB extension is in an invalid location.")
        for key, entry in value.items():
            if key != "extras":
                visit(entry, (*path, key))

    visit(document, ())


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
    if len(content) > MAX_INPUT_BYTES:
        raise GlbValidationError(GlbImportIssue.RESOURCE_LIMIT, "GLB file exceeds the size limit.")
    if len(content) < 28:
        raise ValueError("GLB file is too short.")
    if struct.unpack_from("<4sII", content) != (b"glTF", 2, len(content)):
        raise ValueError("The file must have a GLB v2 header and matching length.")

    json_bytes, json_type = struct.unpack_from("<I4s", content, 12)
    binary_header = 20 + json_bytes
    if json_type != b"JSON" or not json_bytes or json_bytes % 4 or binary_header + 8 > len(content):
        raise ValueError("GLB JSON chunk is invalid.")
    if json_bytes > MAX_METADATA_BYTES:
        raise GlbValidationError(GlbImportIssue.RESOURCE_LIMIT, "GLB JSON chunk is too large.")
    bin_bytes, bin_type = struct.unpack_from("<I4s", content, binary_header)
    binary_start = binary_header + 8
    if bin_type != b"BIN\x00" or bin_bytes % 4 or binary_start + bin_bytes != len(content):
        raise ValueError("GLB must contain a single embedded binary chunk.")

    try:
        document = _object(
            json.loads(content[20:binary_header].decode("utf-8"), object_pairs_hook=_unique_object)
        )
        _validate_extensions(document)
    except RecursionError as error:
        raise GlbValidationError(
            GlbImportIssue.RESOURCE_LIMIT, "GLB metadata is too deep."
        ) from error
    except (UnicodeError, OverflowError) as error:
        raise ValueError("GLB JSON metadata is invalid.") from error
    asset = _object(document.get("asset"))
    if asset.get("version") != "2.0" or asset.get("minVersion", "2.0") != "2.0":
        raise ValueError("GLB must declare glTF 2.0.")
    if not _records(document, "meshes") or document.get("skins") or document.get("animations"):
        raise ValueError("Import a static GLB containing a mesh.")

    buffers = _records(document, "buffers")
    if any("uri" in buffer for buffer in buffers):
        raise GlbValidationError(GlbImportIssue.EXTERNAL_RESOURCES, "GLB buffer URI is forbidden.")
    if len(buffers) != 1:
        raise ValueError("GLB must declare one embedded buffer.")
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
        if element_count > MAX_ACCESSOR_ELEMENTS:
            raise GlbValidationError(
                GlbImportIssue.RESOURCE_LIMIT, "Too many GLB accessor elements."
            )
        if stride < element_bytes or end > _integer(view.get("byteLength")):
            raise ValueError("GLB accessors exceed the supported buffer bounds.")

    texture_pixels = 0
    images = _records(document, "images")
    for texture_record in _records(document, "textures"):
        if _integer(texture_record.get("source")) >= len(images):
            raise ValueError("GLB texture source image does not exist.")
    for image in images:
        if "uri" in image:
            raise GlbValidationError(
                GlbImportIssue.EXTERNAL_RESOURCES, "GLB image URI is forbidden."
            )
        if image.get("mimeType") not in ("image/png", "image/jpeg"):
            raise ValueError("Use embedded PNG or JPEG textures.")
        view_index = _integer(image.get("bufferView"))
        if view_index >= len(views):
            raise ValueError("GLB image buffer view does not exist.")
        view = views[view_index]
        start = binary_start + _integer(view.get("byteOffset", 0))
        end = start + _integer(view.get("byteLength"))
        with Image.open(BytesIO(content[start:end]), formats=["PNG", "JPEG"]) as texture:
            texture_pixels += texture.width * texture.height
            if texture_pixels > MAX_TEXTURE_PIXELS:
                raise GlbValidationError(
                    GlbImportIssue.RESOURCE_LIMIT, "Too many GLB texture pixels."
                )
            if (
                not texture.width
                or not texture.height
                or texture.get_format_mimetype() != image["mimeType"]
                or getattr(texture, "is_animated", False)
            ):
                raise ValueError("GLB textures must match their declared type and be static.")
    _validate_nodes(document)
