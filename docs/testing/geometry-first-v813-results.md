# V8.13 coverage recovery at 80 studs

V8.9 remains the selected reference. V8.13 Arm B is the strongest 80-stud
diagnostic. It recovered 7,850 required cell centres with 983 additional
parts and retained the normalized fidelity gains of V8.12-B. At the
10,000-part cap, it still misses 1,716 adaptive cells and fails all four
historical coverage gates. Arm C produced the same assembly after
finding zero validated part savings.

[Controlled comparison](../../artifacts/v8/human-bust-80-v813/aligned-stock/controlled-comparison.json) ·
[Principal manifests and exports](../../artifacts/v8/human-bust-80-v813/aligned-stock/) ·
[Preserved pilot](../../artifacts/v8/human-bust-80-v813/run-state.json)

## Checkpoints and policy

The original source hashed to
`498b297b44ba6b4fce1547454290be06d2cd6ea977e46c266ba2c7d4f00f4456`.
The runner verified 62 V8.9, 25 V8.12-A, 25 V8.12-B and 11 V8.12-C
manifest entries. The V8.9 and V8.12-B independent replays verified
canonical placements, LDraw and inventory agreement, foundation and
occupancy, and recomputed fidelity. A separate replay also checked
V8.12-A's poses, mechanics, masks, inventory, fidelity and render
decoding. The 96-stud control was inspected through its capped archive.
The 80-stud replay
reconstructed the historical and adaptive plans, feature index, cavity
and centre occupancy from the original source and physical placements,
then checked them against the saved masks. It reused the verified archived
V8.12-B GLB and poses without repacking. The effective head widths were
22.135687985461033 studs at 64 studs and 27.66960998182629 at 80 studs.

| Archived assembly | Width | Subject / foundation / total | Head / full normalized depth loss | Historical shell / reinforcement missing, full | Adaptive shell / reinforcement missing, full |
| --- | ---: | ---: | ---: | ---: | ---: |
| V8.9 reference | 64 | 6,908 / 599 / 7,507 | 0.7538654506033301% / 1.1730029126657793% | 1,762 / 128 | — |
| V8.12-A | 64 | 5,040 / 448 / 5,488 | 0.7997582573134117% / 1.1848969215039025% | 6,759 / 1,016 | 737 / 307 |
| V8.12-B | 80 | 8,201 / 816 / 9,017 | 0.6318369742434233% / 1.0256545902696208% | 13,056 / 2,080 | 1,163 / 591 |

V8.12's recorded gate requires a relative head depth gain of at least 5%,
full depth regression of at most 2%, IoU loss of at most 0.005 in either
scope, mean CIEDE2000 increase of at most 0.25 in either scope and mean
normal-angle increase of at most 1° in each matched view. Adaptive
coverage must be complete. Historical coverage must be within one
percentage point of the reference for **each** combination of head or
full scope and shell or reinforcement. Nominal mechanics, export
agreement and credible visible improvement in matched views are also
required. The diagnostic ranking was frozen separately before evaluation.
It chooses mechanically and export-verified checkpoints by frozen
appearance-gate failures, missing adaptive cells, historical deficits,
head and full depth, then part count. B precedes C on an exact tie.

[Verified V8.9](../../artifacts/v8/human-bust-80-v813/aligned-stock/verified-v89-baseline.json) ·
[Verified V8.12-A](../../artifacts/v8/human-bust-80-v813/aligned-stock/verified-v812-a-inspection.json) ·
[Verified V8.12-B](../../artifacts/v8/human-bust-80-v813/aligned-stock/arm-a/verified-baseline.json) ·
[Frozen selection](../../artifacts/v8/human-bust-80-v813/aligned-stock/frozen-selection.json)

## What the stock packer left behind

The 80-stud bridge-first layout stopped with uncovered demand at 9,003
combined parts. It tried each layer once using the supports present at
that height, favouring overhangs and seams. Once an anchor was consumed,
the scan had no transaction to remove or redirect existing stock.
The V8.12 adaptive policy also deliberately reduced demand, so omission
from adaptive demand and inability to attach have different meanings.
The six detail regions then accepted four surface patches, adding 14
parts and covering eight additional adaptive shell cells. The patches
left the adaptive reinforcement count unchanged. Remaining slots stayed
in the detail allocation because regions and candidates were selected
for continuous visible error with local attempt budgets.

