# Expanded catalogue M9A: experimental batch closure

M9A is closed within the offline experimental scope documented in M9A.4B below:
29 identities and authored assets, 25 nominally reviewed identities, 24 admitted
assembly-stock and canonical-export identities, seven specialised candidates, and
15 unchanged production fitter entries. 4032 and 93606 were selected in scoped
synthetic comparisons; the two wedge comparisons selected neither wedge. 3941
has nominal mechanical review but no verified colour and remains excluded from
assembly and export admission. B0 remains the default. M9B matched real-model
evaluation is the next milestone. No production promotion or physical buildability
is claimed.

The following table and source-import narrative record the initial M9A state;
later sections document the subsequent review and supersede its status claims.

| Canonical / BrickLink | LDraw root | Qualification status |
| --- | --- | --- |
| 93606 | 93606.dat | Visual only; stepped underside, curve, collision and receivers need qualification |
| 24299 | 24299.dat | Visual only; left footprint and connectors need qualification |
| 24307 | 24307.dat | Visual only; right footprint, connectors and visual-frame offset need qualification |
| 3941 | 3941.dat | Visual only; unreinforced round brick, axle hole and interfaces need qualification |
| 4032 | 4032a.dat | Visual only; round plate, axle hole and interfaces need qualification |

The `4032.dat` official library file redirects to `4032a.dat`; `3941.dat` is the
unreinforced mould, distinct from `6143.dat`. The five records deliberately have
empty verified-colour lists: the BrickLink Known Colors review required for sourcing
has not been completed. An empty list is not evidence that no colours exist.
No new browser registry, canonical export, candidate admission or sourcing support
is claimed. No fixture transaction or negative control has been run. The existing
three specialised identities retain their admission rules.

## Source and alignment

The official LDraw complete archive previously pinned in milestone 3A, SHA-256
`5aa29ab0e89f8956922eb3ccee8bdc98b99c1b51f2766ca3419315b9ad210241`, supplies
all five roots and their complete dependency closures. Files retain their authorship
and CC BY 4.0 declarations. The 30 missing DAT files were added without replacing
existing files; common source files have identical non-comment records. Imports from
the unmodified archive and merged closure produced identical asset bytes. Existing
24 asset and 126 DAT hashes are verified by the historical fixture test.

The source frame maps 20 LDU per stud and 8 LDU per plate. The long axis is LDraw
Z for 93606 and X for the other four. The respective source origins are
`(2,1,3)`, `(1,1,1)`, `(1,1,1)`, `(1,1,3)` and `(1,1,1)` in local units.
These nominal frames do not prove downstream visual alignment: the importer rebases
visual minima. In particular 24307 has a 1.925-stud authored X extent with a
nominal 2-stud envelope and the visual minimum is offset from the nominal left
edge. Correct this alignment and verify all four turns before downstream admission.
Round sources include axle holes; they must not be approximated as solid rectangular
stock. Surface source data alone does not establish mechanical compatibility.

| Part | Root SHA-256 | Asset SHA-256 |
| --- | --- | --- |
| 93606 | `25fbd7d1f47365270fccbe57eb7eb6f6022f6129366f3ffded6e8c0b2f56298d` | `ff77c9ed1b0eba3833c84573dfb274445feb93609094ccf9ad1b1071d522b7d4` |
| 24299 | `9abd757286fd53c498ac45e6b1d1e610710ad796fe9134529a5ad0e444c44ce8` | `2fcf18e42bccc25ffd4031f3f0ca8a58c2f6a6444a694951399f0ba347f14c8d` |
| 24307 | `959e20f1f282dbdff12aaadcd6b06903ac7272592c8dec38fcb6055e4d5156d5` | `061d0b35f57da097fedfefd250d5306aceef69357523c1cd50dc901bf81fc2ef` |
| 3941 | `d0cf49833082c39c358c248fd19c7568030ffc43d7add011feae168d5ad6e693` | `fbe249118266cdf3f0a30529d81d26e923bb579a3f83a44a5ca6862a0b7dd83a` |
| 4032 | `ac5774e2a8eeb9811db795707f6c03cc0b834313b9b9ac5ba25dbb576c9851cb` | `e589c8d9c04c567cbe668c7849c7295d25a6e4ea88d605ef95569275b1c94da0` |

## Reproduction from repository root (Windows CMD)

```cmd
backend\.venv\Scripts\python.exe scripts\import_ldraw_geometry.py part_geometry\ldraw_source artifacts\catalog-expansion\milestone-9a\reproduced --part-ids 93606 24299 24307 3941 4032
backend\.venv\Scripts\python.exe scripts\build_lego_catalogue.py
backend\.venv\Scripts\python.exe -m pytest -q backend\tests\test_catalogue_9a_sources.py backend\tests\test_part_catalogue.py backend\tests\test_specialised_qualification.py
```

The focused tests above passed (83 tests). They check historical asset and source
hashes, fitter ordering, V8.3/V8.4 eligibility, nominal source origins and rejection
of new experimental admissions. They do not qualify new shapes. No full regression
suite was run, as requested.

## Staging boundaries

M8A evaluation: `backend/scripts/run_catalogue_milestone_8a.py`,
`backend/tests/test_catalogue_8a_depth.py`, and
`docs/testing/expanded-lego-catalogue-milestone-8a.md`.

M9A source work: `lego_catalogue/parts.json`, `lego_catalogue/README.md`,
`backend/app/conversion/generated_part_catalogue.json`,
`backend/app/conversion/part_coordinates.py`, the five new files under
`backend/app/conversion/part_geometry_assets/`, the 30 new DAT files under
`part_geometry/ldraw_source/`, `backend/tests/test_catalogue_9a_sources.py`,
`backend/tests/test_part_catalogue.py`, `backend/tests/test_specialised_qualification.py`,
`backend/tests/test_catalogue_specialised_geometry.py`,
and this report. The pre-existing unrelated untracked file is excluded. Use
`git status --short` for exact individual paths before staging.

Ruff lint and format checks passed using the locked virtual environment; strict mypy passed for 170 source files. The catalogue pipeline and milestone 3A source tests passed (31 tests). The historical V8.3/V8.4 and render-frame tests passed in a run that also exposed an obsolete milestone 3A exact-inventory assertion; that assertion was updated to preserve its historical subset check, then the affected tests passed. The `uv run` attempts could not write their default sandboxed cache, so the existing `.venv` executables were used.

Exact M9A file list:

- `backend/app/conversion/generated_part_catalogue.json`
- `backend/app/conversion/part_coordinates.py`
- `backend/app/conversion/part_geometry_assets/24299.json`
- `backend/app/conversion/part_geometry_assets/24307.json`
- `backend/app/conversion/part_geometry_assets/3941.json`
- `backend/app/conversion/part_geometry_assets/4032.json`
- `backend/app/conversion/part_geometry_assets/93606.json`
- `backend/tests/test_catalogue_9a_sources.py`
- `backend/tests/test_catalogue_specialised_geometry.py`
- `backend/tests/test_part_catalogue.py`
- `backend/tests/test_specialised_qualification.py`
- `docs/testing/expanded-lego-catalogue-milestone-9a.md`
- `lego_catalogue/README.md`
- `lego_catalogue/parts.json`
- `part_geometry/ldraw_source/p/1-4chrd.dat`
- `part_geometry/ldraw_source/p/3-16tndis.dat`
- `part_geometry/ldraw_source/p/3-4cyli.dat`
- `part_geometry/ldraw_source/p/3-4disc.dat`
- `part_geometry/ldraw_source/p/3-4edge.dat`
- `part_geometry/ldraw_source/p/4-4cylo.dat`
- `part_geometry/ldraw_source/p/4-4ndis.dat`
- `part_geometry/ldraw_source/p/4-4ring1.dat`
- `part_geometry/ldraw_source/p/48/1-12chrd.dat`
- `part_geometry/ldraw_source/p/48/1-12cyli.dat`
- `part_geometry/ldraw_source/p/48/1-12edge.dat`
- `part_geometry/ldraw_source/p/axl5ho10.dat`
- `part_geometry/ldraw_source/p/axl5hol8.dat`
- `part_geometry/ldraw_source/p/axl5hol9.dat`
- `part_geometry/ldraw_source/p/axlehol2.dat`
- `part_geometry/ldraw_source/p/axlehol3.dat`
- `part_geometry/ldraw_source/p/axlehole.dat`
- `part_geometry/ldraw_source/p/box5-4a.dat`
- `part_geometry/ldraw_source/p/stud10.dat`
- `part_geometry/ldraw_source/p/stug10-2x2.dat`
- `part_geometry/ldraw_source/parts/24299.dat`
- `part_geometry/ldraw_source/parts/24307.dat`
- `part_geometry/ldraw_source/parts/3941.dat`
- `part_geometry/ldraw_source/parts/4032a.dat`
- `part_geometry/ldraw_source/parts/93606.dat`
- `part_geometry/ldraw_source/parts/s/24299s01.dat`
- `part_geometry/ldraw_source/parts/s/3941s01.dat`
- `part_geometry/ldraw_source/parts/s/4032s01.dat`
- `part_geometry/ldraw_source/parts/s/51739s01.dat`
- `part_geometry/ldraw_source/parts/s/93606s01.dat`

