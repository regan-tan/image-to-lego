# V8.15 same-scale construction benchmark

V8.9 remains selected. Reconstructing its existing stock recovered 47
adaptive cells and improved head normalized depth loss by 1.05% with
27 additional parts. Demand-driven packing also improved the new
64-stud layout against the matched lookahead control. The new layout
still fell behind V8.9 on coverage and head fidelity. Both V8.15
assemblies satisfy independent nominal mechanical and export checks.
Neither is eligible for promotion.

## Frozen source, reference and masks

The original GLB SHA-256 is
`498b297b44ba6b4fce1547454290be06d2cd6ea977e46c266ba2c7d4f00f4456`.
The study holds the grid at 64 × 64 × 160, width at 512 mm and effective
head width at 22.135687985461033 studs. The source transform and evaluator
cameras and head ROI were replayed at this scale. The reference replay
verified 62 V8.9 manifest entries, 25 V8.12-A entries and 130 V8.14
entries. The V8.7 historical archive has a file-list manifest. Its
material, occupancy and boundary NPZ digests are recorded separately.

V8.9 has 7,507 parts, 6,908 in the subject and 599 in the foundation,
with 2,493 free slots at the 10,000-part cap. It has 10,236 connector
edges, 880 foundation interface edges and 2,044 exact foundation
engagements. Its complete canonical poses, LDraw rows, inventory and
GLB audit were verified. The V8.12-A assembly was independently
rebuilt from its archived poses and measured again. The 80-stud
assemblies were verified by digest and retained as archived comparisons.

The common masks preserve 42,131 historical shell centres and 2,781
historical reinforcement centres. Adaptive demand is 16,846 shell
and 4,084 reinforcement centres, replayed against the original
V8.12-A masks. The masks overlap across definitions. The head holds
9,979 historical shell and 994 historical reinforcement centres.
The V8.9 evaluator verified missing historical centres of 1,762 and
128 full, and 587 and 14 in the head. It found 285 missing observed
head centres inside the target. The intentional cavity mask contains
67,605 centres. V8.9 retains 67,603, with two inherited occupied
centres. R2 preserves that inherited material and introduces no
further positive-volume occupation outside the strict permission.

| Frozen V8.9 metric | Head | Full |
| --- | ---: | ---: |
| Normalized depth loss | 0.7538654506033301% | 1.1730029126657793% |
| Physical depth loss, mm·rays | 1,259,287.0548776248 | 1,804,611.3349412114 |
| Silhouette IoU | 0.968863111871656 | 0.9015279036411897 |
| Mean shared-ray error, mm | 3.5634331710124694 | 4.471716015533855 |
| Symmetric visible P95, mm | 5.5448713387457875 | 39.04333659435717 |
| Mean CIEDE2000 | 9.966623406989422 | 8.460736496479123 |
| Missing / excess rays | 6,206 / 4,520 | 51,667 / 2,583 |

| Frozen view, mean normal discrepancy | Head, degrees | Full, degrees |
| --- | ---: | ---: |
| Front | 45.56480850500142 | 37.84958180294184 |
| Side | 35.010003311925814 | 38.42900910333838 |
| Rear | 43.19033909888003 | 34.810550868299195 |
| Top | 43.23899388883258 | 30.65422703032699 |
| Opposite side | 34.94216852097373 | 39.79804720249865 |

The exact head threshold is 0.7161721780731636%. Promotion also requires
full depth loss no greater than 102% of V8.9, IoU loss at most 0.005 in
each scope, mean CIEDE2000 increase at most 0.25, per-view normal
increase at most 1°, complete adaptive coverage, all four historical
gates, independent mechanics and export checks, and visible improvement.

[Verified V8.9](../../artifacts/v8/human-bust-64-v815/verified-v89-baseline.json) ·
[Archive replay](../../artifacts/v8/human-bust-64-v815/verified-archives.json) ·
[Shared masks](../../artifacts/v8/human-bust-64-v815/common-material-masks.npz) ·
[Frozen policy](../../artifacts/v8/human-bust-64-v815/frozen-selection.json)

## Missing construction and capacity

