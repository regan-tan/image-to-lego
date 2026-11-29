# V8.10 surface-first construction results

V8.9 remains the selected 64-stud bust. The expanded geometry search found
local improvements on the original continuous source. The strict surface-first
arm reproduced a strong local gain in one development region and one holdout
region. The frozen gate required two in each cohort, so the full-bust
refinement was skipped. The study produced regional trials and a controlled
anchor fixture. The existing V8.9 canonical exports remain the checkpoint.

## Verified V8.9 baseline

The original GLB matched SHA-256
`498b297b44ba6b4fce1547454290be06d2cd6ea977e46c266ba2c7d4f00f4456`.
The verifier checked the sizes and hashes of all 62 V8.9 manifest entries
and reproduced the original alignment, 64 × 64 × 160 grid, 512 mm width,
22.135687985461033-stud effective head width, ROI and camera definitions.
It rebuilt the nominal placement graph, compared the historical foundation
rows and exact engagement coordinates, reconciled the canonical physical
poses with the LDraw rows and inventory, and recomputed the full and head
fidelity. The saved GLB passed manifest verification. Its decoded triangle
and colour audits come from the V8.9 export and readback reports.

| Saved or independently reproduced value | V8.9 |
| --- | ---: |
| Total / subject / foundation parts | 7,507 / 6,908 / 599 |
| Part cap / remaining | 10,000 / 2,493 |
| Connector edges / foundation interface edges | 10,236 / 880 |
| Exact foundation engagement coordinates | 2,044 |
| Mechanical components / unsupported / isolated | 1 / 0 / 0 |
| Collisions / unevaluated placements / protected occupation | 0 / 0 / 0 |
| Additional intentional cavity cells consumed relative to V8.7 | 0 |
| Intentional cavity cells retained | 67,603 |
| Missing full / head shell cells | 1,762 / 587 |
| Missing full / head reinforcement cells | 128 / 14 |
| Missing head observed cells inside target | 285 |
| Subject cell centres / positive-volume intersections / partial cells | 43,024 / 43,037 / 39 |
| Nominal reviewed subject body volume (mm³) | 8,810,834.452345422 |
| Inventory part-colour rows / authored GLB triangles | 123 / 1,832,414 |

| Frozen measurement | Head | Full |
| --- | ---: | ---: |
| Normalized depth loss (%) | 0.7538654506033301 | 1.1730029126657793 |
| Depth loss (mm·rays) | 1,259,287.0548776248 | 1,804,611.3349412114 |
| Silhouette IoU | 0.968863111871656 | 0.9015279036411897 |
| Mean shared-ray depth error (mm) | 3.5634331710124694 | 4.471716015533855 |
| Visible symmetric P95 (mm) | 5.5448713387457875 | 39.04333659435717 |
| Mean CIEDE2000 | 9.966623406989422 | 8.460736496479123 |
| Missing / excess rays | 6,206 / 4,520 | 51,667 / 2,583 |
| Front mean normal discrepancy (degrees) | 45.56480850500142 | 37.84958180294184 |
| Side mean normal discrepancy (degrees) | 35.010003311925814 | 38.42900910333838 |

The complete per-view normals, colours, coverage fractions and archive
hashes are in the [verified baseline](../../artifacts/v8/human-bust-64-v810/verified-v89-baseline.json).
Nominal connectivity and clearance were verified under the existing reviewed
body and connector models. Load-bearing stability, clutch strength, tipping
and human assembly remain unevaluated.

## What V8.9 could already do

The archived V8.8 replay records 48 candidates hitting historically
protected space, 12 nominal body collisions, 31 uncertain stud clearances,
48 cases lacking the reviewed anchor engagement and 14 hypothetical
fidelity passes. None had both expected anchor studs. The V8.9 restricted
and joint arms both ran on the original and holdout cohorts. The two
material-exception arms were gated by the source certificate.
The synthetic fixture verified the exact upright 3023/15573/3024
engagement paths. The main V8.9 bust installed three upright transactions
and reduced head depth loss by roughly 0.276% relative to V8.7.
The matched V8.9 images show localized changes and similar overall head
contours. [V8.9 code and result evidence](geometry-first-v89-results.md)

V8.9 could already create an exact new anchor configuration in a controlled
setting. Its joint generator inserted a 3023 support and reserved the
jumper footprint, then retiled cuts using two rectangular packing orders.
Its bust generator inherited the small stock neighborhood around each
seed and tried offsets from the local missing-shell candidate set.
No offset passed either real cohort, so only the upright path advanced
the selected sculpture. V8.10 scores desired exterior geometry first,
then searches explicit attached stock and retile plans around it.

## Frozen experiment and repertoire capability