The maps partition the 15,136 missing historical cells into 1,163
adaptive shell, 591 adaptive reinforcement, 11,556 historical shell
outside adaptive demand and 1,826 historical reinforcement outside
adaptive demand. Some adaptive reinforcement cells are in the
historical shell. Independent gate measurements continue to use each
original mask. Subject occupancy has 60,443 cell centres, 60,445
positive-volume intersections, 60,441 fully covered cells and four
partial intersections. Two missing demand cells are in reserved
nonrectangular envelopes, where a rectangular fill would violate the
existing clearance policy. The archive retains 144,116 intentional
cavity cells. The nominal body volume is 12,378,828.8 mm³ with connector
volumes excluded.

Six-face adjacency over missing required cells gave 1,577 regions.
The exact labelled grids and per-region JSON include cell coordinates,
bounds in source-relative coordinates, height histograms, first-hit
prominence, source normal variation by spatial bin, footprint families,
attachment planes, reachable cells, and candidate rejection counts.
The three largest regions contain 4,526, 3,195 and 1,488 cells. Only 13
of their cells are first-hit projected cells. First-hit projection here
is a six-direction cell-grid visibility proxy. The matched authored
renders show which gaps are visible from the inspection cameras.

[Classification and regional records](../../artifacts/v8/human-bust-80-v813/aligned-stock/arm-a/missing-material-classification.json) ·
[Exact grids and attachment planes](../../artifacts/v8/human-bust-80-v813/aligned-stock/arm-a/missing-material-and-attachment.npz) ·
[Shell map](../../artifacts/v8/human-bust-80-v813/aligned-stock/arm-a/missing-shell.png) ·
[Reinforcement map](../../artifacts/v8/human-bust-80-v813/aligned-stock/arm-a/missing-reinforcement.png) ·
[Attachment map](../../artifacts/v8/human-bust-80-v813/aligned-stock/arm-a/attachment-feasibility.png)

The map projections use teal for direct attachment, amber for an
optimistic shared support route and red for no route under the tested
rectangular repertoire. A projection shows the most feasible class along
each ray. The NPZ preserves every cell and the candidate origin and stud
planes. Arm B considered 87,786 in-permission empty rectangular
envelopes, of which 81,568 had a route if proposals were allowed to
overlap. The maximum possible volume of a part at each cell supplies an
optimistic packing bound. Actual transaction validation excludes overlap.

| Missing demand class | Missing | Nominal grid volume (mm³) | Directly attachable | Reachable even with overlapping proposals |
| --- | ---: | ---: | ---: | ---: |
| Adaptive shell | 1,163 | 238,182.4 | 9 | 24 |
| Adaptive reinforcement | 591 | 121,036.8 | 7 | 61 |
| Historical shell outside adaptive demand | 11,556 | 2,366,668.8 | 6,743 | 10,141 |
| Historical reinforcement outside adaptive demand | 1,826 | 373,964.8 | 31 | 1,720 |

Of the 1,088 first-hit projected adaptive shell omissions, recovery
covered 19. The other 1,069 first-hit cells remain uncovered. The
1,669 adaptive cells without a rectangular ascending route require a
change to the local construction or a different verified part
configuration. The V8.12 planner's 21 unreachable shell cells came
from its pre-packing one-stud routing model over the material mask.
V8.13 starts with already occupied envelopes and actual stud planes,
which rules out additional routes. Route estimates do not certify
joint support or real load-bearing strength.

## Part-budget feasibility

The four original thresholds are derived by subtracting exactly 0.01
from each archived V8.9 coverage fraction and rounding required occupied
cells up at 80 studs. Head and full deficits overlap spatially.

| Scope and material | V8.9 coverage | Minimum fraction | Required occupied | Need from baseline | Still need after B/C |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full shell | 0.9581780636585887 | 0.9481780636585887 | 66,601 | 9,416 | 1,882 |
| Full reinforcement | 0.9539733908665947 | 0.9439733908665947 | 5,039 | 1,781 | 1,465 |
| Head shell | 0.9411764705882353 | 0.9311764705882353 | 15,054 | 1,230 | 897 |
| Head reinforcement | 0.9859154929577465 | 0.9759154929577465 | 1,747 | 778 | 777 |

The full thresholds call for 11,197 historical cell centres, or a
nominal grid volume of 2,293,145.6 mm³ when expressed as full cells.
The full adaptive target calls for a further 1,754 reported centres
from baseline (359,219.2 mm³ on the same grid). These two requirements
overlap. Actual reviewed body volumes and partial intersections are
reported separately.

