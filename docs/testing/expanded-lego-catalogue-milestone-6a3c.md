# M6A.3C.1: immutable screening geometry cache

C1 is an offline opt-in (`CandidateExperiment(reuse_geometry=True)`); B0,
B1, B2, candidate order, regional allocation, selection, and production routing
are unchanged. Duck C0 was verified previously against
B1 and was not rerun here.

The cache reuses only `GeometryCache` geometry, including transformed occupancy,
under its existing contract and full `BrickPlacement` key (part, anchor, rotation,
and colour). It is created per reconstruction, so no geometry is shared across
inputs or runs. Geometry does not depend on the allowed mask or assembly. Bounds,
colour, material membership, explicit and historical protection are checked on
every inspection. The full permission result is never cached. In particular,
owner-dependent inherited cavity exceptions, their retirement, and all owner,
support, grounding, collision, dependency, ray, scoring and complete transaction
checks continue to use the current assembly.

The existing geometry-entry budget bounds the shared cache; FIFO eviction clears
its local-shape cache. The original per-screening-call geometry limit remains
in force even for hits. Every hit consumes a logical screening inspection.
New counters record hits, misses, static computations, avoided computations,
evictions, permission checks and remaining entries. The existing `screening
geometry builds` counter retains its historical meaning: in-bounds geometry
requests, including hits; `geometry builds` counts actual builds. The cache byte
figure is a partial estimate of shallow occupancy containers and array buffers,
not peak memory; it omits cell objects and may count shared objects twice.
The 2,268 screening, 756-per-region, 96 planning, 768 candidate, 1,536 trial,
20 million validation, 200 million raster, 120-second deadline and other existing
budgets remain in force.

The focused iterative reconstruction, specialised geometry, performance and
historical cavity selection passed 118 tests; three cache-specific tests passed
again after the final test edit. Ruff, Ruff format check and strict mypy passed
using the existing virtual environment. `uv run` could not write its sandboxed
external cache. The full suite and Docker build were deferred as requested.

The corrected Duck C1 run passed independent audit and produced the same saved
placements, candidate decisions, transactions, inventory, nominal loss and all
frozen metrics as C0. Its initial in-memory comparison incorrectly compared
Python tuples to JSON arrays; the runner now normalises JSON before comparison.
The corrected run recorded 2,268 inspections, 1,806 cache misses, zero hits and zero
saved builds, 1,806 permission checks, 288 candidates and trials, 8,033,312
validation units and 59,260,404 raster units. The partial cache estimate was
91,953,184 bytes, with 1,806 pose entries and 12 local entries; peak process
working set was 794,361,856 bytes versus C0's 664,440,832 bytes. Search
time was 64.782 seconds versus C0's 60.797 seconds; these separate runs are not
a controlled timing benchmark. All original work counters matched exactly. This result does
not establish a speedup and raises a memory concern. Keep B1 preferred.

Both produced 1,979 parts, two independently audited transactions and two
surviving 3039 slopes. Authored local error changed from 3.955520 to 3.933239 mm,
and whole error from 4.500997 to 4.497491 mm. Nominal local error changed from
3.928350 to 3.906069 mm and whole error from 4.407547 to 4.404031 mm. Full
per-view metrics and transaction records are in the ignored result JSON files;
no private input assets are published here.

Changed files: `backend/app/conversion/iterative_reconstruction.py`,
`backend/tests/test_iterative_reconstruction.py`,
`backend/scripts/run_catalogue_milestone_6a3c.py`, and this report.

From Windows CMD in `backend`, choose fresh paths (directories must not exist):

```cmd
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a3c --model duck --arm C0 --output ..\artifacts\catalog-expansion\milestone-6a3c\duck-c0-new
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a3c --model duck --arm C1 --output ..\artifacts\catalog-expansion\milestone-6a3c\duck-c1-new
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a3c --model mansion --arm C0 --output ..\artifacts\catalog-expansion\milestone-6a3c\mansion-c0-new
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a3c --model mansion --arm C1 --output ..\artifacts\catalog-expansion\milestone-6a3c\mansion-c1-new
```

Duck C1 compares its JSON-normalised result to the existing `duck-c0-reference-01`
result and fails on a mismatch. The local frozen assets and reference are needed;
output directories are never overwritten. Mansion arms have not been run.

