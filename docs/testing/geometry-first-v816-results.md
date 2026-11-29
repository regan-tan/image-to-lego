# V8.16 dependency-driven construction at 64 studs

The experiment holds the original 512 mm width, 64 × 64 × 160 grid,
512 mm-relative alignment, head ROI and 10,000-part hard cap fixed.
The effective head width is 22.135687985461033 studs. V8.15 Arm B
is the starting construction snapshot. V8.9 remains the selected
reference.

## Verified checkpoints

The private GLB SHA-256 is
`498b297b44ba6b4fce1547454290be06d2cd6ea977e46c266ba2c7d4f00f4456`.
The runner checked the V8.9, V8.12-A and V8.15 manifests, rebuilt
the historical and adaptive masks, and checked canonical physical
poses against LDraw and inventory rows. It independently rebuilt
the V8.9 and Arm B foundation mechanics and reproduced all frozen
fidelity summary fields and matched-view normal means. Arm C is an
archived diagnostic with independently replayed mechanics and a
digest-verified fidelity record. It is outside the construction trials.

| 64-stud record | V8.9 | V8.15 Arm B |
| --- | ---: | ---: |
| Parts / remaining slots | 7,507 / 2,493 | 7,534 / 2,466 |
| Subject / foundation parts | 6,908 / 599 | 6,935 / 599 |
| Full adaptive shell / reinforcement missing | 686 / 304 | 646 / 297 |
| Head adaptive shell / reinforcement missing | 326 / 76 | 298 / 70 |
| Full historical shell / reinforcement missing | 1,762 / 128 | 1,710 / 128 |
| Head historical shell / reinforcement missing | 587 / 14 | 548 / 14 |
| Observed head centres missing | 285 | 272 |
| Combined connector edges | 10,236 | 10,281 |
| Foundation interface edges / exact engagements | 880 / 2,044 | 880 / 2,044 |
| Subject ground placements | 364 | 364 |
| Cavity centres retained | 67,603 | 67,603 |

Both have one foundation-connected nominal component. The rebuild
found zero collisions, unsupported or ungrounded parts, isolated or
unevaluated configurations, and unauthorized body occupation. Arm B's
599 foundation placements and exact ground interface agree with
V8.9. Both preserve the same two inherited occupied cavity centres.
The material record distinguishes centre occupancy, positive-volume
intersection, full-cell occupancy and reviewed nominal body volume.

| Full-precision metric | V8.9 head | V8.9 full | Arm B head | Arm B full |
| --- | ---: | ---: | ---: | ---: |
| Normalized depth, % | 0.7538654506033301 | 1.1730029126657793 | 0.7459514826088571 | 1.1704280537540686 |
| Physical depth, mm·rays | 1259287.0548776248 | 1804611.3349412114 | 1245384.7645620923 | 1800063.300659366 |
| Silhouette IoU | 0.968863111871656 | 0.9015279036411897 | 0.968863111871656 | 0.9015279036411897 |
| Mean shared-ray error, mm | 3.5634331710124694 | 4.471716015533855 | 3.521629499981891 | 4.453341610555094 |
| Visible symmetric P95, mm | 5.5448713387457875 | 39.04333659435717 | 5.459624719438049 | 39.04333659435717 |
| Mean CIEDE2000 | 9.966623406989422 | 8.460736496479123 | 9.960318117271074 | 8.4601292700124 |
| Missing / excess rays | 6,206 / 4,520 | 51,667 / 2,583 | 6,206 / 4,520 | 51,667 / 2,583 |

[Independent replay](../../artifacts/v8/human-bust-64-v816/verified-baselines.json) ·
[Arm B exports](../../artifacts/v8/human-bust-64-v815/arm-b/) ·
[Shared masks](../../artifacts/v8/human-bust-64-v815/common-material-masks.npz)

## The four intrinsic omissions

All four cells are in adaptive and historical shell, are observed
within the source target, and are first-hit cells in the orthographic
projection. Three are in the crown. The original source-triangle
indices, nearest sample points, normals and local orientation
consistency are saved for each cell. Physical centres below use
the subject coordinate frame before the foundation offset.

