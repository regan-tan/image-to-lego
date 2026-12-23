# M12B.3 downstream qualification and bounded real-model comparison

3037, 93273 and 88930 passed downstream qualification for canonical offline
artifacts. Automated reconstruction supplied the 3037 incline and 88930 broad
curve assemblies. Grounded mechanical fixtures supplied all four 93273 turns.
Four Duck and Mansion searches completed and passed independent mechanical
audits. B2 enumerated all three new identities on both models and committed
zero placements of each. Duck's authored loss rose slightly and Mansion's was
unchanged. Neither model met the frozen utility gate.

## Executable baseline and saved synthetic evidence

The branch was `feature/expanded-lego-catalog` at
`5454070543155f709ab59cde01bc962a56cee91c`. Executable registries contain
40 catalogue identities, 40 authored assets, 36 broader nominal mechanically
reviewed identities, 35 experimental assembly identities, 22 opt-in
conventional packer identities, 14 historical conventional identities and
15 production fitter identities. These are distinct capabilities.

| Stock | Ordered identities |
| --- | --- |
| Conventional stock shared by both arms | 3001, 3002, 3003, 3010, 3622, 3020, 3021, 3004, 3022, 3710, 3005, 3623, 3023, 3024 |
| B1 specialised candidates | 54200, 3039, 3298, 93606, 24299, 24307 |
| B2 specialised candidates | 54200, 3039, 3298, 93606, 24299, 24307, 3037, 93273, 88930 |

The real-model protocol preserves these exact candidate sequences and verifies
the existing iterative retiler's separately ordered, oriented conventional
shapes against the synthetic protocol. The 22-part packer stock is opt-in.

The original M12B.2 freeze has SHA-256
`a122cf0b7bb3d021e508a7a0dd82e2f1a56ddaf39026ba4d10836dfe5410c4a5`.
The saved repeat matched all 12 arm records after removing only search, audit
and engine timings. The frozen comparison gates recomputed exactly. Fresh
rebuilds matched the recorded grounding, components, support edges and
foundations. The read-back also reconciled the candidate logs, accepted
transactions, final poses, quarter-cell target coverage, missing/excess
material, part counts and both nominal and authored fidelity. `m12b2-readback.json`
includes absolute per-view loss and IoU, search and validation work, runtimes
and the independent rebuilds for all 12 arms. The read-back invokes no search.
The focused backend suite exercised four existing B2-only regression cases.
The original 12-arm comparison and its repeat were left intact.

| B2 vs B1 | Authored local mm/ray | Authored whole mm/ray | Accepted B1 → B2 | Final B2 new placement | Frozen gate |
| --- | --- | --- | ---: | --- | --- |
| Incline | 3.27961 → 1.16218, 64.56% reduction | 2.37623 → 0.90545, 61.90% reduction | 1 → 1 | 3037 × 1 | Pass |
| Bridge | 8.40185 → 8.40185, 0% | 6.78264 → 6.78264, 0% | 0 → 0 | 0 | Local gain failed |
| Broad curve | 4.21288 → 0.27158, 93.55% reduction | 3.00832 → 0.18083, 93.99% reduction | 0 → 1 | 88930 × 1 | Pass |
| Flat | 1.25161 → 1.25161, 0% | 1.02249 → 1.02249, 0% | 0 → 0 | 0 | Flat control passed |

The saved bridge preflight draft and final freeze differ by removal of the
lowest 32 protected microcells. The lower protected boundary moved from
1.5 to 1.75 plates before specialised search. The original starting assembly,
target and foundation remained in the freeze. B2 enumerated 16 poses of
93273 on the bridge. Both aligned poses at `(1, 1, 2)`, turns 0° and 180°,
collided with the 3710 preserved at `(1, 1, 4)`. The reviewed roof reached
12.800128 mm where the retained plate started at 12.8 mm. Both candidates
failed before acceptance. The bridge opening and its preserved upper plate
are part of the result. The restrictions on the two raised receivers and on
upper connections remain in force. Support-aware reconstruction is a possible
future investigation.

## Canonical consumers and export read-back

| Saved origin | Assemblies | Placements per assembly | Total |
| --- | ---: | ---: | ---: |
| M12B.2 incline B2 with 3037 | 1 | 2 | 2 |
| M12B.2 broad curve B2 with 88930 | 1 | 2 | 2 |
| M12B.1A.3 3037 grounded fixture, all four turns | 4 | 3 | 12 |
| M12B.1B 93273 grounded fixture, all four turns | 4 | 3 | 12 |
| M12B.1B 88930 grounded fixture, all four turns | 4 | 2 | 8 |

