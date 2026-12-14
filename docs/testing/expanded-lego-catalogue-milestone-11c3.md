# M11C.3 consolidated structural recovery checkpoint

**Status: ready for human review as an experimental checkpoint**, subject to the documented skips and limitations. This checkpoint closes the bounded Boom Box investigation for human experimental review. No recovery treatment or additional diagnostic experiment was run, and no production promotion is implied.

## Findings and decision

The pinned source handle feature contains 535 original target cells: 263 covered and 272 missing; all 535 are permitted. M11C.1 stopped at its 768-retained-candidate limit. M11C.1B stopped at its geometry cap after 2,470 permission failures and 30 body collisions. M11C.1C inspected 400,000 of 583,200 alignments; the sound translated-mask prefilter rejected 8,332 unique poses and all 109 geometry-prepared survivors collided with retained bodies. Only 32 exact candidate/first-conflict records were saved. M11C.2 reused those records: 29 met its owner/scope/exception rules, and 24 coordinated proposals yielded 15 mechanically valid and nine `support unreachable` outcomes.

The selected bounded transaction removed owner 1663, a 3010, and added a 3003 and 3004. Both have reviewed support edges to retained owner 1526. The 1,917-piece result was recorded as independently audited with one grounded connected component, unchanged foundation and outside-neighbourhood owners, and no transferred historical exceptions. These nominal mechanical findings do not establish physical strength, clutch or human assembly feasibility.

| Measurement | Baseline | Retiled result | Relative improvement |
| --- | ---: | ---: | ---: |
| Covered / missing feature target cells | 263 / 272 | 269 / 266 | 2.21% missing reduction |
| Local nominal depth, mm | 7.286084 | 7.267626 | 0.2533% |
| Local authored depth, mm | 7.408199 | 7.390399 | 0.2403% |
| Whole nominal depth, mm | 4.598214 | 4.587062 | 0.2425% |
| Whole authored depth, mm | 4.645661 | 4.633948 | 0.2521% |

These percentages were recomputed from saved full-precision values; occupancy and depth are distinct metrics. Local authored missing/excess pixels changed from 2,047/1,860 to 2,011/1,860 and whole pixels from 17,702/11,030 to 17,402/11,030. No whole-view authored silhouette IoU decreased. The 378-pixel projected opening witness had 28 occluded pixels both before and after, with no new intrusion. The 20% missing-cell and 10% local-authored thresholds were not met; full 3D opening preservation remains unavailable. No perceptual or production claim follows.

Structural feature identification and coordinated owner retiling were demonstrated, and the permission prefilter remains useful offline experimental infrastructure. The bounded, non-optimal search does not prove global mechanical infeasibility or broad hierarchical benefit. Further Boom Box tuning is deferred, and no Lantern transfer is justified by this result. The next unproven direction is M12: targeted reviewed vocabulary expansion toward approximately 50 usable identities, prioritising conventional dimensional gaps and structurally useful pieces. No new part is qualified or added here, and additional vocabulary is not evidence of handle recovery.

## Review and evidence

The cumulative new implementation is confined to offline scripts, focused tests and documentation. No existing production route, fitter, historical reconstruction algorithm, operational budget, catalogue, geometry asset, dependency or lockfile changed. Existing reviewed permission, body, connector, whole-owner transaction and independent-audit mechanisms are reused. The independent-audit and exact retained-owner checks remain in the treatment runner. The prefilter's early rejection is grounded in translated existing required coverage cells; surviving candidates still use the full original predicates.

The M11C.1B post-run wording and accounting correction did not rewrite its saved result. The M11C.2 explicit scope guard was added after treatment; a fresh structural check found all 32 recorded primary poses, all 67 recorded proposal additions and both selected additions inside that scope. Existing result and protocol hashes were not replaced. The original source is open; the opening witness is projected rather than a 3D guarantee. Remaining limitations include incomplete alignment-universe coverage, only 32 saved conflict opportunities, a capped non-optimal search, incomplete cumulative geometry/pair/raster enforcement, cooperative deadlines, no hard memory cap, incomplete evaluation timing and the unverified physical claims above.

