# M12C.3 - intermediate mirrored wedge qualification

**Both 43722 and 43723 pass scoped nominal mechanical and downstream qualification.** The missing receiver evidence is resolved by the older Shadow Library subpart name, corroborated against the exact authored non-chamfer sources. The contingency tiles 3068b and 3069b were reviewed locally for evidence availability but were not registered or qualified. This milestone therefore increases the explicit experimental assembly catalogue from 39 to 41 identities.

## Baseline and scope

The branch is `feature/expanded-lego-catalog`, HEAD `36eb79bdfe194e35b3798b6badcdfe1988dcd4fb`; local upstream ahead/behind was 0/0. A fresh GitHub branch lookup returned the same remote SHA. At entry the 40 intended M12C.2 files and the M12C.1 report were uncommitted, along with the unrelated untracked file ending U+F022. Their entry hashes are recorded in `artifacts/catalog-expansion/milestone-12c/m12c3/entry-working-tree.json`. M12C.1 and M12C.2 reports, source assets, evidence and fixtures were preserved. The architecture plan is appended, and shared qualification infrastructure now supports the two additional identities while keeping earlier defaults.

| Capability | M12C.2 | M12C.3 |
| --- | ---: | ---: |
| Central catalogue | 44 | 46 |
| Authored geometry | 44 | 46 |
| Broader nominal mechanical review | 40 | 42 |
| Explicit offline experimental assembly | 39 | 41 |
| Production fitter | 15 | 15 |
| Historical / opt-in conventional packing | 14 / 22 | 14 / 22 |
| Historical specialised candidate list | 10 | 10 |
| Joint reconstruction stock | 20 | 20 |

The original candidate order, joint membership, conventional order and production defaults remain in force. The new parts are `visual_only` in the central catalogue, fitter disabled, with an explicit offline nominal body and interface contract. The historical specialised-to-specialised restriction, protection predicates and connector/collision tolerances remain intact. Neither 50950 nor the disabled raised receivers of 93273 gain admission. This slice performs no automated reconstruction or real-model comparison.

## Bounded source and receiver investigation

Both pinned archives were verified again, with the same hashes as M12B.4 and M12C.2.

| Local archive under `artifacts/catalog-expansion/` | SHA-256 |
| --- | --- |
| `milestone-3a/complete.zip` | `5aa29ab0e89f8956922eb3ccee8bdc98b99c1b51f2766ca3419315b9ad210241` |
| `source-library-cache/ldcad-shadow-9b1131f.zip` | `eb62298a8f6aaff1d2ca143807d588f3477b3e83f886c8581afe960995be663a` |

M12C.1's search for exact nonprimitive closure names was accurate but missed a renamed historical subpart. The bounded review found `parts/s/43722s01.dat` in the pinned Shadow Library, by Roland Melkert, 2014-02-10, CC BY-SA 4.0. The pinned LDraw archive still contains the old 2025-04 LDraw subpart at that name. The newer `s/43722as01.dat` records its renaming in 2026-05. Comparing all type 1–5 geometry and BFC records of the two DATs, converting numeric tokens to exact decimal values, gives **65 of 65 records equal in order**, including identical primitives, transforms and BFC statements. The differences in raw bytes include headers and decimal spelling. The exact authored closure of 43722a references the renamed subpart by identity, while 43723a references that same subpart using an explicit X reflection. That establishes the applicability of the independent subpart snap evidence to both exact source variants, after the authored underside and connector positions were checked separately. No independent connector claim was inferred from mesh reflection alone.

The independent Shadow record specifies two female R6 depth-4 LDU snap descriptions at source y=8: a centred 1 x 3 grid with x=10, z=-20/0/20 and one receiver at x=-10,z=20. For the left source the explicit X reflection gives x=-10 for the three-position grid and x=10,z=20 for the fourth. The old Shadow library did not have direct records under either new root name or the renamed subpart. The independent standard primitive `p/stud.dat` specifies male studC R6 depth-4; each exact source uses the 1 x 3 stud group along its straight edge. The fourth base receiver at the wide end has no upper stud. Half and complete understud cylinder fragments at x=0 and z=-10/+10 describe internal mould features; their centres do not create additional receivers.

