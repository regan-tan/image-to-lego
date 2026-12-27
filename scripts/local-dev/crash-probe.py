"""Subprocess crash points for the opt-in local reliability tests."""

import os
import sys

from app.local_dev.jobs import LocalSubmissionTransport, main
from app.outbox.sqlalchemy import SqlAlchemySubmissionOutboxRepository
from app.repositories.sqlalchemy_conversion import SqlAlchemyConversionRepository
from app.workers.conversion_worker import ConversionExecutionGate

CRASH = 73


async def crash(*args, **kwargs):
    os._exit(CRASH)


async def crash_after_claim(self, *args, **kwargs):
    await claim(self, *args, **kwargs)
    os._exit(CRASH)


async def crash_during_conversion(self, _operation):
    # The worker already owns an attempt and has verified the source bytes.
    await execute(self, lambda: os._exit(CRASH))


phase = sys.argv.pop(1)
if phase == "before_send_started":
    claim = SqlAlchemySubmissionOutboxRepository.claim
    SqlAlchemySubmissionOutboxRepository.claim = crash_after_claim
elif phase == "before_publish":
    LocalSubmissionTransport.publish = crash
elif phase == "after_publish":
    SqlAlchemySubmissionOutboxRepository.record_delivered = crash
elif phase == "during_processing":
    execute = ConversionExecutionGate.run
    ConversionExecutionGate.run = crash_during_conversion
elif phase == "after_artifact":
    SqlAlchemyConversionRepository.finalize_success = crash
else:
    raise ValueError("Unknown crash point.")
main()