The fixed-layout scan checked 3,155 placements and stayed below its
250,000-proposal limit. It propagates through verified rectangular
stud planes while respecting the existing body reservations. The
empty-volume scan starts from all permitted ground cells and allows
competing routes to overlap. Its four unreachable adaptive shell
centres are conditional on the upright rectangular repertoire and
historical permissions. The other 977 fixed-layout blocked adaptive
centres have an optimistic route in the empty-volume model. Those
routes can conflict and the empty-floor model does not establish a
simultaneous layout or a built foundation.

| V8.9 missing demand | Total | Direct | Additional optimistic fixed-layout route | Intrinsic route only | No intrinsic route under tested stock |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full adaptive shell | 686 | 7 | 2 | 673 | 4 |
| Full adaptive reinforcement | 304 | 0 | 0 | 304 | 0 |
| Head adaptive shell | 326 | 7 | 2 | 314 | 3 |
| Head adaptive reinforcement | 76 | 0 | 0 | 76 | 0 |
| Full historical shell | 1,762 | 8 | 2 | 1,748 | 4 |
| Full historical reinforcement | 128 | 0 | 0 | 128 | 0 |
| Head historical shell | 587 | 8 | 2 | 574 | 3 |
| Head historical reinforcement | 14 | 0 | 0 | 14 | 0 |

The diagnostic map links each missing six-neighbor component to its
bounding window, material intersections, first-hit projections,
regional source normal variation, nearby owners and exact connector
coordinates. Neighboring owners are possible blockers. Identifying
which stock can actually be moved requires a validated transaction.
Cell cost estimates are optimistic rectangle bounds for reachable
subsets. The reports preserve uncertain classifications if a
proposal scan truncates.

After Arm B recovery, all 943 remaining adaptive omissions lie
outside its optimistic add-only bound. Of those, 939 are reachable
in the empty-volume model. Arm C still has 1,075 adaptive omissions,
of which 14 reinforcement centres are reachable in its optimistic
add-only bound. The historical gates in Arm C also require major
additional backing. Even ignoring overlaps, Arm C remains 350 head
shell, 219 head reinforcement and 32 full reinforcement cells short
of their gates in the fixed-layout scan. The run limited the focused
recovery pass to
180 growth slots, allowed up to six extra parts per regional window,
and kept the unused allocation free. It spent no separate
historical-only backing allowance while these adaptive omissions
remained.

[Component diagnosis](../../artifacts/v8/human-bust-64-v815/missing-material-diagnosis.json) ·
[Reachability maps](../../artifacts/v8/human-bust-64-v815/arm-a/intrinsic-versus-fixed-layout.npz) ·
[Arm B capacity](../../artifacts/v8/human-bust-64-v815/arm-b/historical-capacity-bound.json) ·
[Arm C capacity](../../artifacts/v8/human-bust-64-v815/arm-c/historical-capacity-bound.json)

## Controlled construction mechanisms

The experiment froze 18 regions on V8.9 across projected shell,
head reinforcement, intrinsic no-route, narrow high-variation
features, fragmented stock and reachable controls. One per stratum
was held out from method selection. Every trial started from the
same snapshot and used a six-part growth allowance.

The archived V8.14 trial motivated the controls. At 80 studs its
add-only arm recovered two adaptive centres for 52 additional
parts, while greedy retiling recovered zero. CP-SAT recovered 26
adaptive and 77 unique required centres with 24 additional parts.
Its coverage-winning transactions recovered no historical
reinforcement, and its capacity-only pass validated zero savings.
The lookahead layout passed the numerical appearance gates with
8,466 parts and 1,534 free slots. It still missed 1,283 adaptive
shell and 412 adaptive reinforcement centres. Those results
motivated testing exact support reservations and candidate
dependencies on the same 64-stud input. They describe the tested
80-stud assemblies and their access limits.

R1 preserves old cells, manufactured colour and exact retained
engagements. R2 preserves covered adaptive, historical shell,
observed, projected and inherited cells. R2 can exchange internal
historical reinforcement at equal or higher count in both the full
and head scopes. Ground receivers and exact engagement coordinates
stay fixed. Other retained owners must preserve their original
attachment directions. A change still needs actual compatible
engagements, valid ascending support, retained-owner continuity,
closed body clearances and a passing local comparison on frozen
source-relative cameras. Limits are +2% depth loss, −0.005 IoU,
+1° mean normal discrepancy per view and +0.25 mean CIEDE2000.

