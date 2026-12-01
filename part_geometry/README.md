# LDraw-derived part geometry

Milestone 4A adds separate, explicitly callable offline qualification for the four
Milestone 3A source variants. See
[the qualification records](milestone-4a-qualification.json) and
[review report](../docs/testing/expanded-lego-catalogue-milestone-4a.md).
Conservative body envelopes, positive-volume coverage and continuous collision
checks are available for 54200/3039/3298/50950; nominal vertical interfaces are
reviewed only for 54200/3039/3298. 50950's old shadow receivers remain unevaluated
against its corrected 2026-06 underside. All 24 visual assets and 126 DAT sources
retain their exact bytes; this work adds no fitting admission or manufactured
colour combination. The earlier visual-only milestone statements below describe
their original qualification scope, not a change to the preserved visual assets.

`backend/app/conversion/part_geometry_assets/` holds the small, generated visual
meshes used by both the backend loader and frontend viewer. This directory keeps
their provenance and minimal LDraw source evidence. Fitting and `silhouette-v1`
deliberately continue to use their simple grid occupancy and slope prism representations.

## Pinned source and attribution

- Source: official [LDraw.org Parts Library complete archive](https://library.ldraw.org/library/updates/complete.zip), core update **2026-04**, downloaded 2026-10-11.
- Archive SHA-256: `425f67cd40bf4d19e7c7949af7d517a906a3c27499c1de4d5336c08274d1b7ad`.
- License: source files declare [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The generated JSON is a derived, normalized representation.
- Part `15068` was retrieved on 2026-10-16 from the official complete archive at core update **2026-09** (archive SHA-256 `f3e496d0ede69ca7942fa4aa198e661ee2d22723906101e2e339d8917a4dd5f2`); its root source SHA-256 is recorded below.
- Attribution: LDraw.org Parts Library; root files credit James Jessiman (`3001.dat`, `4286.dat`) and Chris Böhnke / KnightOfTarenta (`s/4286s01.dat`).

| Part | LDraw source | Source SHA-256 | Generated asset SHA-256 |
| --- | --- | --- | --- |
| 3001 | `parts/3001.dat` | `70968cb5e4baa92dc6a1939aca7526b8566a17dbea49da9b91182aa864e412c4` | `544927f8d87678a76411b00a30b50a154463f0e926e774a7a72faf5d6f38238b` |
| 3002 | `parts/3002.dat` | `043f21edd7a26840d496c082243e96e95f4c6537330ee7281604fc550d32cbdb` | `b90cd82a355ecb930a1f412beeadd8eeeb41510dc394165a96aa834c9f2f3177` |
| 3003 | `parts/3003.dat` | `487e154fb8ce31d228fd681722d3bf9a9088e2cc0c4d489a41e78dff2b684a5e` | `fc6ff83c7fa5959ba93a7f8cd5a051111d420b001dc262cfca00efcfde00ab4d` |
| 3010 | `parts/3010.dat` | `49b66a245c8c235164b233cf5da8adc78efe3061f531de917cf3993bff5f175a` | `1d4bd7c857c02fd88336df3e05f77235cac23b2f1583ba25e265a5112eb90481` |
| 3020 | `parts/3020.dat` | `253a6a94857e6f4ebfffb4dff6d28be88dea01a22fe00a4124e23254ca4677a2` | `ff091d4d6503c31a5c62e702fbef2b541c96b31405d9875343f36762835e0ddb` |
| 3021 | `parts/3021.dat` | `4e4507e4e1eaf42007fb062a0972ddd4e227fdd0fc9510fdf2ab6419e56e63d4` | `69ee5ab7802472d02891dfbdd877b5755f211cf438c9c9ed7ca4a86786abaa89` |
| 3022 | `parts/3022.dat` | `5d9182e2eb332c19c20aed9f3728aad121a7ef2281a3f21da78ad374776b5121` | `2e87f48650766380d19721c606e93ec6fd768dfc4fe508f8a868ca6c892d5446` |
| 3023 | `parts/3023b.dat` | `4d26eb1e8f7432fc4df3a24b935f78a8c14529d110860d7463adb786317f539d` | `3f320bdc9b45c0f24cf15947814cef917fa453a499c47e50795cbf86e6005764` |
| 4286 | `parts/4286.dat` | `ce0b8fe0d83dd527625b773a26725ec927d462bc4216a8f3912fc72862016539` | `57e23c4b794d5c89e0edb5ac4ee5f966c061db2e666cc90be4be7ae0ab6848f7` |
| 15068 | `parts/15068.dat` | `511c620c73d116a9564248a4adb0f564b90f12f1428a4a9276b4bae4f9bd7e4c` | `2d23f0315c53d994895ccdab55ed6542f6d20bfe800b614ec7e78fa454a3949a` |
| 41769 | `parts/41769a.dat` | `0b069ab042f2cc8297a52e76b49a06e504cd4e9a51f02d6aea8c63f686c28ff8` | `a0e9fad37353af27f0e33b67db62a205f6ba4c6e4410089987ce576596e707cc` |
| 41770 | `parts/41770a.dat` | `59648c2ca07a51d82fdc9aabf4edb65f4942760dc9df3b64946d13fd82b0303d` | `5f11777e9edc341498c0b523afe131d192e6afcfe3f63716a560a1fd1100b1ac` |

## Regeneration

Given an extracted official `ldraw` directory, run from `backend/`:

```powershell
uv run python ../scripts/import_ldraw_geometry.py <ldraw-directory> ../backend/app/conversion/part_geometry_assets
```

The importer supports the type 1 references, type 3 triangles, type 4 quads,
and `BFC INVERTNEXT` needed by these source hierarchies. It converts LDraw units
once into local application units: 20 LDU = one horizontal stud and 8 LDU = one
vertical plate. Each asset's configured long LDraw axis becomes local `x`; the
other horizontal axis becomes local `y`, LDraw `y` (down) becomes local `z` (up),
and the resulting bounds are translated to start at `(0, 0, 0)`.

`ldraw_source/` contains the checked-in dependency closures needed to regenerate
the assets. Root DAT files retain their LDraw author and license statements.
V8.2 generated its seven additional rectangular meshes directly from the
[checked-in calibration corpus](../docs/architecture/mechanical-calibration-source-corpus.md).
Run this command from `backend/` to reproduce them offline.

```cmd
uv run --offline --no-sync python ..\scripts\import_ldraw_geometry.py ..\part_geometry\ldraw_source app\conversion\part_geometry_assets --part-ids 3002 3003 3010 3020 3021 3022 3023
```

V8.2's rectangular catalogue still lacks checked-in meshes for 3004, 3005, 3024,
3622, 3623 and 3710. It uses labelled nominal body proxies for those IDs.

### V8.3 rectangular preview meshes

V8.3 adds CC BY 4.0 meshes for those six parts. The root files credit James
Jessiman and the referenced files carry their own author statements. The
source was the [official LDraw complete archive](https://library.ldraw.org/library/updates/complete.zip)
retrieved on 2026-11-24 with SHA-256
`023083918da2d3697c794fb4267975509584f3611b993095874206a803fa610f`.
The merged local source closure preserves the earlier primitives and produces
the same six JSON files byte for byte as the downloaded archive.

| Part | Root DAT SHA-256 | Generated JSON SHA-256 |
| --- | --- | --- |
| 3004 | `e1caee3b32175393c9d6ea176a47f8869173a01d03a451e1cfe10d09167c0203` | `dc9ca833dfc10be6b4992d9c78f656e4e222a110cdc3e645de0bcee801e1cf91` |
| 3005 | `f86e5f3aed432cab8f5dffcf2e41a9f2ee8c3bd4dcad1732da9630837849a4f8` | `078adc8070f45e913a7187b2d2345a184ebbc757e54fba74ed2d372dbf07c824` |
| 3024 | `e053af4f232374b0c8da2dc0f9620bedf0576ca43d7c3ceebc6676050ae61da8` | `f28b4baaea1eaaf0cadee11499f7030df36343c93c8486cc8efdc8252d4a71ed` |
| 3622 | `9317bcec4fbcddbd38ed3972d25ea95d685101904f3ed86c7e769a9f356245d8` | `7adaf6c890cc69873b8e05cf5e4ae2e5b771cb8e88cce84301f96482c72b10c3` |
| 3623 | `08f74845fceb4b39976d8ba56c0d59970483b8956cc59eb08e9f01ca579467e2` | `f5c8f5b6354376bf38662a6e6cf4fdb6b51ce4898ff84e76fa40d4be1a16ca38` |
| 3710 | `1a2d17e3e35750ccf02a54c7aee0cf7485c1c8596492746fc798d341399a3a6e` | `dae6c2d3f9dbf081b6c5e80b069e036bdf0b80d77b2d0aa0d3cef9491940ecb6` |

Regenerate from `backend\`.

```cmd
uv run --offline --no-sync python ..\scripts\import_ldraw_geometry.py ..\part_geometry\ldraw_source app\conversion\part_geometry_assets --part-ids 3004 3005 3024 3622 3623 3710
```

To add a part, pin its source closure and explicit frame in `part_coordinates.py`,
generate its JSON with `--part-ids`, and record its hashes here. Catalogue metadata
and browser registration require a separate compatibility review: the current
browser registry imports only 3001 and 4286. A backend asset alone does not make
the browser display authored geometry.

## Parts 41769 and 41770 source foundation

BrickLink identifies `41769` as **Wedge, Plate 4 x 2 Right** and `41770` as the distinct
**Left** paired part. Both have a 4 by 2 stud envelope. The one-plate catalogue height describes
the plate body; the generated visual meshes have a 1.5-plate z bound because they include studs.

The current official LDraw library (retrieved 2026-10-17) makes the visual-source decision
explicit rather than relying on matching number strings:

| Catalogue identity | BrickLink ID | Official LDraw compatibility file | Canonical visual source | Separate visual variant |
| --- | --- | --- | --- | --- |
| Right wedge | `41769` | `parts/41769.dat` redirects to `41769a.dat` | `parts/41769a.dat`, without chamfer | `parts/41769b.dat`, with chamfer |
| Left wedge | `41770` | `parts/41770.dat` redirects to `41770a.dat` | `parts/41770a.dat`, without chamfer | `parts/41770b.dat`, with chamfer |

The selected roots, their shared `parts/s/41770as01.dat` subpart, `p/stug-1x4.dat`, and every
recursively referenced primitive are checked in under `ldraw_source/`. The root and subpart files
declare official LDraw update **2026-05** and CC BY 4.0; they were retrieved from the official
LDraw library source endpoints, which are the source used by the current complete archive. The
hash table above pins the selected roots and generated assets. The `b` files are documented but
not imported because they are a distinct chamfered visual variant, not the compatibility target.

The normal importer maps the LDraw long axis `z` to the application's local `x` axis. It generates
one asset per catalogue identity (`41769.json`, `41770.json`) from its explicit `a` variant; no
hand-authored wedge mesh is used.

### Mirror, fit, and mechanical research

`41769` and `41770` are a mirrored pair, not two rotations of one catalogue identity. A 90-degree
rotation is available to each future placement, and 180 degrees preserves the same handedness; no
rotation produces the opposite handedness. A future candidate must therefore retain both the
catalogue ID and its rotation instead of collapsing this pair into one part.

The next opt-in fitting experiment should model each part as a one-plate-high 4 by 2 bounding
rectangle plus an orientation-aware, handed polygon or fractional-coverage footprint. An integer
set of occupied stud cells alone is **not sufficient**: the authoritative visual outline uses a
diagonal that cuts through boundary cells, so treating it as all eight cells loses the wedge
advantage and choosing a smaller cell subset changes the shape. This is research only; no fit
geometry, candidate generation, CP-SAT constraint, buildability, insertion, or instructions use
these parts today.

Mechanical facts are intentionally separated from visual facts:

- **KNOWN:** each LDraw root places the `stug-1x4` primitive (a row of four `stud.dat` references)
  and the shared body source includes one `stud4.dat` reference. The shared source also explicitly
  models an end stud tube/lip and a centre stud tube/lip. Its plate body spans the one-plate
  envelope and its rendered geometry shows ordinary top studs and underside detail.
- **UNRESOLVED:** those visual primitives are not an authoritative mechanical-connectivity
  contract. Exact production-mould underside contact areas, legal clutch/connectivity states,
  strength/stability, insertion feasibility, and whether every apparent recess is a usable
  connector remain unverified. Ordinary vertical attachment is visually plausible but is not
  activated or claimed by `stud-connectivity-v1`.

Both parts are source foundation only: `fitterEnabled` remains false, so production conversion
output and fitter inventory are unchanged.

## Part 15068 source foundation

`15068` is the official unprinted LDraw part
[Slope Brick Curved 2 x 2 x 0.667](https://library.ldraw.org/library/official/parts/15068.dat),
recorded as `parts/15068.dat` and imported with its complete required hierarchy in
`ldraw_source/`. The LDraw source declares CC BY 4.0 and an Official 2014-01 part update; its
subpart declares the Official 2022-04 update. The hierarchy was retrieved from the official
complete archive on 2026-10-16 and the imported root source SHA-256 is recorded above.

Known visual/source facts: the authoritative footprint is 2 by 2 studs; BrickLink records a
2 by 2 by 0.67-stud envelope, represented in this project as a two-plate height. The LDraw
subpart references `stud3` at LDraw `(0, -12, 10)` and `stud3a` at `(0, -4, -10)`; these are
visual primitive placements at distinct longitudinal positions. Their mechanical roles are not
specified by LDraw. Therefore, exact underside connection positions, mechanically valid top-stud
positions, and all connectivity semantics remain unresolved for `stud-connectivity-v1`.

For the next fitter milestone, the appropriate candidate research representation is an
orientation-aware, two-column directional height profile across the 2 by 2 footprint, with
provisional occupied heights of one then two plate cells repeated across the width. This is a
surface-fitting approximation inferred from the visual curve and the two-plate envelope, not
manufacturing CAD or a connector claim; it requires its own deterministic fit-geometry tests.

Part `15068` is source-foundation only. It is present in the catalogue and has a generated visual
asset, but is deliberately not fitter-enabled and is not used by `surface-grid-v4`, buildability,
instructions, or insertion analysis.

## V8.4 slope and curved-cap visual assets

Milestone 2 reuses these exact assets and sources for disabled central records
11477 and 3040b. No geometry or primitive was regenerated or edited. Their selected
frames remain `z` long axis, with LDraw origins at local `(1, .5, 0)` and
`(1.5, .5, 3)` respectively. The 15068 historical visual/export convention and
its distinct V8 body profile are preserved. These source frames do not qualify
new connectors. See the [consolidation report](../docs/testing/expanded-lego-catalogue-milestone-2.md)
for the complete metadata audit and deferred production rendering changes.

The new assets were imported from the official LDraw library. The source files
carry CC BY 4.0 notices. 11477 credits Owen Burgoyne, and 3040b credits James
Jessiman. The subparts credit Owen Burgoyne and Orion Pobursky respectively.
The checked-in dependency files preserve their original attribution.

| Part | Root source SHA-256 | Generated JSON SHA-256 |
| --- | --- | --- |
| [11477](https://library.ldraw.org/library/official/parts/11477.dat) | `fed74af9f56bcb149a7f67af4b427c261b41d24d15ed7a3466e24170377a0ba6` | `ac7288e99a05fc3aba1cf24fecfcd3ab0d2e00b788b771a239d8b5506cd03a4d` |
| [3040b](https://library.ldraw.org/library/official/parts/3040b.dat) | `47a73c42c206e34c11f6d54a48ee186e53a5a941d56923b5221bd244f7926fed` | `09f1a32765626d13364a133dbd3013d8df7dca4776b431c3cb67f2a7fe360eee` |

Regenerate from the repository root with the locked backend Python environment.

```cmd
backend\.venv\Scripts\python.exe scripts\import_ldraw_geometry.py part_geometry\ldraw_source backend\app\conversion\part_geometry_assets --part-ids 11477 3040b
```

V8.4 reuses the existing 15068 asset and admits its independently documented
low-row receiver pair. All three V8.4 contracts are scoped to upright grid
placement. See the [V8.4 evaluation](../docs/testing/geometry-first-v84-results.md)
for receiver provenance, supported orientations and colour evidence.

## Milestone 3A specialised visual geometry

Four additional visual assets bring the inventory to **24**. The exact unprinted
sources are `parts/54200.dat`, `parts/3039.dat`, `parts/3298.dat` and `parts/50950.dat`.
All are direct official roots, without a moved-to redirect in the acquired archive.
The complete official archive was retrieved on 2026-12-01 from
https://library.ldraw.org/library/updates/complete.zip with SHA-256
`5aa29ab0e89f8956922eb3ccee8bdc98b99c1b51f2766ca3419315b9ad210241`.
This is a new pinned retrieval; earlier pinned archive bytes were not available in
this workspace. LDConfig declares 2026-11-09; per-file official updates are retained.
The full archive and raw catalogue pages remain local ignored inspection artifacts.
Only the 14 missing source files were added to the portable source tree.

All prior source and asset bytes are preserved. Existing shared files differ from
the archive in newline conventions; `p/stug-1x2.dat` also lacks the archive's Author
and HISTORY comments. Every non-comment record is identical. Its historical bytes
were retained, and the archive's Steffen attribution is preserved in the provenance
snapshot. Imports from the unmodified archive closure and merged local closure
produce the same new asset bytes. No incompatible primitive version was required.

The source files retain CC BY 4.0 notices and original author statements. Root
credits are Orion Pobursky (54200, 50950) and James Jessiman (3039, 3298); body
subparts credit Orion Pobursky, Willy Tschager, Mark Kennedy and Rene Rechthaler
respectively. Each dependency's own attribution, official update, exact URL, archive
hash and retained-byte hash is recorded in
[milestone-3a-provenance.json](milestone-3a-provenance.json).

Regenerate entirely offline from the repository root:

```powershell
uv run --offline --no-sync --project backend python scripts/import_ldraw_geometry.py part_geometry/ldraw_source backend/app/conversion/part_geometry_assets --part-ids 54200 3039 3298 50950
```

All four use explicit source Z -> local X, source X -> local Y, source -Y ->
local up Z, with 20 LDU/stud and 8 LDU/plate. Their anchors are in the existing
`part_coordinates.py` registry. These anchors agree with the importer's visual
minimum rebasing for this batch; this does not alter historical frame conventions.
The roofs rise toward +local X, including the square-footprint parts. The cheese
slope retains its authored 1.95-plate visual height within a nominal two-plate
envelope. The 3039/3298 bounds include half-plate studs; 50950 is studless with a
stepped underside. None of this qualifies a receiver, solid collision body, fitting
profile or mechanical connection. No frontend authored-asset registration was added.

See the [Milestone 3A report](../docs/testing/expanded-lego-catalogue-milestone-3a.md)
for per-part source/asset hashes, dimensions, aliases, orientation landmarks and
inspection paths. Local sheets show actual imported triangles from front, end,
top, underside and all four isometric quarter turns, with world coordinate axes.
