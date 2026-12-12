# M10D: consolidated regression and experimental checkpoint

Verification is against committed `a4bfa03` on `feature/expanded-lego-catalog`.
The cumulative M10 work is ready for an **experimental checkpoint** subject to
the skips and evidence limitations below. Nothing was staged, committed or
deployed. The next milestone is independent eligible model evaluation; further
Duck/Mansion tuning and catalogue expansion are deferred.

## Integration review and correction

M10A's balanced and surface-aware modes require explicit opt-in. M10B's
support-aware mode is also opt-in and shares the existing support-plan,
removal, addition, transaction and deadline allowances. The nominal selector,
original support planner, B0/B1/B2/C1/C2 modes and default result schema remain
the default. M10C is an offline diagnostic only: its gate was not met and no
authored selector was implemented. No production routing, fitter ordering,
mechanical or colour restrictions, historical cavity protection, operational
limit, dependency manifest or lockfile changed in M10.

Review identified one bounded-work accounting defect in M10B: discovering
which inherited owners have protected stud memberships scanned the historical
exception records without charging the scan or checking the cooperative
deadline during it. The opt-in planner now builds the protected-owner set once
per discovery invocation, charging each inspected membership to the existing
protection-query budget. A focused regression verifies that exhausting this
budget interrupts discovery without mutating the assembly. No protection rule
or budget was relaxed. The preliminary full backend run was interrupted before
completion for this correction and is not counted; the final full run below
started after it.

The M10B and M10C reports preserve the original pre-correction results. Their
recorded work totals omit this discovery charge. Consequently, a future
support-aware replay may reach an existing work limit sooner and is not claimed
to reproduce those treatment work totals or termination. No old experiment was
rerun to seek a different outcome.

## Backend regression

The final offline host run used the locked backend `.venv`, with
`TEST_DATABASE_URL` cleared: **1,543 passed, 0 failed, 45 skipped** in
**1,752.38 seconds (29:12)**. One skip requires Linux procfs and 44 require a
disposable PostgreSQL test database. No verified disposable database for this
project was available; a running database belonging to another project was not
used. No production database, cloud service or paid provider was contacted.
Ruff check, Ruff format check (382 files), strict mypy (171 app files), and
`git diff --check` passed. Full pytest output and JUnit XML are saved in the
ignored `artifacts/catalog-expansion/milestone-10d/verification-01/` directory.

## Frontend and images

There are no frontend, frontend dependency/lockfile, build configuration or
catalogue geometry changes relative to `a4bfa03`. The complete frontend test
run passed **219 tests**, with the two expected saved-fixture consumers skipped
because their opt-in environment variables were not supplied. Frontend lint and
production build passed. The run emitted the existing Three.js deprecation and
jsdom navigation messages; Vite reported the existing runtime-config and large
chunk warnings. The earlier M9C Duck, 4032 and 93606 downstream reconciliation
evidence is reused: the relevant export, consumer and geometry implementation
paths are unchanged, and the saved fixtures were not regenerated.

Both backend and frontend Docker images built successfully through host Docker
Desktop. The backend image was rebuilt after the accounting correction; its
iterative implementation SHA-256 matched the workspace, and it contained all
29 authored JSON geometry assets and all five reviewed offset entries. The
frontend image contained its production entry and no development fixture
directory. The builds used cached dependency installation layers, so they do
not constitute a fresh npm audit. M9C's reported 15 npm audit findings remain a
separate pre-production follow-up; no dependency changes were made to hide them.

## Preservation and experimental conclusions

Fresh checks matched all 29 authored JSON hashes and 156 source DAT hashes to
the recorded M9A.2 snapshot. The production fitter IDs and order remain
`3001, 3002, 3003, 3010, 3622, 3020, 3021, 3004, 3022, 3710, 3005, 3623,
3023, 3024, 4286`; the original three experimental candidates remain 54200,
3039 and 3298. The full suite includes catalogue, qualification, default and
transaction regressions. Historical V8.3/V8.4 and saved downstream parity
evidence from M9C is reused because its relevant implementation paths are
unchanged. No previous real-model experiment was repeated.