Both regional searches keep the 10 × 10 × 12 maximum window,
24-owner limit, 650-pose shortlist, 0.6-second solver wall limit
and 0.08-second deterministic solver limit. R2 traces candidate
ancestors through exact compatible planes before shortlisting.
It can reserve a candidate and its dependencies together. Local
source projections drive exterior priority and appearance review
tests against continuous geometry. Candidate generation keeps
overlapped old colour. With no overlap, R2 tries the nearest
reviewed compatible stock colour as a prior. The full recolouring
pass samples only new recovery or newly constructed stock.

| Selection windows | Adaptive shell | Adaptive reinforcement | Historical shell | Historical reinforcement | Unique required | Previously inaccessible | Net parts | Trial time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Add-only | 5 | 0 | 5 | 0 | 5 | 0 | +5 | 12.24 s |
| R1 exact | 18 | 7 | 31 | 0 | 31 | 29 | +15 | 20.55 s |
| R2 demand-preserving | 27 | 7 | 38 | 0 | 38 | 36 | +17 | 64.22 s |
| Fixed-layout demand routes | 2 | 0 | 2 | 0 | 2 | 0 | +2 | 9.86 s |

R2 was selected for 27 first-hit adaptive shell gains versus R1's
18. It introduced seven additional engagement coordinates in the
selection set with all previously engaged coordinates retained.
Coverage-winning transactions removed zero old centres and saved
zero net parts. In the held-out set R1 recovered 14 adaptive
centres and 21 unique required centres in 12 parts. R2 recovered
eight adaptive and nine unique required centres in six parts.
Each recovered eight first-hit shell centres. R2's selection-set
advantage did not repeat on the holdout at the same scale.

Across all 18 windows each solver screened 11,309 poses and
shortlisted 8,682. The candidate cap excluded 2,627 poses per
arm. R2 retained 119 adaptive bundles extending outside the
ordinary shortlist. Its selected demand candidates with a recorded
support path retained those dependencies. R1 produced six OPTIMAL,
eight FEASIBLE and four UNKNOWN results. R2 produced six OPTIMAL,
nine FEASIBLE and three UNKNOWN results. Solver wall times summed
to about 5.1 seconds per arm. These statuses describe the finite
candidate models. A solver incumbent can still fail the independent
validator. The rejections include existing disconnected local
owner groups, fragmented replacement paths and a side-normal
regression. Matched local replays measured geometry and colour on all
15 changed snapshots. Seven changed control snapshots exceeded the R2
colour tolerance, and one exceeded its side-normal tolerance. The
regional records retain candidate poses, bounds,
objective bounds, exact added and removed interfaces, and patch
appearance comparisons.

[Frozen regions](../../artifacts/v8/human-bust-64-v815/frozen-regions.json) ·
[Regional comparison](../../artifacts/v8/human-bust-64-v815/regional-comparison.json) ·
[Selection record](../../artifacts/v8/human-bust-64-v815/regional-selection.json) ·
[Localized geometry and colour](../../artifacts/v8/human-bust-64-v815/regional-appearance.json) ·
[Validated replacement example](../../artifacts/v8/human-bust-64-v815/regional-before-and-after.png)

## Matched initial planning and principal reconstruction

The fresh arm planned 24 spatially separated difficult targets with
priority for first-hit shell, head demand and feature-rich regions.
It used a five-level local descending search with at most ten
alternatives per level and 900 pose proposals per target. A
separate chain of at most 64 stock owners may tie into the
ground from the matched lookahead layout. The global reservation
limit was 360 poses. Four routes used anchors already reserved
by another route. The planner evaluated 205 route alternatives
and reserved 297 poses across 14 successful targets. All 297
were built. Ten targets produced no installed plan, and no
reserved pose was left unfulfilled. The measured plans used
two to 47 parts apiece, including necessary existing control
stock reused as support. Their bodies conflicted with 56 distinct
owners in the matched control. None of these examples built two
new consumers in a single route, though a deterministic regression
exercises the shared top-support branch.

