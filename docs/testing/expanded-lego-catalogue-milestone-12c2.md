# M12C.2 - mechanical and downstream qualification of four diversified identities

The M12C.2 scope is explicit offline nominal assembly and downstream compatibility. Four identities pass the scoped admission gates. The catalogue contains **44 registered identities and 44 authored assets, with 40 nominally reviewed identities and 39 explicit experimental assembly identities**. The 15 production fitter, 14 historical rectangular packing, 22 expanded rectangular packing, ten specialised reconstruction candidates and 20 joint reconstruction identities retain their recorded memberships and ordering. The four new identities have `fitterEnabled: false` and remain outside automated selection. Production purchase-ready sourcing retains its existing gate.

## Baseline and provenance

The branch is `feature/expanded-lego-catalog`, HEAD `36eb79bdfe194e35b3798b6badcdfe1988dcd4fb`. Local upstream ahead/behind was 0/0 and a fresh read-only GitHub branch lookup confirmed the same remote SHA. Entry tracked change was the M12C.1 architecture-plan update; the M12C.1 report and the unrelated untracked filename ending U+F022 were also present. Both are preserved. No staging, commits, publication, deployment, full regression suite, Docker build or comparative reconstruction treatment was performed.

The read-only pinned archives matched the M12B.4 SHA-256 values:

| Archive under `artifacts/catalog-expansion/` | SHA-256 |
| --- | --- |
| `milestone-3a/complete.zip` | `5aa29ab0e89f8956922eb3ccee8bdc98b99c1b51f2766ca3419315b9ad210241` |
| `source-library-cache/ldcad-shadow-9b1131f.zip` | `eb62298a8f6aaff1d2ca143807d588f3477b3e83f886c8581afe960995be663a` |

The [source manifest](../../part_geometry/milestone-12c2-provenance.json) records exact source and retained hashes, authorship, licence, LDraw revisions, independent Shadow records, connector primitive evidence, frame, and asset hashes. The local evidence directory `artifacts/catalog-expansion/milestone-12c/m12c2/` contains the pinned closure copy, extracted Shadow entries (CC BY-SA 4.0), source manifest and colour search evidence with hashes. The LDraw files preserve their upstream CC BY 4.0 headers. The four closures resolve from the checked-in source directory with 4, 9, 10 and 27 files respectively. Eighteen new DAT files were retained. Existing shared primitive differences are recorded individually in the manifest. Independent regeneration using the archive bytes and the retained bytes produced identical meshes for all four identities. The two independent catalogue generations matched the runtime SHA-256 `614994e0d4ac8a85f2d046286be6116030f414b0c6305f539fcf1b27324071d3`.

Colour evidence is scoped to black `ldraw:0`, BrickLink 11, under the explicit mappings below. On 2026-12-23 direct web opens of the requested BrickLink pages were unavailable, so the evidence uses indexed catalogue and set-appearance excerpts plus independently indexed variant/element corroboration. The exact search responses are retained and hashed in the source manifest. The renderer represents the pinned LDraw mould; physical inspection of exact manufactured underside moulds in black was not performed. As in M12B, catalogue-family colour evidence supports offline sourcing; it does not establish exact mould availability or purchasing eligibility.

## Per-identity qualification

### 3070b - tile 1 x 1 with groove

