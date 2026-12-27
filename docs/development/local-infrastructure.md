# Isolated Windows development

Use Docker Desktop with the WSL 2 Linux engine, Docker Compose v2, Python 3.12,
uv, Node.js and npm. Run from the repository root in Windows CMD.

```cmd
call scripts\local-dev.cmd setup
call scripts\local-dev.cmd start
call scripts\local-dev.cmd status
call scripts\local-dev.cmd verify
start "" http://127.0.0.1:5173
```

Run setup once and after backend image changes. It installs the pinned Supabase
CLI and npm dependencies, pulls public development images, and builds the
backend from the locked dependencies. Start uses cached images, provisions the marked database and
private Blob container, checks Auth and API readiness, and starts Vite, one
conversion worker and one outbox dispatcher. The dispatcher handles up to 20 intents or 45
seconds per pass, with a one-second interval between passes. The conversion
worker has one CPU and 2 GiB of memory with swap disabled. Reconstruction
submission is disabled in the local API.

Allow conversions you want to keep to reach terminal status, then stop the stack.

```cmd
call scripts\local-dev.cmd stop
```

Stop closes the managed Vite process, then the dispatcher and worker, and
finally the remaining containers in the dedicated Compose project. It retains
both named volumes, the generated credentials, and browser profiles. For the Milestone 1 probe, open `http://127.0.0.1:55421/browser-check.html`
in the same profile after starting again. It verifies the
previous login, artifact and bytes. To also test a new PUT, open the browser
check in a fresh profile. The probe uses a synthetic account and image. Its
test account password and artifact identifier stay in that profile's local storage.

## Architecture and isolation

```mermaid
flowchart LR
    Client[Chrome or another browser] --> Vite[Local Vite React entry]
    Client --> Gateway[Loopback gateway]
    Gateway --> Auth[Supabase Auth]
    Gateway --> API[FastAPI with local import router]
    API -->|Pending import and validated ready metadata| Data
    API -->|Job, credit and outbox commit together| Data[(PostgreSQL application schema)]
    Data -->|Fenced claim and begin-send| Dispatcher[Outbox dispatcher]
    Dispatcher -->|Separate publication transaction| Queue[(PostgreSQL local_queue schema)]
    Dispatcher -->|Separate delivery confirmation| Data
    Queue -->|Claim, renew and settle| Worker[Conversion worker]
    Worker -->|Job attempt lease, finalize or refund| Data
    Worker -->|Read GLB and create canonical LEGO JSON| Blob[(Private Azurite)]
    API -->|Verify metadata and issue scoped SAS| Blob
    Client -->|Direct SAS PUT and GET via loopback gateway| Blob
```

| Loopback port | Service |
| --- | --- |
| 5173 | Local Vite application |
| 55421 | FastAPI and Supabase Auth under `/auth/v1` |
| 55422 | Supabase PostgreSQL 17.11.0.003 |
| 55423 | Azurite Blob 3.38.0 |

The Compose project retains its original `image-to-lego-local-m1` name, networks
and volume names. The unrelated Supabase project is outside this workflow.
GoTrue v2.197.0, PostgreSQL, Azurite, the dispatcher and the worker attach to an
internal bridge. Docker Desktop forwards the three loopback ports through a
second bridge used by nginx 1.28.0. The gateway drops its default route before
starting nginx as an unprivileged user. The API shares the gateway's network
namespace without capabilities. The runtime processes use local-only DNS,
fixed local endpoints and explicit environment settings. The worker and
dispatcher verify the local database marker. The API also checks the Auth JWKS.

The generated `.local-dev/runtime.env` contains private key material and
credentials. Keep it with the dedicated volumes and out of Git. The database
bootstrap replays committed migrations using an explicit loopback target and
then applies the local queue DDL separately. The older `supabase/config.toml`
selects PostgreSQL 15 and is outside this workflow. PostgreSQL 17 supports the
role membership options used by the application. The production Docker build
excludes `app/local_dev` from its build context. Compose mounts that directory
read-only into the three Python services.

## Register, import and convert

Register or sign in with email and password. Select **New project**, enter a
name, and choose **Create project for GLB import**. In the workspace, choose
a `.glb` file and select **Import GLB**. The existing source viewer opens the
validated artifact. Classic V4 is the default and keeps the existing
complexity presets. High Fidelity V8 is opt-in with a 2,500-piece maximum.
Both use the existing credit and job contracts.

