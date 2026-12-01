# Expanded LEGO catalogue: Milestone 6A.2

This is an explicit offline experimental adapter on `feature/expanded-lego-catalog`.
It adds spatial discovery, immutable geometry caching, incremental trial validation,
and successive independently audited transactions. Production routing, initial
packing, central catalogue records, manufactured colours, historical eligibility,
reviewed bodies/connectors, and the M5A/M6A.1 adapters are unchanged.

The scale claim is restricted to reviewed synthetic upright stock. Neither these
results nor nominal connectivity establish arbitrary principal-model scalability,
physical stability, clutch strength, insertion feasibility or buildability.

## Implementation and boundaries

Changed files:

* `backend/app/conversion/experimental_assembly.py`: cached geometry, multi-owner
  spatial hash, immutable assembly snapshots, incremental pairs, complete sweep
  validation, attachment/dependency/grounding checks and finite work budgets.
* `backend/app/conversion/iterative_reconstruction.py`: opt-in single/iterative
  candidate execution, unchanged changed-ray objective, prospective transactions,
  global nominal checks, refreshed evidence/ray owners and compact diagnostics.
* `backend/scripts/run_catalogue_milestone_6a2.py`: reproducible analytic connected
  assembly tiers and fresh-process matched S0/S1/S2 measurement.
* `backend/tests/test_iterative_reconstruction.py`: discovery, oracle, parity,
  constraints, caches, nonlocal dependencies, transaction and termination tests.
* This report.

No dependency, API, database, queue, worker topology, catalogue or cloud contract
changes. No existing Python source was edited. Existing historical consumers
continue to use their original `AssemblyIndex` and their original scoring path.

```mermaid
flowchart TD
    Input["Frozen reviewed placements + permissions + source frames"] --> Baseline["Complete baseline validation: rebuilt geometry + closed AABB sweep"]
    Baseline --> State["Current assembly snapshot: stable owners, bodies, interfaces, graph, version"]
    State --> Generate["Existing ordered candidates + current owner removal + retiling/support"]
    Generate --> Delta["Spatial hash discovery + continuous SAT + exact stud exceptions"]
    Delta --> Graph["Retained edges + new edges; full grounding/component/dependency traversal"]
    Graph --> Score["Unchanged V8.4 changed-ray loss and tie order"]
    Score --> Prospective["Prospective snapshot; private cache, buckets, IDs and lineage"]
    Prospective --> Audit["Independent complete geometry/sweep rebuild + graph agreement"]
    Audit --> Rays["Full-frame nominal non-regression + refreshed depth and ray owners"]
    Rays --> Publish["One publication point for all assembly and evidence state"]
    Publish --> State
    Delta -->|"reject / limit"| Rollback["Discard prospective state; retain last validated assembly"]
    Audit -->|"reject / limit"| Rollback
```

Reviewed identities are the existing fourteen rectangular brick/plate counterparts,
3040b and 4286 under M6A.1, and 54200/3039/3298 under explicit `Admission`.
The admission default remains disabled. Specialised-to-specialised mating remains
prohibited. The index rejects unknown, counterfeit, blocked and unsupported poses.
11477's historical curved approximation has no reviewed continuous mixed-stock
contract. 15068 still has unresolved source/proxy direction and decimal roof
reconciliation. Those omissions prevent full historical-stock compatibility.
Neither is admitted here; 50950 remains blocked by receiver requalification.
Wedges, offsets and lateral stock are excluded.

V8.7's rectangular column planner and V8.4's existing rectangular shape order
are reused. Envelope retiling is expressed against the new snapshot's placement
mapping because the historical function requires a historical index. It preserves
the same greedy order, eighteen-part bound and whole-envelope remainder semantics.
No specialised assembly is passed to a historical fitter. Historical slopes can
only be removed in full when the primary covers their entire reserved envelope.
Foundation removal remains forbidden.

## Baseline and pre-change profiling

`artifacts/catalog-expansion/milestone-6a2/baseline.json` captures every pre-existing
conversion module, geometry/source file, qualification contract, catalogue record,
colour subset, ordered eligibility list and earlier M5A/M6A.1 JSON evidence.
The original sources and frozen outputs have not been overwritten.

