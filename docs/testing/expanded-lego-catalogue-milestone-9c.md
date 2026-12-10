# M9C: combined regression and checkpoint verification

Verification covers the combined uncommitted M8A, M9A and M9B work against
checkpoint `9d71bc0`. The branch is ready for the proposed **experimental
checkpoint commits**, subject to the documented PostgreSQL-test skips and
pre-production npm audit follow-up. M9B's Duck curved-only arm remains
incomplete and was not rerun. The seven audited M9B results and their
previously recorded findings remain unchanged.

## Review and preservation

The cumulative diff retains the 15 production fitter identities and order,
historical V8.3/V8.4 eligibility and the original three-candidate defaults.
The 3941 colour/admission restriction, 4032 yellow-only evidence, and scoped
curved/wedge connection rules remain in place. No dependency manifests or
lockfiles changed. The shared visual-offset metadata is copied by both image
build paths where needed, and the frontend CI change filter includes it.
No private input, ignored evidence or generated export is included in the
proposed staging selection.

The M9A.2 snapshot comparison matched all 29 authored JSON assets and all 156
DAT files. The existing M9A.4B capture files were re-compared with their
references: all eight V4 and 12 V8.4 captures remain byte-identical. Their
implementation paths have not changed since that verification. M9A.4B's M5A
and M6A.1 replay findings remain as documented there. All seven M9B result
hashes and its incomplete-run record match the saved M9B summary.

Review found that the historical catalogue test had changed exact catalogue,
source-frame, asset and DAT-file set equality to subset assertions when the
five M9 identities were added. `test_catalogue_specialised_geometry.py` now
checks the original sets plus the five explicit IDs and 30 explicit additional
DAT paths for exact equality. It retains the historical record, order and hash
checks. The focused catalogue/source/qualification selection passed 105 tests.
The initially started backend suite was interrupted before completion to make
this test-only correction; it is not counted as a completed run. The final
host-run suite started after the correction.

M9C changes are `backend/tests/test_catalogue_specialised_geometry.py`, this
report, and the checkpoint status in
`docs/architecture/expanded-lego-catalogue-plan.md`. The cumulative commit
lists below enumerate the earlier M8A, M9A and M9B work separately.

## Frontend and downstream verification

The full `npm run test -- --run` passed **219 tests**, with two opt-in tests
skipped (the saved Duck and M9A fixture consumers require local environment
variables). Those were subsequently run separately against fresh evidence:
the Duck consumer passed with 1,979 placements and instruction indices, and
the 4032 and 93606 consumers each passed with two placements and indices 0/1.
Frontend lint and production build passed. Vite reported the existing
runtime-config script and large-chunk warnings; Vitest emitted the existing
Three.js deprecation and jsdom navigation messages.

The host production output contained only `index.html` as its application
HTML entry and no development fixture page or searched private source hashes.
The frontend image contained `index.html` and the stock nginx `50x.html`,
with no `dev` directory. The built backend image contained all 29 geometry
assets and the five reviewed offset entries. These checks are local build and
file inspections, not a deployment or external-viewer compatibility claim.

## Static checks and containers

Ruff check, Ruff format check, strict mypy (170 app files), frontend lint,
frontend production build and `git diff --check` passed. Backend and frontend
Docker builds passed using host Docker Desktop access; the sandbox itself could
not access the buildx lock. The frontend image's uncached `npm ci` reported
15 audit findings: 11 moderate, three high and one critical. These remain a
pre-production follow-up; no dependency or lockfile change was made to mask
them. Images were not deployed.

The final full backend suite used Python 3.12.14 from the locked `.venv`, with
`TEST_DATABASE_URL` cleared: **1,523 passed, zero failed, 45 skipped** in
1,746.69 seconds (pytest, 29:06); the command wrapper measured 1,749.00 seconds.
One skip requires Linux procfs; 44 require a disposable PostgreSQL test database.
No `TEST_DATABASE_URL` was present and no verified local disposable test database
was available. No production database, cloud service or paid provider was used.
The complete pytest log, JUnit file, Docker build logs, frontend test log,
static-check logs and fresh downstream evidence are under ignored
`artifacts/catalog-expansion/milestone-9c/verification-01/`.

