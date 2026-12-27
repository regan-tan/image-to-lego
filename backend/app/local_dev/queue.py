"""Durable conversion deliveries for the isolated PostgreSQL stack."""

import asyncio
import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import partial
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from app.providers.conversion_queue import CONVERSION_MESSAGE_VERSION, ConversionQueueError
from app.workers.message_lock import (
    DeliveryError,
    DeliveryLockLost,
    LockFailureCallback,
    LockRenewal,
)

LOCK_SECONDS = 30
RENEWAL_SECONDS = 10
MAX_DELIVERIES = 10
IDLE_POLL_SECONDS = 0.25

CLAIM = text("""
    WITH candidate AS (
        SELECT id FROM local_queue.conversion_messages
        WHERE completed_at IS NULL
          AND (dead_lettered_at IS NOT NULL) = :dead_letters
          AND available_at <= clock_timestamp()
          AND (locked_until IS NULL OR locked_until <= clock_timestamp())
        ORDER BY available_at, id
        LIMIT 1
        FOR UPDATE SKIP LOCKED
    )
    UPDATE local_queue.conversion_messages AS message
    SET claim_token = :token,
        locked_until = clock_timestamp() + :duration,
        delivery_count = delivery_count + CASE WHEN :dead_letters THEN 0 ELSE 1 END
    FROM candidate
    WHERE message.id = candidate.id
    RETURNING message.id, body, delivery_count
""")

CURRENT_CLAIM = """
    WHERE id = :id AND claim_token = :token AND locked_until > clock_timestamp()
"""


@dataclass(frozen=True, slots=True)
class LocalDelivery:
    id: UUID
    token: UUID
    body: tuple[bytes, ...]
    delivery_count: int


class PostgresConversionQueue:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def enqueue(self, *, job_id: UUID, owner_id: UUID) -> None:
        await self._publish(job_id, owner_id, None)

    async def schedule(self, *, job_id: UUID, owner_id: UUID, scheduled_for: datetime) -> None:
        if scheduled_for.utcoffset() is None:
            raise ValueError("Scheduled delivery requires a timezone-aware timestamp.")
        await self._publish(job_id, owner_id, scheduled_for)

    async def _publish(self, job_id: UUID, owner_id: UUID, scheduled_for: datetime | None) -> None:
        body = json.dumps(
            {
                "messageVersion": CONVERSION_MESSAGE_VERSION,
                "jobId": str(job_id),
                "ownerId": str(owner_id),
            }
        ).encode()
        try:
            async with self._engine.begin() as connection:
                await connection.execute(
                    text("""
                        INSERT INTO local_queue.conversion_messages (body, available_at)
                        VALUES (:body, coalesce(cast(:scheduled AS timestamptz), clock_timestamp()))
                    """),
                    {"body": body, "scheduled": scheduled_for},
                )
        except SQLAlchemyError as error:
            raise ConversionQueueError("Local conversion publication did not confirm.") from error


class PostgresConversionReceiver:
    def __init__(self, engine: AsyncEngine, *, dead_letters: bool = False) -> None:
        self._engine = engine
        self._dead_letters = dead_letters

    async def receive_messages(
        self, *, max_wait_time: int, max_message_count: int = 1
    ) -> list[LocalDelivery]:
        if max_message_count != 1:
            raise ValueError("The local conversion receiver supports one delivery at a time.")
        loop = asyncio.get_running_loop()
        deadline = loop.time() + max_wait_time
        while True:
            message = await self._claim()
            if message is not None:
                if self._dead_letters or message.delivery_count <= MAX_DELIVERIES:
                    return [message]
                await self.dead_letter_message(
                    message,
                    reason="max_delivery_count_exceeded",
                    error_description="The local conversion delivery exhausted its retry limit.",
                )
            remaining = deadline - loop.time()
            if remaining <= 0:
                return []
            await asyncio.sleep(min(remaining, IDLE_POLL_SECONDS))

    async def _claim(self) -> LocalDelivery | None:
        token = uuid4()
        async with self._engine.begin() as connection:
            result = await connection.execute(
                CLAIM,
                {
                    "token": token,
                    "duration": timedelta(seconds=LOCK_SECONDS),
                    "dead_letters": self._dead_letters,
                },
            )
            row = result.one_or_none()
            if row is None:
                return None
            return LocalDelivery(row.id, token, (row.body,), row.delivery_count)

    async def _update_claim(
        self, message: LocalDelivery, assignment: str, **values: object
    ) -> None:
        try:
            async with self._engine.begin() as connection:
                result = await connection.execute(
                    # Assignments are fixed SQL from the operations below.
                    text(
                        "UPDATE local_queue.conversion_messages SET " + assignment + CURRENT_CLAIM
                    ),
                    {"id": message.id, "token": message.token, **values},
                )
                if result.rowcount != 1:
                    raise DeliveryLockLost("The local queue claim is no longer current.")
        except SQLAlchemyError as error:
            raise DeliveryError("The local queue could not confirm a delivery update.") from error

    async def complete_message(self, message: LocalDelivery) -> None:
        await self._update_claim(
            message, "completed_at = clock_timestamp(), claim_token = NULL, locked_until = NULL"
        )

    async def abandon_message(self, message: LocalDelivery) -> None:
        await self._update_claim(message, "claim_token = NULL, locked_until = NULL")

    async def dead_letter_message(
        self, message: LocalDelivery, *, reason: str, error_description: str
    ) -> None:
        await self._update_claim(
            message,
            """dead_lettered_at = clock_timestamp(), dead_letter_reason = :reason,
               dead_letter_description = :description, claim_token = NULL, locked_until = NULL""",
            reason=reason,
            description=error_description,
        )

    async def renew_message_lock(self, message: LocalDelivery) -> None:
        await self._update_claim(
            message,
            "locked_until = clock_timestamp() + :duration",
            duration=timedelta(seconds=LOCK_SECONDS),
        )

    def renewal(self, message: LocalDelivery) -> LockRenewal:
        return partial(self._renewal, message)

    @asynccontextmanager
    async def _renewal(
        self, message: LocalDelivery, duration: timedelta, on_failure: LockFailureCallback
    ) -> AsyncIterator[None]:
        async def renew_until_finished() -> None:
            try:
                while True:
                    await asyncio.sleep(min(RENEWAL_SECONDS, duration.total_seconds()))
                    await self.renew_message_lock(message)
            except DeliveryError as error:
                await on_failure(error)

        task = asyncio.create_task(renew_until_finished())
        try:
            yield
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