| Grid centre | Physical centre, mm | Permitted covering poses | Receiver coordinates, LDU | Permitted poses producing that stud |
| --- | --- | --- | --- | ---: |
| (12, 33, 3) | (100, 268, 11.2) | 3005, 3024, two 11477 orientations | (250, 670, 24) | 0 |
| (27, 23, 158) | (220, 188, 507.2) | 3024 | (550, 470, 1264) | 0 |
| (27, 30, 158) | (220, 244, 507.2) | 3024 | (550, 610, 1264) | 0 |
| (29, 27, 158) | (236, 220, 507.2) | 3024 | (590, 550, 1264) | 0 |

Each cell had 272 centre-covering translations before strict
permission. The lower cell had 268 permission failures. Each
crown cell had 71 poses outside the grid and 200 permission
failures. The remaining poses have
exact receivers but no permissible pose producing a compatible
stud at the required elevation. The curved 11477 changes the
list of bodies that can cover the lower cell and leaves its
receiver requirement unchanged.

The scan enumerates all translations of 24 rectangular profiles
and 16 additional reviewed mixed-part orientation profiles.
Vertical supports only advance to a later layer, so one forward
pass exhausts that optimistic finite model. The rectangular mask
matches the V8.15 replay bit-for-bit. Allowing any legal ground
receiver, overlapping potential routes, and then even seeding
every actual Arm B stud as independently available still leaves
all four cells unreachable. This finding is limited to the
reviewed upright, integer-grid repertoire and the strict frozen
permission. Other connection directions, offsets, part families
and permission definitions would need separate verification.

[Four-cell pose and source evidence](../../artifacts/v8/human-bust-64-v816/intrinsic-four-cells.json) ·
[Connector plane maps](../../artifacts/v8/human-bust-64-v816/intrinsic-planes.npz)

## Dependency extraction and frozen controls

Arm B replays with 943 adaptive omissions. The empty-volume
rectangular bound reaches 939. The optimistic fixed-layout
add-only bound reaches zero. The search screens candidate bodies
for each missing cell and follows exact receiver coordinates down
to surviving studs. It records physical body or conservative hull
conflicts separately from envelope-only reservations. Whole owners
are immutable when they are ground parts or reviewed nonrectangular
stock. The extraction includes a retained-interface ledger and
may add eligible upper owners whose current direct ascending
supports would all disappear. It can carry compatible shared
poses and records mutually interfering alternative routes.

The planner allows four parts per local chain, five branches
per level, 240 pose checks per omission, three saved alternative
witnesses, and two owner-expansion passes. The final search
distributes its exterior budget across profiles and the support
budget across branches and levels. An initial candidate-order pilot
was preserved after a synthetic regression showed that large
catalogue forms could exhaust the exterior budget ahead of narrow
stock. The final run retained the original resource bounds.

The spatial and dependency arms share the 24-owner, 10 × 10 × 12
extent, 650-candidate and six-growth-part limits. Each model
uses a 0.6-second wall and 0.08-second deterministic CP-SAT
limit. R1 preserves old material, colours and exact boundary
engagements. R2 permits internal redistribution under the
existing mandatory coverage and retained-interface rules. The
dependency variants reserve useful complete bundles inside
the same shortlist. Every changed candidate needs the same
local depth, silhouette, colour and normal tolerances and a
nonnegative combined local depth gain. The local audit also
records bidirectional visible distances, missing and excess rays
and a screen-space curvature-weighted error. The final solver
incumbents pass existing exact clearance and attachment
validation followed by an independent whole-assembly rebuild.

Cohorts were frozen before solving. Development and fresh samples
cover exposed shell, head reinforcement, shared support, narrow
features, fragmented stock and inaccessible demand. The selection
excluded proximity to 33 archived V8.14 and V8.15 locations and
used region-scale seed separation. The four known intrinsic cells
and two reachable historical-only controls are separate
diagnostics. There is no reachable adaptive control in the starting
snapshot. All methods on a seed were evaluated against the same
starting assembly and a common review crop.

The principal gate required at least eight more previously
inaccessible adaptive centres than the strongest spatial arm on
fresh samples, at least two individual fresh wins against both
spatial arms, and nonnegative local continuous depth gain.
Development alone chooses which dependency formulation is judged
against that gate. If triggered, the live reconstruction is
limited to 14 groups and 84 new parts including growth within
the hard cap's existing 2,466 available slots.

[Dependency graph](../../artifacts/v8/human-bust-64-v816/construction-dependency-graph.json) ·
[Frozen cohorts](../../artifacts/v8/human-bust-64-v816/frozen-regions.json) ·
[Frozen policy](../../artifacts/v8/human-bust-64-v816/frozen-policy.json) ·
[Arm B capacity](../../artifacts/v8/human-bust-64-v816/arm-b-baseline/historical-capacity-bound.json)