Corrected results are saved in `artifacts/catalog-expansion/milestone-6a3c/duck-c1-02/result.json`.
The two accepted transactions were in regions 1 and 2, with reported mean gains
of 4.285296 and 1.482448 mm respectively. Both passed independent audits.
Authored local missing/excess rays changed from 5,994/2,851 to 5,798/2,907;
whole missing/excess changed from 8,172/6,452 to 8,142/6,464.

| Authored view | Before IoU | After IoU |
| --- | ---: | ---: |
| region-0-front | 0.877328 | 0.877328 |
| region-0-side | 1.000000 | 1.000000 |
| region-0-rear | 0.877328 | 0.877328 |
| region-0-top | 0.966123 | 0.966123 |
| region-0-opposite-side | 1.000000 | 1.000000 |
| region-1-front | 0.950073 | 0.950073 |
| region-1-side | 1.000000 | 1.000000 |
| region-1-rear | 0.950073 | 0.950073 |
| region-1-top | 0.974384 | 0.974384 |
| region-1-opposite-side | 1.000000 | 1.000000 |
| region-2-front | 1.000000 | 1.000000 |
| region-2-side | 0.938971 | 0.943225 |
| region-2-rear | 1.000000 | 1.000000 |
| region-2-top | 0.994863 | 0.994863 |
| region-2-opposite-side | 0.938971 | 0.943225 |
| whole-front | 0.945790 | 0.945790 |
| whole-side | 0.951427 | 0.951642 |
| whole-rear | 0.945790 | 0.945790 |
| whole-top | 0.971279 | 0.971279 |
| whole-opposite-side | 0.951427 | 0.951642 |

## C2 scheduling policy

C2 uses B1's ordered, deduplicated domain without C1's shared geometry cache.
Domains are enumerated once per reconstruction. Each assembly version starts
with a circular cursor per region and any previously screened but unplanned
pose identities. All identities are screened again against the current state;
no permission or planning outcome is retained. In each round, every region with
planning capacity receives up to `max(1, min(screening_poses // (3 * regions),
remaining // regions))` inspections before any region is planned. Thus the first three-region round
allocates at most 252 inspections per region, reserving the rest until a later
round or assembly version. If no transaction is accepted, additional fair
rounds release unused capacity to regions with remaining opportunities and
planning capacity. A region may plan at most 96 candidates cumulatively per
assembly version; its excess permitted pose identities carry forward and are
revalidated after an accepted transaction. Cursors and queues are bounded by
the original finite pose domains. Candidates are never planned twice in the
same version, even when regions overlap. Existing complete validation, scoring,
transaction, and global budgets are unchanged.

A first C2 execution exposed that the initial policy consumed the last 252
inspections in one region instead of dividing them fairly in version 2. That
run is not treated as the final evaluation. The policy above was corrected for
that invariant before the final run; this was a correctness correction, not a
change to scoring or a search for a better Duck result. Two earlier attempts
were stopped before producing results while accounting was being corrected.

## Corrected Duck C2 outcome

The corrected policy was run once on the frozen Duck inputs into
`artifacts/catalog-expansion/milestone-6a3c/duck-c2-04/result.json`.
The final independent audit passed. Ordered final placements, the entire final
inventory, and every nominal and authored evaluation metric (including all
per-view IoUs) exactly equal C0. Both have 1,979 parts, two surviving 3039
slopes and two independently audited accepted transactions, in regions 1 and 2,
with mean gains 4.285296 and 1.482448 mm. There were no new final replacements,
so no new before/after inspection panels were generated. The private machine
result contains the full transaction and per-view records.

| Measure | C0 | C2 |
| --- | ---: | ---: |
| Logical inspections | 2,268 | 2,268 |
| Complete candidates / trials | 288 / 288 | 566 / 576 |
| Mechanically eligible trials | 75 | 117 |
| Validation work | 8,033,312 | 10,362,560 |
| Protection queries | 4,857,039 | 5,943,028 |
| Raster work | 59,260,404 | 77,001,760 |
| Search seconds | 60.797 | 68.703 |
| Final audit seconds | 9.688 | 9.281 |
| Peak process working set, bytes | 664,440,832 | 669,339,648 |
| Stop reason | screening limit | screening limit |

