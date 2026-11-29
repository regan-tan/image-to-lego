# V8.8 physical-placement feasibility

V8.8 reproduced the V8.7 assembly in exact physical poses and verified an
offline half-stud construction using an authentic 15573 jumper. The regional
trial found no legal half-stud proposal in the sampled high-error regions.
V8.7 remains the selected bust. Principal refinement, new bust renders and
the associated cutaway and comparison sheets were gated on regional results.

## Stage A · frozen migration

The source matched SHA-256
`498b297b44ba6b4fce1547454290be06d2cd6ea977e46c266ba2c7d4f00f4456`.
The original +Y-up GLB, 64 × 64 × 160 subject grid, 512 mm physical width,
head ROI, camera definitions, raster settings and V8.6/V8.7 masks were
reused. The two foundation plate levels lift the subject by 16 LDU
(6.4 mm) for canonical export. Each of the 599 foundation placement rows
matched V8.6, including colour and orientation.

The canonical baseline SHA-256 values matched the saved V8.7 export
audit. V8.6 is
`28469f72e3a1f76f74724687906bf52a810926cd9db1d65557d0623b4030b94c`
and V8.7 is
`0d5e0ec9734e9625540a78dd3d40269aab633ebe91b059d1154bdf5910c1bb0f`.

The adapter reproduced all 7,498 saved LDraw type-1 rows, including the
`3023` catalogue to `3023b.dat` export alias, and all 122 part-colour
inventory rows. The transformed nominal evaluator vertices differed by
at most 2.85 × 10⁻¹⁴ mm. The authored LDraw vertex locations for all 16 used
part IDs matched their legacy visual assets within 0.00002 LDU. This
comparison checks vertex locations and bounds. The synthetic export below
also checks the actual exported triangles after decoding the type-1
transforms independently of the pose object.

The independent connector-coordinate rebuild recovered 10,223 part-to-part
edges, including 880 subject-to-foundation edges. The existing foundation
validator rebuilt one supported, grounded component and reproduced the
saved 46,017 occupied cells. The unchanged checkpoint has 6,899 subject
parts, 599 foundation parts, 2,502 remaining parts, ten `3040b` slopes
and one `11477` curved slope. It retains 67,603 of 67,605 intentional
cavity cells, with zero historical protected cells occupied. The saved
V8.7 refinement recovered 57 earlier-unoccupied historical observed cells.
Coverage acceptance remains incomplete with 1,767 missing shell cells
(592 in the head), 128 missing reinforcement cells, and 290 missing
observed head cells within the historical target.

The saved boundary archive contains 28,504 indexed cells, of which 27,865
have a valid surface sample. Of the 27,410 exact crossing cells, 8,129
are absent from the historical observed mask. The historical mask contains
19,281 observed cells, 9,660 outside the permitted target. Among the 2,369
excluded head cells, 2,326 have coherent crossing and visibility evidence.
The archive marks all rows as inside/outside unknown. Strict protection
was applied throughout, with zero experimental permission.

| Frozen metric | V8.6 | V8.7 and retained selection |
| --- | ---: | ---: |
| Full normalized depth loss | 1.181959806884% | 1.173422755757% |
| Head normalized depth loss | 0.789503751032% | 0.755954028133% |
| Full physical depth loss (mm·rays) | 1,818,117.792290 | 1,805,267.289074 |
| Head physical depth loss (mm·rays) | 1,312,832.373417 | 1,262,548.860628 |
| Head silhouette IoU | 0.965266351150 | 0.968786672876 |
| Head shared-ray mean absolute depth error (mm) | 3.685004629467 | 3.573190167489 |
| Head visible-surface symmetric P95 (mm) | 5.779472343403 | 5.570045167521 |
| Head mean CIEDE2000 | 9.943653492638 | 9.967741710699 |
| Head front mean normal discrepancy (degrees) | 45.533729719457 | 45.564808505001 |
| Head side mean normal discrepancy (degrees) | 34.639969735893 | 35.000513647496 |
| Head missing rays | 7,728 | 6,260 |
| Head excess rays | 4,306 | 4,494 |

The saved full-precision metric files contain all views and stages. The
runner recomputes V8.7 summaries and per-camera normal errors using
absolute and relative tolerances of 10⁻⁷. It copies the frozen metrics
for reference. The V8.8 fixture has no bust fidelity or colour score.

