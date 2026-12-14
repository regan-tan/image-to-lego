# M12A.1C: downstream conventional artifacts

The eight saved M12A.1B.2 R1 assemblies were independently rebuilt and audited,
then exported as canonical experimental artifacts, LDraw and authored GLB. Each
contains six placements: five frozen foundation parts and one automatically
selected longer part. Frontend consumer tests reconciled six inventory units and
six instruction placements for each artifact. Offline sourcing reported six
eligible and zero excluded units per artifact; the production purchase-ready
consumer retained all six as unresolved because the algorithm is experimental.
No commercial availability or exact mould-specific black manufacture is claimed.
The instruction output is a layer guide, not a proven physical assembly sequence.

| Identity | Catalogue / source / black / mechanics / packing | Authored frontend geometry | Inventory / instructions | LDraw / GLB | Offline sourcing |
| --- | --- | --- | --- | --- | --- |
| 3009 | qualified | four turns tested | 6 / 6 | 6 / 6 | 6 eligible |
| 3008 | qualified | four turns tested | 6 / 6 | 6 / 6 | 6 eligible |
| 2456 | qualified | four turns tested | 6 / 6 | 6 / 6 | 6 eligible |
| 3007 | qualified | four turns tested | 6 / 6 | 6 / 6 | 6 eligible |
| 3666 | qualified | four turns tested | 6 / 6 | 6 / 6 | 6 eligible |
| 3460 | qualified | four turns tested | 6 / 6 | 6 / 6 | 6 eligible |
| 3795 | qualified | four turns tested | 6 / 6 | 6 / 6 | 6 eligible |
| 3034 | qualified | four turns tested | 6 / 6 | 6 / 6 | 6 eligible |

The last three columns count the whole corresponding saved assembly, including
foundation. The browser geometry test compares the authored indices and every
vertex under each quarter turn, including axis and vertical alignment; it is an
automated geometry test, not an interactive browser or screenshot. Actual
WebGL rendering and browser instance-count observation remain unverified. The
8 x 4 cross-format rotation fixture is synthetic, not a mechanical assembly.

Saved-assembly maximum LDraw source-vertex error was `2.85e-14` LDU against
`1e-8` LDU tolerance. Maximum GLB error was `4.03e-9` m against `3e-8` m.
For the synthetic four-turn fixture, maximum LDraw error was `2.28e-13` LDU and
GLB/source and GLB/LDraw error was `4.03e-9` m. Actual GLB readback checks nodes,
authored faces and vertices, colour material, transforms and handedness.

Evidence is in ignored `artifacts/catalog-expansion/milestone-12a/m12a1c/`:
each of the eight fixture directories contains `canonical-artifact.json`,
`model.ldr`, `model.glb`, `inventory.json`, `instructions.json` and
`sourcing.json`; `backend-reconciliation.json` records audits and source readback,
and `turns.ldr`, `turns.glb` and `turns-readback.json` record the separate
synthetic rotation fixture. The exporter reads the saved packing results, checks
the frozen foundation, rebuilds permissions and independently audits the input.
No packing comparison was rerun. The source hash in the artifact identifies the
saved fixture-results file; it is not a hash of an input image.

All original 29 authored assets and 156 DAT files matched the historical hash
snapshot; the eight source-manifest closures and assets also matched. Of 121
M11A freeze entries, 118 match; only the three previously documented changes to
`part_coordinates.py`, `experimental_assembly.py`, and `packing_v8.py` differ.
No historical evidence was rewritten. There are 37 catalogue identities/assets,
33 nominally reviewed identities, 32 experimental assembly identities, 22 opt-in
conventional stock identities and 15 unchanged production fitter identities.

Changed in this slice: `frontend/vite.config.ts`,
`frontend/src/catalogue12a1c.test.ts`, `backend/scripts/export_catalogue_12a1c.py`,
`backend/tests/test_catalogue_12a1c_export.py`, this report, the architecture plan
and a reference in the earlier packing report. Earlier uncommitted M12A work and
the unrelated untracked file are preserved.

Windows CMD from repository root; choose a fresh output directory:

```cmd
set PYTHONPATH=backend
backend\.venv\Scripts\python.exe backend\scripts\export_catalogue_12a1c.py artifacts\catalog-expansion\milestone-12a\m12a1b2\results.json artifacts\catalog-expansion\milestone-12a\m12a1c-NEW
cd frontend
set M12A1C_OUTPUT=..\artifacts\catalog-expansion\milestone-12a\m12a1c-NEW
npm run test -- --run src/catalogue12a1c.test.ts
npm run lint
npm run build
cd ..\backend
.venv\Scripts\python.exe -m pytest -q tests\test_catalogue_12a1c_export.py tests\test_canonical_glb_export.py tests\test_canonical_ldraw_export.py tests\test_experimental_artifact.py tests\test_offline_sourcing.py tests\test_catalogue_12a1b1_mechanics.py tests\test_part_coordinates.py
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
```

Offline sourcing can be regenerated for each resulting inventory using
`python -m scripts.export_offline_sourcing <inventory.json> <fresh-output-dir>`
from `backend`. Backend focused tests passed 164; the new frontend test passed
9 and four existing frontend suites passed 94. Frontend lint and production build,
Ruff, formatting, strict mypy, deterministic catalogue generation and
`git diff --check` passed. Vite reported its existing runtime-config and large
chunk warnings. Full backend regression and Docker were not run.