Compared with the matched lookahead control, the planned initial
layout occupied 103 new adaptive centres and lost 72, a net
gain of 31. Its total part count rose by 16 and its head depth
loss improved by 1.44% relative to the control. The head gained
33 covered adaptive centres. No newly covered stock created an
additional optimistic route to a still-unfilled cell that was
also unfilled in the control. Thus the observed benefit is
building a better subset during packing. It did not solve the
remaining inaccessible regions.

| 64-stud checkpoint | Parts / free | Full adaptive missing shell / reinforcement | Head adaptive missing shell / reinforcement | Head / full depth loss |
| --- | ---: | ---: | ---: | ---: |
| V8.9 frozen | 7,507 / 2,493 | 686 / 304 | 326 / 76 | 0.753865% / 1.173003% |
| V8.12-A diagnostic | 5,488 / 4,512 | 737 / 307 | 377 / 158 | 0.799758% / 1.184897% |
| V8.14 lookahead at 64 studs | 5,150 / 4,850 | 798 / 317 | 425 / 199 | 0.807292% / 1.186410% |
| V8.15 existing reconstruction | 7,534 / 2,466 | 646 / 297 | 298 / 70 | 0.745951% / 1.170428% |
| V8.15 planned initial | 5,166 / 4,834 | 783 / 301 | 407 / 184 | 0.795671% / 1.183841% |
| V8.15 planned and recovered | 5,176 / 4,824 | 782 / 293 | 407 / 176 | 0.795671% / 1.183797% |

Arm B retiling recovered 42 adaptive and 47 unique required
centres for 23 new slots. Recovery added five adaptive shell
centres with four additional pieces. The head still has 272
missing observed centres. Arm C retiling recovered three adaptive
centres and seven unique required centres with five extra parts.
Recovery added six adaptive and 14 unique required centres with
another five parts. The separate head exterior pass scored five
of 90 attempted configurations. An existing verified slope
produced a nominal local improvement on 273 rays at seed
`(37, 41, 116)`. The pass rolled back the transaction because it
lost covered mandatory material. No such patch entered the final
model.

The existing and fresh arms have different historical coverage,
and the fresh arm also covers different subsets than V8.12-A.
Their part counts therefore do not establish equivalent efficiency.

[Initial layout comparison](../../artifacts/v8/human-bust-64-v815/initial-layout-comparison.json) ·
[Planned anchors](../../artifacts/v8/human-bust-64-v815/arm-c/before/initial-packing.json) ·
[Support example](../../artifacts/v8/human-bust-64-v815/support-before-and-after.png) ·
[Principal comparison](../../artifacts/v8/human-bust-64-v815/principal-comparison.json)

## Historical gates and geometry

The counts below apply the V8.9 fractions minus exactly one
percentage point to the original 64-stud denominators.

| Historical gate | Denominator | Required | V8.9 | Arm B | Arm C final |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full shell | 42,131 | 39,948 | 40,369 | 40,421 | 34,103 |
| Full reinforcement | 2,781 | 2,626 | 2,653 | 2,653 | 1,712 |
| Head shell | 9,979 | 9,293 | 9,392 | 9,431 | 8,402 |
| Head reinforcement | 994 | 971 | 980 | 980 | 447 |

| Continuous metric | Arm B head | Arm B full | Arm C head | Arm C full |
| --- | ---: | ---: | ---: | ---: |
| Physical depth loss, mm·rays | 1,245,384.76 | 1,800,063.30 | 1,321,339.33 | 1,820,025.74 |
| Mean shared-ray depth, mm | 3.52163 | 4.45334 | 3.71973 | 4.51833 |
| Visible symmetric P95, mm | 5.45962 | 39.04334 | 5.91463 | 39.04354 |
| Silhouette IoU | 0.968863 | 0.901528 | 0.964745 | 0.899804 |
| Mean CIEDE2000 | 9.96032 | 8.46013 | 10.03445 | 8.47394 |
| Missing / excess rays | 6,206 / 4,520 | 51,667 / 2,583 | 8,068 / 4,184 | 52,265 / 2,435 |

Arm B lowered physical head loss by about 13,902 mm·rays. Its
mean normal discrepancies, silhouette and missing or excess
ray counts match V8.9. The matched comparison shows
localized surface fill and depth changes within the existing
outline. At the matched full and head scales these changes are hard
to distinguish. The localized examples show the restored stock. The
head sheets still show stepped cheeks and high-contrast blocks in
the hair. Arm C passes the full geometry and silhouette gates,
and stays within the permitted colour and matched-view normal
changes. Its largest normal increase is about 0.615° for the
head top view. It fails the head depth gate and every historical
coverage gate. Full precision and all per-view errors are in the
individual fidelity records.