## Controlled results and decision

The final graph screened 202,443 poses across the 943 adaptive
omissions. It found at least one exact retained-anchor route and a
bounded owner region for 652 omissions. Those witnesses omit
clearance conflicts among different proposed transactions and do
not certify an assembly. The four intrinsic omissions and the
remaining bounded-search misses have different diagnoses.

| Cohort | Method | Validated regions | Adaptive shell / reinforcement | Historical shell / reinforcement | Unique required / previously inaccessible adaptive | First-hit adaptive shell | Net parts | Local depth gain, mm·rays |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Development | Spatial R1 | 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 | 0 | 0 |
| Development | Spatial R2 | 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 | 0 | 0 |
| Development | Dependency R1 | 1 | 13 / 0 | 13 / 0 | 13 / 13 | 13 | +6 | 21,774 |
| Development | Dependency R2 | 1 | 13 / 0 | 13 / 0 | 13 / 13 | 13 | +6 | 21,774 |
| Fresh | Spatial R1 | 2 | 19 / 1 | 20 / 0 | 20 / 20 | 19 | +8 | 36,255 |
| Fresh | Spatial R2 | 2 | 19 / 1 | 20 / 0 | 20 / 20 | 19 | +8 | 36,255 |
| Fresh | Dependency R1 | 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 | 0 | 0 |
| Fresh | Dependency R2 | 1 | 10 / 0 | 10 / 0 | 10 / 10 | 10 | +6 | 10,290 |

The development success selected dependency R1 by the frozen
tie-break. It recovered 20 fewer fresh inaccessible cells than
the strongest spatial arm and won zero fresh groups. Even the
other dependency formulation recovered only half as many fresh
cells as either spatial result. Neither formulation verified stock
savings. No distinct historical reinforcement centres were
recovered in the development or fresh cohorts.

The spatial controls recovered four adaptive reinforcement centres
around a known diagnostic seed and kept the intrinsic target
cells unfilled. One spatial R2 diagnostic transaction opened an
optimistic add-only route to one still-missing reinforcement
centre. None of the accepted development or fresh transactions
opened an additional route to a still-missing adaptive centre.
The regional replays verified strict positive-volume permission
after each accepted transaction. The snapshot counts cannot be
summed as if they were one installed full-assembly change.

| Search | Screened | Shortlisted | Poses excluded at shortlist | OPTIMAL / FEASIBLE / INFEASIBLE / UNKNOWN | No model | All regional trial time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Spatial R1 | 9,248 | 8,049 | 1,199 | 8 / 5 / 0 / 4 | 1 | 51.0 s |
| Spatial R2 | 9,248 | 8,049 | 1,199 | 8 / 6 / 0 / 3 | 1 | 76.0 s |
| Dependency R1 | 6,189 | 5,915 | 274 | 8 / 4 / 0 / 2 | 4 | 50.1 s |
| Dependency R2 | 6,189 | 5,915 | 274 | 8 / 3 / 0 / 3 | 4 | 61.7 s |

Per formulation, the dependency arms shortlisted 27 complete route
bundles and excluded 13. The recorded owner totals over all windows
were 146 for dependency extraction and 221 for spatial extraction.
These reductions made the finite problem smaller. They did not
produce better fresh recovery. The validator rejected proposals that
crossed distinct existing connector groups or fragmented attachment
paths. Changed proposals also failed regional normal or continuous
depth checks. UNKNOWN denotes an unresolved finite model at the
solver limits. The candidate screening, bundle ledger and solver
objective bounds remain available in the full records.

The successful dependency example at `(31, 41, 105)` used an
8 × 3 × 12 owner region and a three-placement chain. It retained
all 18 external engagement coordinates. Its combined local depth
improved by 21,774 mm·rays, with most change in the rear view.
Mean visible source-to-part distance fell from 2.136 to 1.991 mm,
and mean part-to-source distance fell from 12.028 to 11.956 mm.
Symmetric visible P95 stayed at 21.373 mm. The rear
curvature-weighted capped error fell from 2.818 to 2.563 mm.
Mean CIEDE2000 moved from 8.1600 to 8.1592. The matched-view
normal angles and missing ray counts stayed unchanged. The
before-and-after close-up shows subtle surface fill on the
dark rear face using actual placements from the transaction.

