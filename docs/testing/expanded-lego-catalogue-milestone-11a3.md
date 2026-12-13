# M11A.3: consolidated experimental checkpoint verification

Verification is against `410f0e28a4a64f090c1d5c0178fae02b1ff94ca5` on `feature/expanded-lego-catalog`. This report concerns an **experimental checkpoint**, not a production promotion. No source acquisition, treatment rerun, staging, commit, push or deployment was performed. The unrelated pre-existing untracked file and ignored public source/evidence directories remain outside the proposed staging list.

## Review and preservation

The cumulative source changes consist of the offline preflight, preparation, replay, treatment, source-frame verification and visualisation scripts and their focused tests, plus the M11A reports and architecture status. No tracked change exists under `backend/app`, frontend, dependencies/lockfiles, catalogue, geometry, schema or CI relative to `410f0e2`. Thus no production API, fitter, reconstruction algorithm, scheduler, support planner, selector, mechanics, colour evidence, cavity rules, operational limits or historical fixture expectations changed. The original 15 production fitter identities and their order were freshly inspected as `3001,3002,3003,3010,3622,3020,3021,3004,3022,3710,3005,3623,3023,3024,4286`. The V8.3 base order matched that list; its expanded order appends `11477,15068,3040b`. Original specialised IDs remain `54200,3039,3298`, disabled by default. Scheduling and support-aware modes remain opt-in; the default candidate experiment is absent. No authored selector was introduced. Existing V8.3/V8.4 parity and M9C/M10D downstream saved-fixture reconciliation remain applicable because their relevant tracked implementation and assets are unchanged; this is preservation reasoning, not a newly regenerated private fixture.

The preparation path checks source hashes, uses the established 32-stud first-axis scale and distinct 10,000 construction/2,500 qualification caps, saves ordered poses, verifies exact inherited stud memberships against source-specific cavity and original owners, protects the foundation and uses deterministic residual regions. The loader verifies frozen inputs, geometry offsets, cameras, masks and memberships and independently audits the assembly. The treatment runner independently audits its final result and records incomplete/audit failures. Output directories are created exclusively. The existing focused suite covers altered owner/identity/colour, retired memberships, cavity body intrusion (`test_historical_cavity_protection.py`), over-cap retention, injected audit failure, interrupted treatment and corrupted frozen artifacts. No integration correction or duplicate test was needed during M11A.3. These checks do not prove physical stability, clutch or insertion feasibility.

A fresh hash check matched all 29 authored JSON assets and 156 DAT source files to the M9A.2 snapshot. All 121 entries in the M11A.2 pre-treatment execution freeze still match. All six selected source file hashes match their partial corpus manifest. A structural check found all nine treatment records, the three baseline records and three source-frame verification records, matching source and pose hashes, candidate stocks, scheduling mode, 2,268 screening inspections, saved final poses, passed final audits and one grounded connected component. All 60 source-frame exact-reraster comparisons are preserved as M11A.2 execution evidence; they were not rerun in this checkpoint. Recomputed paired median relative authored improvement is 0% for B–A, C–B and D–C; all nine stored results remain within the 2% depth and 0.005 per-view silhouette bounds versus A. This is a structural and hash check, not an independent re-execution of the treatments or audit. The original integrity seals were made retrospectively and are not independent timestamps.

The six selected sources, the two foundation failures, the 3,322-part Water Bottle cap failure, two missing architectural slots and separate Toy Car preflight failure remain recorded. Avocado and Lantern were preparation pilots; Boom Box was the additional evaluated model. All original baseline, treatment and visual records remain in the ignored artifact tree. The existing six-of-eight engineering criterion cannot currently be met with three retained selected failures; results from three models do not establish broad generalisation. Local-replacement configurations are not promoted. Further catalogue expansion and candidate scheduling, support and scoring tuning are deferred. Bounded joint surface-and-structure reconstruction is an untested next hypothesis, not an established superior architecture.

## Frontend and images

The unchanged frontend passed the complete test run: **219 passed, two skipped** across 18 passing and two skipped files. The skipped Duck and M9A saved-fixture consumers require their opt-in fixture paths; M9C/M10D's earlier reconciliation is reused as described above. Lint and production build passed. Existing Three.js deprecation, jsdom navigation, runtime-config and large-chunk warnings were observed. Both backend and frontend Docker images built successfully using cached layers. Backend image inspection found 29 authored geometry JSON files and five reviewed offset entries (`24299,24307,3941,4032,93606`). The frontend image had its production entry and no fixture-named files under the served directory. Cached dependency layers mean these builds do not constitute a fresh npm audit; M9C's 15 audit findings remain a pre-production follow-up.

