# Milestone 6A.3B.1: candidate screening and Duck reference

The initial sections below are historical; the completed six-arm analysis at the end supersedes their statements about pending runs.

This is an offline experimental reconstruction path. B0 remains the default
original candidate generator. B1 screens alternative anchors before the existing
replacement planner; B2 uses the same generated and screened domain and orders
its permitted poses using retained support evidence. Neither arm changes the
planner, its protection rules, scoring, acceptance thresholds, or production
routing. Only Duck B0 has been run for this milestone; no claim is made about B1
or B2 model performance.

## Candidate generation and budgets

The frozen experimental allowance is **2,268 unique pose inspections per
reconstruction**, cumulative across iterations and separate from complete
candidate planning. It is divided as evenly as possible among the active regions
(756 each for the frozen three-region input). Each region retains its share;
unused shares are not borrowed. Original generator poses, including those outside
the new domain, precede the alternative domain. Alternatives cover offsets of
one horizontal stud in either direction, three plates vertically in either
direction, the admitted identities, and four quarter turns. Enumeration and
deduplication are deterministic. The existing 96 complete candidates per region,
768 candidates, 1,536 support trials, six support plans per candidate, eight
transactions, validation/raster limits, and 120-second cooperative deadline are
unchanged. Screening uses the same geometry and permission checks as complete
validation; those checks do not replace complete validation.

Counters distinguish original and alternative enumeration, duplicate poses,
inspections by region, uninspected poses and truncations, bounds, colour,
material and protection passes, geometry builds and coverage cells. Support
lookup charges existing owner and graph work; historical protection queries and
all remaining validation and raster work retain their existing limits. The
per-region planning cutoff and omitted candidates are counted separately. Each
new committed assembly triggers fresh screening and support lookup, consuming
remaining region shares. Consequently, a region that exhausted its share cannot
be revisited after a transaction. Deadline or existing work limits can stop an
arm before other regions use their reserved shares. B2's additional support work
can itself cause earlier exhaustion; its realised prefix need not match B1 when a
shared operational limit interrupts execution.

B2 checks the actual receiver and stud positions and excludes owners that would
be removed. Grounding is recomputed from retained directed contacts. It ranks
exact retained contacts ahead of support-drop opportunities, and leaves other
poses available to the existing retiling and support planner. A potential drop is
an ordering hint, not a guarantee of a feasible constructed support. Retiling
support is not predicted as a guaranteed contact. No pose is rejected solely
for lack of such evidence.

## Duck B0 reference execution

The runner verified frozen input pins and camera/depth archives through the
existing M6A.P2 loader. Its fresh final audit passed. Strict equality against the
corrected saved Duck A1 reference passed for ordered placements, candidate
records, nominal loss, every saved nominal/authored metric, and stop reason.
The equality comparison uses the same exact comparison as the existing A3A
replay; it is stronger than a rounded error comparison on this environment.

| Starting / final parts | Candidates | Bounds failures | Material failures | Scored | Accepted | Stop | Audit |
| ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 1,975 / 1,975 | 132 | 26 | 106 | 0 | 0 | regions exhausted | passed |

| Metric | Local | Whole |
| --- | ---: | ---: |
| Authored mean error, mm | 3.955520460812 | 4.500997014214 |
| Authored missing / excess rays | 5,994 / 2,851 | 8,172 / 6,452 |
| Nominal mean error, mm | 3.928350357566 | 4.407547420072 |
| Nominal missing / excess rays | 6,066 / 2,783 | 8,768 / 5,282 |

Search took 12.406 seconds and the separate final audit 9.141 seconds on this
run. Search counted 106 complete trials, 1,504,290 validation work units,
1,030,096 protection queries, and 5,891,636 raster work units. There were no
screening inspections in B0. The local ignored evidence file includes the full
work counters, exact ordered records, inventory, all frame metrics, and parity
checks: `artifacts/catalog-expansion/milestone-6a3b/duck-b0-reference-01/result.json`.

## Verification and reproduction

The final focused qualification, geometry, protection, iterative, and performance
correctness selection passed: **239 tests in 66.50 seconds**. The test selection is offline and
does not contact production services. Ruff, Ruff formatting check, and strict
mypy for `app` passed. The full backend suite, historical parity matrix and
Docker build were deferred as requested.

