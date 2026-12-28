# High-fidelity V8 conversion

Select **High fidelity — V8** after a project has a reconstructed GLB. The
mode uses a source width of up to 34 studs and can fit a smaller grid to the
source and the requested maximum of 1–2,500 pieces, including the foundation.
The default mode is Classic V4.

## Construction and application contract

V8.9 is the selected full experimental assembly on the original bust.
V8.15 Arm B and the later 64-stud diagnostics use the bust's locked layout,
head region and comparison protocol. The V8.18 multi-source work exposes
reusable adaptive-shell construction and bonded foundation components. The
preparation behind the rapid sprint derived new geometry from each GLB and
then allowed cavity-stud memberships from its constructed baseline.
M12A.2B demonstrated rejection of those cavity contacts during conventional
packing with an empty exception set. This integration combines that candidate
protection with the reusable V8 construction, colour sampling and whole-
assembly audit. It uses the 14 existing conventional identities, including
foundation stock.

`POST /api/v1/conversions` accepts
`algorithmVersion: "geometry-first-v8-high-fidelity"` with the existing
`targetParts`, `maxParts` and `upAxis` fields. The worker chooses the width.
The browser uses the chosen maximum for both part fields. The API persists
the version and maximum in the existing conversion run. The worker uses
the existing SHA-verified GLB input and publishes the same canonical
`lego-model.json` output. Its representation marker selects the covered
authored assets in the application viewer. Part and colour identities from
the reviewed V8 palette drive the inventory and build guide.

The worker rejects unsupported construction, work exhaustion, cap exhaustion
and failed audits before publishing. The source uses the existing 16 MiB and
100,000-triangle limits. V8 also bounds the grid at 100,000 cells, sampling
at 16 million tests, candidate packing at four million operations and
independently audited body occupancy at 24,000 cells. Before sampling, the
worker reduces the width ceiling with the square root of the available
subject budget and fits the oriented source to the grid and padded foundation
footprint limits. This estimate assumes shell demand scales with surface area.
Packing reserves a minimum tile and bonding plate. The completed foundation
must fit within the remaining pieces. The canonical artifact records
`selectedWidthStuds` and `resolutionReason` under `metadata.highFidelity`.
Normal completion can leave permitted shell
cells uncovered, recorded in `metadata.highFidelity`. The audit covers
body/stud collision, validated vertical contacts, grounding and fresh material
and cavity permissions. The existing build guide reports insertion and
physical assembly qualifications.

## Adaptive-width replay

At the 2,500-piece cap, the same Duck GLB that exceeded the original 32-stud
grid limit converts at 29 studs with 1,432 pieces and passes the independent
audit. A 1,000-piece cap selects 21 studs and produces 708 pieces.
Avocado, Mansion and BoomBox improve authored depth loss and mean silhouette
IoU at 34 studs against the merged 32-stud baseline. Mansion lost fidelity at
37 studs and reached a packing limit at 43. The 34-stud ceiling follows the
shared evidence and the worker keeps the existing grid, sampling, packing
and audit limits. The private replay folder is
`artifacts/v8-adaptive-resolution-evidence/`. The comparison CLI accepts
`--v8-baseline` with the saved V8 report directory. It projects both builds
into the same 32-stud source frame with matching cameras and equal piece caps.

The offline Linux API and worker replay used one CPU and 2 GiB. All four
2,500-piece runs published canonical JSON and passed the independent audit.
The slowest run took 151 seconds, and the highest process peak was 719 MiB.
Authenticated Azure staging and physical assembly remain to be verified.

## Original BoomBox comparison against Classic V4

Both modes read the same local source bytes with Y-up. The V4 mesh was mapped
uniformly into the shared comparison frame using its nominal source width.
The five orthographic views use one camera scale and neutral shading. Depth
loss uses the first authored surface over the union rays with error capped
at 16 mm, including the charge for missing and excess rays. The modes differ
in native grid, part budget, construction and foundation.

