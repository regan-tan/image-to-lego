"""Entry point used exclusively by the isolated Compose API."""

import json
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import FastAPI
from sqlalchemy import URL, text
from sqlalchemy.ext.asyncio import create_async_engine

from app.api.v1.conversions import get_conversion_repository
from app.api.v1.projects import get_project_repository
from app.core.config import Settings
from app.core.database import DatabaseSession
from app.local_dev.blob import AzuriteBlobStorage
from app.local_dev.config import (
    API_LOGIN,
    AUTH_URL,
    BROWSER_ORIGINS,
    DATABASE_HOST,
    DATABASE_NAME,
    EXPECTED_PUBLIC_KEY,
    IMPORTED_MODEL_KIND,
    LOCAL_CONVERSION_SOURCE_KINDS,
    reject_external_configuration,
)
from app.local_dev.imports import router as import_router
from app.repositories.sqlalchemy_conversion import SqlAlchemyConversionRepository
from app.repositories.sqlalchemy_projects import SqlAlchemyProjectRepository
from app.services.artifacts import DOWNLOAD_FILE_NAMES_BY_KIND

# The API login allows three connections. Leave one for explicit local checks.
API_POOL_SIZE = 2


def create_local_app() -> FastAPI:
    reject_external_configuration()
    if Path(".env").exists():
        raise RuntimeError("The local API requires a working directory without a .env file.")
    # Import only after rejecting inherited hosted settings.
    from app.main import create_app

    database_url = URL.create(
        "postgresql+asyncpg",
        username=API_LOGIN,
        password=os.environ["ITL_API_PASSWORD"],
        host=DATABASE_HOST,
        database=DATABASE_NAME,
    )
    application = create_app(
        Settings(
            _env_file=None,  # type: ignore[call-arg]
            app_env="local",
            database_url=database_url.render_as_string(hide_password=False),
            supabase_url=AUTH_URL,
            supabase_jwt_audience="authenticated",
            reconstruction_submissions_enabled=False,
            cors_origins=BROWSER_ORIGINS,
        ),
        blob_storage=AzuriteBlobStorage(os.environ["ITL_BLOB_KEY"]),
        database_engine=create_async_engine(
            database_url, pool_pre_ping=True, pool_size=API_POOL_SIZE, max_overflow=0
        ),
    )

    def local_conversions(session: DatabaseSession) -> SqlAlchemyConversionRepository:
        return SqlAlchemyConversionRepository(session, source_kinds=LOCAL_CONVERSION_SOURCE_KINDS)

    def local_projects(session: DatabaseSession) -> SqlAlchemyProjectRepository:
        return SqlAlchemyProjectRepository(session, source_model_kind=IMPORTED_MODEL_KIND)

    application.dependency_overrides[get_conversion_repository] = local_conversions
    application.dependency_overrides[get_project_repository] = local_projects
    application.state.artifact_download_names = DOWNLOAD_FILE_NAMES_BY_KIND | {
        IMPORTED_MODEL_KIND: "imported-model"
    }
    application.include_router(import_router)
    lifespan = application.router.lifespan_context

    @asynccontextmanager
    async def verified_lifespan(app: FastAPI) -> AsyncIterator[None]:
        async with lifespan(app):
            try:
                async with app.state.session_factory() as session:
                    marker = await session.scalar(text("select id from local_development.marker"))
                async with httpx.AsyncClient(timeout=5, trust_env=False) as client:
                    response = await client.get(f"{AUTH_URL}/auth/v1/.well-known/jwks.json")
                    response.raise_for_status()
                expected_key = json.loads(os.environ[EXPECTED_PUBLIC_KEY])
                keys = response.json()["keys"]
                if keys != [expected_key] or marker != os.environ["ITL_DB_MARKER"]:
                    raise ValueError("Local database marker or Auth signing key differs.")
            except Exception as error:
                raise RuntimeError(
                    f"Local database/Auth identity checks failed ({type(error).__name__})."
                ) from None
            yield

    application.router.lifespan_context = verified_lifespan
    return application