From Windows CMD in `backend`, run the remaining five arms **sequentially**:

```cmd
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a3b --model duck --arm B1 --output ..\artifacts\catalog-expansion\milestone-6a3b\duck-b1-01
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a3b --model duck --arm B2 --output ..\artifacts\catalog-expansion\milestone-6a3b\duck-b2-01
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a3b --model mansion --arm B0 --output ..\artifacts\catalog-expansion\milestone-6a3b\mansion-b0-01
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a3b --model mansion --arm B1 --output ..\artifacts\catalog-expansion\milestone-6a3b\mansion-b1-01
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a3b --model mansion --arm B2 --output ..\artifacts\catalog-expansion\milestone-6a3b\mansion-b2-01
```

Each command requires a fresh output directory; an existing directory is an
error. Successful completion prints `complete; final audit passed` and writes
`result.json` inside the named directory. Check `result.stop`, work counters,
transactions and `finalAudit` in that file; a successful audit does not imply
that a search discovered an edit or exhausted its entire domain. Interrupted
runs can leave an empty directory and must be rerun with a fresh name. Private
artifacts remain under the ignored `artifacts/` tree.

Changed files: `backend/app/conversion/iterative_reconstruction.py`,
`backend/tests/test_iterative_reconstruction.py`,
`backend/scripts/run_catalogue_milestone_6a3b.py`, and this report. No A3
checkpoint or runner was changed.

Remaining limitations: B1/B2 have not been run on the frozen models; no
operational gain, acceptance, or cost comparison is established. The new tests
exercise retained direct contact, a removed-owner simulation, state-dependent
reordering, permission screening and bounded domain accounting; they do not
independently isolate every possible ungrounded or retiling configuration.

## M6A.3B.3: completed operational analysis

Both Duck experimental arms selected two independently audited transactions, recovered A3 alternatives 272 and 237 in one assembly, and reduced authored mean error. Mansion produced no accepted transaction. B2 scored more Duck trials but produced the same final assembly as B1 at greater work; it did not improve the outcome. All four experimental searches stopped at the screening limit, so results do not establish exhaustive search. Recommend **C: improve screening and planning budget allocation**; preserve deterministic, bounded work and allow a successful region to be revisited. This is an experimental next step, not production promotion.

### Integrity and scope

Duck: all three arms have matching source, pose, mask and protocol hashes, protection registry, baseline limits and before metrics. B0 exactly matches saved A1 ordered placements, candidate records, nominal loss, all metrics and stop. Starting parts: 1975. Source / poses / mask / protocol SHA-256: 77093bb7325d2024bd60a4828510746d53f6b38ba8f9425f30d41cb43f11379e / bcde8aa2db77df57f65dc103f299d32d73ea40709ea6aa2bc1352986805fd496 / b6d8f1143c59a83446ac2c03dcf0c792e7dff56d75f8929ea044401e8e5a60dd / 10a315e30f6c3b883772fad6e4de561f359a33a8a922729406b7c113fd8f99f3.
Mansion: all three arms have matching source, pose, mask and protocol hashes, protection registry, baseline limits and before metrics. B0 exactly matches saved A1 ordered placements, candidate records, nominal loss, all metrics and stop. Starting parts: 1330. Source / poses / mask / protocol SHA-256: d1a9618613f251d528eccc12f99460f9a64c39e83b8b9267e2c4a2b923919510 / 12544c67726f9e99c1e2a7e38cf0013ebcd1400a3c78ad88747b29d878a6d25e / aa59c66c176c449113b0ffd4f0972ebe5d81d0a8676d0ebdebfe11d38eafb111 / 10a315e30f6c3b883772fad6e4de561f359a33a8a922729406b7c113fd8f99f3.

The protocol hash is recorded in each result; individual camera and source-depth hashes are verified against the frozen manifest by the shared input loader but are not copied into these result records. The final ordered placements were reconstructed from baseline owner ordinals and each transaction; removed placements, added placements and final inventories agree exactly. Final audits and each accepted transaction audit report passed; no more detailed final audit outcome is serialized. These audits do not establish physical stability or insertion feasibility. The duplicate Mansion B2 invocation failed on its existing directory; the original completed result remains intact.

### Operational comparison