## Commands and checkpoint boundaries

From Windows CMD at the repository root, choose a fresh output directory:

```cmd
mkdir artifacts\catalog-expansion\milestone-9c\NEW
cd backend
set TEST_DATABASE_URL=
.venv\Scripts\python.exe -m pytest -q -ra --junitxml=..\artifacts\catalog-expansion\milestone-9c\NEW\backend-pytest.xml
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
.venv\Scripts\python.exe -m scripts.export_duck_downstream ..\artifacts\catalog-expansion\milestone-6a3b\duck-b1-01\result.json ..\artifacts\catalog-expansion\milestone-9c\NEW\duck
.venv\Scripts\python.exe -m scripts.export_m9a_fixture ..\artifacts\catalog-expansion\milestone-9a\m9a1a-fixture\results.json ..\artifacts\catalog-expansion\milestone-9c\NEW\4032 --part 4032
.venv\Scripts\python.exe -m scripts.export_m9a_fixture ..\artifacts\catalog-expansion\milestone-9a\m9a2-final\results.json ..\artifacts\catalog-expansion\milestone-9c\NEW\93606 --part 93606
cd ..\frontend
npm run test -- --run
npm run lint
npm run build
set DUCK_DOWNSTREAM_SOURCE=../artifacts/catalog-expansion/milestone-6a3b/duck-b1-01/result.json
set DUCK_DOWNSTREAM_OUTPUT=../artifacts/catalog-expansion/milestone-9c/NEW/duck
npm run test -- --run src/duckDownstream.test.ts
set DUCK_DOWNSTREAM_SOURCE=
set DUCK_DOWNSTREAM_OUTPUT=
set M9A_FIXTURE_SOURCE=../artifacts/catalog-expansion/milestone-9a/m9a1a-fixture/results.json
set M9A_FIXTURE_OUTPUT=../artifacts/catalog-expansion/milestone-9c/NEW/4032
npm run test -- --run src/m9aDownstream.test.ts
set M9A_FIXTURE_SOURCE=../artifacts/catalog-expansion/milestone-9a/m9a2-final/results.json
set M9A_FIXTURE_OUTPUT=../artifacts/catalog-expansion/milestone-9c/NEW/93606
npm run test -- --run src/m9aDownstream.test.ts
set M9A_FIXTURE_SOURCE=
set M9A_FIXTURE_OUTPUT=
cd ..
docker build -t image-to-lego-api:local backend
docker build -f frontend/Dockerfile -t image-to-lego-frontend:local .
git diff --check
```

The M9A report contains the exact offline hash-snapshot reproduction command. The following
staging selections are for human review only and have not been executed.

### Commit 1: M8A diagnostics

```cmd
git add backend/scripts/run_catalogue_milestone_8a.py backend/tests/test_catalogue_8a_depth.py docs/testing/expanded-lego-catalogue-milestone-8a.md
```

### Commit 2: M9A, M9B and M9C

