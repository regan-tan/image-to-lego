# V8.14 support-aware construction and regional retiling

The experiment used the original 80-stud transform, strict historical
permission, the original adaptive demand and the 10,000-part combined
cap. It used the existing reviewed part repertoire and manufactured
palette. V8.14 runs through an offline script.

## Verified checkpoints

The untouched GLB matched SHA-256
`498b297b44ba6b4fce1547454290be06d2cd6ea977e46c266ba2c7d4f00f4456`.
The runner verified the V8.9, V8.12-B and V8.13 artifact manifests.
It replayed physical pose, LDraw and inventory agreement, independently
checked the foundations and connector graphs, and replayed the
continuous source-relative measurements. The 80-stud replay checked
the original V8.12 masks against the source and the saved V8.13
classification against the V8.12 occupied centres.

| Assembly | Width | Subject / foundation / total | Head / full normalized depth loss | Adaptive shell / reinforcement missing | Historical shell / reinforcement missing |
| --- | ---: | ---: | ---: | ---: | ---: |
| V8.9 selected reference | 64 | 6,908 / 599 / 7,507 | 0.7538654506033301% / 1.1730029126657793% | — | 1,762 / 128 |
| V8.12-B | 80 | 8,201 / 816 / 9,017 | 0.6318369742434233% / 1.0256545902696208% | 1,163 / 591 | 13,056 / 2,080 |
| V8.13-B | 80 | 9,184 / 816 / 10,000 | 0.6317038329952772% / 1.02464501359856% | 1,144 / 572 | 5,522 / 1,764 |

V8.12-B and V8.13-B shared 581 ground placements, 1,305 foundation
interface edges and 3,524 exact foundation engagements. V8.13-B
retained 144,116 intentional cavity cells. It had one foundation-connected
nominal component and zero collisions, unsupported, ungrounded,
isolated, unevaluated or historically protected intersections.
The 640 mm transform gave an effective head width of
27.66960998182629 studs.
V8.13-B head/full silhouette IoU was 0.9709929330 / 0.9092945172
and mean CIEDE2000 was 9.859860790 / 8.366440313.

[Verified 80-stud baselines](../../artifacts/v8/human-bust-80-v814/verified-baselines.json) ·
[Verified V8.9](../../artifacts/v8/human-bust-80-v814/verified-v89-baseline.json) ·
[Historical V8.13 comparison](geometry-first-v813-results.md)

## Why the fixed construction ran out of options

V8.13 spent 983 pieces to recover 7,850 required centres, including
38 adaptive centres. The optimistic rectangular attachment map found
routes to just 85 of 1,754 original adaptive omissions. It allowed
competing candidate bodies to overlap in that estimate. At the cap,
1,069 first-hit adaptive shell omissions remained. The shell-only
weighted lower bound was 1,200 extra parts around the V8.12-B layout,
217 over its free slots. Full and head historical reinforcement had
separate optimistic reachability shortfalls with unlimited slots
under the tested insertions. The V8.13 single-stock consolidation
control checked 23,795 footprints and saved zero pieces. These
numbers describe the tested fixed layouts and rectangular repertoire.

The four historical targets were derived independently from the V8.9
fractions minus one percentage point, rounded up at the 80-stud
denominators. Full shell requires 66,601 occupied centres and full
reinforcement requires 5,039. Head shell requires 15,054 and head
reinforcement requires 1,747. Head demand is included in full scope.
Adaptive shell and reinforcement each require complete coverage.

## Construction and validation

- `v814_retiling.py` starts with missing material and selects complete
  owners in a nominal 5 × 5 × 6 stud/plate neighborhood. Expansion
  admits windows up to 10 × 10 × 12 and at most 24 owners. It retains
  ground, specialist pieces and external receivers. Originally covered
  cells keep their colour and occupancy. Candidates use the original
  permission and existing catalogue. The assembly index applies
  geometry, exact receiver, direct support and external path checks
  before commit. Optional equivalent-interface mode still checks the
  retained attachment directions and paths. The principal search uses
  exact external engagements.
