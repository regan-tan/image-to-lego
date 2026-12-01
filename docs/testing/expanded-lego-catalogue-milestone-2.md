# Expanded LEGO catalogue: Milestone 2 consolidation

Implemented locally on `feature/expanded-lego-catalog`; no deployment or promotion.
Scope follows the [Milestone 1 plan](../architecture/expanded-lego-catalogue-plan.md).
The pre-edit repository commit was `12f9c4fcad01cdfb31f3ed03a230bd4d77729407`;
the original V4 comparison commit is `fa56b546626edccdb19615a8106b223c262f817d`.
Historical reports and `artifacts/catalog-expansion/baseline-v4/` are unchanged.

## Change and invariants

| Inventory | Before | After |
| --- | ---: | ---: |
| Central identities | 18 | 20 |
| Production fitter-enabled | 15 | 15 |
| Generated geometry assets | 20 | 20 |
| Distinct existing identities, including scoped experiments | 24 | 24 |
| V8.3 eligible entries | 15 | 15 |
| Expanded V8.4 eligible entries | 18 | 18 |

`11477` and `3040b` now live in `lego_catalogue/parts.json`, regenerated through
`scripts/build_lego_catalogue.py`. Both remain disabled with no fitter order.
Their complete `LegoPart` values equal the previous V8.4 definitions, so no
compatibility adapter is necessary. `EXTRA_PARTS` now resolves central objects
in the same order: `11477, 15068, 3040b`. Profiles, collision masks, centre-cell
occupancy, low-row support, connectors and supplemental colours stay in their
existing experimental modules. Generic mechanical resolution remains unevaluated.

Production fitter order, and the V8.3 eligible order, remain exactly:

```text
3001 3002 3003 3010 3622 3020 3021 3004 3022 3710 3005 3623 3023 3024 4286
```

Expanded V8.4 appends `11477 15068 3040b`. Neither membership nor disabled status
changes the independent staged-wedge, offset or lateral experiment gates.

| Identity | Dimensions: length × width × plates | LDraw / BrickLink | Central colours |
| --- | --- | --- | --- |
| 11477 | 2 × 1 × 2 | 11477 / 11477 | 0, 15, 19, 70, 71 |
| 3040b | 2 × 1 × 3 | 3040b / 3040 | 0, 15, 19, 71 |

Colour numbers above use the `ldraw:` namespace. These are the existing reviewed
V8.4 subsets, not complete manufacturing lists. Supplemental element-photo pairs
remain 11477/28 (6101254), 11477/84 (6167646), and 3040b/84 (6058135), only in the
existing V8 palette. Unsupported red and unknown IDs remain rejected.
No source variant was changed: 3023 uses 3023b, and wedges use 41769a/41770a.

Before editing runtime/source definitions, captured all original central records,
fitter and experimental order, per-part colours, supplemental pairs, 20 asset
hashes, all checked-in DAT hashes, all 20 frames, V8.4 extra definitions, body
triangles, both masks and world connectors at four rotations, offset registry/
pair scope and lateral proxy definitions. The portable regression snapshot is
`backend/tests/fixtures/catalogue_milestone_2_before.json`; the full local capture
is `artifacts/catalog-expansion/milestone-2-evidence/before.json`.
Triangle regression hashes normalize trig rounding to 12 decimal places in local
stud/plate units; same-environment export parity below compares exact bytes.

## Visual metadata audit and deferrals

All original 18 entries and the two consolidated identities have checked-in source
closures, assets and explicit frames. Existing provenance hashes are in
`part_geometry/README.md` and the assets' `source` fields. The snapshot regression
pins every asset and the complete DAT tree, including shared primitives.

| Existing central identities | Metadata present before/after | Decision |
| --- | --- | --- |
| 3001, 4286, 15068 | geometryAsset and explicit same-number LDraw root | Retain |
| 41769, 41770 | geometryAsset and explicit a-variant roots | Retain; no mirrored mechanical promotion |
| 3002, 3003, 3010, 3020, 3021, 3022 | LDraw root present; geometryAsset absent | Defer geometryAsset |
| 3023 | LDraw 3023b present; geometryAsset absent | Defer geometryAsset; retain selected variant |
| 3004, 3005, 3024, 3622, 3623, 3710 | geometryAsset and ldrawId absent | Defer both; reviewed same-number roots/frames remain available separately |

There are **13 missing geometryAsset fields and six missing ldrawId fields** among
the original entries. They describe existing evidence gaps in metadata, not missing
assets. Adding geometryAsset changes the public worker's placement JSON and V8
`part_triangles` preview from a proxy to authored triangles. It can also change
`LegoPart` equality/checkpoint compatibility. Browser authored rendering uses an
independent registry with only 3001 and 4286. Backend geometry registration cannot
establish accurate browser rendering. Defer these corrections together to the
rendering/export milestone, with old-artifact round trips and coordinate parity.
No existing production record was edited in this milestone. A consumer regression
also pins an existing visual mismatch: the unregistered `curved_1x2` fallback
draws a box with two generic studs for 11477, whereas `slope_1x2` suppresses studs
for 3040b. Identity consolidation preserves both paths. Correct curved rendering
requires authored registration and must not be claimed by this milestone.

