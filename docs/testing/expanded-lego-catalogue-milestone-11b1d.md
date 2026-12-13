# M11B.1D: small-assembly B1 control

**Result:** the actual bounded B1 engine was invoked on all four saved J0 assemblies and all four returned assemblies passed independent mechanical audit. J1 improved on J3 on the incline; J3 improved on J1 on the diagonal; J1 regressed on the curve. This is exploratory evidence for a different one-region control, not a prospective pass of the original J2 architecture gate or the failed catalogue gate.

## Frozen protocol

The runner verifies the M11B.1C source-frame archive and original protocol/result hashes, checks each saved J0 placement-record hash, rebuilds the starting assembly and saves the new one-region rule and limits before B1. The region is seed `(2,1,2)` with `missing=True`, in unshifted stud/plate coordinates. Its five 160-pixel camera frames cover the entire original physical 32 x 16 x 12.8 mm fixture; the foundation remains the z=0 3020, all 4 x 2 x 4 cells are permitted and no protection cells are introduced. No separate local frames or foundation offset are used. Whole-frame coverage does **not** imply a global candidate search: the actual B1 enumerator generated 1,536 distinct poses at this seed, with x anchors -1..3, y -2..2 and z -1..5, then applied its bounds, material and screening gates. Each unchanged engine pass screened 156 in-bounds poses and allowed at most 96 into planning. The 2,268 total screening allowance belongs to one region here rather than being shared among three historical regions. One region and one whole-fixture evidence group are a new protocol, not the historical three-region experiment.

The runner calls `iterative_reconstruction.reconstruct` with six reviewed specialised identities, black, the original `CandidateExperiment()` B1 ordering, the default support planner, nominal selector and unchanged default operational budgets. It checks the final foundation, cap, connectivity and an independent rebuild/audit. It does not rerun J0/J1. `m11b1d/run/freeze.json` and `results.json` preserve the new protocol, exact accepted transactions, placements, per-view metrics, work and timings; original M11B evidence remains intact.

## Results

The occupancy score is the nominal union symmetric difference, not the B1 nominal ray selector. All J3 results audited and were limited incumbents, not exhaustive B1 searches.

| Fixture | Arm | Occupancy error | Pieces | Pooled nominal mm | Pooled authored mm | Retained specialised | B1 stop / transactions |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| Incline | J0 / J1 / J3 | 144 / 128 / 144 | 3 / 6 / 3 | 2.593 / 2.444 / 2.593 | 2.318 / 1.785 / 2.318 | none / two 54200 / none | candidate limit / 0 |
| Curve | J0 / J1 / J3 | 152 / 120 / 152 | 3 / 7 / 3 | 2.307 / 1.902 / 2.307 | 1.736 / 1.902 / 1.736 | none / four 54200 / none | candidate limit / 0 |
| Diagonal | J0 / J1 / J3 | 96 / 96 / 144 | 5 / 5 / 5 | 1.642 / 1.642 / 1.329 | 2.726 / 2.726 / 2.520 | none / none / 24299 at (2,0,2), 270 degrees | screening limit / 1 |
| Flat | J0 / J1 / J3 | 0 / 0 / 0 | 3 / 3 / 3 | 0 / 0 / 0 | 1.325 / 1.325 / 1.325 | none | candidate limit / 0 |

On the incline, J1 authored loss is approximately 23.0% lower than J3; B1 did not recover the improvement within its bounded search. On the curve J3 stayed at the J0 loss, avoiding the approximately 9.6% J1 regression. On the diagonal J3 improved over J0/J1 by approximately 7.5% while using the same five parts, despite increasing occupancy error. Thus J1 does not consistently outperform J3; the differences also involve construction order, candidate opportunity and objective, not architecture alone. The incline improvement coincided with six versus three total parts, so its part-count contribution is unresolved. The equal-count diagonal result shows that part-count difference alone cannot explain every observed difference.

