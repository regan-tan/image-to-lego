# Milestone 6A.3 Task A: diagnostic evidence

The completed A3 checkpoint reconciliation and provisional recommendation appear at the end. The earlier sections preserve the state and limitations at the time of each investigation. The final investigation still lacks targeted visibility and support/dependency replays and before/after inspection images.

## Initial partial diagnostic replay

**Incomplete:** this is not the requested completed investigation or a root-cause
classification. Alternative anchors, complete replacement plans, independent
continuous-body verification, cross-sections and prospective audits have not been
performed. No recommendation is justified yet.

The local offline runner `backend/scripts/run_catalogue_milestone_6a3a_partial.py`
wraps the existing permission check during the frozen pilot, records the first
material failure in each trial, and rethrows the original exception. The two
models were replayed sequentially into fresh local directories under
`artifacts/catalog-expansion/milestone-6a3a/`. Each replay matched the frozen A1
candidate records, transaction outcomes, final ordered placements, nominal loss,
and all nominal and authored metrics. Runtime and work counters were excluded.
No frozen evidence was overwritten.

| Model | Original candidates | Material-failure trials | Alternative poses inspected | Material-feasible primary poses | Complete plans evaluated | Mechanically eligible plans |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Duck | 132 | 106 | Not evaluated | Not evaluated | Not evaluated | Not evaluated |
| Mansion | 132 | 224 | Not evaluated | Not evaluated | Not evaluated | Not evaluated |

The first rejected placement was the primary specialised part in all 330
trials. This is a first-failure observation, not an exhaustive analysis of later
placements or gates. The following counts are trials, not distinct candidates:

| Model | Region | 54200 | 3039 | 3298 |
| --- | ---: | ---: | ---: | ---: |
| Duck | 0 | 4 | 16 | 20 |
| Duck | 1 | 4 | 8 | 10 |
| Duck | 2 | 4 | 16 | 24 |
| Mansion | 0 | 4 | 16 | 20 |
| Mansion | 1 | 4 | 52 | 88 |
| Mansion | 2 | 4 | 16 | 20 |

Each recorded failure includes all offending coverage cells, their coarse-array
coordinates and the implementation's positive-volume and historical-cavity
membership flags. All 330 trials included cells marked positive-volume by the
implementation; this is **not independent verification**. Two Duck trials had
at least one offending cell also marked historical cavity; no Mansion trial did.
These overlapping flags are not a full causal classification, and the material
gate runs before the cavity gate. The recorded JSON is private local evidence.

The material gate checks quarter-cell coverage against `allowed[x // 4, y // 4,
z // 4]`. Specialised coverage is generated from reviewed positive-volume
occupancy; the existing implementation assigns that same set to
`positive_volume` for these parts. Historical stock can instead reserve its full
envelope. This observation does not independently validate either occupancy or
coordinate transformation.

Reproduction (fresh output names required), from `backend/`:

```powershell
.\.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a3a_partial --model duck --output ../artifacts/catalog-expansion/milestone-6a3a/partial-duck-NEW
.\.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a3a_partial --model mansion --output ../artifacts/catalog-expansion/milestone-6a3a/partial-mansion-NEW
```

The partial runner does not yet provide all requested context, independently
check occupancy, enumerate alternative poses, or have focused instrumentation
tests. The completed task must add those before treating these results as a
complete classification. No permission, selection, baseline, or production
behavior was changed.

Verification performed: 134 existing pilot, baseline, historical-protection,
iterative and specialised-reconstruction tests passed; Ruff check and format
check passed for the backend, and mypy passed for `app`. The full backend suite
was not run. These existing tests do not replace focused tests for this runner.

## Task A2: independent occupancy and bounded anchor enumeration

This continuation supersedes the earlier statement that occupancy verification and
anchor enumeration were unavailable. The earlier replay evidence is preserved.
No complete replacement plan was constructed or mechanically validated.

### Independent occupancy reference

The runner independently defines the reviewed longitudinal profiles as exact decimal
fractions. For each quarter-stud/quarter-plate XZ cell it tests whether the piecewise
linear profile has strictly positive area inside the cell, extrudes across the reviewed
width, and applies explicit integer formulas for the four quarter turns. Boundary-only
contact is excluded. This is separate from `world_occupancy`; it compares every occupied
cell in each unique recorded rejected pose with the implementation. These are the
reviewed conservative bodies, including 54200's filled rounded corners and hollow
cavities, not a claim about every detail of the manufactured mould.

