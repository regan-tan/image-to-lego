# Milestone 6A.P2: baseline qualification


## Final executive summary

The original absolute-protection configuration was blocked: existing baseline stud
boxes intersect historical cavity cells. M6A.P2 uses a separately opt-in compact
historical-cavity policy with exact inherited owner/stud/cell exceptions, and both
Duck and Mansion qualified independently. Ordinary explicit protection remains
absolute. The original pilot passed a descriptive colour-policy string instead of
canonical black, causing manufactured-colour failures. Corrected sequential matched
replays retained validation and exhausted all regions with no accepted edits: 1,975
Duck and 1,330 Mansion placements remained unchanged, as did all measured fidelity
values. All four corrected final assemblies passed independent audits.

The corrected search encountered 106 Duck and 224 Mansion material-permission
trial failures. These do not identify the underlying geometric cause; later
mechanical and scoring gates were not evaluated for those failed trials. Camera
manifest pins were added after the original searches. Highlighted inspection panels
show regions, not exact candidate footprints. Peak working set is a process-lifetime
high-water mark, and local evaluation frames overlap. Physical stability and human
assembly feasibility remain unverified; two models do not establish general
reconstruction performance. Earlier sections below preserve the original diagnostic
history and are superseded where this summary or later continuation says so.

## Task A and Task B update

The opt-in `HistoricalProtection` adapter is implemented. On the local frozen
inputs, both baselines passed `Assembly.build`, a fresh geometry rebuild and
complete audit, and historical foundation validation under the **scoped
historical-cavity compatibility policy**. This is not a pass under the earlier
blocked absolute cavity-protection configuration. No A0/A1 reconstruction or
fidelity experiment has been run.

| Metric | Duck | Mansion |
| --- | ---: | ---: |
| Original placements | 1,975 | 1,330 |
| Frozen source, pose, mask and protocol hashes | verified | verified |
| Ordered canonical poses and colours | matched | matched |
| Cavity cells / represented microcells | 20,422 / 1,307,008 | 1,739 / 111,296 |
| Exception owners / studs | 255 / 361 | 27 / 67 |
| Positive / conservative boundary memberships | 11,552 / 1,904 | 2,144 / 336 |
| Total memberships / foundation memberships | 13,456 / 0 | 2,480 / 0 |
| Unapproved cavity body or stud occupation | 0 / 0 | 0 / 0 |
| Collision, clearance, unsupported or unevaluated gate | passed | passed |
| Connected components | 1 | 1 |
| Historical foundation and original internal edges | passed | passed |
| Build / independent audit | passed / passed | passed / passed |
| Validation work per build / audit | 1,497,452 / 1,497,452 | 1,191,961 / 1,191,961 |
| Baseline validation time, excluding frame preparation | 19.734 s | 15.156 s |
| Source scale/frame, camera/depth freeze | verified, 20 frames | verified, 20 frames |

The checked-in runner `backend/scripts/run_catalogue_milestone_6ap2_baseline.py`
checks diagnostic owner ordinals against the ordered physical placements, exact
stud coordinates, cavity and validator membership, duplicate records, and the
integer positive/boundary classification. The complete validation then requires
the observed membership set to equal the registry. The input and output files
remain local and ignored; no private model assets are published. Counts of zero
for violations reflect successful fail-closed gates, not a separate exhaustive
violation inventory. Stability and human assembly feasibility were not evaluated.

The successful machine-readable results are in local
`artifacts/catalog-expansion/milestone-6ap2/baseline-run-02/results.json`.
Each model's `*-frames/manifest.json` records the original seeds and physical
seed translation, camera basis/center/scale, bounds, source-depth hashes and
shared settings; `source-frames.npz` holds depth, face and barycentric arrays.
Five local silhouette alignment overlays compare the original source GLB with
the nominal assembly geometry; cyan indicates common silhouette, red source
only and blue assembly only. These are alignment inspection outputs, not authored
fidelity measurements. The subject and source are shifted by two plates into
the physical foundation frame. The frozen three region seeds were not changed.

