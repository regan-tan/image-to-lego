# V8.12 feature-aware adaptive reconstruction

V8.9 is the frozen reference and fallback. The offline V8.12 runner uses the
same source SHA-256
`498b297b44ba6b4fce1547454290be06d2cd6ea977e46c266ba2c7d4f00f4456`.
Each run verifies the 62 V8.9 manifest entries, the exact foundation
engagements and the archived fidelity metrics before construction.

## Why the 96-stud control ran out of parts

V8.9 at 64 studs had 6,908 subject parts and a 599-part foundation. V8.10
studied local surface-first reconstruction on that stock. V8.11 replayed
the prior candidate pool with an independently calibrated material screen.
The screen admitted zero additional candidates. Six of 98 mixed plans
passed the mechanical replay in isolation. Each still violated material
permission and increased local depth loss. This justified spending the
V8.12 search budget on initial layouts and retaining strict material
permission. [V8.9 results](geometry-first-v89-results.md) · [V8.10 results](geometry-first-v810-results.md) · [V8.11 results](geometry-first-v811-results.md)

V8.11 reserved 2,304 parts for the worst-case padded foundation at 96
studs. The subject packer then placed 7,696 pieces by scanning from the
ground up. At a given height it prioritized overhangs and seam joins,
then selected by rectangular volume and supported footprint. The stock
was dominated by small pieces. The most frequent part was the 1 × 1
brick, with 2,557 uses. The packer used 95.4% of the subject allocation
in the lowest 60 plates of the 240-plate grid. The first 90 plates
contained 65.9% of the requested shell cells and 53.6% of the reinforcement.
This followed from the broad lower sculpture and the 8 mm shell erosion
rule, which meant one stud in each horizontal direction and three plates
vertically. Reinforcement routed shell cells downward through eligible
material, including one-stud bridges where possible.

| Height in plates | Requested shell cells | Requested reinforcement cells | Placed parts |
| --- | ---: | ---: | ---: |
| 0–29 | 31,013 | 1,559 | 4,078 |
| 30–59 | 21,070 | 1,948 | 3,263 |
| 60–89 | 18,412 | 1,950 | 355 |
| 90–119 | 11,898 | 1,388 | 0 |
| 120–149 | 5,253 | 808 | 0 |
| 150–179 | 6,810 | 990 | 0 |
| 180–209 | 6,451 | 1,000 | 0 |
| 210–239 | 5,995 | 542 | 0 |

The requested 96 × 96 foundation grid had 9,216 horizontal studs. The
older routine allowed 4,096 including padding, so it rejected the
footprint independently of the part count. The control had 513 nominal
components, zero foundation placements and zero head silhouette IoU.
[V8.11 control artifacts](../../artifacts/v8/human-bust-96-v811-control/)

## Implementation

- V8.12 bins source triangles and volume cells in source-relative regions.
  Area-weighted normal dispersion proxies curvature and creases. Texture
  variation, observed-cell density and first-hit cell prominence from six
  directions contribute to the score. The top score quartile receives
  extra detail demand and is eligible for refinement. Reinforcement
  demand comes from the descending support planner. The source grid,
  verified parts and connector coordinates retain their physical units.
- Four preflight layouts compare full historical backing, compact boundary
  packing, bridge-first packing and a projected-surface budget fallback.
  Stock placements cover required cells and can consolidate into larger
  rectangles where the original shell or reinforcement supplies
  permission. Each search reports regional demand, placed part counts and
  uncovered cells. For capped searches, counts describe the evaluated
  prefix. Preflight measures foundation cost from its actual ground
  layout and discards trials that hit the part cap or cannot fit the
  combined allocation. The stock layout chosen for evaluation minimizes
  missing projected cells among the budget-feasible layouts.
- Reconstruction reruns the chosen layout within the reserved subject cap.
  The remaining parts are apportioned to high-detail regions by score and
  stock demand. Unscheduled regions release their allocations and later
  searches inherit unspent parts. A bounded local search reuses reviewed
  rectangular, slope and rounded-slope candidates and tries alternate
  multi-part repacks around visible errors. Connector, coverage and
  strict positive-volume material checks guard replacements. Colour
  variation participates in feature scoring and the final part colours
  use matched samples and CIEDE2000 over verified manufactured palettes.
  Geometry scoring and palette fitting are sequential. The V8.10 and
  V8.11 offset and sideways controls failed the prior selection gates.
- The foundation remains two plate heights. Upper 2 × 4 plates follow
  spans of exact ground receivers. A rotated 2 × 3 plate can bridge two
  adjacent horizontal seams and tie their rows together, replacing two
  small bonds and the redundant spine link. Remaining seams retain the
  original verified bonds. The new offline footprint permits 9,216
  horizontal studs. An independent rebuild checks the foundation and the
  combined connector graph, including each ground placement's engagement.
- Missing planned shell or reinforcement cells produce an incomplete
  diagnostic. A stock layout stopped by a part or work limit has no
  evaluated assembly. Diagnostic exports from a connected incomplete
  trial carry the incomplete status and include pose, LDraw, inventory
  and authored GLB checks.