The project detail query selects the newest ready imported GLB and associates
the displayed conversion and canonical result with that source. An active
conversion is preferred for progress, and the latest successful result stays
available while a replacement runs. Polling stops when the tracked job is
terminal. Reloading the page or reopening the project restores these records.
Open **Parts list** for the full inventory CSV and the verified subset in the
purchase CSV. The overview supplies the source GLB and canonical LEGO JSON
downloads. The build guide uses the existing instruction viewer.

### Local frontend boundary

`vite.local.config.ts` is a serve-only profile. It disables dotenv loading,
rejects frontend environment overrides, and binds port 5173 to `127.0.0.1`.
The local entry supplies fixed Auth, API and Blob origins and disables OAuth.
It omits the external font links from the served HTML and applies a loopback
Content Security Policy. The verified GLB viewer skips compression decoders
and can read embedded images from browser blob URLs. Nginx permits browser
Auth CORS from the dedicated application origin.

The launcher records the Vite PID and process start time in `.local-dev`.
It can restart its own server and refuses to take over an occupied port from
another process. `status` reports Vite and all dedicated containers. Local
form and endpoint code is reachable only from the separate development entry.
The regular frontend build uses its normal entry and configuration.

### GLB validation and authorization

The local API checks project ownership and creates a pending imported-model
row with a rolling per-owner allowance. Its short-lived SAS grants create
access to one object. The browser PUTs directly to Azurite. Completion checks
metadata, bounded file size, and SHA-256 of the downloaded bytes before marking
the row ready. A repeated completion returns the ready import. The source is
an `imported_model` artifact with no reconstruction job or provider ID.

Imports must be self-contained static GLB v2 files up to 16 MiB. The local
validator bounds metadata, binary views, accessors, scene depth and embedded
PNG/JPEG texture pixels. External or data URI resources, animations, skins and
sparse accessors are rejected. The allowed required extensions are
`KHR_materials_unlit` and `KHR_texture_transform`. The importer also accepts
`KHR_materials_sheen` and `KHR_materials_variants` as optional declarations.
Sheen textures must resolve to the same bounded embedded images, and variant
mappings must reference existing materials and variant indices. Other
extensions are rejected. The viewer can render sheen and uses the primitive's
default material for variants. LEGO conversion uses the base material and
geometry. The local form reports separate errors for unsupported extensions,
invalid GLB files, URI resources, resource limits and upload integrity.
After finalization, the worker performs the converter's geometry validation.
[Khronos GLB v2 format](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html).

Pending imports remain private. They expire with their upload URL. Startup
provisioning removes up to 100 expired pending imports per pass after a
ten-minute grace period. An interrupted browser upload can be started again.
A SAS does not carry a byte-count condition, so the API rejects oversized
declared sizes before issuing access and rejects mismatched or oversized bytes
before decoding or exposing the artifact.

The dedicated API and worker inject the same conversion source policy.
Production constructs neither this policy nor the development router.
The local route cannot be enabled by setting `APP_ENV` in a production image.

## Persistence, troubleshooting and limitations

Stop the stack before backing up the dedicated PostgreSQL and Azurite volumes.
Back up both volumes together with `.local-dev/runtime.env` using your normal
secure backup procedure; the credentials are needed to access the retained
services. Treat all three as private. The launcher does not remove volumes on
stop. Never use a volume-pruning command as a routine shutdown.

If setup or start fails, check that Docker Desktop is running with the WSL 2
Linux engine, that the listed loopback ports are free, and that the shell has no
`ITL_`, `COMPOSE_`, `DOCKER_HOST` or `DOCKER_CONTEXT` overrides. Run `status`
and inspect `.local-dev/vite.stderr.log` for frontend startup errors. Run
`verify` after startup to check local identity, permissions and connectivity.
An interrupted or expired upload needs a new import; only validated ready
imports can be opened. Allow active conversions to finish before stopping.

This workflow currently uses fixed ports, one Compose project and one local
credential directory. It does not support a second independent installation
running alongside the first through the documented launcher. The local stack
uses Azurite and PostgreSQL messaging in place of Azure Blob Storage and
Service Bus, disables paid reconstruction, and enables GLB import only in the
local application. It is not a hosted-production verification. Larger models
may exceed the local worker's resource budget; V8 remains limited to 2,500
pieces and subject to its independent mechanical audit.

## Azurite compatibility

