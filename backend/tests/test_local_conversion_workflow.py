"""Opt-in workflow checks against the marked Compose stack and saved BoomBox control."""

import asyncio
import hashlib
import json
import os
import subprocess
import time
from collections import Counter
from uuid import UUID, uuid4

import httpx
import pytest

from app.local_dev.blob import BROWSER_BLOB_URL, AzuriteBlobStorage
from app.local_dev.config import AUTH_URL
from app.local_dev.tools import ROOT, local_database, read_credentials

pytestmark = pytest.mark.skipif(
    os.environ.get("ITL_RUN_LOCAL_WORKFLOW") != "1", reason="requires the isolated Compose stack"
)
SOURCE = ROOT / "artifacts/catalog-expansion/milestone-11a/inputs/BoomBox.glb"
BASELINE = ROOT / "artifacts/high-fidelity-integration"


async def _headers(client: httpx.AsyncClient) -> tuple[dict[str, str], UUID]:
    response = await client.post(
        "/auth/v1/signup",
        json={"email": f"m2-{uuid4()}@example.com", "password": uuid4().hex},
    )
    assert response.status_code == 200
    session = response.json()
    return {"Authorization": f"Bearer {session['access_token']}"}, UUID(session["user"]["id"])


async def _fixture(client, headers, admin, storage, content):
    project = await client.post("/api/v1/projects", json={"name": "M2 workflow"}, headers=headers)
    assert project.status_code == 201
    project_id = UUID(project.json()["id"])
    source_id = uuid4()
    blob_name = f"projects/{project_id}/reconstructions/{source_id}/source.glb"
    sha256 = hashlib.sha256(content).hexdigest()
    assert await storage.upload_generated_artifact(
        blob_name=blob_name, content=content, mime_type="model/gltf-binary", sha256=sha256
    )
    await admin.execute(
        """insert into public.artifacts
           (id, project_id, kind, blob_name, mime_type, size_bytes, sha256, status)
           values ($1, $2, 'reconstructed_model', $3, 'model/gltf-binary', $4, $5, 'ready')""",
        source_id,
        project_id,
        blob_name,
        len(content),
        sha256,
    )
    return {"projectId": str(project_id), "sourceArtifactId": str(source_id), "upAxis": "y"}


async def _submit(client, headers, request, key):
    return await client.post(
        "/api/v1/conversions", json=request, headers=headers | {"Idempotency-Key": key}
    )


async def _terminal(client, headers, job_id):
    async with asyncio.timeout(600):
        while True:
            status = await client.get(f"/api/v1/jobs/{job_id}", headers=headers)
            assert status.status_code == 200
            job = status.json()
            if job["status"] in {"succeeded", "failed", "canceled"}:
                return job
            await asyncio.sleep(0.5)