The exact authored non-chamfer geometries resolve each 31-file closure without missing references. The old unsuffixed roots redirect to the `a` variants; `b` variants separately model a chamfer and were excluded. Authored sources specify BrickLink 43722 and 43723, respectively. Source headers and every retained/archive dependency hash, source frame, Shadow hashes and authored asset hashes are recorded in [the checked-in provenance](../../part_geometry/milestone-12c3-provenance.json). The archive-source and retained-source generated assets are byte-identical. Nine new DAT files were retained; shared primitives were never overwritten. The local evidence directory holds the old and current subparts, root redirects, chamfered root headers, Shadow records, closure inventory, source-plane review and colour search evidence. No external source-library download was needed.

Independent authored geometry checks found exact Y planes -4, 0, 4, 8 LDU, with 134 underside triangles extending vertically from y=4 to 8 in each mesh. Their normal Y components are zero. The source-wall distance was 6 LDU at y=4.001, 5, 6 and 7.999 for each of the four reviewed receivers. The measured cavity window is therefore consistent with the four-LDU ordinary stud depth and the independent R6 shadow description. This is nominal digital clearance corroboration; clutch force, actual manufacturing tolerance, long-term stability and physical insertion feasibility remain untested. The evidence is in `source-geometry-review.json`, `source-geometry-recheck.json` and `qualification-final/receiver-clearance.json`.

## Per-identity gates