| Model | Trial failures | Unique rejected poses | Trials with independently positive forbidden volume | Occupancy-set disagreements |
| --- | ---: | ---: | ---: | ---: |
| Duck | 106 | 106 | 106 | 0 |
| Mansion | 224 | 120 | 224 | 0 |

All 330 trials are covered and classified as correct material rejection relative to the
reviewed body and frozen mask. No rejected trial remains unverified and no coordinate or
occupancy defect was observed. For each trial the runner verifies that the complete set
of recorded failed cells matches the frozen allowed array and that its coarse coordinates
are microcell coordinates floor-divided by four. It also rechecks historical-cavity
membership. The qualified physical frame uses 8 mm per stud, 3.2 mm per plate and
microcells of 2 x 2 x 0.8 mm. Subject positions and seeds are lifted by two plates;
allowed-array Z includes those foundation plates, while the historical cavity lookup
subtracts the two-plate lift. Bounds and orientation follow the four reviewed upright
rotations. No conclusion about exact mould cavities or mechanical eligibility follows.

### Frozen diagnostic domain

For each of the three physical seeds per model and each identity, enumerate x and y
anchors from seed minus one through seed plus one, Z anchors from physical seed minus
3 through seed plus 3 plates, and all four quarter turns. The three-plate vertical
radius is the frozen reviewed support-drop scope. This is 9 x 7 x 4 = 252 poses per
identity and region, or 2,268 per model. The domain was chosen before inspection and
was not expanded after seeing results. Duplicate keys are removed within each region;
region memberships are kept separate. Original generation produced 4, 16 and 24 poses
per region for 54200, 3039 and 3298 respectively. Of those, 4, 16 and 16 fall inside
this specific domain; consequently it contains 248, 236 and 236 alternative poses
per region.

Limits per model: 2,268 pose evaluations, at most 10,000 geometry-cache entries,
20,000,000 protection queries, 900 seconds cooperative runtime, and 32,000,000 JSON
bytes. Coverage permission queries are also bounded by the pose limit and each finite
part envelope. No truncation occurred. The runtime limit is checked between poses and
is not a hard preemption of baseline qualification or a single geometry operation.

The table counts all inspected domain poses, including originals within the domain.
Bounds-valid is conditional on inspected; material-valid is conditional on bounds and
canonical manufactured colour; protection-valid is conditional on material-valid.
All bounds-valid poses passed canonical black colour validation. Overlooked means
material-and-protection-valid and absent from that region's original candidate stream.
Overlap counts are broad envelope intersections with baseline stock, not collision tests.
Potential reviewed support was not evaluated.

| Model | Region | Part | Unique poses inspected | Bounds-valid | Material-valid | Material-and-protection-valid | Previously overlooked feasible poses | Feasible overlapping stock |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Duck | 0 | 54200 | 252 | 252 | 136 | 136 | 136 | 136 |
| Duck | 0 | 3039 | 252 | 168 | 40 | 32 | 32 | 32 |
| Duck | 0 | 3298 | 252 | 126 | 20 | 15 | 15 | 15 |
| Duck | 1 | 54200 | 252 | 168 | 116 | 116 | 116 | 92 |
| Duck | 1 | 3039 | 252 | 168 | 56 | 50 | 50 | 50 |
| Duck | 1 | 3298 | 252 | 168 | 25 | 23 | 23 | 23 |
| Duck | 2 | 54200 | 252 | 252 | 132 | 132 | 132 | 120 |
| Duck | 2 | 3039 | 252 | 252 | 60 | 53 | 53 | 53 |
| Duck | 2 | 3298 | 252 | 252 | 24 | 21 | 21 | 21 |
| Mansion | 0 | 54200 | 252 | 252 | 72 | 72 | 72 | 72 |
| Mansion | 0 | 3039 | 252 | 252 | 0 | 0 | 0 | 0 |
| Mansion | 0 | 3298 | 252 | 252 | 0 | 0 | 0 | 0 |
| Mansion | 1 | 54200 | 252 | 252 | 0 | 0 | 0 | 0 |
| Mansion | 1 | 3039 | 252 | 168 | 0 | 0 | 0 | 0 |
| Mansion | 1 | 3298 | 252 | 126 | 0 | 0 | 0 | 0 |
| Mansion | 2 | 54200 | 252 | 252 | 84 | 84 | 84 | 84 |
| Mansion | 2 | 3039 | 252 | 168 | 12 | 12 | 12 | 12 |
| Mansion | 2 | 3298 | 252 | 126 | 4 | 4 | 4 | 4 |