The ignored `m11c3/evidence-verification.json` records structural and hash checks of the original M11C.1 trace and incomplete result, M11C.1B and M11C.1C protocols and results, 32 collision records, M11C.2 protocol and opportunities, selected transaction, saved independent-replay support records, local/whole metrics, witness and visual files. It verifies cross-file hashes where recorded. This is not a fresh treatment or independent audit. The 121-entry M11A execution freeze and all 29 authored JSON and 156 DAT hashes matched. A fresh read-only copy of the M11B evidence verifier also checked its eight joint results, J2 attempts, four J3 records, saved frames and hashes; the documented historical runner-version hash difference remains. The original M11C.2 verification replay was preserved, not rerun here.

## Regression and image verification

The full backend suite passed **1,610 tests with 45 skipped in 1,791.53 seconds (29:51)**. One skip requires Linux procfs; 44 require `TEST_DATABASE_URL` for a verified disposable PostgreSQL database, which was not configured. No production database was contacted. The previous checkpoint was 1,589 passed and 45 skipped. The full offline suite was run outside the sandbox because the prior checkpoint established that its async API tests stall inside the sandbox.

Ruff, formatting and strict mypy passed. Frontend lint and build passed; Vitest reported 219 passed and two skipped because the saved Duck and M9A fixture paths were not supplied. Existing warnings included Three.js CommonJS deprecation, jsdom navigation, runtime-config bundling and a large chunk. Backend and frontend Docker images built with the correct contexts and cached dependency layers. Image inspection found 29 authored JSON assets and reviewed offsets 24299, 24307, 3941, 4032 and 93606 in the backend; the frontend contained its index page and no fixture-named served files. The earlier npm security findings remain a separate pre-production follow-up; cached builds are not a fresh audit.

## Cumulative changed files and staging proposal

The following exact list excludes ignored evidence, source meshes, generated images, credentials and the unrelated untracked file. It is provided for human review; no command below was executed.

```cmd
git add backend/scripts/permission_first_m11c1c.py backend/scripts/recover_structure_m11c1.py backend/scripts/run_permission_first_m11c1c.py backend/scripts/run_retile_m11c2.py backend/scripts/run_structure_first_m11c1.py backend/scripts/run_support_first_m11c1b.py
git add backend/tests/test_permission_first_m11c1c.py backend/tests/test_retile_m11c2.py backend/tests/test_structure_first_m11c1.py
git add docs/architecture/expanded-lego-catalogue-plan.md docs/architecture/structure-first-reconstruction.md
git add docs/testing/expanded-lego-catalogue-milestone-11c1.md docs/testing/expanded-lego-catalogue-milestone-11c1b.md docs/testing/expanded-lego-catalogue-milestone-11c1c.md docs/testing/expanded-lego-catalogue-milestone-11c2.md docs/testing/expanded-lego-catalogue-milestone-11c3.md
```

Windows CMD reproduction from repository root; the ignored evidence directory must be available for hash checks:

```cmd
backend\.venv\Scripts\python.exe artifacts\catalog-expansion\milestone-11c\m11c3\verify-evidence.py
backend\.venv\Scripts\python.exe artifacts\catalog-expansion\milestone-11c\m11c3\verify-m11b.py
backend\.venv\Scripts\python.exe artifacts\catalog-expansion\milestone-11c\m11c3\verify-corrections.py
cd backend
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m ruff format --check .
.venv\Scripts\python.exe -m mypy app
.venv\Scripts\python.exe -m pytest -q -rs
cd ..\frontend
npm.cmd run lint
npm.cmd run test -- --run
npm.cmd run build
cd ..
docker build -t image-to-lego-api:m11c3 backend
docker build -f frontend/Dockerfile -t image-to-lego-frontend:m11c3 .
git diff --check
```

The branch is ready for human review as an experimental checkpoint, subject to the 45 documented skips, retained experimental limitations, and unresolved resource bounds. This is not production readiness. Nothing was staged, committed, pushed, merged or deployed.