- The regional controls use the V8.13 queue in the same window, a
  deterministic supported greedy search, and one-worker OR-Tools
  CP-SAT 9.15.6755. The two replacement arms share their candidate pool.
  The model uses one Boolean per shortlisted pose, exact old-cell
  coverage, at most one body per cell, exact boundary connector
  coverage, an ascending predecessor constraint for each unsupported
  candidate, and explicit part limits. It ranks adaptive recovery,
  first-hit adaptive recovery, part savings and additional historical
  fill. Each model has a 0.6-second wall-clock and 0.08-second
  deterministic-time limit. The bounded shortlist keeps original
  stock and considers up to 650 total candidates, preferring useful
  adaptive body, old body and the three-level support corridor below
  adaptive demand. Candidate exclusions limit the conclusions.
- `packing_v8.py` adds an optional lookahead to the existing bottom-up
  packer. It scores each part's coverage and the direct or lateral
  one-stud bridge opportunities at its actual upper connector plane.
  One- and three-plate pieces therefore expose different future
  opportunities. It gives extra weight to reinforcement from the
  real masks and retains the existing deterministic tie-breaks.
  Permission and occupancy still exclude already consumed material.
  These opportunity scores are local estimates of future attachment.
- `v813_coverage.py` accepts a bounded control window and a
  recovery policy that reserves capacity for adaptive material.
  A historical-only support part can be inserted with its attached
  adaptive consumer in a validated transaction. Broad low-priority
  fill stays unspent while the measured gates remain out of reach.
- `run_geometry_first_v814.py` supervises replay, region trials,
  principal construction, independent audits and visualization.
  `run_geometry_first_v813.py` exposes the existing exporter and
  matching-camera renderer to the companion `v814_visuals.py` script.
  No runtime dependency changed.

Independent validation rebuilds the subject and foundation graph,
checks the 10,000 cap, verifies manufactured colours and clearance,
and checks distinct cell-centre, full-cell, partial-volume and nominal
physical-volume measurements. Both layers of validation assess nominal
mechanical compatibility. Physical strength, clutch, tipping and
human assembly feasibility are outside those measurements.

## Controlled regional results

The 15 frozen regions cover projected shell with no route, head
reinforcement with no route, adaptive reinforcement elsewhere, large
historical backing components and reachable adaptive controls. Every
trial starts from V8.12-B and has a six-part net growth allowance.
Whole-assembly mechanics were rebuilt for every changed trial.
The controls are independent snapshots, so their gains cannot be
added to a whole-assembly gain without replaying the transactions.

| Search | Adaptive shell | Adaptive reinforcement | Unique required cells recovered | Seed cells recovered | Net parts | Trial time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Scoped V8.13 add-only | 1 | 1 | 252 | 3 | +52 | 67.3 s |
| Deterministic whole-owner greedy | 0 | 0 | 0 | 0 | 0 | 3.4 s |
| Whole-owner CP-SAT | 6 | 20 | 77 | 3 | +24 | 33.9 s |

The add-only control recovered 249 historical shell and three
historical reinforcement cells. The CP-SAT coverage-winning
transactions recovered 77 historical shell cells, including adaptive
overlap, and no historical reinforcement. CP-SAT was chosen for the
principal arms because it recovered more adaptive material on the
same frozen samples. A separate capacity-only pass asks for
strictly fewer stock pieces even when the coverage-first optimum
would spend pieces.

The first unfiltered pilot reached the 150-second regional deadline.
Many broad windows exceeded the candidate ceiling before solving.
The successful comparison reused the verified source, masks and
frozen seeds, shortlisted demand/stock/support candidates and reused
isolated snapshots of the starting index. No candidate limit or
deadline was raised. Candidate records include pool size, omissions,
CP-SAT status and branches, removed and added poses, engagement
counts and independent transaction rejection reasons.

[Frozen regions](../../artifacts/v8/human-bust-80-v814/frozen-regions.json) ·
[Regional comparison](../../artifacts/v8/human-bust-80-v814/regional-comparison.json) ·
[Unfiltered pilot](../../artifacts/v8/human-bust-80-v814/unfiltered-regional-pilot/)

## Bridge and compact observations

Bridge-first region replay removed 52 whole pieces and installed 76,
recovering 26 adaptive centres and 77 unique required centres. It
opened optimistic routes to three still-unfilled adaptive cells
and zero historical reinforcement cells. Adaptive-first recovery
added 29 pieces, of which ten were support pieces with no direct
adaptive gain. It recovered a further 28 adaptive and 74 unique
required centres. The combined gain was 151 unique required centres
per 53 added parts, or 2.85 per part. There were 16 fewer adaptive
omissions than in V8.13-B and 930 unspent slots.