## Stage B · authentic jumper fixture

The fixture places a black 15573 jumper on a standard 1 × 2 plate and a
black 3024 cap on the jumper. The two underside interfaces are centred
at local (10, 10, 0) and (30, 10, 0) LDU, and the upper stud is at
(20, 10, 8) LDU. Nominal clearance was checked on four authored LDraw
wall sections through both jumper receiver cavities and the cap receiver.
All sections had open centres and 6 LDU radial clearance. The authentic open stud extends
4 LDU above its mating plane. The registry admits only black for this
fixture, corresponding to LEGO element 6092587 for the jumper. The exact
mould and geometry provenance are published by LDraw and the colour is
listed in LEGO’s parts catalogue. [Official LDraw 15573](https://library.ldraw.org/parts/904) · [LEGO parts for set 21067](https://www.lego.com/en-gb/pick-and-build/pick-a-brick?appearsIn=21067)

The exact cap translation is (10, 0, 16) LDU, offset 4 mm horizontally.
The validator found three exact engagements forming two edges in one
anchored component. Six coarse cells intersect positive nominal body
volume, five contain a body at their centres, and four are fully filled.
The reviewed box volume sums to 16,000 LDU³ and excludes the stud
engagement volume. The validator used six spatial buckets and three
body/stud queries. The geometry audit decoded three type-1 placements and
468 authentic triangles in the GLB, with zero visual proxies. The PNG uses
monochrome shading for inspection. The GLB stores the verified black.

Tests cover exact alignment, rotation of connector directions, improper
rotations, shared coarse buckets with disjoint interiors, positive-volume
collision, protected-space rejection, missing support and operation limits.
Stud clearance uses conservative envelopes except at explicitly mated
interfaces. The section test measures published nominal geometry.
Physical clutch, load-bearing strength, stability and assembly sequence
remain unevaluated. LDraw publishes 87087 side-stud geometry. A side
engagement and anchoring rule was outside the verified fixture scope.
[Official LDraw 87087](https://library.ldraw.org/parts/13106)

## Stage C · regional trial

Each arm used the same 24 V8.7 ray-ranking seeds on the frozen subject.
Every trial is read-only. The per-seed limits are 96 generated options and
three expensive local depth evaluations, with space reserved for four
half-stud alternatives on missing-shell seeds. The first arm uses the
existing first-qualified order. The second sorts the same upright candidate
repertoire before spending its ray budget. The third adds a paired
jumper-and-cap alternative anchored to existing paired studs. It also
checks for a same-footprint 3023 swap that preserves the lower
engagements and leaves upper attachments intact. Ties retain deterministic
generation order.

The cheap score sums mean sampled source-to-primary distance and mean
primary triangle-centroid-to-sample distance in mm. It adds
`2 mm × (1 + normal dispersion) × mean(1 − alignment cosine)` and
`0.25 mm × (support pieces + additional pieces)`. Normal dispersion is
`1 − length(mean source normal)`. This orders work using local geometry,
with smaller values preferred. The frozen acceptance rules retain a
three-changed-ray minimum, positive summed capped gain of at least
1 mm·ray, per-region capped and physical depth non-regression within
10⁻⁶ mm·rays, and zero allowed increase in missing rays. Actual ray reports
include excess rays. Accepted candidates are compared by
`(full capped gain + 3 × head capped gain) / max(1, additional pieces)`.
The principal stage requires a half-stud alternative that passes those
gates and beats the ranked upright arm on its matched seed.

| Arm | Generated | Mechanical and material pass | Ray trials | Frozen-gate pass | Best weighted gain per part |
| --- | ---: | ---: | ---: | ---: | ---: |
| V8.7 order | 519 | 15 | 8 | 4 | 3,074.643431 |
| Ranked upright | 519 | 15 | 8 | 4 | 3,074.643431 |
| Ranked upright plus half stud | 567 | 15 | 8 | 4 | 3,074.643431 |

Forty of the 48 offset proposals failed strict protection. Eight met a
retained body or reserved envelope. None matched the removable plate
case or reached the ray evaluator. The
ranked scheduler therefore showed no measured gain on this bounded sample.
The result is specific to trials requiring paired existing anchor studs
and allowing a single same-footprint swap. Multi-part stock replacement,
specialized vertical origin search, post-acceptance reseeding and per-part source
colour assignment for newly accepted bust pieces remain open. None of the
upright trial changes were applied to the selected checkpoint.

## Artifacts and code

`artifacts/v8/human-bust-64-v88/` contains the migration verification,
physical pose JSON for the unchanged V8.7 checkpoint, frozen fidelity,
regional trial report, jumper metadata, synthetic JSON/LDraw/inventory,
authentic GLB/PNG, synthetic mechanics and export audit, durable run state,
and SHA-256 manifest. No principal bust refinement was executed.

- `backend/app/conversion/v88_pose.py` implements the physical pose and
  LDraw frame mapping.
- `backend/app/conversion/v88_migration.py` verifies canonical rows,
  foundation, mechanics, material, fidelity and source geometry.
- `backend/app/conversion/v88_fixture.py` defines the nominal fixture
  mechanics, clearance and physical occupancy accounting.
- `backend/app/conversion/v88_regional.py` enumerates and compares
  matched regional trial candidates.
- `backend/app/conversion/v87_refinement.py` exposes the existing
  local depth calculation for supplied physical triangles.
- `backend/scripts/run_geometry_first_v88.py` supervises the offline
  stages and writes their artifacts.
- `backend/tests/test_v88_physical_placement.py` covers the new contracts.
- `part_geometry/ldraw_source/parts/15573.dat` and
  `part_geometry/ldraw_source/p/{4-4ring2,box3u4a,box3u6,box4,rect1,stud2}.dat`
  add the authentic source and its missing dependency files.
- `docs/architecture/geometry-first-v8.md` and this document record the
  architecture and observed results.

## Verification

- 86 V8 conversion regression tests passed, including the capped-preview
  tests and 21 V8.8 tests.
- Ruff repository lint, mypy over 146 application files, changed-file
  format checks and the local backend Docker build passed.
- A separate readback recomposed the LDraw transforms from the serialized
  JSON and reconciled identity, colour, handedness and inventory for all
  7,498 migrated rows and all three fixture rows.
- The V8.8 manifest was checked against the artifact sizes and SHA-256 values.
- The full backend run stalled in an artifact API test under the Windows
  sandbox. A local retry advanced through the API tests and was stopped
  during long-running legacy V4 OR-Tools conversion tests. There is no
  complete full-suite result.

## Windows CMD reproduction

From the existing worktree, with the V8.6/V8.7 artifacts and pinned GLB
in place, use the project's Python 3.12 environment. The runner uses a
150-second migration deadline, a 30-second fixture deadline and a
90-second regional deadline. The recorded stages took approximately
35, 3 and 25 seconds. The regional output records actual operations. Peak
memory was unmeasured. The runner’s exit code 2 indicates the principal
stage remained gated for this checkpoint.

```cmd
cd /d C:\Users\Regan\Desktop\image-to-lego-reliability
git status --short --branch
certutil -hashfile "C:\Users\Regan\Desktop\lego-fidelity-experiments\inputs\sam_altman.glb" SHA256
cd backend
.venv\Scripts\python.exe -m scripts.run_geometry_first_v88 "C:\Users\Regan\Desktop\lego-fidelity-experiments\inputs\sam_altman.glb"
.venv\Scripts\ruff.exe check .
.venv\Scripts\mypy.exe app
.venv\Scripts\ruff.exe format --check app\conversion\v87_refinement.py app\conversion\v88_pose.py app\conversion\v88_migration.py app\conversion\v88_fixture.py app\conversion\v88_regional.py scripts\run_geometry_first_v88.py tests\test_v88_physical_placement.py
.venv\Scripts\python.exe -m pytest -q tests\test_geometry_first_v8.py tests\test_v83_refinement.py tests\test_v84_reconstruction.py tests\test_v85_foundation.py tests\test_v86_shell.py tests\test_v87_boundary_refinement.py tests\test_v88_physical_placement.py
.venv\Scripts\python.exe -m pytest -q
cd ..
docker build -t image-to-lego-api:local backend
git status --short --branch
```

The branch is `feature/conversion-fidelity-improvements`. Git inspection
used read-only commands. Unrelated working-tree changes and both baseline
directories were preserved.