The original 3039 incline run under cProfile plus tracemalloc took **3.648 s** and
peaked at **7,721,905 Python-traced bytes**. This measurement includes profiler and
tracemalloc overhead; it is not directly comparable with untraced wall timings or
native process working set. Full function counts, self time and inclusive time
are in `pre-change-profile.json`; inclusive categories overlap and must not be
summed as disjoint phases. `validationPairReservations` is a conservative budget,
not a measured number of SAT calls.

The reservation for an approximately unchanged-size trial is `64 * (2N)^2`:

| Input parts | Reserved work per trial | Original default limit |
| ---: | ---: | ---: |
| 32 | 262,144 | 100,000 |
| 128 | 4,194,304 | 100,000 |
| 500 | 64,000,000 | 100,000 |
| 1,000 | 256,000,000 | 100,000 |
| 2,500 | 1,600,000,000 | 100,000 |
| 5,000 | 6,400,000,000 | 100,000 |
| 7,500 | 14,400,000,000 | 100,000 |

The original adapter also caps input at 128 parts. S0 actually runs in every tier;
an early input/budget stop is reported as a baseline limitation, without inventing
full-search timing or a speedup ratio. Raising these limits alone would leave
repeated all-pairs transformation/validation and graph rebuilding intact.

Original 3039 profiler boundaries (inclusive time, with the overhead above):

| Work | Calls | Inclusive seconds | Interpretation |
| --- | ---: | ---: | --- |
| Candidate generator resumptions | 45 | 0.00177 | Includes final exhausted resume; 44 generated poses |
| Mixed body transformation | 891 | 0.21497 | Wrapped qualification calls overlap this total |
| Mixed connector transformation | 814 | 0.27170 | Also used by contacts and clearance |
| Component AABB + continuous SAT entry | 854 | 1.17557 | Original function combines broad/narrow phases; no invented isolated broad-phase time |
| Stud clearance-box construction | 72 | 0.03137 | Pair-level checks also enter SAT |
| Attachment graph construction | 18 | 0.15603 | Includes contact and transformation work |
| Connected components | 26 | 0.00143 | Grounding also occurs inside hard gates/fixture validation |
| Changed-ray scoring | 8 | 1.69197 | Includes rasterization |
| Rasterization | 120 | 1.56694 | Overlaps changed-ray total |
| Independent fixture validation | 2 | 0.14698 | Initial and final scoped fixture checks |

The initial profiler excludes diagnostic serialization. Scale-arm profiles include
candidate records in the search boundary, and record output serialization separately.
Every scale JSON retains its complete function profile so transformation, discovery,
SAT, clearance, graph, grounding, scoring, audit and diagnostic costs remain inspectable.

Supplemental measurement of the unchanged original function in
`original-phase-profile.json` distinguishes **854** component AABB entries:
**782** bounds-only returns and **72** entries into continuous SAT. The latter
took 0.12207 s including their original AABB arithmetic; bounds-only calls took
0.01529 s. Independently repeating the bounds classification added 0.01745 s of
instrumentation overhead. Candidate inspection geometry took 0.04042 s and JSON
serialization 0.05442 s for 827,996 bytes. This is a separate instrumented run,
not a subtraction from the earlier profiler. The matched 3039 record is approximately
828,009 bytes in S0 versus **11,975 bytes** in S1, with identical final placements
and scored candidate order. Runtime text accounts for tiny serialization-size
differences between original captures.

Fresh-process indexed profiles and three-repeat untraced small-control timings
are retained alongside the original profile. Indexing is not a universal
small-fixture speedup: independent reconstruction and historical coverage
overhead can make it slower. No speedup is claimed against an unexecuted large
S0 search. Final reviewed profile counts are reported with the results below.

Architecture review included the actual V8.3 mechanics, V8.4 parts/reconstruction,
V8.7 support, V8.9 local collision, V8.13 coverage, V8.14 retiling, V8.15 support,
V8.16 dependency, packing, physical geometry and connector modules. Their dense
owner arrays and legacy shape assumptions are unsuitable for new `visual_only`
assemblies. Extending them would change frozen historical contracts. A separate
small spatial hash was chosen over a BVH or a new numerical dependency because
the reviewed stock is bounded, upright and grid-anchored. The complete oracle
uses a different discovery algorithm: sorted closed-AABB sweep and prune.

