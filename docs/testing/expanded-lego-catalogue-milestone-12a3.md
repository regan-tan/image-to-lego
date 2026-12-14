# M12A.3: consolidated experimental checkpoint

**M12A is closed as an experimental checkpoint ready for push.** The user reports
a subsequent full backend regression outside the sandbox: **1,697 passed, 45
skipped, zero failures in 1,560.39 seconds (0:26:00)**. One skip was a Linux
procfs test and 44 were PostgreSQL integration tests requiring `TEST_DATABASE_URL`.
After the omitted source dependencies were committed, the user ran the source,
specialised geometry and part geometry test files: **34 passed in 4.44 seconds**.
Both staged and cumulative Git whitespace checks passed. See [M12A.3B](expanded-lego-catalogue-milestone-12a3b.md)
for the earlier failures and subsequent verification. M12B straight and curved
surface geometry qualification is the next development phase. This checkpoint
does not establish production readiness or general real-model superiority.

At the original M12A.3 review, the complete backend suite stalled in this
environment, Docker images could not be built or inspected, and interactive
browser/WebGL verification was outstanding. The later user-observed Docker and
browser checks and their limitations are recorded in M12A.3B.

| Identity | Catalogue / authored asset | Black design-family colour | Nominal mechanics / assembly | Controlled automatic selection | Automated downstream |
| --- | --- | --- | --- | --- | --- |
| 3009 | yes / yes | yes | four turns / yes | yes | yes |
| 3008 | yes / yes | yes | four turns / yes | yes | yes |
| 2456 | yes / yes | yes | four turns / yes | yes | yes |
| 3007 | yes / yes | yes | four turns / yes | yes | yes |
| 3666 | yes / yes | yes | four turns / yes | yes | yes |
| 3460 | yes / yes | yes | four turns / yes | yes | yes |
| 3795 | yes / yes | yes | four turns / yes | yes | yes |
| 3034 | yes / yes | yes | four turns / yes | yes | yes |

Counts verified from executable registries and assets: 37 central identities,
37 authored geometry files, 32 experimental assembly identities, 14 historical
conventional stock identities, 22 opt-in conventional stock identities and 15
production fitter identities. The documented nominal mechanical review count is
33, including restricted stock; it is not a count of production fitter entries.
Aliases are not separate identities. Exact mould-specific black manufacture,
physical strength, clutch and human assembly feasibility are not established.

The saved 32 four-turn mechanical assemblies and 18 controlled packing arms
report successful audits. All eight saved downstream packing artifacts are
present. Their earlier automated four-turn geometry and cross-format tests are
recorded in M12A.1C; this review did not independently replay those treatments.
For the saved corrected R1 results, actual frontend consumers and file readbacks
reconciled all placements as follows:

| Model | Canonical / inventory / instructions / LDraw / GLB | Offline sourcing eligible / excluded |
| --- | ---: | ---: |
| Lantern | 221 each | 221 / 0 |
| Avocado | 1,199 each | 1,199 / 0 |
| BoomBox | 1,661 each | 1,661 / 0 |

The frontend consumer checked identities, colours, positions and orientations
against saved poses, and production purchase-ready sourcing returned zero
eligible items for each experimental artifact. Layer instructions are not a
proven physical build sequence. Readbacks and inventory/sourcing files are in
ignored `artifacts/catalog-expansion/milestone-12a/m12a3/`.

The original M12A.2 experiment remains separate: zero of four utility passes and
zero complete comparable pairs under that protocol. The corrected M12A.2B saved
results report eight successful mechanical audits: Lantern 248 -> 221; Avocado
1,323 -> 1,199; BoomBox 1,842 -> 1,661; WaterBottle 3,269 -> 2,871. Recalculation
from full-precision saved metrics confirms one pass of four selected models and
one of three fully evaluated, qualified pairs: BoomBox. Its covered target cells
increased from 7,218 to 7,240, so coverage was non-regressing but not exactly
equal. Lantern and Avocado fail the silhouette criterion. WaterBottle fails cap
and coverage, and authored fidelity remains unavailable. The saved results and
PNGs were inspected structurally, not regenerated; no general superiority claim
is supported and no further conventional tuning is planned in this milestone.

The optional protection predicate leaves default packer scoring and ordering
unchanged. Candidate prefilter body/stud-cell rejection is sound for the reviewed
rectangular geometry, and survivors receive the authoritative permission check;
subject exceptions are not supplied. Work and deadline limits are counted, and
exhaustion remains distinguishable from an approximate result. Reserved/frozen
placements are not passed through the candidate callback and must be separately
validated; the saved experiments separately audit their original foundations.
Review found that the prefilter held a mutable reference while the authoritative
contract held a snapshot. It now uses the same immutable cavity bytes. Saved
experiments did not mutate the masks; their prepared input hashes remain unchanged.
A regression test covers the fix and historical default behaviour remains covered.