The 578 Duck and 172 Mansion protected primary poses are **not mechanically eligible**
claims. In Duck, 31 additional material-valid primary poses failed historical cavity stud
protection. No material-valid Mansion pose failed protection in this domain. Each saved
pose records its gate outcome, original-stream membership, overlapping owner ordinals,
and explicit unevaluated support and mechanical status.

### Local evidence and reproduction

All evidence is private and ignored by Git. Complete pose records, including feasible
pose identities and all rejected/unevaluated alternatives, are in:
`artifacts/catalog-expansion/milestone-6a3a/a2-duck-03/duck.json` and
`artifacts/catalog-expansion/milestone-6a3a/a2-mansion-02/mansion.json`. Each directory
also contains six PNG XZ cross-sections named `<model>-<part>-rejected.png` and
`<model>-<part>-feasible.png`, for all three identities. These use actual poses and
show permitted cells, cavity cells, reference body microcells, forbidden positive-volume
cells, and surrounding rectangular-stock envelopes at the indicated physical Y slice.
The cross-sections do not show support plans or establish collisions.

Reproduce sequentially from `backend/`, with fresh output names:

```powershell
.\.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a3a_a2 --model duck --output ../artifacts/catalog-expansion/milestone-6a3a/a2-duck-NEW
.\.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a3a_a2 --model mansion --output ../artifacts/catalog-expansion/milestone-6a3a/a2-mansion-NEW
```

The runner reuses the qualified frozen source, stock, masks, protection registry,
camera and frame checks; it does not repeat the completed reconstruction replay.
The executed Duck/Mansion runs used 1,806/1,848 geometry builds and 213,855/27,456
protection queries respectively. Focused occupancy, turn, boundary, enumeration and
primary-permission tests plus existing specialised qualification, geometry and
reconstruction tests passed: 146 tests. Backend Ruff and format checks and `mypy app`
passed. The full backend regression was not run.

The next task can construct and validate complete replacement plans from the saved
primary-feasible poses using the existing retiling and support rules.

## Task A3: preliminary exploratory sample (incomplete)

This is not the requested A3 evaluation. A local exploratory script selected the first
four sorted saved poses per nonempty region/identity, deduplicated globally, and used
up to six existing support plans per pose. This order was fixed before these outcomes,
but is not balanced by rotation, height or overlap and does not cover all saved poses.
It requalified frozen inputs, rechecked selected primary permissions, and ran each
prospective transaction against the unchanged baseline using `Assembly.propose` and,
for incremental successes, `Assembly.audit`. The script and JSON are ignored local
artifacts, not a reviewed diagnostic runner. The per-model cooperative work limits
were 300 seconds, 20 million validation operations and 20 million protection queries;
the normal support-plan limit was unchanged. Both samples completed their schedule.

| Model | Saved region-pose records | Sampled unique poses | Complete trials | Incremental passes | Independent audit passes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Duck | 578 | 36 | 28 | 2 | 2 |
| Mansion | 172 | 16 | 16 | 0 | 0 |

Eight sampled Duck poses had no overlapping owners and therefore no complete trial.
Of the Duck trials, 25 failed support reachability and one failed historical-cavity
stud protection. Twelve Mansion trials failed historical-cavity stud protection and
four failed support reachability. These are first failures, not exhaustive causal
classifications. Both audited Duck plans replace owner 483 with black 3039 at
physical anchor (29, 27, 18), rotation 0 or 90 degrees, plus black rectangular 3004
at (29, 29, 18), rotation 0. These are isolated prospective assemblies, not installed
replacements. The preliminary records are `exploratory-duck.json` and
`exploratory-mansion.json` under the ignored milestone artifact directory.

Remaining A3 work includes a reproducible checked-in runner and focused tests,
verification of all saved primary inputs, a balanced bounded schedule retaining
cross-region associations, complete accounting of unattempted poses and transactions,
nominal and authored fidelity evaluation, representative inspection images, and the
requested verification checks. Do not treat this sample as a complete A3 result or an
operational recommendation.