[Matched full](../../artifacts/v8/human-bust-64-v815/matched-full.png) ·
[Matched head](../../artifacts/v8/human-bust-64-v815/matched-head.png) ·
[Monochromatic head](../../artifacts/v8/human-bust-64-v815/head-monochromatic.png) ·
[Monochromatic full](../../artifacts/v8/human-bust-64-v815/full-monochromatic.png) ·
[Head depth errors](../../artifacts/v8/human-bust-64-v815/continuous-head-error.png) ·
[Full depth errors](../../artifacts/v8/human-bust-64-v815/continuous-full-error.png) ·
[Recovered region](../../artifacts/v8/human-bust-64-v815/recovered-exterior.png) ·
[Interior cutaway](../../artifacts/v8/human-bust-64-v815/interior-cutaway.png)

## Validation and exports

Arm B preserves all 599 V8.9 foundation poses, the 364 ground
placements, 880 foundation interface edges and 2,044 exact
engagements. The mechanically validated subject and foundation have
10,281 edges total. It retains the same 67,603 cavity centres.
Arm C has 456 foundation pieces, 861 interface edges, 2,076 exact
engagements and 6,939 edges in total. It retains all 67,605 cavity
centres. Independent rebuilding verified one foundation-connected
component per assembly, zero collisions, zero unsupported,
ungrounded or isolated parts, zero unevaluated configurations,
and zero unauthorized material intrusions. The checks cover
nominal connector compatibility and body clearance. Strength,
clutch, tipping and human build sequence remain unevaluated.

All connected principal and initial checkpoints have canonical
placement and physical-pose JSON, LDraw, inventory and authored
GLB. The final GLBs contain 1,839,122 authenticated authored
triangles for Arm B and 1,664,704 for Arm C with zero visual
proxies. Both passed authored geometry and manufactured-colour
round-trip comparison against their canonical poses and inventories.

[Arm B checkpoint](../../artifacts/v8/human-bust-64-v815/arm-b/) ·
[Arm C initial checkpoint](../../artifacts/v8/human-bust-64-v815/arm-c/before/) ·
[Arm C final checkpoint](../../artifacts/v8/human-bust-64-v815/arm-c/)

## Code and operational boundaries

- `backend/app/conversion/packing_v8.py` installs verified planned
  reservations at their connector layers and protects future reserved bodies.
- `backend/app/conversion/v814_retiling.py` adds optional demand
  preservation, dependency bundles, interface grouping and solver diagnostics.
- `backend/app/conversion/v815_support.py` implements the empty-volume
  scan and bounded descending exact placement planning.
- `backend/scripts/run_geometry_first_v813.py` normalizes visible
  distances to measured physical source width.
- `backend/scripts/run_geometry_first_v814.py` exposes the common
  evaluator with the diagnostic label and inherited-cavity parameters.
- `backend/scripts/run_geometry_first_v815.py` supervises source and
  archive replay, benchmark arms, reporting, refinement and checkpoint ranking.
- `backend/scripts/v815_visuals.py` renders matched authored assemblies,
  kernel-evaluator depth error and verified examples.
- `backend/tests/test_v815_construction.py` covers exact planes, shared
  dependencies, reservation and cap handling, redundant-stock restructuring,
  retained interfaces, rejection rollback, shortlist bundles and ranking.
- `docs/architecture/geometry-first-v8.md` records the offline design.
- `docs/testing/geometry-first-v815-results.md` records the benchmark and reproduction steps.

The existing backend and container manifests supply every dependency.
The confirmation benchmark used no paid providers or remote application
services. Git was read-only on `feature/conversion-fidelity-improvements`.
The three tracked diffs present at the start remained in
`backend/app/conversion/part_coordinates.py`, `part_geometry/README.md`
and `scripts/import_ldraw_geometry.py`. Existing untracked work and
archive directories were retained. Private experiment outputs are under
the ignored artifact path.


## Runtime and verification

