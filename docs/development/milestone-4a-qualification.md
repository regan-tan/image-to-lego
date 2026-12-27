# Milestone 4A focused qualification

Branch `feature/local-development-environment`, baseline `b8d4f67`. The original
Milestone 1–4 evidence remains in place. New local logs and the disposable copy
are under the ignored `.local-dev/milestone-4/` directory.

## Original backend failures

The retained progress report records the original run as 1,051 passed, 50 skipped
and two failed in 10:00:19. It records an isolated pass for both with a
workspace-local pytest temporary directory. I found no original pytest console
transcript, JUnit result or failure artifact containing either exact original
traceback in the retained milestone directories or accessible test temporary
directories. The assertions and conditions below are from new runs.

| Original failing test | Focused result |
| --- | --- |
| `test_runner_writes_aligned_previews_and_canonical_exports` | Both unchanged baseline and uncorrected candidate reproduced a Windows `PermissionError [WinError 5]` replacing `run-state.tmp` with `run-state.json`. The baseline module run also failed the cap assertion at line 309 with `failed` in place of `incomplete`, worker exit 1 during volume classification. An isolated baseline run failed earlier at the expected-zero subprocess assertion and preserved the replacement traceback at assembly export. The candidate reproduced the replacement error during volume classification. One workspace-temp baseline repetition also hit the existing 40-second subprocess timeout. The Windows failure is reproducible on the baseline. The exact manifestation in the ten-hour run and the cause of the separate timeout remain unverified. |
| `test_high_fidelity_recovers_a_sub_stud_support_missed_by_center_scans[False]` | Passed on both trees in the two-module Windows runs, isolated repetitions and the focused preceding-group checks. The original assertion failure, resource state and trigger remain unresolved. The result does not exclude a dependency on earlier tests or broader resource conditions. |

The isolated baseline was created with `git archive b8d4f67` and used the
candidate's locked Windows Python 3.12.14 environment and pytest 9.1.1. The module
runs exercised the runner and adaptive tests in collection order. Additional
comparisons exercised the adjacent V8.11 visibility module followed by V8.12
adaptive tests, and both targets with the Windows default or workspace-local temp
directory. Raw focused logs are named `baseline-windows-*.log`,
`candidate-windows-*.log`, and `*-high-fidelity-preceding-group.log`.

The offline V8 runner now retries atomic replacement only for Windows access
denied and sharing violations. Six total attempts allow up to 50 ms of waiting.
A regression test forces one denied replacement and verifies the final state
and absence of a temporary file. A Windows control independently reproduced
WinError 5 with a held reader, then verified a successful atomic write after the
reader released the file. The cap assertion includes subprocess output
when it fails. The corrected Windows two-module run passed all 43 tests.
The Classic V4 and High Fidelity V8 conversion implementations, catalogues and
geometry assets have no Git diff against the baseline. The modified
offline V8 script only changes diagnostic state-file I/O.

## Crash recovery

Milestone 2 durable evidence shows both fenced dispatcher outcomes,
two worker lease-expiry failures and a failed retry-exhaustion job with its dead
letter. The Milestone 4 evidence has two settled queue-only fencing fixtures
followed by the 15:12:53 UTC conversion fixture. Its outbox reached
`delivered`, the dedicated database/API/consumers restarted, and its single
queue row settled with job success. There is no later crash fixture from that
run. The retained activity sample had no database blockers, zero outstanding
deliveries, one dead letter, and the original uncertain publication with zero
deliveries. Container inspection showed no OOM kills. Recent worker and
dispatcher logs and the current database snapshot cannot reconstruct historic
database waits. No original hung-process trace was retained.

A disposable independent reproduction traced the stop and start commands
separately. The launcher logged Vite readiness and exited, while Windows still
reported a sharing violation on the launcher's redirected output file. This
demonstrates that a descendant retained the output handle at the restart step.
Waiting for pipe EOF in the original `subprocess.run(capture_output=True)`
explains the observed stall. The original Python call stack was unavailable
for direct confirmation. Durable state shows application recovery completed.