Both preliminary audited Duck plans were subsequently evaluated against the frozen
cameras and A0 assembly using the existing nominal objective and authored meshes.
Neither passes the existing selection criteria. The 0-degree plan has zero changed
rays and zero nominal gain; authored local and whole mean errors remain 3.955520 and
4.500997 mm. The 90-degree plan has 361 changed rays and mean nominal gain
-11.927127 mm; authored local error changes from 3.955520 to 3.969046 mm and whole
error from 4.500997 to 4.502103 mm. Both have 1,976 prospective parts. Authored local
missing/excess counts remain 5,994/2,851 and whole counts 8,172/6,452 for both plans.
The diagnostic scoring records are in ignored `exploratory-duck-scoring.json`.
These preliminary calculations do not replace the requested bounded ranking and visual
evidence. Existing A2 and historical-cavity focused tests passed (12 tests); no new A3
runner tests, Ruff, formatting, or mypy checks were run for this preliminary sample.

## Task A3: resumable diagnostic recovery (2 December 2026)

The resumable runner and focused tests now exist. This remains an incomplete bounded
diagnostic, not a recommendation or a complete root-cause classification. The active
checkpoints are `a3-duck-02.json` and `a3-mansion-01.json` in the ignored milestone
artifact directory. Their frozen input and runner hashes matched at recovery; both
successfully requalified the baseline and saved primary poses and completed another
16-pose batch. An older Duck `a3-duck-01.json` contains 16 completed poses but has a
different runner hash; `a3-duck-checkpoint.json` has one incomplete pose and also has
a different runner hash. Neither was merged into the active checkpoint or discarded.
The exploratory sample above is separate and is not added to these counts.

| Model | Scheduled unique poses | Completed indices (zero-based) | Completed | Remaining, including unstarted | Complete replacement trials | Incrementally eligible | Independent audits passed / not audited |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| Duck | 578 | 0–63 | 64 | 514 | 61 | 10 | 8 / 2 |
| Mansion | 172 | 0–63 | 64 | 108 | 64 | 4 | 4 / 0 |

All trials shown belong to completed poses; no pose was left incomplete and no work
limit interruption was recorded. Duck had three completed poses with no overlapping
owners and therefore no trial. Of its 61 trials, 33 first failed support reachability
and 18 first failed protected cavity stud volume. Mansion's 60 rejected trials first
failed support reachability (40), protected cavity stud volume (12), or retained
dependency (8). These are first failures, not exhaustive diagnoses. Incremental
eligibility is not independent verification; two eligible Duck trials were not audited
under the per-batch representative audit limit. No audit rejected a plan.

All 14 incrementally eligible trials failed nominal selection: all had insufficient
mean gain; 11 also had regional regression and three had insufficient changed rays.
The overlapping failure reasons are not additive. Duck gains ranged from -12.875795
to 0 mm; Mansion gains ranged from -14.943800 to 0 mm. The runner did not evaluate
authored fidelity for these plans because none passed nominal selection. The earlier
exploratory authored results above remain separate evidence.

Continue from Windows CMD, sequentially from the repository root. Each invocation
attempts up to 16 additional poses, skips completed poses and retries any interrupted
pose from its beginning. Repeat the relevant command until `completed` reaches
`uniquePoses`; `incomplete` only counts started unfinished poses, not unstarted ones.
Stop and inspect an interruption or error rather than assuming a batch made progress.
Do not run two processes against the same checkpoint. The checkpoint identity includes
absolute paths and file hashes: keep the repository at this location and do not edit
the runner or frozen inputs between batches.

```cmd
cd /d C:\Users\Regan\Desktop\image-to-lego-reliability\backend
.\.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a3a_a3 --model duck --checkpoint ..\artifacts\catalog-expansion\milestone-6a3a\a3-duck-02.json --batch-poses 16
.\.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a3a_a3 --model mansion --checkpoint ..\artifacts\catalog-expansion\milestone-6a3a\a3-mansion-01.json --batch-poses 16
```

Focused A2/A3 tests passed (12); backend Ruff check, Ruff format check, and mypy
`app` passed using the existing virtual environment. `uv run` itself could not access
its default cache in this sandbox, so the equivalent installed tools were invoked
directly. The full test suite and Docker build were not run. No production behavior or
geometry, material, mechanical, scoring, or protection rule was changed.

## A3 completed checkpoint reconciliation (2 December 2026)

The complete schedules contain five Duck nominal selection passes, all independently audited and with stored authored measurements. Mansion has no selection pass. This supersedes the earlier partial 64-pose assessment; the exploratory evidence remains separate. The bounded search is not an exhaustive proof about other poses, stock or views.

| Model | Completed poses | Poses producing trials | Complete trials | Incrementally eligible | Independently audited | Audit passes | Nominally scored | Selection-passing | Authored improvement |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Duck | 578 | 542 | 542 | 126 | 100 | 100 | 126 | 5 | 5 / 5 measured |
| Mansion | 172 | 172 | 172 | 16 | 16 | 16 | 16 | 0 | 0 / 0 measured |

