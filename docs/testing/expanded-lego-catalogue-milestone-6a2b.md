# Expanded LEGO catalogue: Milestone 6A.2b

This milestone changes only the explicit offline experimental assembly adapter.
It preserves production routing, historical eligibility, catalogue identities,
manufactured colours, assets, qualification contracts, candidate order, scoring,
selection thresholds and the default 120-second cooperative deadline.

## Changes and correctness boundaries

Modified implementation files:

* `backend/app/conversion/experimental_assembly.py`: batched SAT cross products,
  immutable nominal triangle caching, local spatial membership updates, and one
  complete graph traversal per complete validation instead of two.
* `backend/app/conversion/iterative_reconstruction.py`: reuse cached nominal
  triangles and concatenate the assembly mesh once per refresh; evaluate the
  original ray-slab predicate once per axis instead of scanning every placement
  separately for every view.
* `backend/scripts/run_catalogue_milestone_6a2b.py`: fresh-process matched runner,
  original controls, compact control and the independently specified workload.
* `backend/tests/test_catalogue_performance.py`: exact mechanism regressions.
* `docs/architecture/expanded-lego-catalogue-plan.md`: correct its stale statement
  that M6A.2 is unimplemented and link the experimental implementation reports.
* This report.

No new dependency, catalogue identity, curved-stock admission, V8.19 change,
initial-packing change, public API, persistence or cloud topology change occurs.
No accepted ADR needs revision. AGENTS.md remains untouched. The unrelated
untracked file present at the beginning of the task is preserved.

## Frozen corrected reference

Evidence lives under `artifacts/catalog-expansion/milestone-6a2b/`, without
overwriting earlier milestone evidence. `p0/` preserves backend Python source,
tests, runtime catalogue data, geometry data, manifest and lockfile. The original
four corrected source pins were verified against M6A.2's
`reviewed/run-source-hashes.json` before editing. `baseline-manifest.json` pins
722 source, contract, geometry, documentation and previous-evidence files.

The runner inserts the frozen backend path before importing P0. Each arm runs
in a separate Python process, including fresh process-local qualification caches.
The benchmark supervisor runs arms sequentially. Tests and Docker builds are
excluded from matched performance intervals. Preliminary exploratory runs are
kept separately and excluded from the matched timing table.

## Profiling and chosen opportunities

The first fresh corrected P0 500-part profile measured 20.583 s search, plus a
separate independent final audit. Inclusive times overlap; they are not additive.

| Function | Calls | Exclusive seconds | Inclusive seconds |
| --- | ---: | ---: | ---: |
| Original continuous SAT, including bounds rejection | 23,706 | 1.708 | 14.392 |
| NumPy cross products | 160,099 | 3.209 | 9.801 |
| Geometry cache lookup/construction | 2,019 | 0.180 | 8.488 |
| Independent audits | 3 | 0.003 | 11.796 |
| Complete validation | 4 | 0.011 | 7.452 |
| Ray patch scoring | 21 | 0.251 | 5.465 |
| Rasterizer | 660 | 2.483 | 6.201 |
| Refresh | 3 | 0.006 | 2.357 |

Full profiles retain every function's call count, exclusive and inclusive time.
The matched final profiles are separate from unprofiled repetitions. Windows
`PeakWorkingSetSize` measures fresh-process peak native plus Python working set,
including construction, diagnostics and imports; it is not tracemalloc memory.

The three highest-impact opportunities were repeated SAT axis construction,
repeated geometry/ray mesh work, and trial index rebuilding. Graph profiling
also exposed a redundant second complete traversal in baseline/audit validation.
These bounded changes were preferred over a reconstruction-engine rewrite.

Final matched 500-part profiles measure 21.746 s P0 and 13.029 s P1 search.
They are **not** compared with the unprofiled table below.