| Measure | Classic V4 | High fidelity V8 |
| --- | ---: | ---: |
| Native grid, studs × studs × plates | 18 × 18 × 45 | 32 × 33 × 79 |
| Requested target / hard cap | 300 / none | 2,500 / 2,500 |
| Actual pieces | 740 | 1,842 |
| Authored depth loss, mm | 13.247854 | 4.492632 |
| Mean silhouette IoU | 0.820408 | 0.936946 |
| Missing / excess pixels across five views | 4,300 / 81,992 | 15,700 / 9,749 |
| Connected components | 3 | 1 |
| Body collision check | 34 microcell proxy pairs | Passed independent body and stud audit |
| Conversion / worker compute, s | 206.921 / 210.598 | 69.645 / 91.927 |
| Worker compute peak working set, MiB | 1,693.86 | 591.99 |
| Build guide steps | 130 | 309 |

The V8 audit found all 1,842 placements grounded, with 2,388 support edges,
39 foundation pieces, and zero cavity exceptions. It left 1,583 of 8,801
target shell and reinforcement cells uncovered. V4's connector checker
reported zero unsupported placements and one isolated piece. The V4 body
count uses the existing physical microcell proxy. Times and process peaks are
single Windows samples from overlapping runs. Worker compute includes
conversion and instruction serialization. Export verification was timed
outside that phase.

The local evidence directory is `artifacts/high-fidelity-integration/`.
Each mode has the exact worker JSON, an inventory, layer instructions,
LDraw, authored GLB and an audit report. The LDraw and GLB readback matched the
canonical poses and colours, with maximum vertex error below `1.6e-9 m` for
both assemblies. The instruction indices covered every placement exactly
once. `comparison.json` and the five PNGs hold the authored measurements and
matched views.

Headless Chrome rendered both worker artifacts through the application's
`LegoModelViewer`. The V8 artifact used authored geometry on all 1,842
placements. The viewer reported zero unsupported geometry warnings for either
mode. Frontend inventory and instruction counts matched 740 and 1,842,
respectively. Each mode directory includes `viewer.png`. Request handling and
worker publication were tested with local repository and Blob fakes.

## Windows CMD

With the repository's existing Python environment and local BoomBox GLB,
run from the repository root. Choose a fresh output directory for each replay.

```cmd
cd /d C:\Users\Regan\Desktop\image-to-lego-reliability\backend
set "SOURCE=..\artifacts\catalog-expansion\milestone-11a\inputs\BoomBox.glb"
set "OUTPUT=..\artifacts\high-fidelity-replay"
.venv\Scripts\python.exe -m scripts.check_high_fidelity standard "%SOURCE%" "%OUTPUT%" --standard-target 300
.venv\Scripts\python.exe -m scripts.check_high_fidelity high-fidelity "%SOURCE%" "%OUTPUT%" --max-parts 2500
.venv\Scripts\python.exe -m scripts.check_high_fidelity compare "%SOURCE%" "%OUTPUT%"
cd ..\frontend
npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Open `http://127.0.0.1:5173/dev/checkpoint-fixture.html` and select
`standard\lego-model.json` or `high-fidelity\lego-model.json` under the output
directory. This fixture loads the actual application viewer with local worker
artifacts. For the signed-in workflow on an already configured local stack,
open an existing **3D model ready** project and convert with **Classic — V4**,
then **High fidelity — V8**. The local CLI exports the additional LDraw, GLB
and inventory files for inspection.

## Original BoomBox verification

The focused backend conversion and cavity protection suite passed 55 tests.
Frontend project flow, authored geometry, inventory and instruction checks
passed 133 tests. Ruff, strict mypy, frontend lint, the frontend production
build and the local backend image build passed. The frontend build reported
the runtime-config script and chunk-size warnings.