At 24 nominal cells per largest rectangle, volume alone would suggest
an optimistic 467 parts for the full historical thresholds. A stronger
bound assigns each reachable missing cell a cost of one divided by the
largest allowed rectangle covering it. Any single rectangle can cover
at most one unit of this cost. Taking the cheapest 9,416 reachable
historical shell cells still requires **at least 1,200 parts** on the
unchanged checkpoint, 217 above the available slots, before bonding
overhead and competing objectives. Even with unlimited slots in this
add-only model, full historical reinforcement can reach at most 1,721
of the required 1,781 and head reinforcement at most 488 of 778.
The optimistic adaptive reach is 85 of 1,754. These bounds apply to
rectangular insertions around the frozen assembly, including its ground
placements and envelope reservations. They do not certify infeasibility
for a redesigned subject or every verified specialty part.

The foundation reserve stayed 816 for all arms. There were no new
foundation placements. Successful 2-part transactions explicitly
count their support and upper piece against the same cap. The final 983
placements added a reviewed nominal body volume of 1,607,680 mm³
and 1,921 connector graph edges. No physical strength estimate was
derived from those edges.

[Part budget and demand](../../artifacts/v8/human-bust-80-v813/aligned-stock/arm-a/part-budget-feasibility.json) ·
[Historical capacity bound](../../artifacts/v8/human-bust-80-v813/aligned-stock/arm-a/historical-capacity-bound.json) ·
[Global allocation](../../artifacts/v8/human-bust-80-v813/aligned-stock/arm-b/global-allocation.json)

## Controlled construction and preflight

- **A** replays the saved 80-stud checkpoint without changing a placement.
- **B** reserves the foundation, computes all permitted candidate stock
  envelopes and allocates the remaining slots through a global queue.
  Reinforcement and potential shell supports precede visible shell,
  other adaptive shell and historical backing. Within each priority,
  coverage per part and visible recovery break ties. Exact studs activate
  later work. Thirteen joint support and upper-shell or reinforcement
  transactions and 957 single-part transactions were accepted. The
  queue rejected 28,078 overlaps with already accepted stock. Unspent
  regional capacity stays in the common pool. Optional fidelity patches
  receive zero parts in this run. The allocation file reports original
  and remaining uncovered demand by region.
- **C** uses the same queue ordering and work limit after consolidation
  passes. Exact replacements require whole rectangular owners, unchanged
  nominal body union, a uniform verified colour and exact preservation of
  every previously engaged external coordinate. The backing pass permits
  additional body only inside historical permission and outside adaptive
  shell, observed surface and first-hit projection. Both prohibit
  ground-layer changes and use transactional connector-path checks.
  The first pilot spent its 250,000-proposal cap predominantly cutting
  parts at arbitrary offsets. For the principal comparison, the
  rectangle starts at the origin of its minimum-corner owner, a necessary
  condition for any exact one-piece replacement. This removed that
  redundant work. The exact pass examined 10,419 fully occupied
  footprints. Every footprint cut an existing placement. The backing
  pass examined 13,376 footprints, with 13,336 partial cuts and 40
  one-owner candidates. No transaction saved stock or changed the
  consolidation interface. Both arms consumed 983 parts and produced
  the same poses. The deterministic fixtures demonstrate valid stacked
  and additive substitutions. The actual principal assemblies contain
  no successful consolidation example.

Stock indexing preserves historical permission and validates a fresh
connector graph before publishing a checkpoint. The independent rebuilt
poses also verify manufactured part-colour combinations. Recovery retains
the checkpoint colours on existing pieces and fits colours on inserted
stock using the saved V8 surface correspondence and verified palette.
Transaction logs record the proposal colour before that final fit.
Recovery remains add-only beyond the preliminary one-piece stock
transactions. Local multi-piece retiling that changes occupied support
paths was outside the demonstrated search.

A replay of the preflight table compares common adaptive demand first,
then combined historical deficit, projected omission and part count.
The bridge-first layout still wins at 64 and 80 studs. At 80 studs it had
1,762 missing adaptive cells compared with compact's 2,014. Compact uses
735 fewer total parts, so both remain on the Pareto frontier. At 64 studs
bridge-first had 1,048 missing adaptive cells, compact had 1,183 and
backed had 1,207, with backed retaining substantially more historical
material than either. The projected fallback has a different adaptive
denominator and its counts cannot establish coverage superiority.
The backed 80-stud trial and all 96-stud trials are capped prefixes.
The non-selected layouts have stock coverage and projected omissions
but no independent comparable continuous fidelity metrics. No new
initial reconstruction or 64-stud recovery control was run. The next
initial layout merits a targeted approach that can fix the identified
construction lock-in rather than rerunning the same archived layout
selection.