| Actual function work | P0 calls | P1 calls | P0 inclusive s | P1 inclusive s |
| --- | ---: | ---: | ---: | ---: |
| SAT, including bounds rejection | 23,706 | 23,706 | 14.692 | 4.947 |
| NumPy cross products | 160,099 | 12,981 | 9.950 | 0.967 |
| Geometry lookup/construction | 2,019 | 2,019 | 8.797 | 3.554 |
| Cache fork | 24 | 24 | 0.001 | 0.001 |
| Local index update | 0 | 24 | 0 | 0.006 |
| Pair collision/clearance/attachment processing | 4,007 | 4,007 | 7.398 | 2.939 |
| Grounding/component graph construction | 32 | 28 | 0.142 | 0.118 |
| Retained dependency verification | 24 | 24 | 0.023 | 0.019 |
| Independent complete audit | 3 | 3 | 12.604 | 5.238 |
| Ray patch scoring | 21 | 21 | 6.111 | 5.088 |
| Nominal placement mesh function | 37,809 | 2,071 | 0.408 | 0.055 |
| Complete ray refresh | 3 | 3 | 2.646 | 2.430 |
| Rasterizer | 660 | 660 | 7.004 | 6.854 |
| Diagnostic JSON dumps during search | 264 | 264 | 0.077 | 0.061 |

SAT axes are unchanged despite fewer NumPy API calls. `phase-profile-summary.json`
retains exclusive time and each original file/line record as well as inclusive
time. Pair-processing time combines collision, clearance and contact work;
per-stud counters are available, but this is not an invented isolated clearance
timer. SAT profile totals include coverage construction, while charged `SAT calls`
refer to assembly pair validation. Cache forks were already negligible: a more
complex persistent overlay was not justified. Rasterization is now the principal
remaining many-region cost. Diagnostic serialization was measured and left alone.

### Retained mechanisms

SAT retains the reviewed bounds test, all six face axes per body and all 25
cross-edge axes, in the original order. Only cross-product construction is
batched. Norms, scalar projections, comparisons, roundoff treatment and transform
operation order remain unchanged. The original qualification SAT is untouched
and supplies the independent comparison reference. No axes or tolerances are
discarded or widened.

Spatial updates shallow-copy mapping references and replace only touched bucket
memberships. Untouched frozensets are shared. Every removed owner's complete
conservative bounds is visited; each new owner is inserted into all closed-bound
buckets. The exact membership cap still applies. Failed updates modify only
local maps. Placement, shape and cache mappings still copy per trial; no nested
overlay chain or mutable shared cache was introduced.

Retained attachment edges continue to be reused, while every added/retained and
added/added interaction is checked. Every trial still traverses the complete
grounding and connectivity graph and verifies retained directions and component
paths. Complete validation returns the graph it has just independently rebuilt,
avoiding an identical second traversal. Local degree checks never replace global
connectivity checks.

Nominal meshes are immutable exact results of the original transform function.
Refresh concatenates them once, preserving triangle and owner order. Patch
scoring computes the original envelope slab predicate with NumPy, maintaining
placement iteration order, including occluded retained geometry. It reduces
Python owner scans across views, but remains O(N) per scored proposal.

Complete rasterization remains in place. No partial depth-buffer reuse,
approximate scorer, reduced resolution or stale-ray scoring was introduced.
Independent acceptance audits still construct fresh geometry, use their own
sweep discovery, reconstruct contacts/grounding/components, and check permissions
and protection. They do not use prospective buckets or cached shapes as proof.

### Deliberately bounded work

Persistent copy-on-write overlays, incremental connectivity algorithms, another
spatial tree and incremental rasterization were not implemented. Their extra
complexity was unnecessary for these measured changes. The sweep still has its
known worst case when many bounds overlap along X, and retains its work cap.
Diagnostic serialization still uses the existing bounded candidate records;
its actual elapsed time and output size are recorded separately.

## Matched measurements

All rows below are **unprofiled fresh processes**. Search includes baseline
validation, scoring, pre-publication audits and ray refresh. The additional final
audit is outside search. The first two rows use three repetitions per arm and
report medians; all other rows are single measurements, not statistical medians.

| Workload / starting parts | P0 search s | P1 search s | Reduction | Accepted P0/P1 | Final parts P0/P1 | Stop |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Scale 500, n=3 | 14.710 | 10.808 | 26.5% | 2/2 each run | 498/498 | Regions exhausted |
| Scale 2,500, n=3 | 53.853 | 41.292 | 23.3% | 2/2 each run | 2,498/2,498 | Regions exhausted |
| Original compact 500 | 19.729 | 14.639 | 25.8% | 2/2 | 498/498 | Regions exhausted |
| Scale 5,000 | 83.763 | 57.107 | 31.8% | 1/1 | 4,999/4,999 | Raster work cap |
| Stretch 7,500 | 76.747 | 55.784 | 27.3% | 1/1 | 7,499/7,499 | Raster work cap |
| Many-region 502 | 100.050 | 66.684 | 33.3% | 3/3 | 501/501 | Raster work cap |