| Gate | Result |
| --- | --- |
| Registration | `3070b` / LDraw `3070b` / BrickLink `3070`; 1 x 1 x 1 plates/studs, visual-only catalogue shape, fitter disabled. |
| Authored geometry | 4-file closure; S6 square underside cavity, groove and smooth roof retained. Source `3070b.dat` explicitly names BrickLink 3070. |
| Colour | Black design family; element 307026 corroborated by groove-specific retail inventory. [Family element](https://www.bricklink.com/v2/catalog/catalogitem.page?ccName=307026&id=9081&idColor=11) and [variant record](https://bricksandgo.com/en/tiles/4215-lego-3070b-tile-1x1-with-groove-black.html). |
| Source frame | LDraw X-long, source origin (0.5, 0.5, 1) in canonical units; 20 LDU/stud, 8 LDU/plate. All four poses read back. |
| Nominal mechanics | Lower 1 LDU layer is 18 x 18 LDU, remaining 7 LDU layer 20 x 20. Inverted `box5` in `s/3070bs01.dat` has half-width 6 LDU and depth 4 LDU. Direct and inherited Shadow S6 4 female at (0,8,0) corroborate base-plane receiver. One receiver at (0.5,0.5,0), zero studs. Conservative filled cavity permits only the matched conventional upright stud. |
| Explicit assembly | Four grounded two-piece fixtures pass, with one edge each. Upper conventional stacking, floating and unsupported specialised contact rejected. |
| Downstream | Four canonical poses, authored meshes, layer/inventory, offline sourcing, LDraw and GLB reconciled. |
| Restrictions | Terminal finishing piece; no upper interface, groove clearance outside the nominal body strata or physical clutch claim. |

### 6141 - plate 1 x 1 round

| Gate | Result |
| --- | --- |
| Registration | `6141` / LDraw `6141` / BrickLink `4073`; 1 x 1 x 1, fitter disabled. LDraw renamed 4073 in 2014 and names BrickLink 4073. |
| Authored geometry | 9-file closure, radius 10 LDU upper body and radius 8 LDU lower collar. |
| Colour | Black family and element 614126 independently corroborated in design-specific inventory. [Brick Owl](https://www.brickowl.com/catalog/lego-black-plate-1-x-1-round-6141-30057) and [Brickset set inventory](https://brickset.com/inventories/20214-1). |
| Source frame | X-long, (0.5,0.5,1), all four turns; upper stud plane z=1. |
| Nominal mechanics | `stud4` inverted at LDraw y=3 and scaled -1.25 in Y creates collar between y=3 and 8; female R6 depth 5 LDU at y=8 matches the authored lower cavity. Ordinary `stud.dat` at y=0 has R6 height 4 LDU; primitive Shadow studC corroborates the upper stud. Two circumscribed octagonal body strata separately bound collar and top flange (z=0..0.625 and 0.625..1 plates). One base receiver (0.5,0.5,0), one upper stud (0.5,0.5,1). Direct sliding snapped cylinders are not interpreted as extra contacts. |
| Explicit assembly | Four grounded three-piece fixtures each exercise both conventional interfaces. The lateral probe clears the inset collar and intersects the full-diameter outer stratum; specialised stacking rejected. |
| Downstream | All four turns and corresponding exports reconciled. |
| Restrictions | No sliding, nesting, collar or internal snap support. Nominal octagon conservatively overbounds the authored circular facets. |

### 3062b - brick 1 x 1 round with hollow stud

| Gate | Result |
| --- | --- |
| Registration | `3062b` / LDraw `3062b` / BrickLink `3062`; 1 x 1 x 3, fitter disabled; LDraw explicitly names BrickLink 3062. |
| Authored geometry | 10-file closure. Radius 10 LDU cylinder, radius 8 lower collar, hollow upper stud. |
| Colour | Black family set appearances and open-stud variant element 306226. [Known-colour appearances](https://www.bricklink.com/catalogItemIn.asp?P=3062&colorID=11&in=A) and [open-stud variant record](https://www.ibricktoys.com/LEGO-3062b-Brick-Round-1-x-1-Open-Stud-Black). |
| Source frame | X-long, (0.5,0.5,3); all four turns. |
| Nominal mechanics | `s/3062bs01.dat` shows radius 8 collar y=19..24, outer cylinder y=0..19, `stud2a` at y=0 and `stud4od` cavity. Shadow R6 depth 20 / R4 depth 8 at y=24 verifies the base opening for the ordinary 4 LDU stud; centred male R8 at y=21.5 describes the collar, not an extra male stud. The independent `p/stud2a.dat` Shadow studO specifies R6 4. One base receiver (0.5,0.5,0), one upper stud (0.5,0.5,3). Lower stratum 0..0.625 plates, full diameter 0.625..3. |
| Explicit assembly | Four grounded three-piece fixtures each exercise both conventional interfaces. Lateral probe checks collar clearance and cylinder intersection. |
| Downstream | All four turns and corresponding exports reconciled. |
| Restrictions | Hollow slot is conservatively filled for other collision/permission purposes. Only conventional matched vertical contact; no nesting, deep insertion, hollow-stud insertion, side or off-grid support. |

### 30357 - plate 3 x 3 with 2 x 2 corner round

| Gate | Result |
| --- | --- |
| Registration | `30357` / LDraw `30357` / BrickLink `30357`; 3 x 3 x 1, fitter disabled. |
| Authored geometry | 27-file closure; 2026-01 authored rewrite preserves the eight top stud positions and partial rounded plan. |
| Colour | Black design-family appearances in inventories including 76139-1 and 76161-1. [BrickLink set listings](https://www.bricklink.com/catalogItemIn.asp?P=30357&colorID=11&in=S&ov=Y). Exact underside variant remains uninspected. |
| Source frame | X-long, (0.5,0.5,1), displaced origin confirmed by source ranges -10..50 on both horizontal axes. All four turns. |
| Nominal mechanics | Source `stug-3x1` groups at x=0 and x=20, z=20, and `stug-2x1` at x=40,z=10. Shadow base grids 3 x 2 at (0,8,0) and 2 x 1 at (0,8,40) corroborate eight positions. Local centres (x+0.5,y+0.5) for x,y=0,1,2 except (2,2), at z=0 and 1. Rounded partial footprint uses a conservative circumscribed tangent polygon around the authored radius-2 arc, centred (1,1), with clipped straight sides. Authored vertex containment passed; conservative faceting reserves a small additional rim area. |
| Explicit assembly | Four 17-piece fixtures each exercise eight lower contacts and eight upper contacts; all are independently grounded in one component. Protected cell wholly outside cut corner is permitted; sole support via missing ninth position rejected for stud clearance. Rim/cut-corner collision probes and all rotations pass. |
| Downstream | All four turns, all 68 placements and corresponding exports reconciled. |
| Restrictions | No ninth stud or receiver, no barrel snap. Filled internal cavities and conservative outer arc are a nominal collision approximation; strength and insertion are unverified. |

## Mechanics and downstream evidence

The four new bodies use the existing upright prism SAT, clearance, permission, connectivity and independently rebuilt audit. The tile and two round bodies use separate source-height strata; 30357 uses partial plan geometry. Body coverage conservatively reserves cells with positive-volume intersection, including small corner fragments. The existing special-to-special rejection holds for all four. No ordinary runtime mechanical metadata is registered, and the explicit candidate stock and production fitter are unchanged. The positive fixture test compares receiver and stud centres and planes, all rotated occupancy, and cache identity/read-only bodies. Source mesh vertices fit the conservative nominal envelope or separate stud clearance boxes. Tests use the same underlying tolerances as former qualification.

| Identity | Fixtures (0, 90, 180, 270 degrees) | Placement count | Edges per fixture |
| --- | ---: | ---: | ---: |
| 3070b | 4 | 8 | 1 |
| 6141 | 4 | 12 | 2 |
| 3062b | 4 | 12 | 2 |
| 30357 | 4 | 68 | 16 |
| Total | 16 | 100 | |

All 16 full independent audits passed, including complete grounding in one component. Per-identity negatives cover floating, disconnected support, overlapping bodies, wrong colour, bounds, unsupported specialised contacts, invalid quarter turns, fractional anchors, denied material, explicit protected body/stud microcells and historical cavity-body permission. Specific negative cases cover a tile upper support, the round collar and unsupported specialised stacking over the round stud, and the missing rounded corner. The negative regression test initially used a protected body cell that also intersected the foundation stud and a mismatched historical baseline. Those fixtures were corrected to isolate the intended failure reasons; no validator or tolerance was relaxed. The final 25-case mechanical test suite passed with no skips or failures. The XML and output logs preserve the actual outcomes.

All 100 ordered placements from the 16 fixtures were reconciled via the exact LDraw type-1 records and authored GLB nodes and materials. Maximum LDraw error was `1.4210854715202004e-14 LDU` (limit 1e-8); maximum GLB vertex error was `3.777559279272147e-9 m` and maximum GLB-to-LDraw difference `3.77755928100687e-9 m` (limit 3e-8). The frontend tests load each canonical artifact and GLB, check every authored subject vertex after the quarter-turn transform, inventory quantities, layer indices and poses, and the purchase-ready gate. The sourcing exporter and JSON/CSV readback reconciled 100 offline eligible pieces, zero production purchase-ready pieces. All colours are black. The frontend tests are automated geometry and loader verification; interactive WebGL rendering and browser console checks were not performed.

## Preservation and verification

All 40 pre-existing asset hashes and 188 pre-existing DAT hashes matched the M12B.4 recorded historical integrity inventories. Each of the 40 transitive closures was resolved and compared against the prior hashes. The retained historical evidence groups had 168 M11A, 154 M11B, 34 M11C, 196 M12A and 17 M12B matching entries. No original source or historical freeze was rewritten. The M11A seal remains `2f69788194ae5a819fcbb364b925435277d20198955c4e7ac7cd4af86eae025b`, with 112 of 121 entries exactly matched and the same nine intentional mismatches as M12B.4. Five of those files changed in M12C.2 for explicit assembly, coordinates, nominal qualification and export; four retain their M12B.4 bytes.

The complete frozen, M12B and current hashes are below and saved in `integrity-and-qualification.json`. Unchanged historical solver scoring/order, connector tolerances and stock are enforced by focused regressions. The existing 50950 restriction and disabled raised 93273 receivers are intact.

| File under `backend/app/conversion/` | Frozen SHA-256 | M12B SHA-256 | M12C.2 SHA-256 | Compatibility reasoning |
| --- | --- | --- | --- | --- |
| `experimental_assembly.py` | `d8b31c5e64c31a606c0a4c44807d52c7a23fd26e753609e1d8da86b67673032c` | `b8b8a9b37310880891606356e236c3f7dd438934adff0e63a52505e3e8373c63` | `8456773ceb56b433ee75f221245c04670d2e38d476d45f0af98ecbeba0a3523b` | Explicit offline assembly IDs and nominal geometry/cache paths only. |
| `iterative_reconstruction.py` | `2df3e240bdf81dc4d0c71fead444b109dfec06000e1738e5ef123eeacc5295d3` | `110f4e72f60d24e63d93f065dc6aa84701c8ad1408eaf2d555e1e26135686a79` | `110f4e72f60d24e63d93f065dc6aa84701c8ad1408eaf2d555e1e26135686a79` | M12B explicit specialised selection; unchanged this slice. |
| `mechanical_connectors.py` | `b5b9c9bea5546c53b32ad82797c9bea5aa3f0ca00838183e89c5b9b04339f519` | `f781848f0420886aa20fe962ec1f0eb25fcc3c790476234efb803c23045d02bf` | `f781848f0420886aa20fe962ec1f0eb25fcc3c790476234efb803c23045d02bf` | M12B reviewed interfaces; unchanged this slice. |
| `mixed_stock_qualification.py` | `59915355d6cdd66ff0ee56a5b28e76840c2bc1176b1bcb03d7e09c1c8f9151a3` | `152e51b58c60ce15c0b186e8dd56555ebbdff4fd7ae24b763c57d0dab460f9b3` | `38debf256a7a87261b161293cd53ef3f2e8af7cb4494b6c5dead9cc6e2f9413a` | New specialised IDs participate in existing special-pair denial. |
| `packing_v8.py` | `df4fb6cae695d1ecc1429c206234cf268035ba234a3ca229535d05bf64353612` | `78304a010d8cd6c1319cae5881077364f5739ff7ddcf745e7528388ccff9c5bf` | `78304a010d8cd6c1319cae5881077364f5739ff7ddcf745e7528388ccff9c5bf` | M12A protection-aware opt-in packing; unchanged this slice. |
| `part_coordinates.py` | `8e5ae783c5331e96dd3399f301c784ab706d749e792b950113125de7e25a7c3a` | `207d743910813068b10c51b455bf77afc20796d7b7f85d3758eba1361e437548` | `76d6a22c3855cab5580d712ac11f307206e367b41b02f820c3fdc5c810986b44` | Four new source frames; all old frames unchanged. |
| `specialised_qualification.py` | `ab3cc8d4862e63270e5cb8d6411c0c5b0f84a19f55db0af6039cc21477e312ff` | `82132acd0503f0b75795f386515ad71af03479b73d96962a97ae6be8742a0dd3` | `c2e8daa32f685240b964ce4e7c55c35b4928cae1f1e314ae718c7b296f182e77` | New offline body, coverage and contact tables; old contracts unchanged. |
| `specialised_reconstruction.py` | `db6c81c4eaf55e78c98a66690138e72abcf17df41d7d4af0f44fb2e644adc85a` | `92177984035319012629375e78411e9f1d03ac2de861e8aa247c5f012d8d27c4` | `92177984035319012629375e78411e9f1d03ac2de861e8aa247c5f012d8d27c4` | M12B candidate membership; unchanged this slice. |
| `v8_outputs.py` | `c8e486e08e449ec39c570a5dba3b6cad1b94af30da2fc5f6a18020aec54369c3` | `65e945b755fddf103e649316697be4e4ae2678d0065c1f48c0114bcc7e737d8c` | `5429efbacadc8d429d8dd370f6cdf0f0d2cfeafaa3f24dcaf7b6672e9e88c057` | Four new offline canonical LDraw admission records; historical exports unchanged. |

## Reproduction and check results

Run from the repository root with the locked backend environment. Use an unused output directory when repeating evidence generation. The source manifest supports byte-for-byte verification; the existing source/import tools can regenerate the four retained meshes in a fresh folder.

```powershell
$run = 'artifacts/catalog-expansion/milestone-12c/m12c2-repeat'
New-Item -ItemType Directory -Path $run
backend/.venv/Scripts/python.exe scripts/import_ldraw_geometry.py part_geometry/ldraw_source "$run/assets" --part-ids 3070b 6141 3062b 30357
backend/.venv/Scripts/python.exe scripts/build_lego_catalogue.py --output "$run/catalogue-1.json"
backend/.venv/Scripts/python.exe scripts/build_lego_catalogue.py --output "$run/catalogue-2.json"
Get-FileHash "$run/catalogue-1.json", "$run/catalogue-2.json", backend/app/conversion/generated_part_catalogue.json
Set-Location backend
.venv/Scripts/python.exe -m scripts.qualify_catalogue_12c2 "../$run/downstream"
.venv/Scripts/ruff.exe check .
.venv/Scripts/ruff.exe format --check .
.venv/Scripts/mypy.exe app
.venv/Scripts/python.exe -m pytest -q tests/test_catalogue_12c2_mechanics.py tests/test_part_catalogue.py tests/test_part_geometry.py tests/test_catalogue_specialised_geometry.py tests/test_catalogue_performance.py tests/test_iterative_reconstruction.py tests/test_historical_cavity_protection.py tests/test_catalogue_12b2_selection.py tests/test_catalogue_12b3_export.py tests/test_catalogue_12a1_sources.py tests/test_catalogue_12a1b1_mechanics.py tests/test_catalogue_12a1b2_packing.py tests/test_catalogue_3037_mechanics.py tests/test_catalogue_88930_mechanics.py tests/test_catalogue_93273_mechanics.py tests/test_canonical_ldraw_export.py tests/test_canonical_glb_export.py tests/test_offline_sourcing.py
Set-Location ../frontend
$env:M12C2_OUTPUT=(Resolve-Path "../$run/downstream").Path
npm.cmd run test -- --run src/catalogue12c2.test.ts src/reviewedGeometryRegistry.test.ts src/legoRenderGeometry.test.ts src/legoDownstreamCompatibility.test.ts
npm.cmd run lint
npm.cmd run build
Set-Location ../backend
$env:PYTHONPATH=(Get-Location).Path
.venv/Scripts/python.exe -c "from pathlib import Path; from scripts.qualify_catalogue_12b3 import source_inventories; source_inventories(Path('../$run').resolve())"
Set-Location ..
git diff --check
```

Backend focused regression passed **353 tests, zero skips or failures** in 106.52 seconds. Ruff lint and format (436 Python files) and strict mypy (173 app files) passed. The final mechanics-only repeat independently passed 25 tests in 5.58 seconds.

The offline sourcing runner is reused from M12B.3 because fixture inventories share the same contract. The frontend evidence writer uses exclusive creation, as does the fixture generator and offline sourcing writer. The initial subprocess invocation of the sourcing runner failed to import `app` without `PYTHONPATH`; the documented command sets it for the subprocess and all 16 reconciliations passed. Frontend lint and TypeScript/Vite build passed, with the existing non-module runtime-config and large chunk warnings. The four frontend suites reported 67 passes, zero failures and zero skips; PowerShell surfaced the existing Three.js CommonJS deprecation on stderr as a nonzero pipeline exit, while Vitest reported all tests passed. A second run through CMD using fresh copies of the canonical fixtures confirmed 67 passes, zero skips or failures and exit code zero in 13.87 seconds. No browser execution was inferred from jsdom or GLTFLoader.

## Exact changed files

The M12C.1 report was already untracked at entry and is excluded from this M12C.2 inventory. The existing unrelated untracked file is also excluded. The architecture-plan modifications include the retained M12C.1 entry and the appended M12C.2 section.

40 intended files.

```text
 M backend/app/conversion/experimental_assembly.py
 M backend/app/conversion/generated_part_catalogue.json
 M backend/app/conversion/mixed_stock_qualification.py
 M backend/app/conversion/part_coordinates.py
 M backend/app/conversion/specialised_qualification.py
 M backend/app/conversion/v8_outputs.py
 M backend/tests/test_catalogue_performance.py
 M backend/tests/test_catalogue_specialised_geometry.py
 M backend/tests/test_part_catalogue.py
 M backend/tests/test_part_geometry.py
 M docs/architecture/expanded-lego-catalogue-plan.md
 M frontend/vite.config.ts
 M lego_catalogue/parts.json
?? backend/app/conversion/part_geometry_assets/30357.json
?? backend/app/conversion/part_geometry_assets/3062b.json
?? backend/app/conversion/part_geometry_assets/3070b.json
?? backend/app/conversion/part_geometry_assets/6141.json
?? backend/scripts/qualify_catalogue_12c2.py
?? backend/tests/test_catalogue_12c2_mechanics.py
?? docs/testing/expanded-lego-catalogue-milestone-12c2.md
?? frontend/src/catalogue12c2.test.ts
?? part_geometry/ldraw_source/p/4-4ring4.dat
?? part_geometry/ldraw_source/p/48/1-12cylo.dat
?? part_geometry/ldraw_source/p/48/1-48chrd.dat
?? part_geometry/ldraw_source/p/48/1-48cyli.dat
?? part_geometry/ldraw_source/p/48/1-48cylo.dat
?? part_geometry/ldraw_source/p/48/1-48edge.dat
?? part_geometry/ldraw_source/p/stud2a.dat
?? part_geometry/ldraw_source/p/stud4od.dat
?? part_geometry/ldraw_source/p/stug-2x1.dat
?? part_geometry/ldraw_source/p/stug-3x1.dat
?? part_geometry/ldraw_source/p/stug4-2x2.dat
?? part_geometry/ldraw_source/parts/30357.dat
?? part_geometry/ldraw_source/parts/3062b.dat
?? part_geometry/ldraw_source/parts/3070b.dat
?? part_geometry/ldraw_source/parts/6141.dat
?? part_geometry/ldraw_source/parts/s/3062bs01.dat
?? part_geometry/ldraw_source/parts/s/3070bs01.dat
?? part_geometry/ldraw_source/parts/s/7904s01.dat
?? part_geometry/milestone-12c2-provenance.json
```
