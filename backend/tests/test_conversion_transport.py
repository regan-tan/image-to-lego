"""Conversion transport behavior at the Azure SDK boundary."""

import json
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from azure.servicebus.exceptions import ServiceBusError

from app.providers.conversion_queue import AzureServiceBusConversionQueue, ConversionQueueError
from app.workers.conversion_worker import ServiceBusConversionReceiver


async def test_service_bus_conversion_publish_and_schedule_preserve_message_contract():
    client = MagicMock()
    sender = AsyncMock()
    client.get_queue_sender.return_value.__aenter__.return_value = sender
    queue = AzureServiceBusConversionQueue(
        namespace="unused", queue_name="conversion", client=client
    )
    job_id, owner_id = uuid4(), uuid4()
    scheduled_at = datetime.now(UTC)

    await queue.enqueue(job_id=job_id, owner_id=owner_id)
    await queue.schedule(job_id=job_id, owner_id=owner_id, scheduled_for=scheduled_at)

    sent = sender.send_messages.await_args.args[0]
    scheduled = sender.schedule_messages.await_args.args[0]
    assert sender.schedule_messages.await_args.kwargs == {"schedule_time_utc": scheduled_at}
    for message in (sent, scheduled):
        assert message.content_type == "application/json"
        assert json.loads(b"".join(message.body)) == {
            "jobId": str(job_id),
            "ownerId": str(owner_id),
            "messageVersion": 1,
        }
    assert all(
        call.kwargs == {"queue_name": "conversion"}
        for call in client.get_queue_sender.call_args_list
    )

    sender.schedule_messages.side_effect = ServiceBusError("unconfirmed")
    with pytest.raises(ConversionQueueError):
        await queue.schedule(job_id=job_id, owner_id=owner_id, scheduled_for=scheduled_at)


async def test_service_bus_conversion_receive_and_settle_use_original_message():
    sdk = AsyncMock()
    message = object()
    sdk.receive_messages.return_value = [message]
    receiver = ServiceBusConversionReceiver(sdk)

    assert await receiver.receive_messages(max_wait_time=5) == [message]
    sdk.receive_messages.assert_awaited_once_with(max_message_count=1, max_wait_time=5)
    await receiver.complete_message(message)
    sdk.complete_message.assert_awaited_once_with(message)
    await receiver.abandon_message(message)
    sdk.abandon_message.assert_awaited_once_with(message)
    await receiver.dead_letter_message(message, reason="malformed", error_description="invalid")
    sdk.dead_letter_message.assert_awaited_once_with(
        message, reason="malformed", error_description="invalid"
    )
