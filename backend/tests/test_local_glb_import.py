"""Validation and opt-in authorization tests for local-only GLB imports."""

import asyncio
import hashlib
import json
import os
import struct
from copy import deepcopy
from uuid import uuid4

import httpx
import pytest
import trimesh

from app.conversion.core import MAX_INPUT_BYTES
from app.core.config import Settings
from app.local_dev.blob import BROWSER_BLOB_URL
from app.local_dev.config import AUTH_URL
from app.local_dev.glb import validate_glb
from app.main import create_app

IMPORT_PATH = "/api/v1/local/glb-imports"


def _repack(source: bytes, edit) -> bytes:
    json_length = struct.unpack_from("<I", source, 12)[0]
    document = json.loads(source[20 : 20 + json_length])
    copy = deepcopy(document)
    edit(copy)
    metadata = json.dumps(copy).encode()
    metadata += b" " * (-len(metadata) % 4)
    binary = source[20 + json_length :]
    return (
        struct.pack("<4sII", b"glTF", 2, 20 + len(metadata) + len(binary))
        + struct.pack("<I4s", len(metadata), b"JSON")
        + metadata
        + binary
    )


@pytest.fixture
def glb() -> bytes:
    return trimesh.creation.box().export(file_type="glb")


def test_supported_glb_is_validated_without_running_converter(glb: bytes) -> None:
    validate_glb(glb)


@pytest.mark.parametrize(
    "edit",
    [
        lambda doc: doc["asset"].update(version="1.0"),
        lambda doc: doc["buffers"][0].update(uri="https://outside.invalid/resource.bin"),
        lambda doc: doc.update(images=[{"uri": "https://outside.invalid/skin.png"}]),
        lambda doc: doc.update(extensionsUsed=["KHR_draco_mesh_compression"]),
        lambda doc: doc["accessors"][0].update(count=999999999),
        lambda doc: doc["bufferViews"][0].update(byteOffset=999999999),
        lambda doc: doc["nodes"][0].update(children=[0]),
    ],
)
def test_rejects_external_and_unbounded_glb_metadata(glb: bytes, edit) -> None:
    with pytest.raises(ValueError):
        validate_glb(_repack(glb, edit))


def test_rejects_truncation_and_wrong_container_version(glb: bytes) -> None:
    with pytest.raises(ValueError):
        validate_glb(glb[:-1])
    with pytest.raises(ValueError):
        validate_glb(glb[:4] + struct.pack("<I", 1) + glb[8:])


def test_production_app_does_not_expose_local_import_even_with_local_app_env() -> None:
    paths = create_app(Settings(app_env="local", _env_file=None)).openapi()["paths"]
    assert IMPORT_PATH not in paths
    assert f"{IMPORT_PATH}/{{artifact_id}}/complete" not in paths


async def _owner(client: httpx.AsyncClient) -> dict[str, str]:
    response = await client.post(
        "/auth/v1/signup",
        json={"email": f"glb-test-{uuid4()}@example.com", "password": uuid4().hex},
    )
    assert response.status_code == 200
    return {"Authorization": "Bearer " + response.json()["access_token"]}


@pytest.mark.skipif(
    os.environ.get("ITL_RUN_LOCAL_WORKFLOW") != "1", reason="requires the isolated Compose stack"
)
async def test_glb_import_authorization_integrity_and_duplicate_finalization(glb: bytes) -> None:
    async with httpx.AsyncClient(base_url=AUTH_URL, timeout=20, trust_env=False) as client:
        owner = await _owner(client)
        other = await _owner(client)
        project = await client.post(
            "/api/v1/projects", headers=owner, json={"name": "GLB isolation test"}
        )
        assert project.status_code == 201
        project_id = project.json()["id"]
        payload = {
            "projectId": project_id,
            "sizeBytes": len(glb),
            "sha256": hashlib.sha256(glb).hexdigest(),
        }
        assert (await client.post(IMPORT_PATH, json=payload)).status_code == 401
        assert (await client.post(IMPORT_PATH, headers=other, json=payload)).status_code == 404
        assert (
            await client.post(
                IMPORT_PATH,
                headers=owner,
                json=payload | {"sizeBytes": MAX_INPUT_BYTES + 1},
            )
        ).status_code == 413

        async def initiate(content: bytes, sha256: str | None = None) -> dict[str, object]:
            response = await client.post(
                IMPORT_PATH,
                headers=owner,
                json=payload
                | {
                    "sizeBytes": len(content),
                    "sha256": sha256 or hashlib.sha256(content).hexdigest(),
                },
            )
            assert response.status_code == 201
            assert response.json()["uploadUrl"].startswith(BROWSER_BLOB_URL + "/")
            return response.json()

        async def put(pending, content: bytes) -> int:
            return (
                await client.put(
                    pending["uploadUrl"],
                    content=content,
                    headers=pending["requiredHeaders"],
                )
            ).status_code

        pending = await initiate(glb)
        complete = f"{IMPORT_PATH}/{pending['uploadId']}/complete"
        read = f"/api/v1/artifacts/{pending['uploadId']}/read-url"
        assert (await client.post(complete, headers=owner)).status_code == 409
        assert (await client.post(complete, headers=other)).status_code == 404
        assert (await client.get(read, headers=owner)).status_code == 409
        assert await put(pending, glb) == 201
        # The production photo finalizer cannot make a local GLB ready.
        photo_path = f"/api/v1/uploads/{pending['uploadId']}/complete"
        assert (await client.post(photo_path, headers=owner)).status_code == 404
        first, second = await asyncio.gather(
            client.post(complete, headers=owner), client.post(complete, headers=owner)
        )
        assert first.status_code == second.status_code == 200
        assert first.json() == second.json()
        assert await put(pending, b"overwrite") in {403, 409, 412}
        assert (await client.get(read, headers=other)).status_code == 404
        signed = await client.get(read, headers=owner)
        assert signed.status_code == 200 and signed.headers["cache-control"] == "no-store"
        assert (await client.get(signed.json()["url"])).content == glb

        for content, checksum in ((glb, "0" * 64), (b"malformed GLB", None)):
            invalid = await initiate(content, checksum)
            assert await put(invalid, content) == 201
            path = f"{IMPORT_PATH}/{invalid['uploadId']}/complete"
            assert (await client.post(path, headers=owner)).status_code == 422
            read_invalid = f"/api/v1/artifacts/{invalid['uploadId']}/read-url"
            assert (await client.get(read_invalid, headers=owner)).status_code == 409

        project_response = await client.get(f"/api/v1/projects/{project_id}", headers=owner)
        overview = project_response.json()
        assert overview["sourceModelArtifactId"] == pending["uploadId"]
        assert overview["status"] == "model_ready" and overview["latestReconstruction"] is None
        assert "latestConversion" not in overview