Task B focused tests use `backend/.venv/Scripts/python.exe -m pytest -q
tests/test_catalogue_6ap2_baseline.py tests/test_historical_cavity_protection.py`.
The final run passed **18 tests**; Ruff and formatting checks passed for the new
runner and test file. The full backend suite was not run in this task.
Reproduce the audits and frames from `backend/` with a fresh output directory:

```powershell
.\.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6ap2_baseline --output ../artifacts/catalog-expansion/milestone-6ap2/baseline-run-NEW
```

Task C still needs to consume the frozen frame manifest and arrays and execute
the matched A0/A1 search and authored-fidelity measurements. No Task C result is
claimed here. The earlier diagnostic is retained below as historical evidence;
its statements about incomplete implementation describe that earlier point.

## Earlier incomplete diagnostic

Neither Duck nor Mansion has completed baseline qualification, and neither A0
nor A1 has run. No fidelity result or candidate funnel is available. The
approved historical-cavity compatibility policy has **not** been implemented;
the existing absolute protected-volume behavior is unchanged. This report
records partial diagnostic work, not a completed milestone or a finding that
the approved policy is impossible.

## Fine-grid diagnostic

The local, ignored `artifacts/catalog-expansion/milestone-6ap2/fine_audit.py`
checks the frozen source, pose and mask hashes before inspecting all subject
and foundation owners in their lifted physical poses. It uses the original
quarter-cell mapping `(x//4, y//4, z//4 - 2)` into the archived `(x,y,z)`
cavity mask. It checks the existing reserved body coverage and each reviewed
conservative stud box. For the latter it compares existing floor/ceil
membership with rational interval comparisons using the decimal strings of the
computed box coordinates and exact microcell dimensions `(2, 2, 0.8)` mm.
The full records, including owner, physical pose, colour, stud index,
connector coordinate, cell, classification and interval overlaps, are in the
local ignored `fine-intersections.json` beside the script. The audit does not
construct or approve exception records.

| Model | Original parts | Body coverage hits | Validator-member stud/cell records | Owners / studs | Foundation stud members |
| --- | ---: | ---: | ---: | ---: | ---: |
| Duck | 1,975 | 0 | 13,456 | 255 / 361 | 0 |
| Mansion | 1,330 | 0 | 2,480 | 27 / 67 | 0 |

All listed validator-member records have positive overlap under this decimal
interval calculation; none are boundary-only under that calculation. It also
found 2,192 Duck stud/cell records outside the validator's membership range
whose decimalized coordinates produce positive overlap of only 2e-15 to
2e-14 mm, and 1,680 Duck and 736 Mansion boundary contacts outside that range.
These minute apparent overlaps require an independent investigation of the
authored coordinate arithmetic and intended exact boundaries before they can be
classified as numerical artifacts. Decimalizing computed floating-point
coordinates is not an exact oracle for the underlying authored geometry. The
validator's membership semantics were not changed, and these observations do
not authorize adding or removing exceptions. The diagnostic is not a complete
independent fine-resolution verification, and a fresh source/assembly overlay
has not been produced.

## Remaining work and verification

### Follow-up: exact rectangular-stock boundary check

The local ignored `artifacts/catalog-expansion/milestone-6ap2/exact_audit.py`
independently enumerates rectangular top studs from the frozen stock anchors,
catalogue dimensions and quarter-turn formulas. It uses integer tenths of a
millimetre: pitch 80, plate height 32, microcells `(20,20,8)`, stud-box
half-width 24 and height 16. These dimensions match the reviewed implementation;
the rectangular connector rule places studs at half-integer horizontal
coordinates and the top plate plane. The script rejects non-rectangular stock,
applies the two-plate subject lift, enumerates exact positive-volume
intersections, and compares them with the prior fine-grid validator records.

| Model | Exact positive-volume records | Validator-member records | Exact positive records outside validator | Validator-only exact boundary contacts |
| --- | ---: | ---: | ---: | ---: |
| Duck | 11,552 | 13,456 | 0 | 1,904 |
| Mansion | 2,144 | 2,480 | 0 | 336 |

