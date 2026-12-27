from datetime import datetime
from typing import cast
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.engine import RowMapping
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import set_database_owner
from app.domain.jobs import JobStatus
from app.domain.projects import (
    Project,
    ProjectConversion,
    ProjectDeletion,
    ProjectLegoModel,
    ProjectOverview,
    ProjectReconstruction,
    ProjectSourceImage,
)

# One row per project with its latest ready source image and the latest reconstruction started
# from that image. LATERAL joins keep this a single query for the whole list (no N+1 queries) and
# use the existing (project_id, kind, created_at) and (project_id, created_at) indexes.
_PROJECT_OVERVIEW_SELECT = """
    select
        p.id, p.owner_id, p.name, p.created_at, p.updated_at,
        source_image.id as source_image_id,
        source_image.mime_type as source_image_mime_type,
        source_image.size_bytes as source_image_size_bytes,
        source_image.created_at as source_image_created_at,
        reconstruction.id as reconstruction_job_id,
        reconstruction.status as reconstruction_status,
        reconstruction.output_artifact_id as reconstruction_output_artifact_id,
        reconstruction.error_code as reconstruction_error_code,
        reconstruction.error_message as reconstruction_error_message,
        reconstruction.created_at as reconstruction_created_at,
        reconstruction.updated_at as reconstruction_updated_at,
        lego_model.id as lego_model_id,
        source_model.id as source_model_id,
        conversion.id as conversion_job_id,
        conversion.status as conversion_status,
        conversion.output_artifact_id as conversion_output_artifact_id,
        conversion.error_code as conversion_error_code,
        conversion.error_message as conversion_error_message
    from public.projects p
    left join lateral (
        select a.id, a.mime_type, a.size_bytes, a.created_at
        from public.artifacts a
        where a.project_id = p.id
          and a.kind = 'source_image'
          and a.status = 'ready'
        order by a.created_at desc, a.id desc
        limit 1
    ) source_image on true
    left join lateral (
        select
            j.id, j.status, j.error_code, j.error_message, j.created_at, j.updated_at,
            output.id as output_artifact_id
        from public.jobs j
        join public.reconstruction_runs r on r.job_id = j.id
        left join public.artifacts output
          on output.producer_job_id = j.id and output.kind = 'reconstructed_model'
        where j.project_id = p.id
          and j.type = 'reconstruction'
          and r.input_artifact_id = source_image.id
        order by j.created_at desc, j.id desc
        limit 1
    ) reconstruction on true
    left join lateral (
        select a.id
        from public.artifacts a
        where a.project_id = p.id and a.kind = :source_model_kind and a.status = 'ready'
        order by a.created_at desc, a.id desc
        limit 1
    ) source_model on true
    left join lateral (
        select j.id, j.status, j.error_code, j.error_message, output.id as output_artifact_id
        from public.jobs j
        join public.conversion_runs r on r.job_id = j.id
        left join public.artifacts output
          on output.producer_job_id = j.id and output.kind = 'lego_model'
         and output.status = 'ready'
        where j.project_id = p.id and j.type = 'conversion'
          and r.source_artifact_id = source_model.id
        order by (j.status in ('queued', 'running')) desc, j.created_at desc, j.id desc
        limit 1
    ) conversion on true
    left join lateral (
        select a.id
        from public.artifacts a
        join public.jobs j on j.id = a.producer_job_id
        where a.project_id = p.id
          and (source_model.id is null or exists (
              select from public.conversion_runs r
              where r.job_id = j.id and r.source_artifact_id = source_model.id
          ))
          and a.kind = 'lego_model'
          and a.status = 'ready'
          and j.type = 'conversion'
          and j.status = 'succeeded'
        order by a.created_at desc, a.id desc
        limit 1
    ) lego_model on true
"""