```cmd
git add .github/workflows/ci.yml docs/architecture/expanded-lego-catalogue-plan.md docs/testing/expanded-lego-catalogue-milestone-9a.md lego_catalogue/README.md lego_catalogue/parts.json
git add backend/app/conversion/experimental_assembly.py backend/app/conversion/generated_part_catalogue.json backend/app/conversion/iterative_reconstruction.py backend/app/conversion/mixed_stock_qualification.py backend/app/conversion/part_coordinates.py backend/app/conversion/reviewed_visual_offsets.json backend/app/conversion/specialised_qualification.py backend/app/conversion/specialised_reconstruction.py backend/app/conversion/v8_inspection.py backend/app/conversion/v8_outputs.py
git add backend/app/conversion/part_geometry_assets/24299.json backend/app/conversion/part_geometry_assets/24307.json backend/app/conversion/part_geometry_assets/3941.json backend/app/conversion/part_geometry_assets/4032.json backend/app/conversion/part_geometry_assets/93606.json
git add backend/scripts/export_canonical_glb.py backend/scripts/export_canonical_ldraw.py backend/scripts/export_m9a_fixture.py backend/scripts/run_catalogue_milestone_5a.py backend/scripts/run_catalogue_milestone_9a1a.py backend/scripts/run_catalogue_milestone_9a2.py backend/scripts/run_catalogue_milestone_9a3a.py
git add backend/tests/test_canonical_glb_export.py backend/tests/test_canonical_ldraw_export.py backend/tests/test_catalogue_9a_sources.py backend/tests/test_catalogue_specialised_geometry.py backend/tests/test_curved_93606_qualification.py backend/tests/test_m9a_fixture_export.py backend/tests/test_offline_sourcing.py backend/tests/test_part_catalogue.py backend/tests/test_part_geometry.py backend/tests/test_round_3941_qualification.py backend/tests/test_round_4032_qualification.py backend/tests/test_specialised_qualification.py backend/tests/test_wedge_9a3_geometry.py
git add frontend/Dockerfile frontend/dev/visual-fixture.tsx frontend/src/legoRenderGeometry.test.ts frontend/src/legoRenderGeometry.ts frontend/src/m9aDownstream.test.ts frontend/src/reviewedGeometryRegistry.test.ts frontend/src/types/reviewedGeometry.d.ts frontend/vite.config.ts
git add part_geometry/ldraw_source/p/1-4chrd.dat part_geometry/ldraw_source/p/3-16tndis.dat part_geometry/ldraw_source/p/3-4cyli.dat part_geometry/ldraw_source/p/3-4disc.dat part_geometry/ldraw_source/p/3-4edge.dat part_geometry/ldraw_source/p/4-4cylo.dat part_geometry/ldraw_source/p/4-4ndis.dat part_geometry/ldraw_source/p/4-4ring1.dat
git add part_geometry/ldraw_source/p/48/1-12chrd.dat part_geometry/ldraw_source/p/48/1-12cyli.dat part_geometry/ldraw_source/p/48/1-12edge.dat part_geometry/ldraw_source/p/axl5ho10.dat part_geometry/ldraw_source/p/axl5hol8.dat part_geometry/ldraw_source/p/axl5hol9.dat part_geometry/ldraw_source/p/axlehol2.dat part_geometry/ldraw_source/p/axlehol3.dat part_geometry/ldraw_source/p/axlehole.dat part_geometry/ldraw_source/p/box5-4a.dat part_geometry/ldraw_source/p/stud10.dat part_geometry/ldraw_source/p/stug10-2x2.dat
git add part_geometry/ldraw_source/parts/24299.dat part_geometry/ldraw_source/parts/24307.dat part_geometry/ldraw_source/parts/3941.dat part_geometry/ldraw_source/parts/4032a.dat part_geometry/ldraw_source/parts/93606.dat part_geometry/ldraw_source/parts/s/24299s01.dat part_geometry/ldraw_source/parts/s/3941s01.dat part_geometry/ldraw_source/parts/s/4032s01.dat part_geometry/ldraw_source/parts/s/51739s01.dat part_geometry/ldraw_source/parts/s/93606s01.dat
git add backend/scripts/run_catalogue_milestone_9b.py backend/scripts/visualize_catalogue_milestone_9b.py backend/scripts/summarize_catalogue_milestone_9b.py backend/tests/test_catalogue_9b_protocol.py docs/testing/expanded-lego-catalogue-milestone-9b.md docs/testing/expanded-lego-catalogue-milestone-9c.md
```

These explicit selections exclude private source GLBs, ignored artifacts, generated exports, screenshots, environment files and the unrelated pre-existing untracked file. The shared architecture plan is in commit 2. Nothing was staged or committed.