Both schedules exactly match the schedule reconstructed from their frozen A2 inputs, contain unique poses and all expected integer indices, with no incomplete pose or trial. All configuration file hashes still match, including runner and frozen inputs. Checkpoint interruptions arrays are empty; the reported Windows save failure is not recorded there. The complete and unique indices reconcile after resumption, so no missing, duplicate or incomplete entry is evident. This does not independently prove every historical write or re-execute every transaction. The runner constructs prospective assemblies from the same baseline and does not install replacements; matching input hashes and its code support baseline immutability, but there is no pre/post baseline digest in each saved record. No independent replay was performed.

The per-batch audit cap leaves 26 Duck eligible plans unaudited; all 116 audits attempted passed. An audit is independent of incremental validation, not proof of physical buildability. Every completed pose here has either zero or one trial; no schedule entry is silently counted as a trial. First failures do not establish what later gates would have returned.

| Model | No overlapping owners (poses) | Owner restrictions / retiling failures (poses) | Support unreachable (trials) | Cavity stud (trials) | Retained dependency (trials) | Other rejected trial first failures |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Duck | 36 | 0 | 334 | 69 | 13 | 0 |
| Mansion | 0 | 0 | 112 | 28 | 16 | 0 |

No secondary material, collision or clearance failure was recorded as a first failure; earlier gates can prevent their evaluation. All 97 cavity-stud rejections identify the first forbidden placement as retiling stock, not the primary or support placement. The checkpoint stores the exact placement and cavity cells. Support reachability means at least one prospective placement was not connected through lower grounded contacts; saved records do not identify the first ungrounded owner, so a more specific root cause cannot be asserted. Retained-dependency rejection means an existing edge touching a removed owner was not replaced by a corresponding added-to-retained contact in the same direction. The saved records do not identify the missing edge; the failure is not evidence of a specific placement without replay.

### Breakdown by schedule strata

P = poses, T = completed trials, E = incremental passes, U = support unreachable, C = cavity stud, D = retained dependency, N = no overlapping owner. Region memberships are counted for each associated region; other breakdowns use each unique pose once. Height is the physical anchor Z in plates.

**Duck**

| regions | P | T | E | U | C | D | N |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 183 | 183 | 43 | 114 | 22 | 4 | 0 |
| 1 | 189 | 165 | 24 | 94 | 44 | 3 | 24 |
| 2 | 206 | 194 | 59 | 126 | 3 | 6 | 12 |

| partId | P | T | E | U | C | D | N |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3039 | 135 | 135 | 45 | 59 | 28 | 3 | 0 |
| 3298 | 59 | 59 | 13 | 27 | 17 | 2 | 0 |
| 54200 | 384 | 348 | 68 | 248 | 24 | 8 | 36 |

| rotation | P | T | E | U | C | D | N |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 146 | 137 | 36 | 85 | 14 | 2 | 9 |
| 90 | 154 | 145 | 34 | 87 | 22 | 2 | 9 |
| 180 | 137 | 128 | 29 | 80 | 15 | 4 | 9 |
| 270 | 141 | 132 | 27 | 82 | 18 | 5 | 9 |

| height | P | T | E | U | C | D | N |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 14 | 12 | 12 | 0 | 12 | 0 | 0 | 0 |
| 15 | 12 | 12 | 0 | 12 | 0 | 0 | 0 |
| 16 | 35 | 35 | 20 | 9 | 2 | 4 | 0 |
| 17 | 48 | 48 | 4 | 35 | 9 | 0 | 0 |
| 18 | 55 | 55 | 5 | 42 | 8 | 0 | 0 |
| 19 | 79 | 67 | 25 | 26 | 12 | 4 | 12 |
| 20 | 104 | 100 | 20 | 59 | 21 | 0 | 4 |
| 21 | 65 | 61 | 14 | 28 | 17 | 2 | 4 |
| 22 | 72 | 64 | 21 | 43 | 0 | 0 | 8 |
| 23 | 32 | 24 | 8 | 16 | 0 | 0 | 8 |
| 24 | 32 | 32 | 0 | 32 | 0 | 0 | 0 |
| 25 | 32 | 32 | 9 | 20 | 0 | 3 | 0 |

**Mansion**

| regions | P | T | E | U | C | D | N |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 72 | 72 | 0 | 60 | 0 | 12 | 0 |
| 2 | 100 | 100 | 16 | 52 | 28 | 4 | 0 |