The harness now runs seven individually selectable scenarios with explicit
deadlines, step markers and file-backed subprocess logs that remain available
after a launcher exits. On failure it reports case-scoped job, outbox, delivery
and PostgreSQL lock state when available. It observes scheduled recovery
deliveries through settlement before a separate scenario claims from the same
queue. These changes affect the test harness. Dispatcher fencing, worker leases,
refunds and queue behavior retain their application semantics.

The corrected `before_send_started` scenario passed independently in 76.32
seconds. The full run passed all seven crash scenarios in 428.53 seconds.
It verified exclusive claims and stale-token rejection, recovery before send
started across a full restart, both uncertain-publication cases, both
worker-lease failure points, and terminal dead-letter reconciliation. Each
intentional worker failure and delivery exhaustion refunded its charge once.
The queue rows, failed jobs, unregistered Blob and uncertain outboxes remain
available for review.

## Disposable clean installation

A copied source tree contains the launcher with only qualification-specific
names and ports. Compose project `image-to-lego-local-m4a` has its own image
tag, database and Blob volumes, network and generated credential directory.
The temporary loopback ports are 5183 and 55521–55523. All changes for those
ports are inside the ignored copy. The original launcher and its running
environment retain 5173 and 55421–55423, so no retained conversion or unrelated
Supabase container needed to stop.

The actual `scripts\local-dev.cmd setup` installed locked dependencies and the
pinned CLI, generated credentials and built the image. Actual `start` brought
up PostgreSQL 17, recorded all 14 migrations, initialized a private Azurite
container and brought up Auth, API, dispatcher, worker and Vite. The API
acceptance control registered and signed in, imported Avocado through the
normal direct-to-Blob endpoint, and verified the source bytes and cross-account
denial. High Fidelity V8 moved through queued, running and succeeded. It wrote
one canonical model with 1,611 placements and incurred one charge. Actual
launcher stop/start preserved the project and job references, source bytes and
canonical bytes. The model SHA-256 was
`531c3f3776d6aff3a5b1ec795a19e0ffc6cebba92646db957ecb35cc7c8cc21b`.
Logs are `fresh-setup.log`, `fresh-start.log`, `clean-workflow.log` and
`clean-workflow-{stop,start}.log`. The fresh stack passed all 11 GLB tests and
the launcher's Auth, PostgreSQL, Blob and egress checks, recorded in
`fresh-glb-tests.log` and `fresh-verify.log`. The disposable stack was stopped
after its actionable jobs and deliveries settled. Both disposable volumes
remain intact. The original seven containers stayed up, and both its API
health endpoint and the Vite page returned HTTP 200 after the disposable stack
stopped. Approval is required before disposable-volume cleanup.

## Security and production parity

The review covers the cumulative tracked diff and every untracked candidate
path against `b8d4f67`, including the local bootstrap and probes.