C2 enumerated 132 original and 2,268 alternative pose instances, removed 108
within-region duplicates, and made 2,268 inspections of 2,092 distinct physical
poses, including 176 repeated inspections. Initial region allocations were
252/252/252 in versions 0 and 1 and 84/84/84 in version 2. Reservations after
those initial rounds were 1,512, 252 and 0 inspections. The counter for later
rounds was 504 inspections: it includes released reservations as well as
redistribution, not solely transfers from another region. Total regional
consumption was 588/840/840. Version 0 planned 96/83/61 candidates by region;
version 1 planned 69/96/96; version 2 planned 10/10/45. The scheduler planned
108 previously queued pose identities after re-screening, had at most 280 queued
poses at a round boundary and had none queued at termination. Pose domain and
queue storage are bounded by the original finite per-region domains; no geometry
cache is shared. Existing per-region geometry-entry limits are cumulative across
batches within an assembly version. Where fewer inspections remain than active
regions, complete coverage is mathematically impossible.

Final nominal local/whole error was 3.906069/4.404031 mm; authored local/whole
error was 3.933239/4.497491 mm. Authored local missing/excess rays were
5,798/2,907 and whole missing/excess rays were 8,142/6,464. The C0/C1 per-view
IoU table above applies exactly to C2 as well. C2 has equivalent fidelity with
higher measured work, so B1 remains preferred. The two runtimes are individual
runs rather than a controlled benchmark. Mansion remains untested.

From Windows CMD in `backend`, with fresh paths:

```cmd
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a3c --model duck --arm C2 --output ..\artifacts\catalog-expansion\milestone-6a3c\duck-c2-new
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a3c --model mansion --arm C0 --output ..\artifacts\catalog-expansion\milestone-6a3c\mansion-c0-new
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a3c --model mansion --arm C2 --output ..\artifacts\catalog-expansion\milestone-6a3c\mansion-c2-new
```

After the final scheduler correction, the focused iterative reconstruction,
specialised geometry, performance and historical protection selection passed
**123 tests in 61.39 seconds**. Ruff, the Ruff formatting check, and strict mypy
passed using the existing virtual environment. Full backend regression, the
historical parity matrix and Docker were deferred as requested. The applicable
changed files remain the implementation, iterative tests, M6A.3C runner and this
report listed above; the pre-existing unrelated untracked file was untouched.

After the Duck run, a termination-reporting edge case was corrected: if a
region fills its per-version planning limit while uninspected identities remain,
the scheduler reports the planning limit rather than claiming exhaustion. This
branch does not apply to the Duck result, which exhausted its screening budget.
The correction does not change screening or planning choices.

## M6A.3C.3 final experimental analysis

This section supersedes earlier statements that Mansion or closure verification were pending. The earlier unsuccessful and corrected executions remain documented above. C0 is the B1 reference; Mansion C1 was intentionally not evaluated. The runs were not repeated.