Measured against the bridge-first starting layout, the shell-only
bound moved from 1,200 required parts with 983 free to 1,178 with
959 free after replacement. After adaptive recovery it was 1,165
with 930 free, a 235-part shortfall. The optimistic full and head
historical reinforcement shortfalls remained 60 and 290 cells
even with no slot limit. These are conditional reachability and
packing bounds around the measured assemblies.

The compact preflight was reproduced at 7,455 subject and 813 foundation
parts, totaling 8,268 after 964,390 packing operations. It had 1,732
spare parts and 2,014 missing adaptive centres, reproducing the
735-part advantage and 252 additional omissions against the
9,003-part unrefined bridge-first preflight. Against refined V8.12-B,
compact omitted 260 more adaptive cells, had only seven directly
attachable adaptive omissions versus 16, and 80 optimistically
reachable versus 85. It had 448 subject connector groups before
foundation versus 376 in V8.12-B, and fewer occupied centres
(57,647 versus 60,443). Greater budget headroom did not open
the missing attachment routes. Its initial head/full normalized
depth losses were 0.648494% / 1.030288%, with mean CIEDE2000
9.827019 / 8.358554.

The compact layout had spare capacity above its full-shell
optimistic lower bound of 1,526 parts. Its head shell and the full
and head historical reinforcement gates were unreachable in the
rectangular add-only bound. The evaluated compact recovery added
28 parts, recovered 25 adaptive and 114 unique required centres,
and retained 1,704 free parts. It ended with 1,989 missing adaptive
centres, 289 more than the rebuilt bridge arm.

[Bridge budget and recovery](../../artifacts/v8/human-bust-80-v814/bridge/construction-accounting.json) ·
[Compact pre-recovery inspection](../../artifacts/v8/human-bust-80-v814/compact/before/) ·
[Compact budget and recovery](../../artifacts/v8/human-bust-80-v814/compact/construction-accounting.json)

## Support-aware initial construction

The single lookahead run completed 951,487 packing operations. Its
first connected checkpoint had 7,626 subject and 814 foundation
parts, totaling 8,440. Relative to reproduced compact stock it
spent 172 more pieces and left 298 fewer adaptive omissions,
including 255 fewer adaptive reinforcement omissions. Head historical
reinforcement rose from 974 to 1,133 occupied centres. Relative to
refined V8.12-B it saved 577 pieces and initially left 38 fewer
adaptive omissions. The 65 optimistically reachable missing adaptive
cells fell below bridge-first's 85. The lookahead improved which
reinforcement was built during packing and still left many missing
shell cells outside the tested support routes.

The reconstructed foundation supported 579 subject ground pieces
through 1,336 interface edges and 3,513 exact engagements.
Final local changes retained those receivers and engagements.
The full historical reinforcement threshold became reachable in
the optimistic insertion model, with a separate 541-part lower
bound. The final layout still needed 1,585 parts for full shell in
the same model. Head shell and head reinforcement had conditional
reachability shortfalls of 119 and 128 cells, respectively.

[Support-aware initial checkpoint](../../artifacts/v8/human-bust-80-v814/support-aware/before/) ·
[Support-aware packing diagnostics](../../artifacts/v8/human-bust-80-v814/support-aware/initial-packing.json)

## Principal comparison and promotion

The support-aware layout accepted no regional replacements on the
frozen seeds. Adaptive-first recovery added 26 pieces with nine
support pieces that had no direct adaptive gain. It recovered 21
adaptive and 95 unique required centres, or 3.65 unique centres
per added part. It ended 551 parts below V8.12-B with 59 fewer
adaptive omissions. The 15-window savings-only trial on V8.12-B
found zero validated savings. Thirteen shortlisted models were
infeasible under the strict savings constraint, one region had
insufficient removable stock, and one had no eligible owners.

| Connected checkpoint | Parts / free slots | Full adaptive missing shell / reinforcement | Head adaptive missing shell / reinforcement | Head / full normalized depth loss |
| --- | ---: | ---: | ---: | ---: |
| Bridge reconstructed | 9,070 / 930 | 1,139 / 561 | 548 / 355 | 0.631039% / 1.024481% |
| Compact initial | 8,268 / 1,732 | 1,335 / 679 | 653 / 370 | 0.648494% / 1.030288% |
| Compact recovered | 8,296 / 1,704 | 1,328 / 661 | 652 / 363 | 0.648103% / 1.029843% |
| Support-aware initial | 8,440 / 1,560 | 1,292 / 424 | 649 / 195 | 0.642901% / 1.028735% |
| Support-aware recovered | 8,466 / 1,534 | 1,283 / 412 | 646 / 194 | 0.641629% / 1.028025% |