| partId | P | T | E | U | C | D | N |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3039 | 12 | 12 | 0 | 4 | 8 | 0 | 0 |
| 3298 | 4 | 4 | 0 | 0 | 4 | 0 | 0 |
| 54200 | 156 | 156 | 16 | 108 | 16 | 16 | 0 |

| rotation | P | T | E | U | C | D | N |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 42 | 42 | 4 | 28 | 6 | 4 | 0 |
| 90 | 44 | 44 | 4 | 28 | 8 | 4 | 0 |
| 180 | 42 | 42 | 4 | 28 | 6 | 4 | 0 |
| 270 | 44 | 44 | 4 | 28 | 8 | 4 | 0 |

| height | P | T | E | U | C | D | N |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 8 | 8 | 0 | 8 | 0 | 0 | 0 |
| 11 | 8 | 8 | 0 | 8 | 0 | 0 | 0 |
| 12 | 8 | 8 | 0 | 0 | 0 | 8 | 0 |
| 13 | 12 | 12 | 0 | 12 | 0 | 0 | 0 |
| 14 | 12 | 12 | 0 | 12 | 0 | 0 | 0 |
| 15 | 12 | 12 | 0 | 8 | 0 | 4 | 0 |
| 16 | 12 | 12 | 0 | 12 | 0 | 0 | 0 |
| 33 | 8 | 8 | 0 | 8 | 0 | 0 | 0 |
| 34 | 8 | 8 | 0 | 8 | 0 | 0 | 0 |
| 35 | 8 | 8 | 4 | 0 | 0 | 4 | 0 |
| 36 | 12 | 12 | 0 | 12 | 0 | 0 | 0 |
| 37 | 12 | 12 | 0 | 12 | 0 | 0 | 0 |
| 38 | 12 | 12 | 12 | 0 | 0 | 0 | 0 |
| 39 | 40 | 40 | 0 | 12 | 28 | 0 | 0 |

### Nominal scoring and authored evidence

| Model | Changed rays min / median / max | Gain mm min / median / max | Negative / zero / positive gains | Insufficient rays | Insufficient gain | Regional regression |
| --- | --- | --- | --- | ---: | ---: | ---: |
| Duck | 0 / 171 / 2898 | -15.624463 / -3.928570 / 4.285296 | 82 / 36 / 8 | 36 | 120 | 85 |
| Mansion | 0 / 139 / 299 | -15.363991 / -7.101898 / 0.000000 | 12 / 4 / 0 | 4 | 16 | 12 |

Failure criteria overlap. All eligible plans have nominal scores, including unaudited plans; 36 Duck and four Mansion plans changed no rays. Zero changed rays alone does not establish whether a plan is occluded, outside the frozen views, or raster-equivalent; visibility evidence is not saved, and no targeted visibility replay or before/after images have yet been completed.

| Model | Part | Best nominal gain (mm) | Rays | Schedule index | Independent audit |
| --- | --- | ---: | ---: | ---: | --- |
| Duck | 54200 | 0.000000 | 0 | 176 | passed |
| Duck | 3039 | 4.285296 | 1427 | 272 | passed |
| Duck | 3298 | 0.048639 | 2512 | 109 | passed |
| Mansion | 54200 | 0.000000 | 0 | 57 | passed |
| Mansion | 3039 | No eligible plan | ? | ? | ? |
| Mansion | 3298 | No eligible plan | ? | ? | ? |

The five passing Duck plans are indices 213, 225, 237, 262 and 272, all 3039. Their saved authored evaluation used the frozen frames and authentic authored meshes. Baseline has 1,975 parts; counts below use recorded additions and removed owners. Missing/excess are aggregate silhouette ray counts.

| Index | Local mean mm before ? after | Whole mean mm before ? after | Local missing/excess before ? after | Whole missing/excess before ? after | Prospective parts |
| ---: | --- | --- | --- | --- | ---: |
| 213 | 3.955520 ? 3.952591 | 4.500997 ? 4.499785 | 5994/2851 ? 5614/3011 | 8172/6452 ? 8118/6482 | 1980 |
| 225 | 3.955520 ? 3.953281 | 4.500997 ? 4.500108 | 5994/2851 ? 5658/2945 | 8172/6452 ? 8124/6468 | 1980 |
| 237 | 3.955520 ? 3.952445 | 4.500997 ? 4.499813 | 5994/2851 ? 5798/2907 | 8172/6452 ? 8142/6464 | 1979 |
| 262 | 3.955520 ? 3.951448 | 4.500997 ? 4.500446 | 5994/2851 ? 5994/2851 | 8172/6452 ? 8172/6452 | 1975 |
| 272 | 3.955520 ? 3.936311 | 4.500997 ? 4.498675 | 5994/2851 ? 5994/2851 | 8172/6452 ? 8172/6452 | 1975 |