| Area | Review result |
| --- | --- |
| Auth and ownership | The normal JWT verifier is unchanged. It verifies a signed allowlisted ES256 or RS256 token, JWKS key selection, issuer, audience, expiry and required identity claims before establishing owner context. Local startup checks the database marker and the one expected JWK. Local password-only mode disables OAuth and URL session detection. Owner-scoped queries and RLS cover project, upload, job and artifact access. Prior live Auth and cross-account tests remain in evidence. |
| PostgreSQL | Application and worker roles are separate, lack RLS bypass and use scoped capability memberships. Dispatcher has publication capability and lacks ordinary owner data access or queue settlement capability. RLS identity uses the existing transaction-scoped setter. Application migrations are unchanged. The marked local bootstrap installs its separate queue schema and narrowly grants queue publishing and settlement. |
| GLB and cleanup | Pending metadata and short-lived create-only Blob access are owner-scoped. Type, size, SHA-256, embedded buffer/texture restrictions and structure bounds are validated before ready. The conditional owner-and-expiry update is concurrency-safe, and an already-ready import returns the same result. The startup sweep handles expired pending items after a grace period in bounded batches and removes metadata only after Blob deletion. The prior live GLB suite covered malformed, duplicate, concurrent and cross-owner cases. |
| Queue, credits and artifacts | Claims use a fresh token and expiry. Renew, complete, abandon and dead-letter operations require the current unexpired token. The production Service Bus adapter retains SDK settlement and renewal. The existing transactional outbox and credit rules govern charges and idempotent refunds. Worker-attempt ownership fences success, and canonical Blob publication remains create-only with byte/hash checks and one visible result. A crash after Blob upload can retain unregistered bytes as reconciliation evidence. |
| Frontend and network isolation | Local Vite uses fixed loopback origins, strips external font links, rejects environment overrides, and constrains requests with CSP. The imported-GLB viewer disables external decoders. The form verifies the Blob origin and disallows upload redirects. Compose runtime services use the internal network, with gateway ingress restricted to loopback and default routes removed. Fresh launcher verification passed role, identity, storage and kernel egress probes. HTTP checks confirmed the CSP used each stack's dedicated loopback ports. |
| Production build | Backend image built and excluded `app.local_dev` and local routes even with `APP_ENV=local`. Production frontend image built, excluded the local entry and GLB import UI, and generated runtime config with synthetic settings and `nginx -t` on a network-disabled container. Auth, production queue defaults and Azure storage adapters remain available in their usual entry points. |
| Secrets | Candidate paths and Git ignore rules separate local credentials, runtime files, browser profiles, evidence and private fixtures from version control. The reviewed candidate paths contained no matching private key or JWT literals. Neither lockfile changed. |

Before the security update, clean npm installation reported 18 advisories. On 2026-12-27, `npm audit
--omit=dev` reported five affected package entries in the unchanged lockfile,
which is identical to merged main at `b8d4f67`. The entries are not five
independent vulnerabilities: some aggregate multiple advisories, and
`react-router-dom` inherits its finding from `react-router`.