## Spatial index, cache and validation

Buckets are **16 x 16 x 9.6 mm**: two studs by two studs by three plates.
Each bucket contains a set of stable owner IDs. Closed bounds include every body
component and conservative stud box. Owners are inserted into every touched
bucket, including the bucket at the upper boundary. Queries sort/deduplicate
owners and test closed AABB intersection. Touching interfaces, long bodies,
subcell overlaps and asymmetric quarter turns therefore remain discoverable.
The broad phase makes no narrow-phase or attachment claim.

Cached local geometry is keyed by the exact canonical record/turn/colour and
reviewed process-local contract. Transformed cache entries additionally contain
the exact placement. Pose changes cannot hit a previous transformed entry.
Caches cannot survive a process/code-contract change. World arrays are read-only;
body components retain the reviewed continuous coordinates and precision.
Positive-volume coverage is tracked separately from conservative historical
permission/envelope reservations. Historical positive coverage is derived from
the reviewed prisms, not a second part registry. Local coverage and receiver
records reuse existing qualification definitions. Each world body/stud pose is
built once using the original reviewed transform operation order, then cached
and reused by retained snapshots.

A thirty-brick vertical-stack probe exposed why this operation order matters:
adding world offsets to already-scaled local millimetre vertices introduced a
rounding overlap at an otherwise touching plane. The final cache calls the original
world body/stud transforms on a pose cache miss. It does not reassociate their
arithmetic. A regression uses exact NumPy array equality to compare every cached
prism and stud box with direct reviewed transforms throughout that valid stack.
No tolerance was widened to hide the discrepancy. Earlier exploratory runs remain
under the milestone root; final corrected evidence is under **`reviewed/`**.
The first in-progress full suite was stopped when this issue was found. The final
full suite started only after the correction and all 57 focused tests passed.

Each proposal forks the cache and constructs new placement/shape mappings. Removed
IDs are retired; new IDs increase monotonically. Retained/retained pairs and edges
are already verified by the committed snapshot. Every added/retained and added/added
potential interaction is checked using the existing continuous prism SAT and the
specific stud/receiver matcher. An exemption for one pair cannot excuse another
intruding stud. Material, colour, protected body/stud volume and part cap gates
precede publication.

The experimental import assigns initial IDs in input-placement tuple order; it
does not reuse a historical fitter's possibly retired ID space. Within the new
run, retained IDs remain stable and committed retired IDs are never reused.

Directed lower-to-upper attachment edges record exact allowed nominal contacts.
Trials remove incident edges and add only checked new edges. Grounding and
connected-component traversal cover **all** owners, not just the edited region.
Every retained direction formerly attached to removed stock must have an added
replacement witness. Survivors from a prior component must still share a component;
added stock must form connected replacement paths attached to retained stock.
Tests include a distant unsupported column and a split whose surviving local
attachment degrees are preserved, demonstrating why local degree checks alone fail.

The independent acceptance audit reconstructs all transformed geometry in a fresh
cache, checks all material/protection permissions, discovers all conservative pairs
by sweep, repeats SAT/clearance, rebuilds edges/grounding/components and compares
with the prospective state. It never reads the prospective spatial buckets or
trusts its cached geometry. The same complete rebuild is available after a run.
Small controls also compare decisions with the original exhaustive M6A.1 validator.

The discovery oracle evaluates **152 placements**, spanning all nineteen reviewed
identities, four turns and two translations, against **11,476** exhaustive pairs.
All **9,348** closed-AABB relevant pairs agree between hashing, sweep and exhaustive
discovery, with **zero false negatives**. A second oracle bypasses the new cache
and bounds entirely: direct original continuous SAT, stud-box/body intersections
and exact connector matching find **6,460 physically interacting pairs**, all
discovered by both indexes. It records 6,156 body interactions, 3,336 stud/body
interactions and 304 connector interactions (categories overlap). There are **zero
missed interactions**. See `oracle.json` and `exhaustive-interactions.json`.

