# M11B.1A: bounded joint optimiser smoke experiment

**Status: partial experimental implementation.** Four solver incumbents were independently audited, but the requested authored and nominal depth evaluations, broader exhaustive correctness cases, and fully structured resource-limit outcomes are not complete. This is not a production fitter or evidence of architectural superiority.

## Scope and method

`joint_reconstruction.solve` accepts explicit canonical placements of black 3024, 3023, 3005 and 54200, with a fixed connected conventional foundation. It applies existing assembly geometry, permissions and `pair_edges` to candidate pairs; an invalid isolated pair is not rejected for lack of global support. Each selected part requires a selected lower support or a fixed foundation support. Reviewed vertical edges rise strictly in height, so repeatedly following a selected support must terminate at the connected foundation. The solver caps total parts and independently rebuilds and audits the final assembly, retaining audit failures in the result. The audit does not establish physical strength or assembly feasibility.

The score is the symmetric difference between target and union body occupancy, sampled at quarter-stud by quarter-stud by quarter-plate centres, followed lexicographically by selectable part count. A primary error is weighted by candidate count plus one; objective numbers across arms are consequently not directly comparable. Studs are excluded from this occupancy score but included in mechanical checking. The 54200 uses reviewed nominal sampled occupancy. Limits are 512 candidates, 130,816 candidate pairs and support edges, 500,000 occupancy memberships, a cooperative 60-second pair-preparation deadline and a 60-second single-worker CP-SAT solve with seed zero. These limits are incomplete: geometry construction and target size do not yet have independent hard bounds, memory is not measured or capped, and limit failures raise exceptions instead of producing structured outcomes.

## Frozen smoke fixtures and results

The runner specifies a 2 x 1 x 6-plate domain, a black 3023 foundation at (0,0,0), all cells permitted, no protected cells and a five-part cap. Candidate anchors and orientations are enumerated in the runner; both arms share 21 conventional candidates, while J1 adds 32 slope poses. The flat analytic roof is three plates above the base; the incline roof is `1.5 + x` plates, with x in studs. Both targets extend over the domain footprint and are sampled independently of part meshes. These are very small smoke fixtures, not the broader M11B.1 benchmark. No camera-based evaluation was completed.

| Fixture | Arm | Status | Nominal union error | Selected pieces | Conflicts | Support edges | Variables / constraints | Audit |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| Incline | J0 | OPTIMAL | 32 | 3 | 52 | 49 | 661 / 709 | passed |
| Incline | J1 | OPTIMAL | 32 | 3 | 404 | 113 | 693 / 1085 | passed |
| Flat | J0 | OPTIMAL | 0 | 3 | 52 | 49 | 661 / 709 | passed |
| Flat | J1 | OPTIMAL | 0 | 3 | 404 | 113 | 693 / 1085 | passed |

On the incline both arms selected 3023 at (0,0,0), 3023 at (0,0,1), and 3024 at (1,0,2); on the flat both selected 3023 at (0,0,0), (0,0,1), and (0,0,2). All orientations are zero. No 54200 was selected. Each bound equalled its objective; elapsed total times were approximately 0.17, 0.64, 0.34 and 0.59 seconds respectively. The equal sampled scores do not establish equal authored fidelity. Raw ignored results are in `artifacts/catalog-expansion/milestone-11b/m11b1a/results.json`.

## Verification and limitations

One four-candidate exhaustive test enumerates every subset, independently builds and audits each valid assembly, and agrees with the solver's lexicographic optimum. Additional tests exercise a selected support and slope, floating rejection, protected volume, cap and duplicate identities. They do not yet provide the full requested independent exhaustive set, pair-order checks, failure-retention injection, or an explicit disconnected-group oracle. The target construction test does not substitute for those cases. Normal and authored depth metrics, image comparisons, fixture/source hashes, peak memory, per-phase timings and complete work counters remain unimplemented. Thus the requested completion criteria are not met and the smoke results should not be used as an authored-fidelity comparison.

Focused joint and existing qualification tests: 117 passed. Ruff check, Ruff format check, and strict mypy passed. All 29 JSON and 156 DAT files matched the existing M9A.2 snapshot. `git diff --check` passed. No full regression or Docker build was run.

Changed files: `backend/app/conversion/joint_reconstruction.py`, `backend/tests/test_joint_reconstruction.py`, `backend/scripts/run_joint_reconstruction_smoke.py`, this report, and the pre-existing whitespace correction to `docs/testing/expanded-lego-catalogue-milestone-11a3.md`. No files were staged.

Windows CMD reproduction from repository root:

```cmd
cd backend
.venv\Scripts\python.exe -m pytest -q tests/test_joint_reconstruction.py tests/test_specialised_qualification.py tests/test_mixed_stock_qualification.py
.venv\Scripts\python.exe -m scripts.run_joint_reconstruction_smoke
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m ruff format --check .
.venv\Scripts\python.exe -m mypy app
cd ..
git diff --check
```

## M11B.1A completion work

