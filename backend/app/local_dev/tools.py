"""Initialize the isolated services and run explicit verification."""

import argparse
import asyncio
import base64
import json
import os
import re
import secrets
import shutil
import subprocess
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

import asyncpg  # type: ignore[import-untyped]
import httpx
from azure.core.exceptions import ResourceExistsError
from azure.storage.blob import CorsRule
from cryptography.hazmat.primitives.asymmetric import ec
from jwt.algorithms import ECAlgorithm

from app.local_dev.blob import BROWSER_BLOB_URL, CONTAINER, AzuriteBlobStorage, azurite_client
from app.local_dev.config import (
    API_LOGIN,
    AUTH_URL,
    BROWSER_ORIGINS,
    CONVERSION_LOGIN,
    DATABASE_LOOPBACK_PORT,
    DISPATCHER_LOGIN,
    IMPORTED_MODEL_KIND,
)

ROOT = Path(__file__).resolve().parents[3]
STATE = ROOT / ".local-dev"
ENV_FILE = STATE / "runtime.env"
EXPIRED_IMPORT_CLEANUP_BATCH = 100
IMPORT_CLEANUP_GRACE = timedelta(minutes=10)
CLI_VERSION = "2.122.1"
WORKER_LOGINS = {
    "image_to_lego_generation_worker": "reconstruction_runs",
    CONVERSION_LOGIN: "conversion_runs",
}
ROLE_PASSWORDS = {
    API_LOGIN: "ITL_API_PASSWORD",
    DISPATCHER_LOGIN: "ITL_DISPATCHER_PASSWORD",
    "image_to_lego_generation_worker": "ITL_GENERATION_PASSWORD",
    CONVERSION_LOGIN: "ITL_CONVERSION_PASSWORD",
    "supabase_auth_admin": "ITL_AUTH_PASSWORD",
}


def credentials() -> None:
    if ENV_FILE.exists():
        print("Reusing the local credentials.")
        return
    private_key = ec.generate_private_key(ec.SECP256R1())
    private_jwk = ECAlgorithm.to_jwk(private_key, as_dict=True)
    public_jwk = ECAlgorithm.to_jwk(private_key.public_key(), as_dict=True)
    metadata = {"kid": str(uuid4()), "alg": "ES256", "use": "sig"}
    public_jwk.update(metadata, key_ops=["verify"])
    private_jwk.update(metadata, key_ops=["sign", "verify"])
    settings = {name: secrets.token_hex(32) for name in ROLE_PASSWORDS.values()}
    settings.update(
        ITL_DB_PASSWORD=secrets.token_hex(32),
        ITL_DB_MARKER=secrets.token_hex(32),
        ITL_AUTH_SECRET=secrets.token_hex(32),
        ITL_AUTH_KEYS=json.dumps([private_jwk], separators=(",", ":")),
        ITL_AUTH_PUBLIC_KEY=json.dumps(public_jwk, separators=(",", ":")),
        ITL_BLOB_KEY=base64.b64encode(secrets.token_bytes(64)).decode("ascii"),
    )
    with ENV_FILE.open("x", encoding="ascii") as file:
        for key, value in settings.items():
            file.write(f"{key}='{value}'\n")
    print("Generated dedicated local credentials and an ES256 key.")


def read_credentials() -> dict[str, str]:
    settings = {}
    for line in ENV_FILE.read_text(encoding="ascii").splitlines():
        key, _, value = line.partition("=")
        settings[key] = value.strip("'")
    return settings


async def local_database(user: str, password: str) -> asyncpg.Connection:
    if re.fullmatch(r"[0-9a-f]{64}", password) is None:
        raise ValueError("The local database password has an invalid format.")
    # A cold gateway can take one resolver interval to discover PostgreSQL.
    try:
        async with asyncio.timeout(15):
            while True:
                try:
                    return await asyncpg.connect(
                        host="127.0.0.1",
                        port=DATABASE_LOOPBACK_PORT,
                        user=user,
                        password=password,
                        database="postgres",
                        ssl=False,
                        timeout=3,
                        command_timeout=30,
                    )
                except (asyncpg.PostgresConnectionError, OSError, TimeoutError):
                    await asyncio.sleep(1)
    except TimeoutError:
        raise ValueError("Local PostgreSQL did not become reachable through port 55422.") from None