| Workload | P0 final audit s | P1 final audit s | P0 peak MiB | P1 peak MiB |
| --- | ---: | ---: | ---: | ---: |
| Scale 500 | 2.043 | 1.078 | 131.5 | 132.6 |
| Scale 2,500 | 6.632 | 3.680 | 348.7 | 348.4 |
| Original compact 500 | 2.376 | 1.415 | 123.8 | 124.4 |
| Scale 5,000 | 13.069 | 6.645 | 590.3 | 598.0 |
| Stretch 7,500 | 18.475 | 9.679 | 831.2 | 838.0 |
| Many-region 502 | 3.039 | 1.462 | 204.8 | 199.5 |

Audit medians and maximum observed peak working sets are used for repeated rows.
Peak memory includes optional authored diagnostics when enabled; only search and
audit timings are compared across the repetitions with and without diagnostics.
Every JSON also records construction, wall and serialization time separately.
No process RSS ceiling is claimed. P1 slightly increases large-tier working set.

The 500-part search ranges are P0 14.422–15.368 s and P1 9.902–11.204 s;
2,500-part ranges are P0 52.668–53.884 s and P1 40.549–44.989 s. These are local
machine measurements, not a confidence interval or an isolated-host guarantee.
The 25% median goal is met at 500 parts. Original compact and many-region results
also improve by over 25%, but have only one measurement per arm.

Both large tiers make partial validated progress rather than completing search.
The faster unprofiled baseline reaches the existing raster cap before the
120-second deadline; the earlier profiled M6A.2 runs hit the deadline first.
Neither run type replaces the other. The two-edit 5,000/7,500 engineering targets
remain unmet under the original budgets. The lower 7,500 search time reflects an
earlier work-cap stop, not better scaling. The charged final refused operation
can put the raster counter above its cap without executing that rasterization.

For the first 500-part pair, charged ray-discovery visits fall from 104,730 to 10,440,
index-owner insertions from 12,456 to 500, and graph visits from 71,723 to 67,232.
At 2,500 parts these fall from 524,730 to 52,440, 62,456 to 2,500, and 359,723 to
337,232 respectively. Narrow-phase and raster work remain necessary; the changes
reduce repeated discovery/construction, not the required physical or image tests.
The new ray counter charges the envelope-discovery pass once per proposal; three
axis membership masks and their ordered mesh-list construction remain. It is not
a count of every Python iteration over an owner ID.

Default many-region selection is identical in both arms:

| Transaction | Selected part | Anchor (stud, stud, plate) | Turn | Colour |
| ---: | --- | --- | ---: | --- |
| 1 | 54200 | (2, 2, 2) | 0 | black |
| 2 | 3039 | (9, 2, 2) | 270 | black |
| 3 | 3298 | (16, 2, 2) | 180 | black |

The final default output has one of each newly admitted identity plus retained
3040b and 4286. Scale and original compact completed two-edit outputs contain two
54200s; the large partial outputs contain one. No selection is manufactured to
meet an identity or transaction count.

All **28** completed fresh-process P0/P1 pairs agree exactly on complete candidate
records, transactions, final ordered placements and nominal loss sequences.
This includes the three nonbinding controlled comparisons and both profiles,
not merely matching deadline-limited final counts. Input and camera/source hashes
also agree in every pair. The six small rectangular controls are not a universal
speedup: one 3039 incline measurement is 2.638 s P1 versus 2.583 s P0 (2.1% slower).
The other five are faster by 0.3–10.6%; single runs do not establish significance.
All eight mixed-stock quarter-turn controls preserve their outcomes.

The nonbinding many-region runs complete **five** transactions and exhaust all
regions: P0 241.952 s, P1 187.720 s, with 501 final parts in both. They contain
one 54200, two 3039s and two 3298s. Transactions four and five select 3039 at
(9, 10, 2), 180 degrees, then 3298 at (16, 10, 2), 270 degrees, both black.
These runs use 1,100 generated candidates, 837 scored candidates and 550,372,824
charged raster fragment candidates. They exceed the original raster/candidate
budgets and are **equivalence evidence, not operational target completion**.