| Model | Arm | Raw poses | Candidates planned | Complete trials | Eligible trials | Scored candidates | Accepted | Surviving new parts | Final parts | Search | Stop | Audit |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| duck | B0 | 0 | 132 | 106 | 0 | 0 | 0 | 0 | 1975 | 12.406s | regions exhausted | passed |
| duck | B1 | 2268 | 288 | 288 | 75 | 75 | 2 | 2 | 1979 | 51.875s | screening limit | passed |
| duck | B2 | 2268 | 288 | 288 | 89 | 89 | 2 | 2 | 1979 | 54.657s | screening limit | passed |
| mansion | B0 | 0 | 132 | 224 | 0 | 0 | 0 | 0 | 1330 | 9.546s | regions exhausted | passed |
| mansion | B1 | 2268 | 168 | 168 | 16 | 16 | 0 | 0 | 1330 | 14.782s | screening limit | passed |
| mansion | B2 | 2268 | 168 | 168 | 16 | 16 | 0 | 0 | 1330 | 15.110s | screening limit | passed |

Trials and candidates have different denominators: B0 Mansion can try multiple support plans per candidate. A screened primary is not a complete plan; a scored candidate is not necessarily accepted. Work counters are saved operational counts, not estimates of the unscreened domain.

### Fidelity and silhouettes

| Model | Arm | Local nominal mm | Local authored mm | Local authored Δ mm / improvement | Whole nominal mm | Whole authored mm | Whole authored Δ mm / improvement |
| --- | --- | --- | --- | --- | --- | --- | --- |
| duck | B0 | 3.928350 | 3.955520 | +0.000000 / -0.0000% | 4.407547 | 4.500997 | +0.000000 / -0.0000% |
| duck | B1 | 3.906069 | 3.933239 | -0.022282 / +0.5633% | 4.404031 | 4.497491 | -0.003506 / +0.0779% |
| duck | B2 | 3.906069 | 3.933239 | -0.022282 / +0.5633% | 4.404031 | 4.497491 | -0.003506 / +0.0779% |
| mansion | B0 | 5.824624 | 5.834210 | +0.000000 / -0.0000% | 4.841165 | 4.878691 | +0.000000 / -0.0000% |
| mansion | B1 | 5.824624 | 5.834210 | +0.000000 / -0.0000% | 4.841165 | 4.878691 | +0.000000 / -0.0000% |
| mansion | B2 | 5.824624 | 5.834210 | +0.000000 / -0.0000% | 4.841165 | 4.878691 | +0.000000 / -0.0000% |

Δ is arm minus its model B0; positive improvement means less error. Local and whole are aggregates of frozen frame rays; silhouettes below are aggregate counts, while IoU is available per frame, not as a saved aggregate.

| Model | Arm | Local missing/excess | Whole missing/excess | Whole authored IoU by frozen view |
| --- | --- | --- | --- | --- |
| duck | B0 | 5994/2851 | 8172/6452 | front 0.945790, side 0.951427, rear 0.945790, top 0.971279, opposite-side 0.951427 |
| duck | B1 | 5798/2907 | 8142/6464 | front 0.945790, side 0.951642, rear 0.945790, top 0.971279, opposite-side 0.951642 |
| duck | B2 | 5798/2907 | 8142/6464 | front 0.945790, side 0.951642, rear 0.945790, top 0.971279, opposite-side 0.951642 |
| mansion | B0 | 22869/5426 | 12035/22393 | front 0.937058, side 0.903785, rear 0.937058, top 0.841908, opposite-side 0.903785 |
| mansion | B1 | 22869/5426 | 12035/22393 | front 0.937058, side 0.903785, rear 0.937058, top 0.841908, opposite-side 0.903785 |
| mansion | B2 | 22869/5426 | 12035/22393 | front 0.937058, side 0.903785, rear 0.937058, top 0.841908, opposite-side 0.903785 |

### Funnel and work