Current provenance documentation now makes browser registration explicit and links
the central records to existing V8.4 evidence. Historical V8.2/V8.3 sections remain
historical. No missing acquisition date, complete colour list, transform or
mechanical qualification was invented.

## Remaining experimental identities

| Identity | Existing evidence | Missing central admission evidence / decision |
| --- | --- | --- |
| 15573 | Checked-in official CC BY 4.0 DAT; black element 6092587; reviewed LDU registry with both end receivers, centred stud and 3024 cap | No reviewed central source frame or generated catalogue asset; central mapping/provenance integration and compatible round trip still needed. Preserve black-only V8.8 fixture and offset poses. |
| 4070 | V8.17 measured body/side stud, installed Studio source/element digests; black element 407026 | No portable verified source closure/license review, generated asset, central frame or enumerated reviewed colour subset. Retain upright-anchor/sideways-3005 contract only. |
| 87087 | V8.17 measured body/side stud, installed Studio source/element digests; black element 4558954 | Same portability/frame/colour gaps as 4070; preserve separate source origin and lateral stud location. |
| 99207 | Installed Studio diagnostic base/flange proxy and compound reach probes | Portable source/licensing, central frame/asset/colours and reviewed attachment contract absent; remains diagnostic, excluded from SUPPORTED_ADAPTERS. |

None receives a central record. Studio files were neither read for redistribution nor
copied. Existing offset/lateral fixtures and V8.19 initial packing are unchanged.
Their regression suites still enforce exact poses, ownership of retained support,
collision, protected-space and invalid-contact rejection. Nominal connectivity
does not establish strength, stability, insertion feasibility or buildability.

## Validation

Commands use the installed locked environment without dependency changes:
`UV_CACHE_DIR=<repository>/.uv-cache`, then `uv run --offline --no-sync ...`.
The first uv attempt could not write its default sandbox cache; using this local
cache resolved it. Windows frontend commands use `npm.cmd` because PowerShell
blocked the npm.ps1 launcher.

The pre-change focused suite passed **153 tests in 22.05 s**. The final focused suite
adds `test_catalogue_consolidation.py` to the eleven files named in the request:
**165 passed in 24.31 s**. It covers complete old records, uniqueness, exact fitter
order, canonical lookup reuse, disabled admission, colours, all asset/source hashes,
frames, bodies, collision/occupancy masks, four-rotation connectors and experimental
registries; existing tests cover placement, support, invalid contacts and replay.
Both consolidated assets reproduce byte-for-byte from the checked-in LDraw closure.
Catalogue generation is byte-deterministic and equals the committed runtime JSON.

Backend Ruff passes for the full backend tree; Ruff formatting passes for all
five changed Python files. `mypy app` passes for 163 source files, and strict mypy
also passes for the parity capture script. The local Docker build
`docker build -t image-to-lego-api:local backend` passes.
Parity-tool smoke checks also pass: altered artifact bytes, an extra artifact file
and an invalid backend root are all rejected; an invalid root creates no output.

Frontend ESLint and production build pass. The final complete suite with
`npm.cmd run test -- --run --no-file-parallelism` passes **179 tests in 16 files**
(112.17 s). The new two consumer regressions pass. An initial unmodified frontend
run passed 177 tests; two subsequent parallel runs hit the existing
`App > logs out an idle user and removes cached private data` timing assertion.
That unchanged test passed alone (1 passed, 24 deselected), and the full serial
run passed. No auth implementation or existing assertion was changed. Existing
Three.js CommonJS, jsdom navigation, runtime-config script and large-bundle
warnings are unrelated to this catalogue change.

The sandboxed full backend suite stalled at the first async fixture, before its
test body: a diagnostic faulthandler trace identified Python's Windows
`socket._fallback_socketpair` blocking in `accept` while initializing the asyncio
Proactor event loop. Those attempts were stopped. The same offline suite was
rerun outside the sandbox: **1005 passed, 45 skipped, zero failures in 1718.55 s
(28 min 38 s)**. This is the original 993-passed/45-skipped baseline plus the
12 added focused regression cases. Normal tests used no paid provider or
production cloud calls.

## V4 benchmark and exact artifact parity

New output: `artifacts/catalog-expansion/milestone-2-v4/`. Exact requested command,
from backend (with the offline/cache settings above):

```text
uv run python scripts/benchmark_conversion_fidelity.py --suite synthetic --algorithm surface-grid-v4 --target-parts 100 --full --output-dir ../artifacts/catalog-expansion/milestone-2-v4
```