The study used four archived high-error windows, ten windows selected by
geometry criteria, and six distinct archived holdout seeds. All selections,
source face IDs, camera pixel centres and sample points were recorded
before trial evaluation. Geometry criteria used planar residuals, local
normal dispersion, silhouette and depth differences. Feature labels
describe the ranking criterion for each sample. The regions are a small,
deterministic sample of head geometry.

Each matched window uses 25 × 25 original camera pixel centres and
a 5 × 5 × 9-cell reconstruction neighborhood, clipped at grid edges.
All diagnostic and regional image scores use authored LDraw triangles.
Source-to-assembly and assembly-to-source distances sample up to 24
visible first hits in each direction and find the nearest continuous
triangles in the corresponding cropped surface. The region score combines
capped depth loss, both distances, normal discrepancy, curvature-weighted
loss, missing/excess rays and material costs. Its coefficients and the
historical depth threshold are recorded in the freeze file. The local
CIEDE2000 compares shared-ray colours using the actual inherited
manufactured palette. Geometry-only trials were measured without a
manufactured-colour claim. The separate whole-frame fidelity gate uses
the historical full and head views and historical nominal-body metric.

G1 proposes whole-stud ordinary stock. G2 adds reviewed slope/curve shapes
and exact half-stud cap proposals. G3 evaluates authored 41769a and 41770a
wing-plate geometry and two sideways orientations of 11477. All three
sources are imported from the repository's authored LDraw corpus using
their original identities and exact poses. Each column below gives the
new candidates from that repertoire. A cumulative repertoire retains
the better candidates from the previous columns. Each was allotted up to
20 new exterior candidates per region. The search used local offsets and a
limited angle set. It estimates attainable geometry within that search.

| Cohort | New repertoire | Measured / generated | Strict exterior permission | Windows with score gain | Median best gain (score mm) |
| --- | --- | ---: | ---: | ---: | ---: |
| Development | G1 | 280 / 280 | 71 | 9 / 14 | 0.027 |
| Development | G2 | 280 / 280 | 34 | 11 / 14 | 1.024 |
| Development | G3 | 272 / 280 | 4 | 7 / 14 | 0.114 |
| Holdout | G1 | 120 / 120 | 54 | 4 / 6 | 0.024 |
| Holdout | G2 | 120 / 120 | 36 | 5 / 6 | 0.333 |
| Holdout | G3 | 118 / 120 | 5 | 2 / 6 | −0.090 |

The strongest new G3 examples were an upright 41769 wing on the sharp
curvature and normal-discrepancy windows and a sideways 11477 on a holdout
window. In sharp curvature the wing reduced capped depth loss from
3,475.05 to 2,720.57 mm·rays. It reduced missing rays from 74 to 32 and
increased excess from 1 to 11. The worst baseline window by region score
was the normal-discrepancy window. The wing reduced its loss from
6,417.01 to 3,697.23 mm·rays, with missing rays increasing from 33 to 44
and excess falling from 264 to 127. That region's small source pixel
count magnifies its normalized objective. On holdout 16 the sideways
curve reduced loss from 5,947.14 to 4,644.42 mm·rays, with missing rays
increasing from 7 to 13 and excess falling from 110 to 66. Each of
these three G3 hypotheses failed the historical permission screen.

The geometry-only score was measured in context after temporarily
omitting overlapping existing stock. A single exterior candidate has no
second candidate body to intersect. Multi-primary upright plans also
check mutual body clearance and reserved envelope overlap. The
diagnostic archive carries nominal exact mask intersection for reviewed
boxes and conservative intersected-cell volume bounds for other parts.
Original-to-source signed exterior volume is unknown in the open mesh.
Neither raw LDraw triangles nor a fitted silhouette verify a connector,
legal orientation, manufactured colour or mixed-assembly clearance.
There are no newly admitted mechanical families in this iteration.
The tested G3 gains disappeared under strict material screening where
they were strongest, so no bracket-family verification was undertaken.
[Region 07](../../artifacts/v8/human-bust-64-v810/region-07.png) · [Region 13](../../artifacts/v8/human-bust-64-v810/region-13.png) · [Holdout 16](../../artifacts/v8/human-bust-64-v810/region-16.png)

## Regional construction and constraint attribution

Arm A replayed the V8.9 joint local search on V8.9 stock. Arm B started
with larger whole-stud stock footprints, then searched rectangular
retile and bridge routes. Arm C chose exterior candidates using the
geometry score and rebuilt around those poses, including one compatible
two-primary beam combination where available. Arm D targeted exact
reviewed half-stud cap placements and solved the jumper receiver plane,
anchor plate, retiled stock and possible alternate lower bearing
routes. Each arm had the same ceiling of 96 construction operations and
three historical depth evaluations per window. A's feasible count uses
the V8.9 prefilter. Its measured candidates also passed the V8.10
checks, including the stricter exact retained interface check.