Every validator-only record is an exact boundary contact. None of the 2,192
additional apparent Duck overlaps from decimalized floating-point coordinates
is a positive-volume intersection under the integer reference. The existing
validator membership rule is conservative at these boundaries; this check
does not authorize changing its arithmetic or adding exceptions for those 2,192
outside records. Run the reference from `backend/` with `$env:PYTHONPATH='.'`
and `.\.venv\Scripts\python.exe ..\artifacts\catalog-expansion\milestone-6ap2\exact_audit.py`.
The comparison uses the earlier fine-intersections output; it is not a complete
baseline mechanical audit or an implementation of the compatibility policy.

The next executable step is to implement the opt-in compact mask and an
owner/pose/stud/membership-specific exception registry in the experimental
validator, retaining the original explicit protected set as absolute. The
registry must account for conservative boundary members as well as independently
verified positive intersections, retire entries on accepted removal, and be
checked by both incremental and rebuilt validation. Targeted tests and complete
baseline audits are still required before the matched pilot can run.

The compact bounded mask, immutable owner/stud exception registry, transaction
retirement and rollback behavior, work accounting, independent complete audit,
and required correctness tests remain to be implemented. Neither baseline has
been validated under the approved policy. The original absolute-policy blocked
results remain intact. Cameras and source-depth hashes have not been frozen for
this pilot; no reconstruction or fidelity scoring has been performed.

The diagnostic script ran successfully for both models without contacting
external services. No application code was changed, and no targeted tests,
regression suite, parity checks, Ruff, mypy, Docker build or full backend suite
were run in this partial investigation. The pre-existing untracked 6A.P1 report
and unrelated untracked file were left untouched. The missing independent
boundary analysis and the unimplemented compatibility contract must be
resolved before any baseline or pilot result can be claimed.

## Task C: frozen Duck and Mansion pilot (local execution)

The two frozen baselines were submitted independently to the matched A0/A1
runner. Both A1 searches exhausted their regions with no accepted transactions;
A0 and A1 final ordered placements and all measured metrics are identical for
each model. The runs shared the machine, so the timings below include contention.
The scoped historical-cavity compatibility policy was used; these results do
not pass or replace the original absolute-protection configuration. No physical
stability or complete human assembly feasibility is claimed.

| Model | Arm | Generated | Eligible | Scored | Accepted | Final parts | Local authored error (mm) | Whole authored error (mm) | Search (s) | Final audit (s) | Stop reason |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Duck | A0 | 0 | n/a | 0 | 0 | 1975 | 3.95552 | 4.50100 | 0.000 | 21.797 | admission disabled |
| Duck | A1 | 132 | unavailable | 0 | 0 | 1975 | 3.95552 | 4.50100 | 14.437 | 11.282 | regions exhausted |
| Mansion | A0 | 0 | n/a | 0 | 0 | 1330 | 5.83421 | 4.87869 | 0.000 | 18.375 | admission disabled |
| Mansion | A1 | 132 | unavailable | 0 | 0 | 1330 | 5.83421 | 4.87869 | 13.500 | 9.828 | regions exhausted |

A0's final-audit time includes its assembly build because disabled admission
returns without building a state. The renewed complete baseline qualification
took 23.843 s for Duck and 18.953 s for Mansion. Both arms passed complete
independent final audits. A1 also rebuilt the baseline during search; its
baseline validation and initial rays took 13.406 s and 11.328 s, respectively.
No acceptance audit was performed because there was no selected transaction.

For each model and each of the three fixed regions, the candidate records
contain 4 of 54200, 16 of 3039 and 24 of 3298. Duck recorded 26 bounds and
106 manufactured-colour final failures, with 106 replacement trials. Mansion
recorded 12 bounds and 120 manufactured-colour final failures, with 224 trials.
No candidate reached scoring. The engine records the last support-plan failure,
not an exhaustive first-failure funnel or intermediate gate counts; consequently
mechanical eligibility, deduplication and per-gate counts are unavailable, not
zero. Some later gates were unevaluated. There were no accepted transactions,
retired exceptions, or surviving specialised parts. The main observed bottleneck
was the manufactured-colour gate on attempted replacement plans; this experiment
did not alter the frozen black candidate policy to investigate alternatives.