| Stage | Child wall time | Peak working set |
| --- | ---: | ---: |
| Reference replay with verified V8.9 fidelity reused | 39.22 s | 351 MiB |
| Controlled regional trials | 156.53 s | 341 MiB |
| Existing reconstruction | 129.73 s | 784 MiB |
| Matched lookahead control | 46.25 s | 645 MiB |
| Planned fresh construction | 189.00 s | 733 MiB |
| Exterior refinement | 23.59 s | 395 MiB |
| Regional appearance replay | 68.23 s | 310 MiB |
| Authored renders and depth maps | 221.95 s | 907 MiB |

Each supervised stage has an explicit wall deadline. Peak working
set was checked at bounded checkpoints with a 1,500 MiB limit.
The stock packer used a four-million-operation cap, and recovery
scans allowed 250,000 proposals. The planned initial pack performed
559,616 stock operations. The durable run state retains completed
checkpoints and the interrupted pilot logs are available separately.
The final pass independently verified 167 manifest entries and decoded
12 inspection sheets.

The targeted suite passed 146 conversion and V8 tests, including the
previous capped-preview cases. Backend Ruff lint, changed-file formatting,
app and V8.15 runner mypy, and the local Docker build passed. The isolated artifact-URL
test stalled at Windows `socket.accept` in the asyncio socketpair setup
inside the sandbox. The same fake-service test passed with local loopback
access outside the sandbox. The broader backend run advanced beyond
that fixture with local loopback access. It was stopped before completion
and has no suite-level result. PostgreSQL integration was excluded.

[Durable run state](../../artifacts/v8/human-bust-64-v815/run-state.json) ·
[Artifact SHA-256 manifest](../../artifacts/v8/human-bust-64-v815/artifact-manifest.json)

## Windows CMD reproduction

Use the existing Python 3.12 environment and the original private GLB.
The archived checkpoints and authored LDraw source are inputs. Use a
new output path so the verified benchmark and its pilots remain in place.

```cmd
cd /d C:\Users\Regan\Desktop\image-to-lego-reliability
set "V815_SOURCE=C:\Users\Regan\Desktop\lego-fidelity-experiments\inputs\sam_altman.glb"
certutil -hashfile "%V815_SOURCE%" SHA256
cd backend
.venv\Scripts\python.exe -m scripts.run_geometry_first_v815 "%V815_SOURCE%" --output ..\artifacts\v8\human-bust-64-v815-reproduction
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check app\conversion\packing_v8.py app\conversion\v814_retiling.py app\conversion\v815_support.py scripts\run_geometry_first_v813.py scripts\run_geometry_first_v814.py scripts\run_geometry_first_v815.py scripts\v815_visuals.py tests\test_v815_construction.py
.venv\Scripts\mypy.exe app
for %F in (tests\test_v8*.py) do @.venv\Scripts\python.exe -m pytest -q "%F"
.venv\Scripts\python.exe -m pytest -q tests\test_geometry_first_v8.py
.venv\Scripts\python.exe -m pytest -q -m "not postgres_integration"
cd ..
docker build --pull=false -t image-to-lego-api:local backend
git status --short --branch
git diff --check
```

Add `--resume` with the same output directory after an interrupted
supervised run. The supervisor retains the previous attempt and reuses
successful checkpoints.

## Selection and next decision

Arm B is the strongest incomplete diagnostic under the frozen ranking.
It passes the four historical gates and independently verifies nominal
mechanics and exports. Its geometric improvement is measurable and
localized. It falls short of the 5% head improvement and complete
adaptive coverage requirements. Arm C demonstrates a narrower result:
reserving verified future attachment paths improves the matched
lookahead layout at the original scale. Its coverage and fidelity
still fall below the selected assembly.

Keep V8.9 selected and keep both V8.15 exports for inspection.
The four intrinsic no-route cells and the 939 remaining adaptive cells
with empty-volume routes in Arm B point to different problems.
Increasing the part allotment alone cannot reach the latter in the
current fixed layout. Further same-scale work is justified only with
a targeted method for recovering connected groups of blocked owners
while preserving their exact boundary and the head geometry. Freeze
a separate validation set for that method, given R2's holdout result.
A different physical scale, structural requirement or part repertoire
would be a separate benchmark. These measurements apply to this
source and the tested stock and permission rules.