The per-width `frozen-selection.json` predates evaluation. Promotion
requires at least a 5% relative reduction in head normalized depth loss,
at most 2% relative full-depth regression, at most 0.005 IoU loss in
either scope, at most +0.25 CIEDE2000, at most +1° mean normal
discrepancy per matched view, complete adaptive coverage and at most a
one-percentage-point historical shell or reinforcement coverage loss.
Mechanical validity, export round trips and visible improvement in
the matched views are additional gates. Physical stability, tipping,
clutch strength and human assembly feasibility were unevaluated.

## Measured fidelity and mechanics

V8.12-B improved normalized head depth loss by 16.2% and full-sculpture
normalized depth loss by 12.6%. Both candidates remained incomplete
under the frozen shell and reinforcement requirements. V8.9 remains
selected.

| Measure | V8.9 reference | V8.12-A, 64 studs | V8.12-B, 80 studs |
| --- | ---: | ---: | ---: |
| Total / subject / foundation parts | 7,507 / 6,908 / 599 | 5,488 / 5,040 / 448 | 9,017 / 8,201 / 816 |
| Effective head width, studs | 22.14 | 22.14 | 27.67 |
| Head / full silhouette IoU | 0.96886 / 0.90153 | 0.96439 / 0.89995 | 0.97099 / 0.90929 |
| Head / full normalized depth loss | 0.75387% / 1.17300% | 0.79976% / 1.18490% | 0.63184% / 1.02565% |
| Head / full mean shared depth error, mm | 3.56 / 4.47 | 3.78 / 4.56 | 3.58 / 4.70 |
| Head / full visible symmetric P95 distance, mm | 5.54 / 39.04 | 5.91 / 39.04 | 6.52 / 36.27 |
| Head / full P95 distance divided by source width | 0.01083 / 0.07626 | 0.01155 / 0.07626 | 0.01019 / 0.05667 |
| Head / full mean CIEDE2000 | 9.97 / 8.46 | 10.05 / 8.48 | 9.86 / 8.37 |
| Head front / side normal discrepancy | 45.56° / 35.01° | 45.52° / 34.59° | 45.62° / 34.84° |
| Full front / side normal discrepancy | 37.85° / 38.43° | 37.83° / 38.25° | 37.87° / 38.31° |
| Missing historical shell, head / full cells | 587 / 1,762 | 1,547 / 6,759 | 2,342 / 13,056 |
| Missing historical reinforcement, head / full cells | 14 / 128 | 492 / 1,016 | 821 / 2,080 |
| Missing adaptive shell, head / full cells | — | 377 / 737 | 554 / 1,163 |
| Missing adaptive reinforcement, head / full cells | — | 158 / 307 | 367 / 591 |
| Protected occupied cells | 0 | 0 | 0 |
| Retained intentional cavity cells | 67,603 | 67,605 | 144,116 |
| Colliding / unsupported / isolated / unevaluated | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| Combined connector components | 1 | 1 | 1 |
| Foundation interface edges / exact engagements | 880 / 2,044 | 880 / 2,044 | 1,305 / 3,524 |

Coverage counts refer to each scale's physical cells. V8.12-B covered
81.4% of its historical full shell and 61.0% of historical full
reinforcement. Its adaptive full shell and reinforcement reached 95.7%
and 91.7%. The remaining 983 part slots do not resolve the observed
coverage gaps with the six-region patch search. Four accepted patches
added 14 net parts, including one verified 4286 slope. Trial A used
four accepted patches and added 12 net parts. Baseline and candidate
exports agree with their respective canonical poses and inventories.
Diagnostic GLBs round-tripped 1,719,856 authored triangles for A and
2,831,474 for B, with zero render proxies.

Fidelity uses the same source-relative orthographic framing, nominal
body geometry and normalized missing-ray penalty as the frozen
evaluation. The full fidelity scope measures the subject. The
comparison renders show the attached foundations and authored details.
Physical and width-normalized errors are given together because bigger
models can improve after normalization while their millimetre error
rises. The frozen capture samples colour only on shared rays with
nearby, sufficiently aligned surfaces, so the colour average alone
cannot represent omitted surfaces. All views and bidirectional
visible surface distances are in the run JSON.

| Run | Regional budget and geometry | Matched renders |
| --- | --- | --- |
| A, 64 studs | [Preflight](../../artifacts/v8/human-bust-64-v812/preflight.json) · [Part allocation](../../artifacts/v8/human-bust-64-v812/part-allocation.json) · [Fidelity](../../artifacts/v8/human-bust-64-v812/fidelity.json) · [Mechanics](../../artifacts/v8/human-bust-64-v812/mechanics.json) | [Front, side, rear and three-quarter](../../artifacts/v8/human-bust-64-v812/matched-full.png) · [Head close-ups](../../artifacts/v8/human-bust-64-v812/matched-head.png) |
| B, 80 studs | [Preflight](../../artifacts/v8/human-bust-80-v812/preflight.json) · [Part allocation](../../artifacts/v8/human-bust-80-v812/part-allocation.json) · [Fidelity](../../artifacts/v8/human-bust-80-v812/fidelity.json) · [Mechanics](../../artifacts/v8/human-bust-80-v812/mechanics.json) | [Front, side, rear and three-quarter](../../artifacts/v8/human-bust-80-v812/matched-full.png) · [Head close-ups](../../artifacts/v8/human-bust-80-v812/matched-head.png) |