@pytest.mark.parametrize(
    ("mode", "request_settings"),
    [
        ("standard", {"algorithmVersion": "surface-grid-v4", "targetParts": 300}),
        (
            "high-fidelity",
            {
                "algorithmVersion": "geometry-first-v8-high-fidelity",
                "targetParts": 2500,
                "maxParts": 2500,
            },
        ),
        ("invalid", {"algorithmVersion": "surface-grid-v4", "targetParts": 300}),
    ],
)
async def test_authenticated_local_conversion(mode, request_settings):
    env = read_credentials()
    admin = await local_database("supabase_admin", env["ITL_DB_PASSWORD"])
    storage = AzuriteBlobStorage(env["ITL_BLOB_KEY"], account_url=BROWSER_BLOB_URL)
    try:
        assert (
            await admin.fetchval("select id from local_development.marker") == env["ITL_DB_MARKER"]
        )
        async with httpx.AsyncClient(base_url=AUTH_URL, timeout=20, trust_env=False) as client:
            headers, owner_id = await _headers(client)
            other, _ = await _headers(client)
            fixture = await _fixture(
                client,
                headers,
                admin,
                storage,
                b"invalid GLB" if mode == "invalid" else SOURCE.read_bytes(),
            )
            request = fixture | request_settings
            key = uuid4().hex
            start = time.monotonic()
            first, second = await asyncio.gather(
                _submit(client, headers, request, key), _submit(client, headers, request, key)
            )
            assert sorted([first.status_code, second.status_code]) == [200, 201], (
                first.status_code,
                second.status_code,
            )
            job_id = UUID(first.json()["jobId"])
            assert first.json()["jobId"] == second.json()["jobId"]
            conflict = await _submit(client, headers, request | {"upAxis": "z"}, key)
            assert conflict.status_code == 409
            disabled = await client.post(
                "/api/v1/reconstructions",
                json={name: fixture[name] for name in ("projectId", "sourceArtifactId")},
                headers=headers | {"Idempotency-Key": key},
            )
            assert disabled.status_code == 503
            terminal = await _terminal(client, headers, job_id)
            print(f"{mode}: {terminal['status']}, end-to-end {time.monotonic() - start:.2f} s")
            ledger = await admin.fetch(
                "select kind from public.credit_transactions where job_id = $1 order by kind",
                job_id,
            )
            assert (
                await admin.fetchval(
                    """select count(*) from public.jobs j
                   join public.projects p on j.project_id = p.id
                   where p.owner_id = $1 and (j.type = 'reconstruction' or
                   j.provider_job_id is not null)""",
                    owner_id,
                )
                == 0
            )
            await _eventually(
                lambda: admin.fetchval(
                    "select status from public.submission_outbox where job_id = $1", job_id
                ),
                lambda status: status == "delivered",
            )
            artifact_rows = await admin.fetch(
                """select id, sha256 from public.artifacts where project_id = $1
                   and kind = 'lego_model'""",
                UUID(fixture["projectId"]),
            )
            if mode == "invalid":
                assert terminal["status"] == "failed"
                assert terminal["errorCode"] == "conversion_failed"
                assert (
                    terminal["errorMessage"]
                    == "The reconstructed model could not be converted to LEGO."
                )
                assert terminal["outputArtifactId"] is None
                assert not artifact_rows
                assert [row["kind"] for row in ledger] == ["job_charge", "job_refund"]
                return
            assert terminal["status"] == "succeeded", terminal["errorCode"]
            assert [row["kind"] for row in ledger] == ["job_charge"]
            assert len(artifact_rows) == 1
            artifact_id = terminal["outputArtifactId"]
            assert artifact_rows[0]["id"] == UUID(artifact_id)
            path = f"/api/v1/artifacts/{artifact_id}/read-url"
            assert (await client.get(path, headers=other)).status_code == 404
            read_url = await client.get(path, headers=headers)
            assert read_url.status_code == 200
            url = read_url.json()["url"]
            assert url.startswith(BROWSER_BLOB_URL + "/")
            response = await client.get(url)
            assert response.status_code == 200
            content = response.content
            sha256 = hashlib.sha256(content).hexdigest()
            assert artifact_rows[0]["sha256"] == sha256
            baseline = (BASELINE / mode / "lego-model.json").read_bytes()
            model, expected = json.loads(content), json.loads(baseline)
            differences = [
                key for key in model.keys() | expected.keys() if model.get(key) != expected.get(key)
            ]
            print(f"{mode}: canonical SHA-256 {sha256}, baseline differences {sorted(differences)}")
            assert model["partCount"] == len(model["placements"]) > 0
            assert model["metadata"]["sourceSha256"] == expected["metadata"]["sourceSha256"]
            assert model["metadata"]["algorithmVersion"] == request_settings["algorithmVersion"]
            assert model["metadata"]["targetParts"] == request_settings["targetParts"]
            expected_indices = list(range(model["partCount"]))
            for steps in (model["instructionSteps"], model["instructionGuide"]["steps"]):
                assert sorted(index for step in steps for index in step["placementIndices"]) == (
                    expected_indices
                )
            assert len(await _queue_rows(admin, job_id)) == 1
            worker_interval = await admin.fetchval(
                """select extract(epoch from (jobs.updated_at - messages.available_at))
                   from public.jobs join local_queue.conversion_messages as messages
                     on convert_from(messages.body, 'UTF8')::jsonb ->> 'jobId' = jobs.id::text
                   where jobs.id = $1""",
                job_id,
            )

            def inventory(assembly):
                return Counter(
                    (placement["partId"], placement.get("colorId"))
                    for placement in assembly["placements"]
                )

            print(
                f"{mode}: pieces {model['partCount']} vs {expected['partCount']}, "
                f"baseline SHA-256 {hashlib.sha256(baseline).hexdigest()}, "
                f"inventory equal: {inventory(model) == inventory(expected)}, "
                f"queue-to-terminal {worker_interval:.2f} s"
            )
            evidence = ROOT / ".local-dev" / "milestone-2"
            evidence.mkdir(exist_ok=True)
            (evidence / f"{mode}-{job_id}.json").write_bytes(content)
    finally:
        await storage.close()
        await admin.close()