| Measure | Duck C0 | Duck C1 | Duck C2 | Mansion C0 | Mansion C2 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Logical inspections | 2268 | 2268 | 2268 | 2268 | 2032 |
| Unique physical poses | not recorded | not recorded | 2092 | not recorded | 2032 |
| Complete candidates | 288 | 288 | 566 | 168 | 168 |
| Complete replacement trials | 288 | 288 | 576 | 168 | 168 |
| Mechanically eligible trials | 75 | 75 | 117 | 16 | 16 |
| Scored candidates | 75 | 75 | 117 | 16 | 16 |
| Accepted transactions | 2 | 2 | 2 | 0 | 0 |
| Surviving specialised parts | 2 | 2 | 2 | 0 | 0 |
| Final parts | 1979 | 1979 | 1979 | 1330 | 1330 |
| Local nominal error (mm) | 3.906069 | 3.906069 | 3.906069 | 5.824624 | 5.824624 |
| Local authored error (mm) | 3.933239 | 3.933239 | 3.933239 | 5.834210 | 5.834210 |
| Whole nominal error (mm) | 4.404031 | 4.404031 | 4.404031 | 4.841165 | 4.841165 |
| Whole authored error (mm) | 4.497491 | 4.497491 | 4.497491 | 4.878691 | 4.878691 |
| Local nominal missing / excess rays | 5870 / 2839 | 5870 / 2839 | 5870 / 2839 | 23297 / 4994 | 23297 / 4994 |
| Whole nominal missing / excess rays | 8738 / 5294 | 8738 / 5294 | 8738 / 5294 | 13207 / 21093 | 13207 / 21093 |
| Local authored missing / excess rays | 5798 / 2907 | 5798 / 2907 | 5798 / 2907 | 22869 / 5426 | 22869 / 5426 |
| Whole authored missing / excess rays | 8142 / 6464 | 8142 / 6464 | 8142 / 6464 | 12035 / 22393 | 12035 / 22393 |
| Validation work | 8,033,312 | 8,033,312 | 10,362,560 | 2,095,651 | 2,095,459 |
| Protection queries | 4,857,039 | 4,857,039 | 5,943,028 | 1,193,720 | 1,193,528 |
| Raster work | 59,260,404 | 59,260,404 | 77,001,760 | 15,492,340 | 15,492,340 |
| Search seconds | 60.797 | 64.782 | 68.703 | 19.703 | 16.719 |
| Final audit seconds | 9.688 | 9.765 | 9.281 | 7.687 | 8.297 |
| Peak process working set (bytes) | 664,440,832 | 794,361,856 | 669,339,648 | 600,489,984 | 596,656,128 |
| Stop reason | screening limit | screening limit | screening limit | screening limit | per-region candidate limit |
| Independent final audit | passed | passed | passed | passed | passed |

Per-view authored IoU (all five arms shown):

| View | Duck C0 | Duck C1 | Duck C2 | Mansion C0 | Mansion C2 |
| --- | ---: | ---: | ---: | ---: | ---: |
| region-0-front | 0.877328 | 0.877328 | 0.877328 | 0.932408 | 0.932408 |
| region-0-side | 1.000000 | 1.000000 | 1.000000 | 0.900647 | 0.900647 |
| region-0-rear | 0.877328 | 0.877328 | 0.877328 | 0.932408 | 0.932408 |
| region-0-top | 0.966123 | 0.966123 | 0.966123 | 0.922984 | 0.922984 |
| region-0-opposite-side | 1.000000 | 1.000000 | 1.000000 | 0.900647 | 0.900647 |
| region-1-front | 0.950073 | 0.950073 | 0.950073 | 0.926119 | 0.926119 |
| region-1-side | 1.000000 | 1.000000 | 1.000000 | 0.809358 | 0.809358 |
| region-1-rear | 0.950073 | 0.950073 | 0.950073 | 0.926119 | 0.926119 |
| region-1-top | 0.974384 | 0.974384 | 0.974384 | 0.847708 | 0.847708 |
| region-1-opposite-side | 1.000000 | 1.000000 | 1.000000 | 0.809358 | 0.809358 |
| region-2-front | 1.000000 | 1.000000 | 1.000000 | 0.844380 | 0.844380 |
| region-2-side | 0.943225 | 0.943225 | 0.943225 | 0.936016 | 0.936016 |
| region-2-rear | 1.000000 | 1.000000 | 1.000000 | 0.844380 | 0.844380 |
| region-2-top | 0.994863 | 0.994863 | 0.994863 | 0.873955 | 0.873955 |
| region-2-opposite-side | 0.943225 | 0.943225 | 0.943225 | 0.936016 | 0.936016 |
| whole-front | 0.945790 | 0.945790 | 0.945790 | 0.937058 | 0.937058 |
| whole-side | 0.951642 | 0.951642 | 0.951642 | 0.903785 | 0.903785 |
| whole-rear | 0.945790 | 0.945790 | 0.945790 | 0.937058 | 0.937058 |
| whole-top | 0.971279 | 0.971279 | 0.971279 | 0.841908 | 0.841908 |
| whole-opposite-side | 0.951642 | 0.951642 | 0.951642 | 0.903785 | 0.903785 |

Mansion C0 and C2 share the recorded source, ordered assembly, material mask and evaluation protocol hashes, protection registry, limits, foundation and baseline work; baseline elapsed seconds differ. Both use the same runner, admission, colour, regions, cap and 2,268 screening allowance; C2 explicitly changes scheduling. The records do not separately serialize every configuration parameter, so these identities are supported by the frozen baseline and runner rather than independently pinned in each result. Mansion C0 matches M6A.3B B1 exactly for ordered placements, candidates, transactions, inventory, all before/after metrics, stop reason and every search work counter; baseline differences are elapsed time only.

