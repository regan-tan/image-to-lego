# System architecture and implementation boundaries

The [local Windows infrastructure profile](../development/local-infrastructure.md) uses
real Supabase Auth and PostgreSQL with Azurite for direct Blob transfers. Its
conversion jobs use the same dispatcher and worker with a fenced PostgreSQL queue.
The isolated Vite entry reuses the studio UI and adds authenticated GLB import.
Projects restore conversion state from persisted owner-scoped records.
Reconstruction submission is disabled in this profile.

**Current scope:** Authenticated project and artifact workflows, direct Azure Blob upload,
queued fal.ai/TRELLIS reconstruction, conversion API/worker/frontend integration, and the
versioned GLB-to-LEGO converter are implemented in this repository. The development Azure
resources are inventoried, but deployment readiness, release-gate activation and heavy-load
performance must be verified separately from repository code.

See [**as-built design choices and trade-offs**](design-choices.md) for concise rationales,
alternatives, and limitations. Some historical ADRs retain earlier proposed cloud topologies.

The diagram below emphasizes application data flow; the actual Azure hosting topology is shown
in the [root README](../../README.md#3-system-architecture).

```mermaid
flowchart LR
    Web["React / Vite SPA<br/>Auth + project/upload UI"] -->|"Bearer access token<br/>metadata REST /api/v1"| API["FastAPI API<br/>profile + projects + uploads"]
    API -->|"JWKS signature verification<br/>implemented"| Supabase["Supabase Auth<br/>identity source"]
    API -->|"owner-scoped metadata<br/>implemented"| SupabaseDb["Supabase PostgreSQL<br/>projects + artifact lifecycle"]
    API -->|"single-blob create-only SAS + declared-metadata confirmation<br/>implemented"| Blob["Azure Blob Storage<br/>private source images"]
    Web -->|"direct HTTPS PUT<br/>binary never enters API"| Blob
    API -->|"job/run + submission intent<br/>one transaction"| Outbox[("PostgreSQL submission outbox")]
    API -->|"optional post-commit trigger"| Dispatcher["Fenced outbox dispatcher<br/>private database login"]
    Dispatcher -->|"identifier-only message"| GenerationBus["Azure Service Bus<br/>generation queue"]
    GenerationBus -->|"at-least-once delivery"| GenerationWorker["Python generation worker"]
    GenerationWorker -->|"submit/status/result"| Fal["fal.ai / TRELLIS"]
    GenerationWorker -->|"validated source + canonical GLB"| Blob
    Dispatcher -->|"identifier-only message"| ConversionBus["Azure Service Bus<br/>conversion queue"]
    ConversionBus -->|"at-least-once delivery"| ConversionWorker["Python conversion worker"]
    ConversionWorker -->|"verified GLB + canonical LEGO JSON"| Blob
```

## Dependency boundaries

The [mechanical connector metadata](mechanical-connector-metadata.md) defines
the calibrated `vertical-stud-v1` representation. Production
`stud-connectivity-v1` buildability resolves verified metadata, transforms it
to world coordinates, and uses the generic matcher to create direct support
edges. surface-grid-v4 first preserves its ordinary rectangular CP-SAT result.
If a verified locked receiver is unsupported, it runs a deterministic bounded
local replacement over only affected rectangles: frozen verified structure can
act as support anchors, every selected rectangle remains directly supported,
and local selected parts are capped relative to the mutable baseline,
unsupported consumers, and boundary contacts. Mechanically unevaluated locked
wedges do not become support consumers or producers. The complete final model
is checked with `stud-connectivity-v1`; its public semantics and version remain
unchanged.

The opt-in `geometry-first-v8-high-fidelity` mode uses the same versioned
request, durable conversion run, worker and canonical JSON artifact. The
converter selects a width from the piece budget and source envelope before
scanline sampling. It builds an adaptive shell and ground foundation from the input GLB.
If most of the shell cannot reach the ground, or the scan produces no shell,
it also checks for cells intersected by source triangles within the sampling
budget. This recovers thin contacts while retaining the scanline cavity mask.
The converter checks oriented candidate bodies and studs against that mask
and independently audits the final assembly. Construction and audit
limits are part of this mode's contract and the worker publishes only after
they pass. The canonical upright marker selects reviewed authored geometry in
the existing viewer. [Local verification and limits](../testing/high-fidelity-integration.md) ·
[Thin contact recovery results](../testing/v82b-general-input-fidelity.md)

Runtime dependencies point inward:

```text
API route -> application service -> repository/provider protocol -> infrastructure adapter
```

- Route handlers translate HTTP input/output and remain free of SQL and provider-specific code.
- Services own validation, business rules, and orchestration.
- Purpose-specific repositories isolate PostgreSQL persistence. There is no generic repository base class.
- The reconstruction protocol owns provider-neutral request/status models. The fal.ai adapter translates TRELLIS queue responses at this boundary.
- Binary content belongs in Azure Blob Storage; PostgreSQL stores artifact metadata and blob names only.
- The pure converter core is independent of application infrastructure. CPU-intensive mesh
  conversion runs in an independently deployed worker image, never in a request handler or FastAPI
  `BackgroundTasks`.

## Job delivery and idempotency

Azure Service Bus is the durable transport for generation and conversion. Delivery is at least once,
so both workers treat duplicate messages as normal. The database uniqueness constraint on
`(project_id, type, idempotency_key)` establishes the API idempotency boundary. Once persisted,
`provider_job_id` prevents normal duplicate delivery from submitting another paid fal request. Unique
partial indexes make output artifact publication idempotent for each reconstruction and conversion job.

The API creates each durable job/run and submission-outbox intent in one transaction. When
`OUTBOX_AUTO_DISPATCH_ENABLED` is enabled and its separate
`OUTBOX_DISPATCHER_DATABASE_URL` is configured, a newly committed `201 Created` schedules one bounded
best-effort dispatcher pass after the response path; idempotent `200` replays do not. The dispatcher
uses its private database role, claims and fences each intent, and then publishes the existing
identifier-only queue message. It preserves uncertain-publication handling and leaves failed work in the
durable outbox for the GitHub Actions dispatcher to recover. The conversion worker atomically claims
queued work, verifies the reconstructed GLB SHA-256, and uses create-only canonical Blob naming plus the
output index to make duplicate delivery harmless. If a generation worker crashes after claiming a
provider submission but before persisting its ID, later delivery treats the running, ID-less job as
ambiguous: it waits while the claim is fresh and then fails it unconfirmed rather than risking duplicate
paid work. The design does not claim distributed exactly-once delivery.

## Credit admission

Credit balances and immutable transactions are PostgreSQL records, not browser state. A job
creation transaction lazily initializes an account once with its protected 10-credit starter balance, locks that
account, checks per-type active and rolling 24-hour limits, charges the protected policy cost, and writes
the job ledger entry before the run/outbox intent is committed. The unique charge-per-job key makes
an idempotent request replay free. Worker terminal transitions to `failed` or `canceled` call the
same-database refund function; a unique refund-per-job key makes duplicate delivery harmless.

The API exposes only the authenticated owner’s balance and paginated ledger entries at `GET
/api/v1/credits`. Browser roles have no table access. The application login needs the reviewed
`image_to_lego_credits_api` role, workers need `image_to_lego_credits_worker`, and manual grants
are restricted to the separate `image_to_lego_credits_admin` role; these memberships are deployment
operations, not application endpoints. The API, generation worker, conversion worker, and outbox
dispatcher use distinct Key Vault database secrets and database logins; the exact cutover and
least-privilege role matrix are documented in
[database credential separation](../deployment/database-credential-separation.md).

Ledger entries retain the immutable job ID, project ID, and job type without foreign-keying the job
row. A completed project may therefore be deleted without losing credit history or rolling-limit
evidence. Existing workers reconcile expired worker leases and inspect their dead-letter subqueue on
their idle loop; either terminally fails the eligible job and invokes the same idempotent refund
function used by normal failure/cancellation paths.
The required role-grant and safe-release procedure is in [credit system operations](../deployment/credit-system-operations.md).

## Trust boundaries

Supabase Auth issues browser identities. The SPA uses the Supabase client for email/password and OAuth flows, including browser session persistence and token refresh. FastAPI independently verifies the access token's JWKS signature, issuer, audience, and expiry, and treats the verified `sub` as the current user ID for `GET /api/v1/profile`. Authentication does not differ by sign-in provider. This verification requires Supabase asymmetric signing keys; ES256 is preferred and RS256 is also accepted. All application tables have RLS enabled and intentionally have no permissive browser policies. Production credentials will be supplied at runtime through managed configuration/Key Vault; they must never be embedded in images or frontend bundles.

Project and artifact transactions derive ownership only from the verified JWT `sub`. The API sets
that UUID in the transaction-local `app.current_user_id` PostgreSQL setting, and RLS policies on
`projects` and `artifacts` enforce the same ownership boundary. The API database role must not own
the tables or have `BYPASSRLS`.

The one deliberate cross-owner read is `public.existing_project_ids(uuid[])`, a `SECURITY DEFINER`
function used only by the Blob sweep. It returns which of the given project IDs still exist and no
other project data. It is revoked from `PUBLIC`, `anon`, and `authenticated` so the browser cannot
call it through Supabase's REST API, and is granted only to the API role.

## Project deletion and Blob cleanup

Deleting a project and deleting its files are separate steps, because PostgreSQL and Blob Storage
cannot share a transaction.

```mermaid
sequenceDiagram
    participant Browser
    participant API
    participant DB as PostgreSQL
    participant Sweep as Blob sweep (manual)
    participant Blob as Azure Blob Storage

    Browser->>API: DELETE /api/v1/projects/{projectId}
    API->>DB: Lock owned project row, then reject with 409 if a job is queued/running
    API->>DB: Delete project (cascades to jobs, runs, artifacts)
    API-->>Browser: 204 No Content
    Note over Blob: Files remain but no read URL can be issued for them
    Sweep->>Blob: List blobs under projects/
    Sweep->>DB: existing_project_ids(folder IDs)
    Sweep->>Blob: Delete folders with no project whose blobs are all older than the minimum age
```

The sweep is idempotent and reports by default; `--delete` performs the deletion. Until it runs, a
deleted project's private files still exist in the container even though the application can no
longer serve them.

## Source-image lifecycle

```mermaid
sequenceDiagram
    participant Browser
    participant API
    participant DB as PostgreSQL
    participant Blob as Azure Blob Storage

    Browser->>API: Upload metadata, size, MIME type, SHA-256, project ID
    API->>DB: Validate owner and rolling quota, then insert pending artifact
    API-->>Browser: Single-blob create-only SAS (10 minutes)
    Browser->>Blob: PUT bytes directly with MIME and SHA-256 metadata
    Browser->>API: Complete upload
    API->>Blob: Confirm existence and expected declared properties
    API->>DB: pending -> ready
```

Pending uploads expire after 24 hours by default. This slice represents that expiry in metadata but
does not implement scheduled cleanup. SAS URLs are ephemeral and are not stored in PostgreSQL.
`ready` means the direct upload is present with the expected client-declared metadata and can enter
downstream server-side validation. It does not mean the API has cryptographically verified the Blob
bytes. Before a paid fal submission, the generation worker downloads a bounded copy, recomputes
SHA-256, and verifies the JPEG/PNG/WebP signature against the artifact MIME type. It gives fal only a
short-lived, read-only, blob-scoped SAS. Its configured lifetime must cover the maximum reconstruction
runtime plus a five-minute pickup buffer so queued provider work does not normally lose source access.
On success the worker bounds the provider model download and
copies the verified GLB to the application's private canonical Blob path; fal URLs are never canonical
state. Blob SAS access requires
HTTPS; production browser origins must use HTTPS, while local development may use
`http://localhost:5173` in the Blob CORS allowlist.