[Coverage recovery transactions](../../artifacts/v8/human-bust-80-v813/aligned-stock/arm-b/coverage-recovery-transactions.json) ·
[Consolidation decisions](../../artifacts/v8/human-bust-80-v813/aligned-stock/arm-c/consolidation-candidates.json) ·
[Preflight replay](../../artifacts/v8/human-bust-80-v813/aligned-stock/preflight-layout-comparison.json)

## Measured result

| Measure | V8.9 | A, V8.12-B | B and C |
| --- | ---: | ---: | ---: |
| Total / subject / foundation parts | 7,507 / 6,908 / 599 | 9,017 / 8,201 / 816 | 10,000 / 9,184 / 816 |
| Head / full normalized depth loss | 0.7538654506033301% / 1.1730029126657793% | 0.6318369742434233% / 1.0256545902696208% | 0.6317038329952772% / 1.02464501359856% |
| Head / full silhouette IoU | 0.9688631119 / 0.9015279036 | 0.9709929330 / 0.9092945172 | 0.9709929330 / 0.9092945172 |
| Head / full mean shared depth, mm | 3.56343 / 4.47172 | 3.58363 / 4.69950 | 3.58232 / 4.67542 |
| Head / full visible symmetric P95, mm | 5.54487 / 39.04334 | 6.52447 / 36.26597 | 6.52447 / 36.26597 |
| Head / full mean CIEDE2000 | 9.966623407 / 8.460736496 | 9.859860790 / 8.366538320 | 9.859860790 / 8.366440313 |
| Full adaptive shell / reinforcement missing | — | 1,163 / 591 | 1,144 / 572 |
| Head adaptive shell / reinforcement missing | — | 554 / 367 | 553 / 358 |
| Full historical shell / reinforcement missing | 1,762 / 128 | 13,056 / 2,080 | 5,522 / 1,764 |
| Head historical shell / reinforcement missing | 587 / 14 | 2,342 / 821 | 2,009 / 820 |
| Foundation engagement coordinates / edges | 2,044 / 880 | 3,524 / 1,305 | 3,524 / 1,305 |

B and C achieved 95.7491% full adaptive shell, 91.9573% full adaptive
reinforcement, 92.1385% full historical shell and 66.9539% full
historical reinforcement. At head scope they achieved 92.2299% and
85.0334% adaptive and 87.5727% and 54.1899% historical. The head and
full normalized depth gains against V8.9 are 16.2047% and 12.6477%.
Matched view mean normal angles stayed identical to A. The largest
increase against V8.9 was 0.6244° in the head top view. The full top
view improved by 1.5806°. All numerical appearance gates pass. The
matched full and head sheets show essentially the same surface as
V8.12-B, with the finer 80-stud head profile retained. Most new material
is behind the visible surface. The exposed shoulder and lower-edge
openings remain visible in the front, rear and perspective inspections.
The evidence does not establish a credible new exterior improvement
over V8.12-B.

All three arms had one foundation-connected component, zero collisions,
unsupported, ungrounded, isolated or unevaluated placements, and zero
protected intersections. The 816 foundation parts, 581 subject ground
parts and 3,524 exact foundation engagements were preserved. All 144,116
intentional cavity cells remained. The final subject has 68,293 occupied
centres, 68,295 positive-volume intersections and 68,291 full cells.
The stored LDraw rows, poses and inventory agree. The authored GLB for
B and C round-tripped 3,162,262 triangles and 141 manufactured
part-colour rows with zero render proxies. Physical stability, tipping,
clutch strength and human assembly feasibility remain unevaluated.

[Matched full sculpture](../../artifacts/v8/human-bust-80-v813/aligned-stock/matched-full.png) ·
[Matched heads](../../artifacts/v8/human-bust-80-v813/aligned-stock/matched-head.png) ·
[Upper shoulder](../../artifacts/v8/human-bust-80-v813/aligned-stock/upper-shoulder.png) ·
[Sleeve and torso](../../artifacts/v8/human-bust-80-v813/aligned-stock/shoulder-band.png) ·
[Lower edge](../../artifacts/v8/human-bust-80-v813/aligned-stock/lower-edge.png) ·
[Interior cutaway](../../artifacts/v8/human-bust-80-v813/aligned-stock/interior-cutaway.png) ·
[Recovered exterior crop](../../artifacts/v8/human-bust-80-v813/aligned-stock/recovered-exterior.png) ·
[Recovered shell and reinforcement](../../artifacts/v8/human-bust-80-v813/aligned-stock/recovered-shell-and-reinforcement.png)