def _run_local_command(command, *, label, seconds, expected=0, env=None):
    print(f"Starting {label} (deadline {seconds}s).", flush=True)
    # On Windows, launcher descendants can inherit pipe handles. File-backed
    # output lets the timeout return even if a descendant still has them open.
    log = ROOT / ".local-dev" / f"crash-recovery-{uuid4().hex}.log"
    with log.open("xb") as output:
        try:
            result = subprocess.run(
                command, cwd=ROOT, env=env, stdout=output, stderr=output, timeout=seconds
            )
        except subprocess.TimeoutExpired:
            pytest.fail(f"{label} exceeded {seconds}s. Subprocess output: {log.name}")
    assert result.returncode == expected, (
        f"{label} exited {result.returncode}, expected {expected}. Subprocess output: {log.name}"
    )
    print(f"Finished {label} (exit {result.returncode}, output {log.name}).", flush=True)


def _compose(*arguments, expected=0):
    _run_local_command(
        [
            "docker",
            "--context",
            "desktop-linux",
            "compose",
            "--env-file",
            ".local-dev/runtime.env",
            "-f",
            "scripts/local-dev/compose.yaml",
            *arguments,
        ],
        label=f"Compose {' '.join(arguments[:2])}",
        seconds=120,
        expected=expected,
    )


async def _queue_rows(admin, job_id):
    return await admin.fetch(
        """select id, claim_token, delivery_count, completed_at, dead_letter_reason
           from local_queue.conversion_messages
           where convert_from(body, 'UTF8')::jsonb ->> 'jobId' = $1""",
        str(job_id),
    )


async def _eventually(get_value, predicate, *, seconds=70):
    async with asyncio.timeout(seconds):
        while True:
            value = await get_value()
            if predicate(value):
                return value
            await asyncio.sleep(0.25)


@pytest.mark.skipif(
    os.environ.get("ITL_RUN_LOCAL_FAILURES") != "1", reason="restarts the dedicated Compose stack"
)
@pytest.mark.parametrize(
    ("scenario", "seconds"),
    [
        pytest.param("queue_fencing", 300, id="queue_fencing"),
        pytest.param("before_send_started", 480, id="before_send_started"),
        pytest.param("before_publish", 240, id="before_publish"),
        pytest.param("after_publish", 240, id="after_publish"),
        pytest.param("during_processing", 240, id="during_processing"),
        pytest.param("after_artifact", 240, id="after_artifact"),
        pytest.param("retry_exhaustion", 240, id="retry_exhaustion"),
    ],
)
async def test_local_queue_and_crash_recovery(scenario, seconds):
    async with asyncio.timeout(seconds):
        await _check_recovery_scenario(scenario)


