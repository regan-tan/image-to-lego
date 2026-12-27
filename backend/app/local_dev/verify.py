"""Explicit integration checks against the dedicated loopback stack."""

import errno
import hashlib
import json
import os
import secrets
import socket
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import httpx
import jwt
from cryptography.hazmat.primitives.asymmetric import ec

from app.local_dev.blob import BROWSER_BLOB_URL, AzuriteBlobStorage, azurite_client
from app.local_dev.config import (
    API_LOGIN,
    AUTH_URL,
    CONVERSION_LOGIN,
    DISPATCHER_LOGIN,
    reject_external_configuration,
)
from app.local_dev.tools import (
    ROLE_PASSWORDS,
    ROOT,
    WORKER_LOGINS,
    local_database,
    read_credentials,
)
from app.providers.blob_storage import BlobStorageError


async def auth_checks(client: httpx.AsyncClient, env: dict[str, str]) -> str:
    credentials = {
        "email": f"milestone-{secrets.token_hex(12)}@example.com",
        "password": secrets.token_urlsafe(24),
    }
    signup = await client.post("/auth/v1/signup", json=credentials)
    assert signup.status_code == 200, f"Local registration returned {signup.status_code}"
    login = await client.post("/auth/v1/token?grant_type=password", json=credentials)
    assert login.status_code == 200, f"Local password login returned {login.status_code}"
    session = login.json()
    refresh = await client.post(
        "/auth/v1/token?grant_type=refresh_token", json={"refresh_token": session["refresh_token"]}
    )
    assert refresh.status_code == 200, f"Local token refresh returned {refresh.status_code}"
    token = refresh.json()["access_token"]
    header = jwt.get_unverified_header(token)
    expected = json.loads(env["ITL_AUTH_PUBLIC_KEY"])
    assert header["alg"] == "ES256" and header["kid"] == expected["kid"]
    key = jwt.PyJWK.from_dict(expected)
    claims = jwt.decode(
        token, key, algorithms=["ES256"], audience="authenticated", issuer=AUTH_URL + "/auth/v1"
    )
    profile = await client.get("/api/v1/profile", headers={"Authorization": f"Bearer {token}"})
    assert profile.status_code == 200 and profile.json()["id"] == claims["sub"]
    private_key = jwt.PyJWK.from_dict(json.loads(env["ITL_AUTH_KEYS"])[0])
    rejected_claims: list[dict[str, str | int]] = [
        {},
        {"exp": 1},
        {"aud": "wrong-audience"},
        {"iss": "https://issuer.invalid/auth/v1"},
    ]
    for change in rejected_claims:
        signing_key = private_key if change else ec.generate_private_key(ec.SECP256R1())
        invalid = jwt.encode(
            claims | change, signing_key, algorithm="ES256", headers={"kid": expected["kid"]}
        )
        denied = await client.get("/api/v1/profile", headers={"Authorization": f"Bearer {invalid}"})
        assert denied.status_code == 401, "FastAPI accepted an invalid access token"

    created = await client.post(
        "/api/v1/projects",
        json={"name": "Milestone 1 verification"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert created.status_code == 201, f"Project creation returned {created.status_code}"
    print("Real registration, login, refresh and FastAPI JWT positive/negative checks passed.")
    return str(claims["sub"])


async def database_checks(env: dict[str, str], owner: str) -> None:
    administrator = await local_database("supabase_admin", env["ITL_DB_PASSWORD"])
    try:
        expected = {
            path.name.split("_")[0] for path in (ROOT / "supabase/migrations").glob("*.sql")
        }
        rows = await administrator.fetch(
            "select version from supabase_migrations.schema_migrations"
        )
        assert {row["version"] for row in rows} == expected, "Migration history differs from Git"
    finally:
        await administrator.close()

    for login in [API_LOGIN, *WORKER_LOGINS, DISPATCHER_LOGIN]:
        connection = await local_database(login, env[ROLE_PASSWORDS[login]])
        try:
            assert await connection.fetchval("select current_user") == login
            assert not await connection.fetchval("""
                select rolsuper or rolbypassrls or rolcreaterole or rolcreatedb or rolreplication
                from pg_roles where rolname = current_user
            """)
            memberships = {
                (row["role"], row["inherit_option"], row["set_option"], row["admin_option"])
                for row in await connection.fetch("""
                    select r.rolname as role, m.inherit_option, m.set_option, m.admin_option
                    from pg_auth_members m join pg_roles r on r.oid = m.roleid
                    where m.member = current_user::regrole
                """)
            }
            queue_access = await connection.fetchval(
                "select has_schema_privilege(current_user, 'local_queue', 'usage')"
            )
            assert queue_access == (login in {CONVERSION_LOGIN, DISPATCHER_LOGIN})
            if queue_access:
                rights = await connection.fetchrow("""
                    select has_column_privilege(current_user, 'local_queue.conversion_messages',
                                                'body', 'insert') as publish,
                           has_table_privilege(current_user, 'local_queue.conversion_messages',
                                               'select') as receive,
                           has_column_privilege(current_user, 'local_queue.conversion_messages',
                                                'claim_token', 'update') as settle,
                           has_table_privilege(current_user, 'local_queue.conversion_messages',
                                               'delete') as erase
                """)
                assert rights["publish"] and not rights["erase"]
                assert rights["receive"] == rights["settle"] == (login == CONVERSION_LOGIN)
            if login == API_LOGIN:
                assert memberships == {
                    ("image_to_lego_submission", True, False, False),
                    ("image_to_lego_credits_api", True, False, False),
                }
            elif login in WORKER_LOGINS:
                assert memberships == {
                    ("image_to_lego_worker", True, False, False),
                    ("image_to_lego_credits_worker", True, False, False),
                }
                for run_table in WORKER_LOGINS.values():
                    allowed = await connection.fetchval(
                        "select has_table_privilege(current_user, $1, 'select')",
                        f"public.{run_table}",
                    )
                    assert allowed == (run_table == WORKER_LOGINS[login])
            else:
                assert memberships == {("image_to_lego_outbox_dispatcher", False, True, False)}
                assert not await connection.fetchval(
                    "select has_table_privilege(current_user, 'public.projects', 'select')"
                )
                async with connection.transaction():
                    await connection.execute("set local role image_to_lego_outbox_dispatcher")
                    await connection.fetch(
                        "select * from public.submission_outbox_publication_counts()"
                    )
                continue
            async with connection.transaction():
                assert await connection.fetchval("select count(*) from public.projects") == 0
                await connection.execute(
                    "select set_config('app.current_user_id', $1, true)", owner
                )
                assert await connection.fetchval("select count(*) from public.projects") == 1
            assert await connection.fetchval("select count(*) from public.projects") == 0
        finally:
            await connection.close()
    print("Exact migration history, login capabilities, dispatcher role and RLS isolation passed.")


async def blob_checks(client: httpx.AsyncClient, env: dict[str, str]) -> None:
    storage = AzuriteBlobStorage(env["ITL_BLOB_KEY"], account_url=BROWSER_BLOB_URL)
    name = f"milestone-probe/{secrets.token_hex(12)}.bin"
    content = b"Local verification content"
    checksum = hashlib.sha256(content).hexdigest()
    expiry = datetime.now(UTC) + timedelta(minutes=2)
    try:
        upload = await storage.create_upload_url(blob_name=name, expires_at=expiry)
        headers = {
            "x-ms-blob-type": "BlockBlob",
            "x-ms-meta-sha256": checksum,
            "Content-Type": "application/octet-stream",
        }
        assert (await client.put(upload, content=content, headers=headers)).status_code == 201
        assert (await client.put(upload, content=b"different", headers=headers)).status_code in {
            403,
            409,
            412,
        }, "Create-only SAS allowed overwrite"
        properties = await storage.get_properties(blob_name=name)
        assert properties is not None and properties.sha256 == checksum
        assert properties.size_bytes == len(content)
        assert properties.content_type == "application/octet-stream"
        try:
            await storage.download_bounded(blob_name=name, max_bytes=len(content) - 1)
        except BlobStorageError:
            pass
        else:
            raise AssertionError("The adapter returned an oversized blob")
        data = await storage.download_bounded(blob_name=name, max_bytes=len(content))
        assert hashlib.sha256(data).hexdigest() == checksum

        read = await storage.create_read_url(
            blob_name=name, expires_at=expiry, download_file_name="Milestone probe.bin"
        )
        response = await client.get(read)
        assert response.status_code == 200 and response.content == content
        unsupported = await client.get(read, headers={"x-ms-version": "2099-01-01"})
        assert unsupported.status_code == 400
        assert unsupported.headers.get("x-ms-error-code") == "InvalidHeaderValue"
        assert (
            response.headers["content-disposition"]
            == "attachment; filename*=UTF-8''Milestone%20probe.bin"
        )
        assert (await client.get(read.partition("?")[0])).status_code in {401, 403, 404}
        expired = await storage.create_read_url(
            blob_name=name, expires_at=datetime.now(UTC) - timedelta(minutes=1)
        )
        assert (await client.get(expired)).status_code == 403
        for origin, allowed in [(AUTH_URL, True), ("http://unapproved.invalid", False)]:
            preflight = await client.options(
                upload,
                headers={
                    "Origin": origin,
                    "Access-Control-Request-Method": "PUT",
                    "Access-Control-Request-Headers": ", ".join(headers),
                },
            )
            assert (preflight.headers.get("access-control-allow-origin") == origin) == allowed
            assert preflight.is_success == allowed
    finally:
        await storage.close()
    print("Azurite strict version, SAS, privacy, expiry, bounded reads, integrity and CORS passed.")


async def verify() -> None:
    env = read_credentials()
    async with httpx.AsyncClient(base_url=AUTH_URL, timeout=5, trust_env=False) as client:
        for origin, allowed in (
            ("http://127.0.0.1:5173", True),
            ("http://unapproved.invalid", False),
        ):
            headers = {
                "Origin": origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "apikey,authorization,content-type,x-client-info",
            }
            preflight = await client.options("/auth/v1/signup", headers=headers)
            assert preflight.status_code == 204
            assert (preflight.headers.get("access-control-allow-origin") == origin) == allowed
        print("Auth CORS admits only the dedicated frontend origin.")
        owner = await auth_checks(client, env)
        await database_checks(env, owner)
        await blob_checks(client, env)
    try:
        azurite_client("https://storage.invalid", env["ITL_BLOB_KEY"])
    except ValueError:
        print("External Blob endpoint rejected before client creation.")
    else:
        raise AssertionError("The adapter accepted an external endpoint")


def egress() -> None:
    reject_external_configuration()
    routes = Path("/proc/net/route").read_text().splitlines()[1:]
    assert all(line.split()[1] != "00000000" for line in routes), "An IPv4 default route exists"
    routes6 = Path("/proc/net/ipv6_route").read_text().splitlines()
    assert all(line.split()[1] != "00" or int(line.split()[8], 16) & 0x200 for line in routes6), (
        "A usable IPv6 default route exists"
    )
    for address in ["192.0.2.1", "2001:db8::1"]:
        try:
            with socket.create_connection((address, 443), timeout=2):
                raise AssertionError("External connection succeeded")
        except OSError as error:
            assert error.errno in {errno.ENETUNREACH, errno.EHOSTUNREACH}, (
                "Kernel did not reject the connection as unreachable"
            )
    print("Runtime IPv4 and IPv6 egress rejected by the kernel before transmission.")


async def startup_rejections() -> None:
    from app.local_dev.runtime import create_local_app

    for override in (
        {"FAL_KEY": "external-credential-probe"},
        {"DATABASE_URL": "postgresql://database.invalid/postgres"},
        {"SUPABASE_URL": "https://supabase.invalid"},
        {"AZURE_STORAGE_ACCOUNT_URL": "https://storage.invalid"},
    ):
        with patch.dict(os.environ, override):
            try:
                create_local_app()
            except RuntimeError as error:
                assert "received external configuration" in str(error)
            else:
                raise AssertionError("The local API accepted external configuration")

    for override in (
        {"ITL_DB_MARKER": "incorrect-local-marker"},
        {"ITL_AUTH_PUBLIC_KEY": "{}"},
    ):
        with patch.dict(os.environ, override):
            app = create_local_app()
            try:
                async with app.router.lifespan_context(app):
                    raise AssertionError("The local API accepted a mismatched local identity")
            except RuntimeError as error:
                assert "identity checks failed (ValueError)" in str(error)
    print("Hosted settings and mismatched local database/signing identities rejected.")