async def provision(cli: Path) -> None:
    env = read_credentials()
    admin = await local_database("supabase_admin", env["ITL_DB_PASSWORD"])
    try:
        marker = await admin.fetchval("select id from local_development.marker")
        if marker != env["ITL_DB_MARKER"]:
            raise ValueError("Local database marker does not match. Provisioning stopped.")
        version = int(await admin.fetchval("show server_version_num"))
        if version < 160000:
            raise ValueError("Local PostgreSQL must be version 16 or newer.")
        migrate(cli, env["ITL_DB_PASSWORD"])
        async with admin.transaction():
            await provision_roles(admin, env)
            await admin.execute(Path(__file__).with_name("queue.sql").read_text(encoding="ascii"))
        await remove_expired_imports(admin, env["ITL_BLOB_KEY"])
        count = await admin.fetchval("select count(*) from supabase_migrations.schema_migrations")
        print(f"PostgreSQL {version // 10000} verified; {count} application migrations recorded.")
    finally:
        await admin.close()

    async with azurite_client(BROWSER_BLOB_URL, env["ITL_BLOB_KEY"]) as blob:
        try:
            await blob.create_container(CONTAINER)
        except ResourceExistsError:
            properties = await blob.get_container_client(CONTAINER).get_container_properties()
            if properties.public_access is not None:
                raise ValueError("The local artifacts container must remain private.") from None
        await blob.set_service_properties(
            cors=[
                CorsRule(
                    allowed_origins=BROWSER_ORIGINS,
                    allowed_methods=["GET", "HEAD", "PUT"],
                    allowed_headers=[
                        "content-type",
                        "if-none-match",
                        "x-ms-blob-type",
                        "x-ms-meta-sha256",
                    ],
                    exposed_headers=["content-disposition", "content-type", "x-ms-meta-sha256"],
                    max_age_in_seconds=60,
                )
            ]
        )
    print("Private Azurite container and browser CORS verified.")


async def remove_expired_imports(admin: asyncpg.Connection, blob_key: str) -> None:
    expired = await admin.fetch(
        """select id, blob_name from public.artifacts
           where kind = $1 and status = 'pending'
             and expires_at < clock_timestamp() - cast($2 as interval)
           order by expires_at limit $3""",
        IMPORTED_MODEL_KIND,
        IMPORT_CLEANUP_GRACE,
        EXPIRED_IMPORT_CLEANUP_BATCH,
    )
    if not expired:
        return
    storage = AzuriteBlobStorage(blob_key, account_url=BROWSER_BLOB_URL)
    try:
        # Expired imports cannot finalize. Keep metadata if deleting bytes fails.
        for artifact in expired:
            await storage.delete_blob(blob_name=artifact["blob_name"])
            await admin.execute(
                """delete from public.artifacts where id = $1 and kind = $2 and status = 'pending'
                   and expires_at < clock_timestamp()""",
                artifact["id"],
                IMPORTED_MODEL_KIND,
            )
    finally:
        await storage.close()
    print(f"Removed {len(expired)} expired pending GLB imports.")