## M9A.1A: 4032 round plate (2026-12-09)

This section supersedes the 4032 status above. The exact `4032a.dat` visual
variant is admitted only to the explicit offline experiment; production fitter
eligibility and the original three-part experimental default remain unchanged.
No work on the other four imported identities was performed in this stage.

### Geometry and evidence

The canonical frame has a 2 x 2 stud footprint and one-plate body height, with
four upper studs at the half-stud grid and height one. The authored mesh is
rebased by its visual minimum and reaches 2.000053 studs horizontally and 1.5
plates including studs. The new reusable round-body mechanism uses three
convex quadrilateral prisms forming a circumscribed octagon around a radius of
1.00006 studs. It bounds every authored body vertex, including decimal source
overshoot; convexity also bounds each source triangle. Relative to a nominal
radius-8-mm circle, the maximum radial excess is approximately 0.660 mm. The
upper stud boxes remain separate. The octagon fills the axle hole and underside
cavities: it is a conservative collision and permission envelope, **not a
measurement of actual material occupancy**. Its positive-coverage microcells
also include exterior fringe and internal voids, and can reject valid adjacent
placements or permissions. Exact material occupancy remains unimplemented.

The independent [LDCad Shadow Library 4032a record](https://github.com/RolandMelkert/LDCadShadowLibrary/blob/9b1131fb1991f8c0bfc072325e4e12f6271aba35/parts/4032a.dat)
at commit `9b1131fb1991f8c0bfc072325e4e12f6271aba35` has Git blob
`568833f5dccfe22867236023a950c0de12f62616` and SHA-256
`be80eee6ef4333528abe596f2260f139f32a2b35817844ff28e8caf456a9dd41`.
It is attributed to the LDCad Shadow Library / Roland Melkert under CC BY-SA
4.0; the pinned licence SHA-256 is recorded in milestone 4A. The exact retrieved
record is retained in ignored `artifacts/catalog-expansion/milestone-9a/m9a1a-shadow/`.
Its female radius-6, depth-4, centred 2 x 2 grid at LDraw Y=8 yields the four
bottom receiver centres `(0.5,0.5,0)`, `(0.5,1.5,0)`, `(1.5,0.5,0)` and
`(1.5,1.5,0)` in the reviewed source frame. The separately authored
`stug10-2x2.dat` confirms the four top positions. Only vertical upright mates
with reviewed rectangular stock are enabled. The shadow's axle and barrel
snaps are not enabled, and specialised-to-specialised support is rejected.
These are nominal CAD interfaces, not proof of clutch, strength or insertion.

[BrickLink](https://www.bricklink.com/v2/catalog/catalogitem.page?P=4032&ccName=403224)
identifies yellow element 403224 for catalogue 4032; the
[Rebrickable-derived variant record](https://www.brickreport.io/parts/4032a-plate-round-2-x-2-with-axle-hole-type-1-opening?color=1)
associates this element with 4032a. The narrow supported subset is canonical
`ldraw:14`, BrickLink colour `3`, LEGO element `403224`. This is not a claim of
current availability or that all 4032 colours apply to this mould.

### Matched reconstruction

The frozen fixture has two yellow 3022 plates, a separately defined 32-sided
radius-8-mm, height-3.2-mm target above the lower plate, five fixed orthographic
160-pixel views, a 6 x 6 x 4 material grid, one protected microcell, cap 8,
default B0 budgets and a single-transaction limit. Both arms use the same seed,
colour and constraints; the treatment adds 4032 to the three existing admitted
identities. Actual machine-readable candidate and transaction records are in
ignored `artifacts/catalog-expansion/milestone-9a/m9a1a-fixture/results.json`.

| Measure | Control | Treatment |
| --- | ---: | ---: |
| Generated candidates | 44 | 60 |
| Feasible/scored proposals | 0 | 4 |
| Accepted transactions | 0 | 1 |
| Surviving 4032 | 0 | 1 |
| Starting / final parts | 2 / 2 | 2 / 2 |
| Mean nominal depth loss, mm | 0.83630 | 0.20071 |
| Mean authored depth loss, mm | 2.29656 | 1.63652 |
| Nominal missing / excess pixels | 0 / 0 | 0 / 0 |
| Authored missing / excess pixels | 0 / 352 | 0 / 352 |
| Independent final audit | passed | passed |

Control rejections: 40 bounds and 4 foundation/removal limit. Treatment adds
12 body-collision rejections and 3 inferior feasible arrangements. The accepted
transaction replaces the upper 3022, retains the grounded lower plate, and
passes the independent rebuild; it was generated by the iterative search.
Authored metrics include stud surfaces while the ideal target omits studs.

Focused tests cover all four rotated connector grids and occupancy transforms,
source vertex containment, rectangular support and misalignment, rejection of
specialised pairs and unreviewed centre/axle interfaces, overlap, protection,
colour and material permission, invalid pose, and unchanged state after a
rejected transaction. The matched fixture also has an executable regression test.

### Reproduction and scope

From the repository root in Windows CMD:

```cmd
cd backend
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_9a1a ..\artifacts\catalog-expansion\milestone-9a\m9a1a-reproduction
.venv\Scripts\python.exe -m pytest -q tests\test_round_4032_qualification.py tests\test_catalogue_9a_sources.py tests\test_specialised_qualification.py tests\test_mixed_stock_qualification.py tests\test_specialised_reconstruction.py tests\test_iterative_reconstruction.py tests\test_part_coordinates.py tests\test_part_catalogue.py tests\test_catalogue_specialised_geometry.py tests\test_lego_catalogue_pipeline.py
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
```

Use a fresh output directory. The listed focused suite passed 313 tests; after
adding the fixture regression, the round and source tests passed 15 tests. Ruff
check, Ruff format check and strict mypy passed. No full regression suite was
run. All 29 asset hashes match the historical fixture and M9A report pins.
All 156 DAT hashes were recorded in the ignored fixture directory; historical
fixture tests check the previously pinned subset. The initial complete DAT hash
snapshot was unavailable for a full before/after comparison, so unchanged bytes
for every imported DAT are not independently claimed by that comparison.

M9A.1A changed: `backend/app/conversion/specialised_qualification.py`,
`mixed_stock_qualification.py`, `specialised_reconstruction.py`,
`experimental_assembly.py`, `iterative_reconstruction.py`, and
`generated_part_catalogue.json` in that directory; `lego_catalogue/parts.json`,
`lego_catalogue/README.md`, `backend/tests/test_catalogue_9a_sources.py`,
`backend/tests/test_round_4032_qualification.py`,
`backend/scripts/run_catalogue_milestone_9a1a.py`, and this report. Existing
uncommitted source-import and M8A files remain separate. No authored asset or
DAT file was intentionally edited.

## M9A.2: 93606 curved slope (2026-12-10)

93606 is admitted only to the opt-in offline experiment, with its black catalogue
pair. Production fitting and historical eligible identities are unchanged. The
earlier four-part experimental set remains explicitly available and is the
control in this fixture. No other new identity is admitted in this stage.

### Source, mechanics and occupancy

The [official 93606 root](https://library.ldraw.org/parts/13997) uses the pinned
`s/93606s01.dat` with identity transform and a `48/1-12cyli.dat` top. Its
reviewed source origin is `(2,1,3)` in studs/studs/plates, with LDraw Z along
canonical X. The body uses the four decimal facets of that exact cylindrical
primitive, transformed by the root's `149.253` and `160` LDU scales. Additional
splits at canonical X=2 and X=3 preserve underside levels 0, 1 and 2 plates.
The roof receives a 0.0001-plate (0.00032 mm) upward pad to cover the separate
edge/chord transforms; it is capped at the three-plate nominal top. Focused
tests check all authored vertices and triangle samples against this body.
Interior recesses are filled, so collision and permission coverage describe a
conservative **nominal envelope**, not exact material. Positive-volume occupancy
means positive intersection with that envelope; it is not physical-material
coverage. This can reject physically valid placements or material permissions.

The independently retrieved [LDCad Shadow subpart](https://github.com/RolandMelkert/LDCadShadowLibrary/blob/9b1131fb1991f8c0bfc072325e4e12f6271aba35/parts/s/93606s01.dat)
at commit `9b1131fb1991f8c0bfc072325e4e12f6271aba35` has Git blob
`8ec1096162521fbd5210555c441491adb3ea14be` and SHA-256
`1e6f2826c1c2ed14af92466d6621caad53403c70f555b740c62f14add3a29d4b`.
It is LDCad Shadow Library / Roland Melkert, CC BY-SA 4.0; the licence is pinned
in milestone 4A. The raw file is retained under ignored `m9a2-shadow/`.
The female radius-6, depth-4 base grid gives `(0.5,0.5,0)`, `(0.5,1.5,0)`,
`(1.5,0.5,0)` and `(1.5,1.5,0)`. The raised X=2.5/Z=1 and X=3.5/Z=2
groups are not admitted. There are no upper studs. Only upright quarter turns
and rectangular-stock mating are reviewed; specialised pairs and unsupported
stud intrusions remain rejected. This nominal CAD evidence does not prove
clutch, insertion or structural strength.

[BrickLink's known-colour appearance record](https://www.bricklink.com/catalogItemIn.asp?P=93606&colorID=11&in=A)
supports black for 93606: canonical `ldraw:0`, BrickLink colour 11. Retail
listings associate element 4647286 but are not treated as independent mould
proof or as a current availability claim.

The narrow 4032 review found that collision, permission checking and nominal
scoring use its filled conservative envelope; authored scoring uses the pinned
mesh. No scoring or assembly code credits the filled voids as measured material.
The 4032 candidate diagnostic formerly called its envelope cells
`positiveVolumeOccupancy`; it now calls them `positiveVolumeEnvelopeOccupancy`
to avoid an exact-material claim. The assembly field is documented as envelope
intersection. The round matched fixture was rerun by the focused regression test.

### Matched iterative reconstruction

Both arms start with a black 3022 foundation and 3003 brick, use the same
independently specified 16-segment ideal arc (vertical coefficient 18.5 plates)
and stepped underside, five fixed
160-pixel orthographic views, 7 x 7 x 6 material grid, one protected microcell,
cap 12, seed `(1,2,3)`, default B0 limits and one transaction. The control
admits the previous four experimental candidates; treatment additionally admits
93606. The search chooses poses and performs the replacement itself.

| Measure | Control | Treatment |
| --- | ---: | ---: |
| Generated candidates | 60 | 92 (32 are 93606) |
| Feasible/scored proposals | 40 | 54 (14 are 93606) |
| Accepted transactions / surviving 93606 | 1 / 0 | 1 / 1 |
| Starting / final parts | 2 / 2 | 2 / 2 |
| Mean nominal depth loss, mm | 4.02854 | 0.15780 |
| Mean authored depth loss, mm | 4.56511 | 0.15803 |
| Nominal missing / excess pixels | 704 / 354 | 26 / 0 |
| Authored missing / excess pixels | 704 / 594 | 26 / 0 |
| Independent final audit | passed | passed |

The control replaced its brick with 3298; treatment replaced it with 93606.
Control rejection counts were 6 better arrangement, 33 selection policy,
4 bounds and 16 unmanufactured colour. Treatment counts were 7 better
arrangement, 46 selection policy, 16 bounds, 16 unmanufactured colour,
3 retained dependency and 3 fragmented replacement paths. Additional individual
support-plan failures are retained in the machine-readable candidate records.
The initial nominal/authored depth losses were 8.17975/8.67086 mm.

The focused tests cover body/roof containment and steps, receiver coordinates,
all quarter turns, rectangular support, unsupported raised stud intrusions,
body collision, permission/protection, colour and invalid pose rejection,
rollback and final audit, as well as the matched experiment. The conservative
envelope does not establish actual material occupancy or physical buildability.
The focused suite passed 322 tests. After adjusting the fixture's independently
specified arc coefficient, the curved and round tests passed 21 tests. Ruff,
Ruff format check and strict mypy passed. No full regression suite was run.

### Reproduction and provenance checks

From repository root in Windows CMD; choose a fresh output directory:

```cmd
cd backend
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_9a2 ..\artifacts\catalog-expansion\milestone-9a\m9a2-reproduction
.venv\Scripts\python.exe -m pytest -q tests\test_curved_93606_qualification.py tests\test_round_4032_qualification.py tests\test_catalogue_9a_sources.py tests\test_specialised_qualification.py tests\test_mixed_stock_qualification.py tests\test_specialised_reconstruction.py tests\test_iterative_reconstruction.py tests\test_part_coordinates.py tests\test_part_catalogue.py tests\test_catalogue_specialised_geometry.py tests\test_lego_catalogue_pipeline.py
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
```

Actual results are in ignored `artifacts/catalog-expansion/milestone-9a/m9a2-final/`;
the complete current SHA-256 snapshot is in `m9a2-fixture/`. All 29 assets and 156
DAT files match the M9A.1A snapshot. The official archive has SHA-256
`5aa29ab0e89f8956922eb3ccee8bdc98b99c1b51f2766ca3419315b9ad210241`;
all 30 newly imported DAT files match it byte for byte. Of 126 historical DAT
files, 89 match that archive byte for byte; their established historical pins
are checked by the existing source tests, since comment/version differences
make the archive an unsuitable byte-for-byte baseline for the other 37.
The M9A.1A snapshot was made after source import and therefore is not an
independent pre-import comparison.

M9A.2 changed `backend/app/conversion/specialised_qualification.py`,
`mixed_stock_qualification.py`, `specialised_reconstruction.py`,
`experimental_assembly.py`, `iterative_reconstruction.py` and
`generated_part_catalogue.json` in that directory, `lego_catalogue/parts.json`,
`lego_catalogue/README.md`, `backend/tests/test_catalogue_9a_sources.py`,
`backend/tests/test_round_4032_qualification.py`,
`backend/tests/test_curved_93606_qualification.py`,
`backend/scripts/run_catalogue_milestone_9a2.py` and this report. The earlier
uncommitted changes are preserved. No authored asset or DAT file was edited.

## M9A.3: diagonal wedge geometry (incomplete)

Source-backed geometry and black catalogue pairs are implemented for 24299 and
24307. **Neither identity is admitted to the experimental candidate path**:
the independently supplied receiver records describe square `S 6 5` sections,
and this review did not establish the LDCad matching rule or independently verify
that these square sections mate with the existing round-stud contract. The
[LDCad specification](https://www.melkert.net/LDCad/tech/meta) defines `S` as
square and `R` as round, but the reviewed text does not establish their mutual
matching. The source geometry and coincident nominal locations alone are not
treated as connector compatibility. The existing five specialised candidates,
production fitter and historical eligibility remain unchanged.

The exact Shadow records were retrieved from commit
`9b1131fb1991f8c0bfc072325e4e12f6271aba35`; attributed to LDCad Shadow
Library / Roland Melkert, CC BY-SA 4.0. Raw records are retained in ignored
`artifacts/catalog-expansion/milestone-9a/m9a3-shadow/`:

| Part | Git blob | SHA-256 |
| --- | --- | --- |
| [24299](https://github.com/RolandMelkert/LDCadShadowLibrary/blob/9b1131fb1991f8c0bfc072325e4e12f6271aba35/parts/24299.dat) | `31175d8b784f74b8d889250f7085d79facc768f0` | `1889ccca6d8bbb96787817da45dd0eb2639bda63d53209196207f881be042016` |
| [24307](https://github.com/RolandMelkert/LDCadShadowLibrary/blob/9b1131fb1991f8c0bfc072325e4e12f6271aba35/parts/24307.dat) | `d6e4e0a6c87cc290d361c7274620a07d26501dea` | `7081eae9fd44c5437814d3ddac4119fc3e54fd2cb986f337cc38d1f91af1c187` |

The centred two-position shadow grids map through the reviewed `(1,1,1)`
source frames to 24299 `(0.5,0.5,0)`, `(0.5,1.5,0)` and 24307
`(1.5,0.5,0)`, `(1.5,1.5,0)`. Their source `stug-1x2.dat` roots place two
upper studs at the corresponding X/Y positions and Z=1. These coordinates do
not grant permission to attach either part.

`HorizontalPolygonBody` triangulates an explicitly specified convex horizontal
polygon into existing SAT prism components. The polygons, in nominal local stud
coordinates, are:

- 24299: `(0,0)`, `(1,0)`, `(1.925,1.85)`, `(1.925,2)`, `(0,2)`.
- 24307: `(0.075,1.85)`, `(1,0)`, `(2,0)`, `(2,2)`, `(0.075,2)`.

Each extrudes one plate in Z. Source body vertices and sampled triangles lie
within these bounds; the diagonal absent corner is excluded rather than filled.
Underside cavities are filled, so the collision and positive-intersection
permission-cell representation is a nominal conservative envelope, not exact
material occupancy. It may reject valid configurations. The 24299 rebased
asset has canonical offset `(0,0,0)`; 24307's offset is `(0.075,0,0)` studs.
The new explicit offset and geometry functions are available for future scoring,
but no production renderer, exporter, or candidate scoring path was changed.
Four-turn tests use the nominal 2 x 2 footprint, nonzero world anchors and an
asymmetric 24307 landmark. No claim is made that rendering has been corrected.

BrickLink's individually reviewed Known Colors records list black for
[24299](https://www.bricklink.com/v2/catalog/catalogitem.page?P=24299) and
[24307](https://www.bricklink.com/v2/catalog/catalogitem.page?P=24307&idColor=85).
The intentionally narrow catalogue subset is `ldraw:0` / BrickLink 11 for each;
it does not imply mechanical qualification or current availability.

The focused geometry tests cover source-body containment, diagonal corners,
left/right distinction, the 24307 offset, quarter turns, source stud/receiver
coordinates, collision primitives, permission envelope coverage, invalid poses,
and rejection of experimental admission. They do not establish round-stud
compatibility, full assembly permission/protection or rollback for these wedges.
The two matched reconstruction fixtures were **not run** because neither wedge
is mechanically admitted; no candidate, transaction, audit or fidelity outcome
is claimed. The ignored `m9a3-geometry/geometry.json` records the actual polygon,
offset, components and coverage cells, not fixture results.

From repository root in Windows CMD:

```cmd
backend\.venv\Scripts\python.exe scripts\build_lego_catalogue.py
cd backend
.venv\Scripts\python.exe -m pytest -q tests\test_wedge_9a3_geometry.py tests\test_catalogue_9a_sources.py tests\test_specialised_qualification.py tests\test_round_4032_qualification.py tests\test_curved_93606_qualification.py tests\test_part_coordinates.py tests\test_catalogue_specialised_geometry.py tests\test_part_catalogue.py
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
```

The focused suite passed 158 tests; Ruff, Ruff formatting and strict mypy
passed. All 29 authored assets and 156 DAT files match the M9A.2 hash snapshot.
No full regression suite was run. M9A.3 changed
`backend/app/conversion/specialised_qualification.py`,
`backend/app/conversion/generated_part_catalogue.json`, `lego_catalogue/parts.json`,
`lego_catalogue/README.md`, `backend/tests/test_catalogue_9a_sources.py`,
`backend/tests/test_wedge_9a3_geometry.py`, and this report. Earlier uncommitted
milestone work remains present. The remaining blocker is an independently
supported square-receiver/round-stud compatibility contract, followed by actual
admission, integration of the canonical offset into authored scoring, full
negative controls and the two matched reconstruction fixtures.

## M9A.3A: scoped wedge connectivity and matched reconstruction

This section supersedes the M9A.3 admission blocker. Both 24299 and 24307 are
now explicitly opt-in experimental candidates; existing production and
historical eligibility are unchanged. Nominal compatibility is restricted to
the two source-backed receivers and studs on each wedge with reviewed upright,
integer-grid rectangular stock. Specialised-to-specialised mating is prohibited.

### Connector review

The pinned [standard stud Shadow record](https://github.com/RolandMelkert/LDCadShadowLibrary/blob/9b1131fb1991f8c0bfc072325e4e12f6271aba35/p/stud.dat)
describes a male `R 6 4` connector. Independently reviewed conventional
rectangular plates [3024](https://github.com/RolandMelkert/LDCadShadowLibrary/blob/9b1131fb1991f8c0bfc072325e4e12f6271aba35/parts/3024.dat),
[3623](https://github.com/RolandMelkert/LDCadShadowLibrary/blob/9b1131fb1991f8c0bfc072325e4e12f6271aba35/parts/3623.dat),
and [3710](https://github.com/RolandMelkert/LDCadShadowLibrary/blob/9b1131fb1991f8c0bfc072325e4e12f6271aba35/parts/3710.dat)
use female `S 6 4` connectors. Their exact files and CC BY-SA 4.0 attribution
are retained in ignored `m9a3a-shadow/` at the M9A.3 pinned commit:

| File | Git blob | SHA-256 |
| --- | --- | --- |
| stud.dat | `00b1f0df739d4a8728ee43a292ece65dd77c5ef6` | `17a10054a52c05af7322cbad4fea65f1031a9c4289ef21c2cb53550a6e14757b` |
| 3024.dat | `6765b478a1c610e108df10e404a10a72040cbad5` | `7b4b3a1e8286f3d1e45d1867bb1eebc631d6520787eb5c488f6415af2728db51` |
| 3623.dat | `c737e652e43d6cab7ef8c398849cc6b546fb5b48` | `967f7f6094f1474fa50f2aad3c41c543f2c01ecab09dfb7c9f10c50e26ec599e` |
| 3710.dat | `a7f241176c245339702f8c98ff4bead9869522a5` | `60e00ec354b7afbb02b41b4f0b1768e3f5b71b13a6fcfdeaf184316c1c1b6c7e` |

The wedge source's inverted `box5.dat` channel has 12 LDU width, 32 LDU
length and 5 LDU depth; its two snap centres are 20 LDU apart. A standard
stud has radius 6 and height 4 LDU. The wedge's central `stud3.dat` tube has
radius 4 LDU at the channel midpoint, so the nominal stud and tube are tangent
at each receiver; channel end clearance is also nominally tangent. The 24307
root applies an X reflection to that same underside. These authored dimensions,
the matching conventional plate evidence, and the Shadow author's
[discussion of square antistuds](https://forums.ldraw.org/showthread.php?mode=threaded&pid=49602&tid=23807)
support this deliberately narrow CAD-level contract. They do not establish a
universal square/round rule, real-world clearances, insertion, clutch or strength.
The original `S 6 5` Shadow evidence is preserved; it is not rewritten as `R`.

The wedge polygon prisms now enter the existing collision, support, permission,
protection and independent audit path. Their cells reserve the conservative
filled-cavity polygon; they do not claim exact material occupancy. The authored
inspection/scoring helper applies 24307's `(0.075,0,0)` stud offset before the
existing nominal-footprint rotation, while historical parts are unchanged.
The iterative selection objective itself remains the existing nominal scoring
path; no renderer or exporter was changed. Four-turn tests verify the actual
authored inspection transform and detect omission of the offset.

### Frozen matched fixtures: negative outcomes

Both targets were fixed ideal, mirrored 2 x 2 diagonal quadrilaterals, one plate
high, above two black 3022 plates. Each uses five fixed 160-pixel orthographic
views, a 6 x 6 x 4 allowed grid, protected microcell `(0,0,0)`, part cap 8,
seed `(2,2,1)`, B1 default limits and at most one transaction. The control
enables the preceding five specialised identities; treatment adds both wedges.
The same protocol was run for both handed targets. Candidate records are in
ignored `artifacts/catalog-expansion/milestone-9a/m9a3a-fixture/results.json`.

For **each** target, the control planned 96 candidates (54200: 34, 3039: 22,
3298: 21, 93606: 19), scored 27, and accepted none. Treatment planned 96
(54200: 16, 3039: 8, 3298: 8, 93606: 8, 24299: 28, 24307: 28), scored 28
including 16 wedge proposals, and accepted none. Both stopped at the existing
per-region candidate limit. Every final assembly remained the initial two
3022 plates, and all four independent final audits passed.

All four arms have nominal mean depth loss 0.88673 mm, authored loss 2.34264 mm,
nominal missing/excess silhouette pixels 0/0, and authored missing/excess
pixels 0/352. The authored excess includes studs absent from the ideal target.
Control rejection counts are foundation/removal 38, support unreachable 12,
disconnected replacement 18, existing selection policy 27, and fragmented
replacement 1. Treatment counts are foundation/removal 24, stud clearance 28,
selection policy 28, support unreachable 4, and disconnected replacement 12.
The full 2 x 2 foundation's extra studs create clearance failures for wedge
proposals; the conservative stud boxes can also yield false negatives. These
fixtures therefore do **not** demonstrate selected handedness or improved
fidelity. Targets and starting assemblies were not retuned after the run.

Focused tests additionally exercise exact base contacts at all turns, wrong
alignment, forbidden specialised pairs, source channel dimensions, stud
clearance, material/protection and colour rejection, transaction rollback,
and an independently audited supported replacement on narrower rectangular
stock. The latter is a validation test, not a reconstruction fixture result.

### Reproduction

From repository root in Windows CMD; choose a fresh output directory:

```cmd
cd backend
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_9a3a ..\artifacts\catalog-expansion\milestone-9a\m9a3a-reproduction
.venv\Scripts\python.exe -m pytest -q tests\test_wedge_9a3_geometry.py tests\test_catalogue_9a_sources.py tests\test_specialised_qualification.py tests\test_round_4032_qualification.py tests\test_curved_93606_qualification.py tests\test_part_coordinates.py tests\test_catalogue_specialised_geometry.py tests\test_part_catalogue.py tests\test_mixed_stock_qualification.py tests\test_specialised_reconstruction.py tests\test_iterative_reconstruction.py
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
```

The focused suite passed 333 tests; after final wedge test and diagnostic edits,
the wedge, catalogue, round and curved subset passed 48 tests. Ruff, Ruff
format check and strict mypy passed. All 29 asset and 156 DAT hashes match the
M9A.2 snapshot. M9A.3A changed
`backend/app/conversion/specialised_qualification.py`,
`mixed_stock_qualification.py`, `specialised_reconstruction.py`,
`experimental_assembly.py`, and `iterative_reconstruction.py` in that directory;
`backend/scripts/run_catalogue_milestone_5a.py`,
`backend/scripts/run_catalogue_milestone_9a3a.py`,
`backend/tests/test_wedge_9a3_geometry.py`, `backend/tests/test_catalogue_9a_sources.py`,
`lego_catalogue/README.md`, and this report. No pinned source or asset bytes were modified. No full
regression suite was run.

## M9A.1B: 3941 unreinforced round brick

The unreinforced `3941.dat` now has offline nominal body, occupancy and connector
qualification using the existing 4032 round-body mechanism. **Manufactured
colour and experimental candidate admission remain blocked**: no independently
verified black physical example or variant-specific manufacture record for the
exact unreinforced mould was found in the bounded review. No 3941 reconstruction
comparison was run. The retained record has no verified colour IDs; no colour
gate or candidate whitelist was bypassed.

### Source and mechanical scope

The [official source](https://library.ldraw.org/parts/7375) and pinned local root
reference `s/3941s01.dat` by identity transform. The independently retrieved
[Shadow subpart](https://github.com/RolandMelkert/LDCadShadowLibrary/blob/9b1131fb1991f8c0bfc072325e4e12f6271aba35/parts/s/3941s01.dat)
at commit `9b1131fb1991f8c0bfc072325e4e12f6271aba35`, Git blob
`4959b417761635f5a5d54d7efa5ce6f05eb9b903`, SHA-256
`a860b14e03e9666491fcb45a01f67343004c44c687b90cd8119ea015324aa0ff`,
records the four conventional female `R 6 4` receivers; its history records
the 2026-01-08 move into the subpart. The record is by LDCad Shadow Library /
Roland Melkert, CC BY-SA 4.0. Its exact bytes are in ignored `m9a1b-shadow/`.

With source origin `(1,1,3)`, the independent grid maps to four lower positions
`(0.5,0.5,0)`, `(0.5,1.5,0)`, `(1.5,0.5,0)`, `(1.5,1.5,0)`; the source's
`stug10-2x2.dat` provides the corresponding four upper studs at Z=3. Only upright
quarter turns and reviewed rectangular-stock mating are in scope; specialised
pairs, axle-hole and barrel attachments are not enabled. This is nominal CAD
evidence, not evidence of physical clutch, strength or insertion.

The body is 2 x 2 studs by three plates. The existing three-prism circumscribed
octagon uses an axis radius of 1.00006 studs. The nominal source radius is 1
stud; the source's maximum axis extent is 1.0000252455 studs about its nominal
centre, and its maximum absolute-coordinate sum is 1.4142 studs. The actual
source and rebased asset body vertices satisfy all octagon inequalities. Its
maximum radial excess relative to the nominal circle is approximately 0.660 mm.
The rebased visual asset's nominal source-frame minimum is approximately
`(-0.0000252455,-0.0000252455,0)` studs/plates; both source and rebased body
are contained. This small visual offset is documented but no renderer or
authored-scoring path was changed. The conservative collision and permission
envelope fills internal cavities and the axle hole; its cells are not a claim of
exact material occupancy and may cause false-negative clearance or permissions.

### Colour review and results

[BrickLink](https://www.bricklink.com/v2/catalog/catalogitem.page?ccName=394126&id=756&idColor=11)
identifies element 394126 as black under the broader 3941 catalogue identity,
but groups underside variants. A [digital model parts list](https://static1.squarespace.com/static/51967abae4b0fe8d0161031f/t/67e2bf8ad8ccec2334f4d5b5/1742913446146/BrickNerd%2BMicroscope%2BInstructions.pdf)
also labels LDraw 3941 as black; that is not an element-specific underside
photograph or independent physical mould verification. Neither establishes
black manufacture of the exact unreinforced mould under the requested policy.
No statement is made about actual availability or other colours.

Focused tests cover source/asset containment and bounds, source grid and stud
coordinates, all four connector and coverage rotations, rectangular support,
misalignment, specialised/axle restrictions, body/stud collision, protected
volume, invalid poses and the unchanged colour/candidate admission gates. The
colour gate prevents using 3941 in the experimental assembly, so 3941-specific
material-permission, transaction-rollback, final-assembly audit and matched
reconstruction tests were not run. `m9a1b-mechanics/mechanics.json` records
actual offline nominal prisms, cells and interfaces; it is not fixture evidence.

The previous round and curved regression fixtures were run in the focused
suite. The earlier wedge comparisons were rerun without retuning: both targets
and both arms retained their original negative outcomes, rejection counts,
metrics and independent audits. Machine-readable output is under ignored
`m9a1b-wedge-control/`. All 29 authored assets and 156 DAT files matched the
M9A.2 snapshot. The focused suite passed 340 tests; the final 3941-specific
rotation checks passed seven tests. Ruff, Ruff format check and strict mypy
passed. No full regression suite was run.

From repository root in Windows CMD, using a fresh output directory:

```cmd
cd backend
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_9a3a ..\artifacts\catalog-expansion\milestone-9a\m9a1b-wedge-reproduction
.venv\Scripts\python.exe -m pytest -q tests\test_round_3941_qualification.py tests\test_round_4032_qualification.py tests\test_curved_93606_qualification.py tests\test_wedge_9a3_geometry.py tests\test_catalogue_9a_sources.py tests\test_specialised_qualification.py tests\test_mixed_stock_qualification.py tests\test_specialised_reconstruction.py tests\test_iterative_reconstruction.py tests\test_part_coordinates.py tests\test_part_catalogue.py tests\test_catalogue_specialised_geometry.py
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
```

M9A.1B changed `backend/app/conversion/specialised_qualification.py`,
`backend/tests/test_round_3941_qualification.py` and this report. Earlier
uncommitted work and all source assets remain intact. The remaining blocker is
exact-mould colour evidence; the next batch-closure task need not repeat this
bounded review.

## M9A.4A: canonical visual offsets and browser rendering

The five new assets now render through the existing reviewed browser registry only
for `canonical-upright-v1` placements. The existing unmarked fixture and its
historical transforms remain unchanged. Visual support does not change mechanical
admission, colour evidence, sourcing or production fitter eligibility. In particular,
3941 remains blocked from experimental admission by the colour gate.

The checked-in `reviewed_visual_offsets.json` is the shared local correction in
studs, studs and plates. It is consumed by the backend inspection paths and the
catalogue-derived Vite registry. It translates rebased JSON vertices into the
reviewed source frame before a quarter turn; rotation uses the nominal catalogue
footprint, followed by the placement anchor. Existing identities retain zero
correction and their previous transforms. Raw LDraw export is unchanged.

| Canonical ID | Exact source | Local offset |
| --- | --- | --- |
| 4032 | 4032a | (-0.0000262815, -0.0000262815, 0) |
| 93606 | 93606 | (0, 0, 0) |
| 24299 | 24299 | (0, 0, 0) |
| 24307 | 24307 | (0.075, 0, 0) |
| 3941 | 3941 | (-0.0000252455, -0.0000252455, 0) |

The source hierarchy was independently flattened and transformed using the
reviewed source origin. The minimum of those source vertices gave each offset
above. Maximum per-coordinate differences between source vertices and corrected
authored JSON vertices were respectively 0.000000486, 0.000000500,
approximately 0, approximately 0 and 0.000000491 studs/plates, attributable to
the importer's six-decimal rebasing. Source vertex order and triangle indices are
preserved. Tests check every vertex at all four turns and a nonzero anchor, rather
than replacing the round, curved or wedge geometry with boxes. The browser's
axis swap reflects winding as before; the tests preserve the authored indices and
verify the transformed coordinates. The renderer still uses double-sided material.

The 13-identity registry retains at most 60 shared geometries: four turns for
each identity, with four additional historical entries for each of 3001 and
4286. Cache ownership and disposal are unchanged. The new fixture rows show all
five identities at four turns. Red 3941 is explicitly illustrative, and the
fixture is neither an accepted reconstruction nor a mechanically validated
assembly. The development server reported startup, but a separate local request
could not connect; no manual browser inspection is claimed. Start it locally and
open `http://127.0.0.1:5173/dev/visual-fixture.html` for optional inspection.

The focused backend selection passed **184 tests**, followed by **34** existing
inspection and refinement tests. The selected frontend
rendering, registry, thumbnail, inventory and instruction tests passed **111
tests** across seven files. Ruff check and format check, strict mypy (170 source
files), frontend lint, production build and `git diff --check` passed. The build
reported its existing runtime-config and large-chunk warnings. The output has
only `index.html` as an HTML entry and contains no fixture text or page. All 29
authored JSON and 156 DAT hashes matched the M9A.2 snapshot. Fitter order and
new-identity admission checks passed in the focused tests. The frontend Docker
copy list and CI frontend change filter now include the shared metadata; neither
Docker build nor the full regression suite was run in this slice.

M9A.4A changed `backend/app/conversion/part_coordinates.py`,
`reviewed_visual_offsets.json`, `specialised_qualification.py`, `v8_outputs.py`,
`v8_inspection.py`, `backend/scripts/run_catalogue_milestone_5a.py`,
`backend/tests/test_catalogue_9a_sources.py`, `backend/tests/test_part_geometry.py`,
`frontend/vite.config.ts`, `frontend/src/types/reviewedGeometry.d.ts`,
`frontend/src/legoRenderGeometry.ts`, `frontend/src/legoRenderGeometry.test.ts`,
`frontend/src/reviewedGeometryRegistry.test.ts`, `frontend/dev/visual-fixture.tsx`,
`frontend/Dockerfile`, `.github/workflows/ci.yml`, and this report. Other existing
uncommitted M8A/M9A changes remain separate.

From the repository root in Windows CMD:

```cmd
cd backend
.venv\Scripts\python.exe -m pytest -q tests\test_catalogue_9a_sources.py tests\test_part_coordinates.py tests\test_wedge_9a3_geometry.py tests\test_part_geometry.py tests\test_ldraw_importer.py tests\test_experimental_artifact.py tests\test_catalogue_specialised_geometry.py tests\test_round_4032_qualification.py tests\test_round_3941_qualification.py tests\test_curved_93606_qualification.py tests\test_part_catalogue.py tests\test_specialised_reconstruction.py
.venv\Scripts\python.exe -m pytest -q tests\test_geometry_first_v8.py tests\test_v83_refinement.py
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
cd ..\frontend
npm run test -- --run src/legoRenderGeometry.test.ts src/reviewedGeometryRegistry.test.ts src/components/LegoPartThumbnail.test.tsx src/legoDownstreamCompatibility.test.ts src/legoBuildInstructions.test.ts src/legoPartsList.test.ts src/components/PartThumbnailLists.test.tsx
npm run lint
npm run build
npm run dev -- --host 127.0.0.1
```

To repeat the hash comparison from the repository root:

```cmd
backend\.venv\Scripts\python.exe -c "import json,hashlib,pathlib; r=pathlib.Path('.'); f=json.loads((r/'artifacts/catalog-expansion/milestone-9a/m9a2-fixture/source-hashes.json').read_text())['files']; bad=[x['path'] for x in f if hashlib.sha256((r/x['path']).read_bytes()).hexdigest()!=x['sha256']]; print('entries:',len(f),'mismatches:',bad); assert len(f)==185 and not bad"
git diff --check
```

## M9A.4B: canonical export and batch closure

The existing canonical LDraw and GLB exporters now include 4032/4032a, 93606,
24299 and 24307. The GLB writer applies the shared visual offset before the
nominal-footprint rotation; LDraw uses the raw-source origin with no rebase
correction. The existing 3e-8 m GLB and 1e-8 LDU LDraw readback tolerances are
unchanged. The 93606 Z-long mapping has a reflected LDraw basis: the pinned
source's reflected width vertices, triangle centroids and edge midpoints were
compared against the source surface, rather than treating reflection as a
rotation. GLB reverses winding for that basis. Wedge sources remain distinct.
3941 is not in the export allowlist.

Geometry-only export does not establish a manufactured pair or a valid assembly.
For the two saved M9A treatment fixtures, `export_m9a_fixture.py` requires the
frozen result hash, recorded accepted transaction and final audit, reviewed
part/colour and source identity, then independently rebuilds and audits the
saved final placements. When exporter provenance identifies this fixture format,
the exporter repeats the audit and requires the artifact and provenance to match
the result. The original synthetic target has no separately recorded hash:
the artifact source hash here identifies the saved result, not the target mesh.
No historical exporter colour semantics were changed.

The coordinate fixture contains 16 placements, four per identity, at four turns
and nonzero anchors. Independent file readback found 16 LDraw records and GLB
nodes, four geometries, maximum LDraw error 5.684342e-14 LDU, maximum GLB source
error and LDraw/GLB difference 3.857747e-9 m. Bounds in metres were
`[[0.0159997869,0.0128,-0.1760000015],[0.1760000008,0.0224000005,-0.0239997897]]`.
This is a coordinate fixture, not a validated assembly. Corruption tests reject
missing and wrongly rotated 24307 offsets, source/handedness substitutions,
invalid poses, count changes and unreviewed accepted-fixture colours.

| Evidence | LDraw SHA-256 | GLB SHA-256 | Max GLB / LDraw difference (m) |
| --- | --- | --- | --- |
| Coordinate fixture | `95d41fbdff29b2f200ede62a1e8541e81d70599965b27407a972c2c52024538c` | `485566f248e6b6344b19732ea3bad03b3dbdd3bad02639906cb322c1121a227d` | 3.857747e-9 |
| 4032 accepted | `2e3e32ff28afb005e9577eac7ded1db7ca028debff6081c38ceb98fd02dcdbab` | `3e5f96090b9e7b572c333cac8ee627a7a18a83a97e4718947a7011496c4645a2` | 3.857747e-9 |
| 93606 accepted | `89c74b612491a2e5c443646b33840603e904becc52ba30fc41bbe7e8cf11d8a5` | `ca84cf51ee0a6d44d8bd3f698de8ba76d3609ddaf28f11ff590864753cd13e25` | 2.919698e-9 |

The 4032 result hash is `8afd0d715a4e4ecd38c0c2a58b01cdc56b0ac153de1249c3df4db69b1b5c4b83`;
the 93606 result hash is `f2a010c6072445c7ebb3b74ce86493e2446e8475b5c03c030789a740f9b37077`.
Both recorded and fresh final audits passed. Ordered poses reconcile as follows:

| Result | Ordered canonical poses (ID, colour, anchor, turn) | Inventory / instructions / sourcing / LDraw / GLB |
| --- | --- | --- |
| 4032 | 3022 yellow (2,2,0) 0; 4032 yellow (2,2,1) 0 | 2 / indices 0,1 / 2 eligible / 2 records / 2 nodes |
| 93606 | 3022 black (1,2,0) 0; 93606 black (1,2,1) 0 | 2 / indices 0,1 / 2 eligible / 2 records / 2 nodes |

Each inventory group has quantity one. 4032 uses LDraw `4032a` but BrickLink
`4032`, colour 3; black 93606 uses BrickLink colour 11. These tests use the
actual frontend parser, inventory and layer-guide consumers, and the existing
offline sourcing consumer. Layer order is not a physically verified build
sequence. The two wedge identities appear only in the coordinate fixture here;
their frozen reconstruction comparisons selected neither wedge. The 93606
fixture's arc coefficient was adjusted during development, so it is not an
untouched holdout. Earlier machine-readable results and metrics remain intact.

### Consolidated capability matrix

Every row has authentic authored geometry. `auth` is reviewed canonical browser
mesh, `rect` a rectangular fallback, and `wire` the specialised fallback. `H`
denotes historical browser handling; `legacy` retains its old transform. `M`
is scoped nominal mechanical review, `A` experimental assembly stock, `N` new
specialised candidate, `Sel` observed automatic new-part selection (`syn` is
synthetic; `real` is the saved Duck), `C` reviewed central colours (`set` means
the per-part set in the catalogue; V8.3 supplement evidence remains separate),
`I` generic canonical inventory/layer support, `S` offline sourcing subject to
exact reviewed colour and metadata, `E` both canonical exporters, and `P`
production fitter. `R` denotes restricted retained stock, not a new candidate.
Inventory and layer support are representational and do not prove mechanics.

| ID | Browser C / H | M | A | N | Sel | C | I | S | LDraw | GLB | P |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 11477 | auth / wire | R | R | no | — | set | yes | conditional | yes | yes | no |
| 15068 | wire / wire | no | no | no | — | set | yes | conditional | no | no | no |
| 24299 | auth / wire | yes | yes | yes | no | black | yes | black | yes | yes | no |
| 24307 | auth / wire | yes | yes | yes | no | black | yes | black | yes | yes | no |
| 3001 | auth / legacy | yes | yes | no | historical | set | yes | conditional | yes | yes | yes |
| 3002 | rect / rect | yes | yes | no | historical | set | yes | conditional | yes | yes | yes |
| 3003 | rect / rect | yes | yes | no | historical | set | yes | conditional | yes | yes | yes |
| 3004 | rect / rect | yes | yes | no | historical | set | yes | conditional | yes | yes | yes |
| 3005 | rect / rect | yes | yes | no | historical | set | yes | conditional | yes | yes | yes |
| 3010 | rect / rect | yes | yes | no | historical | set | yes | conditional | yes | yes | yes |
| 3020 | rect / rect | yes | yes | no | historical | set | yes | conditional | yes | yes | yes |
| 3021 | rect / rect | yes | yes | no | historical | set | yes | conditional | yes | yes | yes |
| 3022 | rect / rect | yes | yes | no | historical | set | yes | conditional | yes | yes | yes |
| 3023 | rect / rect | yes | yes | no | historical | set | yes | conditional | yes | yes | yes |
| 3024 | rect / rect | yes | yes | no | historical | set | yes | conditional | yes | yes | yes |
| 3039 | auth / auth | yes | yes | yes | syn, real | set | yes | conditional | yes | yes | no |
| 3040b | auth / wire | R | R | no | historical | set | yes | conditional | yes | yes | no |
| 3298 | auth / auth | yes | yes | yes | syn | set | yes | conditional | yes | yes | no |
| 3622 | rect / rect | yes | yes | no | historical | set | yes | conditional | yes | yes | yes |
| 3623 | rect / rect | yes | yes | no | historical | set | yes | conditional | yes | yes | yes |
| 3710 | rect / rect | yes | yes | no | historical | set | yes | conditional | yes | yes | yes |
| 3941 | auth / wire | yes | no | no | no | none | yes | no | no | no | no |
| 4032 | auth / wire | yes | yes | yes | syn | yellow | yes | yellow | yes | yes | no |
| 41769 | wire / wire | no | no | no | — | set | yes | conditional | no | no | no |
| 41770 | wire / wire | no | no | no | — | set | yes | conditional | no | no | no |
| 4286 | auth / legacy | R | R | no | historical | set | yes | conditional | yes | yes | yes |
| 50950 | auth / auth | no | no | no | — | set | yes | conditional | no | no | no |
| 54200 | auth / auth | yes | yes | yes | syn | set | yes | conditional | yes | yes | no |
| 93606 | auth / wire | yes | yes | yes | syn | black | yes | black | yes | yes | no |

Nominal review is scoped to this experimental contract; historical V8.4
handling of 15068 and separate historical wedge research do not grant current
assembly admission. The matrix's 25 nominal, 24 assembly and 24 export counts
include restricted retained stock. Geometry-only exports are not sourcing
approval, and none of these paths claims market availability or physical strength.

### Preservation and next evaluation

All 29 asset and 156 DAT hashes match the M9A.2 snapshot. Eight V4 and twelve
V8.4 captures matched their reference bytes. M6A.1 matches its preserved result
excluding `runtimeSeconds`. M5A matches after excluding `runtimeSeconds` except
that the 50950 rejection message now says “Only explicitly reviewed specialised
parts may be admitted.” instead of naming the former three candidates; rejection,
poses, metrics and outcomes are unchanged. No expected output was edited.

The frozen Duck/Mansion B1 uses black for new candidates and the original
`54200, 3039, 3298` admission, with retained mixed stock and existing work caps.
Candidate configurations for a future matched M9B are: original stock; original
plus black 93606; original plus black 24299 and 24307; and original plus all
three black additions. These are proposed admission sets, not already executed
real-model runs or switches in the frozen runner. 4032 is geometrically admitted
but yellow-only, so it cannot participate as a black candidate under the unchanged
policy; 3941 has no verified colour and remains excluded. No M9B run was made.

Focused export, adapter, sourcing, catalogue and V8 tests passed **156 tests**;
the frontend inventory/instruction selection passed **51 tests**, plus the two
actual saved-fixture consumer runs. Ruff, format check, strict mypy, frontend lint
and build, and `git diff --check` passed. The existing build warnings remain.
No full regression or Docker build was run. Readback is local and does not claim
Studio or other external application compatibility.

Evidence is under fresh ignored `artifacts/catalog-expansion/milestone-9a/m9a4b-*`
directories. M9A.4B changed `backend/app/conversion/v8_outputs.py`,
`backend/app/conversion/v8_inspection.py`, `backend/scripts/export_canonical_ldraw.py`,
`backend/scripts/export_canonical_glb.py`, `backend/scripts/export_m9a_fixture.py`,
`backend/tests/test_canonical_ldraw_export.py`, `backend/tests/test_canonical_glb_export.py`,
`backend/tests/test_m9a_fixture_export.py`, `frontend/src/m9aDownstream.test.ts`,
this report and `docs/architecture/expanded-lego-catalogue-plan.md`.

### Reproduction and staging boundaries

From repository root in Windows CMD, choose fresh `NEW-*` output directories.
The two saved result paths are local synthetic evidence. The frontend test writes
inventory, instruction and reconciliation files into the corresponding adapter
directory and refuses to overwrite them.

```cmd
cd backend
.venv\Scripts\python.exe -m scripts.export_canonical_ldraw ..\artifacts\catalog-expansion\milestone-9a\NEW-coordinate-ldraw --expanded-fixture
.venv\Scripts\python.exe -m scripts.export_canonical_glb ..\artifacts\catalog-expansion\milestone-9a\NEW-coordinate-glb --expanded-fixture --ldraw ..\artifacts\catalog-expansion\milestone-9a\NEW-coordinate-ldraw\fixture.ldr
.venv\Scripts\python.exe -m scripts.export_m9a_fixture ..\artifacts\catalog-expansion\milestone-9a\m9a1a-fixture\results.json ..\artifacts\catalog-expansion\milestone-9a\NEW-4032 --part 4032
.venv\Scripts\python.exe -m scripts.export_m9a_fixture ..\artifacts\catalog-expansion\milestone-9a\m9a2-final\results.json ..\artifacts\catalog-expansion\milestone-9a\NEW-93606 --part 93606
.venv\Scripts\python.exe -m scripts.export_canonical_ldraw ..\artifacts\catalog-expansion\milestone-9a\NEW-4032-ldraw --artifact ..\artifacts\catalog-expansion\milestone-9a\NEW-4032\canonical-artifact.json --provenance ..\artifacts\catalog-expansion\milestone-9a\NEW-4032\provenance.json --result ..\artifacts\catalog-expansion\milestone-9a\m9a1a-fixture\results.json
.venv\Scripts\python.exe -m scripts.export_canonical_glb ..\artifacts\catalog-expansion\milestone-9a\NEW-4032-glb --artifact ..\artifacts\catalog-expansion\milestone-9a\NEW-4032\canonical-artifact.json --provenance ..\artifacts\catalog-expansion\milestone-9a\NEW-4032\provenance.json --result ..\artifacts\catalog-expansion\milestone-9a\m9a1a-fixture\results.json --ldraw ..\artifacts\catalog-expansion\milestone-9a\NEW-4032-ldraw\duck.ldr
.venv\Scripts\python.exe -m scripts.export_canonical_ldraw ..\artifacts\catalog-expansion\milestone-9a\NEW-93606-ldraw --artifact ..\artifacts\catalog-expansion\milestone-9a\NEW-93606\canonical-artifact.json --provenance ..\artifacts\catalog-expansion\milestone-9a\NEW-93606\provenance.json --result ..\artifacts\catalog-expansion\milestone-9a\m9a2-final\results.json
.venv\Scripts\python.exe -m scripts.export_canonical_glb ..\artifacts\catalog-expansion\milestone-9a\NEW-93606-glb --artifact ..\artifacts\catalog-expansion\milestone-9a\NEW-93606\canonical-artifact.json --provenance ..\artifacts\catalog-expansion\milestone-9a\NEW-93606\provenance.json --result ..\artifacts\catalog-expansion\milestone-9a\m9a2-final\results.json --ldraw ..\artifacts\catalog-expansion\milestone-9a\NEW-93606-ldraw\duck.ldr
.venv\Scripts\python.exe -m pytest -q tests\test_m9a_fixture_export.py tests\test_canonical_ldraw_export.py tests\test_canonical_glb_export.py tests\test_experimental_artifact.py tests\test_offline_sourcing.py tests\test_catalogue_9a_sources.py tests\test_part_coordinates.py tests\test_part_catalogue.py tests\test_v84_reconstruction.py tests\test_v83_refinement.py
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
.venv\Scripts\python.exe -m scripts.capture_catalogue_parity --backend-root . --scope v4 --output-dir ..\artifacts\catalog-expansion\milestone-9a\NEW-v4 --compare-dir ..\artifacts\catalog-expansion\milestone-6a1\before-v4
.venv\Scripts\python.exe -m scripts.capture_catalogue_parity --backend-root . --scope v84 --output-dir ..\artifacts\catalog-expansion\milestone-9a\NEW-v84 --compare-dir ..\artifacts\catalog-expansion\milestone-6a1\before-v84
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_5a --output-dir ..\artifacts\catalog-expansion\milestone-9a\NEW-m5a
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a1 --output-dir ..\artifacts\catalog-expansion\milestone-9a\NEW-m6a1
cd ..\frontend
set M9A_FIXTURE_SOURCE=../artifacts/catalog-expansion/milestone-9a/m9a1a-fixture/results.json
set M9A_FIXTURE_OUTPUT=../artifacts/catalog-expansion/milestone-9a/NEW-4032
npm run test -- --run src/m9aDownstream.test.ts
set M9A_FIXTURE_SOURCE=../artifacts/catalog-expansion/milestone-9a/m9a2-final/results.json
set M9A_FIXTURE_OUTPUT=../artifacts/catalog-expansion/milestone-9a/NEW-93606
npm run test -- --run src/m9aDownstream.test.ts
set M9A_FIXTURE_SOURCE=
set M9A_FIXTURE_OUTPUT=
npm run test -- --run src/legoDownstreamCompatibility.test.ts src/legoPartsList.test.ts src/legoBuildInstructions.test.ts
npm run lint
npm run build
cd ..\backend
.venv\Scripts\python.exe -m scripts.export_offline_sourcing ..\artifacts\catalog-expansion\milestone-9a\NEW-4032\inventory.json ..\artifacts\catalog-expansion\milestone-9a\NEW-4032-sourcing
.venv\Scripts\python.exe -m scripts.export_offline_sourcing ..\artifacts\catalog-expansion\milestone-9a\NEW-93606\inventory.json ..\artifacts\catalog-expansion\milestone-9a\NEW-93606-sourcing
cd ..
git diff --check
```

The M9A.4A section contains the snapshot hash command. For human review only,
the following are cumulative staging lists against `9d71bc0`; they were not
executed. M8A consists of exactly:

```cmd
git add backend/scripts/run_catalogue_milestone_8a.py backend/tests/test_catalogue_8a_depth.py docs/testing/expanded-lego-catalogue-milestone-8a.md
```

M9A includes all the following paths, including shared files whose earlier
changes must remain together:

```cmd
git add .github/workflows/ci.yml docs/architecture/expanded-lego-catalogue-plan.md docs/testing/expanded-lego-catalogue-milestone-9a.md lego_catalogue/README.md lego_catalogue/parts.json
git add backend/app/conversion/experimental_assembly.py backend/app/conversion/generated_part_catalogue.json backend/app/conversion/iterative_reconstruction.py backend/app/conversion/mixed_stock_qualification.py backend/app/conversion/part_coordinates.py backend/app/conversion/reviewed_visual_offsets.json backend/app/conversion/specialised_qualification.py backend/app/conversion/specialised_reconstruction.py backend/app/conversion/v8_inspection.py backend/app/conversion/v8_outputs.py
git add backend/app/conversion/part_geometry_assets/24299.json backend/app/conversion/part_geometry_assets/24307.json backend/app/conversion/part_geometry_assets/3941.json backend/app/conversion/part_geometry_assets/4032.json backend/app/conversion/part_geometry_assets/93606.json
git add backend/scripts/export_canonical_glb.py backend/scripts/export_canonical_ldraw.py backend/scripts/export_m9a_fixture.py backend/scripts/run_catalogue_milestone_5a.py backend/scripts/run_catalogue_milestone_9a1a.py backend/scripts/run_catalogue_milestone_9a2.py backend/scripts/run_catalogue_milestone_9a3a.py
git add backend/tests/test_canonical_glb_export.py backend/tests/test_canonical_ldraw_export.py backend/tests/test_catalogue_9a_sources.py backend/tests/test_catalogue_specialised_geometry.py backend/tests/test_curved_93606_qualification.py backend/tests/test_m9a_fixture_export.py backend/tests/test_offline_sourcing.py backend/tests/test_part_catalogue.py backend/tests/test_part_geometry.py backend/tests/test_round_3941_qualification.py backend/tests/test_round_4032_qualification.py backend/tests/test_specialised_qualification.py backend/tests/test_wedge_9a3_geometry.py
git add frontend/Dockerfile frontend/dev/visual-fixture.tsx frontend/src/legoRenderGeometry.test.ts frontend/src/legoRenderGeometry.ts frontend/src/m9aDownstream.test.ts frontend/src/reviewedGeometryRegistry.test.ts frontend/src/types/reviewedGeometry.d.ts frontend/vite.config.ts
git add part_geometry/ldraw_source/p/1-4chrd.dat part_geometry/ldraw_source/p/3-16tndis.dat part_geometry/ldraw_source/p/3-4cyli.dat part_geometry/ldraw_source/p/3-4disc.dat part_geometry/ldraw_source/p/3-4edge.dat part_geometry/ldraw_source/p/4-4cylo.dat part_geometry/ldraw_source/p/4-4ndis.dat part_geometry/ldraw_source/p/4-4ring1.dat
git add part_geometry/ldraw_source/p/48/1-12chrd.dat part_geometry/ldraw_source/p/48/1-12cyli.dat part_geometry/ldraw_source/p/48/1-12edge.dat part_geometry/ldraw_source/p/axl5ho10.dat part_geometry/ldraw_source/p/axl5hol8.dat part_geometry/ldraw_source/p/axl5hol9.dat part_geometry/ldraw_source/p/axlehol2.dat part_geometry/ldraw_source/p/axlehol3.dat part_geometry/ldraw_source/p/axlehole.dat part_geometry/ldraw_source/p/box5-4a.dat part_geometry/ldraw_source/p/stud10.dat part_geometry/ldraw_source/p/stug10-2x2.dat
git add part_geometry/ldraw_source/parts/24299.dat part_geometry/ldraw_source/parts/24307.dat part_geometry/ldraw_source/parts/3941.dat part_geometry/ldraw_source/parts/4032a.dat part_geometry/ldraw_source/parts/93606.dat part_geometry/ldraw_source/parts/s/24299s01.dat part_geometry/ldraw_source/parts/s/3941s01.dat part_geometry/ldraw_source/parts/s/4032s01.dat part_geometry/ldraw_source/parts/s/51739s01.dat part_geometry/ldraw_source/parts/s/93606s01.dat
```

These lists exclude ignored evidence, generated exports and screenshots, private
inputs, and the unrelated pre-existing untracked file. They do not stage or
commit anything.