| Cohort | Arm | Operations | Locally feasible | Measured | Historical frozen pass | Region score improved |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Development | A | 477 | 9 | 6 | 1 | 1 |
| Development | B | 1,344 | 40 | 24 | 3 | 4 |
| Development | C | 1,240 | 34 | 19 | 3 | 4 |
| Development | D | 236 | 0 | 0 | 0 | 0 |
| Holdout | A | 364 | 17 | 10 | 4 | 5 |
| Holdout | B | 576 | 22 | 13 | 2 | 4 |
| Holdout | C | 533 | 15 | 10 | 3 | 3 |
| Holdout | D | 96 | 0 | 0 | 0 | 0 |

Among 1,709 B–D plans passing the first intrinsic-clearance stage, 270
passed historical material permission. Internal anchoring reduced those
270 to 140 and the cumulative path checks reduced those to 111. Independent
failures can overlap. Material failed in 1,515 checked plans, while
internal anchors failed in 976. Foundation path remains unclassified for
some plans whose historical index transaction returned a material or cap
failure. Stretching that index result into a structural conclusion would
overstate the evidence.

Strict permission raised the best diagnostic score in 12 of 18 windows
with a strict candidate in the same pool. The median increase was 0.340
score mm, with a maximum of 37.300 in the sparse normal-discrepancy
window. Two windows had no strict diagnostic candidate. The gap from
those strict exterior scores to mechanically feasible trials also
reflects search coverage and supporting stock. The per-window ladder
retains the baseline, best unconstrained fit, best strict fit, best
measured locally feasible trial and installation result. No regional
configuration advanced to installation. [Constraint attribution](../../artifacts/v8/human-bust-64-v810/constraint-attribution.json) · [Regional comparison](../../artifacts/v8/human-bust-64-v810/regional-comparison.json)

Arm D made exact two-receiver and cap engagements in all 98 mixed plans
that reached the mixed-body checker. All 98 failed strict material
permission. Separately, 85 lacked the required grounding route through
the stock, 40 had exact-interface or stud-clearance problems, and 25
had intrinsic or retained-body conflicts. The synthetic reconstruction
replaces two 3024 plates with a single 3023 while preserving both retained
coordinates, then engages the two 15573 receivers and the cap. The
synthetic result is a nominal engagement example under its controlled
permission mask. [Exact anchor fixture](../../artifacts/v8/human-bust-64-v810/anchor-reconstruction-fixture.json) · [Anchor diagram](../../artifacts/v8/human-bust-64-v810/anchor-reconstruction-fixture.png)

## Holdout, visual results and selection

The best surface-first development transaction replaced one brick with
four placements, including a two-layer support and a bonded exterior
placement. Window 11 depth loss fell from 2,972.55 to 1,787.32 mm·rays
(39.87%). The 95th-percentile capped error fell from 10.63 to 6.34 mm.
Sampled distances improved in both directions, missing and excess
counts stayed at zero, and mean normal discrepancy stayed at 40.21°.
The assigned local colours worsened mean shared-ray CIEDE2000 from
10.59 to 20.65. The matched geometry views show a small redistribution
of a stepped contour. The depth gain in this crop gives little reason
to expect a comparable improvement in a full head rendering.
[Matched window](../../artifacts/v8/human-bust-64-v810/region-11.png) · [Stock replacement](../../artifacts/v8/human-bust-64-v810/surface-first-stock-replacement.png)

The only qualifying holdout was seed (23, 26, 95). The selected local
C trial reduced its regional depth loss by 22.67% with six extra
parts. The historical ray evaluation recovered 166 head missing rays
and added 50 head excess rays in the affected views. Across all
evaluated held-out C trials, objective gain ranged from −0.187 to
0.484 score mm. A retained more individual held-out historical passes
than C, so the study gives no replicated advantage to surface-first
reconstruction across the holdout set.
[Holdout window](../../artifacts/v8/human-bust-64-v810/region-19.json)

The gate required at least two qualifying regions in each cohort, with a
10% authored regional depth reduction, a positive region score gain and
a historical frozen pass. The result was one development and one holdout
region. V8.9 was retained. The 64-stud scale, historical masks, foundation,
hollow and prior physical-pose JSON, LDraw, GLB and inventory remain the
verified reference. No V8.10 assembly export was selected. Fine contour
detail remains quantized, with visible silhouette breaks, stepped
curvature and local colour mismatch.
[Selection record](../../artifacts/v8/human-bust-64-v810/principal-result.json)