[Regional totals and gated decision](../../artifacts/v8/human-bust-64-v816/regional-decision.json) ·
[All regional transactions](../../artifacts/v8/human-bust-64-v816/regional-comparison.json) ·
[Exact replay and reachability](../../artifacts/v8/human-bust-64-v816/regional-reachability.json) ·
[Dependency group diagram](../../artifacts/v8/human-bust-64-v816/dependency-group.png) ·
[Validated before-and-after example](../../artifacts/v8/human-bust-64-v816/dependency-before-and-after.png)

## Principal checkpoint, mechanics and promotion

The fresh result failed the frozen threshold, so the run stopped
before full-assembly reconstruction. V8.15 Arm B remains the best
evaluated construction checkpoint, with 7,534 parts and no V8.16
changes installed. Its canonical model, physical poses, LDraw,
inventory, authored GLB and export audit are the verified archived
exports. The matched whole-assembly renders show the source, V8.9
and Arm B. The dependency close-up is a separately labelled
regional transaction. There is no new V8.16 full-sculpture export.

| Frozen historical threshold | Denominator | Required | V8.9 occupied | Arm B occupied |
| --- | ---: | ---: | ---: | ---: |
| Full shell | 42,131 | 39,948 | 40,369 | 40,421 |
| Full reinforcement | 2,781 | 2,626 | 2,653 | 2,653 |
| Head shell | 9,979 | 9,293 | 9,392 | 9,431 |
| Head reinforcement | 994 | 971 | 980 | 980 |

Promotion still requires all 16,846 adaptive shell and 4,084
adaptive reinforcement centres, a head depth loss at or below
0.7161721780731636%, at most 2% relative full depth regression,
at most 0.005 IoU loss in either scope, at most +0.25 mean
CIEDE2000, at most +1° normal discrepancy per matched view,
independent mechanics and export checks, and visible improvement.
Arm B falls short on full adaptive coverage and head depth.
V8.9 remains selected.

[Principal stop record](../../artifacts/v8/human-bust-64-v816/principal-decision.json) ·
[Matched full](../../artifacts/v8/human-bust-64-v816/matched-full.png) ·
[Matched head](../../artifacts/v8/human-bust-64-v816/matched-head.png) ·
[Monochromatic full](../../artifacts/v8/human-bust-64-v816/full-monochromatic.png) ·
[Monochromatic head](../../artifacts/v8/human-bust-64-v816/head-monochromatic.png) ·
[Full depth errors](../../artifacts/v8/human-bust-64-v816/continuous-full-error.png) ·
[Head depth errors](../../artifacts/v8/human-bust-64-v816/continuous-head-error.png) ·
[Regional crop](../../artifacts/v8/human-bust-64-v816/recovered-exterior.png) ·
[Interior cutaway](../../artifacts/v8/human-bust-64-v816/interior-cutaway.png)

## Acceptance-policy audit

There are 16,247 orthographic first-hit centres in both shells.
They account for 96.4% of the adaptive shell and 38.6% of the
historical shell. In Arm B, 608 of the 646 missing adaptive shell
centres are first-hit, including all 298 missing head shell
centres. Neither reinforcement mask contains a first-hit centre.
One adaptive reinforcement centre overlaps source-observed
material, while none of the historical reinforcement centres do.
The four intrinsic omissions are observed and first-hit. They
represent 0.024% of adaptive shell and remain required.

These counts give distinct evidence about exposed resemblance and
algorithmically selected backing. A whole-assembly graph and exact
ground engagements can verify nominal connectivity and grounding.
Physical strength, clutch, tipping and assembly feasibility need
physical tests and independent load-path review. A future policy
study would need prospectively selected thresholds, held-out
source models, blind continuous geometry and colour comparisons,
physical samples with known failure cases and results under both
policies. The current policy remains frozen.

[Quantitative policy audit](../../artifacts/v8/human-bust-64-v816/promotion-policy-audit.json)

## Implementation and next experiment

- `backend/app/conversion/v815_support.py` shares the ascending scan with
  upright reviewed mixed profiles and optional actual stud seeds.
- `backend/app/conversion/v816_dependencies.py` generates exact witnesses,
  attributes conflicts and extracts complete owners with retained interfaces.
- `backend/app/conversion/v814_retiling.py` admits a bounded owner region and
  prioritizes complete route bundles while retaining spatial defaults.
- `backend/scripts/run_geometry_first_v815.py` exposes matched regional
  review and detailed appearance measurements for the offline comparison.