| Package and relationship | Advisory and severity | Applicability and compatible remediation |
| --- | --- | --- |
| `cross-spawn` 7.0.6, transitive through Drei → cross-env | [GHSA-ghv9-86vm-4v8m](https://github.com/advisories/GHSA-ghv9-86vm-4v8m) critical; [GHSA-m6qr-m48x-3xhh](https://github.com/advisories/GHSA-m6qr-m48x-3xhh) and [GHSA-w3gc-668g-rf8f](https://github.com/advisories/GHSA-w3gc-668g-rf8f) high | Windows command spawning with attacker-controlled arguments is the concern. Browser code cannot directly spawn processes; the local tooling path still warrants review. 7.1.1 addresses all three and satisfies the existing `^7.0.1` range. |
| `fast-uri` 3.1.8, transitive via dev dependency `ajv`, also an optional peer of the production resolver | [GHSA-w74x-v6f9-j3xg](https://github.com/advisories/GHSA-w74x-v6f9-j3xg) and [GHSA-wjr9-j795-jxcr](https://github.com/advisories/GHSA-wjr9-j795-jxcr) moderate; [GHSA-xhq7-xmqj-769h](https://github.com/advisories/GHSA-xhq7-xmqj-769h) and [GHSA-333x-w4r6-6crp](https://github.com/advisories/GHSA-333x-w4r6-6crp) low | URI normalization/scheme confusion; actual runtime reachability remains to be verified. 3.1.9 satisfies `ajv`'s `^3.0.1` range. |
| `react-router` 7.18.3, transitive via `react-router-dom` | [GHSA-2rq8-3rm6-2w8f](https://github.com/advisories/GHSA-2rq8-3rm6-2w8f) and [GHSA-qhgm-jj2j-75wj](https://github.com/advisories/GHSA-qhgm-jj2j-75wj) high; [GHSA-mjj8-rxh9-q8f5](https://github.com/advisories/GHSA-mjj8-rxh9-q8f5) moderate | The app uses client-side BrowserRouter, not server rendering; applicability of the remaining affected paths needs confirmation. 7.18.5 addresses all listed issues. |
| `react-router-dom` 7.18.3, direct | npm reports moderate, inherited from `react-router` above | Upgrade the pair together to 7.18.5, within the existing `^7.18.3` range. |
| `zod` 4.6.5, direct | [GHSA-mrhx-c7xc-m3w5](https://github.com/advisories/GHSA-mrhx-c7xc-m3w5) high | Browser validation consumes API model data and has arrays without upper length bounds. Large arrays with failing elements can exhaust client memory; attacker control of such a response has not been established. 4.6.6 is within `^4.6.5`. |

These historical findings predate this change. Security PR #128 subsequently
updated the dependencies on main; see the final integration section below and
`docs/testing/frontend-dependency-security.md` for the complete review.

Read-only GitHub verification found `ACI_WORKER_RELEASES_ENABLED`,
`AZURE_COMPUTE_DEPLOYMENTS_ENABLED` and `AZURE_DEPLOYMENTS_ENABLED` all
`false`. Deploy API outbox dispatcher, Dispatch submission outbox, Prepare credit
initial release and Publish bootstrap images were all `disabled_manually`.
CI and Diagnose deployment database access were active. The diagnostics workflow
was not invoked. Repository workflow files match the baseline, including the
literal `false` deployment gate in CI.

## Human Chrome acceptance

On 2026-12-27 the project owner reported personally completing all 13 manual
Chrome acceptance checks successfully, including High Fidelity Avocado conversion
and persistence after restarting the local stack. This is human-reported acceptance;
the individual observations and totals were not independently captured here.
The following instructions preserve the original acceptance procedure.

1. Open `http://127.0.0.1:5173` in a fresh Chrome profile. Register with a
   throwaway local email and password, sign out and log in with the same details.
2. Create a project named `M4A Avocado V8`. In **Source GLB**, choose
   `artifacts/catalog-expansion/milestone-11a/inputs/Avocado.glb`, then click
   **Import GLB**. Confirm the source loads, has texture and rotates with drag.
3. Select **High fidelity — V8** and set **Maximum parts** to **2,500**. Click
   **Convert to LEGO** once. Record the project URL and displayed progress.
   Refresh during queued or running state and confirm the same job resumes
   polling and produces one result. Record which nonterminal state you refreshed.
4. Confirm the LEGO preview renders and can be rotated. Under **Parts list**,
   compare total part count to the quantity sum in `lego-parts-list.csv`. Use
   **Download purchase CSV** and check the quantities agree with the displayed
   purchase-verified subtotal. Record both totals and row counts.
5. Open **Build guide**. Use **Next** and **Previous**. Select the final step
   using the step-number control, then confirm **Build complete** and the
   displayed built-part count match the full assembly. Record the step count.
6. As the owner, download **3D model (.glb)** and **LEGO model (.json)** and check
   that both files open. In a separate Chrome profile, log in as another local
   user and open the saved project URL. Confirm access fails. Record the
   authorization outcome without including signed URLs, tokens or credentials.
7. Once retained application conversions are terminal, run
   `scripts\local-dev.cmd stop` and `scripts\local-dev.cmd start` from the
   repository root. Reload your saved project in the owner profile. Confirm the
   source, result, inventory, build guide and downloads persist. Compare
   `Get-FileHash -Algorithm SHA256` for the two downloads before and after restart.

The owner's reported acceptance completes the manual check; exact recorded totals
and download hashes were not supplied.

## Regression and proposed PR

Focused checks passed separately. The transport, auth, artifact and conversion
group passed 93 tests. The health, project, upload, reconstruction and GLB group
passed 81 tests with one opt-in live test skipped. The two adjacent High Fidelity
modules passed 24 tests on each tree. Backend Ruff lint, Ruff formatting and
strict mypy passed. Frontend ESLint, TypeScript, 186 Vitest tests and the
production build passed.

On the eventual draft PR, use the existing `pull_request` CI event and verify the
Backend, Backend PostgreSQL integration, Backend image, Frontend and Release
safety jobs. The Backend job checks out the PR merge SHA on Ubuntu, installs
locked dependencies with Python 3.12 and uv, and runs `uv run pytest -q`.
Record the merge SHA, job URL, counts and exact failure tracebacks. If a hosted
job reaches its time limit, propose an explicit CI-only matrix before
changing workflows. Partition the sorted collection by test module, maintain
pytest's order within each module, and archive each shard's collection, console
log and JUnit report. Require the union of shard node IDs to match the full
collection with no duplicates, and require the isolated PostgreSQL job to pass.
The draft PR and all Git operations that publish it require approval.

### Proposed commit inventory

One cohesive commit, `Add isolated Windows development and conversion qualification`.
Its review inventory is the union of `git diff --name-only b8d4f67` and
`git ls-files --others --exclude-standard`. It includes root ignore and checkout
rules, README and architecture, the production-boundary changes, local backend
Auth/GLB/Blob/queue bootstrap, worker transport and fencing tests, shared project
and inventory UI, the local-only frontend entry, launcher and probe files, and
this report. Focused recovery adds the offline V8 state-file regression and the
crash harness correction. Ignored runtime evidence and disposable state stay
outside the commit.

<details>
<summary>Exact candidate paths</summary>

**Tracked changes**

- `.gitattributes`
- `.gitignore`
- `README.md`
- `backend/.dockerignore`
- `backend/app/api/v1/artifacts.py`
- `backend/app/api/v1/projects.py`
- `backend/app/api/v1/reconstructions.py`
- `backend/app/core/config.py`
- `backend/app/domain/artifacts.py`
- `backend/app/domain/projects.py`
- `backend/app/main.py`
- `backend/app/repositories/sqlalchemy_conversion.py`
- `backend/app/repositories/sqlalchemy_projects.py`
- `backend/app/repositories/sqlalchemy_uploads.py`
- `backend/app/services/artifacts.py`
- `backend/app/workers/conversion_worker.py`
- `backend/app/workers/message_lock.py`
- `backend/scripts/run_geometry_first_v8.py`
- `backend/tests/test_geometry_first_v8.py`
- `docs/architecture/README.md`
- `frontend/src/ProjectFlows.test.tsx`
- `frontend/src/api/client.ts`
- `frontend/src/components/AuthenticationForm.tsx`
- `frontend/src/components/BrickProgress.tsx`
- `frontend/src/components/ModelViewer.tsx`
- `frontend/src/components/NewProjectDialog.tsx`
- `frontend/src/components/PartsListWorkspace.tsx`
- `frontend/src/components/ProjectPreview.tsx`
- `frontend/src/components/ProjectStatusPanel.tsx`
- `frontend/src/hooks/useProjects.ts`
- `frontend/src/legoPartsList.test.ts`
- `frontend/src/legoPartsList.ts`
- `frontend/src/lib/supabase.ts`
- `frontend/src/main.tsx`
- `frontend/src/pages/ProjectPage.tsx`
- `frontend/src/runtimeConfig.ts`
- `frontend/src/schemas/projects.ts`
- `frontend/tsconfig.node.json`

**New paths**

- `backend/app/local_dev/__init__.py`
- `backend/app/local_dev/blob.py`
- `backend/app/local_dev/config.py`
- `backend/app/local_dev/glb.py`
- `backend/app/local_dev/imports.py`
- `backend/app/local_dev/jobs.py`
- `backend/app/local_dev/queue.py`
- `backend/app/local_dev/queue.sql`
- `backend/app/local_dev/runtime.py`
- `backend/app/local_dev/tools.py`
- `backend/app/local_dev/verify.py`
- `backend/tests/test_conversion_transport.py`
- `backend/tests/test_local_conversion_workflow.py`
- `backend/tests/test_local_glb_import.py`
- `docs/development/local-infrastructure.md`
- `docs/development/milestone-4a-qualification.md`
- `frontend/src/appRoot.tsx`
- `frontend/src/components/projectImportContext.ts`
- `frontend/src/local_dev/GlbImportForm.tsx`
- `frontend/src/local_dev/endpoints.ts`
- `frontend/src/local_dev/main.ts`
- `frontend/vite.local.config.ts`
- `scripts/local-dev.cmd`
- `scripts/local-dev.ps1`
- `scripts/local-dev/.gitattributes`
- `scripts/local-dev/browser-check.html`
- `scripts/local-dev/compose.yaml`
- `scripts/local-dev/crash-probe.py`
- `scripts/local-dev/gateway.conf`
- `scripts/local-dev/mark-database.sh`

</details>

### Draft PR description

Add an isolated Windows development environment using local Supabase Auth and
PostgreSQL, Azurite, and a fenced PostgreSQL queue for conversion. Add owner-
scoped GLB import and restore job and model state across refresh and restart.
Preserve production adapters and production bundle boundaries. Fix the inventory
combination label and Windows checkout handling for the frontend startup script.

Qualification covers retained BoomBox controls, a fresh disposable stack,
targeted conversion and recovery checks, and offline production build checks.
Include the unresolved original High Fidelity failure and its missing traceback,
the owner's completed browser acceptance, the updated audit results, and the
actual GitHub CI outcomes.

## Final integration qualification

The approved 68-path implementation was committed as
`ebadd1700c33f661f66e69d28bc667e241ffceb4`. Merged main at
`537fb68a2a240207b974e418437f96b72e029c59` contains security PR #128;
merge commit `09c48f3b4b80af290958debbc8170afc2403b435` integrates it. The
68 paths listed above are the feature diff against that main commit. Production
conversion algorithms, migrations and Terraform have no diff. Classic V4
remains the default; High Fidelity V8 remains opt-in and capped at 2,500 parts.
The Windows frontend entrypoint has LF attributes and LF checkout bytes.

On 2026-12-27 a clean npm installation and both full and production-only audits
reported zero findings. Frontend ESLint, TypeScript, 186 tests and production
build passed. Backend Ruff lint and formatting and strict mypy passed. The
focused backend suite passed 130 tests with one opt-in test skipped; the
disposable loopback PostgreSQL integration suite passed 50 tests with no skips. Both production
images built; the backend image excluded `app.local_dev`, while the frontend
image served the page and runtime configuration offline and excluded the local
entry. After restoring the local frontend installation, loopback checks of the
local Vite entry, its transformed module and API health all returned HTTP 200.
These smoke checks do not repeat the owner's 13 manual acceptance checks.

The initial npm install encountered a locked Windows Vite binary. Only the
identified Vite process was restarted after installation; existing services,
volumes and prior logs were preserved. The first disposable archive attempt was
invalid due to PowerShell binary piping; the clean copy was made using a binary
archive file. Vite still reports its existing large-chunk and runtime-config
warnings. The original High Fidelity test failure and its trigger remain
unexplained despite the successful GitHub CI run below.

Draft PR: https://github.com/regan-tan/image-to-lego/pull/129. The initial
integration CI run is https://github.com/regan-tan/image-to-lego/actions/runs/52077710040
on head `5db6e29f5bb73a0bf3d8d0caa3013d2f3ff5c4e9` completed successfully.
The backend job ran the full suite: 1,049 passed, 61 skipped, two warnings.
The PostgreSQL integration job passed 50 tests with no skips; frontend passed
186 tests and its production image startup check. Detect changes, backend image
and release safety also passed. Terraform and Deploy development were skipped.
The results are for that head; this report update requires a new CI run for its
own head.