Mansion C2 accepted zero transactions, retained zero specialised parts and changed no nominal or authored metric or final placement relative to C0 or its starting assembly. It planned 168 candidates and 168 trials, with 16 eligible and scored, the same counts as C0, though candidate records differ. It inspected 2,032 unique poses versus 2,268 logical C0 inspections, used 192 fewer validation and protection units each, and identical raster work. It stopped at the per-region candidate limit with two queued identities; this is not domain exhaustion. The successful independent audit establishes the checked assembly invariants, not an improvement in fidelity.

Duck C1 exactly preserves C0 results and original work counters: 1,806 misses, zero hits or avoided builds, with 129,921,024 bytes greater observed peak working set. Duck C2 planned 566 versus 288 candidates and 117 versus 75 eligible trials, but retained identical ordered placements and all fidelity metrics; validation and raster work rose approximately 29% and 30%. Deterministic work counts are distinct from single-run elapsed times and peak working sets, which are not controlled benchmarks.

The post-Duck correction reports a regional planning limit when uninspected identities remain; it does not change search decisions. Duck C2 stopped at the screening limit, so its recorded result is unaffected. Mansion C2 records the corrected planning-limit stop. A focused regression exercises this reporting condition.

Decision: retain B0 as the unchanged default, B1 as the preferred experimental configuration, B2 as an optional research comparison, and C1/C2 as isolated non-preferred experiments. Mansion does not justify their complexity. These two frozen models and bounded searches do not establish broad fidelity generalisation, physical buildability or production readiness.

## Closure verification and reproduction

The implementation review found explicit opt-ins for C1 and C2, rejects their
combination, and leaves B0/B1/B2 and production routing unchanged. Screening
charges cache hits as inspections and repeats state-dependent permissions;
complete mechanical validation, transaction rollback and independent acceptance
and final audits remain in place. The cache and per-version regional geometry
calls retain existing bounds; adaptive queues contain only identities from finite
regional domains and planning is capped per region per assembly version. Existing
historical cavity exception identity and retirement remain covered by the
historical protection tests. The reporting correction changes no search decision.

The focused planning-limit regression plus catalogue snapshot and historical
cavity protection selection passed **18 tests in 2.48 seconds**. The snapshot
checks the 24 generated assets, 126 pinned source DATs, catalogue records,
production fitter order and V8.3/V8.4 eligibility. Fresh M5A and M6A.1 replays
matched their established records except runtime. The M6A.2b P1 500 control
matched its input hash, ordered placements, inventory, 500-to-498 part counts,
two accepted transactions and audit; timing, memory and diagnostic size differ.
Ruff check and format check (347 files), strict mypy (168 source files), and
Docker build passed. The first sandbox Docker attempt could not access the build
lock; a host-access retry succeeded. No production or paid services were used.

From Windows CMD in `backend`, use fresh output names and retain local frozen
inputs. The original C1 and corrected C2 execution histories above must not be
overwritten:

```cmd
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a3c --model duck --arm C0 --output ..\artifacts\catalog-expansion\milestone-6a3c\NEW-duck-c0
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a3c --model duck --arm C1 --output ..\artifacts\catalog-expansion\milestone-6a3c\NEW-duck-c1
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a3c --model duck --arm C2 --output ..\artifacts\catalog-expansion\milestone-6a3c\NEW-duck-c2
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a3c --model mansion --arm C0 --output ..\artifacts\catalog-expansion\milestone-6a3c\NEW-mansion-c0
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a3c --model mansion --arm C2 --output ..\artifacts\catalog-expansion\milestone-6a3c\NEW-mansion-c2
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_5a --output-dir ..\artifacts\catalog-expansion\milestone-6a3c\NEW-m5a
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a1 --output-dir ..\artifacts\catalog-expansion\milestone-6a3c\NEW-m6a1
.venv\Scripts\python.exe scripts\run_catalogue_milestone_6a2b.py --arm P1 --workload 500 --output ..\artifacts\catalog-expansion\milestone-6a3c\NEW-p1.json
.venv\Scripts\python.exe -m scripts.capture_catalogue_parity --backend-root . --scope v4 --output-dir ..\artifacts\catalog-expansion\milestone-6a3c\NEW-v4 --compare-dir ..\artifacts\catalog-expansion\milestone-6a1\before-v4
.venv\Scripts\python.exe -m scripts.capture_catalogue_parity --backend-root . --scope v84 --output-dir ..\artifacts\catalog-expansion\milestone-6a3c\NEW-v84 --compare-dir ..\artifacts\catalog-expansion\milestone-6a1\before-v84
.venv\Scripts\python.exe -m pytest -q -ra
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
```

