"""Run the isolated conversion worker or bounded outbox dispatcher."""

import argparse
import asyncio
import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

from sqlalchemy import URL, text
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine

from app.core.config import Settings
from app.local_dev.blob import AzuriteBlobStorage
from app.local_dev.config import (
    CONVERSION_LOGIN,
    DATABASE_HOST,
    DATABASE_NAME,
    DISPATCHER_LOGIN,
    LOCAL_CONVERSION_SOURCE_KINDS,
    reject_external_configuration,
)
from app.local_dev.queue import LocalDelivery, PostgresConversionQueue, PostgresConversionReceiver
from app.outbox.dispatcher import (
    OutboxDispatcherConfig,
    PublicationNotAttemptedError,
    SubmissionOutboxClaim,
    SubmissionOutboxDispatcher,
)
from app.outbox.sqlalchemy import SqlAlchemySubmissionOutboxRepository
from app.providers.conversion_queue import CONVERSION_MESSAGE_VERSION
from app.workers.conversion_worker import DeadLetterReceiver, run_conversion_loop

DISPATCH_INTERVAL_SECONDS = 1
logger = logging.getLogger(__name__)


class LocalSubmissionTransport:
    def __init__(self, queue: PostgresConversionQueue) -> None:
        self._queue = queue

    async def publish(self, claim: SubmissionOutboxClaim) -> None:
        if (
            claim.message_type != "conversion_job"
            or claim.schema_version != CONVERSION_MESSAGE_VERSION
        ):
            raise PublicationNotAttemptedError("The local dispatcher accepts only conversion jobs.")
        await self._queue.enqueue(job_id=claim.job_id, owner_id=claim.owner_id)


@asynccontextmanager
async def verified_engine(login: str, password_name: str) -> AsyncIterator[AsyncEngine]:
    url = URL.create(
        "postgresql+asyncpg",
        username=login,
        password=os.environ[password_name],
        host=DATABASE_HOST,
        database=DATABASE_NAME,
    )
    engine = create_async_engine(url, pool_pre_ping=True, pool_size=2, max_overflow=0)
    try:
        async with engine.connect() as connection:
            marker = await connection.scalar(text("SELECT id FROM local_development.marker"))
            if marker != os.environ["ITL_DB_MARKER"]:
                raise RuntimeError("Local database marker does not match.")
        yield engine
    finally:
        await engine.dispose()


async def run_worker(settings: Settings) -> None:
    async with verified_engine(CONVERSION_LOGIN, "ITL_CONVERSION_PASSWORD") as engine:
        storage = AzuriteBlobStorage(os.environ["ITL_BLOB_KEY"])

        @asynccontextmanager
        async def dead_letters() -> AsyncIterator[DeadLetterReceiver[LocalDelivery]]:
            yield PostgresConversionReceiver(engine, dead_letters=True)

        try:
            await run_conversion_loop(
                settings,
                async_sessionmaker(engine, expire_on_commit=False),
                storage,
                PostgresConversionQueue(engine),
                PostgresConversionReceiver(engine),
                dead_letters,
                source_kinds=LOCAL_CONVERSION_SOURCE_KINDS,
            )
        finally:
            await storage.close()


async def run_dispatcher(settings: Settings) -> None:
    async with verified_engine(DISPATCHER_LOGIN, "ITL_DISPATCHER_PASSWORD") as engine:
        repository = SqlAlchemySubmissionOutboxRepository(
            async_sessionmaker(engine, expire_on_commit=False)
        )
        await repository.validate_access()
        dispatcher = SubmissionOutboxDispatcher(
            repository,
            LocalSubmissionTransport(PostgresConversionQueue(engine)),
            OutboxDispatcherConfig(
                claim_lease_seconds=settings.outbox_dispatcher_claim_lease_seconds,
                known_failure_retry_delay=timedelta(
                    seconds=settings.outbox_dispatcher_known_failure_retry_seconds
                ),
            ),
        )
        while True:
            try:
                async with asyncio.timeout(settings.outbox_dispatcher_max_runtime_seconds):
                    result = await dispatcher.run_once(
                        dispatcher_id=uuid4(), max_messages=settings.outbox_dispatcher_max_messages
                    )
                    if result.uncertain_count:
                        logger.warning("Local outbox publications require reconciliation.")
            except TimeoutError:
                logger.warning("Local outbox batch reached its configured time limit.")
            await asyncio.sleep(DISPATCH_INTERVAL_SECONDS)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("service", choices=["worker", "dispatcher"])
    arguments = parser.parse_args()
    reject_external_configuration()
    if Path(".env").exists():
        raise RuntimeError("Local processes require a working directory without a .env file.")
    settings = Settings(_env_file=None, app_env="local")  # type: ignore[call-arg]
    logging.basicConfig(level=logging.INFO)
    logging.getLogger("azure.core.pipeline.policies.http_logging_policy").setLevel(logging.WARNING)
    asyncio.run(run_worker(settings) if arguments.service == "worker" else run_dispatcher(settings))


if __name__ == "__main__":
    main()