Two further reproducible corrected-build probes are retained under `reviewed/`.
`envelope-coexistence.json` records a supported 3298 and rectangular plate sharing
reserved cell `(1,0,3)` while their actual bodies remain clear; exhaustive, indexed
and rebuilt validation all accept the connected five-part assembly.
`distant-component.json` removes one bridge from a 23-part chain and replaces it
with two individually grounded plates. Every retained local attachment direction
survives, but retained ends **176 mm apart** become separate components. All three
validators reject this as `retained component split`, with zero false acceptances.
These probes supplement the automated smaller counterexamples without changing
the final implementation or test sources during the full regression run.

Across **100** material/protection/pose/collision/clearance/support trial cases,
original exhaustive, incremental and independently rebuilt feasibility decisions
agree **100/100**, with **zero disagreements or false acceptances**. The rebuilt
oracle creates fresh direct geometry and graph state rather than calling incremental
`propose`. Regression tests additionally exercise nonlocal graph loss, historical
rotations, subcell overlap, and failure injection. All **twenty** matched synthetic
controls preserve S0/S1 final placements. Twelve rectangular/historical-pass arms
also preserve the exact generated stream, scored stream, gains and ray counts;
the other eight cover retained 3040b/4286 in all four rotations.

## Transaction, evidence and termination policy

Candidate order, quarter turns, anchors, six-ray minimum, 0.2-mm mean gain,
regional noise threshold, strict greater-total-gain selection and tie ordering
remain unchanged. There is no ranking calibration. A separate full-frame nominal
loss check prevents successive transactions from accumulating a global regression.
Authored-mesh measurements are reported separately and never substituted for the
unchanged selection objective.

A successful publication advances placements, owner allocation, buckets, geometry,
attachment edges, grounding/components, permissions, version, transaction lineage,
depth frames and visible ray owner IDs together. Source cameras/depth stay fixed.
Before publication, full-frame depth and owner maps are refreshed from the prospective
placements; previously hidden retained bodies participate in changed-ray scoring.
Every accepted version regenerates candidates, removed owners and support plans
from current records. No historical dense owner grid is reused.

Rejected/budget-interrupted proposals are discarded. Tests inject an exception
after successful final validation and verify that the old snapshot/cache/allocator
remains intact. Unexpected failures propagate instead of becoming successful
defaults. Independent validation rejection is explicitly diagnosed. When input
validation itself cannot complete, `state is None` signals that no validated
assembly was established; returned input placements must not be labelled verified.
After any acceptance, budget exhaustion returns that last independently accepted
snapshot. Fingerprints of committed placements prevent cycles and repeated
transactions, in addition to per-version candidate deduplication.

The explicit default limits are 8,000 input/current parts, 2,000,000 permission
cells, 100,000 protected microcells, 10,000 transformed cache entries, 500,000
bucket memberships, 5,000,000 coverage entries, 20,000,000 counted validation work
units, 200,000,000 raster fragment candidates, 2,000,000 source pixels, 768
candidates, 1,536 support/replacement trials, eight accepted transactions and
1,000,000 candidate diagnostic bytes. The cooperative deadline is 120 seconds;
it is not OS preemption or a process RSS cap. Existing candidate/support/retiling
bounds remain in force. These limits bound different structures/work; they do
not increase the original quadratic reservation and call it acceleration.

Counters distinguish bucket owner visits, SAT calls, per-stud clearance checks,
graph/sweep visits, trials, scored candidates, builds and audits. Raster work
counts the actual clipped projected triangle bounding pixels traversed by the
existing rasterizer, before barycentric rejection. Triangle submissions and output
pixels are separate counters. Profile counts also include coverage-construction
SAT calls; the narrow-phase work counter refers to assembly pair validation.
Normal logs contain compact candidate summaries. `Result.inspection(placement)`
explicitly exports detailed continuous prisms/interfaces outside search. Evidence
JSON has its own measured serialization time/size.

## Evidence and reproduction

All generated evidence is ignored under
`artifacts/catalog-expansion/milestone-6a2/`. Use fresh output paths; runners refuse
to overwrite existing output directories. From `backend/`, with the existing
locked uv environment and a writable `UV_CACHE_DIR` if required:

```text
uv run --offline --no-sync python -m scripts.run_catalogue_milestone_6a2 --output-dir ../artifacts/catalog-expansion/milestone-6a2/new-scale
uv run --offline --no-sync python -m scripts.run_catalogue_milestone_6a2 --output-dir ../artifacts/catalog-expansion/milestone-6a2/new-repeats --sizes 32 128 500 --repeats 2
uv run --offline --no-sync python -m scripts.run_catalogue_milestone_6a1 --output-dir ../artifacts/catalog-expansion/milestone-6a2/new-m6a1-replay
uv run --offline --no-sync python -m scripts.capture_catalogue_parity --backend-root . --scope v4 --output-dir ../artifacts/catalog-expansion/milestone-6a2/new-v4 --compare-dir ../artifacts/catalog-expansion/milestone-6a1/after-v4
uv run --offline --no-sync python -m scripts.capture_catalogue_parity --backend-root . --scope v84 --output-dir ../artifacts/catalog-expansion/milestone-6a2/new-v84 --compare-dir ../artifacts/catalog-expansion/milestone-6a1/after-v84
uv run --offline --no-sync pytest -q -ra
uv run --offline --no-sync ruff check .
uv run --offline --no-sync ruff format --check .
uv run --offline --no-sync mypy app
```

From the repository root: `docker build -t image-to-lego-api:local backend`.

## Matched benchmark method

The analytic assembly has a long connected alternating plate foundation/bridge
path, two independently refinable plate columns, one flat negative-control column,
a retained 4286 slope, forbidden material and protected empty space. Targets are
analytic solids/extruded incline profiles, not copies of the evaluated LEGO meshes.
All colours are verified black. Initial count is exactly the requested size; each
accepted incline replaces two plates with one 54200 at `(1,0,2)` or `(5,0,2)`,
rotation zero. The flat column and historical slope are retained. This deliberately
tests two refinable regions in a large connected assembly; it does not demonstrate
thousands of accepted edits or principal-model reconstruction.

S0 is the unchanged M6A.1 adapter with its original limits. S1 uses the indexed
adapter with one accepted transaction. S2 uses the same indexed adapter iteratively.
Candidate order, physical scale, initial parts/colours, permission/protection,
part cap, region seeds and scoring policy are fixed across arms. All tiers use
the same local 160-pixel frames and separate 64-pixel full-assembly frames, fixed
after construction. The global frame becomes too coarse to resolve individual
slopes at the largest tiers; local and global losses are therefore reported
separately. Neither low global nominal loss nor local improvement proves general
principal-model fidelity. Authored mesh loss includes studs/cavities absent from
the analytic target and nominal bodies.

Each arm runs in a fresh process. Times separate input/frames, reconstruction
(including initial and per-commit audits), an additional final audit, metrics,
and output serialization. Reported total search/final-audit times include cProfile
overhead. Profile function times are inclusive, not additive phase totals. Native
and Python memory are measured together using Windows peak working set, including
imports and metric construction; this is not comparable with Python-only
tracemalloc. Runs share the development host with regression/parity jobs, so timing
variation is disclosed rather than interpreted as an isolated-host benchmark.

Work counters record charged operation units at cooperative checkpoints. In a
completed run they describe the executed bounded work. At termination the final
preflight charge can include a refused operation; it is not relabelled completed
work. Actual function-call counts remain available in the per-arm profiler. The
`SAT calls` work counter counts entry to the reviewed prism checker, including its
component-AABB fast path. Continuous SAT execution is distinguished from this
dispatch count: the unchanged function constructs 37 face/edge cross-product axes
per execution after that fast path. The matched small profile records 72 original
versus 68 indexed continuous SAT executions, separately from 854 versus 415 checker
entries. No conservative quadratic reservation is presented as executed work.

Corrected matched 3039 work:

| Actual function work | S0 | S1 |
| --- | ---: | ---: |
| Prism-checker entries, including component bounds | 854 | 415 |
| Continuous SAT executions | 72 | 68 |
| Mixed-body transform calls | 891 | 52 |
| Underlying qualification-body calls, including rendering | 899 | 66 |
| Mixed-connector transform calls | 814 | 20 |
| Underlying qualification-connector calls | 886 | 72 |
| Raster calls | 120 | 130 |

