# M11C.1C permission-first connector-constrained recovery

**Outcome: incomplete; no S1 assembly was selected.** The new prefilter substantially reduced geometry preparation, and the existing mechanical predicates reached a concrete retained-body collision for every prepared survivor. The initial alignment universe was not exhausted, so neither global infeasibility nor the absence of a legal first extension is established. The single frozen treatment was not repeated.

## Prefilter and verification

The existing `experimental_assembly.permissions` requires every reviewed `shape.coverage` microcell to map to an in-bounds, permitted coarse cell. For each admitted part and quarter turn, this experiment derives the coarse required-cell offsets from the existing geometry at the origin and translates them by the integer pose. A false mask cell or out-of-domain required cell is a **sound early rejection**: the original predicate would reject it. A pass is inconclusive, because bounds, colour, protected volumes, inherited cavity rules, bodies, studs and support still require the original checks. It is not a replacement permission or protection engine. Rectangular and specialised coverage use the authoritative existing representations; wedges and curves are not substituted with rectangular envelopes.

Focused tests compare translated offsets with actual world coverage and test soundness against `permissions` for all 14 conventional and six specialised identities, all four quarter turns, partial masks, positive, out-of-domain and negative anchors, and real-scale coordinates with the foundation offset. They also cover full-predicate deferral, a supported candidate, retained-owner collision reporting and work-limit behavior. M11C.1B saved only aggregate rejected-candidate counts, not individual rejected poses, so no claimed replay of a representative earlier candidate subset is possible.

## Frozen treatment and rejection funnel

The pinned source, 1,916 ordered retained parts, 39 foundation pieces, historical cavity exceptions, 868-cell feature, 535 target cells, 272 missing cells and original local/whole frames were verified and reused. The existing baseline loader independently audited the assembly. The M11C.1B projected source-background witness has 378 pixels, 28 already occluded by baseline authored geometry and 350 initially clear; a selected final assembly would be checked cumulatively with authored triangles. No S1 exists, so final witness preservation is unavailable. The source is open and this 2D witness cannot establish a complete physical opening.

Before treatment, the new protocol froze the prior input hashes and the same component-derived lifted scope `(0,17,43)` to `(32,31,76)`. It orders retained studs by distance to missing feature cells and interleaves reviewed identities/receiver orientations, deduplicates canonical poses, then checks the translated permission mask. Permission survivors are ordered by possible missing-cell coverage with round-robin identities and checked against the original full mechanical and permission predicates. This is a bounded initial-support scan; no subsequent-state alignments were allowed in this protocol. Up to four mutually checked initial-support additions could have been evaluated as a bounded incumbent, but none qualified. No owner retiling or removal was performed.

| Stage | Actual count |
| --- | ---: |
| Baseline support interfaces scanned / in scope | 6,550 / 1,944 |
| Raw potential alignments / examined / unexamined | 583,200 / 400,000 / 183,200 |
| Outside scope / no target opportunity / duplicate | 91,168 / 292,510 / 7,881 |
| Unique poses screened | 8,441 |
| Early rejected: outside original permission | 8,332 |
| Permission survivors / complete geometries prepared | 109 / 109 |
| Full material/protection failures after prefilter | 0 |
| Retained-body collisions | 109 |
| Mechanically eligible first extensions / proposals | 0 / 0 |

The traversal stopped at its 400,000 cheap-alignment allowance, not because every initial opportunity was examined. The larger raw denominator than M11C.1B (583,200 versus 346,032) reflects this protocol's four quarter turns for all identities, including symmetric conventional poses; raw counts are not identical universes. The earlier treatment prepared 2,500 geometries in its prefix and rejected 2,470 on material permission; this one prepared 109 after screening. Those figures show a changed funnel, not a controlled runtime or coverage comparison.

All 109 prepared permission survivors collided with retained bodies before a valid support relationship could be established. A recorded example is a black 24299 at `(4,23,57)`, rotation 0, colliding with retained owner 1663, a light-bluish-grey 3010 at `(4,21,57)`, rotation 90. Up to 32 exact candidate/owner conflicts are preserved in `result.json`; these are first detected conflicts, not an exhaustive collision graph. The highest recorded forbidden required cell was lifted-grid `(26,21,56)` with 213 encountered rejections; the first 40 spatial aggregates are saved. These are cells outside the original permission mask, not merely non-target cells. No screened survivor contained a non-target-but-permitted required cell; the screen did not impose a new target prohibition. The original masks were unchanged.

The observed limiting mechanisms are original material permission for 8,332 screened unique poses and retained-body collisions for all 109 prepared survivors. Unexamined alignments could still include valid extensions, and no general mechanical impossibility or necessity to modify permissions is inferred. No additions, support edges, S1 audit or recovered authored image exist. The existing source/baseline close-ups remain in the M11C.1 treatment directory. The 10% authored-local, 55-cell missing-reduction, whole-depth and silhouette non-regression, physical opening and S1 audit criteria are unavailable rather than passed.

## Bounds and costs

The frozen cheap allowances were 400,000 alignment operations, 4,000,000 permission-cell lookups, 100,000 unique poses and 100,000 scanned interfaces; template construction was bounded at the fixed 80 identity/orientation templates. Expensive limits remained 2,500 prepared geometries, 3,000,000 occupancy memberships, 20,000 pair checks, 768 concurrently retained candidates, 24 proposals, four pieces, 120 seconds, 2,500 total parts and 4 MB result output. The run used 22,424 permission-cell lookups, 33,720 prepared coverage memberships and 377 retained-pair checks; it reached the cheap-alignment limit rather than the geometry cap. Screening took 4.329 seconds and total search 4.782 seconds after a 48.093-second input replay; peak process working set was 597,536,768 bytes. Timings are single-run observations. Deadlines are cooperative and there is no enforced hard memory cap; fidelity rendering/audit have no independent hard deadline. A saved valid incumbent would require a full independent audit and cumulative authored opening-witness check, but that path was not exercised on this source.

## Verification and changed files

**35 focused and relevant tests passed.** Ruff, formatting, strict mypy and `git diff --check` passed. The 121-file M11A execution freeze and 29 JSON plus 156 DAT hashes matched. No full regression or Docker build was run, and no paid or production service was contacted. Earlier incomplete results and the unrelated untracked file were preserved.

New files: `backend/scripts/permission_first_m11c1c.py`, `backend/scripts/run_permission_first_m11c1c.py`, `backend/tests/test_permission_first_m11c1c.py`, and this report. `docs/architecture/structure-first-reconstruction.md` is updated; the earlier M11C.1/1B uncommitted work remains. No files were staged or committed.

Windows CMD from repository root. The treatment output is overwrite-protected and should not be repeated to seek a preferred outcome:

```cmd
cd backend
.venv\Scripts\python.exe -m pytest -q tests\test_permission_first_m11c1c.py tests\test_structure_first_m11c1.py tests\test_historical_cavity_protection.py tests\test_independent_baseline_replay.py tests\test_independent_treatment.py
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m ruff format --check .
.venv\Scripts\python.exe -m mypy app
cd ..
backend\.venv\Scripts\python.exe artifacts\catalog-expansion\milestone-11b\m11b2\verify-evidence.py
git diff --check
```
