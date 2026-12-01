# Expanded LEGO catalogue: Milestone 3A visual qualification

Implemented locally on `feature/expanded-lego-catalog`, 2026-12-01.
Scope: four proposed identities only, with no fitter promotion. This report supersedes
Milestone 2's current inventory counts while preserving its historical evidence.
No algorithm, geometry scoring, V8.19 initial packing, production routing, frontend
rendering, public API, database or cloud contract changes were made.

## Inventory and preserved baseline

| Inventory | Before | After |
| --- | ---: | ---: |
| Central identities | 20 | 24 |
| Checked-in visual assets | 20 | 24 |
| Fitter-enabled entries | 15 | 15 |
| V8.3 eligible entries | 15 | 15 |
| Expanded V8.4 eligible entries | 18 | 18 |
| Checked-in DAT sources | 112 | 126 |

The starting worktree contained the Milestone 2 consolidation. Before modifying it,
`artifacts/catalog-expansion/milestone-3a/before.json` captured every central record,
colour subset, exact catalogue and fitter order, source variant, source frame and
all 132 historical asset/DAT hashes. Its portable copy is
`backend/tests/fixtures/catalogue_milestone_3a_before.json`. An ignored copy of the
starting backend is in `milestone-3a/before/backend/`. Existing Milestone 2 capture
outputs and the frozen benchmark directories were neither modified nor overwritten.
Milestone 2's existing snapshot/tests continue to pin experimental body triangles,
occupancy/volume masks, quarter-turn connectors, supplemental colours, offset pairs
and lateral registry semantics. Tests project its exact historical inventory and
separately assert the precise new additions; no historical assertion was relaxed.

Original central order:

```text
11477 15068 3001 3002 3003 3004 3005 3010 3020 3021 3022 3023 3024 3040b 3622 3623 3710 41769 41770 4286
```

Original fitter order remains exactly:

```text
3001 3002 3003 3010 3622 3020 3021 3004 3022 3710 3005 3623 3023 3024 4286
```

Expanded V8.4 still appends only `11477 15068 3040b`. The builder still sorts runtime
records by canonical ID, keeps explicit fitter ordering, and produces deterministic
bytes. All original record values and colour subsets remain identical. New central
entries are inserted by the builder's existing sort; relative historical order is
unchanged. No new entry belongs to either experimental eligible set.

## Per-part qualification

Dimensions are length x width in studs x nominal body-height in plates. All rows
have official attributed recursive closures, generated offline-reproducible assets,
reviewed +X roof direction and visually/tested 0/90/180/270-degree transforms.
All rows have **unqualified physical bodies**, **unverified mechanical receivers**,
**production disabled**, **experimental disabled**. These are remaining admission
blockers, not failed visual imports. No candidate was substituted, deferred or rejected.

| Canonical / LDraw root / BrickLink | Family | Nominal dimensions | Visual maximum | Triangles | Verified LDraw colours | Status / blockers |
| --- | --- | --- | --- | ---: | --- | --- |
| 54200 / 54200.dat / 54200 | Cheese slope | 1 x 1 x 2 | 1 x 1 x 1.95 | 79 | P16 | Visual qualified; body, underside receiver and mould scope pending |
| 3039 / 3039.dat / 3039 | 45-degree catalogue slope | 2 x 2 x 3 | 2 x 2 x 3.5 | 352 | P16 minus 308 | Visual qualified; body and underside variants/receivers pending |
| 3298 / 3298.dat / 3298 | 33-degree catalogue slope | 3 x 2 x 3 | 3 x 2 x 3.5 | 512 | P16 minus 308,288 | Visual qualified; body and split-tube/finish variant evidence pending |
| 50950 / 50950.dat / 50950 | Curved slope | 3 x 1 x 3 | 3 x 1 x 3 | 172 | P16 | Visual qualified; curved body, stepped underside and receivers pending |

P16 is the **existing** palette, each value prefixed `ldraw:`:
`0,15,71,72,4,320,25,14,19,70,308,2,288,27,1,272`.
No new palette colour was added. All other global/external combinations remain
unsupported; manufactured non-palette colours are evidence only.

### Exact identities and variant scope