A1 work counters: Duck 1,504,290 validation operations, 1,030,096 protection
queries and 5,891,636 raster work; Mansion 1,207,283 validation operations,
930,624 protection queries and 5,643,796 raster work. Peak process working set
was not captured. Evaluation took 18–21 s per arm. The aggregate local views
overlap and are not independent sample regions. Metrics use union-visible rays,
include a silhouette penalty, and measure geometry rather than colour appearance.
The local 160-pixel and whole-model 400-pixel diagnostics are separate:

| Model | Geometry | Local loss numerator / rays | Local mean mm | Local missing / excess | Whole loss numerator / rays | Whole mean mm | Whole missing / excess |
| --- | --- | --- | ---: | --- | --- | ---: | --- |
| Duck | nominal | 1,250,248.570 / 318,263 | 3.92835 | 6,066 / 2,783 | 1,329,078.294 / 301,546 | 4.40755 | 8,768 / 5,282 |
| Duck | authored | 1,259,164.784 / 318,331 | 3.95552 | 5,994 / 2,851 | 1,362,523.812 / 302,716 | 4.50100 | 8,172 / 6,452 |
| Mansion | nominal | 1,544,037.979 / 265,088 | 5.82462 | 23,297 / 4,994 | 1,783,843.286 / 368,474 | 4.84116 | 13,207 / 21,093 |
| Mansion | authored | 1,549,099.377 / 265,520 | 5.83421 | 22,869 / 5,426 | 1,804,013.012 / 369,774 | 4.87869 | 12,035 / 22,393 |

These values apply to both arms: absolute and relative change is zero. Per-view
losses and silhouette IoU, complete part inventories, candidate records and
work counters are in the local ignored `pilot-duck-01/duck/` and
`pilot-mansion-01/mansion/` directories under this milestone. Each has
`A0.json`, `A1.json`, and 20 `inspection-*.png` panels with source depth,
unchanged authored A0/A1 geometry and depth/silhouette error, using frozen
cameras. They include front, side, top and the three rejection regions; no
isometric camera was frozen. The panels are depth visualizations, not shaded
original-colour mesh renders. No replacement close-up exists because none was
accepted. The local ignored `render-pilot-01.py` generates these panels.

The runner verifies the baseline's source, poses, masks and protocol through the
qualification routine; verifies the frozen depth archive and per-frame hashes;
checks frozen settings, seeds and registry membership; and performs final audits.
The manifest's camera hashes are self-consistency checks rather than a separately
pinned manifest hash. The exact exception membership is rebuilt from the verified
diagnostic and checked by the audit. No distinct peak memory, exhaustive
stage-by-stage gate telemetry, highlighted candidate proposal overlays, isometric
or colour renderings were produced. The runner's focused tests cover hash rejection, missing authentic geometry, A0
preservation, shared settings, candidate serialization and model failure
isolation. Additional runner-specific registry tests remain outstanding; the
existing historical-protection tests cover registry behavior.
Thus the experiment results are real, but the full Task C deliverable is not yet
complete.

Reproduction from `backend/`, using fresh output names (these two original runs
were concurrent):

```powershell
.\.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6ap2_pilot --model duck --output ../artifacts/catalog-expansion/milestone-6ap2/pilot-duck-NEW
.\.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6ap2_pilot --model mansion --output ../artifacts/catalog-expansion/milestone-6ap2/pilot-mansion-NEW
```

Targeted existing baseline, historical protection and iterative reconstruction
tests: 74 passed. New focused runner tests: 5 passed. Ruff check and format
passed on the runner and new test. The full backend suite was not run.

## Task C continuation: colour diagnosis and corrected sequential replay