J3 authored silhouette IoU in front / side / rear / top / opposite-side order was: incline 0.8355 / 0.9403 / 0.8355 / 1 / 0.9403; curve 0.8906 / 0.9403 / 0.8906 / 1 / 0.9403; diagonal 0.8500 / 0.9019 / 0.8500 / 1 / 0.9019; flat 0.9059 / 0.9019 / 0.9059 / 1 / 0.9019. Diagonal missing counts were 228 / 0 / 228 / 0 / 0 and excess 384 / 816 / 384 / 0 / 816. The full per-view missing, excess, loss and IoU records for every fixture are in `results.json`.

Incline, curve and flat each inspected 1,536 screening poses and planned 96 candidates; diagonal inspected 2,268 over two passes and planned 192 candidates. All experienced planning truncation, and diagonal additionally exhausted the screening allowance. J3 total elapsed, including source verification, audits and evaluation, was 4.75 / 3.30 / 5.66 / 3.77 seconds respectively; J0 construction had previously taken about 4–5 seconds, and J1 joint runs about 22–24 seconds. These timings have different work definitions and are not a controlled cost benchmark. The bounded evidence does not show that the extra joint cost is generally justified. Given the curve regression, mixed diagonal result, small synthetic sample and incomplete resource bounds, it does not presently justify a broader prospectively frozen architecture experiment without a separately reviewed rationale and protocol. No objective-tuning cycle is proposed.

## Earlier packing control

The M11B.1C adapter derived coarse demand from quarter-grid cell centres and reserved the fixed plate. The existing `pack_volume` scores covered demand first, then favours larger permitted volume; full permission permits excess material, so selection of a 3001 spanning z=1..4 is consistent with that mechanism rather than evidence of a demonstrated reservation bug. However, this coarse target omits the historical source-derived shell/reinforcement construction and is not established as an equally meaningful matched pipeline. The optional J2-small B1 experiment was therefore not claimed or run. Original J2 remains unavailable.

## Bounds and verification

The adapter checks at most five 160 x 160 source frames, 100,000 source or output triangles, an eight-part cap, a 60-second cooperative evaluation deadline, and a 4 MB JSON output cap; existing B1 budgets bound search/raster work and audit work. The final audit uses fresh existing `Work` limits. Memory is not hard-capped: peak process working set was approximately 115–129 MB over the sequential process, not a per-fixture allocation limit. Triangle checks occur after assembly mesh construction; whole-process and per-raster hard deadlines, total visual/output work, and some output allocation are not fully bounded. Runtime errors and work limits in per-fixture execution are retained as incomplete; output-limit failure itself is not yet persisted as a structured record. These limitations and the general joint-solver pre-allocation gaps remain.

The focused and relevant mechanical suites passed 135 tests. Ruff, formatting, strict mypy and git diff --check passed; all 29 JSON and 156 DAT files matched the existing snapshot. The milestone changes are `backend/scripts/run_joint_reconstruction_m11b1d.py`, `backend/tests/test_joint_reconstruction_m11b1d.py`, `docs/testing/expanded-lego-catalogue-milestone-11b1d.md`, `docs/architecture/joint-surface-structure-reconstruction.md`, and `docs/architecture/expanded-lego-catalogue-plan.md`. All earlier uncommitted files, ignored source and solver evidence, the M11A.3 whitespace correction and unrelated untracked file are preserved. The diagonal mesh retains the M11B.1C T-junction/topological-watertightness limitation. No production code or historical algorithm changed and nothing was staged.

Windows CMD from repository root (choose a fresh output name):

```cmd
cd backend
.venv\Scripts\python.exe -m scripts.run_joint_reconstruction_m11b1d --run-name fresh-review
.venv\Scripts\python.exe -m pytest -q tests/test_joint_reconstruction_m11b1d.py tests/test_joint_reconstruction_m11b1c.py tests/test_joint_reconstruction.py tests/test_specialised_qualification.py tests/test_mixed_stock_qualification.py
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m ruff format --check .
.venv\Scripts\python.exe -m mypy app
cd ..
git diff --check
```