The second bevel at (2, 10, 2), 90 degrees remains mechanically eligible but is
rejected by the unchanged regional non-regression gate, despite a positive mean
gain of 7.1862065 mm over 696 changed rays. The diagnostic replay records all
regional gains and independently audits the prospective geometry. The final flat
control's best scored mean is negative. The retained-upper-plate trap has zero
scored candidates: support, material, dependency or foundation gates reject them.
No threshold or candidate ordering was altered to force the sixth opportunity.

## New many-region workload

The final workload has 502 starting parts on a 24 by 20 stud raft, with alternating
foundation plates, longitudinal bridges, 19 cross-row bridges and a retained
eight-plate column. It contains retained 3040b and 4286 stock, six distributed
ideal incline targets, a flat negative control, protected empty space, and an
attractive bevel beneath a retained upper plate that makes loss of its support
mechanically invalid. It includes all quarter-turn target directions.

Targets are independent analytic extruded profiles. Wider starting regions use
ordinary 2 by 2 and 3 by 2 rectangular bricks, making complete replacements
possible within the unchanged six-owner removal bound. No identity is forced
into the output. Rejection summaries and exact selected poses are recorded.

An exploratory 550-part specification used plate stacks in the wider regions;
those regions could not be replaced completely within the existing owner cap.
That design and its three-edit result remain in `frozen-workload-runner.py` and
`P0-many-operational.json`. This was a fixture correction, not an optimization
result. The corrected final workload was frozen in `frozen-workload-v2-runner.py`
and `workload-v2-freeze.json` before either matched many-region arm ran.

Selection evidence uses eight fixed local sets of five orthographic 160-pixel
frames. Both arms use identical cameras, source depths and evaluator settings;
input and camera/source hashes are recorded per run. These views resolve edited
regions but do not establish a whole-model fidelity claim. Nominal and authored
diagnostics are measured separately, with loss numerators, evaluated-ray
denominators and missing/excess silhouettes in JSON. Original scale and compact
controls keep their original local 160-pixel and global 64-pixel frames. The
coarse global frames cannot resolve individual large-tier slopes.

Operational runs retain every original budget. Separate controlled runs increase
time, candidate, trial, raster, validation and diagnostic limits symmetrically
to permit exact stream/decision comparison. Their timings never count toward
default-budget performance targets. The independent final audit is timed
separately outside search, including when search returns a partial outcome.
The local policy fixes a window from one stud before each seed to five studs
after it in X/Y and zero to seven plates in Z, rendered at 160 pixels. This
resolves the edited surfaces; it is not a full-assembly camera policy.

### Fixed local-frame fidelity

P0 and P1 have exactly equal diagnostic results for both default and controlled
outputs. The following aggregates sum **overlapping local frames**, so rays may
be represented in more than one frame. They are not global whole-model metrics.

| Output | Representation | Loss numerator (mm-rays) | Ray denominator | Mean mm | Missing / excess silhouette pixels |
| --- | --- | ---: | ---: | ---: | ---: |
| Baseline | Nominal body | 108,904.578571 | 287,206 | 0.379186 | 0 / 1,044 |
| Default, three edits | Nominal body | 46,573.979226 | 286,162 | 0.162754 | 0 / 0 |
| Controlled, five edits | Nominal body | 23,712.000655 | 286,162 | 0.082862 | 0 / 0 |
| Baseline | Authentic authored mesh | 411,874.706652 | 298,046 | 1.381917 | 0 / 11,884 |
| Default, three edits | Authentic authored mesh | 345,567.863242 | 296,826 | 1.164210 | 0 / 10,664 |
| Controlled, five edits | Authentic authored mesh | 321,784.284671 | 296,826 | 1.084084 | 0 / 10,664 |

Per-frame results for the controlled output are:

| Frame / target region | Nominal before / after mm | Authored before / after mm |
| --- | ---: | ---: |
| 0, first bevel | 0.293060 / 0.008114 | 1.301752 / 1.023055 |
| 1, first short incline | 0.526370 / 0.106650 | 1.525269 / 1.112087 |
| 2, first longer incline | 0.569716 / 0.007164 | 1.557749 / 0.977083 |
| 3, second bevel, not selected | 0.145244 / 0.064046 | 1.127324 / 1.049893 |
| 4, second short incline | 0.370090 / 0.133005 | 1.344305 / 1.108257 |
| 5, second longer incline | 0.415059 / 0.039120 | 1.380130 / 0.982993 |
| 6, flat control, not edited | 0.152776 / 0.082973 | 1.244846 / 1.179599 |
| 7, mechanical trap, not edited | 0.498673 / 0.289758 | 1.577886 / 1.378295 |

Each orthographic frame also sees other assembly regions along its rays; an
improved frame does not imply its named stock was edited. The unselected bevel
would lose 288 mm-rays in each of frames 0 and 6, despite gains elsewhere, so
the original regional guard rejects it. `many-controlled-fidelity-P0.json` and
`many-controlled-fidelity-P1.json` retain all per-frame numerators, denominators,
silhouettes and regional rejection evidence. Authored meshes include studs and
cavities and are never substituted into the nominal selection scorer.

## Correctness, preservation and limitations

The fresh feasibility oracle has **100/100** agreement among original exhaustive,
incremental and independently rebuilt decisions, with zero false acceptances.
For 152 poses across nineteen reviewed identities, four turns and two offsets,
hash, sweep and exhaustive discovery agree on all **9,348** relevant closed-AABB
pairs among **11,476** pairs. A direct physical-interaction audit bypasses those
bounds and cached shapes: all **6,460** interacting pairs are discovered, with
zero misses. It also compares **95,083** individual optimized SAT decisions with
the untouched qualification function, with zero disagreements.

The 23-part bridge-removal replay again rejects a retained component split between
owners 176 mm apart, despite preserved local attachment directions and individually
grounded replacement stock. Original exhaustive, incremental and rebuilt checks
agree. The shared-envelope 3298/rectangular fixture also remains independently valid.
Every one of the 56 measured outputs completes an additional independent final
audit; accepted output versions also complete their pre-publication audits.

All **351** original M6A.2 baseline hashes and all **150** geometry/source hashes
remain unchanged. Catalogue records, colour subsets and ordered production and
historical eligibility match. All **eight V4** and **twelve V8.4** captures are
byte-identical to their preserved counterparts. Complete M5A and M6A.1 replay
records match after removing runtime fields. Original 500/2,500/5,000/7,500 scale
and compact final ordered placements, nominal metrics and authored metrics match
their corrected reviewed records exactly. The new workload's frozen placements,
permissions, target triangles, seeds and protected space are also unchanged.

`final-preservation.json` checks all 722 pre-change manifest entries: only the two
intentionally optimized modules and the architecture-plan status note differ.
`final-source-pins.json` pins the final implementation, runner and tests.
`work-summary.json` records every measured arm's counts, selected poses, complete
work counters, cache data, memory, diagnostics, stop and audit outcome. Completed
mechanical eligibility includes scored candidates and valid cycle-filtered
candidates; an interrupted final candidate is excluded, making that count a
lower bound for partial runs rather than an invented completed decision.

The sweep remains unchanged. A discovery-only probe with disjoint bodies sharing
X bounds visits 8,128, 124,750 and 499,500 pairs at 128, 500 and 1,000 owners,
respectively, versus zero visits when separated along X. The 1,000-owner shared-X
probe takes 1.468 s locally and returns zero relevant pairs. This confirms the
quadratic worst case even without collisions. The existing work budget bounds
it; no new discovery algorithm was needed for this milestone's measured gain.

Remaining costs are complete rasterization, fresh independent geometry/permission
rebuilds, global trial graph verification and shallow snapshot-map copies. Default
5,000/7,500 two-edit completion is blocked by raster work, and default many-region
progress stops at three edits. Larger and compact timings have only one repetition
per arm. Memory is a measured process working set, not an enforced RSS limit.
`wallSeconds` covers post-import construction through fidelity diagnostics;
serialization is timed separately, and interpreter startup/final file I/O are
outside that measurement. No end-to-end process startup timing is claimed.

Nominal collision, stud clearance, protection, grounding, component/dependency and
material rules are unchanged. These scoped nominal checks do not establish clutch
strength, stability, insertion feasibility or physical buildability. No real-model
generalization, curved-stock compatibility or production deployment is claimed.