| Model | Arm | Bounds pass | Material pass | Protection pass | Trial failures | Candidate outcomes |
| --- | --- | --- | --- | --- | --- | --- |
| duck | B0 | — | — | — | {'material permission': 106} | {'material permission': 106, 'bounds': 26} |
| duck | B1 | 1806 | 603 | 572 | {'support unreachable': 185, 'protected cavity stud volume': 16, 'retained dependency': 12} | {'support unreachable': 185, 'existing selection policy': 70, 'protected cavity stud volume': 16, 'retained dependency': 12, 'better local arrangement': 3, 'None': 2} |
| duck | B2 | 1806 | 603 | 572 | {'support unreachable': 154, 'protected cavity stud volume': 32, 'retained dependency': 13} | {'existing selection policy': 84, 'support unreachable': 154, 'protected cavity stud volume': 32, 'retained dependency': 13, 'better local arrangement': 3, 'None': 2} |
| mansion | B0 | — | — | — | {'material permission': 224} | {'material permission': 120, 'bounds': 12} |
| mansion | B1 | 1856 | 172 | 172 | {'support unreachable': 108, 'retained dependency': 16, 'protected cavity stud volume': 28} | {'support unreachable': 108, 'retained dependency': 16, 'protected cavity stud volume': 28, 'existing selection policy': 16} |
| mansion | B2 | 1856 | 172 | 172 | {'support unreachable': 112, 'retained dependency': 16, 'protected cavity stud volume': 24} | {'support unreachable': 112, 'retained dependency': 16, 'protected cavity stud volume': 24, 'existing selection policy': 16} |

Screening funnel counts are successive gates; trial failures are first recorded reasons and candidate outcomes include selection policy and accepted (`None`). B0 has no screening funnel. Duck B1 versus B2 support unreachable is 185/288 = 64.2% versus 154/288 = 53.5%; eligibility 75/288 = 26.0% versus 89/288 = 30.9%. Mansion is 108/168 = 64.3% versus 112/168 = 66.7%; eligibility remains 16/168 = 9.5%. These are observed trial prefixes, not matched-pose causal estimates. B1 enabled eligible, scored and selected plans on Duck versus none in B0, but no accepted Mansion plan. B2 did not discover an additional surviving beneficial replacement or improve final authored metrics, and its extra cost is not justified by these outcomes.

| Model | Arm | Region inspections 0/1/2 | Uninspected | Planning omitted | Geometry | Protection queries | Validation work | Owner visits | Graph visits | Raster work | Audit s | Peak MiB |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| duck | B0 | 0/0/0 | 0 | 0 | 2081 | 1030096 | 1504290 | 6838 | 6891 | 5891636 | 9.141 | 573.7 |
| duck | B1 | 756/756/756 | 3844 | 284 | 9245 | 4857039 | 8033312 | 43366 | 1654595 | 59260404 | 7.875 | 639.9 |
| duck | B2 | 756/756/756 | 3844 | 284 | 9216 | 5081759 | 9818793 | 82429 | 3179766 | 67064848 | 7.953 | 627.3 |
| mansion | B0 | 0/0/0 | 0 | 0 | 1554 | 930624 | 1207283 | 15322 | 4952 | 5643796 | 7.000 | 565.6 |
| mansion | B1 | 756/756/756 | 24 | 4 | 3966 | 1193720 | 2095651 | 22058 | 597100 | 15492340 | 6.640 | 571.4 |
| mansion | B2 | 756/756/756 | 24 | 4 | 3974 | 1195632 | 2459227 | 36204 | 942730 | 15492340 | 7.094 | 578.3 |

Each experimental arm consumed 756 inspections per region, 2,268 total. Duck recorded 3,844 uninspected enumeration instances across repeated state-dependent screenings and 284 permitted candidates omitted by regional planning cutoffs; Mansion recorded 24 and 4 respectively. These counts can include repeated poses across versions, not distinct lost opportunities. All stopped `screening limit`, not the 120-second deadline or a validation/raster work limit; no search reached 120 seconds. Regional shares are cumulative and not borrowed, so after an acceptance an exhausted region cannot be revisited. The 96-candidate regional cutoff omitted permitted candidates, but the evidence does not establish that those omitted candidates would have succeeded. B2 support ordering adds owner/graph work; those totals also include other search work and are not a separately isolated support-timing measurement. Peak is process working set including baseline and evaluation, not search-only memory.

Candidates actually planned per region and identity (counts across iterations):