## Changed files and verification

| File | Change |
| --- | --- |
| `backend/app/conversion/v813_coverage.py` | Offline demand classification, bounded stock search, consolidation, exact stud activation and joint transactions |
| `backend/app/conversion/v89_measurements.py` | Reuse reviewed cell-intersection masks without changing V8.9 accounting definitions |
| `backend/scripts/run_geometry_first_v813.py` | Supervised replay, maps, capacity bounds, three arms, independent export audits, comparison and checkpoint preservation |
| `backend/tests/test_v813_coverage.py` | Deterministic classification, coverage, consolidation, foundation, protection, rollback, budget, selection and export regressions |
| `docs/architecture/geometry-first-v8.md` | Offline V8.13 design and scope |
| `docs/testing/geometry-first-v813-results.md` | Results and Windows reproduction |

The experiment uses a 2.3-million-cell source grid limit and
250,000-candidate limits for rectangle recovery and each consolidation
pass. It used the V8.12 1,500 MiB stage peak working-set threshold.
Authored inspection meshes stream one comparison row at a time, with
regional crops evaluated from the same triangles. Stage deadlines and
measured durations are recorded in the frozen policy and run state.
The supervisor writes each verified best checkpoint before proceeding
to the next arm. Older results, including capped-preview regressions
and both evaluated V8.13 runs, remain on disk.

| Principal stage | Seconds | Peak working set (MiB) |
| --- | ---: | ---: |
| Frozen reference | 25.97 | 365.7 |
| Arm A | 30.77 | 363.4 |
| Arm B | 56.69 | 1,089.3 |
| Arm C | 58.45 | 1,091.0 |
| Matched comparison | 118.36 | 1,432.9 |
| Principal run total | 290.28 | 1,432.9 |

The archived run duration excludes the supplemental 64-stud verification
and shoulder crop. The artifact check rehashed the manifests and decoded
the matched PNGs. Arm B and C pose JSON, LDraw, inventory and fidelity
files are byte-identical.

Ruff lint, application mypy, changed Python formatting and the local
Docker build passed. The targeted V8 suite includes 127 passing tests
across all historical V8 regressions and the new deterministic tests. The general backend
suite was outside this run. Git status was inspected read-only on
`feature/conversion-fidelity-improvements`. The starting tracked edits
and historical untracked work were preserved. The private artifacts are
under the existing ignored artifact path. No Git or deployment mutations
were performed.

[Run state](../../artifacts/v8/human-bust-80-v813/aligned-stock/run-state.json) ·
[Artifact verification](../../artifacts/v8/human-bust-80-v813/artifact-verification.json) ·
[Artifact manifest](../../artifacts/v8/human-bust-80-v813/aligned-stock/artifact-manifest.json)

## Reproduce in Windows CMD

Use the existing backend environment and a new output directory. The
archived checkpoints and authored LDraw data must be present. The
supervisor runs the reference, A, B, C and comparison stages sequentially.

```cmd
cd /d C:\Users\Regan\Desktop\image-to-lego-reliability
set "V813_SOURCE=C:\Users\Regan\Desktop\lego-fidelity-experiments\inputs\sam_altman.glb"
certutil -hashfile "%V813_SOURCE%" SHA256
cd backend
.venv\Scripts\python.exe -m scripts.run_geometry_first_v813 "%V813_SOURCE%" --output ..\artifacts\v8\human-bust-80-v813-reproduction
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check app\conversion\v813_coverage.py app\conversion\v89_measurements.py scripts\run_geometry_first_v813.py tests\test_v813_coverage.py
.venv\Scripts\mypy.exe app
for %F in (tests\test_v8*.py) do @.venv\Scripts\python.exe -m pytest -q "%F"
.venv\Scripts\python.exe -m pytest -q tests\test_geometry_first_v8.py
cd ..
docker build --pull=false -t image-to-lego-api:local backend
git status --short --branch
git diff --check
```

## Next milestone

Retain V8.9 for selection and Arm B for diagnosis. Start the next
offline experiment with the exact no-route adaptive regions, especially
exposed omissions and the deficient head reinforcement. Test bounded
multi-part retiling around complete existing owners, preserving the
ground interface while opening shared support routes. Use immutable
historical and adaptive masks to score each transaction, and use the
historical shell capacity bound to set an explicit consolidation target
before another full reconstruction. The measured gaps justify a
construction change or additional reviewed stock capability over a
larger ray-refinement budget.
