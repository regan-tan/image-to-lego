# M12C.4 - smooth surface and round finishing geometry qualification

**All three identities pass scoped offline nominal assembly and downstream qualification.** The new terminal finishing pieces are 3068b, 3069b and 14769. The 14769 conventional four-receiver grid is qualified; the independently described central and barrel snaps remain disabled. 98138 remains outside this slice.

## Baseline, scope and outcome

Branch `feature/expanded-lego-catalog`, HEAD `36eb79bdfe194e35b3798b6badcdfe1988dcd4fb`, local upstream ahead/behind 0/0. A fresh read-only remote branch lookup returned the same SHA. The entry working tree contained the 56 intended cumulative M12C.1–M12C.3 files and an unrelated untracked filename ending U+F022. The entry hash inventory is saved at `artifacts/catalog-expansion/milestone-12c/m12c4/entry-working-tree.json`. Previous reports and local evidence remain intact. Existing parts, source bytes, handed wedge body/occupancy rules and all historical assembly scopes were retained. The only additions to body, receiver and export contracts are the three finishing parts; the existing round decimal padding rule is reused specifically for 14769, including its positive-volume fringe.

| Capability | M12C.3 | M12C.4 |
| --- | ---: | ---: |
| Central catalogue | 46 | 49 |
| Authored assets | 46 | 49 |
| Broader nominal mechanical review | 42 | 45 |
| Explicit experimental assembly | 41 | 44 |
| Production fitter | 15 | 15 |
| Historical / expanded conventional packing | 14 / 22 | 14 / 22 |
| Historical specialised candidate list | 10 | 10 |
| Joint reconstruction stock | 20 | 20 |

Each new identity retains `visual_only` catalogue shape, fitter disabled, with a separate explicit offline nominal mechanical body and interface contract. Historical production/conventional/specialised/iterative/joint stocks and ordering are unchanged. The existing 50950 and 93273 receiver restrictions, specialised-to-specialised rejection, continuous SAT tolerances, material permission and historical cavity rules remain in force. No automated reconstruction admission, real-model comparisons, full regression suite, Docker build, staging, commit, push, merge or deployment was performed.

## Source and colour evidence

Both pinned local archives were verified against their existing hashes before importing.

| Archive under `artifacts/catalog-expansion/` | SHA-256 |
| --- | --- |
| `milestone-3a/complete.zip` | `5aa29ab0e89f8956922eb3ccee8bdc98b99c1b51f2766ca3419315b9ad210241` |
| `source-library-cache/ldcad-shadow-9b1131f.zip` | `eb62298a8f6aaff1d2ca143807d588f3477b3e83f886c8581afe960995be663a` |

The exact authored closures are 9 files (3068b), 4 (3069b) and 19 (14769). All references resolve in both the archive and retained trees. All inherited Shadow subpart names match the exact authored references, so a historical rename bridge is unnecessary. The LDraw roots for 3068b and 3069b explicitly name BrickLink 3068 and 3069. 14769's exact source describes a round tile with round underside stud, agreeing with the catalogue identity 14769 (2 x 2 round tile with bottom stud holder). The 14769 root includes `s/14769s01.dat`, which inherits four rotated copies of `s/15535s02.dat`. There are no ordinary upper studs in any of the three source meshes.

The [checked-in provenance](../../part_geometry/milestone-12c4-provenance.json) records every retained and archive dependency hash, author, revision and license, inherited Shadow record hash and authorship/revision/license, frame, visual offset and authored asset hash. Eleven new DATs were retained. Existing shared primitive differences are recorded as archive/retained hashes; no prior DAT was overwritten. Independent regeneration from the exact archive and retained source closures produced byte-identical assets. Both independent catalogue generations and the checked-in runtime file have SHA-256 `3b818227343831659c98568e868d418d86af7913f29b3e44298f816e860fb750`.

Black design-family permission (`ldraw:0`, BrickLink 11) for each identity is based on indexed catalogue Known Colors/set appearances and element or design corroboration consulted on 2026-12-23. The original and supplemental search responses are retained and hashed under `colour-search.json` and `colour-elements.json`. The exact manufactured mould in black has not been physically inspected. The evidence supports scoped offline colour and identity permission, with no claim of purchase-ready mould availability or current stock.