| Historical gate | Required | V8.13-B occupied | Bridge occupied | Compact occupied | Support-aware occupied | Support-aware deficit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Full shell | 66,601 | 64,719 | 57,336 | 54,571 | 54,314 | 12,287 |
| Full reinforcement | 5,039 | 3,574 | 3,258 | 3,190 | 3,414 | 1,625 |
| Head shell | 15,054 | 14,157 | 13,867 | 13,547 | 13,476 | 1,578 |
| Head reinforcement | 1,747 | 970 | 969 | 974 | 1,133 | 614 |

All three final assemblies pass the frozen numerical appearance
gates. All three miss both complete adaptive coverage and every
historical threshold. The separately frozen V8.13 diagnostic
ranking selects the recovered support-aware layout with 1,695
adaptive omissions, five fewer than the reconstructed bridge.
The bridge carries more historical shell and has lower normalized
depth loss. **V8.9 remains the selected assembly.**

[Principal comparison](../../artifacts/v8/human-bust-80-v814/principal-comparison.json) ·
[Capacity-only retiling](../../artifacts/v8/human-bust-80-v814/capacity-only-regional-retiling.json) ·
[Spatial material and reachability](../../artifacts/v8/human-bust-80-v814/material-by-feature-region.json)

## Fidelity and exports

| Support-aware metric | Head | Full |
| --- | ---: | ---: |
| Shared-ray mean absolute depth | 3.6821 mm | 4.7171 mm |
| Source-to-LEGO visible surface mean | 2.6409 mm | 11.8872 mm |
| LEGO-to-source visible surface mean | 2.7793 mm | 2.6008 mm |
| Symmetric visible surface P95 | 6.6054 mm | 36.3430 mm |
| Silhouette IoU | 0.971580 | 0.909409 |
| Mean CIEDE2000 | 9.844827 | 8.360840 |
| Unweighted P95 CIEDE2000 | 14.869791 | 14.362271 |
| Missing / excess rays | 6,868 / 2,966 | 47,835 / 1,777 |

Mean source-relative normal angles on the support-aware head span
34.69° to 45.61° across the frozen views, and 29.08° to 39.64°
for the full assembly. The fidelity records contain exact per-view
angles, coverage rays and physical depths. The localized comparison
records the changes in depth, normals and CIEDE2000 for each
region with changed poses.

In the matched authored renders, the 80-stud diagnostic resolves
some of the chin, jaw and neck transitions more finely than V8.9.
Dark colour blocks still interrupt the hair profile, and the
shoulder and lower edge retain stepped, discontinuous regions.
The diagnostic appears close to V8.12-B and V8.13-B at full
sculpture scale. The successful bridge replacement view shows an
actual transaction at seed `(33, 45, 89)` with a net cost of three
parts. It shows a regional recovery rather than a part-saving example.

The independent checks found one combined foundation-connected
component for all three final assemblies, with zero collisions,
unsupported, ungrounded, isolated, unevaluated, unauthorized
material or cavity intrusions. Each retained 144,116 cavity centres.
Bridge preserved the original 816 foundation pieces and all 581
ground pieces. Its subject had 60,594 occupied centres, 60,596
positive-volume cell intersections, 60,592 fully covered cells
and four partial intersections. The compact and support-aware
final layouts used rectangular stock. Their respective subject
nominal body volumes were 11,829,452.8 and 11,822,694.4 mm³.

All three final assemblies and the two newly packed initial
checkpoints have labelled diagnostic physical-pose JSON, matching
LDraw rows and inventories, an authored GLB, fidelity and material
records, and independent mechanics. Every GLB passed authored
geometry and palette round-trip verification. The three final
exports contain 2,845,294, 2,678,320 and 2,739,912 authored
triangles, respectively.

[Bridge exports](../../artifacts/v8/human-bust-80-v814/bridge/) ·
[Compact exports](../../artifacts/v8/human-bust-80-v814/compact/) ·
[Support-aware exports](../../artifacts/v8/human-bust-80-v814/support-aware/) ·
[Localized appearance](../../artifacts/v8/human-bust-80-v814/regional-appearance.json)