The original four records remain unchanged. An additional diagnostic forced at least one 54200 in the frozen incline J1 universe. All 32 generated slopes passed unary permissions, had a potential incoming reviewed support edge, and were potentially reachable from the foundation when following eligible support edges. The eligible slopes covered between 0 and 80 target microcells individually; these are overlaps with the target, not marginal union gains. The forced solve was **OPTIMAL**, independently audited and connected, with primary error 40 and two selected non-foundation pieces, compared with the original unrestricted optimum of 32 and two. It selected the foundation 3023 at (0,0,0), a 3023 at (0,0,1), and a 54200 at (1,0,2), all at zero degrees. Thus the frozen objective strictly prefers the conventional result over every slope-containing feasible result; the result is not explained by unary exclusion or absent potential support. This is a diagnostic intervention, not a fidelity treatment.

A separate correctness witness used a fixed 3024 at z=0, selectable 3024 at z=1, and selectable 54200 at z=2. Fixing only the slope on was INFEASIBLE. Requiring a slope yielded the support and slope together, OPTIMAL with zero witness error and a passed independent audit. The witness target is deliberately assembled from these pieces and is not a fidelity benchmark. A four-candidate case compared all 16 fixed selections against independently rebuilt and audited assemblies, including overlap and floating placements; valid sets and their sampled objectives agreed. Two additional two-candidate cases compared all four subsets under protection and a part cap. This is not an exhaustive proof for every candidate universe; a dedicated unmatched-stud counterexample and further disconnected-chain cases remain outstanding.

### Fixed-view fidelity

The original runner preserved the analytic target: a two-stud roof `z=1.5+x` for incline and `z=3` for flat. The evaluation constructs that roof and its solid lower layer, with the same 16 x 8 x 19.2 mm framing, five orthographic views and 160-pixel cameras per arm. It loads the original saved poses rather than resolving the optimisations. Nominal triangles, authored asset triangles, camera, rasterizer and capped depth loss come from existing utilities. Red/cyan overlay PNGs and all per-view measurements are in the ignored completion directory. They are silhouette overlays; white indicates common pixels. Results below are mean capped union-ray loss in mm; the five columns are front, side, rear, top, opposite-side. Authored missing/excess pixel counts and per-view silhouette IoU are in `fidelity.json`.

| Fixture / arm | Nominal depth loss by view | Authored depth loss by view | Authored silhouette IoU by view |
| --- | --- | --- | --- |
| Incline J0 and J1 | 1.535, 2.215, 1.535, 0.800, 3.077 | 2.610, 1.049, 2.610, 1.130, 2.218 | 0.839, 0.946, 0.839, 1.000, 0.946 |
| Flat J0 and J1 | 0, 0, 0, 0, 0 | 1.398, 1.426, 1.398, 0.441, 1.426 | 0.913, 0.911, 0.913, 1.000, 0.911 |
| Incline forced 54200 | 1.515, 1.946, 1.515, 0.799, 2.775 | 2.139, 1.968, 2.139, 0.962, 2.929 | 0.868, 0.878, 0.868, 1.000, 0.878 |

The original J0 and J1 inventories and poses were identical, so their metrics are identical. The forced result has worse occupancy error but improves front/rear authored depth loss while worsening both side views. This is a view-specific diagnostic, not a claim of whole-model improvement. Authored studs and shape detail help explain why a flat body-union error of zero does not imply zero authored depth loss. The source is reconstructed from the saved analytic definition; its layered triangle mesh includes coincident internal boundary faces, and no separate original source mesh or frozen original cameras existed.

### Bounds and verification

The solver now returns `INCOMPLETE` with a reason for `WorkLimit`, including candidate/pair, sample membership, support-edge, cooperative preparation, and model-size limits. The pair limit includes foundation-to-candidate pairs; solver deterministic time is capped at 60 as well as wall time. Tests deliberately trigger candidate and occupancy limits. Existing assembly work budgets still bound audit operations. Limits are conservative checks, not a hard memory cap: geometry can allocate before a cooperative deadline, model-size checks occur after construction, fixture enumeration and fidelity evaluation do not yet have independent work budgets, and peak memory is not recorded. Consequently the full requested resource-bounding requirement remains incomplete. Fixed-selection controls are restricted to this offline experiment and do not change unconstrained fixture rules; the original runs have not been replaced.

Fresh verification: the combined joint and relevant mechanical suites passed 121 tests. Ruff, format check and strict mypy passed; all 29 JSON and 156 DAT hashes matched the existing snapshot. Full regression and Docker were not run. Further focused cases and robust pre-allocation/evaluation limits are needed before considering this prototype complete.

Additional changed files: `backend/scripts/run_joint_reconstruction_completion.py` and `backend/scripts/evaluate_joint_reconstruction_completion.py`, plus the existing joint module, tests and this report. The earlier M11A.3 whitespace correction and unrelated untracked file remain preserved. No files were staged. From repository root, run the commands in the earlier section, then:

```cmd
cd backend
.venv\Scripts\python.exe -m scripts.run_joint_reconstruction_completion
.venv\Scripts\python.exe -m scripts.evaluate_joint_reconstruction_completion
cd ..
```