Each assembly was rebuilt and audited before export. All 36 placements
reconcile across the ordered poses, canonical artifacts, inventories, layer
instructions, offline sourcing JSON/CSV, LDraw type-1 records and GLB nodes.
All are black, `ldraw:0`. Offline design-family sourcing admitted 36 pieces
and the production purchase-ready consumer admitted zero. Layer steps grouped
every unchanged placement by its anchor elevation. They do not establish a
physically feasible assembly sequence or enable any interface. The evidence
does not attest to current vendor stock, exact mould-specific manufacture in
black, purchase readiness or physical strength.

| Identity | LDraw axis along part length | Source origin in studs/studs/plates | Authored feature checked |
| --- | --- | --- | --- |
| 3037 | X | (2, 1.5, 3) | Transverse rise from the low edge to the studded ridge |
| 93273 | Z | (2, 0.5, 0) | Two longitudinal curves and the raised central underside |
| 88930 | X | (2, 1, 0) | Transverse curved profile from the low lip to the high edge |

The existing render registry resolves the three entries only for
`canonical-upright-v1` with their exact authored assets and zero net reviewed
visual offsets. The frontend consumer suite exercises the actual
`LegoModelViewer` placement dispatch, authored mesh/material branch, independent
DAT vertex probes, the actual GLB through the `ModelViewer` loader seam, and
the inventory and layer consumers. The application uses 0.4 render units per
plate relative to one unit per stud. The independent file readers checked
source identities and colours, signed LDraw basis matrices, GLB node placement
and handedness, the corrective triangle winding for the reflected 93273 source,
and the actual GLB material. LDraw uses 0.4 mm per unit. GLB uses 0.008 m per
stud and 0.0032 m per plate in its right-handed world frame.

Maximum LDraw source-vertex error was `1.42e-14 LDU` against a `1e-8 LDU`
tolerance. GLB source-vertex error and GLB-to-LDraw difference were each at
most `3.85e-9 m` against the `3e-8 m` tolerance. All 14 fixture folders hold
the source hash, exact saved poses, independent audit, actual export files,
file hashes, transform and frontend records. Manual browser and WebGL
observations are deferred to M12B.4. The development page reads local files
and the checked production build contains no checkpoint page or saved
experiment artifacts.

## Frozen real-model protocol and results

Both prepared models passed preflight. The loader rechecked the original GLB
hashes, frozen masks and poses, ordered physical stock, source camera and
depth hashes, foundation construction, scoped protected-volume exception
registry and independent baseline audit. Each arm started with the same
1,975 Duck or 1,330 Mansion placements, with 19 or 81 frozen foundation
placements respectively. The final audits rebuilt bodies, enabled connectors,
permissions, collision pairs, clearance and grounding from final physical
poses. Each arm had one fully grounded component. No foundation pose changed.
The original historical cavity exceptions remained with the exact retained
owners and studs, 13,456 memberships for Duck and 2,480 for Mansion. No
exception was transferred to a new placement.

`real-models/protocol.json` was frozen before comparative search and has
SHA-256 `0a3ea8e2d2b67db359b4017f60df7f17a007c8df54404ca1920de4190d8436f3`.
It records the SHA-256 of each source/prepared input and every camera. The
runner used the M12B.2 direct enumeration and scoring path over the three
frozen M6A.P2 regions in their original order with the two-plate physical
lift. It used the saved five orthographic directions, at 160 × 160 for each
regional view and 400 × 400 for each whole view. No evaluation region was
chosen from the outcomes. Search retained the six-changed-ray, 0.2 mm mean
gain and regional loss acceptance rules and used the same limits in both
arms. There were 24 anchors and four orientations per identity as applicable,
512 candidates per region, 768 candidates and 1,536 trials globally, eight
transactions, six support plans, 2,500 final parts, 20 million validation
operations, 20 million protection queries, two million input raster pixels,
200 million raster work units and a 120-second cooperative deadline. The
candidate-limits object also preserves its separate 192-trial,
100,000-validation-pair and 30-second legacy fields. The iterative entry point
uses its shared global trial, validation and deadline budgets. The evaluation
used actual authored triangles for all 20 cameras and applied the M12B.2 gates
of at least 10% local improvement, at most 2% whole-depth regression and at
most 0.005 IoU drop in any of the 20 views.

Depth loss is mm per ray. Search work is candidates / trials / validation
operations. The reported time excludes final metrics and image rendering.