Sources are the independent official LDraw roots and these exact BrickLink records:
[54200](https://www.bricklink.com/v2/catalog/catalogitem.page?P=54200),
[3039](https://www.bricklink.com/v2/catalog/catalogitem.page?P=3039),
[3298](https://www.bricklink.com/v2/catalog/catalogitem.page?P=3298),
[50950](https://www.bricklink.com/v2/catalog/catalogitem.page?P=50950).
They happen to use matching number strings here; all three identity fields are still
explicit. No source root is a moved-to redirect in the acquired official archive.
LDraw and BrickLink variant/alias collections are not assumed interchangeable.

* **54200:** BrickLink names a 30-degree 1 x 1 x 2/3 slope; LDraw names 31 degrees.
  This naming difference is retained: family `slope_31` follows the selected visual
  source, display name follows BrickLink. Neither label defines a new fit profile.
  BrickLink alternates: 18862, 33847, 35338, 50746, 63290, 113476. The source has
  rounded corners and a flattened upper edge (2019 geometry), subfiled in 2022.
  Alias/mould equivalence for mechanical purposes remains unverified.
* **3039:** BrickLink alternates 6227, 35277, 63341, 3039f1, 3039f2; notes at least
  two differing underside variants. Imported root update 2003-03 and body subpart
  update 2024-02 select the exact authored underside, not every BrickLink variant.
* **3298:** BrickLink alternate 30474; notes a split-underside-tube variant and
  a smooth polished slope finish for 30474. Root update 2004-02, body subpart
  update 2025-09. No finish/underside equivalence or `4286` profile equivalence is
  asserted merely from the shared slope family label.
* **50950:** BrickLink alternates 1605, 63278, 110132. The exact source/root subpart
  update is 2026-06, with corrected curvature and underside ridges. Older geometry
  and all alternate moulds are outside this visual source selection.

### Acquisition, licences and exact hashes

Official source: [LDraw complete archive](https://library.ldraw.org/library/updates/complete.zip),
retrieved 2026-12-01. Archive SHA-256:
`5aa29ab0e89f8956922eb3ccee8bdc98b99c1b51f2766ca3419315b9ad210241`.
LDConfig declares 2026-11-09; exact per-file official updates and authors are pinned
in [the provenance snapshot](../../part_geometry/milestone-3a-provenance.json).
Earlier pinned archive bytes were not available locally. Only the needed closures
were extracted, and only 14 previously absent DAT files entered the repository.
The complete archive is ignored, not a repository asset.

Root authors are Orion Pobursky (54200, 50950) and James Jessiman (3039, 3298).
Their body subparts credit Orion Pobursky, Willy Tschager, Mark Kennedy and Rene
Rechthaler respectively. All original CC BY 4.0 and author notices in added source
bytes are preserved. Each recursive source has its exact official URL, retained
SHA-256, archive SHA-256 and both sets of attribution statements in the snapshot.
New root hashes below are of original archive bytes, including newline conventions.

| ID | Root source SHA-256 | Generated asset SHA-256 |
| --- | --- | --- |
| 54200 | `3f0c25da3dac0600209a032c53c040b8668e617374997546d5449528eb7099c9` | `d08754563bfaee60f682ce69f342ea3c666b36a94440954d9da2653db2fdec06` |
| 3039 | `301b762e26166a9629c143c83611619e1a12f5530f912cb3759973ab4f6c983d` | `4c99ff69f3a347ed1a20827b6c34b4987f0da10f4589632b726e98c2ecf145c5` |
| 3298 | `d362317a6a7aa9dcb4d84e014acc5d64fecd4ef19a54f5f22ebe3f13a01e1216` | `d67db5ee6159bd039f5d614a013becc939494f0040f175658c6215d708a6c466` |
| 50950 | `95ce8c0315699aa02e600e36a9fed48f991e95974c536ede259caa5c12c7dd9d` | `7dbc18a2f2bb5e507d08d176635e68b8bd0ffe5c4c59e1d43d367cbdd510fe43` |

Closure sizes are 5, 17, 16 and 13 files respectively (shared files counted per part).
Existing primitives were not overwritten. All non-comment records match the archive;
newline differences and `p/stug-1x2.dat`'s attribution/history-only difference do not
alter geometry. The archive credits Steffen for that shared primitive, retained in
the provenance snapshot without editing the old file. Exact new asset byte parity
was checked between imports from the unmodified downloaded archive closure and the
merged portable source tree. No incompatible dependency or geometry conflict remains.
All 20 historical mesh hashes and 112 historical DAT hashes pass preservation tests.

### Manufactured colour evidence

The 2026-12-01 raw BrickLink HTML snapshots remain under the ignored milestone
artifact directory as `<id>.html`. Their SHA-256 hashes, exact URLs, retrieval date,
full Known Colors names and external IDs are in the checked-in provenance snapshot.
Only `data-tab="Known"` entries were extracted and independently compared with the
page's labelled **Known Colors:** section and its catalogue-appearance links
(`catalogItemIn.asp?...&in=A`). All Colors, Popular, render swatches and seller
inventory were excluded. Counts are 61, 54, 37 and 41 Known Colors respectively.
Mapping uses the existing `LegoColor.bricklink_color_id`, never numeric ID equality.
The canonical intersections have 16, 15, 14 and 16 colours.

3039 Dark Brown and 3298 Dark Brown/Dark Green are absent from the reviewed Known
Colors lists and remain unsupported. Unknown `ldraw:999` is rejected for all four.
Known non-palette colours (for example transparent colours, Medium Nougat and
Dark Tan) are recorded as evidence but are not admitted to the global palette.
Identity-level manufacture evidence does not verify a particular underside mould
in each colour, current stock, price, physical strength or buildability.

## Coordinates and actual visual inspection

Source X/right, Y/down, Z/depth map to local Y, -Z, X for every new part.
20 LDU = 1 horizontal stud, 8 LDU = 1 vertical plate; 8 mm/stud, 3.2 mm/plate.
The reviewed explicit source-origin anchors in local stud/plate units are:

| ID | LDraw (0,0,0) in local coordinates | Source toe landmark | Source high landmark |
| --- | --- | --- | --- |
| 54200 | (.5,.5,0) | (-10,-4,-10) | (8,-15.6,9.3333) |
| 3039 | (1.5,1,3) | (20,20,-30) | (20,0,-10) |
| 3298 | (2.5,1,3) | (20,20,-50) | (20,0,-10) |
| 50950 | (1.5,.5,3) | (-10,20,-30) | (-10,0,30) |

Each landmark is present in the actual imported triangle vertices. The source/local
transform round-trips it continuously. Origins agree with visual rebasing, with
minimum (0,0,0); they were established from source body planes, not longest-axis
inference. Square 54200 and 3039 explicitly follow their authored slope direction.
All low-to-high landmark pairs increase in local X and Z.

* 54200 has a sloped face from local X=0, Z=.5 toward the small rounded/flattened
  high edge, maximum Z=1.95. Nominal height stays two plates. It has no top stud;
  a hollow rectangular underside is visible, without certified receiver semantics.
* 3039's toe is Z=.5 at X=0, rising to the three-plate roof at X=1; the plateau
  continues to X=2 and has two authored studs, maximum visual Z=3.5. Its hollow
  underside and ring/tube detail are visual facts only.
* 3298's toe is Z=.5 at X=0, rising to the three-plate roof at X=2; its X=2..3
  plateau has two authored studs, maximum visual Z=3.5. Two underside tube groups
  are visible. Family angle labels do not substitute for a measured body profile.
* 50950 curves from the low X=0 toe, Z=.5 toward X=3, Z=3, without an upward stud
  or a full flat roof row. Its high-end underside is recessed by one plate over
  X=2..3; the rest contains the authored hollow/reinforced structure and ridges.
  It must not reuse the two-plate 11477/15068 body profile.

`rotate_part_local` retains its existing clockwise placement convention:
0 `(x,y,z)`, 90 `(y,L-x,z)`, 180 `(L-x,W-y,z)`, 270 `(W-y,x,z)`.
Tests rotate actual mesh vertices and landmark points, check translated bounds,
round trips and 180-degree asymmetry. No mirror or shape-symmetry inference is used.

Inspection sheets, rendered from actual imported triangles with physical unit scale,
depth buffering, axes, nominal dimensions and visual bounds, were opened and reviewed:

```text
artifacts/catalog-expansion/milestone-3a/54200-inspection.png
artifacts/catalog-expansion/milestone-3a/3039-inspection.png
artifacts/catalog-expansion/milestone-3a/3298-inspection.png
artifacts/catalog-expansion/milestone-3a/50950-inspection.png
```

Each shows front (XZ), end (YZ), top, underside and isometric views at all four
quarter turns. The local `render_inspection.py` regenerates them using existing
NumPy/Pillow dependencies. These are local inspection artifacts, not frozen results,
manufacturing drawings, frontend renderer changes or proof of valid connectors.

## Small metadata safety change

The existing free-string `shape` field now admits `visual_only`. All four entries
use it, explicit geometry/LDraw/BrickLink IDs, no slopeProfile, no fitter order and
`fitterEnabled: false`. The builder requires those external/asset references and
rejects enabling fitting. The old `slope_33` profile constraint remains intact for
non-visual-only entries, including 4286. The new 3298 entry cannot accidentally
inherit its physical profile. No second registry or transport schema is introduced.

`local_physical_geometry` raises an explicit ValueError for visual-only entries;
unsupported shapes cannot obtain its generic rectangular occupancy fallback.
Mechanical resolution returns unevaluated/None, and V8 AssemblyIndex rejects each
new identity. Existing collision representations and mechanical rules are unchanged.
This is an absence-of-qualification guard, not a new collision or receiver contract.

## Validation

Used the installed locked Python 3.12 environment, with
`UV_CACHE_DIR=<repository>/.uv-cache` and `uv run --offline --no-sync`.
Normal tests were deterministic/offline and used no paid providers or production
cloud resources. No dependency or lockfile changed.

* Initial requested focused set plus the new milestone tests: **150 passed in
  25.63 s**.
* Extended regression: **271 passed in 233.74 s** across the eleven files below
  plus `test_surface_grid_v4.py`, `test_v83_refinement.py`,
  `test_v88_physical_placement.py`, `test_v817_lateral.py` and
  `test_v819_initial_packing.py`.
* After adding the final explicit rejection case for a visual-only 3298 inheriting
  `rise_33_3`, the complete catalogue-pipeline file was rerun: **14 passed in 4.73 s**.
  The broader run preceded that final builder diagnostic/test addition; its other
  runtime files did not subsequently change.
* Full backend `ruff check .`: passed. Formatting checks passed for all seven
  changed backend Python files and the builder (using backend's 100-column config).
  Builder Ruff check also passed.
* `mypy app`: **passed, 163 source files**. Strict mypy on the builder also passed.
* `docker build -t image-to-lego-api:local backend`: **passed**. The sandbox initially
  could not access Docker's build lock; the approved local build then completed.
* `git diff --check`: passed. Existing Windows CRLF notices are not content failures.

The focused eleven-file command, from `backend/`, was:

```text
uv run --offline --no-sync pytest -q tests/test_part_catalogue.py tests/test_lego_catalogue_pipeline.py tests/test_ldraw_importer.py tests/test_part_geometry.py tests/test_part_coordinates.py tests/test_conversion_colors.py tests/test_mechanical_connectors.py tests/test_physical_geometry.py tests/test_v84_reconstruction.py tests/test_catalogue_consolidation.py tests/test_catalogue_specialised_geometry.py
```

Coverage includes unique IDs, exact mappings, unchanged old records/colours/order,
complete source inventories, all old hashes, source-frame preservation, isolated
recursive closure copies, offline byte-for-byte mesh regeneration, landmark bounds,
asymmetric rotations, per-part Known Colors intersections, unsupported combinations,
disabled production/experimental eligibility, no physical box fallback, no automatic
connector qualification, deterministic generation and builder rejection guards.
Existing suites exercise V4 fitting, V8.4 body/mask/contact semantics, retained supports,
offset/lateral contracts and V8.19 packing. Assertions were not weakened to pass.

Using the unchanged `backend/scripts/capture_catalogue_parity.py`, all **eight V4
synthetic outputs** and **12 scoped V8.4 outputs** are byte-identical to the existing
Milestone 2 `current-v4` / `current-v84` reference captures. This compares full V4
placements, colours, inventory, instructions and diagnostics, and scoped V8 model,
BOM, LDraw, mechanics and preview triangles. Paired SHA-256 evidence is in
`artifacts/catalog-expansion/milestone-3a/parity-sha256.json`.

Reproduce from the repository root, using fresh output directories:

```powershell
uv run --offline --no-sync --project backend python backend/scripts/capture_catalogue_parity.py --backend-root backend --output-dir artifacts/catalog-expansion/milestone-3a/current-v4 --scope v4 --compare-dir artifacts/catalog-expansion/milestone-2-evidence/current-v4
uv run --offline --no-sync --project backend python backend/scripts/capture_catalogue_parity.py --backend-root backend --output-dir artifacts/catalog-expansion/milestone-3a/current-v84 --scope v84 --compare-dir artifacts/catalog-expansion/milestone-2-evidence/current-v84
```

All four generated assets also matched an import from the downloaded unmodified
archive closure. Regeneration from *only* each checked-in minimal recursive closure
is tested offline in a temporary directory. Catalogue generation matches the
checked-in runtime file and repeated builds are byte-deterministic.

The full approximately 26-minute backend suite, frontend checks and private V8
principal-model runs were **not repeated**. There are no frontend changes. Focused
and extended critical-path regressions plus exact full-artifact parity establish the
scoped preservation claim; they do not replace private-model or deployed verification.
The previously documented intermittent frontend idle-session failure was not
investigated or changed. Historical benchmark reports remain unchanged.

## Files changed by Milestone 3A

Exact Milestone 3A paths (bulk inspection artifacts remain ignored):

```text
backend/app/conversion/generated_part_catalogue.json
backend/app/conversion/part_coordinates.py
backend/app/conversion/part_geometry_assets/3039.json
backend/app/conversion/part_geometry_assets/3298.json
backend/app/conversion/part_geometry_assets/50950.json
backend/app/conversion/part_geometry_assets/54200.json
backend/app/conversion/physical_geometry.py
backend/tests/fixtures/catalogue_milestone_3a_before.json
backend/tests/test_catalogue_consolidation.py
backend/tests/test_catalogue_specialised_geometry.py
backend/tests/test_lego_catalogue_pipeline.py
backend/tests/test_part_catalogue.py
backend/tests/test_part_geometry.py
docs/testing/expanded-lego-catalogue-milestone-3a.md
lego_catalogue/README.md
lego_catalogue/parts.json
part_geometry/README.md
part_geometry/ldraw_source/p/box3u6a.dat
part_geometry/ldraw_source/p/box4-4a.dat
part_geometry/ldraw_source/p/ridgea.dat
part_geometry/ldraw_source/p/ridges.dat
part_geometry/ldraw_source/p/stud4a.dat
part_geometry/ldraw_source/p/stud4s.dat
part_geometry/ldraw_source/parts/3039.dat
part_geometry/ldraw_source/parts/3298.dat
part_geometry/ldraw_source/parts/50950.dat
part_geometry/ldraw_source/parts/54200.dat
part_geometry/ldraw_source/parts/s/3039s01.dat
part_geometry/ldraw_source/parts/s/3298s01.dat
part_geometry/ldraw_source/parts/s/50950s01.dat
part_geometry/ldraw_source/parts/s/54200s01.dat
part_geometry/milestone-3a-provenance.json
scripts/build_lego_catalogue.py
```

The provenance JSON is evidence only, not a runtime identity registry. The baseline
fixture freezes the actual pre-change state; the new test file owns visual-only
qualification and preservation assertions. The builder and two existing runtime
modules implement only metadata validation, explicit frames and the physical guard.

## Remaining blockers and recommended Milestone 4A

No unresolved acquisition or colour blocker prevents these disabled visual entries.
Mechanical mould/colour equivalence, exact receiving contacts, physical body/collision
geometry, support and assembly assumptions remain deliberately unqualified. Authored
meshes are not watertight manufacturing solids. Stud cylinders/tubes/holes cannot
establish legal receivers, clutch, strength, stability or insertion feasibility.
Private V8 principal-model parity remains unverified; no private source inputs were
read or added. Existing production frontend authored-mesh registration/export gaps
from Milestone 2 remain; this milestone does not change or certify that rendering.

Recommended separate Milestone 4A: qualify physical bodies and independently sourced
mechanical contacts in priority order **54200, 3039, 3298, 50950**. Start with the
small cheese slope's bounded body/receiver contract, then the 3039 plateau/underside,
then 3298 without assuming 4286 equivalence, and lastly the corrected curved 50950
with its stepped underside. Establish deterministic orientation, collision and
contact regressions per exact mould before any experimental candidate admission.
Do not enable production or experimental fitting as an automatic consequence.
No claim of physical buildability, reconstruction improvement or performance gain
is made by this catalogue/visual qualification milestone.