## Per-identity qualification

### 3068b - square tile 2 x 2 with groove

| Gate | Outcome |
| --- | --- |
| Registration | 3068b canonical / 3068b LDraw / 3068 BrickLink; 2 x 2 studs, 1 plate, fitter disabled. |
| Authored geometry | 9-file closure, 2024-06 root and 2024-03 authored subpart, flat 40 x 40 LDU top, 38 x 38 lower groove. |
| Colour | Black design family and element 306826. [Known-colour appearances](https://www.bricklink.com/catalogItemIn.asp?P=3068&colorID=11&in=A), [colour code](https://www.bricklink.com/v3/catalog/item/color_images.page?itemNo=3068&itemType=P). |
| Frame | LDraw X-long; canonical source origin (1,1,1), zero visual offset. |
| Independent receiver evidence | `s/3068bs01.dat`, identity transform, 2014 Shadow female R6 depth 4 at y=8 with centred 2 x 2 grid spacing 20 LDU in source X/Z. Separately described S16 barrel snap remains disabled. |
| Nominal mechanics | Two body strata with 1 LDU inset on all square edges near the bottom, then full upper body. Authored four-LDU-deep cavity extends from y=4 to 8 around the central underside tube. Four receivers at (0.5,0.5), (0.5,1.5), (1.5,0.5), (1.5,1.5) at local z=0. Zero upper studs; conventional upright receivers only. |
| Explicit assembly | Four grounded fixtures (0,90,180,270), each one tile and four individually matched conventional 3024 supports. Four reachability edges, one component. |
| Downstream | Four canonical pose, authored mesh, inventory, layer, LDraw, GLB and offline sourcing readbacks pass. |
| Restrictions | Terminal cap only; no ordinary upper, central or barrel contacts, no automated selection. |

### 3069b - rectangular tile 1 x 2 with groove

| Gate | Outcome |
| --- | --- |
| Registration | 3069b canonical / 3069b LDraw / 3069 BrickLink; 2 x 1 studs, 1 plate, fitter disabled. |
| Authored geometry | 4-file closure; 2010-02 root and subpart. Flat 40 x 20 LDU top and 38 x 18 lower groove. |
| Colour | Black design family and element 306926, catalogue explicitly lists 3069b as alternate ID. [Known-colour appearances](https://www.bricklink.com/catalogItemIn.asp?P=3069&colorID=11&in=A), [element record](https://www.bricklink.com/v2/catalog/catalogitem.page?ccName=306926&id=17084&idColor=11). |
| Frame | LDraw X-long; canonical source origin (1,0.5,1), zero visual offset. |
| Independent receiver evidence | `s/3069bs01.dat`, identity transform, 2014 Shadow female S6 depth 4 at y=8 with centred 2 x 1 grid spacing 20 LDU along source X. |
| Nominal mechanics | Groove inset 1 LDU all edges over bottom 1 LDU; full rectangular top thereafter. Authored inverted box cavity extends y=4 to 8, X ±16 and Z ±6. Two receivers at (0.5,0.5), (1.5,0.5) at local z=0. No upper studs. |
| Explicit assembly | Four grounded fixtures each one tile and two matched conventional base plates; two support edges, one component. 0/180 and 90/270 have equivalent physical occupancy while canonical pose transforms remain exact. |
| Downstream | Four audited turns pass source, authored mesh, counts, layers, LDraw, GLB and offline sourcing readbacks. |
| Restrictions | No upper, centre, barrel or side contact, no automated selection. |

### 14769 - round tile 2 x 2 with round underside stud

| Gate | Outcome |
| --- | --- |
| Registration | 14769 canonical / 14769 LDraw / 14769 BrickLink; 2 x 2 studs, 1 plate, fitter disabled. |
| Authored geometry | 19-file closure, 2014-02 root and subpart with inherited 2024-02 quarter-round subpart. The outer body has source radii 20/19 LDU with small authored decimal overshoot. Flat top, ordinary upper studs absent. |
| Colour | Black design-family set appearances and independent bottom-stud-holder identity listing. [Known-colour appearances](https://www.bricklink.com/catalogItemIn.asp?P=14769&colorID=11&in=A), [design-family record](https://www.brickowl.com/catalog/lego-black-tile-2-x-2-round-with-bottom-stud-holder-14769-113500). |
| Frame | X-long, source origin (1,1,1). Raw minima x,z = -20.00050491 LDU, so rebase offset (-0.0000252455,-0.0000252455,0) restores the correct authored source origin. Existing offsets unchanged. |
| Independent receiver evidence | `s/14769s01.dat`, identity transform, 2015 Shadow female R6 depth 4 at y=8 with centred 2 x 2 grid spacing 20 LDU. Separate R6 central snap and R16 barrel snap reviewed but disabled. The `p/stud4.dat` Shadow comment also cautions about multi-matching; it does not independently grant ordinary contacts at its tube centre. |
| Nominal mechanics | Conservative circumscribed octagonal body strata with lower nominal radius 19 LDU over bottom 1 LDU and upper nominal radius 20 LDU, using existing decimal radius pad. The round footprint excludes the empty corners. Four conventional receivers at (0.5,0.5), (0.5,1.5), (1.5,0.5), (1.5,1.5) on local z=0 only. Zero upper studs, centre and barrel eligibility absent. |
| Explicit assembly | Four grounded fixtures each one tile and four individually matched conventional 3024 plates. Four support edges, one component. |
| Downstream | All four canonical turns, source identities, colours, authored geometry, exact translations, count/layer and offline sourcing readback pass. |
| Restrictions | No upper, central, barrel, side-facing or specialised-to-specialised contact. Conservative interior cavity fill and faceted outer rim can reject near-edge arrangements. No automated selection. |

The source clearance script measures distances from the independently specified grid centres to authored underside sectional walls at y=4.001, 5, 6, 6.999, 7.001 and 7.999 LDU. The two rectangular tiles report nearest wall distance 6 LDU at every reviewed location. The round tile reports approximately 5.884768854 LDU, compared with the conventional 3024 faceted stud apothem of 5.884762108 LDU. This difference is consistent with the R6 source facets and independent Shadow receiver grid. The separate central cylindrical cavity in 3068b and 14769 also has a measurable interior, but no ordinary centre contact was granted. The distance comparison corroborates nominal connector evidence; a scalar nearest-wall measurement and an authored digital snap record do not establish physical tolerance, clutch or insertion feasibility. `qualification/receiver-clearance.json` preserves each measurement, including the unadmitted centre probes.

## Independent mechanical qualification and downstream results

The existing terminal 3070b contract provided the pattern for distinct lower grooved strata, zero top connectors and conventional upright engagement. The new rectangular groove bodies reuse the horizontal polygon prism. The round tile uses the existing conservative RoundBody with two source-derived outer radii. For 14769 every quarter-plate cell within the 1-plate height contains some part of the larger radius stratum, because the lower groove height is only 1 LDU (one eighth plate). Its positive-volume coverage therefore reserves the larger octagon, including cells intersecting the decimal fringe. 3068b reserves 256 microcells, 3069b 128 and 14769 304 including 64 fringe cells outside the nominal 2 x 2 footprint. Those fringe cells are checked for permissions and historical protection. The nominally empty corner remains unreserved and a protected corner fixture passes. An actual bounding-grid-edge placement with the fringe outside the allowed region is rejected by material permission. No historical round or wedge occupancy rule was changed.

| Identity | Turns | Total placements | Edges per fixture |
| --- | ---: | ---: | ---: |
| 3068b | 4 | 20 | 4 |
| 3069b | 4 | 12 | 2 |
| 14769 | 4 | 20 | 4 |
| Total | 12 | 52 | |

All 12 independent complete assembly audits pass. Source-closure and authored envelope tests check the exact mesh within conservative body strata, the absence of ordinary upper studs, and correct source-frame normalization. Quarter-turn tests check exact receiver centres and elevations, rotated coverage, read-only geometry cache identity and full grounded components. Negative cases cover floating and disconnected pieces, upper stacking, duplicate body overlap, unmatched stud penetration for unsupported specialised contacts, wrong colour and angles, fractional anchors, bounds, denied material, explicit protected body and stud microcells, historical cavity body filling and exception non-transfer. Groove and rim probes exercise actual body clearance versus collision; a hypothetical centre-aligned stud does not match any admitted receiver. The round tile tests additionally verify empty-corner clearance and explicit decimal-fringe rejection without changing tolerances. The final 22-case mechanics suite passed with zero skips or failures.

The 12 final fixture poses, actual independent audit records and canonical downstream outputs are available in `qualification/downstream/`. All 52 LDraw type-1 records and GLB instances reconcile the exact source identity, colour and pose. Maximum LDraw readback error `7.105427357601002e-15 LDU` (limit 1e-8); maximum GLB vertex error and GLB-to-LDraw difference both `4.072979504013419e-9 m` (limit 3e-8). The frontend checks every subject vertex in each canonical rotation/translation, authored mesh indices, GLB loading, inventory quantities, layer instructions, and purchase-ready exclusion. Offline sourcing JSON/CSV readback confirms 52 offline eligible pieces and zero production purchase-ready pieces. The frontend evidence is automated geometry/GLB loader verification; actual interactive WebGL/browser console observation was not performed.

## Integrity and regressions

All 46 previous authored assets and 215 previous retained DATs (261 unique hashes) matched the M12B.4/M12C.2/M12C.3 historical manifests. All 46 transitive source closures were independently resolved and compared. The 343 M12C.2 and 306 M12C.3 stored evidence hashes matched. The older retained M11A/M11B/M11C/M12A/M12B groups matched 168/154/34/196/17 entries respectively. All 24 saved M12C.2 and M12C.3 assemblies (164 placements) were reconstructed from their original saved poses and independently audited against their recorded grounding, groups and edges. The earlier 43722/43723 handedness and exact mirrored 312-cell contracts pass their regressions. Prior reports and the unrelated untracked filename were checked against the entry hash inventory.

The M11A execution freeze SHA-256 is `2f69788194ae5a819fcbb364b925435277d20198955c4e7ac7cd4af86eae025b`. Of its 121 entries 112 match and the same nine intentional mismatches as M12C.3 remain. Only the new source frames, scoped qualification and canonical export files change further in M12C.4. The three tile identities use the same offline assembly mechanism and no historical reconstruction candidate membership changes. The exact old and new freeze hashes are recorded in `integrity-and-qualification.json` and below.

| File under `backend/app/conversion/` | Frozen SHA-256 | M12C.3 SHA-256 | M12C.4 SHA-256 | Compatibility reasoning |
| --- | --- | --- | --- | --- |
| `experimental_assembly.py` | `d8b31c5e64c31a606c0a4c44807d52c7a23fd26e753609e1d8da86b67673032c` | `8456773ceb56b433ee75f221245c04670d2e38d476d45f0af98ecbeba0a3523b` | `8456773ceb56b433ee75f221245c04670d2e38d476d45f0af98ecbeba0a3523b` | M12C.2 assembly path unchanged. |
| `iterative_reconstruction.py` | `2df3e240bdf81dc4d0c71fead444b109dfec06000e1738e5ef123eeacc5295d3` | `110f4e72f60d24e63d93f065dc6aa84701c8ad1408eaf2d555e1e26135686a79` | `110f4e72f60d24e63d93f065dc6aa84701c8ad1408eaf2d555e1e26135686a79` | M12B selection unchanged. |
| `mechanical_connectors.py` | `b5b9c9bea5546c53b32ad82797c9bea5aa3f0ca00838183e89c5b9b04339f519` | `f781848f0420886aa20fe962ec1f0eb25fcc3c790476234efb803c23045d02bf` | `f781848f0420886aa20fe962ec1f0eb25fcc3c790476234efb803c23045d02bf` | M12B curated metadata unchanged. |
| `mixed_stock_qualification.py` | `59915355d6cdd66ff0ee56a5b28e76840c2bc1176b1bcb03d7e09c1c8f9151a3` | `38debf256a7a87261b161293cd53ef3f2e8af7cb4494b6c5dead9cc6e2f9413a` | `38debf256a7a87261b161293cd53ef3f2e8af7cb4494b6c5dead9cc6e2f9413a` | M12C.2 special-pair rejection unchanged. |
| `packing_v8.py` | `df4fb6cae695d1ecc1429c206234cf268035ba234a3ca229535d05bf64353612` | `78304a010d8cd6c1319cae5881077364f5739ff7ddcf745e7528388ccff9c5bf` | `78304a010d8cd6c1319cae5881077364f5739ff7ddcf745e7528388ccff9c5bf` | M12A opt-in protected packing unchanged. |
| `part_coordinates.py` | `8e5ae783c5331e96dd3399f301c784ab706d749e792b950113125de7e25a7c3a` | `b6f8d134b78e23951b1104bc4ee1d69d5d7108ced48bab081336a208914d645e` | `e3d6d117c278b120c760e1acfba48f9d3a8fdb8facffdeb5a93286e2b3bc0038` | Three additive source frames, previous mappings identical. |
| `specialised_qualification.py` | `ab3cc8d4862e63270e5cb8d6411c0c5b0f84a19f55db0af6039cc21477e312ff` | `1a947c91e07ef42d71607e22044675804a0f7a52b2c52e48c3374c583039901c` | `96d5fed35545faf984b9b0a53f6a58d4051e6cda23942c504c9269eb4b72b976` | Three terminal body, receiver and coverage additions; historical contracts retained. |
| `specialised_reconstruction.py` | `db6c81c4eaf55e78c98a66690138e72abcf17df41d7d4af0f44fb2e644adc85a` | `92177984035319012629375e78411e9f1d03ac2de861e8aa247c5f012d8d27c4` | `92177984035319012629375e78411e9f1d03ac2de861e8aa247c5f012d8d27c4` | Historical candidate tuple unchanged. |
| `v8_outputs.py` | `c8e486e08e449ec39c570a5dba3b6cad1b94af30da2fc5f6a18020aec54369c3` | `0fe779948c6ca13a704187ffda1e6ef49231d7e2f65c520eed2d0a020f9581c8` | `a9c6659c90e1a5d0f3c4c5c3f9ec72660842ce87331f950c99a47afe0941be35` | Three additive offline canonical identities. |

Focused backend regression **483 passed, zero failures or skips** in 136.25 seconds. The final dedicated mechanics repeat (including additional explicit rim/fringe bounds probes) independently passed 22 tests in 4.51 seconds. Ruff lint, formatting (440 files) and strict mypy (173 app files) passed. Focused frontend verification **87 passed, zero failures or skips**, four suites, 14.04 seconds and exit code zero; the run included 16 prior M12C.2 fixtures, eight prior M12C.3 fixtures and 12 new fixtures. Frontend lint and TypeScript/Vite build passed, with the existing runtime-config and chunk-size notices and Three.js CommonJS deprecation. `git diff --check` passed. No interactive browser observations are inferred from the automated checks.

## Reproduction commands

Run from the repository root with the existing locked backend environment. Use fresh output directories because evidence writers use exclusive creation. For the previous M12C.2/.3 frontend fixtures, generate fresh equivalent fixtures or copy their original canonical artifact, provenance and GLB into fresh folders before setting those output variables. The focused frontend command can execute any batch independently.

```powershell
$run = 'artifacts/catalog-expansion/milestone-12c/m12c4-repeat'
New-Item -ItemType Directory -Path $run
backend/.venv/Scripts/python.exe scripts/import_ldraw_geometry.py part_geometry/ldraw_source "$run/assets" --part-ids 3068b 3069b 14769
backend/.venv/Scripts/python.exe scripts/build_lego_catalogue.py --output "$run/catalogue-1.json"
backend/.venv/Scripts/python.exe scripts/build_lego_catalogue.py --output "$run/catalogue-2.json"
Get-FileHash "$run/catalogue-1.json", "$run/catalogue-2.json", backend/app/conversion/generated_part_catalogue.json
Set-Location backend
.venv/Scripts/python.exe -m scripts.qualify_catalogue_12c4 "../$run/qualification"
.venv/Scripts/python.exe -m scripts.qualify_catalogue_12c2 "../$run/m12c2-downstream"
.venv/Scripts/python.exe -m scripts.qualify_catalogue_12c3 "../$run/m12c3-qualification"
.venv/Scripts/ruff.exe check .
.venv/Scripts/ruff.exe format --check .
.venv/Scripts/mypy.exe app
.venv/Scripts/python.exe -m pytest -q tests/test_catalogue_12c4_mechanics.py tests/test_catalogue_12c3_mechanics.py tests/test_catalogue_12c2_mechanics.py tests/test_part_catalogue.py tests/test_part_geometry.py tests/test_catalogue_specialised_geometry.py tests/test_catalogue_performance.py tests/test_iterative_reconstruction.py tests/test_historical_cavity_protection.py tests/test_catalogue_12b2_selection.py tests/test_catalogue_12b3_export.py tests/test_catalogue_12a1_sources.py tests/test_catalogue_12a1b1_mechanics.py tests/test_catalogue_12a1b2_packing.py tests/test_catalogue_3037_mechanics.py tests/test_catalogue_88930_mechanics.py tests/test_catalogue_93273_mechanics.py tests/test_wedge_9a3_geometry.py tests/test_part_coordinates.py tests/test_mixed_stock_qualification.py tests/test_canonical_ldraw_export.py tests/test_canonical_glb_export.py tests/test_offline_sourcing.py
Set-Location ../frontend
$env:M12C2_OUTPUT=(Resolve-Path "../$run/m12c2-downstream").Path
$env:M12C3_OUTPUT=(Resolve-Path "../$run/m12c3-qualification/downstream").Path
$env:M12C4_OUTPUT=(Resolve-Path "../$run/qualification/downstream").Path
npm.cmd run test -- --run src/catalogue12c2.test.ts src/reviewedGeometryRegistry.test.ts src/legoRenderGeometry.test.ts src/legoDownstreamCompatibility.test.ts
npm.cmd run lint
npm.cmd run build
Set-Location ../backend
$env:PYTHONPATH=(Get-Location).Path
.venv/Scripts/python.exe -c "from pathlib import Path; from scripts.qualify_catalogue_12b3 import source_inventories; source_inventories(Path('../$run/qualification').resolve())"
Set-Location ..
git diff --check
```

## Exact intended changed-file inventories

The incremental inventory records newly added paths and files whose bytes differ from the M12C.4 entry state, including the shared frontend fixture test. The cumulative inventory includes intended M12C.1–M12C.4 files relative to commit `36eb79b`. Earlier reports and the unrelated untracked file remain unchanged, and ignored evidence files are separate from the inventories.

Incremental: 30 files.

```text
 M backend/app/conversion/generated_part_catalogue.json
 M backend/app/conversion/part_coordinates.py
 M backend/app/conversion/reviewed_visual_offsets.json
 M backend/app/conversion/specialised_qualification.py
 M backend/app/conversion/v8_outputs.py
 M backend/tests/test_catalogue_specialised_geometry.py
 M backend/tests/test_part_catalogue.py
 M backend/tests/test_part_geometry.py
 M docs/architecture/expanded-lego-catalogue-plan.md
 M frontend/vite.config.ts
 M lego_catalogue/parts.json
?? backend/app/conversion/part_geometry_assets/14769.json
?? backend/app/conversion/part_geometry_assets/3068b.json
?? backend/app/conversion/part_geometry_assets/3069b.json
?? backend/scripts/qualify_catalogue_12c4.py
?? backend/tests/test_catalogue_12c4_mechanics.py
?? docs/testing/expanded-lego-catalogue-milestone-12c4.md
?? frontend/src/catalogue12c2.test.ts
?? part_geometry/ldraw_source/p/1-4ndis.dat
?? part_geometry/ldraw_source/p/1-8ring18.dat
?? part_geometry/ldraw_source/p/1-8ring19.dat
?? part_geometry/ldraw_source/p/1-8ring8.dat
?? part_geometry/ldraw_source/parts/14769.dat
?? part_geometry/ldraw_source/parts/3068b.dat
?? part_geometry/ldraw_source/parts/3069b.dat
?? part_geometry/ldraw_source/parts/s/14769s01.dat
?? part_geometry/ldraw_source/parts/s/15535s02.dat
?? part_geometry/ldraw_source/parts/s/3068bs01.dat
?? part_geometry/ldraw_source/parts/s/3069bs01.dat
?? part_geometry/milestone-12c4-provenance.json
```

Cumulative: 75 files.

```text
 M backend/app/conversion/experimental_assembly.py
 M backend/app/conversion/generated_part_catalogue.json
 M backend/app/conversion/mixed_stock_qualification.py
 M backend/app/conversion/part_coordinates.py
 M backend/app/conversion/reviewed_visual_offsets.json
 M backend/app/conversion/specialised_qualification.py
 M backend/app/conversion/v8_outputs.py
 M backend/tests/test_catalogue_performance.py
 M backend/tests/test_catalogue_specialised_geometry.py
 M backend/tests/test_part_catalogue.py
 M backend/tests/test_part_geometry.py
 M docs/architecture/expanded-lego-catalogue-plan.md
 M frontend/vite.config.ts
 M lego_catalogue/parts.json
?? backend/app/conversion/part_geometry_assets/14769.json
?? backend/app/conversion/part_geometry_assets/30357.json
?? backend/app/conversion/part_geometry_assets/3062b.json
?? backend/app/conversion/part_geometry_assets/3068b.json
?? backend/app/conversion/part_geometry_assets/3069b.json
?? backend/app/conversion/part_geometry_assets/3070b.json
?? backend/app/conversion/part_geometry_assets/43722.json
?? backend/app/conversion/part_geometry_assets/43723.json
?? backend/app/conversion/part_geometry_assets/6141.json
?? backend/scripts/qualify_catalogue_12c2.py
?? backend/scripts/qualify_catalogue_12c3.py
?? backend/scripts/qualify_catalogue_12c4.py
?? backend/tests/test_catalogue_12c2_mechanics.py
?? backend/tests/test_catalogue_12c3_mechanics.py
?? backend/tests/test_catalogue_12c4_mechanics.py
?? docs/testing/expanded-lego-catalogue-milestone-12c1.md
?? docs/testing/expanded-lego-catalogue-milestone-12c2.md
?? docs/testing/expanded-lego-catalogue-milestone-12c3.md
?? docs/testing/expanded-lego-catalogue-milestone-12c4.md
?? frontend/src/catalogue12c2.test.ts
?? part_geometry/ldraw_source/p/1-4ndis.dat
?? part_geometry/ldraw_source/p/1-8ring18.dat
?? part_geometry/ldraw_source/p/1-8ring19.dat
?? part_geometry/ldraw_source/p/1-8ring8.dat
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
?? part_geometry/ldraw_source/parts/14769.dat
?? part_geometry/ldraw_source/parts/30357.dat
?? part_geometry/ldraw_source/parts/3062b.dat
?? part_geometry/ldraw_source/parts/3068b.dat
?? part_geometry/ldraw_source/parts/3069b.dat
?? part_geometry/ldraw_source/parts/3070b.dat
?? part_geometry/ldraw_source/parts/43722a.dat
?? part_geometry/ldraw_source/parts/43723a.dat
?? part_geometry/ldraw_source/parts/6141.dat
?? part_geometry/ldraw_source/parts/s/14769s01.dat
?? part_geometry/ldraw_source/parts/s/15535s02.dat
?? part_geometry/ldraw_source/parts/s/3062bs01.dat
?? part_geometry/ldraw_source/parts/s/3068bs01.dat
?? part_geometry/ldraw_source/parts/s/3069bs01.dat
?? part_geometry/ldraw_source/parts/s/3070bs01.dat
?? part_geometry/ldraw_source/parts/s/43722as01.dat
?? part_geometry/ldraw_source/parts/s/7904s01.dat
?? part_geometry/milestone-12c2-provenance.json
?? part_geometry/milestone-12c3-provenance.json
?? part_geometry/milestone-12c4-provenance.json
```