| Model / arm | Placements | Accepted | Authored local / whole | Nominal local / whole | Search work | Raster work | Search / final audit s | Stop |
| --- | ---: | ---: | --- | --- | --- | ---: | --- | --- |
| Duck B1 | 1,980 | 2 | 3.952698 / 4.500214 | 3.925858 / 4.406843 | 768 / 612 / 4,990,229 | 23,385,988 | 51.42 / 11.75 | Candidate limit |
| Duck B2 | 1,978 | 1 | 3.954404 / 4.500514 | 3.926754 / 4.406835 | 768 / 596 / 3,289,238 | 15,364,988 | 40.06 / 13.22 | Candidate limit |
| Mansion B1 | 1,330 | 0 | 5.834210 / 4.878691 | 5.824624 / 4.841165 | 324 / 479 / 1,225,695 | 5,643,796 | 15.02 / 10.38 | Regions exhausted |
| Mansion B2 | 1,330 | 0 | 5.834210 / 4.878691 | 5.824624 / 4.841165 | 564 / 741 / 1,264,432 | 5,643,796 | 22.72 / 12.14 | Regions exhausted |

| Model / arm | Covered / target microcells | Coverage | Missing / excess microcells | Whole authored IoU, front / side / rear / top / opposite side |
| --- | --- | ---: | --- | --- |
| Duck B1 | 811,408 / 2,364,800 | 34.31191% | 1,553,392 / 0 | .945790 / .951599 / .945790 / .971279 / .951599 |
| Duck B2 | 811,344 / 2,364,800 | 34.30920% | 1,553,456 / 0 | .945790 / .951573 / .945790 / .971279 / .951573 |
| Mansion B1 | 717,376 / 948,032 | 75.67002% | 230,656 / 0 | .937058 / .903785 / .937058 / .841908 / .903785 |
| Mansion B2 | 717,376 / 948,032 | 75.67002% | 230,656 / 0 | .937058 / .903785 / .937058 / .841908 / .903785 |

Material coverage compares positive-volume body microcells with the original
frozen target mask after lifting. Studs and the foundation are excluded.
Silhouette missing/excess counts are separate pixel diagnostics. Duck's
local authored pixel counts changed from 5,748/2,965 to 5,810/2,939 and
whole counts from 8,140/6,470 to 8,148/6,464. Mansion retained
22,869/5,426 local and 12,035/22,393 whole. All per-view nominal and authored
metrics and matched source/assembly images and depth error maps for the three
regional fronts and whole front are saved.

| Identity | Duck B2 proposals and final reasons | Mansion B2 proposals and final reasons | Committed B2, Duck / Mansion |
| --- | --- | --- | ---: |
| 3037 | 128 · 36 bounds, 92 material permission | 96 · 24 bounds, 72 material permission | 0 / 0 |
| 93273 | 64 · 14 bounds, 50 material permission | 48 · 12 bounds, 28 material permission, 8 body collision | 0 / 0 |
| 88930 | 128 · 36 bounds, 92 material permission | 96 · 24 bounds, 72 material permission | 0 / 0 |

B1 had zero proposals of each of those identities. The saved arm records
contain the complete identity inventories, trial-level rejections, accepted
transaction poses and all final poses. Duck B1 ended with one 24307 at
`(15, 11, 19)`, 270°, and Duck B2 ended with one at `(16, 11, 19)`, 270°.
B2 used one more 3005, one fewer 3023 and two fewer 3024 placements. Mansion
retained its complete conventional starting assembly in both arms. The Duck
candidate cap was binding for both treatments. Duck B2 reached it after one
transaction, having spent 320 candidate operations on the three new identities.

Duck B2 increased local authored loss by 0.001706 mm/ray (+0.04316%) and
whole loss by 0.000300 mm/ray (+0.00667%). Its largest per-view IoU drop
was 0.001111 in two views of region 2. It covered 64 fewer microcells
(−0.00789% relative to B1) and used two fewer placements (−0.10101%).
Mansion had zero paired fidelity, coverage and placement changes. Both passed
the whole-depth and per-view non-regression checks and failed the local
improvement check. The bounded experiment is closed with zero of two utility
passes. The synthetic incline and broad-curve gains apply to their own targets.

## Integrity, verification and remaining scope

All 29 original authored assets and 156 original DAT hashes matched, as did
each of the eight M12A and three M12B authored assets and source closures.
The executable historical stock order, joint stock and default configuration
tests passed. The original 121-entry M11A execution freeze still has SHA-256
`2f69788194ae5a819fcbb364b925435277d20198955c4e7ac7cd4af86eae025b`.
112 files match it exactly. The eight intentional M12B.1B and M12B.2
mismatches retain their recorded hashes. M12B.3 adds one intentional
comparison difference for the explicit canonical export admission.

| File | Frozen SHA-256 | Current SHA-256 |
| --- | --- | --- |
| `backend/app/conversion/v8_outputs.py` | `c8e486e08e449ec39c570a5dba3b6cad1b94af30da2fc5f6a18020aec54369c3` | `65e945b755fddf103e649316697be4e4ae2678d0065c1f48c0114bcc7e737d8c` |