Milestone 1 pinned 3.35.0. The retained files record the pin but give no reason
for choosing it over 3.38.0. Version 3.35.0 supports Blob service version
`2025-11-05`, while locked Azure Blob SDK 12.31.0 signs URLs with
`sv=2026-10-06`. The client's request version and the SAS signing version are separate.
A disposable strict 3.35.0 container returned 400 `InvalidHeaderValue` when a
request explicitly sent `x-ms-version: 2026-10-06`. It accepted the same SAS
when the header was omitted and passed the HTTP Blob suite with the client
pinned to `2025-07-05`. The bypass was unnecessary for those tested Milestone 1
requests. Milestone 2 pins Azurite 3.38.0 and uses its supported `2026-10-06`
version for authenticated local requests while keeping strict validation on.
Shared-key SAS over loopback HTTP remains specific to the emulator.
[Azurite release history](https://github.com/Azure/Azurite/releases)
and [Azurite's Blob API support](https://github.com/Azure/Azurite/blob/v3.38.0/README.md).

## Queue and recovery contract

- The dispatcher login can insert an identifier-only message. The conversion
  worker login can publish scheduled recovery deliveries, claim and settle
  deliveries. Neither can erase rows. The API and generation login have no
  access to the queue schema.
- PostgreSQL stores the availability time. A short transaction claims one due
  row using `FOR UPDATE SKIP LOCKED`, issues a fresh UUID token and gives it a
  30-second lock. A busy worker renews the delivery every 10 seconds. Renewal,
  completion, abandonment and dead-letter settlement require the current,
  unexpired token. An abandoned or expired row can be redelivered.
- The local receiver dead-letters exhausted deliveries after ten attempts.
  Reasons, descriptions, timestamps and bodies remain available after
  reconciliation. A dead-letter claim is also fenced. Completed and
  dead-lettered rows accumulate in the local volume.
- Queue claim tokens, application job attempt leases and outbox fencing tokens
  protect different transactions. The dispatcher commits queue publication
  independently from the outbox confirmation.
- A claim that expired before begin-send may be reclaimed. A crash after
  begin-send and before confirmation yields `attention_required` whether or not
  the queue INSERT committed. The dispatcher does not replay uncertain sends.
  An already committed queue message remains eligible for processing.
- A duplicate delivery for a live attempt schedules the existing lease
  recovery message. The application reconciles an expired job lease to the
  existing failed status and refunds once. After a crash following the Blob
  PUT, the canonical bytes can remain private with no completed artifact row.
  The existing worker contract allows that orphan and does not recover it as
  a successful job after the attempt expires.

## Reproduction and evidence

`verify` exercises real local Auth, RLS, role grants, strict Blob version
validation, SAS expiry and permissions, CORS, hash and bounded reads. It
also checks runtime egress and the local identity guard. The browser check
exercises real cross-origin PUT and GET. For the authenticated conversion test,
the fixture writes a synthetic ready artifact record and uploads the retained,
read-only BoomBox input. The Milestone 3 browser run instead uses the actual
local GLB import route.

```cmd
cd backend
set "ITL_RUN_LOCAL_WORKFLOW=1"
uv run --locked --no-sync pytest -q -s tests\test_local_conversion_workflow.py -k authenticated
set "ITL_RUN_LOCAL_FAILURES=1"
uv run --locked --no-sync pytest -q -s tests\test_local_conversion_workflow.py -k crash_recovery
set "ITL_RUN_LOCAL_FAILURES="
set "ITL_RUN_LOCAL_WORKFLOW="
uv run --locked --no-sync ruff check .
uv run --locked --no-sync ruff format --check .
uv run --locked --no-sync mypy app
uv run --locked --no-sync pytest -q tests\test_conversion_transport.py tests\test_worker_message_lock.py tests\test_outbox_dispatcher.py tests\test_outbox_auto_dispatch.py tests\test_outbox_run.py tests\test_conversions.py
uv run --locked --no-sync pytest -q tests\test_aci_bootstrap.py tests\test_artifact_read_urls.py tests\test_auth.py tests\test_blob_storage.py ^
  tests\test_blob_sweep.py tests\test_health.py tests\test_project_overviews.py tests\test_projects_and_uploads.py ^
  tests\test_reconstruction_provider.py tests\test_reconstructions.py tests\test_fal_reconstruction_provider.py ^
  tests\test_release_controller.py tests\test_worker_release_coordination.py
cd ..
docker build -t image-to-lego-m2-production:local backend
docker run --rm --network none --entrypoint /bin/sh image-to-lego-m2-production:local -ec "test ! -e /app/app/local_dev"
```

For the full offline backend suite, run `uv run --locked --no-sync pytest -q`
from `backend`. To run the PostgreSQL integration cases, set `TEST_DATABASE_URL`
for a separate disposable `image_to_lego_test` PostgreSQL database and run:

```cmd
set "REQUIRE_POSTGRES_INTEGRATION=true"
uv run --locked --no-sync pytest -q -m postgres_integration
set "REQUIRE_POSTGRES_INTEGRATION="
set "TEST_DATABASE_URL="
```

The crash suite stops and restarts the dedicated stack. Run it with the local
queue idle. To isolate the first restart scenario, use
`pytest -s tests/test_local_conversion_workflow.py::test_local_queue_and_crash_recovery[before_send_started]`
with the same opt-in environment variables. Each scenario has a deadline and
writes launcher and Compose output to `.local-dev/crash-recovery-*.log`.
One-shot fault processes exit at protocol boundaries and only the test rows'
timestamps are advanced to exercise PostgreSQL's expiry conditions.
The before-confirmation probes intentionally leave outbox evidence in
`attention_required`. The successful workflow keeps the new BoomBox outputs in
`.local-dev/milestone-2/` without replacing the saved baseline. Run the existing
PostgreSQL integration suite against a disposable database as documented in the
[testing guide](../testing/README.md).

To sample local resources from the repository root while the conversions run:

```cmd
docker compose --env-file .local-dev/runtime.env -f scripts/local-dev/compose.yaml exec -T conversion-worker grep VmHWM /proc/1/status
docker compose --env-file .local-dev/runtime.env -f scripts/local-dev/compose.yaml exec -T conversion-worker cat /sys/fs/cgroup/memory.peak /sys/fs/cgroup/memory.events /sys/fs/cgroup/cpu.max
docker compose --env-file .local-dev/runtime.env -f scripts/local-dev/compose.yaml stats --no-stream
```

## Milestone 2 changed files

| Area | Paths |
| --- | --- |
| Shared application | `backend/.dockerignore`, `backend/app/api/v1/reconstructions.py`, `backend/app/core/config.py`, `backend/app/workers/conversion_worker.py`, `backend/app/workers/message_lock.py` |
| Local runtime | `backend/app/local_dev/blob.py`, `backend/app/local_dev/config.py`, `backend/app/local_dev/jobs.py`, `backend/app/local_dev/queue.py`, `backend/app/local_dev/queue.sql`, `backend/app/local_dev/runtime.py`, `backend/app/local_dev/tools.py`, `backend/app/local_dev/verify.py` |
| Compose and verification | `scripts/local-dev.ps1`, `scripts/local-dev/compose.yaml`, `scripts/local-dev/crash-probe.py`, `backend/tests/test_conversion_transport.py`, `backend/tests/test_local_conversion_workflow.py` |
| Documentation | `README.md`, `docs/architecture/README.md`, `docs/development/local-infrastructure.md` |

## Observed behavior

The fresh Chrome profile passed direct upload, overwrite denial and download.
The retained Chrome profile recovered its Milestone 1 artifact after the
Azurite upgrade and full restart. The fresh profile also recovered its artifact
after a full restart. Both BoomBox modes used source SHA-256
`f8b918445ebdd006768232205a62f5182d2208ca57f84c6ccc084943c0bc8f15`.
Their canonical bytes matched the database and Blob hashes for each job.
Placement arrays, inventories and instruction guides differed from the saved
Windows baseline. The saved V8 artifact also predates the later merged V8
updates. The direct Windows Classic V4 control on the current code matched
the saved Windows artifact byte-for-byte and took 219.66 seconds. The direct
Linux control ran in the production image without network access and matched
the 749-piece local Linux artifact byte-for-byte in 135.38 seconds.

| BoomBox mode | End-to-end first run | Pieces, local / saved | Instruction steps, local / saved |
| --- | ---: | ---: | ---: |
| Classic V4 | 139.69 s | 749 / 740 | 128 / 130 |
| High Fidelity V8 | 95.22 s | 2,192 / 1,842 | 370 / 309 |

| Mode | Local canonical SHA-256 | Saved canonical SHA-256 |
| --- | --- | --- |
| Classic V4 | `d07b6d615069bdf2f6db145782b2dccc39c47460f5c62c9295d44adc8dce412f` | `e8e83732d5692ca9b0720fc57ff0f1b5ce9e30617b44c08d013fcf4e0b20d3df` |
| High Fidelity V8 | `250c170e25ca6b95fafbac3078fab8daacf2957e77273bde38fc129c5e9209b4` | `dcd9f14fef1613231db2f7bed27dbedae661a012f185a21da55b7049765ab7d3` |

The real database and storage crash suite passed in 177.43 seconds. It covered
scheduled and exclusive claims, renewal and abandonment, expiry and stale
tokens, a worker stopped before receiving an already published delivery,
a full stack restart, dispatcher crashes on both sides of publication, worker
exit during processing and after Blob publication, and dead-letter
reconciliation. The invalid-GLB test produced the existing safe failure and
a single refund. In the authenticated workflow, duplicate requests produced one
job and charge, changed idempotency input returned 409, a different owner was
denied artifact access and reconstruction submission returned 503. No
reconstruction job or provider task was created for the test accounts.

Both modes produced the same hashes again on the same Linux stack. The repeat
run measured 140.06 s end-to-end and 139.06 s from queue publication to
terminal state for Classic V4. High Fidelity V8 took 91.78 s end-to-end and
90.62 s from queue publication to terminal state. The latter intervals
include queue pickup and artifact finalization.

| Resource | Observed result |
| --- | ---: |
| Peak worker process RSS, Linux `VmHWM` | 1,960 MiB |
| Peak worker cgroup memory, `memory.peak` | 1,902 MiB |
| Peak sampled total across seven containers, Docker stats | 2,283 MiB |
| Peak sampled aggregate CPU across seven containers | 123.94% of one CPU |
| Sampled total after conversion | approximately 1,338 MiB |
| Worker CPU, memory and OOM kills | 1 CPU, 2 GiB, 0 kills |

These samples measure the seven Compose containers on one Docker Desktop
machine. The BoomBox control ran under the configured limit. Headroom for
larger inputs remains unmeasured. The host listener check found only the three
expected loopback ports for this project. The dispatcher and worker had
dedicated local credentials and no usable IPv4 or IPv6 default routes.

The synthetic fixture audit covered 14 jobs and nine canonical blobs. The
post-publication interruption left the one expected private orphan. Each job
had one charge, each failed job had one refund and no job had more than one
canonical artifact row or blob.

The focused transport and conversion run passed 77 tests. The adjacent API,
Blob, provider and release regression run passed 126 tests. The disposable
PostgreSQL run passed 50 tests. The authenticated Compose workflow passed all three cases and the
fault suite passed its single multi-scenario test. Ruff lint, Ruff formatting
and strict mypy passed. The production Docker build passed, imported
`app.main` offline, and had no `app/local_dev` directory. Production Service
Bus checks exercised the SDK boundary with fakes. Hosted smoke testing is
outside this milestone.

The broad offline backend run was stopped after more than 22 minutes while
it was still executing geometry regressions. It has no overall pass result.

## Milestone 3 changed files

| Area | Paths |
| --- | --- |
| Shared API and worker | `backend/app/main.py`, `backend/app/api/v1/artifacts.py`, `backend/app/api/v1/projects.py`, `backend/app/domain/artifacts.py`, `backend/app/domain/projects.py`, `backend/app/repositories/sqlalchemy_conversion.py`, `backend/app/repositories/sqlalchemy_projects.py`, `backend/app/repositories/sqlalchemy_uploads.py`, `backend/app/services/artifacts.py`, `backend/app/workers/conversion_worker.py` |
| Local API and runtime | `backend/app/local_dev/config.py`, `backend/app/local_dev/glb.py`, `backend/app/local_dev/imports.py`, `backend/app/local_dev/jobs.py`, `backend/app/local_dev/runtime.py`, `backend/app/local_dev/tools.py`, `backend/app/local_dev/verify.py` |
| Frontend entry and API | `frontend/vite.local.config.ts`, `frontend/tsconfig.node.json`, `frontend/src/appRoot.tsx`, `frontend/src/main.tsx`, `frontend/src/runtimeConfig.ts`, `frontend/src/lib/supabase.ts`, `frontend/src/api/client.ts`, `frontend/src/schemas/projects.ts`, `frontend/src/hooks/useProjects.ts`, `frontend/src/local_dev/main.ts`, `frontend/src/local_dev/endpoints.ts`, `frontend/src/local_dev/GlbImportForm.tsx` |
| Studio UI | `frontend/src/pages/ProjectPage.tsx`, `frontend/src/components/AuthenticationForm.tsx`, `frontend/src/components/BrickProgress.tsx`, `frontend/src/components/ModelViewer.tsx`, `frontend/src/components/NewProjectDialog.tsx`, `frontend/src/components/PartsListWorkspace.tsx`, `frontend/src/components/ProjectPreview.tsx`, `frontend/src/components/ProjectStatusPanel.tsx`, `frontend/src/components/projectImportContext.ts` |
| Setup and regression tests | `scripts/local-dev.ps1`, `scripts/local-dev/compose.yaml`, `scripts/local-dev/gateway.conf`, `backend/tests/test_local_glb_import.py`, `frontend/src/ProjectFlows.test.tsx` |
| Documentation | `README.md`, `docs/architecture/README.md`, `docs/development/local-infrastructure.md` |

### Milestone 3 test commands

Run these from the repository root after starting the dedicated stack.

```cmd
cd backend
set "ITL_RUN_LOCAL_WORKFLOW=1"
uv run --locked --no-sync pytest -q tests\test_local_glb_import.py
set "ITL_RUN_LOCAL_WORKFLOW="
uv run --locked --no-sync ruff check .
uv run --locked --no-sync ruff format --check .
uv run --locked --no-sync mypy app
cd ..\frontend
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run test -- --run
npm.cmd run build
cd ..
docker build -t image-to-lego-m3-production:local backend
```

The frontend regression run passed 186 tests with ESLint, strict TypeScript
checking, and the production Vite build. The production bundle scan found
neither the import route nor its entry and form. The batch of focused backend
checks passed 86 tests with one opt-in skip, and the conversion-focused check
passed another 15 tests. The live GLB import file passed all 11 tests, including
cross-owner, malformed input, hash, size, and concurrent finalization checks.
The disposable PostgreSQL suite passed all 50 cases. Ruff lint, formatting,
strict mypy, and the production backend image build passed. The production
image could not expose the local route even with `APP_ENV=local`.

The isolated verification checked Auth origin restrictions, JWT rejection, RLS,
Blob permissions and byte integrity. No dedicated runtime container had an
external default route. Kernel probes rejected IPv4 and IPv6 external traffic
from the API, dispatcher, and worker.

Initial Chrome verification used a browser-only loopback mapping while a
pre-existing Vite process occupied 5173. After the owner authorized stopping
that process, the managed Vite server started directly on 127.0.0.1:5173. The
temporary listener was stopped. The API pool stays at two connections, within
the three-connection local role limit.

### Browser and artifact results

Chrome registered and signed in, imported BoomBox, previewed the textured
source, ran Classic V4 and High Fidelity V8, and restored queued, running,
successful and failed jobs. The run refreshed a queued and a running
conversion, moved to the dashboard and back during processing, and recorded
one submission for the repeated-click Classic action. The database audit
confirmed both Classic and High Fidelity jobs on the same project, one
credit charge per audited success, one refund for the failed conversion, and
one canonical blob per success. A second account was denied the project,
job, and artifact. A malformed import was rejected. Avocado provided the
additional source control.

| Browser result | Pieces | Inventory and purchase rows | Instruction steps | Queue publication to terminal |
| --- | ---: | ---: | ---: | ---: |
| BoomBox Classic V4 | 749 | 43 | 128 | 287.99 s |
| BoomBox High Fidelity V8 | 2,192 | 46 | 370 | 120.13 s |
| Avocado Classic V4 | 853 | 47 | 145 | 134.00 s |

Each canonical download matched a fresh, offline run of the current Linux
converter with the same source and settings, byte-for-byte. The downloaded
source hashes matched the inputs. Inventory and purchase quantities matched
the placements by part and color. Both instruction representations covered
each placement once. The first Classic timing includes the deliberately
interrupted delivery and a concurrent regression run. It measures the local
workflow, including queue pickup and publication.

Classic V4 reached 1,816 MiB process RSS and 1,758 MiB cgroup memory in the
recorded browser run. Peak sampled memory across the seven Compose services
was 1,995 MiB. The temporary Vite process reached 303 MiB peak Windows RSS.
These samples measure the dedicated project and its Vite process separately
from the unrelated Supabase stack and Chrome.

Evidence is under the ignored `.local-dev/milestone-3/` directory. It includes
screenshots, measurements, fresh converter controls, CSV and artifact checks,
and browser origin and restart results. Keep the Chrome profile and its test
credentials local.

The managed Windows CMD stop removed the Vite listener and shut down the
dedicated containers. Start restored the listener at 127.0.0.1:5173.
The same Chrome profile reopened BoomBox High Fidelity and Avocado directly
on that port and retrieved the same persisted artifact identifiers. The
official `local-dev.cmd verify` command passed after this restart. The
managed application was left running for review.