Run `docker build -t image-to-lego-api:local backend` from the repository root.
The PostgreSQL tests require the explicitly disposable local database described
in `docs/testing/README.md`. Local result files, source assets, checkpoints and
images remain ignored. The exact files for this milestone are
`backend/app/conversion/iterative_reconstruction.py`,
`backend/tests/test_iterative_reconstruction.py`,
`backend/scripts/run_catalogue_milestone_6a3c.py`, this report, and
`docs/architecture/expanded-lego-catalogue-plan.md`. The pre-existing unrelated
untracked file is excluded.

Nominal per-view IoU:

| View | Duck C0 | Duck C1 | Duck C2 | Mansion C0 | Mansion C2 |
| --- | ---: | ---: | ---: | ---: | ---: |
| region-0-front | 0.877328 | 0.877328 | 0.877328 | 0.932724 | 0.932724 |
| region-0-side | 1.000000 | 1.000000 | 1.000000 | 0.897865 | 0.897865 |
| region-0-rear | 0.877328 | 0.877328 | 0.877328 | 0.932724 | 0.932724 |
| region-0-top | 0.966123 | 0.966123 | 0.966123 | 0.922984 | 0.922984 |
| region-0-opposite-side | 1.000000 | 1.000000 | 1.000000 | 0.897865 | 0.897865 |
| region-1-front | 0.949886 | 0.949886 | 0.949886 | 0.926325 | 0.926325 |
| region-1-side | 1.000000 | 1.000000 | 1.000000 | 0.809358 | 0.809358 |
| region-1-rear | 0.949886 | 0.949886 | 0.949886 | 0.926325 | 0.926325 |
| region-1-top | 0.974384 | 0.974384 | 0.974384 | 0.847708 | 0.847708 |
| region-1-opposite-side | 1.000000 | 1.000000 | 1.000000 | 0.809358 | 0.809358 |
| region-2-front | 1.000000 | 1.000000 | 1.000000 | 0.848829 | 0.848829 |
| region-2-side | 0.943225 | 0.943225 | 0.943225 | 0.933543 | 0.933543 |
| region-2-rear | 1.000000 | 1.000000 | 1.000000 | 0.848829 | 0.848829 |
| region-2-top | 0.994863 | 0.994863 | 0.994863 | 0.873955 | 0.873955 |
| region-2-opposite-side | 0.943225 | 0.943225 | 0.943225 | 0.933543 | 0.933543 |
| whole-front | 0.947842 | 0.947842 | 0.947842 | 0.937147 | 0.937147 |
| whole-side | 0.953678 | 0.953678 | 0.953678 | 0.903856 | 0.903856 |
| whole-rear | 0.947842 | 0.947842 | 0.947842 | 0.937147 | 0.937147 |
| whole-top | 0.971279 | 0.971279 | 0.971279 | 0.841908 | 0.841908 |
| whole-opposite-side | 0.953678 | 0.953678 | 0.953678 | 0.903856 | 0.903856 |

Fresh historical parity captures matched all **8 V4 and 12 V8.4** reference
artifacts byte for byte. These are separate from the M5A, M6A.1 and M6A.2b
controls above.

The final host-run full offline backend regression completed with **1,351 passed,
0 failed, 45 skipped in 1,766.20 seconds (29:26)**. One skip requires Linux
procfs; 44 require `TEST_DATABASE_URL` for the explicitly disposable local
PostgreSQL test database. The earlier intermittent V8 preview/export failure did
not recur. Complete output is retained in the ignored local
`artifacts/m6a3c-final-pytest-host.log`. The initial sandboxed run stalled and
was interrupted; it is not counted as a completed regression.