| Model | Arm | Region 0 | Region 1 | Region 2 |
| --- | --- | --- | --- | --- |
| duck | B0 | 4/16/24 | 4/16/24 | 4/16/24 |
| duck | B1 | 70/17/9 | 39/38/19 | 55/28/13 |
| duck | B2 | 59/24/13 | 27/46/23 | 39/39/18 |
| mansion | B0 | 4/16/24 | 4/16/24 | 4/16/24 |
| mansion | B1 | 72/0/0 | 0/0/0 | 80/12/4 |
| mansion | B2 | 72/0/0 | 0/0/0 | 80/12/4 |

Each cell lists 54200 / 3039 / 3298. Raw screening per identity and individual uninspected pose outcomes were not saved; candidate records cannot establish why a specific unplanned alternative was absent. All five A3 primary poses reached planning in both arms. The competing 262 pose was recorded at version 0 as `better local arrangement` (mean gain 0.608573 mm versus selected 272 at 4.285296 mm). The 213 and 225 poses were recorded at version 1 as `better local arrangement` (0.274166 and 0.266459 mm versus selected 237 at 1.482448 mm). Those are operational candidate outcomes in the then-current assembly, not proof that their complete trial additions exactly matched the isolated A3 plans; only the selected transactions have full additions recorded. The first transaction changes the subsequent state. No unrecorded screening or rejection cause is inferred.

### Transactions, inventories and actual views

Duck B1 and B2 have identical ordered final assemblies and transactions. First, region 1 removed original owners 604/605 and added black 3039 at (0,27,22), 180°, plus 3622 at (1,24,22), 90°: exact A3 272. Second, region 2 removed original owners 477/565 and added black 3039 at (16,11,20), 90°, 3710 at (16,12,18) and (16,12,19), 3023 at (18,12,20), 3003 at (14,11,21), and 3022 at (16,11,23), all 0°: exact A3 237. The second transaction retains the first transaction’s owners 1975/1976; both slopes survive. Owner lineage was checked by applying the records in order. The combined measured improvement is not inferred by adding isolated A3 improvements. No other transaction was accepted. The audits passed the implemented independent mechanical and historical protection checks; no detailed per-category final measurements were serialized.

Actual frozen-source and final authored depth/error comparisons for the combined Duck assembly (also B2 because ordered assemblies match): `artifacts/catalog-expansion/milestone-6a3b/duck-final-region-1-opposite-side.png` and `artifacts/catalog-expansion/milestone-6a3b/duck-final-region-2-front.png`. Each shows source, before and after authored depth and before/after error; error colour saturates at 20 mm. These orthographic frames are not perspective renders.

- duck B0 exact inventory: 3001: 77, 3002: 67, 3003: 102, 3004: 133, 3005: 426, 3010: 183, 3020: 124, 3021: 59, 3022: 45, 3023: 177, 3024: 192, 3622: 145, 3623: 113, 3710: 132.
- duck B1 exact inventory: 3001: 76, 3002: 67, 3003: 103, 3004: 132, 3005: 426, 3010: 181, 3020: 124, 3021: 59, 3022: 46, 3023: 178, 3024: 192, 3039: 2, 3622: 146, 3623: 113, 3710: 134.
- duck B2 exact inventory: 3001: 76, 3002: 67, 3003: 103, 3004: 132, 3005: 426, 3010: 181, 3020: 124, 3021: 59, 3022: 46, 3023: 178, 3024: 192, 3039: 2, 3622: 146, 3623: 113, 3710: 134.
- mansion B0 exact inventory: 3001: 158, 3002: 65, 3003: 40, 3004: 189, 3005: 184, 3010: 146, 3020: 137, 3021: 42, 3022: 18, 3023: 66, 3024: 74, 3622: 91, 3623: 38, 3710: 82.
- mansion B1 exact inventory: 3001: 158, 3002: 65, 3003: 40, 3004: 189, 3005: 184, 3010: 146, 3020: 137, 3021: 42, 3022: 18, 3023: 66, 3024: 74, 3622: 91, 3623: 38, 3710: 82.
- mansion B2 exact inventory: 3001: 158, 3002: 65, 3003: 40, 3004: 189, 3005: 184, 3010: 146, 3020: 137, 3021: 42, 3022: 18, 3023: 66, 3024: 74, 3622: 91, 3623: 38, 3710: 82.