## Backend verification

The initial sandboxed backend invocation was interrupted after stalling with negligible CPU time; it is not counted. The complete host run passed **1,566 tests with 45 skipped in 1,652.88 seconds (27:32)**. One skip requires Linux procfs (`test_v814_retiling.py`); the remaining 44 require `TEST_DATABASE_URL` for the disposable PostgreSQL integration database. No verified disposable project database was available, so the URL was cleared; no production database was contacted. The complete individual skip list and JUnit XML are in the ignored `verification-01/backend-host.log` and `backend-host.xml`. Ruff check, Ruff format check (392 files) and strict mypy (171 app files) passed.

## Reproduction

From the repository root in Windows CMD, with a fresh ignored verification directory:

```cmd
mkdir artifacts\catalog-expansion\milestone-11a\m11a3\verification-NEW
cd backend
set TEST_DATABASE_URL=
.venv\Scripts\python.exe -m pytest -q -ra --junitxml=..\artifacts\catalog-expansion\milestone-11a\m11a3\verification-NEW\backend.xml
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
cd ..\frontend
npm run test -- --run
npm run lint
npm run build
cd ..
docker build -t image-to-lego-api:local backend
docker build -f frontend\Dockerfile -t image-to-lego-frontend:local .
docker run --rm --entrypoint python image-to-lego-api:local -c "import json,pathlib; p=pathlib.Path('/app/app/conversion'); print(len(list((p/'part_geometry_assets').glob('*.json'))), sorted(json.loads((p/'reviewed_visual_offsets.json').read_text())))"
docker run --rm --entrypoint sh image-to-lego-frontend:local -c "test -f /usr/share/nginx/html/index.html && echo entry-present; find /usr/share/nginx/html -iname '*fixture*' -print"
backend\.venv\Scripts\python.exe -c "import json,hashlib,pathlib; d=json.loads(pathlib.Path('artifacts/catalog-expansion/milestone-11a/m11a2/execution-freeze.json').read_text()); bad=[p for p,h in d['files'].items() if not pathlib.Path(p).is_file() or hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()!=h]; print(len(d['files']),bad); assert not bad"
backend\.venv\Scripts\python.exe -c "import json,hashlib,pathlib; d=json.loads(pathlib.Path('artifacts/catalog-expansion/milestone-9a/m9a2-fixture/source-hashes.json').read_text()); bad=[e['path'] for e in d['files'] if not pathlib.Path(e['path']).is_file() or hashlib.sha256(pathlib.Path(e['path']).read_bytes()).hexdigest()!=e['sha256']]; print(len(d['files']),bad); assert not bad"
git diff --check
```

The two local evidence scripts record this checkpoint's checks under the ignored `verification-01` folder; they do not run treatments. Use only a verified disposable project database for any separate PostgreSQL integration execution.

## Cumulative staging selection

The exact intended cumulative selection is the following 14 paths. No command was executed. It excludes the unrelated untracked file, source models, private artifacts, generated images, credentials and ignored verification evidence.

```cmd
git add docs/architecture/expanded-lego-catalogue-plan.md docs/testing/expanded-lego-catalogue-milestone-11a1.md docs/testing/expanded-lego-catalogue-milestone-11a2.md docs/testing/expanded-lego-catalogue-milestone-11a3.md
git add backend/scripts/preflight_independent_sources.py backend/scripts/prepare_independent_baseline.py backend/scripts/replay_independent_baseline.py backend/scripts/run_independent_treatment.py backend/scripts/verify_independent_source_frames.py backend/scripts/visualize_independent_treatments.py
git add backend/tests/test_independent_source_preflight.py backend/tests/test_independent_baseline_preparation.py backend/tests/test_independent_baseline_replay.py backend/tests/test_independent_treatment.py
```

The branch is ready for a human-reviewed **experimental checkpoint**, subject to the skipped database tests, historical saved-fixture reuse and the retrospective-seal and partial-corpus limitations above. This is not production readiness or an approval to stage, commit or deploy.



