# M12B.1A: qualification investigation (incomplete)

Neither 3037 nor 50950 has been admitted to the experimental assembly validator
in this investigation. No new geometry, catalogue record, connector or assembly
fixture was added. M12B.1A is not complete.

The existing locally retained LDraw complete archive has SHA-256
`5aa29ab0e89f8956922eb3ccee8bdc98b99c1b51f2766ca3419315b9ad210241`,
matching the M12A.1 record. Its 3037 root identifies James Jessiman as author,
LDraw official update 2009-01 and CC BY 4.0; the subpart identifies Orion
Pobursky and the same update and licence. The root's front face spans source
X=-40..40 and Z=-30..-10 while Y changes from 20 to 0: the slope runs across
the short footprint dimension. The [LDraw entry](https://library.ldraw.org/parts/4416)
identifies it as Slope Brick 45 2 x 4. [BrickLink's design-family listing](https://www.bricklink.com/v2/catalog/catalogitem.page?P=3037&idColor=0)
includes black; this is not evidence for the exact source mould in that colour.
The root and transitive closure have not been imported or verified, and the
independent receiver evidence and four-turn mechanical fixtures remain to be
completed before admission.

The existing 50950 root and 2026-06 subpart retain the corrected curved profile
and raised underside. The locally retained 2014 LDCad shadow record describes
square-section female snaps at source `(0,24,-20)`, `(0,24,0)` and `(0,16,20)`.
The first two map to the base plane and the third to the raised plane, as recorded
in M4A. The older record alone does not establish that its square-section
clearance applies to the corrected current underside. No receiver is enabled;
raised and sideways contacts remain unsupported. A review of the current source
against independent snap geometry and clearance is still needed to decide whether
an upright base-plane subset is safe. No geometry was regenerated.

The existing specialised, mixed-stock, connector and coordinate tests passed:
**172 passed in 16.96 seconds**. From `backend`:

```cmd
.venv\Scripts\python.exe -m pytest -q tests/test_specialised_qualification.py tests/test_mixed_stock_qualification.py tests/test_mechanical_connectors.py tests/test_part_coordinates.py
```

These are baseline checks, not new assembly audits. Historical freeze and source
closure inventories, deterministic regeneration, catalogue membership and stock
ordering, additional qualification fixtures, Ruff, formatting and mypy have not
been verified in this investigation. No full regression or Docker build was run.
Nominal connectivity would not establish physical strength, clutch, stability
or human assembly feasibility.

## M12B.1A.2 follow-up: visual import; mechanical work incomplete

3037 is now registered as visual-only, with black as its sole recorded colour
and the fitter disabled. The root and subpart were imported from the pinned
archive; nine shared primitives were reused without changing their bytes. The
[source manifest](../../part_geometry/milestone-12b1a2-3037-provenance.json)
records the 11-file closure, source authorship, licence, archive and retained
hashes, and generated asset hash. All 11 archive hashes were checked against
the actual ZIP, and the asset generated from the retained library was byte-identical
to the asset generated from the extracted archive. The generated catalogue was
also reproduced byte-for-byte.

Source X is local length, source Z is local width and source -Y is up; the
source origin maps to `(2, 1.5, 3)` in stud/stud/plate units. The front face
maps from local width 0 at height 0.5 to width 1 at height 3; the plateau
extends to width 2. The asset bounds are 4 by 2 by 3.5 including studs. Four
upper studs are at source X -30, -10, 10 and 30, source Z 0, Y 0. The new
test checks authored face vertices under each quarter turn. This is visual
evidence, not mechanical qualification.

The existing straight-slope body profiles vary along local length, while 3037
varies along local width. A reviewed transverse body and receiver clearance
analysis are still required. The pinned independent LDCad shadow record was
not found locally; retrieval failed because the host could not resolve
`raw.githubusercontent.com`. No receivers or studs have been mechanically
enabled for 3037, no 3037 assembly fixtures or negative mechanical tests were
executed, and the primary qualification objective remains incomplete.

For 50950, the current subpart shows a base cavity bounded at source X +/-6,
including a raised underside and additional box/ridge primitives near the toe.
The two historical base-plane snaps require a quantitative stud-volume clearance
and current-mould receiver review; neither the old snap record nor a visual
inspection establishes that contract. This bounded review did not establish
clearance or receiver eligibility. All 50950 interfaces remain restricted and
its geometry was not regenerated.

Focused checks: the existing coordinate, specialised, connector and mixed-stock
group passed 172 tests; catalogue, source, protection and assembly checks passed
121 tests; the historical specialised geometry and new 3037 tests passed 22
tests. The broader source/qualification group initially had one expected identity
set failure; that set was updated for 3037 and the affected file was rerun.
Ruff, format and mypy ran through the existing virtual environment because `uv`
could not write its sandbox cache. No full suite or Docker build was run. The
complete historical freeze audit, requested mechanical negative tests, independent
assembly audits and capability count audit remain outstanding.

Windows CMD, from the repository root:

```cmd
backend\.venv\Scripts\python.exe scripts\import_ldraw_geometry.py part_geometry\ldraw_source backend\app\conversion\part_geometry_assets --part-ids 3037
backend\.venv\Scripts\python.exe scripts\build_lego_catalogue.py
cd backend
.venv\Scripts\python.exe -m pytest -q tests\test_catalogue_3037_geometry.py tests\test_catalogue_specialised_geometry.py
```

## M12B.1A.3: 3037 nominal mechanical qualification

The local pinned LDCad Shadow Library supplied the missing independent record.
The ZIP SHA-256 is `eb62298a8f6aaff1d2ca143807d588f3477b3e83f886c8581afe960995be663a`;
revision is `9b1131fb1991f8c0bfc072325e4e12f6271aba35`. The root's identity
transform references `s/3037s01.dat`. Of its actual source closure only that
subpart and `p/stud.dat` have corresponding shadow records. The former is by
LDCad Shadow Library, initial information by Roland Melkert (2014-02-07),
SHA-256 `d36ce999af99604a783da5fe3b47db9a16c87460d921f3f8c4bdc9e27b5c1194`;
the stud record hash is `15baeb9414a00fac4d1614f97abdc5c6350df7c8a22a2daa4c369f66e611d4db`.
Both are CC BY-SA 4.0. The subpart record in the extracted library matched the
ZIP bytes. The [mechanical evidence record](../../part_geometry/milestone-12b1a3-3037-mechanics.json)
links the source and licence and records the grids and transformed positions.

The female records are centred four-position grids with 20 LDU X spacing at
source `(0,24,0)` and `(0,24,-20)`, radius 6 LDU and depths 20 and 4 LDU,
respectively. Each maps to four receivers at local X 0.5, 1.5, 2.5, 3.5,
local Y 1.5 and 0.5, and Z 0. The four authored upper studs are at those X
positions, Y 1.5, Z 3. The source underside has inner side walls at X +/-36
and Z -26/6, and three outer tube radii of 8 LDU at X -20/0/20, Z -10.
Standard studs have radius 6 and height 4 LDU: end/side boundaries are
nominally tangent, while the nearest tube axes are sqrt(200) LDU apart, exceeding
the combined radius 14 LDU by approximately 0.142 LDU. At the shallow row,
the inner sloping face reaches source Y 20 at Z -26; the 4-LDU insertion reaches
Y 20 and does not cross that face. These are nominal source clearances, not
manufacturing tolerance, clutch or insertion-force measurements.

The body uses two closed convex prisms extruded along the 4-stud length, with
width/height profile `(0,0.5), (1,3), (2,3)` and a filled underside. Its
volume is 3891.2 cubic mm and positive-volume coverage is 1312 quarter-grid
cells at zero rotation. Authored body vertices and triangle centroids were
checked against the envelope, prism winding and volume were checked, and all
four rotations, cells, collisions, cache parity and protected volume were tested.
Only upright vertical connections with reviewed conventional counterparts are
admitted. Unlisted, sideways and raised interfaces and specialised-to-specialised
contacts remain disabled. Black remains design-family evidence, not a claim for
the exact mould. The production fitter and historical stocks remain unchanged.

Four actual black assemblies were built and independently revalidated at 0, 90,
180 and 270 degrees: a grounded 3020 plate supports 3037, with a 3710 plate
on its upper row. Each audit rebuilt geometry and verified all three parts
grounded, two support edges, eight matched lower and four matched upper
interfaces. Canonical poses, actual edges and audit counters are saved in
`artifacts/catalog-expansion/milestone-12b/m12b1a3/assemblies-audited.json`.
Focused negative tests reject floating parts, body collision, unmatched stud
penetration, unsupported connector coordinates, permission and protected-volume
violations, invalid colours and out-of-bounds placements. This is an offline
nominal assembly contract, not proof of physical stability or buildability.

Historical integrity: the original M9A snapshot matched all 29 asset and 156 DAT
hashes. All 37 assets and 176 DAT files at HEAD match byte-for-byte; all eight
M12A source closures and assets matched their manifests. The original 121-entry
M11A execution freeze has 115 matches and six intentional mismatches. The three
previously documented files remain changed (`part_coordinates.py`,
`experimental_assembly.py`, `packing_v8.py`). The additional mismatches are:

| File | Frozen SHA-256 | Current SHA-256 | Reason |
| --- | --- | --- | --- |
| `mechanical_connectors.py` | `b5b9c9bea5546c53b32ad82797c9bea5aa3f0ca00838183e89c5b9b04339f519` | `eff0eea753e7009b52a218636838cf1457d58c632d1c23dbba21d0075772db88` | Explicit 3037 connector entry; historical entries unchanged. |
| `mixed_stock_qualification.py` | `59915355d6cdd66ff0ee56a5b28e76840c2bc1176b1bcb03d7e09c1c8f9151a3` | `d86a4dc54f1211f9dda550b7b91c216faac6174dfb58687a28ed1f100260f57f` | Include 3037 in the specialised-pair restriction. |
| `specialised_qualification.py` | `ab3cc8d4862e63270e5cb8d6411c0c5b0f84a19f55db0af6039cc21477e312ff` | `b09f721ebff31da15334e16f56670e88dde4d3d4414ec1e41db08990c0d66e24` | Add transverse body and coverage; longitudinal profiles remain unchanged. |

The freeze itself was not changed; exact hashes for all six mismatches are in
`m11a-freeze-check.json` in the ignored evidence directory. Historical ordering
checks passed for the 15 fitter, 14 conventional and 22 opt-in conventional
identities. Historical specialised reconstruction lists and joint tests remain
unchanged. The catalogue now has 38 identities and 38 authored assets; only
15 are fitter-enabled. The 3037 admission is explicit to offline assembly.

Verification: 336 focused tests passed, followed by 74 specialised and joint
reconstruction tests. Ruff, formatting (427 files), strict mypy (173 app files),
byte-identical catalogue regeneration and `git diff --check` passed. No full
suite, Docker build, network, paid provider or cloud service was used.

Windows CMD from the repository root:

```cmd
backend\.venv\Scripts\python.exe scripts\build_lego_catalogue.py --output artifacts\catalog-expansion\milestone-12b\m12b1a3\catalogue.json
cd backend
.venv\Scripts\python.exe -m pytest -q tests\test_catalogue_3037_mechanics.py tests\test_catalogue_3037_geometry.py tests\test_specialised_qualification.py tests\test_mechanical_connectors.py tests\test_mixed_stock_qualification.py
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
```