Original 29 asset and 156 DAT hashes and all eight expanded source closures and
assets matched. The 121-entry M11A freeze has 118 matches and these intentional
implementation differences (historical -> current SHA-256):

```text
part_coordinates.py 8e5ae783c5331e96dd3399f301c784ab706d749e792b950113125de7e25a7c3a -> bca49981b96105f25bce1ae4bda8b478b4d45bf931c9929cec834c0e5031eb37
experimental_assembly.py d8b31c5e64c31a606c0a4c44807d52c7a23fd26e753609e1d8da86b67673032c -> 4818cbdc7f7ba5dbecd9420427a09db42cff8603ba76ddf53bc9a7cc47705f9f
packing_v8.py df4fb6cae695d1ecc1429c206234cf268035ba234a3ca229535d05bf64353612 -> 78304a010d8cd6c1319cae5881077364f5739ff7ddcf745e7528388ccff9c5bf
```

M12A.2 input hashes matched the separately frozen M12A.2B record. The eight
LDCad receiver record hashes match the M12A.1B.1 report. M11B and M11C evidence
directories and freeze files remain present (154 and 34 files); no complete
independent hash inventory was available for all their files, so byte-for-byte
preservation of every file is not claimed. No historical comparison was rerun.
Manufactured-colour evidence remains the cited design-family catalogue evidence,
not a new exact-mould sourcing claim.

The complete frontend suite with M12A fixture paths enabled passed 229 tests with
2 fixture-dependent skips; separate M12A.1C/M12A.3 consumer execution passed 10.
Frontend lint and production build passed (Vite reported runtime-config and
large-chunk warnings). Backend collection found 1,741 tests, but the full run
stalled after three progress markers; the first in-process artifact-read API test
also stalled in isolation and both runs were interrupted. No full-suite pass or
skip count was claimed from those attempts. No verified disposable PostgreSQL database was available.
Focused backend checks passed 146 tests after the protection fix; Ruff, format
check, strict mypy, deterministic catalogue regeneration and `git diff --check`
passed. Historical npm security findings remain a separate pre-production review.

Both requested Docker build commands failed: access was denied to
`C:\\Users\\Regan\\.docker\\buildx\\.lock`; `docker version` also reported
permission denied on the Linux engine pipe. Thus neither image nor its contents
were inspected, including the 37 assets and absence of private data. Dockerfile
inspection is not an image-content check.

The local Vite development server started, but the browser automation host
returned `The browser access host is unavailable` before a tab could open. No
screenshot, WebGL observation or browser instance count is claimed. To check
manually, from `frontend` run `npm run dev -- --host 127.0.0.1`, open
`http://127.0.0.1:5173/dev/checkpoint-fixture.html`, and use its local file
chooser to select each `canonical-artifact.json` from the eight subdirectories of
`artifacts/catalog-expansion/milestone-12a/m12a1c/`. Confirm six displayed
placements, the listed long identity, black colour and the rendered model; inspect
the browser console for asset or WebGL errors. The displayed count is the parsed
placement count, not independent proof of GPU instances. The development page
loads files locally and is not part of the production build.

Windows CMD verification from repository root:

```cmd
backend\.venv\Scripts\python.exe scripts\build_lego_catalogue.py
cd backend
.venv\Scripts\python.exe -m pytest -q -ra
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
cd ..\frontend
set M12A1C_OUTPUT=..\artifacts\catalog-expansion\milestone-12a\m12a1c
set M12A3_SOURCE=..\artifacts\catalog-expansion\milestone-12a\m12a2b
set M12A3_OUTPUT=..\artifacts\catalog-expansion\milestone-12a\m12a3
npm run test -- --run
npm run lint
npm run build
cd ..
docker build -t image-to-lego-api:local backend
docker build --file frontend/Dockerfile --tag image-to-lego-frontend:local .
git diff --check
```

The following explicit staging commands are provided for human review only;
they were derived from the cumulative worktree and exclude the unrelated
untracked file and ignored artifacts. They have **not** been run.