async def _check_recovery_scenario(scenario):
    from datetime import UTC, datetime, timedelta

    from sqlalchemy import URL
    from sqlalchemy.ext.asyncio import create_async_engine

    from app.local_dev.config import CONVERSION_LOGIN, DATABASE_LOOPBACK_PORT, DISPATCHER_LOGIN
    from app.local_dev.queue import (
        MAX_DELIVERIES,
        PostgresConversionQueue,
        PostgresConversionReceiver,
    )
    from app.workers.message_lock import DeliveryLockLost

    env = read_credentials()
    admin = await local_database("supabase_admin", env["ITL_DB_PASSWORD"])
    storage = AzuriteBlobStorage(env["ITL_BLOB_KEY"], account_url=BROWSER_BLOB_URL)
    dispatcher_url = URL.create(
        "postgresql+asyncpg",
        DISPATCHER_LOGIN,
        env["ITL_DISPATCHER_PASSWORD"],
        "127.0.0.1",
        DATABASE_LOOPBACK_PORT,
        "postgres",
    )
    worker_url = dispatcher_url.set(
        username=CONVERSION_LOGIN, password=env["ITL_CONVERSION_PASSWORD"]
    )
    publisher = create_async_engine(dispatcher_url, pool_pre_ping=True)
    consumer = create_async_engine(worker_url, pool_pre_ping=True)
    assert await admin.fetchval("select id from local_development.marker") == env["ITL_DB_MARKER"]
    job_id = None

    def crash_at(phase, service):
        probe = ROOT / "scripts/local-dev/crash-probe.py"
        print(f"Injecting crash at {phase} in {service}.", flush=True)
        _compose(
            "run",
            "--no-deps",
            "--rm",
            "-T",
            "--volume",
            f"{probe}:/app/crash-probe.py:ro",
            "--entrypoint",
            "/app/.venv/bin/python",
            service,
            "/app/crash-probe.py",
            phase,
            "worker" if service == "conversion-worker" else "dispatcher",
            expected=73,
        )

    def stack(action):
        _run_local_command(
            ["cmd.exe", "/d", "/c", r"scripts\local-dev.cmd", action],
            label=f"local launcher {action}",
            env={
                name: value
                for name, value in os.environ.items()
                if name not in {"ITL_RUN_LOCAL_WORKFLOW", "ITL_RUN_LOCAL_FAILURES"}
            },
            seconds=150,
        )

    try:
        _compose("stop", "dispatcher", "conversion-worker")
        assert not await admin.fetchval(
            "select exists (select from local_queue.conversion_messages where completed_at is null)"
        ), "Finish all local jobs before running the destructive crash probes."
        left = PostgresConversionReceiver(consumer)
        right = PostgresConversionReceiver(consumer)
        queue = PostgresConversionQueue(publisher)
        if scenario == "queue_fencing":
            await queue.schedule(
                job_id=uuid4(),
                owner_id=uuid4(),
                scheduled_for=datetime.now(UTC) + timedelta(seconds=1),
            )
            assert not await left.receive_messages(max_wait_time=0)
            await queue.enqueue(job_id=uuid4(), owner_id=uuid4())
            claims = await asyncio.gather(
                left.receive_messages(max_wait_time=0),
                right.receive_messages(max_wait_time=0),
            )
            (original,) = claims[0] or claims[1]
            assert sum(map(len, claims)) == 1
            await left.renew_message_lock(original)
            (scheduled,) = await left.receive_messages(max_wait_time=3)
            await left.abandon_message(scheduled)
            (again,) = await right.receive_messages(max_wait_time=0)
            assert again.id == scheduled.id and again.token != scheduled.token
            await right.complete_message(again)
            # Move only this fixture's timestamp. Fencing uses the database clock.
            await admin.execute(
                "update local_queue.conversion_messages set locked_until = clock_timestamp() "
                "where id = $1",
                original.id,
            )
            (replacement,) = await right.receive_messages(max_wait_time=0)
            assert replacement.id == original.id and replacement.delivery_count == 2
            for operation in (left.renew_message_lock, left.complete_message, left.abandon_message):
                with pytest.raises(DeliveryLockLost):
                    await operation(original)
            with pytest.raises(DeliveryLockLost):
                await left.dead_letter_message(original, reason="stale", error_description="stale")
            await right.complete_message(replacement)
            print(
                "Scheduling, exclusive claim, renewal, abandon, expiry and stale operations passed."
            )
            return

        import trimesh

        box = trimesh.creation.box().export(file_type="glb")
        async with httpx.AsyncClient(base_url=AUTH_URL, timeout=20, trust_env=False) as client:

            async def submit_box():
                headers, _ = await _headers(client)
                fixture = await _fixture(client, headers, admin, storage, box)
                submitted = await _submit(
                    client, headers, fixture | {"targetParts": 30}, uuid4().hex
                )
                assert submitted.status_code == 201
                print(f"{scenario}: submitted fixture {submitted.json()['jobId']}.", flush=True)
                return headers, UUID(submitted.json()["jobId"]), fixture["projectId"]

            async def outbox(job_id):
                return await admin.fetchrow(
                    "select status, send_started_at from public.submission_outbox "
                    "where job_id = $1",
                    job_id,
                )

            async def expire_outbox(job_id):
                await admin.execute(
                    """update public.submission_outbox set claim_expires_at = clock_timestamp()
                       where job_id = $1""",
                    job_id,
                )

            if scenario == "before_send_started":
                # The full stop/start restarts PostgreSQL and Azurite as well as the consumers.
                headers, job_id, _ = await submit_box()
                crash_at("before_send_started", "dispatcher")
                assert not await _queue_rows(admin, job_id)
                row = await outbox(job_id)
                assert row["status"] == "claimed" and row["send_started_at"] is None
                await expire_outbox(job_id)
                _compose("start", "dispatcher")
                await _eventually(
                    lambda job_id=job_id: outbox(job_id), lambda row: row["status"] == "delivered"
                )
                (before,) = await _queue_rows(admin, job_id)
                assert before["delivery_count"] == 0
                await admin.close()
                stack("stop")
                stack("start")
                print("Reconnecting to PostgreSQL after restart.", flush=True)
                admin = await local_database("supabase_admin", env["ITL_DB_PASSWORD"])
                print("Waiting for the restarted worker to finish the fixture.", flush=True)
                assert (await _terminal(client, headers, job_id))["status"] == "succeeded"
                (after,) = await _queue_rows(admin, job_id)
                assert after["id"] == before["id"]
                print("Unstarted dispatcher claim recovered; queue persisted through full restart.")

            if scenario in {"before_publish", "after_publish"}:
                phase = scenario
                _compose("stop", "dispatcher", "conversion-worker")
                headers, job_id, _ = await submit_box()
                crash_at(phase, "dispatcher")
                assert len(await _queue_rows(admin, job_id)) == (phase == "after_publish")
                assert (await outbox(job_id))["send_started_at"] is not None
                await expire_outbox(job_id)
                _compose("start", "dispatcher", "conversion-worker")
                await _eventually(
                    lambda job_id=job_id: outbox(job_id),
                    lambda row: row["status"] == "attention_required",
                )
                if phase == "after_publish":
                    assert (await _terminal(client, headers, job_id))["status"] == "succeeded"
                    assert len(await _queue_rows(admin, job_id)) == 1
                else:
                    assert not await _queue_rows(admin, job_id)
                print(
                    f"{phase}: outbox requires attention; automatic re-publication did not occur."
                )

            if scenario in {"during_processing", "after_artifact"}:
                phase = scenario
                _compose("start", "dispatcher")
                _compose("stop", "conversion-worker")
                headers, job_id, project_id = await submit_box()
                await _eventually(
                    lambda job_id=job_id: outbox(job_id), lambda row: row["status"] == "delivered"
                )
                crash_at(phase, "conversion-worker")
                blob_name = f"projects/{project_id}/conversions/{job_id}/lego-model.json"
                published = await storage.get_properties(blob_name=blob_name)
                assert (published is not None) == (phase == "after_artifact")
                await admin.execute(
                    """update local_queue.conversion_messages set locked_until = clock_timestamp()
                       where id = $1""",
                    (await _queue_rows(admin, job_id))[0]["id"],
                )
                _compose("start", "conversion-worker")
                # A redelivery while the job lease is live schedules the existing recovery message.
                rows = await _eventually(
                    lambda job_id=job_id: _queue_rows(admin, job_id), lambda rows: len(rows) == 2
                )
                await admin.execute(
                    """update public.jobs set worker_lease_expires_at = clock_timestamp()
                       where id = $1""",
                    job_id,
                )
                terminal = await _terminal(client, headers, job_id)
                assert (
                    terminal["status"] == "failed"
                    and terminal["errorCode"] == "worker_lease_expired"
                )
                assert terminal["outputArtifactId"] is None
                assert await storage.get_properties(blob_name=blob_name) == published
                assert (
                    await admin.fetchval(
                        "select count(*) from public.credit_transactions where job_id = $1", job_id
                    )
                    == 2
                )
                print(f"{phase}: job lease expired and one charge was refunded.")
                # Preserve and observe both deliveries before the next test claims the queue.
                await _eventually(
                    lambda: _queue_rows(admin, job_id),
                    lambda deliveries: (
                        len(deliveries) >= len(rows)
                        and all(delivery["completed_at"] is not None for delivery in deliveries)
                    ),
                    seconds=150,
                )

            if scenario == "retry_exhaustion":
                _compose("start", "dispatcher")
                _compose("stop", "conversion-worker")
                headers, job_id, _ = await submit_box()
                await _eventually(
                    lambda job_id=job_id: outbox(job_id), lambda row: row["status"] == "delivered"
                )
                (row,) = await _queue_rows(admin, job_id)

                for _ in range(MAX_DELIVERIES):
                    (delivery,) = await left.receive_messages(max_wait_time=0)
                    assert delivery.id == row["id"]
                    await left.abandon_message(delivery)
                assert not await left.receive_messages(max_wait_time=0)
                _compose("start", "conversion-worker")
                terminal = await _terminal(client, headers, job_id)
                assert (
                    terminal["status"] == "failed"
                    and terminal["errorCode"] == "queue_delivery_exhausted"
                )
                await _eventually(
                    lambda job_id=job_id: _queue_rows(admin, job_id),
                    lambda rows: rows[0]["completed_at"] is not None,
                )
                (evidence,) = await _queue_rows(admin, job_id)
                assert evidence["dead_letter_reason"] == "max_delivery_count_exceeded"
                assert (
                    await admin.fetchval(
                        "select count(*) from public.credit_transactions where job_id = $1", job_id
                    )
                    == 2
                )
                print("Retry exhaustion, dead-letter reconciliation and refund passed.")
    except (Exception, asyncio.CancelledError, pytest.fail.Exception):
        try:
            async with asyncio.timeout(5):
                if not admin.is_closed():
                    if job_id is not None:
                        job = await admin.fetchrow(
                            """select j.status, j.error_code, j.worker_lease_expires_at,
                                      o.status as outbox_status, o.claim_expires_at,
                                      o.send_started_at
                               from public.jobs j left join public.submission_outbox o
                               on o.job_id = j.id where j.id = $1""",
                            job_id,
                        )
                        messages = await _queue_rows(admin, job_id)
                        print(f"{scenario}: job and outbox {dict(job) if job else None}")
                        settlement = [
                            (row["delivery_count"], row["completed_at"], row["dead_letter_reason"])
                            for row in messages
                        ]
                        print(
                            f"{scenario}: queue deliveries, settlement, dead letters {settlement}"
                        )
                    waits = await admin.fetch(
                        """select usename, state, wait_event_type, wait_event,
                                  pg_blocking_pids(pid) as blockers
                           from pg_stat_activity where datname = current_database()
                             and pid <> pg_backend_pid()"""
                    )
                    print(f"{scenario}: PostgreSQL activity {[dict(row) for row in waits]}")
        except Exception as error:
            print(f"{scenario}: PostgreSQL diagnostics unavailable ({type(error).__name__}).")
        raise
    finally:
        _compose("up", "-d", "--no-build", "--pull", "never", "conversion-worker", "dispatcher")
        await consumer.dispose()
        await publisher.dispose()
        await storage.close()
        await admin.close()