class SqlAlchemyProjectRepository:
    def __init__(self, session: AsyncSession, *, source_model_kind: str | None = None) -> None:
        self._session = session
        self._source_model_kind = source_model_kind

    async def create(self, *, owner_id: UUID, name: str) -> Project:
        async with self._session.begin():
            await set_database_owner(self._session, owner_id)
            result = await self._session.execute(
                text(
                    """
                    insert into public.projects (owner_id, name)
                    values (:owner_id, :name)
                    returning id, owner_id, name, created_at, updated_at
                    """
                ),
                {"owner_id": owner_id, "name": name},
            )
        return _project_from_row(result.mappings().one())

    async def get_for_owner(self, *, project_id: UUID, owner_id: UUID) -> Project | None:
        async with self._session.begin():
            await set_database_owner(self._session, owner_id)
            result = await self._session.execute(
                text(
                    """
                    select id, owner_id, name, created_at, updated_at
                    from public.projects
                    where id = :project_id and owner_id = :owner_id
                    """
                ),
                {"project_id": project_id, "owner_id": owner_id},
            )
        row = result.mappings().one_or_none()
        return _project_from_row(row) if row is not None else None

    async def get_overview_for_owner(
        self,
        *,
        project_id: UUID,
        owner_id: UUID,
    ) -> ProjectOverview | None:
        async with self._session.begin():
            await set_database_owner(self._session, owner_id)
            result = await self._session.execute(
                text(
                    _PROJECT_OVERVIEW_SELECT
                    + " where p.id = :project_id and p.owner_id = :owner_id"
                ),
                {
                    "project_id": project_id,
                    "owner_id": owner_id,
                    "source_model_kind": self._source_model_kind,
                },
            )
        row = result.mappings().one_or_none()
        return _overview_from_row(row) if row is not None else None

    async def list_overviews_for_owner(self, *, owner_id: UUID) -> list[ProjectOverview]:
        async with self._session.begin():
            await set_database_owner(self._session, owner_id)
            result = await self._session.execute(
                text(
                    _PROJECT_OVERVIEW_SELECT
                    + " where p.owner_id = :owner_id order by p.updated_at desc, p.id desc"
                ),
                {"owner_id": owner_id, "source_model_kind": self._source_model_kind},
            )
        return [_overview_from_row(row) for row in result.mappings()]

    async def delete_for_owner(self, *, project_id: UUID, owner_id: UUID) -> ProjectDeletion:
        async with self._session.begin():
            await set_database_owner(self._session, owner_id)
            # Locking the project row first blocks a concurrent job insert (its foreign-key check
            # needs a key-share lock on this row), so no job can be queued between the active-job
            # check and the delete.
            locked = await self._session.execute(
                text(
                    """
                    select id from public.projects
                    where id = :project_id and owner_id = :owner_id
                    for update
                    """
                ),
                {"project_id": project_id, "owner_id": owner_id},
            )
            if locked.one_or_none() is None:
                return ProjectDeletion.NOT_FOUND

            active_job = await self._session.execute(
                text(
                    """
                    select 1 from public.jobs
                    where project_id = :project_id and status in ('queued', 'running')
                    limit 1
                    """
                ),
                {"project_id": project_id},
            )
            if active_job.one_or_none() is not None:
                return ProjectDeletion.HAS_ACTIVE_JOBS

            # Jobs, run rows, and artifact rows go with the project through ON DELETE CASCADE.
            # Blob files are left for the Blob sweep (app.workers.blob_sweep).
            await self._session.execute(
                text("delete from public.projects where id = :project_id"),
                {"project_id": project_id},
            )
        return ProjectDeletion.DELETED

    async def existing_project_ids(self, *, candidate_ids: list[UUID]) -> set[UUID]:
        async with self._session.begin():
            result = await self._session.execute(
                text("select public.existing_project_ids(:candidate_ids) as id"),
                {"candidate_ids": candidate_ids},
            )
        return {cast(UUID, row["id"]) for row in result.mappings()}


def _project_from_row(row: RowMapping) -> Project:
    return Project(
        id=cast(UUID, row["id"]),
        owner_id=cast(UUID, row["owner_id"]),
        name=cast(str, row["name"]),
        created_at=cast(datetime, row["created_at"]),
        updated_at=cast(datetime, row["updated_at"]),
    )


def _overview_from_row(row: RowMapping) -> ProjectOverview:
    source_image = None
    if row["source_image_id"] is not None:
        source_image = ProjectSourceImage(
            artifact_id=cast(UUID, row["source_image_id"]),
            mime_type=cast(str, row["source_image_mime_type"]),
            size_bytes=cast(int, row["source_image_size_bytes"]),
            created_at=cast(datetime, row["source_image_created_at"]),
        )
    reconstruction = None
    if row["reconstruction_job_id"] is not None:
        reconstruction = ProjectReconstruction(
            job_id=cast(UUID, row["reconstruction_job_id"]),
            status=JobStatus(cast(str, row["reconstruction_status"])),
            output_artifact_id=cast(UUID | None, row["reconstruction_output_artifact_id"]),
            error_code=cast(str | None, row["reconstruction_error_code"]),
            error_message=cast(str | None, row["reconstruction_error_message"]),
            created_at=cast(datetime, row["reconstruction_created_at"]),
            updated_at=cast(datetime, row["reconstruction_updated_at"]),
        )
    latest_lego_model = None
    if row["lego_model_id"] is not None:
        latest_lego_model = ProjectLegoModel(artifact_id=cast(UUID, row["lego_model_id"]))
    latest_conversion = None
    if row["conversion_job_id"] is not None:
        latest_conversion = ProjectConversion(
            job_id=cast(UUID, row["conversion_job_id"]),
            status=JobStatus(cast(str, row["conversion_status"])),
            output_artifact_id=cast(UUID | None, row["conversion_output_artifact_id"]),
            error_code=cast(str | None, row["conversion_error_code"]),
            error_message=cast(str | None, row["conversion_error_message"]),
        )
    return ProjectOverview(
        project=_project_from_row(row),
        source_image=source_image,
        reconstruction=reconstruction,
        latest_lego_model=latest_lego_model,
        source_model_artifact_id=cast(UUID | None, row["source_model_id"]),
        latest_conversion=latest_conversion,
    )
