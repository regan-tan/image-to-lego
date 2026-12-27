"""Authenticated local-only metadata and validation for direct GLB imports."""

import asyncio
import hashlib
import math
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Response, status
from PIL import Image
from pydantic import BaseModel, ConfigDict, Field

from app.api.dependencies import CurrentOwnerId
from app.api.v1.uploads import (
    BlobStorageDependency,
    CompleteUploadResponse,
    CreateUploadResponse,
)
from app.conversion.core import MAX_INPUT_BYTES
from app.core.auth import SettingsDependency
from app.core.database import DatabaseSession
from app.domain.artifacts import ArtifactStatus
from app.local_dev.config import IMPORTED_MODEL_KIND
from app.local_dev.glb import GlbImportIssue, GlbValidationError, validate_glb
from app.providers.blob_storage import BlobStorageError
from app.repositories.sqlalchemy_uploads import SqlAlchemyUploadRepository
from app.repositories.uploads import PendingUploadRejection

GLB_MIME = "model/gltf-binary"
router = APIRouter(prefix="/api/v1/local/glb-imports", tags=["local GLB imports"])


class CreateGlbImport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project_id: UUID = Field(alias="projectId")
    size_bytes: int = Field(alias="sizeBytes", strict=True, gt=0)
    sha256: str = Field(pattern=r"^[0-9a-fA-F]{64}$")


@router.post("", response_model=CreateUploadResponse, status_code=status.HTTP_201_CREATED)
async def create_glb_import(
    request: CreateGlbImport,
    owner_id: CurrentOwnerId,
    session: DatabaseSession,
    storage: BlobStorageDependency,
    settings: SettingsDependency,
    response: Response,
) -> CreateUploadResponse:
    if request.size_bytes > MAX_INPUT_BYTES:
        raise HTTPException(413, detail={"code": GlbImportIssue.RESOURCE_LIMIT})
    now = datetime.now(UTC)
    lifetime = timedelta(minutes=settings.upload_sas_lifetime_minutes)
    expires_at = now + lifetime
    quota_window = timedelta(hours=settings.upload_quota_window_hours)
    artifact_id = uuid4()
    blob_name = f"projects/{request.project_id}/imports/{artifact_id}/model.glb"
    sha256 = request.sha256.lower()
    pending = await SqlAlchemyUploadRepository(
        session, upload_kind=IMPORTED_MODEL_KIND
    ).create_pending(
        artifact_id=artifact_id,
        owner_id=owner_id,
        project_id=request.project_id,
        blob_name=blob_name,
        mime_type=GLB_MIME,
        size_bytes=request.size_bytes,
        sha256=sha256,
        expires_at=expires_at,
        quota_started_at=now - quota_window,
        quota_window=quota_window,
        quota_limit=settings.upload_quota_limit,
    )
    if pending.rejection is PendingUploadRejection.PROJECT_NOT_FOUND:
        raise HTTPException(404, "The project does not exist.")
    if pending.rejection is PendingUploadRejection.QUOTA_EXCEEDED:
        retry_seconds = max(1, math.ceil(((pending.retry_at or now) - now).total_seconds()))
        raise HTTPException(
            429,
            "The rolling GLB import limit has been reached.",
            headers={"Retry-After": str(retry_seconds)},
        )
    if pending.artifact is None:
        raise RuntimeError("The import repository returned no pending artifact.")

    try:
        url = await storage.create_upload_url(blob_name=blob_name, expires_at=expires_at)
    except BlobStorageError as error:
        raise HTTPException(503, "Local file storage is temporarily unavailable.") from error
    response.headers["Cache-Control"] = "no-store"
    return CreateUploadResponse(
        upload_id=artifact_id,
        project_id=request.project_id,
        status="pending",
        upload_url=url,
        upload_url_expires_at=expires_at.isoformat(),
        required_headers={
            "x-ms-blob-type": "BlockBlob",
            "Content-Type": GLB_MIME,
            "x-ms-meta-sha256": sha256,
            "If-None-Match": "*",
        },
    )


@router.post("/{artifact_id}/complete", response_model=CompleteUploadResponse)
async def complete_glb_import(
    artifact_id: UUID,
    owner_id: CurrentOwnerId,
    session: DatabaseSession,
    storage: BlobStorageDependency,
) -> CompleteUploadResponse:
    repository = SqlAlchemyUploadRepository(session, upload_kind=IMPORTED_MODEL_KIND)
    artifact = await repository.get_for_owner(artifact_id=artifact_id, owner_id=owner_id)
    if artifact is None or artifact.kind != IMPORTED_MODEL_KIND:
        raise HTTPException(404, "The GLB import does not exist.")
    result = CompleteUploadResponse(
        upload_id=artifact_id, project_id=artifact.project_id, status="ready"
    )
    if artifact.status is ArtifactStatus.READY:
        return result
    if artifact.expires_at is None or artifact.expires_at <= datetime.now(UTC):
        raise HTTPException(409, "The GLB import has expired. Start a new import.")

    try:
        properties = await storage.get_properties(blob_name=artifact.blob_name)
        if properties is None:
            raise HTTPException(409, "Upload the GLB before completing the import.")
        if (
            properties.size_bytes != artifact.size_bytes
            or properties.content_type != GLB_MIME
            or properties.sha256 != artifact.sha256
            or not 0 < artifact.size_bytes <= MAX_INPUT_BYTES
        ):
            raise HTTPException(422, detail={"code": GlbImportIssue.INTEGRITY_FAILURE})
        content = await storage.download_bounded(
            blob_name=artifact.blob_name, max_bytes=artifact.size_bytes
        )
    except BlobStorageError as error:
        raise HTTPException(503, "Local file storage is temporarily unavailable.") from error

    if (
        len(content) != artifact.size_bytes
        or hashlib.sha256(content).hexdigest() != artifact.sha256
    ):
        raise HTTPException(422, detail={"code": GlbImportIssue.INTEGRITY_FAILURE})
    try:
        await asyncio.to_thread(validate_glb, content)
    except GlbValidationError as error:
        raise HTTPException(422, detail={"code": error.issue}) from error
    except Image.DecompressionBombError as error:
        raise HTTPException(422, detail={"code": GlbImportIssue.RESOURCE_LIMIT}) from error
    except (ValueError, OSError, SyntaxError) as error:
        raise HTTPException(422, detail={"code": GlbImportIssue.INVALID_GLB}) from error

    ready = await repository.mark_ready(
        artifact_id=artifact_id, owner_id=owner_id, require_unexpired=True
    )
    if ready is None:
        raise HTTPException(409, "The GLB import is no longer pending.")
    return result