| Gate | 43722 (right) | 43723 (left) |
| --- | --- | --- |
| Canonical / LDraw / BrickLink | 43722 / 43722a / 43722 | 43723 / 43723a / 43723 |
| Authored geometry | Non-chamfer source, identity shared-subpart transform | Non-chamfer source, X-reflected shared-subpart transform |
| Manufactured colour | Black `ldraw:0`, BrickLink 11, element 4180508 | Black `ldraw:0`, BrickLink 11, element 4180536 |
| Colour evidence | [Set appearances](https://www.bricklink.com/catalogItemIn.asp?P=43722&colorID=11&in=A), [colour code](https://www.bricklink.com/catalogColors.asp?itemNo=43722&itemType=P) | [Set appearances](https://www.bricklink.com/catalogItemIn.asp?P=43723&catID=733&colorID=11&in=S&ov=Y), [colour code](https://www.bricklink.com/catalogColors.asp?itemNo=43723&itemType=P) |
| Nominal body | 3 x 2 studs, 1 plate; polygon (0,1), (3,0), (3,2), (0,2) | 3 x 2 studs, 1 plate; polygon (0,0), (3,0), (3,2), (0,1) |
| Source frame | X-local follows LDraw Z, Y-local follows LDraw X. Origin (1.5,1,1). | Same frame, separate exact source identity. |
| Reviewed base receiver centres (local x,y; z=0) | (0.5,1.5), (1.5,1.5), (2.5,1.5), (2.5,0.5) | (0.5,0.5), (1.5,0.5), (2.5,0.5), (2.5,1.5) |
| Reviewed upper studs (local x,y; z=1) | (0.5,1.5), (1.5,1.5), (2.5,1.5) | (0.5,0.5), (1.5,0.5), (2.5,0.5) |
| Independent explicit assembly | Four rotations, each 8 placements, 7 support edges | Four rotations, each 8 placements, 7 support edges |
| Canonical downstream | Passed all four orientations | Passed all four orientations |
| Outstanding restrictions | Conventional upright counterpart only; no specialised-pair support, no fictitious receiver or fourth stud; automated/fitter admission disabled | Same restrictions, preserving separate handed identity |

Colour sources were consulted via indexed independent catalogue set/element records on 2026-12-23, saved under `colour-search.json` and hashed in the provenance. Black design-family evidence is adequate for the scoped offline colour permission. The exact manufactured non-chamfer mould in black was not physically inspected. Exact mould sourcing and production purchase eligibility remain outside the claim.

## Geometry, handedness and mechanical tests

The authored source body has exact bounds 60 x 40 x 8 LDU, with a single slope in plan and three ordinary studs above. In local stud units the right cut is `y >= 1 - x/3` and the left is `y <= 1 + x/3`. Both use the existing `HorizontalPolygonBody` convex-prism representation, filling unverified mould cavities conservatively while keeping the partial footprint. Body/male-stud volumes stay separate. Authored vertex envelopes and source-backed stud centres fit the reviewed bodies; the raw source vertex sets agree under X reflection. The two actual manufactured pose identities are inequivalent under ordinary upright rotations. The test checks their mirrored coverage and all four rotations against the opposite identity, verifies the explicit connector centres/planes in world coordinates and rejects a counterfeit catalogue record with the wrong LDraw mapping.

The initial preflight exposed a floating-point SAT difference at exactly touching diagonal cell boundaries (312 right versus 320 left). The new wedge-specific integer quarter-cell test uses strict positive area intersection with the exact half-plane: `x + 1 + 3*(y + 1) > 12` for the right hand, then reflects Y cell indices across the two-stud width for the left. Both now reserve **312 positive-volume microcells** out of 384 bounding-box cells. This is an exact source-footprint classification, independent of floating-point SAT for microcells. The existing continuous SAT and tolerance constants were retained unchanged. The first audit output is retained in `qualification/`; final evidence is in the exclusive `qualification-final/` directory. No historical microcell mechanics changed.

Every grounded fixture exercises four separate conventional 3024 supports on the reviewed base receiver positions and three upper 3024 caps on the actual studs. Each has one grounded component and exactly seven edges. All eight independent complete assembly audits passed. Negative cases reject: wrong-handed support, unmatched penetration under a cut-away position, duplicate body overlap, invalid colour, floating parts, invalid quarter turn, fractional anchor, bounds, unsupported specialised contact, imaginary upper support above the fourth receiver, protected body and stud microcells, denied material and historical cavity body and stud violations. Precise cut-corner and diagonal-rim collision probes check clearance/interference; a completely empty corner cell can be protected while the positive fixture remains valid. The first negative preflight included a cap collision whose earlier specialised stud clearance check fired instead. The redundant overlapping-cap case was removed in favour of the already demonstrated exact duplicate-body and specialised-clearance cases; no predicate was changed. The final 13-case focused mechanics suite passed, including all eight positive fixtures and dedicated source/handedness tests.

## Downstream reconciliation

The eight final canonical artifacts (64 placements), independent audit records, source poses, LDraw exports, authored GLB exports and readbacks are retained in `qualification-final/downstream/`. Each identity has four turns, 32 total placements (four wings and 28 conventional plates). All 64 LDraw records and GLB nodes reconcile to ordered source identity, colour and world pose. Maximum LDraw error was `1.4210854715202004e-14 LDU` (limit 1e-8), maximum GLB vertex error `9.258985557425436e-10 m` and GLB-to-LDraw error `9.258985522730967e-10 m` (limit 3e-8). Frontend tests exercise actual authored asset geometry, exact indices and every transformed subject vertex, GLB loading, inventory and layer pose/count reconciliation. Offline source JSON and CSV reconcile 64 eligible pieces and zero production purchase-ready pieces. Actual interactive browser WebGL and console observations were not performed.

The M12C.2 audit generator is reused with independent fixture selection; its default remains the original four parts and four turns. The frontend fixture test can exercise either batch separately or both with fresh evidence paths. The four M12C.2 identities were retested on their original saved canonical fixtures copied to a new output directory. No old evidence was overwritten.

## Integrity and verification

The 44 pre-M12C.3 authored assets and 206 historical DATs (250 total unique hashes) matched the M12B.4 and M12C.2 manifests. All 44 source closures were independently resolved and compared. All 343 entries of the M12C.2 evidence manifest matched, as did the older retained M11A/M11B/M11C/M12A/M12B inventories (168/154/34/196/17 entries). All 16 saved M12C.2 assemblies and 100 placements were reconstructed and independently re-audited against their recorded grounding, groups and edges. The two catalogue regenerations matched the runtime asset SHA-256 `5b345fb1d937abc8c66e383d7670754770172d7c7824dd7ae4ef070bc1ee39f5`.

The M11A execution freeze SHA remains `2f69788194ae5a819fcbb364b925435277d20198955c4e7ac7cd4af86eae025b`. 112 of 121 entries match and the same nine intentional implementation differences remain. Only the source frames, specialised qualification and canonical offline LDraw export change further in this slice. These are restricted new identities; the other historical divergence hashes remain the M12C.2 values. The exact frozen, M12C.2 and current hashes follow.

| File under `backend/app/conversion/` | Frozen SHA-256 | M12C.2 SHA-256 | M12C.3 SHA-256 | Compatibility reasoning |
| --- | --- | --- | --- | --- |
| `experimental_assembly.py` | `d8b31c5e64c31a606c0a4c44807d52c7a23fd26e753609e1d8da86b67673032c` | `8456773ceb56b433ee75f221245c04670d2e38d476d45f0af98ecbeba0a3523b` | `8456773ceb56b433ee75f221245c04670d2e38d476d45f0af98ecbeba0a3523b` | M12C.2 assembly path; same bytes. |
| `iterative_reconstruction.py` | `2df3e240bdf81dc4d0c71fead444b109dfec06000e1738e5ef123eeacc5295d3` | `110f4e72f60d24e63d93f065dc6aa84701c8ad1408eaf2d555e1e26135686a79` | `110f4e72f60d24e63d93f065dc6aa84701c8ad1408eaf2d555e1e26135686a79` | M12B selection; same bytes. |
| `mechanical_connectors.py` | `b5b9c9bea5546c53b32ad82797c9bea5aa3f0ca00838183e89c5b9b04339f519` | `f781848f0420886aa20fe962ec1f0eb25fcc3c790476234efb803c23045d02bf` | `f781848f0420886aa20fe962ec1f0eb25fcc3c790476234efb803c23045d02bf` | M12B curated metadata; same bytes. |
| `mixed_stock_qualification.py` | `59915355d6cdd66ff0ee56a5b28e76840c2bc1176b1bcb03d7e09c1c8f9151a3` | `38debf256a7a87261b161293cd53ef3f2e8af7cb4494b6c5dead9cc6e2f9413a` | `38debf256a7a87261b161293cd53ef3f2e8af7cb4494b6c5dead9cc6e2f9413a` | M12C.2 special-pair rejection; same bytes. |
| `packing_v8.py` | `df4fb6cae695d1ecc1429c206234cf268035ba234a3ca229535d05bf64353612` | `78304a010d8cd6c1319cae5881077364f5739ff7ddcf745e7528388ccff9c5bf` | `78304a010d8cd6c1319cae5881077364f5739ff7ddcf745e7528388ccff9c5bf` | M12A opt-in protected packing; same bytes. |
| `part_coordinates.py` | `8e5ae783c5331e96dd3399f301c784ab706d749e792b950113125de7e25a7c3a` | `76d6a22c3855cab5580d712ac11f307206e367b41b02f820c3fdc5c810986b44` | `b6f8d134b78e23951b1104bc4ee1d69d5d7108ced48bab081336a208914d645e` | Two added source frames; existing mappings identical. |
| `specialised_qualification.py` | `ab3cc8d4862e63270e5cb8d6411c0c5b0f84a19f55db0af6039cc21477e312ff` | `c2e8daa32f685240b964ce4e7c55c35b4928cae1f1e314ae718c7b296f182e77` | `1a947c91e07ef42d71607e22044675804a0f7a52b2c52e48c3374c583039901c` | Two additional assembly-only contracts and exact partial coverage; historical predicates unchanged. |
| `specialised_reconstruction.py` | `db6c81c4eaf55e78c98a66690138e72abcf17df41d7d4af0f44fb2e644adc85a` | `92177984035319012629375e78411e9f1d03ac2de861e8aa247c5f012d8d27c4` | `92177984035319012629375e78411e9f1d03ac2de861e8aa247c5f012d8d27c4` | M12B candidate tuple, unchanged. |
| `v8_outputs.py` | `c8e486e08e449ec39c570a5dba3b6cad1b94af30da2fc5f6a18020aec54369c3` | `5429efbacadc8d429d8dd370f6cdf0f0d2cfeafaa3f24dcaf7b6672e9e88c057` | `0fe779948c6ca13a704187ffda1e6ef49231d7e2f65c520eed2d0a020f9581c8` | Two added offline canonical export identities; existing records unchanged. |

Focused backend regression **458 passed, zero skips or failures** in 139.32 seconds, including prior mechanical/geometry/coordinate/stock/export checks. Ruff initially reported one unsorted test import; fixed and rerun, all checks passed. Ruff format (438 files) and strict mypy (173 app files) passed. Focused frontend tests **75 passed, zero skips or failures**, four suites, 15.90 seconds and exit code zero. Frontend lint and TypeScript/Vite build passed with the existing runtime-config and large-chunk notices. The existing Three.js CommonJS deprecation also appeared. `git diff --check` passed. No full regression suite or Docker builds were run, and no staging, commits, pushes, merges or deployments were performed.

## Reproduction commands

From the repository root with the existing locked backend environment. Use a fresh output directory; the original evidence is exclusive and must be retained. The read-only archive verification script in the evidence directory independently rechecks the old/new geometry records and pinned archives.

```powershell
$run = 'artifacts/catalog-expansion/milestone-12c/m12c3-repeat'
New-Item -ItemType Directory -Path $run
backend/.venv/Scripts/python.exe scripts/import_ldraw_geometry.py part_geometry/ldraw_source "$run/assets" --part-ids 43722 43723
backend/.venv/Scripts/python.exe scripts/build_lego_catalogue.py --output "$run/catalogue-1.json"
backend/.venv/Scripts/python.exe scripts/build_lego_catalogue.py --output "$run/catalogue-2.json"
Get-FileHash "$run/catalogue-1.json", "$run/catalogue-2.json", backend/app/conversion/generated_part_catalogue.json
Set-Location backend
$env:PYTHONPATH=(Get-Location).Path
.venv/Scripts/python.exe ../artifacts/catalog-expansion/milestone-12c/m12c3/verify-source.py "../$run/source-geometry.json"
.venv/Scripts/python.exe -m scripts.qualify_catalogue_12c3 "../$run/qualification"
.venv/Scripts/ruff.exe check .
.venv/Scripts/ruff.exe format --check .
.venv/Scripts/mypy.exe app
.venv/Scripts/python.exe -m pytest -q tests/test_catalogue_12c3_mechanics.py tests/test_catalogue_12c2_mechanics.py tests/test_part_catalogue.py tests/test_part_geometry.py tests/test_catalogue_specialised_geometry.py tests/test_catalogue_performance.py tests/test_iterative_reconstruction.py tests/test_historical_cavity_protection.py tests/test_catalogue_12b2_selection.py tests/test_catalogue_12b3_export.py tests/test_catalogue_12a1_sources.py tests/test_catalogue_12a1b1_mechanics.py tests/test_catalogue_12a1b2_packing.py tests/test_catalogue_3037_mechanics.py tests/test_catalogue_88930_mechanics.py tests/test_catalogue_93273_mechanics.py tests/test_wedge_9a3_geometry.py tests/test_part_coordinates.py tests/test_mixed_stock_qualification.py tests/test_canonical_ldraw_export.py tests/test_canonical_glb_export.py tests/test_offline_sourcing.py
Set-Location ../frontend
$env:M12C3_OUTPUT=(Resolve-Path "../$run/qualification/downstream").Path
# To repeat prior M12C.2 checks too, generate fresh fixtures with scripts.qualify_catalogue_12c2 and set M12C2_OUTPUT to that folder.
npm.cmd run test -- --run src/catalogue12c2.test.ts src/reviewedGeometryRegistry.test.ts src/legoRenderGeometry.test.ts src/legoDownstreamCompatibility.test.ts
npm.cmd run lint
npm.cmd run build
Set-Location ../backend
$env:PYTHONPATH=(Get-Location).Path
.venv/Scripts/python.exe -c "from pathlib import Path; from scripts.qualify_catalogue_12b3 import source_inventories; source_inventories(Path('../$run/qualification').resolve())"
Set-Location ..
git diff --check
```

## Exact changed-file inventories

The incremental inventory identifies new files and paths whose bytes changed relative to the M12C.3 entry state, including the shared M12C.2 fixture runner and frontend test. The cumulative inventory includes all intended M12C.1–M12C.3 paths relative to commit 36eb79b. The unrelated untracked file is excluded from both and its entry hash was checked unchanged. Ignored local evidence files are separate and never staged.

Incremental: 27 files.

```text
 M backend/app/conversion/generated_part_catalogue.json
 M backend/app/conversion/part_coordinates.py
 M backend/app/conversion/specialised_qualification.py
 M backend/app/conversion/v8_outputs.py
 M backend/tests/test_catalogue_specialised_geometry.py
 M backend/tests/test_part_catalogue.py
 M backend/tests/test_part_geometry.py
 M docs/architecture/expanded-lego-catalogue-plan.md
 M frontend/vite.config.ts
 M lego_catalogue/parts.json
?? backend/app/conversion/part_geometry_assets/43722.json
?? backend/app/conversion/part_geometry_assets/43723.json
?? backend/scripts/qualify_catalogue_12c2.py
?? backend/scripts/qualify_catalogue_12c3.py
?? backend/tests/test_catalogue_12c3_mechanics.py
?? docs/testing/expanded-lego-catalogue-milestone-12c3.md
?? frontend/src/catalogue12c2.test.ts
?? part_geometry/ldraw_source/p/3-4cylo.dat
?? part_geometry/ldraw_source/p/3-8cyli.dat
?? part_geometry/ldraw_source/p/3-8cylo.dat
?? part_geometry/ldraw_source/p/3-8edge.dat
?? part_geometry/ldraw_source/p/3-8ring3.dat
?? part_geometry/ldraw_source/p/7-16ring3.dat
?? part_geometry/ldraw_source/parts/43722a.dat
?? part_geometry/ldraw_source/parts/43723a.dat
?? part_geometry/ldraw_source/parts/s/43722as01.dat
?? part_geometry/milestone-12c3-provenance.json
```

Cumulative: 56 files.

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
?? backend/app/conversion/part_geometry_assets/43722.json
?? backend/app/conversion/part_geometry_assets/43723.json
?? backend/app/conversion/part_geometry_assets/6141.json
?? backend/scripts/qualify_catalogue_12c2.py
?? backend/scripts/qualify_catalogue_12c3.py
?? backend/tests/test_catalogue_12c2_mechanics.py
?? backend/tests/test_catalogue_12c3_mechanics.py
?? docs/testing/expanded-lego-catalogue-milestone-12c1.md
?? docs/testing/expanded-lego-catalogue-milestone-12c2.md
?? docs/testing/expanded-lego-catalogue-milestone-12c3.md
?? frontend/src/catalogue12c2.test.ts
?? part_geometry/ldraw_source/p/3-4cylo.dat
?? part_geometry/ldraw_source/p/3-8cyli.dat
?? part_geometry/ldraw_source/p/3-8cylo.dat
?? part_geometry/ldraw_source/p/3-8edge.dat
?? part_geometry/ldraw_source/p/3-8ring3.dat
?? part_geometry/ldraw_source/p/4-4ring4.dat
?? part_geometry/ldraw_source/p/48/1-12cylo.dat
?? part_geometry/ldraw_source/p/48/1-48chrd.dat
?? part_geometry/ldraw_source/p/48/1-48cyli.dat
?? part_geometry/ldraw_source/p/48/1-48cylo.dat
?? part_geometry/ldraw_source/p/48/1-48edge.dat
?? part_geometry/ldraw_source/p/7-16ring3.dat
?? part_geometry/ldraw_source/p/stud2a.dat
?? part_geometry/ldraw_source/p/stud4od.dat
?? part_geometry/ldraw_source/p/stug-2x1.dat
?? part_geometry/ldraw_source/p/stug-3x1.dat
?? part_geometry/ldraw_source/p/stug4-2x2.dat
?? part_geometry/ldraw_source/parts/30357.dat
?? part_geometry/ldraw_source/parts/3062b.dat
?? part_geometry/ldraw_source/parts/3070b.dat
?? part_geometry/ldraw_source/parts/43722a.dat
?? part_geometry/ldraw_source/parts/43723a.dat
?? part_geometry/ldraw_source/parts/6141.dat
?? part_geometry/ldraw_source/parts/s/3062bs01.dat
?? part_geometry/ldraw_source/parts/s/3070bs01.dat
?? part_geometry/ldraw_source/parts/s/43722as01.dat
?? part_geometry/ldraw_source/parts/s/7904s01.dat
?? part_geometry/milestone-12c2-provenance.json
?? part_geometry/milestone-12c3-provenance.json
```