## Alternative source evidence, limits and next experiment

The topology-only review found 405 boundary edges and four non-manifold
edges. Recorded nearest-defect distances and multi-view crossing
confidence provide a regional unsigned diagnostic. No repair was applied
and no historical permission was changed. The strong diagnostic material
loss and the exact anchors constructed under synthetic conditions support
a next experiment on exterior-to-interior clearance for selected
non-watertight regions. Start with source-backed opening and free-space
evidence and compare the same candidates under strict control, keeping
ambiguous regions protected. A larger wing or sideways registry is
unlikely to help this fixed-scale bust until it shows a reproducible
advantage inside the permission and clearance budget.

The run used stage limits of 100 seconds for baseline replay, 260 for
regional search and 190 for the principal decision, with a 550-second
whole-process ceiling. The stages took 28.45, 114.58 and 1.78 seconds,
respectively, for 144.81 seconds total. Peak measured working set was
385,134,592 bytes in the regional child process. The study measures
sparse local collision neighborhoods, applies an 18-part replacement
cap, removes at most eight stock parts per proposed patch, limits the
exterior beam to four and tries at most two layers of new support.
Each regional frame has a 24,000-triangle ceiling and each directional
distance evaluation has a 576,000-pair ceiling. The diagnostic pilot
was repeated at the same budgets after changing specialized part
accounting from historical cell-centre occupation to positive nominal
body intersections for strict permission checks. The earlier run is
preserved as `human-bust-64-v810-pilot`.
[Run state](../../artifacts/v8/human-bust-64-v810/run-state.json) · [Manifest](../../artifacts/v8/human-bust-64-v810/artifact-manifest.json)

## Implementation, tests and reproduction

- `v810_surface.py` freezes windows, samples source triangles and evaluates
  the continuous authored surfaces on matched rays.
- `v810_reconstruction.py` proposes exterior geometry, rebuilds upright
  and exact offset stock, and records independent constraints.
- `run_geometry_first_v810.py` verifies the baseline, runs the arms,
  preserves the best validated checkpoint and applies the principal gate.
- `v810_reporting.py` writes the constraint ladder and placement diagrams.
- `test_v810_surface_first.py` covers deterministic sampling and planning,
  continuous metrics, bounds, exact anchoring, strict rejection, retained
  interfaces, rollback, foundation connectivity and checkpoint ordering.
  Historical V8 tests still cover mixed collisions, display/pose export,
  and capped-preview behavior.

All 101 targeted V8 conversion tests passed, including the seven new
V8.10 tests and the existing capped-preview regressions. Ruff lint,
application mypy, changed-file formatting and the local backend Docker
build passed. The manifest was checked against all 58
entries, including 22 decoded PNGs. The full suite exceeded the
120-second limit in two attempts. The first stalled in early API tests in
the sandbox. The second reached at least 15% outside it. No external paid
services were used.

Run from Windows CMD with the repository's Python 3.12 virtual
environment and the local V8.7 and V8.9 artifact directories. The
output path must be empty or absent.

```cmd
cd /d C:\Users\Regan\Desktop\image-to-lego-reliability
git status --short --branch
set "V810_SOURCE=C:\Users\Regan\Desktop\lego-fidelity-experiments\inputs\sam_altman.glb"
certutil -hashfile "%V810_SOURCE%" SHA256
cd backend
.venv\Scripts\python.exe -m scripts.run_geometry_first_v810 "%V810_SOURCE%" --output ..\artifacts\v8\human-bust-64-v810-reproduction
.venv\Scripts\ruff.exe check .
.venv\Scripts\mypy.exe app
.venv\Scripts\ruff.exe format --check app\conversion\v810_surface.py app\conversion\v810_reconstruction.py scripts\run_geometry_first_v810.py scripts\v810_reporting.py tests\test_v810_surface_first.py
.venv\Scripts\python.exe -m pytest -q tests\test_geometry_first_v8.py tests\test_v83_refinement.py tests\test_v84_reconstruction.py tests\test_v85_foundation.py tests\test_v86_shell.py tests\test_v87_boundary_refinement.py tests\test_v88_physical_placement.py tests\test_v89_local_reconstruction.py tests\test_v810_surface_first.py
.venv\Scripts\python.exe -c "import subprocess,sys; subprocess.run([sys.executable,'-m','pytest','-q'],timeout=120,check=True)"
cd ..
docker build -t image-to-lego-api:local backend
git diff --check
git status --short --branch
```

Read-only Git inspection showed the branch
`feature/conversion-fidelity-improvements`. V8.10 files are working-tree
additions alongside the pre-existing tracked and untracked conversion
work. This experiment used the offline entry point throughout.
