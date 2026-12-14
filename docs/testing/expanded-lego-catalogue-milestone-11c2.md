# M11C.2 bounded attachment-zone retiling

**Outcome: independently audited partial recovery; the development gate was not met.** One frozen treatment replaced an obstructing conventional owner with two conventional pieces. It recovered six net feature target cells and improved authored depth slightly. The treatment reached its 24-proposal limit, so this is a bounded incumbent rather than an optimum or a proof that other repairs are impossible.

## Method and provenance

The original pinned Boom Box source, 32-stud transform, two-plate offset, 1,916 original placements, 39-piece foundation, masks, 6,336 inherited cavity exception memberships, feature, opening witness and local/whole frames were reused. The sealed baseline consumer independently audited the original assembly. The source feature has 535 original target cells: 263 covered and 272 missing. The local frames include contextual geometry and their score is not a perfectly isolated handle metric.

M11C.1C saved only 32 candidate/first-conflict records from its 109 permission survivors; the other 77 candidate poses could not be reconstructed from the saved records and were not fabricated. Before proposals, this treatment froze the original evidence hashes, a lifted-grid scope `(0,17,43)` to `(32,31,76)`, deterministic ordering by missing-feature opportunity, fewer removed owners and canonical pose, and work limits. It rechecked the sound permission prefilter and full original permission predicate, queried the existing spatial index and checked **all nearby owners** for continuous-body and stud-clearance conflicts. The whole-owner envelope overlap set was also included for existing `iterative_reconstruction.repack`. It recorded retained dependents and potential interfaces; the full opportunity record is saved in ignored `m11c2/opportunities.json`.

Of 32 distinct recorded opportunities, 29 met the frozen owner, scope and exception rules; two involved an owner crossing the declared scope and one involved an owner carrying an inherited cavity exception. Exception-bearing owners were excluded rather than transferring or inventing exceptions. Foundation and all owners outside the selected neighbourhood were immutable. The existing conventional envelope repacker generated replacements around each recorded primary; these candidates were checked through the existing full `Assembly.propose` transaction, including retained dependencies, permissions and historical protection. This is a restricted existing repacking strategy, not an exhaustive local joint search. New pieces were black and checked against the existing manufactured-colour rules.

Twenty-four coordinated proposals were attempted before the frozen cap: 15 were mechanically valid and nine failed with `support unreachable`. A valid proposal was considered for selection only if it gained net feature target coverage and lost no previously covered target cells outside the feature. The winning transaction removed whole owner 1663, a light-bluish-grey 3010 at `(4,21,57)`, rotation 90, and added a black 3003 at `(4,23,57)`, rotation 0, plus a black 3004 at `(4,21,57)`, rotation 90. The colour change is confined to the replaced owner; all other retained placements and colours remain exact. Independent replay confirmed both additions have reviewed support edges from retained owner 1526, a 3004 at `(4,22,54)`. The final assembly contains 1,917 pieces, one grounded connected component, unchanged foundation, no loss of original outside-feature target coverage and no transferred historical exceptions. Its complete independent assembly audit passed; a second replay of the exact selected transaction and audit also passed. Neither audit proves clutch, strength, load-bearing capacity or human assembly feasibility.

After execution, an explicit scope guard was added for candidate and replacement poses. All 32 original recorded primary poses were independently checked within that scope, and both selected replacements are within it; this defensive check does not alter the saved treatment result. No treatment was rerun to seek a better result.

## Feature and fidelity results

| Measurement | S0 | S1 |
| --- | ---: | ---: |
| Covered / missing feature target cells | 263 / 272 | 269 / 266 |
| Feature target coverage | 49.16% | 50.28% |
| Local nominal depth loss, mm | 7.286084 | 7.267626 |
| Local authored depth loss, mm | 7.408199 | 7.390399 |
| Whole nominal depth loss, mm | 4.598214 | 4.587062 |
| Whole authored depth loss, mm | 4.645661 | 4.633948 |
| Local authored missing / excess pixels | 2,047 / 1,860 | 2,011 / 1,860 |
| Whole authored missing / excess pixels | 17,702 / 11,030 | 17,402 / 11,030 |

Net missing-cell reduction is **6 of 272, or 2.21%**; local authored depth improved **0.24%** and whole authored depth improved **0.25%**. Thus the 20% / 55-cell and 10% local-authored thresholds were not met. S1 local authored silhouette IoU front/side/rear/top/opposite-side is 0.640167 / 0.936449 / 0.640167 / 0.948776 / 0.936449; whole is 0.907648 / 0.947562 / 0.907648 / 0.967858 / 0.947562. None of the whole-view IoUs regressed relative to S0. All per-view missing and excess counts and nominal/authored metrics are preserved in `result.json`.

The frozen 378-pixel projected opening witness had 28 baseline authored occlusions and 28 final occlusions: **zero new occlusions and zero previously occluded pixels cleared**. This satisfies the projected-ray non-intrusion check only. The source is open and the 2D witness does not prove complete 3D opening preservation, so the complete gate remains unavailable as well as missing its numerical improvement thresholds. Identically framed source, baseline and S1 authored close-ups and 20 mm-saturation error maps are saved as `local-comparison.png` and `whole-comparison.png`; the small change is not a demonstrated perceptual improvement.

## Bounds and verification

The protocol limited recorded opportunities to 32, proposals to 24, removed owners to three per transaction and six total, additions to eight per transaction and 32 total, candidate geometry to 2,500, coverage memberships to 3,000,000, retained/candidate pair checks to 20,000, search to 120 seconds and assembly to 2,500 pieces. Discovery used 32 candidate geometries, 13,368 coverage memberships, 187 pair checks and 220 prefilter lookups; the existing transactional work counters additionally recorded 67 geometry builds and 370,636 validation-work units. Search took 0.968 seconds after baseline preparation; the recorded 12.719-second final-audit interval includes authored witness rendering. Evaluation time was not separately captured. Peak process working set recorded at the end of search was 596,541,440 bytes; this is not a hard memory bound or a peak for subsequent rendering. Some declared geometry, pair and raster counters are not independently enforced cumulatively across every proposal and evaluation phase, and deadlines are cooperative. These remain limitations against larger or production use.

The focused and relevant suites passed **53 tests**. Ruff, formatting, strict mypy and `git diff --check` passed. The 121-file M11A execution freeze and all 29 authored JSON plus 156 DAT snapshot hashes matched. No full regression, Docker, paid provider or cloud service was used.

Changed files in this milestone: `backend/scripts/run_retile_m11c2.py`, `backend/tests/test_retile_m11c2.py`, `docs/architecture/structure-first-reconstruction.md`, and this report. Prior uncommitted M11C work, ignored evidence and the unrelated untracked file are preserved. Nothing was staged or committed.

Windows CMD from repository root. The treatment output is overwrite-protected and should not be rerun merely to seek a preferred result:

```cmd
cd backend
.venv\Scripts\python.exe -m pytest -q tests\test_retile_m11c2.py tests\test_permission_first_m11c1c.py tests\test_structure_first_m11c1.py tests\test_historical_cavity_protection.py tests\test_joint_reconstruction.py tests\test_independent_baseline_replay.py
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m ruff format --check .
.venv\Scripts\python.exe -m mypy app
cd ..
backend\.venv\Scripts\python.exe artifacts\catalog-expansion\milestone-11b\m11b2\verify-evidence.py
git diff --check
```
