from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from app.api.dependencies import CurrentOwnerId
from app.core.database import DatabaseSession
from app.core.errors import ApplicationError
from app.domain.jobs import JobStatusRecord, ReconstructionJob
from app.outbox.auto_dispatch import schedule_auto_dispatch
from app.repositories.jobs import JobRepository
from app.repositories.reconstruction import ReconstructionRepository
from app.repositories.sqlalchemy_jobs import SqlAlchemyJobRepository
from app.repositories.sqlalchemy_reconstruction import SqlAlchemyReconstructionRepository
from app.services.reconstruction import ReconstructionInitiationService

router = APIRouter(tags=["reconstructions"])


class CreateReconstructionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    project_id: UUID = Field(alias="projectId")
    source_artifact_id: UUID = Field(alias="sourceArtifactId")


class ReconstructionResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    job_id: UUID = Field(serialization_alias="jobId")
    project_id: UUID = Field(serialization_alias="projectId")
    type: Literal["reconstruction"]
    status: Literal["queued", "running", "succeeded", "failed", "canceled"]


class JobResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    job_id: UUID = Field(serialization_alias="jobId")
    project_id: UUID = Field(serialization_alias="projectId")
    type: Literal["reconstruction", "conversion"]
    status: Literal["queued", "running", "succeeded", "failed", "canceled"]
    output_artifact_id: UUID | None = Field(serialization_alias="outputArtifactId")
    error_code: str | None = Field(serialization_alias="errorCode")
    error_message: str | None = Field(serialization_alias="errorMessage")
    created_at: datetime = Field(serialization_alias="createdAt")
    updated_at: datetime = Field(serialization_alias="updatedAt")


def get_reconstruction_repository(
    request: Request, session: DatabaseSession
) -> ReconstructionRepository:
    del request
    return SqlAlchemyReconstructionRepository(session)


def get_job_repository(session: DatabaseSession) -> JobRepository:
    return SqlAlchemyJobRepository(session)


ReconstructionRepositoryDependency = Annotated[
    ReconstructionRepository,
    Depends(get_reconstruction_repository),
]
JobRepositoryDependency = Annotated[JobRepository, Depends(get_job_repository)]
IdempotencyKey = Annotated[str | None, Header(alias="Idempotency-Key")]


@router.post("/reconstructions", response_model=ReconstructionResponse)
async def create_reconstruction(
    request: CreateReconstructionRequest,
    http_request: Request,
    background_tasks: BackgroundTasks,
    owner_id: CurrentOwnerId,
    idempotency_key: IdempotencyKey,
    repository: ReconstructionRepositoryDependency,
) -> JSONResponse:
    settings = http_request.app.state.settings
    if not (settings.job_submissions_enabled and settings.reconstruction_submissions_enabled):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Job submissions are temporarily paused.",
        )
    if idempotency_key is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Idempotency-Key is required.",
        )
    try:
        reconstruction, created = await ReconstructionInitiationService(
            repository=repository,
        ).initiate(
            owner_id=owner_id,
            project_id=request.project_id,
            source_artifact_id=request.source_artifact_id,
            idempotency_key=idempotency_key,
        )
    except ApplicationError as error:
        raise _http_error(error) from error
    if created:
        schedule_auto_dispatch(background_tasks, http_request.app.state.settings)
    return JSONResponse(
        status_code=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        content=_reconstruction_response(reconstruction).model_dump(mode="json", by_alias=True),
    )


@router.get("/jobs/{job_id}", response_model=JobResponse)
async def get_job(
    job_id: UUID,
    owner_id: CurrentOwnerId,
    repository: JobRepositoryDependency,
) -> JobResponse:
    job_status = await repository.get_for_owner(job_id=job_id, owner_id=owner_id)
    if job_status is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="The job does not exist.")
    return _job_response(job_status)


def _reconstruction_response(reconstruction: ReconstructionJob) -> ReconstructionResponse:
    return ReconstructionResponse(
        job_id=reconstruction.job.id,
        project_id=reconstruction.job.project_id,
        type="reconstruction",
        status=reconstruction.job.status.value,
    )


def _job_response(job_status: JobStatusRecord) -> JobResponse:
    return JobResponse(
        job_id=job_status.job.id,
        project_id=job_status.job.project_id,
        type=job_status.job.type.value,
        status=job_status.job.status.value,
        output_artifact_id=job_status.output_artifact_id,
        error_code=job_status.job.error_code,
        error_message=job_status.job.error_message,
        created_at=job_status.job.created_at,
        updated_at=job_status.job.updated_at,
    )


def _http_error(error: ApplicationError) -> HTTPException:
    if error.code == "reconstruction_source_not_found":
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=error.message)
    if error.code in {
        "reconstruction_source_not_ready",
        "idempotency_conflict",
    }:
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=error.message)
    if error.code == "insufficient_credits":
        return HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=error.message)
    if error.code in {"concurrent_limit", "rolling_limit"}:
        return HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=error.message)
    if error.code == "release_draining":
        return HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=error.message)
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=error.message)
