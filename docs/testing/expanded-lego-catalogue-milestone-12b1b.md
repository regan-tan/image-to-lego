# M12B.1B: two low curved parts in offline assembly

93273 and 88930 are registered and admitted explicitly to the experimental
assembly validator for the upright base-plane contracts below. Neither enters
the fitter, historical packing stocks, specialised candidate lists or joint
reconstruction stock. Neither has an enabled upper stud. The geometry and
contacts are nominal approximations, not evidence of clutch, strength, physical
stability or assembly feasibility. 50950 was not investigated.

The pinned local LDraw archive SHA-256 was verified as
`5aa29ab0e89f8956922eb3ccee8bdc98b99c1b51f2766ca3419315b9ad210241` and
the shadow ZIP as `eb62298a8f6aaff1d2ca143807d588f3477b3e83f886c8581afe960995be663a`.
Every imported closure file was checked against the archive. Existing shared
source files were retained byte-for-byte after their non-comment records were
compared with the archive. Both generated assets reproduce from the retained
closures. The source manifests list each dependency, author, revision, licence,
archive hash and retained hash:

- [93273 provenance](../../part_geometry/milestone-12b1b-93273-provenance.json)
- [88930 provenance](../../part_geometry/milestone-12b1b-88930-provenance.json)

## 93273