This continuation supersedes the earlier statement that manufactured colour is
the limiting gate for the intended black policy. The original runs and their
records remain intact. The `candidateColour` freeze field contains the prose
`black; retained original colours unchanged`. The original runner passed that
entire **string** to candidate generation. `candidates_near` put it into each
primary placement's `color`; `repack` used it for new rectangular stock and the
support-plan loop assigned it to support stock. Retained owner colours were not
changed. `experimental_assembly.permissions` looks up `placement.color` in
`REFINEMENT_COLORS_BY_KEY`, and the descriptive string resolves to `None`;
the `colour is None` branch raised `manufactured colour` before the other
colour checks or the material gate. `color_id` was `None`. This was an
incorrectly encoded runner setting, not evidence that black is unavailable.

For example, the diagnostic replay recorded the primary 54200 at physical
position `(30, 28, 16)`, rotation 0, for Duck, and the primary 54200 at
`(1, 15, 12)`, rotation 0, for Mansion. Both held the descriptive string, had
no resolved colour ID, and failed at that lookup. All 106 Duck and all 224
Mansion failed trials in the diagnostic-only replays failed on a primary
specialised placement, before a retiling or support placement was checked.
The per-trial placement records and complete verified colour subsets are in
local `colour-diagnosis-01.json` and `diagnostic-*/<model>/A1.json`. Black
resolves to `ldraw:0` and is verified for 54200, 3039 and 3298, as in the
successful synthetic black controls. The runner now requires the exact frozen
policy description and explicitly passes canonical key `black`. The existing
validator still checks every added placement; no catalogue pairs or baseline
colours were changed.

The diagnostic-only replays preserved every original candidate outcome and
trial count after the extra trial records were removed from comparison. Duck
had 106 and Mansion 224 trials. The diagnostics now retain each attempted
support-plan failure and the exact placement for a colour failure. A successful
proposal is counted as mechanically eligible only after the complete incremental
proposal checks pass; unevaluated gates are not reported as passes. The
additional fields do not change candidate order, gates, thresholds or scoring.

| Model / run | Generated | Candidate colour failures | Other candidate failures | Eligible trials | Scored | Accepted | Final parts | Local authored mm | Whole authored mm | Final audit |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Duck original A1 | 132 | 106 | 26 bounds | unavailable | 0 | 0 | 1,975 | 3.95552 | 4.50100 | passed |
| Mansion original A1 | 132 | 120 | 12 bounds | unavailable | 0 | 0 | 1,330 | 5.83421 | 4.87869 | passed |
| Duck corrected A1 | 132 | 0 | 26 bounds, 106 material | 0 | 0 | 0 | 1,975 | 3.95552 | 4.50100 | passed |
| Mansion corrected A1 | 132 | 0 | 12 bounds, 120 material | 0 | 0 | 0 | 1,330 | 5.83421 | 4.87869 | passed |

These are candidate-level last failures; the corrected replay recorded 106
Duck and 224 Mansion **trial-level** material-permission failures. Thus the
next observed limiting gate is material permission, not manufactured colour.
Each region generated 4 candidates for 54200, 16 for 3039 and 24 for 3298.
No candidate passed incremental mechanical validation; no transaction was
selected or independently accepted, and no exceptions were retired. Corrected
A0 and A1 ordered placements, inventories, and metrics match exactly, and also
match the original runs. There is no absolute or relative fidelity change.
The nominal and authored local/whole values, ray denominators and silhouette
counts in the preceding Task C table therefore also apply to the corrected
replay. The local frame aggregate overlaps. Per-view metrics and inventories
are retained in the replay JSON, not inferred from the unchanged pose count.

The corrected runs were sequential and used the original frozen frames,
regions, masks, permissions, black policy, scoring and default budgets. Duck
baseline qualification took 18.047 s, search 10.516 s and final A1 audit 8.313 s;
Mansion took 14.875 s, 9.671 s and 6.875 s respectively. A0 final audit times
were 16.297 and 13.797 s including assembly build. Evaluation took 14.75–15.41 s
per arm. A1 process peak working sets were 673,718,272 and 623,460,352 bytes,
respectively; these are process lifetime high-water marks, including prior A0
work. Duck A1 recorded 1,504,290 validation work, 1,030,096 protection queries
and 5,891,636 raster work; Mansion recorded 1,207,283, 930,624 and 5,643,796.
The deadline is cooperative; neither search stopped on a limit. Neither run
implies physical stability or complete human assembly feasibility.