The built Linux image repeated the V8 worker computation with networking
disabled, one CPU and a 2 GiB memory limit. It completed in 75.229 seconds at
600.60 MiB peak RSS. The canonical JSON matched the Windows artifact byte for
byte.

## Original fixed-width checkpoint

The fixed-width verification used the existing Y-up GLBs for Avocado, Mansion
and Duck, a 32-stud width and a hard 2,500-piece cap including the foundation.
The BoomBox row reuses the saved canonical JSON and authored exports. Classic
V4 is the default in the browser, the API and the converter.

The tested inputs were `artifacts/catalog-expansion/milestone-11a/inputs/Avocado.glb`,
`artifacts/m7b-corpus/model (mansion).glb` and
`artifacts/m7b-corpus/model (duck).glb`.

| V8 model | Pieces | Depth loss (mm) | Mean IoU | Missing / excess rays | Mean / P95 ΔE00 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Avocado | 1,323 | 4.387 | 94.86% | 7,269 / 4,306 | 11.98 / 18.59 |
| Mansion | 1,309 | 4.851 | 90.32% | 12,466 / 21,810 | 11.71 / 27.95 |
| BoomBox, saved | 1,842 | 4.493 | 93.69% | 15,700 / 9,749 | 13.17 / 76.15 |
| Duck | Failed before packing | — | — | — | — |

Depth loss averages first-surface error over union rays, with the existing
16 mm cost for missing or excess rays and a 16 mm cap on matched-ray error.
IoU is the unweighted mean across front, rear, both sides and top, each at
400 × 400 pixels using a matched orthographic frame. Missing and excess are
summed projected pixels across those views. Colour uses unlit source base
texture and palette RGB on overlapping rays within the existing V8 colour
distance window (8.62 mm). The eligible sample counts were 208,415 for
Avocado, 286,521 for Mansion and 340,463 for BoomBox. These measurements
include visible foundation geometry. Missing and excess projections carry no
colour score.

Avocado preserved the outline and the pit. Mansion retained the broad facade
but lost some window openings and roof detail. The saved BoomBox V8 result
improved depth loss and IoU over its saved Classic run, with part of the handle
still missing.

Both fresh models passed an independent rebuild of permissions, cavity
protection and mechanical state from the source and final poses. Each formed
one grounded component, with 1,716 support edges for Avocado and 1,771 for
Mansion. Body and stud collision checks passed with zero cavity exceptions.
Avocado left 549 of 6,916 target cells uncovered and used two foundation
pieces. Mansion left 642 of 8,108 uncovered and used 81 foundation pieces.
The audit and guide describe nominal mechanics and vertical insertion
constraints. Physical assembly remains untested.

In this fixed-width checkpoint, Duck needed 128,000 cells. The 100,000-cell
bound stopped it before packing, and the failed job produced no LEGO artifact.
The adaptive-width replay above uses the same source and grid limit.

| V8 model | Windows conversion and serialization (s / peak MiB) | Linux job processor (s / peak MiB) |
| --- | ---: | ---: |
| Avocado | 71.28 / 540.63 | 59.65 / 564.73 |
| Mansion | 80.40 / 541.43 | 117.55 / 549.10 |
| BoomBox, saved | 91.93 / 591.99 | 75.23 / 600.60 |
| Duck | 0.21 / 131.66 | 0.16 / 139.78 |

Linux ran the application image offline with one CPU and 2 GiB. The real
job processor verified source SHA-256 and ran with local repository and Blob
fakes. Its successful JSON matched the Windows results byte for byte. The
largest fresh Linux process peak was about 565 MiB and the slowest success
took about 118 seconds. This fits the checked-in conversion worker allocation
and 900-second default message processing window for the tested inputs.
The deployment plan describes Container Apps, while Terraform and the release
workflow configure the current conversion worker as a Linux Azure Container
Instance. The Linux test used the settings in the executable configuration.
The offline export readback uses the repository's LDraw source corpus, which is
outside the deployed worker image. Authenticated Azure staging remains to be
verified.