All seven audited M9B result hashes matched the saved summary; the Duck
curved-only arm remains incomplete at its cooperative deadline. Fresh evidence
checks found all six M10A and four M10B final audits, all nine M10C prospective
audits, and exact saved deterministic control fields against M9B D. This is a
structural check of M10A–C evidence, not a new cryptographic baseline for every
M10 artifact.

M10A's surface-aware scheduling produced small gains over combined-stock B1 at
additional cost and was not promoted. M10B demonstrated an audited synthetic
wedge repair and two feasible Duck repairs that did not win selection; neither
real-model final assembly changed. Its curved fixture did not demonstrate the
intended obstruction, its cavity replay sampled no cases due to a label
mismatch, and its fixture counters preceded final accounting changes. M10C
found six dual rejections, one nominal acceptance/authored rejection, two dual
acceptances, no nominal rejection/authored acceptance and no actionable sampled
ranking reversal. These repeated-model and scoped synthetic findings do not
establish generalisation or disprove the broader reconstruction architecture.

## Reproduction

From the repository root in Windows CMD, use a new output directory and the
existing locked environment. These commands are local verification, not a
deployment. The pytest run is lengthy.

```cmd
mkdir artifacts\catalog-expansion\milestone-10d\NEW
cd backend
set TEST_DATABASE_URL=
.venv\Scripts\python.exe -m pytest -q -ra --junitxml=..\artifacts\catalog-expansion\milestone-10d\NEW\backend-pytest.xml
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
cd ..\frontend
npm run test -- --run
npm run lint
npm run build
cd ..
docker build -t image-to-lego-api:local backend
docker build -f frontend/Dockerfile -t image-to-lego-frontend:local .
docker run --rm --entrypoint python image-to-lego-api:local -c "import json,pathlib; p=pathlib.Path('/app/app/conversion'); print(len(list((p/'part_geometry_assets').glob('*.json'))), sorted(json.loads((p/'reviewed_visual_offsets.json').read_text())))"
backend\.venv\Scripts\python.exe -c "import json,hashlib,pathlib; d=json.loads(pathlib.Path('artifacts/catalog-expansion/milestone-9a/m9a2-fixture/source-hashes.json').read_text()); bad=[e['path'] for e in d['files'] if not pathlib.Path(e['path']).is_file() or hashlib.sha256(pathlib.Path(e['path']).read_bytes()).hexdigest()!=e['sha256']]; print('files',len(d['files']),'mismatches',bad); assert not bad"
git diff --check
```

The verification directory contains the actual logs, source-hash result,
saved-evidence checks and image inspection. M9C documents the earlier
downstream fixture commands. The source-hash check compares each path and SHA-256
in `artifacts/catalog-expansion/milestone-9a/m9a2-fixture/source-hashes.json`
against the current workspace.

## Explicit cumulative staging selection

The M10D-specific changes are the protected-owner scan and focused test in the
first and third commands below, the M10B/M10C accounting notes, the architecture
status and this report. All other paths in the following list are the preserved
M10A–C work. Review current contents before using these Windows CMD commands:

```cmd
git add backend/app/conversion/iterative_reconstruction.py backend/app/conversion/surface_prioritisation.py
git add backend/scripts/run_catalogue_milestone_9b.py backend/scripts/inspect_m10a_first_state.py backend/scripts/diagnose_catalogue_milestone_10b.py backend/scripts/run_catalogue_milestone_10b_fixtures.py backend/scripts/run_catalogue_milestone_10c.py
git add backend/tests/test_surface_prioritisation.py backend/tests/test_support_retile.py backend/tests/test_catalogue_10c_diagnostic.py
git add docs/architecture/expanded-lego-catalogue-plan.md docs/testing/expanded-lego-catalogue-milestone-10a.md docs/testing/expanded-lego-catalogue-milestone-10b.md docs/testing/expanded-lego-catalogue-milestone-10c.md docs/testing/expanded-lego-catalogue-milestone-10d.md
```

These 15 paths exclude ignored experiment evidence, source models, generated
exports and screenshots, credentials and environment files, and the unrelated
untracked file currently visible in Git status. Only one such unrelated file was
present at verification. No staging command was executed.