[Matched head](../../artifacts/v8/human-bust-80-v814/matched-head.png) ·
[Matched full](../../artifacts/v8/human-bust-80-v814/matched-full.png) ·
[Shoulder](../../artifacts/v8/human-bust-80-v814/upper-shoulder.png) ·
[Lower edge](../../artifacts/v8/human-bust-80-v814/lower-edge.png) ·
[Interior cutaway](../../artifacts/v8/human-bust-80-v814/interior-cutaway.png) ·
[Successful bridge replacement](../../artifacts/v8/human-bust-80-v814/regional-stock-replacement.png)

## Runtime and verification

| Completed stage | Wall time | Peak working set |
| --- | ---: | ---: |
| Reference replay | 81.4 s | 416 MiB |
| Regional comparison | 112.1 s | 216 MiB |
| Bridge reconstruction | 94.0 s | 1,124 MiB |
| Compact reconstruction | 135.5 s | 1,068 MiB |
| Support-aware construction | 131.6 s | 1,074 MiB |
| Visuals, regional appearance and capacity-only replay | 164.7 s | 1,320 MiB |

The successful stages took about 12 minutes including the reused
reference. The resumed supervisor recorded 638.1 seconds after
reference replay. The preserved regional pilot separately reached
its 150-second cutoff. The principal proposal limit was 250,000
rectangles, the packer had four million operations, and the peak
working-set limit was 1,500 MiB.

Backend Ruff lint, changed-file formatting, mypy and the local
Docker build passed. The targeted conversion run passed 136
tests in 73.1 seconds, including the V8.14 fixtures and prior V8
capped-preview cases. A broader
backend run stalled during Windows asyncio loopback socket setup
in the artifact-URL test fixture. The isolated replay pinpointed
the same setup. PostgreSQL integration was excluded.

An independent pass verified all 130 manifest entries against
their byte counts and SHA-256 digests, decoded seven matched
inspection sheets and checked the audit status of all five
diagnostic exports.

Git status was checked on `feature/conversion-fidelity-improvements`
and `git diff --check` passed. The tracked diff remains the three
pre-existing tracked edits. The offline files are working-tree
changes. The experiment artifacts are private, Git-ignored files.

[Durable run state](../../artifacts/v8/human-bust-80-v814/run-state.json) ·
[SHA-256 artifact manifest](../../artifacts/v8/human-bust-80-v814/artifact-manifest.json)

## Next milestone

Prioritize a same-scale 64-stud reconstruction against V8.9 using
the improved attachment scoring and bounded retiling. V8.9 has
2,493 parts of headroom under the cap and substantially smaller
historical deficits. Holding scale fixed isolates which gains come
from construction planning. Focus the next run on exposed
no-route cells and head reinforcement before spending slots on
historical backing.

The 80-stud evidence points to insufficient accessible support
planes, locally fragmented stock, the historical head obligations
and the interaction between part budget and initial packing.
The source still has overhangs and narrow features that the
tested upright rectangular stock cannot always reach. The nominal
connector model and bounded shortlist define the reach of these
findings. The measurements support a change in construction
planning and leave the possibility of other 80-stud constructions
open. Treat 72 studs, increased-budget feasibility and alternative
structural requirements as separate comparisons.

## Windows CMD reproduction

Use the existing backend virtual environment and private original
source. The earlier V8 artifacts and authored LDraw source are required.
Use a new output directory for the reproduction. The runner performs
source and archive verification before starting construction.

```cmd
cd /d C:\Users\Regan\Desktop\image-to-lego-reliability
set "V814_SOURCE=C:\Users\Regan\Desktop\lego-fidelity-experiments\inputs\sam_altman.glb"
certutil -hashfile "%V814_SOURCE%" SHA256
cd backend
.venv\Scripts\python.exe -m scripts.run_geometry_first_v814 "%V814_SOURCE%" --output ..\artifacts\v8\human-bust-80-v814-reproduction
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check app\conversion\packing_v8.py app\conversion\v813_coverage.py app\conversion\v814_retiling.py scripts\run_geometry_first_v813.py scripts\run_geometry_first_v814.py scripts\v814_visuals.py tests\test_v814_retiling.py
.venv\Scripts\mypy.exe app
for %F in (tests\test_v8*.py) do @.venv\Scripts\python.exe -m pytest -q "%F"
.venv\Scripts\python.exe -m pytest -q tests\test_geometry_first_v8.py
cd ..
docker build --pull=false -t image-to-lego-api:local backend
git status --short --branch
git diff --check
```