The camera manifest SHA-256 values are now separately pinned in the runner:
Duck `8372b0ccbedf5af2fa9ac08ac7826bcf65615c8f6943089b8d8017ef012b1414`,
Mansion `3ab960fefca21699313cc3d02ed13381cda735bcada4586474178892807a94f8`.
These pins were created after the original searches and cannot retroactively
prove a separately pinned pre-search manifest for those runs. They protect
future replays against subsequent manifest changes. The frozen depth archive
and per-camera/depth hashes are still checked as before.

The ignored local directories `replay-duck-01/duck/` and
`replay-mansion-01/mansion/` contain fresh A0/A1 results, actual neutral and
part-colour authored shaded comparisons for front, side, top and a new
inspection-only isometric camera, and red-bordered views of the three fixed
rejection regions. The source is rendered in neutral grey; part-colour panels
use the retained LEGO colour swatches, not source textures. The original
`pilot-*/<model>/inspection-*.png` files provide matched source/assembly depth
and silhouette error maps and remain applicable because the assemblies are
identical. The isometric camera is solely for inspection and did not enter
search or evaluation. The highlighted panels identify the inspected region,
not individual rejected candidate footprints. No accepted replacement exists
to show in close-up. The private local renderer is `render-replay-01.py`.

The runner-specific tests now cover incorrect, missing and surplus exception
records, frozen manifest mismatch, the descriptive-string regression, exact A0
preservation, shared settings, serialization, failure isolation and missing
authored geometry. See the final verification results below. No new algorithmic
improvement, full regression suite, cloud call, publication or deployment was
performed in this continuation.

Continuation verification: the focused runner, baseline, historical-cavity and
iterative reconstruction selection passed **83 tests** (including the synthetic
black controls for all three specialised identities). Ruff and formatting checks
passed on all four changed Python files; strict `mypy app` passed for 168 source
files. The full backend regression remains reserved for Task D. Earlier
statements in this report about outstanding runner-specific tests and inspection
views describe the original pilot, before this continuation.


## Next investigation: material-aware diagnostics

A separate investigation should instrument `experimental_assembly.permissions`,
which checks `Geometry.coverage` against the coarse `allowed` array using quarter-cell
coordinates divided by four. `geometry` uses positive-volume specialised occupancy
from `specialised_qualification.world_occupancy`, but reserves complete envelopes
for historical stock; some curved stock adds permission cells. The separately
computed `positive_volume` is not interchangeable with this permission coverage.
Candidate anchors come from `specialised_reconstruction.candidates_near`;
`iterative_reconstruction.repack` creates rectangular retiling, and
`specialised_reconstruction.support_plans` supplies support placements.

For each of the 330 failed trials, collect the first rejected placement and its
role (primary, retiling or support), owner/candidate identity and anchor, rotation,
physical and coarse coordinates, failed microcells and their corresponding allowed,
cavity and foundation cells, together with actual positive-volume and reserved
coverage membership. Record relevant coordinate transforms, source owner envelopes,
and neighbouring occupancy. Compare these facts with frozen masks and local visual
cross-sections. Distinguish historical coarse permission cells from fine specialised
geometry, protected historical cavities from ordinary disallowed cells, and
candidate positioning or coordinate conversion errors from genuinely forbidden
material. Preserve validation and failure order while gathering evidence; do not
assume a mask defect or relax permission. Later mechanical and scoring outcomes
remain unknown until a candidate actually reaches those gates.


## Task D verification and reproduction

The review covers the two experimental modules, two pilot scripts, three new test
modules and the two pilot reports listed below, together with this plan update.
Historical protection is opt-in, explicit protection stays absolute, inherited
memberships are bound to the original owner and placement, retirement is part of
the proposed snapshot, and both validation paths check the policy. Protection
queries are charged and bounded. The runner passes canonical `black` while
manufactured-colour validation remains enabled. Instrumentation records trial
failures without changing candidate order, selection, thresholds or scoring;
production routing and historical consumers are unchanged.