The root is `parts/93273.dat`, Slope Brick Curved 4 x 1 Double, by Magnus
Forsberg, official update 2011-02, CC BY 4.0. Its identity-transformed subpart
`s/93273s01.dat` is by the same author, update 2023-04. Its 21-file closure and
asset SHA-256 `ca9bf9e0a02c7aafb8e0620aff4eb2c81299e11b24708298aa161cc61340bae0`
are recorded in the manifest. [BrickLink's black set listing](https://www.bricklink.com/catalogItemIn.asp?P=93273&colorID=11&in=S&ov=Y&srt=0&srtAsc=A&v=2)
supports black for the design family, not the exact LDraw mould.

Source Z maps to local length, source X to width and source -Y to height. The
source origin is `(2, 0.5, 0)`. The authored bounds are 4 by 1 by 2.00002
plates; the roof is curved up from both ends to its middle. The nominal body
uses 14 source-derived convex facets, a small named 0.00002-plate roof pad,
and a raised bottom of one plate between the end sections. Interior cavities
are filled. The slight authored overshoot is included in permission coverage.

The inherited identity-transform shadow record `parts/s/93273s01.dat`, by the
LDCad Shadow Library, initial author Roland Melkert (2014-02-19), is CC BY-SA
4.0 and hashes to `fc81a1a5456bba100a778d57c8ce180931a0157733d83e86f1603661481e9283`.
The archive and extracted bytes match. It specifies radius-6 LDU, 4-LDU-deep
female snaps at source `(0,0,-30)` and `(0,0,30)`; these map to local
`(0.5,0.5,0)` and `(3.5,0.5,0)`. The two snaps at source Y -8 are raised and
remain disabled. No male studs or sideways interfaces are admitted. The source
contains 6-LDU curved receiver walls at the ends and a 4-LDU insertion depth;
the actual receiver interiors were sampled against the 16-sided standard stud
cross-section, excluding the shared boundary and cap. This sampling and the
independent snap record are nominal evidence, not a tolerance measurement.

At each quarter turn two grounded 3024 plates support the two end receivers.
All four assemblies were built and independently rebuilt/audited; each had two
support edges and three grounded placements. Actual poses and audit counters are
in ignored evidence `m12b1b/93273-assemblies.json`. Tests cover both receivers,
curved body containment, prism winding, cache parity, collisions, a floating
centre support, unmatched penetration into a disabled raised receiver, colour,
permissions, protected volume and bounds.

## 88930

The root `parts/88930.dat`, Slope Brick Curved 2 x 4 with Underside Studs, is
by Magnus Forsberg, official update 2022-06, CC BY 4.0. Its actual closure has
20 files, including the identity-transformed `s/61068s01.dat` and three
translated instances of `s/88930s01.dat`; the latter is by J.C. Tchang.
The authored asset hashes to
`4dfcf19c6e0f869e075f82e028c4fbd0c4b7f3acf64ee2feb061fdf0caf34a88`.
[BrickLink lists black for this design family](https://www.bricklink.com/v2/catalog/catalogitem.page?P=88930);
its notes identify underside variants, so this does not prove the exact mould
was manufactured in black.

Source X is local length, source Z local width, and source -Y up, with source
origin `(2,1,0)`. Authored bounds are 4 by 2 by 2.000008 plates. The roof
rises across the short dimension; six transverse convex facets follow the
authored 48-sided curve, with the same named 0.00002-plate pad and a filled
underside. The body retains the curved envelope and reserves the tiny roof
overshoot in permission checks.

There is no direct shadow record for 88930, but the identity-referenced
`parts/s/61068s01.dat` has a relevant independent record, SHA-256
`9aa8b54bb5bfa1250f73b319ac49ff7c026e24b41f1002ccb972865f944fb172`, by the
LDCad Shadow Library, initial author Roland Melkert (2014-02-19), CC BY-SA 4.0.
Its extracted and ZIP bytes match. It specifies two four-position grids at
source Z -10 and 10, X -30/-10/10/30, Y 0, radius 6 LDU, with depths 4 and
10 LDU. The actual source includes radius-6 shallow-row hole surfaces and three
radius-8 underside tubes at X -20/0/20, Z 0. Their nearest centres are
sqrt(200) LDU apart from a receiver, exceeding the combined nominal radii by
about 0.142 LDU. Sampled authored surfaces do not enter the interior of the
16-sided standard stud over the 4-LDU insertion depth. All eight base receivers
are enabled; no upper, sideways or unlisted interfaces are enabled.

Four audited assemblies use a grounded 3020 plate under 88930, with eight
matched receivers at each quarter turn. Actual poses and audit counters are in
`m12b1b/88930-assemblies.json`. Tests cover the source closure, actual body,
rotations, cache parity, grounding, collisions, unmatched specialised stud
penetration, invalid colour, permissions, protected volume and bounds.

## Integrity and checks

The original snapshot's 29 assets and 156 DAT files matched; the eight M12A
closures and assets matched their manifests. Their union accounts for all 37
pre-M12B assets and 176 DATs. The 3037 closure and asset and both new closures
and assets matched. 3037's original four-turn tests also passed. The original
121-entry M11A freeze has the same six intentionally changed files documented
in M12B.1A.3; current hashes have advanced for this slice. Full old/current
hashes are in `m12b1b/integrity.json`. Their compatibility basis is unchanged:
the additions are explicit identity/coordinate, nominal geometry, connector
and assembly paths; the historical packing changes predate this slice.

| Frozen file | Frozen SHA-256 | Current SHA-256 |
| --- | --- | --- |
| `experimental_assembly.py` | `d8b31c5e64c31a606c0a4c44807d52c7a23fd26e753609e1d8da86b67673032c` | `22e5d17503f7df701abfaa89ab8a7a03140fb3aa97c1c4809a535e5cb835a7df` |
| `mechanical_connectors.py` | `b5b9c9bea5546c53b32ad82797c9bea5aa3f0ca00838183e89c5b9b04339f519` | `f781848f0420886aa20fe962ec1f0eb25fcc3c790476234efb803c23045d02bf` |
| `mixed_stock_qualification.py` | `59915355d6cdd66ff0ee56a5b28e76840c2bc1176b1bcb03d7e09c1c8f9151a3` | `152e51b58c60ce15c0b186e8dd56555ebbdff4fd7ae24b763c57d0dab460f9b3` |
| `part_coordinates.py` | `8e5ae783c5331e96dd3399f301c784ab706d749e792b950113125de7e25a7c3a` | `207d743910813068b10c51b455bf77afc20796d7b7f85d3758eba1361e437548` |
| `specialised_qualification.py` | `ab3cc8d4862e63270e5cb8d6411c0c5b0f84a19f55db0af6039cc21477e312ff` | `5ca4191cf550af437b924680fcb419a07d0302a68e4084b992023ebefd1c57bd` |
| `packing_v8.py` | `df4fb6cae695d1ecc1429c206234cf268035ba234a3ca229535d05bf64353612` | `78304a010d8cd6c1319cae5881077364f5739ff7ddcf745e7528388ccff9c5bf` |

The current counts are 40 catalogue identities, 40 authored assets, 36 broader
nominally reviewed identities, 35 experimental assembly identities, 22 opt-in
conventional packing identities, 14 historical conventional identities and 15
fitter identities. The central connector resolver alone returns 26, since ten
older reviewed identities use the established qualification layer. Before this
slice those corresponding totals were 38, 38, 34, 33 and 24 central records.

426 focused tests passed, followed by 95 affected geometry/mechanics tests after
the final type-only refactor. Ruff, formatting, strict mypy and byte-identical
catalogue regeneration passed; `git diff --check` passed. No full regression,
Docker build, paid provider or cloud service was used. Public BrickLink pages
were consulted for design-family colour evidence; source libraries were local. Actual poses, audit
records, source integrity, test results and changed-file inventory are in the
ignored `artifacts/catalog-expansion/milestone-12b/m12b1b/` directory.

Windows CMD from the repository root:

```cmd
backend\.venv\Scripts\python.exe scripts\build_lego_catalogue.py --output artifacts\catalog-expansion\milestone-12b\m12b1b\catalogue.json
cd backend
.venv\Scripts\python.exe -m pytest -q tests\test_catalogue_93273_mechanics.py tests\test_catalogue_88930_mechanics.py tests\test_catalogue_3037_mechanics.py tests\test_specialised_qualification.py tests\test_mixed_stock_qualification.py
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
```