| Case | Mean IoU before -> after | Chamfer mm before -> after | Parts before -> after | Seconds before -> after |
| --- | --- | --- | --- | --- |
| box | 0.836923 -> 0.836923 | 4.591284 -> 4.591284 | 341 -> 341 | 46.857 -> 52.395 |
| thin-wall | 0.817272 -> 0.817272 | 2.133236 -> 2.133236 | 298 -> 298 | 35.655 -> 37.752 |
| sphere | 0.788262 -> 0.788262 | 4.430654 -> 4.430654 | 268 -> 268 | 41.916 -> 41.293 |
| cylinder | 0.874689 -> 0.874689 | 4.658407 -> 4.658407 | 455 -> 455 | 104.050 -> 133.609 |
| pyramid | 0.747824 -> 0.747824 | 3.183155 -> 3.183155 | 162 -> 162 | 31.086 -> 40.918 |
| l-profile | 0.838745 -> 0.838745 | 3.354366 -> 3.354366 | 462 -> 462 | 49.437 -> 61.155 |
| ring | 0.801390 -> 0.801390 | 2.998531 -> 2.998531 | 349 -> 349 | 33.444 -> 45.927 |
| open-box | 0.871840 -> 0.871840 | 7.603030 -> 7.603030 | 444 -> 444 | 64.190 -> 78.539 |

All eight case records are equal after removing only `runtime`. This includes
source hashes, settings, part quantities, all per-view silhouette and surface
metrics, opening diagnostics, buildability, conversion diagnostics and termination
status/reasons. All cases completed without a failure reason; V4 conversion
diagnostics remain null. The 24 overlay PNGs are byte-identical. Runtime is
environment-dependent; the benchmark and independent parity captures overlap on
this machine, so timing is descriptive and cannot support an optimization claim.

The old benchmark stores quantities and diagnostics but no complete placements.
`backend/scripts/capture_catalogue_parity.py` therefore captures the full production
worker serialization for all eight synthetic cases: ordered identities, poses,
colours, inventory mappings, instructions and mechanical diagnostics. It also
captures 12 supported V8.4 fixtures (three extra parts × four quarter turns), each
with model JSON, BOM, LDraw, mechanical details and authored visual triangles.
All **eight V4 outputs and 12 V8.4 outputs are byte-identical** against the original
commit. A local `milestone-2-evidence/parity-sha256.json` records the 20 paired hashes.
This also establishes exact V4 colour, placement/orientation, inventory, instruction
and equality of mechanical diagnostics in artifacts, beyond aggregate fidelity parity.

Reproduce from the repository root using a fresh output directory for each run:

```powershell
git archive --format=zip --output=artifacts/catalog-expansion/original.zip fa56b546626edccdb19615a8106b223c262f817d backend/app
Expand-Archive -LiteralPath artifacts/catalog-expansion/original.zip -DestinationPath artifacts/catalog-expansion/original
uv run --offline --no-sync --project backend python backend/scripts/capture_catalogue_parity.py --backend-root artifacts/catalog-expansion/original/backend --output-dir artifacts/catalog-expansion/original-v4 --scope v4
uv run --offline --no-sync --project backend python backend/scripts/capture_catalogue_parity.py --backend-root backend --output-dir artifacts/catalog-expansion/current-v4 --scope v4 --compare-dir artifacts/catalog-expansion/original-v4
```

Repeat the last two commands with `--scope v84` and fresh output directories.
`--compare-dir` rejects missing/extra JSON files and any differing bytes. Require
exactly eight V4 and 12 V8.4 JSON files in the respective captures.
The actual run used an in-memory Git ZIP extraction under
`milestone-2-evidence/original/`, with outputs `original-v4`, `current-v4`,
`original-v84-checked`, and `current-v84` beside it. No checkout, reset, worktree,
commit, push or branch mutation was performed. Artifacts remain ignored.

These checks establish V4 synthetic and scoped V8 fixture parity. They do **not**
establish V8 principal-model parity: private principal inputs/checkpoints were not
used or available as portable test fixtures. Historical reports were not rewritten.

## Modified files and next milestone

| File | Purpose |
| --- | --- |
| lego_catalogue/parts.json | Two canonical disabled identities |
| backend/app/conversion/generated_part_catalogue.json | Reproducible generated runtime records |
| backend/app/conversion/v84_parts.py | Central identity lookup; unchanged scoped mechanics |
| backend/tests/test_part_catalogue.py | Count and uniqueness regression |
| backend/tests/test_part_geometry.py | Reference set and both source regeneration cases |
| backend/tests/test_catalogue_consolidation.py | Before/after invariants and colour rejection |
| backend/tests/fixtures/catalogue_milestone_2_before.json | Portable pre-edit evidence snapshot |
| backend/scripts/capture_catalogue_parity.py | Original-commit V4/V8 artifact parity capture |
| frontend/src/legoRenderGeometry.test.ts | Schema round trip, inventory, sourcing gate and unchanged browser fallback |
| lego_catalogue/README.md | Current counts and exact scoped colour provenance |
| part_geometry/README.md | Current source/frame linkage and browser registration limitation |
| docs/testing/expanded-lego-catalogue-milestone-2.md | This review and results |

Recommended next implementation: the approved small slope/curved-slope batch,
after independently pinning each selected root, licensed source closure, manufactured
colours, coordinates, body and scoped receivers. The metadata audit is ready to guide
that work; it grants no fitter admission. Resolve production rendering/export
metadata separately. Do not couple the next batch to V8.19 scoring/packing changes.
Milestone 3 was not started. No dependencies, algorithms, routing, schema, cloud
resources or paid calls were added; no physical-buildability claim is made.