- `backend/scripts/v815_visuals.py` renders explicitly supplied archived
  or evaluated assembly rows using the same cameras.
- `backend/scripts/run_geometry_first_v816.py` verifies references, freezes
  cohorts, supervises trials and writes audits, comparisons and visual examples.
- `backend/tests/test_v816_dependencies.py` covers mixed occupancy,
  blocking attribution, exact alternatives, shared support, mutable ownership,
  immutable interfaces, bundle admission, both solver contracts and rollback.
- `docs/architecture/geometry-first-v8.md` and this report record the offline
  mechanism and measured decision.

A similar fixed-scale retiling round is unsupported by the fresh
results. The next controlled experiment should verify a small
set of alternative part or connector configurations specifically
for the four identified receiver coordinates. Entry criteria
should include reviewed manufactured part-colour combinations,
actual centre coverage, strict positive-volume clearance,
exact compatible engagement and independent mechanics. Then
measure whether the capability transfers to other sources. That
experiment would keep scale and the part budget fixed while
isolating a missing geometric or attachment capability.


## Runtime, verification and Windows reproduction

| Stage | Child wall time | Peak working set |
| --- | ---: | ---: |
| Reference and four-cell replay | 55.84 s | 361 MiB |
| Final dependency graph and cohort freeze | 34.91 s | 249 MiB |
| Regional comparisons | 247.58 s | 364 MiB |
| Principal gate evaluation | Under 1 s | 85 MiB |
| Visuals, reachability replay and policy audit | 109.55 s | 908 MiB |

The completed supervised stages total about 7.6 minutes including
process startup and reused reference replay. The runner recorded
explicit stage deadlines and checked a 1,500 MiB peak memory limit
at bounded checkpoints. The graph and solver limits appear in the
frozen policy. Earlier candidate-order results remain in the pilot
directory and were excluded from the final decision. The final pass
independently verified 47 manifest records and decoded 10 inspection
images.

All 153 targeted V8 and conversion tests passed, including the
prior capped-preview cases. Backend Ruff lint, changed-file
formatting, app and runner mypy, and the local Docker build passed.
A new full backend run was outside this verification. V8.15
isolated its Windows sandbox stall to asyncio loopback setup and
passed the isolated fake-service test with loopback access. No
full-suite or PostgreSQL integration pass is claimed here.

Git operations were read-only on
`feature/conversion-fidelity-improvements`. The existing tracked
diffs in `part_coordinates.py`, `part_geometry/README.md` and
`scripts/import_ldraw_geometry.py` were preserved, along with the
earlier untracked experiment files and ignored archives. The
benchmark made no paid calls and performed no deployment.

[Durable run state](../../artifacts/v8/human-bust-64-v816/run-state.json) ·
[SHA-256 artifact manifest](../../artifacts/v8/human-bust-64-v816/artifact-manifest.json)

Use the existing Python 3.12 backend environment, private frozen
GLB, archived V8.7/V8.9/V8.12-A/V8.15 artifacts, V8.14 regional
seed record and existing authored LDraw source. Use a new output
directory. Run the checks after the benchmark to leave its solver
wall budget available.

```cmd
cd /d C:\Users\Regan\Desktop\image-to-lego-reliability
set "V816_SOURCE=C:\Users\Regan\Desktop\lego-fidelity-experiments\inputs\sam_altman.glb"
certutil -hashfile "%V816_SOURCE%" SHA256
cd backend
.venv\Scripts\python.exe -m scripts.run_geometry_first_v816 "%V816_SOURCE%" --output ..\artifacts\v8\human-bust-64-v816-reproduction
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check app\conversion\v814_retiling.py app\conversion\v815_support.py app\conversion\v816_dependencies.py scripts\run_geometry_first_v815.py scripts\run_geometry_first_v816.py scripts\v815_visuals.py tests\test_v816_dependencies.py
.venv\Scripts\mypy.exe app
.venv\Scripts\mypy.exe -m scripts.run_geometry_first_v816 -m scripts.run_geometry_first_v815 -m scripts.v815_visuals --explicit-package-bases --follow-imports=silent
for %F in (tests\test_v8*.py) do @.venv\Scripts\python.exe -m pytest -q "%F"
.venv\Scripts\python.exe -m pytest -q tests\test_geometry_first_v8.py
cd ..
docker build --pull=false -t image-to-lego-api:local backend
git status --short --branch
git diff --check
```
