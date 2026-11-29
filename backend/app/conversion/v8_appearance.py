"""Base colour sampling for the offline V8 inspection path."""

import json
import struct
from dataclasses import dataclass
from typing import Any

import numpy as np
from PIL import Image

MAX_TEXTURE_PIXELS = 4_194_304
WRAP_MODES = {33071, 33648, 10497}  # clamp, mirrored repeat, repeat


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


def load_source_appearance(glb: bytes, mesh: Any) -> SourceAppearance:
    """Use trimesh UV/image data, with material and sampler settings from the GLB."""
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