## Final regression verification

| Check | Result |
| --- | --- |
| Full backend, after final implementation/test changes | **1,274 passed, 45 skipped, zero failures**, 1,580.58 s (26:20) |
| Existing M6A.2 plus new mechanism regressions | All 57 existing and 28 new cases included in the full run |
| Ruff | Passed |
| Formatting | 333 files checked, passed |
| Strict mypy | 168 app source files checked, passed |
| Docker local backend build | Passed, actual process exit 0 |
| Final source/contract/asset/parity checks after full suite | Passed; `preservation-after-full.json` |
| Final whitespace/diff review | Passed; no unrelated tracked changes |

The 45 skips are the existing **44 PostgreSQL integration cases** without
`TEST_DATABASE_URL` and **one Linux-procfs case** on Windows. Those environment
checks remain unverified. The optional existing local V4 model regression ran and
passed; no new real-model pilot was started. Frontend checks are inapplicable
because frontend code and public output contracts are unchanged. No normal test
called a paid provider or production cloud resource.

The full suite ran once with host execution access for pytest-asyncio loopback
support. The diagnostic 180-second stack dump occurred in the existing V4
resolution-calibration test, which completed successfully in 289.58 s. PowerShell
classifies native stderr as an error even for successful commands; the running
pytest process's actual exit **0** was independently captured through its Windows
process handle without restarting tests (`full-backend-process-exit.json`).
Likewise the sandbox Docker attempt could not write its existing buildx lock;
the host build's actual process exit **0** is in `docker-result.json` and its log.
No assertion, test selection, work limit or application behavior was changed to
handle these execution-environment issues.

All implemented performance changes are retained. No performance optimization
needed reverting. The initial many-region plate-stack specification was corrected
before matched workload measurements, as documented above; it was not used to
support a speedup claim. Broader copy-on-write structures, incremental connectivity
and incremental rasterization were investigated at the profiling/design boundary
and deliberately left unimplemented.

## Readiness and recommended next step

The measured improvement is sufficient to proceed to a **bounded offline
curved-stock compatibility review** and then a **small held-out real-model
diagnostic pilot** with reviewed stock and fixed resolving diagnostics. The
500/2,500-part controls retain two edits, and the new compact workload establishes
three default-budget and five controlled successive edits across all three
admitted identities. This supports further offline investigation without an
engine rewrite.

The pilot should begin at a bounded 500–2,500-part scale and report actual stock,
termination and independent audit outcomes. Mixed 11477/15068 compatibility still
requires its own body/frame/connector review; 50950 remains blocked. The raster
work cap and shared-X sweep case prevent a general large-model scalability claim.
This milestone stops here: curved qualification, ranking calibration, another part
batch, production integration and deployment were not started. No commit, push,
merge or deployment was performed.

## Reproduction

From `backend/`, using the existing locked environment and a writable uv cache:

```text
uv run --offline --no-sync python scripts/run_catalogue_milestone_6a2b.py --arm P0 --workload 500 --output ../artifacts/catalog-expansion/milestone-6a2b/new-p0-500.json
uv run --offline --no-sync python scripts/run_catalogue_milestone_6a2b.py --arm P1 --workload 500 --output ../artifacts/catalog-expansion/milestone-6a2b/new-p1-500.json
uv run --offline --no-sync python scripts/run_catalogue_milestone_6a2b.py --arm P1 --workload many --metrics --output ../artifacts/catalog-expansion/milestone-6a2b/new-many.json
uv run --offline --no-sync pytest -q tests/test_catalogue_performance.py tests/test_iterative_reconstruction.py
uv run --offline --no-sync ruff check .
uv run --offline --no-sync ruff format --check .
uv run --offline --no-sync mypy app
uv run --offline --no-sync pytest -q
```

Append `--profile` for a separate instrumented run, or `--controlled` for the
explicit non-operational equivalence budgets. `compact`, the numeric tiers,
`small-3039-incline`, `small-3039-flat` and `mixed-4286-90` select other fixtures.
The preserved `run_matrix.py` records the complete sequential experiment list
and refuses to reuse its output directory. Individual outputs also use exclusive
creation. Frozen P0 source and old evidence are retained locally rather than
checked in as duplicate application code.