The extra raster calls refresh and globally check the new assembly state. These
counts establish removed repeated work; small-fixture wall times do not establish
a universal speedup. The corrected profiles are in `reviewed/indexed-small-profile.json`
and `reviewed/matched-controls.json`; original pre-change profiles remain at the root.

## Scale results

Main matrix: one profiled fresh-process run per arm/tier. Counts below are actual
accepted transactions and starting/final parts. All fourteen indexed outputs
pass the additional independent complete final audit, with one connected component,
zero body/clearance/protection violations, zero unsupported/unevaluated placements,
and zero lost retained dependencies. S0 above 128 parts returns before independent
baseline validation; those outputs are explicitly unverified input baselines.

| Starting parts | S0 stop / seconds | S1 transactions / final parts / seconds | S2 transactions / final parts / seconds | S2 peak MiB |
| ---: | --- | ---: | ---: | ---: |
| 32 | Validation-work limit / 1.805 | 1 / 31 / 6.746 | 2 / 30 / 11.333 | 68.0 |
| 128 | Validation-work limit / 26.459 | 1 / 127 / 8.707 | 2 / 126 / 14.103 | 81.6 |
| 500 | Input limit / 0.150 | 1 / 499 / 16.158 | 2 / 498 / 26.768 | 130.6 |
| 1,000 | Input limit / 0.248 | 1 / 999 / 25.390 | 2 / 998 / 43.842 | 192.6 |
| 2,500 | Input limit / 0.593 | 1 / 2,499 / 53.832 | 2 / 2,498 / 95.323 | 340.0 |
| 5,000 | Input limit / 1.334 | 1 / 4,999 / 101.442 | 1 / 4,999 / 145.968 | 586.5 |
| 7,500 | Input limit / 1.649 | 1 / 7,499 / 147.079 | 1 / 7,499 / 156.803 | 863.1 |

S1 stops after its accepted transaction. S2 exhausts regions through 2,500 parts;
at 5,000 and 7,500 it reaches the cooperative deadline while exploring a later
transaction and returns its first independently accepted snapshot. Those larger
tiers do **not** establish completion of all intended refinements. The 120-second
budget applies to reconstruction; the separately requested final audit and metric
construction run afterwards. Table times include that final audit, so they can
exceed 120 seconds without implying hard process preemption.

S1 always generates 44 inspected candidate records, validates four replacement
trials and scores four mechanically eligible non-cycle candidates. Through 2,500
parts S2 generates 264 records, validates 24 trials and scores 21; the other three
valid arrangements are cycles. At 5,000 these counts are 132 / 12 / 11, and at
7,500 they are 48 / 8 / 6, including the interrupted trial as an attempt. S0
generates one record at 32/128 parts but reaches no scored trial; at larger tiers
it generates none. This is a baseline limitation, not an equivalent completed search.

| S2 starting parts | Bucket-owner charged visits | Pair-checker entries | Charged graph/sweep/pair work | Raster fragment candidates | Index rebuilds | Committed cache entries / local hits |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 32 | 936 | 1,130 | 7,334 | 4,148,712 | 25 | 34 / 30 |
| 128 | 936 | 4,010 | 26,918 | 9,689,472 | 25 | 130 / 126 |
| 500 | 936 | 15,170 | 102,806 | 31,161,312 | 25 | 502 / 498 |
| 1,000 | 936 | 30,170 | 204,806 | 60,021,312 | 25 | 1,002 / 998 |
| 2,500 | 936 | 75,170 | 510,806 | 146,601,312 | 25 | 2,502 / 2,498 |
| 5,000 | 456 | 150,014 | 720,278 | 182,528,100 | 13 | 5,001 / 4,997 |
| 7,500 | 264 | 149,982 | 720,141 | 189,755,576 | 9 | 7,501 / 7,497 |