def migrate(cli: Path, password: str) -> None:
    # Stage the original bytes without any root configuration, .env or linked project.
    workdir = STATE / "migration-workdir"
    staged = workdir / "supabase"
    (staged / "migrations").mkdir(parents=True, exist_ok=True)
    (staged / "config.toml").write_text('project_id = "image-to-lego-local-m1"\n', encoding="ascii")
    migrations = sorted((ROOT / "supabase" / "migrations").glob("*.sql"))
    if {path.name for path in (staged / "migrations").glob("*.sql")} - {
        path.name for path in migrations
    }:
        raise ValueError("Unexpected staged migrations. Review the local migration workdir.")
    for migration in migrations:
        shutil.copyfile(migration, staged / "migrations" / migration.name)

    cli_env = {
        name: value
        for name, value in os.environ.items()
        if name.upper()
        in {
            "PATH",
            "SYSTEMROOT",
            "WINDIR",
            "TEMP",
            "TMP",
            "COMSPEC",
            "PATHEXT",
            "USERPROFILE",
            "APPDATA",
            "LOCALAPPDATA",
        }
    }
    cli_env.update(SUPABASE_TELEMETRY_DISABLED="1", PGPASSWORD=password)
    version = subprocess.check_output(
        [str(cli), "--version"], cwd=workdir, env=cli_env, text=True, timeout=10
    ).strip()
    if version != CLI_VERSION:
        raise ValueError(f"Install Supabase CLI {CLI_VERSION} with local-dev setup.")
    url = f"postgresql://supabase_admin@127.0.0.1:{DATABASE_LOOPBACK_PORT}/postgres?sslmode=disable"
    result = subprocess.run(
        [str(cli), "migration", "up", "--db-url", url, "--workdir", str(workdir)],
        cwd=workdir,
        env=cli_env,
        text=True,
        capture_output=True,
        timeout=90,
        check=False,
    )
    if result.returncode:
        raise ValueError("Local migration failed. " + result.stderr.replace(password, "[redacted]"))
    print(result.stdout.rstrip())


async def provision_roles(admin: asyncpg.Connection, env: dict[str, str]) -> None:
    for login, password_var in ROLE_PASSWORDS.items():
        if login == API_LOGIN or login in WORKER_LOGINS:
            exists = await admin.fetchval("select 1 from pg_roles where rolname = $1", login)
            if not exists:
                await admin.execute(
                    f"create role {login} login inherit nosuperuser nocreatedb "
                    "nocreaterole noreplication nobypassrls connection limit 3"
                )
        password = await admin.fetchval("select quote_literal($1::text)", env[password_var])
        await admin.execute(f"alter role {login} password {password}")

    await admin.execute(f"""
        grant usage on schema local_development to {API_LOGIN};
        grant select on local_development.marker to {API_LOGIN};
        grant usage on schema public to {API_LOGIN}, {DISPATCHER_LOGIN};
        grant select, insert, update, delete on public.projects to {API_LOGIN};
        grant select, insert, update on public.artifacts, public.jobs,
            public.reconstruction_runs, public.conversion_runs to {API_LOGIN};
        grant image_to_lego_submission, image_to_lego_credits_api to {API_LOGIN}
            with inherit true, set false, admin false;
    """)
    for login, run_table in WORKER_LOGINS.items():
        await admin.execute(f"""
            grant usage on schema public to {login};
            grant select on public.projects, public.jobs, public.artifacts, public.{run_table}
                to {login};
            grant update on public.jobs to {login};
            grant insert on public.artifacts to {login};
            grant image_to_lego_worker, image_to_lego_credits_worker to {login}
                with inherit true, set false, admin false;
        """)


async def ready(service: str) -> None:
    path = "/auth/v1/health" if service == "auth" else "/health"
    async with httpx.AsyncClient(timeout=2, trust_env=False) as client:
        for _ in range(30):
            try:
                if (await client.get(AUTH_URL + path)).is_success:
                    print(f"Local {service} is ready.")
                    return
            except httpx.HTTPError:
                pass
            await asyncio.sleep(1)
    raise ValueError(f"Local {service} did not become ready. Check dedicated Compose logs.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action", choices=["credentials", "provision", "ready", "verify", "egress", "isolation"]
    )
    parser.add_argument("argument", nargs="?")
    args = parser.parse_args()
    try:
        if args.action == "credentials":
            credentials()
        elif args.action == "provision":
            asyncio.run(provision(Path(args.argument)))
        elif args.action == "ready":
            asyncio.run(ready(args.argument))
        else:
            from app.local_dev.verify import egress, startup_rejections, verify

            if not __debug__:
                raise ValueError("Run verification with Python assertions enabled.")

            if args.action == "verify":
                asyncio.run(verify())
            else:
                egress()
                if args.action == "egress":
                    asyncio.run(startup_rejections())
                else:
                    from app.local_dev.config import reject_external_configuration

                    reject_external_configuration()
    except (RuntimeError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    except Exception as error:
        parser.exit(1, f"Local {args.action} failed ({type(error).__name__}).\n")


if __name__ == "__main__":
    main()