Remaining limitations: only two models and one operational run per arm; no measured variance or broad generalization. Camera archive hashes, per-pose screening outcomes, isolated support-prioritisation timing and detailed final audit categories are not separately recorded here. The comparison is bounded by screening and planning truncation, not evidence that no better assembly exists. No operational search was rerun; these tables derive from existing records and the images rasterize the saved final placements. Full backend regression and Docker were not run as requested.


## M6A.3B.4: closure verification

The final review found the B0 branch remains the default, B1/B2 require the
explicit offline experiment argument, and no production consumer or catalogue
eligibility was changed. Existing permission, protection, mechanical validation,
scoring, acceptance, rollback and independent-audit paths remain in place. The
screening and planning allowances and existing work limits bound the opt-in
search. No implementation correction was made and the completed operational
results remain applicable. Result records and visual artifacts are ignored by
Git and were not overwritten.

Fresh compatibility verification passed all 8 V4 and 12 V8.4 captures byte for
byte against the established references. M5A and M6A.1 replay records matched
all fields except the established runtime exclusion. The M6A.2b P1 500 control
matched its frozen input hash, final ordered placements, inventory, 500-to-498
part counts, two transactions and final audit. The M4A snapshot preservation test
passed for 24 generated assets, 126 source DATs, all 24 catalogue records, the
15 production fitter identities in order, and the 15 V8.3 / 18 V8.4 eligible
identities in order. The snapshot and historical cavity protection tests passed
(8 tests, 1.77 seconds). No 750-pose diagnostics or operational arm was rerun.

Ruff check passed; Ruff format check passed for 346 files; strict mypy passed for
168 app files. `git diff --check` passed. The initial Docker build could not run: the sandbox first denied the buildx lock;
host access reached Docker but the Linux Docker Desktop engine pipe was absent.
The later successful manual build is recorded below.

The decision remains to retain B0 as default, B1 as preferred experimental
configuration and B2 as optional comparison, and propose M6A.3C adaptive
screening and planning budget allocation as a future experiment. The single Duck
improvement does not meet the broader principal-model continuation gate or prove
physical buildability. The four experimental arms were screening-limited.

The full host-run offline backend suite completed with **1,341 passed, 1 failed,
45 skipped in 1,672.95 seconds**. The failure was
`tests/test_geometry_first_v8.py::test_runner_writes_aligned_previews_and_canonical_exports`:
its subprocess exited 1 during a preview/export run. The captured failure text
was truncated, so its exact cause is unverified. An isolated host rerun passed
(1 test in 30.67 seconds); this does not turn the full run into a pass. One skip
requires Linux procfs; the other 44 require `TEST_DATABASE_URL` for the explicitly
disposable local PostgreSQL integration database. No shared database was used.
To rerun the full suite from Windows CMD in `backend`, run
`.venv\Scripts\python.exe -m pytest -q -ra`. Use the isolated database setup in
`docs/testing/README.md` to exercise the PostgreSQL tests when available.

## Final milestone closure

M6A.3B is closed as an offline experimental milestone. The final manual full
backend regression completed with **1,342 passed, 0 failed, and 45 skipped** in
1,673.90 seconds (exit code 0). One skip requires Linux procfs and 44 require
the disposable local PostgreSQL integration database. The previous V8
preview/export failure did not recur; its original cause remains unconfirmed.
The earlier failed run and isolated rerun are preserved above. The ignored
evidence is `artifacts/catalog-expansion/milestone-6a3b/full-regression-rerun-01.log`
and `artifacts/catalog-expansion/milestone-6a3b/full-regression-rerun-01.xml`.

After Docker Desktop was started, the user reports that
`docker build -t image-to-lego-api:local backend` completed all 16 steps in
5.0 seconds with exit code 0. The image `image-to-lego-api:local` has ID
`e17a0944c2ff`, reported disk usage of 711 MB and content size of 166 MB.
Dependency layers were cached and the application COPY layer was rebuilt.
This manual build resolves the earlier unavailable-engine blocker.

B0 remains the unchanged default, B1 the preferred experimental configuration,
and B2 an optional comparison. M6A.3C adaptive screening and planning budget
allocation is the next proposed experiment. Production routing and catalogue
eligibility remain unchanged; broader principal-model fidelity and physical
buildability have not been established.