The last two rows have less search work because they stop early; they must not be
interpreted as improved throughput. These charged search counters exclude the
additional post-run audit. `reviewed/actual-work-profile.json` separately records
actual full-boundary calls, including that audit and historical coverage construction:
S2 at 500 parts executes 23,706 prism-checker calls and 4,327 continuous SAT
executions; at 2,500 these are 103,706 and 12,327. The 500-part search additionally
records 11,948 per-stud clearance checks, 71,723 graph visits, 3,029 sweep visits,
and 104,730 ray-owner visits. Every arm's complete counts and phase profiles are
in its JSON; aggregate tables are `reviewed/benchmark-table.json`.

Cache statistics in each result describe the committed snapshot, so rejected
forks cannot alter them. For the 500-part S2 run that snapshot has 502 world
entries, four local entries and 498 local hits. Whole-run profiling, including
the extra final audit, records 2,019 cache requests, 2,016 world builds/misses,
three exact-world hits, 34 local builds and 1,982 local-template reuses. Retained
world shapes are also reused directly by snapshot mappings without another cache
lookup. Cache-get inclusive time is 9.292 s, of which 8.280 s is local geometry
construction (including historical positive-coverage SAT); 24 cache forks take
0.000565 s. This distinguishes actual rebuild costs from the final cache's
rollback-preserving counters. World entries grow from input N to N+2 in completed
two-edit runs, with retained removed-pose entries still inside the explicit cap.

The successful 500-part tier was repeated twice, giving three measurements:

| Arm | Transactions per run | Median seconds | Range seconds | Final placement equality |
| --- | ---: | ---: | ---: | --- |
| S0 | 0 | 0.135 | 0.127–0.150 | Identical unchanged input; input-limit stop |
| S1 | 1 | 16.506 | 16.158–16.814 | Identical |
| S2 | 2 | 27.474 | 26.768–27.739 | Identical |

The S2 additional cost measures a second accepted refinement plus exploration to
exhaustion, not indexing speedup. Twelve matched small controls were independently
repeated three times without profiling; their medians/ranges are retained in
`reviewed/matched-controls.json`. Small-arm performance is mixed and no universal
speedup is claimed. All scale tiers, including deadline-limited outcomes, are shown.

## Fidelity and retained constraints

A supplemental **compact 500-part** robustness control also succeeds under the
unchanged default budgets: **two** accepted transactions, **498** final parts,
one connected component and a complete independent final audit. Its material grid
is 24 x 20 x 17 cells (**192 x 160 x 54.4 mm**), with a two-dimensional alternating
foundation/bridge network, cross-row dependencies, a tall retained plate column,
the two incline regions, flat control, historical 4286 and protected space.
Search took **20.752 s without profiling**. This is an additional layout test,
not a matched timing comparison with the profiled long-chain matrix. Its analytic
target construction and complete before/after records are reproducible from
`reviewed/compact_500.py` and `reviewed/compact-500.json`. No search limits or ranking
thresholds were changed to obtain it.

For the 500-part benchmark, measured visible-ray losses in millimetres are:

| Scope / representation | S0 input | S1 one replacement | S2 two replacements |
| --- | ---: | ---: | ---: |
| Local nominal body loss | 0.536854 | 0.097617 | 0.067145 |
| Local authored mesh loss | 2.479548 | 2.098160 | 2.063754 |
| Global nominal body loss | 0.717949 | 0.000000487 | 0.000000487 |
| Global authored mesh loss | 3.530783 | 2.893574 | 2.893574 |

Through 2,500 parts the fixed local frame produces the same values to displayed
precision. At the two larger tiers S2 accepts only the first edit and therefore
matches S1's losses. At 32 parts the different full-model frame gives global
nominal 0.602151 to 0.000000409, and authored 3.006409 to 2.463835. All arm/tier
measurements are retained, including separate local/global silhouette missing/excess
pixels and per-view authored silhouettes. For the 500-part S2 output, nominal
silhouette missing/excess pixels are 0/0 locally and globally; authored values
are 0/696 locally and 0/16 globally. These are representation differences, not
clearance exemptions or new scoring objectives.

Each completed two-edit S2 run contains two new 54200 slopes and one retained
4286; deadline-limited S2 and every S1 contain one of each. 3039/3298 are not
selected in the one-stud-wide scale fixture. Their separately matched original
incline controls still install them and preserve M6A.1's authored losses:

| Original incline | Historical H0 authored loss | Mixed H2 authored loss |
| --- | ---: | ---: |
| 54200 | 3.543400 | 0.239958 |
| 3039 | 2.296419 | 0.744834 |
| 3298 | 2.772881 | 0.741351 |

The complete M5A replay, including all single-identity admission arms and negative
controls, equals preserved M5A records excluding runtime fields. Complete M6A.1
rectangular, historical and mixed-stock replay records likewise match excluding
runtime. The twenty matched S0/S1 fixtures preserve placements; flat controls do
not receive unnecessary specialised parts. All eight fresh V4 and twelve fresh
scoped V8.4 output pairs are byte-identical to M6A.1. All 351 baseline hashes and
all 150 asset/source hashes are unchanged, including catalogue records/colours,
ordered production/historical lists and both qualification contracts.

## Verification and remaining work

The final focused suite passed **57 tests in 50.06 s**, including the tall-stack
rounding regression. Ruff passed, formatting checked **331 files**, strict mypy
passed **168 app modules**, and the corrected local Docker build completed.
No dependency/lockfile, assertion, production routing or frozen artifact changed.
Generated evidence and manual probes are under the milestone directory; four
implementation/test hashes pin the corrected run in `reviewed/run-source-hashes.json`.

The final full backend suite completed with **1,246 passed, 45 skipped, zero
failures in 1,685.57 s (28:05)**. All 57 new tests also passed in that complete
run. Actual skips: **44 PostgreSQL integration cases** require an unconfigured
`TEST_DATABASE_URL`; **one V8.14 test** requires Linux procfs and is unavailable
on Windows. The optional local V4 model regression ran and passed. No assertion
was weakened or test excluded to obtain this result. Frontend checks were not
run because there are no frontend changes. Production cloud/paid-provider smoke
verification was not run.

The final source-pin check and all **351 baseline hashes** were rechecked after
the complete run and remain unchanged. Final summaries are
`reviewed/validation-summary.json` and `reviewed/preservation-after-full.json`.
The slowest existing test was the V4 grid-resolution calibration regression
(313.75 s); its diagnostic stack dump did not fail or truncate the test.

The restricted Windows execution sandbox blocked Python's internal loopback
socket creation, before the first async test could run. A verbose diagnostic
captured `socket.accept -> _fallback_socketpair -> asyncio._make_self_pipe` during
pytest-asyncio setup. The isolated fake-client test passed outside that sandbox
in 2.46 s. Blocked runs were stopped, and the final complete suite uses the same
frozen sources with execution access that permits that internal socket. No test,
dependency, application authentication, quota or network adapter was changed.
Diagnostic evidence is `reviewed/full-backend-diagnostic.log`; the completed-run
log is `reviewed/full-backend-host.log`. All normal tests remain offline; no paid
provider or production cloud smoke verification is part of this milestone.

Remaining bottlenecks are full snapshot/spatial-map copies per trial, global graph
passes, independent geometry/pair rebuilds, O(N) ray-slab owner scans and repeated
rasterization. Retained historical positive-coverage construction adds fixed audit
overhead. The highest tiers stop before a second edit under the current cooperative
budget. The main matrix has one profiled run per tier; repeated 500-part and small
controls do not substitute for isolated-host, unprofiled large-tier measurements.
The independent one-axis sweep can also inspect quadratically many bounds when
many owners share the same X range; its work budget limits that case. The long
synthetic chain does not establish equal performance for every spatial layout.
Terminal charged counters can include the refused final operation; actual profiler
calls are reported separately. Memory caps bound structures, not process RSS.

The minimum useful outcome is met: a genuinely processed 500-part reviewed assembly
with two successive accepted transactions and complete independent final validation.
The same two-edit outcome reaches 2,500 parts; one-edit validated reconstruction
reaches the approximately 7,500-part stretch tier. This does not establish arbitrary
principal-model scalability or full historical-stock compatibility.

Recommended next work is a separate measured reduction of graph/index/ray rebuild
cost while retaining the independent oracle, followed by isolated-host unprofiled
scalability assessment. Qualifying 11477/15068 for mixed stock requires its own
body/frame/connector review; 50950 stays blocked. Ranking calibration, catalogue
expansion, production integration and deployment require separate scope and were
not begun here.