The four real-model runs were the only comparative reconstructions in this
slice. A local preflight report-directory error occurred before
any search attempt. The failed preflight log and draft protocol are retained
alongside the final freeze. Historical freezes, experimental results, worktree
implementation and the unrelated untracked file were preserved. The saved
historical evidence hashes rechecked in `historical-integrity.json`.

The focused suites passed 496 backend tests and 139 frontend tests. The
frontend run enabled all new and selected historical fixtures. Backend Ruff
lint and format check, strict mypy, frontend lint and
production build, byte-identical catalogue regeneration, and tracked and new
file whitespace checks passed. The frontend build reported the existing
runtime-config script and large chunk warnings. The test and build logs, exact
changed-file inventory and reproduction commands are under
`artifacts/catalog-expansion/milestone-12b/m12b3/`. Full backend regression,
Docker, manual browser observations and the Git checkpoint are M12B.4 work.
Production fitting, sourcing and raised-receiver admission retain their
historical boundaries.

## Windows CMD reproduction

Run from the repository root with the existing backend environment, npm
installation and ignored M12B.1/M12B.2 and real-model inputs. Use a fresh
output directory. The real-model run command invokes exactly four new searches
when both models pass preflight. The export command reads the saved synthetic
evidence and rebuilds it without invoking the selector. The test command below
omits the four synthetic B2-only replay checks from the recorded focused run.

```cmd
set PYTHONPATH=backend
set M12B3_REPRO=artifacts\catalog-expansion\milestone-12b\m12b3-repro
backend\.venv\Scripts\python.exe backend\scripts\qualify_catalogue_12b3.py export --output "%M12B3_REPRO%"
backend\.venv\Scripts\python.exe backend\scripts\run_catalogue_12b3_real.py freeze --output "%M12B3_REPRO%\real-models"
backend\.venv\Scripts\python.exe backend\scripts\run_catalogue_12b3_real.py run --output "%M12B3_REPRO%\real-models"
backend\.venv\Scripts\python.exe backend\scripts\run_catalogue_12b3_real.py evaluate --output "%M12B3_REPRO%\real-models"
xcopy /E /I /Y artifacts\catalog-expansion\milestone-12a\m12a1c "%M12B3_REPRO%\historical-frontend\m12a1c"
pushd frontend
set M12B3_OUTPUT=..\%M12B3_REPRO%\downstream
set M12A1C_OUTPUT=..\%M12B3_REPRO%\historical-frontend\m12a1c
set M12A3_SOURCE=..\artifacts\catalog-expansion\milestone-12a\m12a2b
set M12A3_OUTPUT=..\%M12B3_REPRO%\historical-frontend
npm run test -- --run src/catalogue12b3.test.tsx src/catalogue12a1c.test.ts src/catalogue12a3.test.ts src/legoRenderGeometry.test.ts src/reviewedGeometryRegistry.test.ts src/legoBuildInstructions.test.ts src/legoPartsList.test.ts src/schemas/legoModels.test.ts src/components/PartThumbnailLists.test.tsx
npm run lint
npm run build
popd
backend\.venv\Scripts\python.exe backend\scripts\qualify_catalogue_12b3.py source --output "%M12B3_REPRO%"
backend\.venv\Scripts\python.exe backend\scripts\qualify_catalogue_12b3.py integrity --output "%M12B3_REPRO%"
backend\.venv\Scripts\python.exe scripts\build_lego_catalogue.py --output "%M12B3_REPRO%\catalogue-regenerated.json"
fc /b backend\app\conversion\generated_part_catalogue.json "%M12B3_REPRO%\catalogue-regenerated.json"
git diff --check
pushd backend
.venv\Scripts\python.exe -m pytest -q tests/test_catalogue_12b3_export.py tests/test_experimental_artifact.py tests/test_canonical_ldraw_export.py tests/test_canonical_glb_export.py tests/test_offline_sourcing.py tests/test_part_coordinates.py tests/test_part_catalogue.py tests/test_part_geometry.py tests/test_catalogue_specialised_geometry.py tests/test_catalogue_3037_geometry.py tests/test_catalogue_3037_mechanics.py tests/test_catalogue_93273_mechanics.py tests/test_catalogue_88930_mechanics.py tests/test_mixed_stock_qualification.py tests/test_specialised_qualification.py tests/test_mechanical_connectors.py tests/test_catalogue_12a1c_export.py tests/test_catalogue_12b2_selection.py tests/test_iterative_reconstruction.py tests/test_specialised_reconstruction.py tests/test_historical_cavity_protection.py tests/test_joint_reconstruction.py tests/test_fidelity.py -k "not test_frozen_surface_selection and not test_bridge_retiling_collision_is_reproducible_and_rolls_back"
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
popd
```
