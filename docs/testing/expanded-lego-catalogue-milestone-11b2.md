# M11B.2 consolidated experimental checkpoint

**Status: ready for a human-reviewed experimental checkpoint**, subject to the skipped database tests and experimental limitations below. This checkpoint closes the bounded joint reconstruction investigation for experimental review. It does not promote a fitter or prove production readiness. No new joint solve, B1 treatment, target or objective tuning was performed in this checkpoint.

## Findings

The restricted joint solver demonstrated specialised/support selection and exhaustive-oracle agreement within the tested tiny candidate sets. Its explicit offline stock is 14 conventional and six reviewed specialised identities; continuous bodies, connectors, permissions, colours and independent assembly audit reuse existing contracts. All eight M11B.1B joint results were recorded as OPTIMAL and independently audited. The analytic sample sets were fixed before those solves, but source meshes and cameras were chosen afterward. Original J2 preparation was blocked; all four subsequent one-region J3 B1 treatments returned independently audited assemblies with bounded search termination. J3 is a new exploratory control, not a replacement for J2.

Saved pooled authored loss values, mm, recomputed from the recorded data:

| Fixture | J0 | J1 | J3 | J1 vs J0 | J1 vs J3 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Incline | 2.318084 | 1.784607 | 2.318084 | 23.01% improvement | 23.01% improvement |
| Curve | 1.735836 | 1.902493 | 1.735836 | 9.60% regression | 9.60% regression |
| Diagonal | 2.725723 | 2.725723 | 2.520040 | no change | 8.16% regression |
| Flat | 1.324820 | 1.324820 | 1.324820 | no change | no change |

J1 retained two 54200 on incline and four on curve; J3 retained one 24299 on diagonal. J3 diagonal occupancy error rose from 96 to 144 while authored loss improved 7.55%, with five pieces in both cases. Sampled occupancy, nominal depth and authored depth are distinct measures. The catalogue-development gate was not met; the original J1/J2 architecture gate remains unresolved, and J1 did not consistently beat J3. J1's incline advantage used six versus three parts, so its part-count contribution is unresolved.

The joint implementation remains explicitly offline and unreferenced from production routing or fitter code. The only tracked modifications outside documentation are absent: no existing backend, frontend, catalogue, asset, dependency, lockfile, migration or historical algorithm was changed. New joint code and runners are separate files. The human-owned AGENTS.md remains unchanged. An earlier PowerShell text-encoding regression in the catalogue plan was corrected during this review: its original historical bytes were restored and the added M11B status retained. A mojibake degree symbol in the new M11B.1D report was also corrected. Neither correction changes historical solver evidence.

General geometry and constraint pre-allocation bounds, total evaluation work and output-allocation failure handling remain incomplete. The deadline is cooperative and there is no hard memory cap. These are conditions against larger-scale or production use. The M11B.1C diagonal mesh is not topologically watertight because of T-junctions. Its evaluation freeze is retrospective with respect to the joint solves. The M11B.1C saved runner hash differs from the current runner after the documented output-name and import edits; it was not rewritten.

Global joint reconstruction and further objective tuning are deferred. The working experimental solver remains available for possible smaller coordinated substructures. Hierarchical, structure-first reconstruction of substantial missing structures is a next hypothesis, not an established improvement or an implementation in this checkpoint.

## Evidence review

The ignored `m11b2/evidence-verification.json` records structural checks of the four M11B.1A smoke results, forced-slope diagnostic and witness, eight M11B.1B records, both M11B.1C attempts with four blocked J2 records apiece, four completed J3 records, prior post-solve fidelity, frozen protocol, pose hashes, source meshes and 20 source depth/visibility frame pairs. Existing exhaustive-oracle evidence consists of focused tests and earlier reported execution; there is no separate saved per-subset historical record. These are structural/hash checks, not a fresh re-execution of past treatments, solvers or independent audits. All 121 entries of the M11A execution freeze and all 29 authored JSON plus 156 DAT snapshot hashes matched. The existing hash for the M11B.1C runner deliberately remains different from current source.

## Regression and image verification

The full backend suite passed **1,589 tests, with 45 skipped, in 1,726.35 seconds (28:46)**. One skip requires Linux procfs; 44 require `TEST_DATABASE_URL` for a verified disposable PostgreSQL database, which was not configured. No production database was contacted. The initial sandboxed suite and isolated async test were interrupted after stalling; the isolated test passed outside the sandbox and the complete offline suite was rerun there. These results supersede the earlier 1,566-passed / 45-skipped checkpoint for this working tree.

Backend Ruff check, Ruff formatting and strict mypy passed. Frontend lint and production build passed; Vitest reported 219 passed and two skipped (saved Duck and M9A fixture paths not supplied). Warnings concerned Three.js CommonJS deprecation, jsdom navigation, runtime configuration script bundling and a large build chunk. The frontend Docker build initially failed because the frontend directory was incorrectly supplied as context; rerunning with repository root and `-f frontend/Dockerfile` succeeded. Both backend and frontend images built with cached dependency layers. Image inspection found 29 authored JSON assets and reviewed offsets 24299, 24307, 3941, 4032 and 93606 in the backend; the frontend had its index page and no fixture-named served files. The earlier npm audit findings remain a separate pre-production follow-up; cached builds do not constitute a fresh audit.

## Changed files and proposed staging

The exact cumulative staging selection follows; it excludes ignored evidence, meshes, images, credentials and the unrelated untracked file. These are commands for human review, not commands executed during this checkpoint.

```cmd
git add backend/app/conversion/joint_reconstruction.py
git add backend/scripts/evaluate_joint_reconstruction_completion.py backend/scripts/evaluate_joint_reconstruction_m11b1b.py backend/scripts/run_joint_reconstruction_completion.py backend/scripts/run_joint_reconstruction_m11b1b.py backend/scripts/run_joint_reconstruction_m11b1c.py backend/scripts/run_joint_reconstruction_m11b1d.py backend/scripts/run_joint_reconstruction_smoke.py
git add backend/tests/test_joint_reconstruction.py backend/tests/test_joint_reconstruction_m11b1c.py backend/tests/test_joint_reconstruction_m11b1d.py
git add docs/architecture/expanded-lego-catalogue-plan.md docs/architecture/joint-surface-structure-reconstruction.md
git add docs/testing/expanded-lego-catalogue-milestone-11a3.md docs/testing/expanded-lego-catalogue-milestone-11b1a.md docs/testing/expanded-lego-catalogue-milestone-11b1b.md docs/testing/expanded-lego-catalogue-milestone-11b1c.md docs/testing/expanded-lego-catalogue-milestone-11b1d.md docs/testing/expanded-lego-catalogue-milestone-11b2.md
```

Windows CMD reproduction from repository root:

```cmd
backend\.venv\Scripts\python.exe artifacts\catalog-expansion\milestone-11b\m11b2\verify-evidence.py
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
docker build -t image-to-lego-api:m11b2 backend
docker build -f frontend/Dockerfile -t image-to-lego-frontend:m11b2 .
git diff --check
```

The branch is ready for human review as an experimental checkpoint, subject to the 45 documented skips, retrospective and synthetic evidence limits, and unresolved resource bounds. This is not production readiness. No staging, commit, push, merge or deployment was performed.