Fresh baseline qualification passed for both models, including source, pose, mask and protocol pins. The preserved camera manifests and every archived source-depth frame hash also passed the pilot input checks. Fresh V4 and scoped V8.4 captures matched all 8 and 12 documented reference JSON artifacts byte for byte.

Fresh M5A and M6A.1 results match the preserved M6A.2 replays excluding runtime.
The M6A.2b P1 500 control finished with 500 to 498 parts and two accepted
transactions, matching the preserved input hash, counts, inventory and final audit.
All 24 geometry asset and 126 DAT SHA-256 pins match. Focused catalogue,
protection, baseline, pilot and iterative tests: **110 passed**. Backend Ruff,
Ruff format (340 files), strict mypy (168 source files), Docker build and
`git diff --check` passed. The full backend suite passed **1,324 tests**, with
**45 skipped** in 1,723.88 seconds: one requires Linux procfs and 44 require
`TEST_DATABASE_URL` for the disposable PostgreSQL integration database. The full
suite ran on the host after the sandboxed run stalled at loopback-dependent tests;
Docker likewise needed host access to its buildx lock.

The earlier and corrected evidence is retained under the ignored local
`artifacts/catalog-expansion/milestone-6ap2/` directories: `baseline-run-01`,
`baseline-run-02`, `pilot-duck-01`, `pilot-mansion-01`, `diagnostic-duck-01`,
`diagnostic-mansion-01`, `replay-duck-01`, `replay-mansion-01`, and
`colour-diagnosis-01.json`. New control outputs use `final-m5a`, `final-m6a1`
and `final-m6a2b-p1-500.json`, and the fresh baseline uses `final-baseline`; parity captures use `final-parity-v4` and
`final-parity-v84`. These local artifacts are not proposed for staging.

From `backend/`, with fresh output names, controls and parity can be reproduced:

```powershell
.\.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_5a --output-dir ../artifacts/catalog-expansion/milestone-6ap2/NEW-m5a
.\.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a1 --output-dir ../artifacts/catalog-expansion/milestone-6ap2/NEW-m6a1
.\.venv\Scripts\python.exe scripts/run_catalogue_milestone_6a2b.py --arm P1 --workload 500 --output ../artifacts/catalog-expansion/milestone-6ap2/NEW-p1.json
.\.venv\Scripts\python.exe -m scripts.capture_catalogue_parity --backend-root . --scope v4 --output-dir ../artifacts/catalog-expansion/milestone-6ap2/NEW-v4 --compare-dir ../artifacts/catalog-expansion/milestone-6a1/before-v4
.\.venv\Scripts\python.exe -m scripts.capture_catalogue_parity --backend-root . --scope v84 --output-dir ../artifacts/catalog-expansion/milestone-6ap2/NEW-v84 --compare-dir ../artifacts/catalog-expansion/milestone-6a1/before-v84
.\.venv\Scripts\python.exe -m pytest -q -ra
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
.\.venv\Scripts\mypy.exe app
```

The baseline and matched pilot reproduction commands appear in their historical
sections above. The local build command from the repository root is
`docker build -t image-to-lego-api:local backend`.

Files for the focused M6A.P2 change:

- `backend/app/conversion/experimental_assembly.py`
- `backend/app/conversion/iterative_reconstruction.py`
- `backend/scripts/run_catalogue_milestone_6ap2_baseline.py`
- `backend/scripts/run_catalogue_milestone_6ap2_pilot.py`
- `backend/tests/test_catalogue_6ap2_baseline.py`
- `backend/tests/test_catalogue_6ap2_pilot.py`
- `backend/tests/test_historical_cavity_protection.py`
- `docs/architecture/expanded-lego-catalogue-plan.md`
- `docs/testing/expanded-lego-catalogue-milestone-6ap1.md`
- `docs/testing/expanded-lego-catalogue-milestone-6ap2.md`