No separate diagnostic authored sample was run: the conditional request applied if no plan passed selection, whereas five did. Mansion has no stored authored evaluation. Authored means improve for the five measured Duck plans, with silhouette trade-offs for three; these are prospective alternatives, not installed combined changes.

### Provisional engineering direction and remaining work

Support-aware candidate generation (B) is the most directly supported first mechanism to investigate: 446 of 714 trials first fail reachability, while five independently audited Duck plans do improve both stored authored error measures. Keep the existing permission, cavity, mechanics and selection gates unchanged. A narrowly bounded experiment should generate support candidates with grounded connectivity in mind and measure accepted, visible, authored improvement and costs against the same frozen baselines. This is a provisional recommendation, not proof that support-aware generation will recover useful geometry: 97 cavity failures and 29 retained-dependency failures also matter, and 40 eligible plans have zero changed rays. Permission-aware generation is already addressed by the A2 prefilter; protection-aware retiling is a plausible subsequent target. The evidence does not establish a need to change ranking, reserve geometry during packing, or relax safety gates.

The full checkpoint data cannot explain which exact placement loses grounded support, which retained edges fail, or why zero-ray plans are invisible. A targeted independent replay and actual before/after inspection images remain necessary before this analysis can be considered fully complete. Older incompatible Duck checkpoints and exploratory records remain separate. No production code, baseline placements, runner or experiment checkpoint was modified.

Verification: focused A2/A3, specialised qualification/geometry/reconstruction, historical cavity protection and iterative reconstruction tests: **216 passed**. Backend Ruff check and format check passed (345 files); mypy app passed (168 files). The full backend regression was not run as requested.


## Targeted checkpoint transaction inspection (2 December 2026)

The following are transcriptions of checkpoint transactions, not yet a separate replay. Positions are physical grid anchors; all additions are black and rotations are degrees. Each record is a separate alternative against the frozen baseline.

| Index | Region | Removed owners | Added placements: part @ (x,y,z) / rotation |
| ---: | ---: | --- | --- |
| 213 | [2] | [477, 565] | 3039 @ (16, 11, 19) / 90; 3710 @ (16, 12, 18) / 0; 3023 @ (18, 12, 19) / 0; 3023 @ (18, 12, 20) / 0; 3003 @ (14, 11, 21) / 0; 3022 @ (16, 11, 22) / 0; 3022 @ (16, 11, 23) / 0 |
| 225 | [2] | [477, 565] | 3039 @ (16, 11, 19) / 270; 3710 @ (16, 12, 18) / 0; 3023 @ (18, 12, 19) / 0; 3023 @ (18, 12, 20) / 0; 3003 @ (14, 11, 21) / 0; 3022 @ (16, 11, 22) / 0; 3022 @ (16, 11, 23) / 0 |
| 237 | [2] | [477, 565] | 3039 @ (16, 11, 20) / 90; 3710 @ (16, 12, 18) / 0; 3710 @ (16, 12, 19) / 0; 3023 @ (18, 12, 20) / 0; 3003 @ (14, 11, 21) / 0; 3022 @ (16, 11, 23) / 0 |
| 262 | [1] | [604, 605] | 3039 @ (0, 27, 22) / 0; 3622 @ (1, 24, 22) / 90 |
| 272 | [1] | [604, 605] | 3039 @ (0, 27, 22) / 180; 3622 @ (1, 24, 22) / 90 |

Indices 213, 225 and 237 compete for owners 477 and 565; indices 262 and 272 compete for owners 604 and 605. The groups have disjoint removed owners, but combined geometry, dependencies, protection and scoring have not been checked. Their gains cannot be added.

The recommended next bounded operational comparison is B0 existing candidate generation, B1 material-aware alternative-anchor generation, and B2 the same material-aware generation with support-aware prioritisation. Retain existing support construction, retiling, mechanics, protection, scoring and operational budgets in every arm. The first objective is automatic recovery of the already demonstrated beneficial replacements; do not hardcode checkpoint indices or coordinates. This is a proposed experiment, not an implementation.