The part allocation files count a piece by the region containing its
bounding-box centre. The preflight files retain required and uncovered
cell counts and feature scores for every active region. The material
mask files identify the cells corresponding to each region ID.

In the head close-ups, B shows finer steps around the crown and nose
profile. The eye and mouth still read as horizontal bands, and the
front and rear views show gaps around the shoulders and lower edge.
A shows comparable stepping at the same scale as V8.9, with a more
abrupt set of colours across the forehead and brow in the frontal view.

## V8.12-C, 96 studs

All four layouts used the 10,000-part subject probe limit before
covering their demand. The compact foundation would take a further
1,437 parts, giving a subject allocation of 8,563. The projected
fallback still missed 6,512 planned shell cells and 2,856 reinforcement
cells at the subject probe limit. Preflight stopped the trial before
full assembly and export. The source ROI would span 33.20 studs across
the head at this scale. Fidelity for a 96-stud candidate remains
unmeasured. [Preflight](../../artifacts/v8/human-bust-96-v812/preflight.json) · [Result](../../artifacts/v8/human-bust-96-v812/result.json)

The actual 96-stud bridged-layout ground plates and bricks were checked
independently with the compact foundation. Its 9,216-stud padded grid
had 7,600 occupied studs on the upper foundation surface. The same
ground layout required 1,899 parts with the older bonding pattern.
Consolidation saved 462 foundation parts, or 24.3%. The 944 ground
placements and 1,437 foundation placements formed one nominal component
with 5,918 exact engagements, zero collisions, zero unsupported parts
and zero isolated parts. This verification covers the foundation and
the ground interface. [Ground and foundation audit](../../artifacts/v8/v812-foundation-check.json)

## Runtime and verification

| Run | Baseline / preflight / evaluation, seconds | Total seconds | Peak working set |
| --- | ---: | ---: | ---: |
| A | 26.67 / 24.58 / 109.73 | 160.98 | 1,087 MiB |
| B | 27.28 / 46.11 / 157.81 | 231.20 | 1,455 MiB |
| C | 26.92 / 47.55 / 1.44 | 75.91 | 367 MiB |

The C evaluation stage wrote the preflight rejection. Its independent
ground and foundation check took 12.05 seconds and peaked at 131 MiB.
The manifest verification rehashed 62 frozen entries and 61 new
entries and decoded all four new PNGs. [Artifact verification](../../artifacts/v8/v812-artifact-verification.json)

The targeted offline V8 regression suite passed all 116 tests. Ruff lint,
application mypy, formatting of the five changed Python files and the
local Docker build passed. The repository-wide Ruff format check reported
34 existing files outside the change. The broader backend test suite was
outside this run.

## Reproduce in Windows CMD

Set `V812_SOURCE` to the original private GLB. Use fresh output directories
for each reproduction. The supervisor runs one stage at a time with
110, 120 and 240 second deadlines for baseline, preflight and evaluation.
The grid is limited to 2.3 million cells, packing to four million
proposals per layout and local fitting to six regions with up to 40
attempts and three seconds of search per region. The runner records
Windows stage peak working set and checks a 1,500 MiB ceiling at
checkpoints. The memory check is sampled at phase boundaries.

```cmd
cd /d C:\Users\Regan\Desktop\image-to-lego-reliability
set "V812_SOURCE=C:\Users\Regan\Desktop\lego-fidelity-experiments\inputs\sam_altman.glb"
certutil -hashfile "%V812_SOURCE%" SHA256
cd backend
.venv\Scripts\python.exe -m scripts.run_geometry_first_v812 "%V812_SOURCE%" --width 64 --output ..\artifacts\v8\human-bust-64-v812-reproduction
.venv\Scripts\python.exe -m scripts.run_geometry_first_v812 "%V812_SOURCE%" --width 80 --output ..\artifacts\v8\human-bust-80-v812-reproduction
.venv\Scripts\python.exe -m scripts.run_geometry_first_v812 "%V812_SOURCE%" --width 96 --output ..\artifacts\v8\human-bust-96-v812-reproduction
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check app\conversion\packing_v8.py app\conversion\v85_foundation.py app\conversion\v812_planning.py scripts\run_geometry_first_v812.py tests\test_v812_adaptive.py
.venv\Scripts\mypy.exe app
for %F in (tests\test_v8*.py) do @.venv\Scripts\python.exe -m pytest -q "%F"
.venv\Scripts\python.exe -m pytest -q tests\test_geometry_first_v8.py
cd ..
docker build -t image-to-lego-api:local backend
git diff --check
```