```cmd
git add -- "backend/app/conversion/candidate_protection.py"
git add -- "backend/app/conversion/experimental_assembly.py"
git add -- "backend/app/conversion/generated_part_catalogue.json"
git add -- "backend/app/conversion/packing_v8.py"
git add -- "backend/app/conversion/part_coordinates.py"
git add -- "backend/app/conversion/part_geometry_assets/2456.json"
git add -- "backend/app/conversion/part_geometry_assets/3007.json"
git add -- "backend/app/conversion/part_geometry_assets/3008.json"
git add -- "backend/app/conversion/part_geometry_assets/3009.json"
git add -- "backend/app/conversion/part_geometry_assets/3034.json"
git add -- "backend/app/conversion/part_geometry_assets/3460.json"
git add -- "backend/app/conversion/part_geometry_assets/3666.json"
git add -- "backend/app/conversion/part_geometry_assets/3795.json"
git add -- "backend/scripts/evaluate_catalogue_12a2b.py"
git add -- "backend/scripts/export_catalogue_12a1c.py"
git add -- "backend/scripts/run_catalogue_12a2.py"
git add -- "backend/scripts/run_catalogue_12a2b.py"
git add -- "backend/scripts/run_catalogue_milestone_12a1b2.py"
git add -- "backend/tests/test_catalogue_12a1_sources.py"
git add -- "backend/tests/test_catalogue_12a1b1_mechanics.py"
git add -- "backend/tests/test_catalogue_12a1b2_packing.py"
git add -- "backend/tests/test_catalogue_12a1b_evidence.py"
git add -- "backend/tests/test_catalogue_12a1c_export.py"
git add -- "backend/tests/test_catalogue_12a2.py"
git add -- "backend/tests/test_catalogue_12a2b_protection.py"
git add -- "backend/tests/test_part_catalogue.py"
git add -- "docs/architecture/expanded-lego-catalogue-plan.md"
git add -- "docs/testing/expanded-lego-catalogue-milestone-12a1.md"
git add -- "docs/testing/expanded-lego-catalogue-milestone-12a1b.md"
git add -- "docs/testing/expanded-lego-catalogue-milestone-12a1b1.md"
git add -- "docs/testing/expanded-lego-catalogue-milestone-12a1b2.md"
git add -- "docs/testing/expanded-lego-catalogue-milestone-12a1c.md"
git add -- "docs/testing/expanded-lego-catalogue-milestone-12a2.md"
git add -- "docs/testing/expanded-lego-catalogue-milestone-12a2b.md"
git add -- "docs/testing/expanded-lego-catalogue-milestone-12a3.md"
git add -- "frontend/dev/checkpoint-fixture.html"
git add -- "frontend/dev/checkpoint-fixture.tsx"
git add -- "frontend/src/catalogue12a1c.test.ts"
git add -- "frontend/src/catalogue12a3.test.ts"
git add -- "frontend/vite.config.ts"
git add -- "lego_catalogue/parts.json"
git add -- "part_geometry/ldraw_source/p/box3u5p.dat"
git add -- "part_geometry/ldraw_source/p/boxjcyl4.dat"
git add -- "part_geometry/ldraw_source/p/stug-1x6.dat"
git add -- "part_geometry/ldraw_source/p/stug-1x8.dat"
git add -- "part_geometry/ldraw_source/p/stug3-1x5.dat"
git add -- "part_geometry/ldraw_source/p/stug3-1x7.dat"
git add -- "part_geometry/ldraw_source/p/stug4-1x7.dat"
git add -- "part_geometry/ldraw_source/parts/2456.dat"
git add -- "part_geometry/ldraw_source/parts/3007.dat"
git add -- "part_geometry/ldraw_source/parts/3008.dat"
git add -- "part_geometry/ldraw_source/parts/3009.dat"
git add -- "part_geometry/ldraw_source/parts/3034.dat"
git add -- "part_geometry/ldraw_source/parts/3460.dat"
git add -- "part_geometry/ldraw_source/parts/3666.dat"
git add -- "part_geometry/ldraw_source/parts/3795.dat"
git add -- "part_geometry/ldraw_source/parts/s/3007s01.dat"
git add -- "part_geometry/ldraw_source/parts/s/3008s01.dat"
git add -- "part_geometry/ldraw_source/parts/s/3009s01.dat"
git add -- "part_geometry/ldraw_source/parts/s/3460s01.dat"
git add -- "part_geometry/ldraw_source/parts/s/3666s01.dat"
git add -- "part_geometry/milestone-12a1-source-manifest.json"
```


M12A.3B follow-up: the ten host-reported regressions were corrected in tests;
the affected files now pass. See [M12A.3B](expanded-lego-catalogue-milestone-12a3b.md)
for user-observed Docker and browser results and the outstanding full regression.