The first saved cavity-failure examples provide exact first-failure evidence. Duck index 1
rejects retiling 3010 at (28, 30, 16), rotation 90: stud 2 intersects all microcells
x=112–115, y=124–127, z=76–77, and stud 3 intersects x=112–115, y=120–123,
z=76–77. Mansion index 1 rejects retiling 3003 at (27, 14, 40), rotation 0:
studs 0–3 respectively intersect x=108–111/y=56–59, x=108–111/y=60–63,
x=112–115/y=56–59, and x=112–115/y=60–63, all at z=172–173. These are
inclusive microcell coordinates from saved permission details, not new replay results.

The other deterministic examples selected for replay were Duck indices 2 (support),
88 (dependency), and 15 (zero changed rays), and Mansion indices 0 (support), 28
(dependency), and 57 (zero changed rays). Results are reported below.

Targeted replay reconstructed each transaction from the frozen placements and the exact
saved additions. For all five, the removed-owner set matched the primary overlap,
`Assembly.propose` succeeded, a fresh `Assembly.audit` passed, and the local and whole
authored aggregate loss, ray, mean, missing and excess measurements matched the saved
values within 1e-6. Each was evaluated separately; the baseline was not written.

Actual frozen source-depth and authored-mesh depth/error comparisons, in the ignored
private artifact directory `artifacts/catalog-expansion/milestone-6a3a/`, are:

- `final-duck-213-region-2-front.png`
- `final-duck-225-region-2-opposite-side.png`
- `final-duck-237-region-2-front.png`
- `final-duck-262-region-0-opposite-side.png`
- `final-duck-272-region-1-opposite-side.png`

Each image shows source depth, before and after authored depth, then before and after
source error in the indicated frozen camera. Green indicates low loss and red higher
loss, saturating at 20 mm; the shared depth scale is per image. These are orthographic
depth renderings, not colour or perspective previews. The view was selected by the
largest saved change in local-view loss, and is not a substitute for examining every
camera. The replay and image scripts are local ignored diagnostics, not the checkpoint
runner. The representative contact and visibility checks are reported below.

The targeted contact-graph replay found the following first ungrounded prospective
placements. Duck index 2: the primary 54200 at (29, 27, 14), rotation 0, has receiver
(29.5, 27.5, 14); no prospective stud shares that coordinate. Mansion index 0: retiling
3024 at (1, 14, 12), rotation 0, has receiver (1.5, 14.5, 12); no prospective stud
shares that coordinate. These coordinate checks include all retained and added stud
positions; they are stronger than merely finding no reviewed compatible matching stud.
Other placements can also be ungrounded. This explains the first reachability failure,
not the result of gates that were not reached.

For Duck index 88, the missing retained attachment is the directed edge 565 → 643;
for Mansion index 28 it is 243 → 331. In each case the first owner is removed and
the second retained; no added placement replaces that directed retained contact. These
are the missing edges in the reconstructed prospective contact graph, not a claim about
other possible retilings.

The two zero-ray cases were checked with actual nominal placement geometry and all 15
frozen local cameras. Full baseline and prospective depth rasters had no changed
visibility or depth above 1e-6 in any camera. For Duck 15, the union of removed and
added patch geometry projects into region 2: its front projection has 3,771 pixels
coincident with the baseline front depth, whereas its side, rear and top projections
are behind the baseline surface. The opposite-side projection has 437 front-depth
coincidences of 1,320 projected pixels. The region 0 and 1 cameras contain no patch
projection. For Mansion 57, the region 2 side and rear projections coincide with
baseline front depth (2,430 and 1,710 pixels); region 2 front, top and opposite-side
projections are behind it. Only region 1 top also projects the patch, behind the
baseline; region 0 cameras and other region 1 cameras have no patch projection.
The union projection includes removed and added geometry, so coincidence is not a
per-part visibility attribution. These results establish camera coverage, occlusion
and raster equivalence for these examples and frozen views, not for other cameras or
authored geometry. Depth subtraction on background infinities emitted harmless NumPy
invalid-value warnings; comparisons were restricted to visible pixels.

**Final executive summary.** The bounded diagnostic is complete: five separately
replayed Duck alternatives passed independent audit and reproduced frozen authored
aggregate improvements. The alternatives compete within two owner groups; no
combined transaction was tested. Representative first failures identify missing
grounded contacts, protected retiling studs and retained edges, while the two zero-ray
examples demonstrate view coverage, occlusion and nominal raster equivalence. These
are representative observations, not exhaustive causal classifications or proof of
physical buildability. The B0/B1/B2 experiment above is the next proposed work; it
has not been implemented. The 750-pose experiment was not repeated.