The application viewer rendered every placement with authored geometry on all
three successful artifacts. Inventory totals, instruction placement indices and
purchase-ready CSV quantities each matched the canonical model. Avocado had
229 instruction steps and 79 purchase rows. Mansion had 219 steps and 61 rows.
V8 sourcing requires the canonical representation and verified part-colour
pairs. The local GLB and LDraw readback reconciled the fresh assemblies with
their canonical poses and colours. The application delivers the LEGO JSON and
CSV through the existing paths. The standalone LDraw and GLB files are local
evaluation exports.

The private evidence is under `artifacts/high-fidelity-checkpoint/`.
`source-versus-v8.png` is the comparison overview. Each successful model has
five matched views, a missing/excess overlay, a browser capture, an inventory,
instructions and a report in its checkpoint folder or in the original saved
BoomBox evidence folder.

### Check results

The feature branch passed Ruff lint and formatting, strict mypy, 56 focused
backend conversion and protection tests, and 50 disposable PostgreSQL tests.
All 1,896 collected backend cases passed across disjoint Windows runs and
separate runs for PostgreSQL and the Linux-only procfs case. All 304 frontend
tests passed with the saved fixtures enabled. Frontend lint,
type checking, the production build and both Docker image builds passed. Vite
reported its runtime-config and large-chunk warnings.

A source archive based on the current main commit validated the narrow
integration. Both images built, 183 frontend tests and the focused V8
and protection checks passed, and the Linux preview produced the same
Avocado JSON as the feature branch. The PR
preparation files in the local checkpoint directory record the branch
conflicts, exact file lists and commands for three reviewable commits.

## Persisted jobs and rollout

The worker reads the existing algorithm field, `settings.maxParts`, and up axis.
Queued V8 jobs use adaptive width when picked up by the updated worker.
Completed jobs continue to serve their recorded artifacts, and a matching
create-only Blob retry can finalize a job after an interrupted publication.
If an older worker wrote fixed-width bytes but did not finalize the job, a
retry that produces different bytes fails with the existing canonical artifact
conflict. The create-only path protects the stored bytes.

Use the existing release drain and admission workflow for the API, worker and
frontend. Reconcile interrupted fixed-width publications before the worker
changeover. In authenticated staging, check the adaptive Duck result and
artifact access and confirm that a model exceeding the minimum-width grid
bound still fails without publishing.

## Multipart GLB source preparation

High Fidelity skips merged texture atlases for multipart scenes. Scene
transforms and instanced geometry pass through the same flattening operation.
For final colouring, V8 samples supported default materials against their
primitive UVs and the flattened instance face ranges. Embedded base-colour
images are shared across primitives and instances, with an aggregate limit of
4,194,304 decoded pixels. A scene exceeding that budget retains fallback
colours throughout to avoid bias from the subset decoded before the limit.
Other unavailable samples leave the affected placements eligible for the
existing fallback. Shell planning continues to use its
incumbent colour evidence. High Fidelity rejects inputs that require Draco
decoding before mesh loading.

See the [source base-colour qualification](v8-source-colour-fidelity.md) for
matched Sheen Chair results and the regression controls.

The PR #127 checkpoint ran the Falcon 9 and Dragon 2 fixture
through the normal conversion job processor with local repository and Blob
fakes, no network, one CPU, 2 GiB of memory and a 900-second deadline.
The processor finished in 26.65 seconds with 312 MiB peak process RSS and
278 MiB peak cgroup memory. Its 509-piece canonical JSON matched the merged
V8.2B reference byte for byte. A separate audit of the published artifact found
one grounded component with 745 support edges. Its 14 verified part-colour
pairs and 97 instruction steps accounted for every placement. The ISS fixture
requiring Draco reached the normal safe conversion-failure state without
publishing an artifact.
