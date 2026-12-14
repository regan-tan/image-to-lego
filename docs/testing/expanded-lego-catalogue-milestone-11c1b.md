# M11C.1B support-first Boom Box handle recovery

**Outcome: incomplete; no S1 assembly was selected.** The support-first run reached real permission and collision checks, then hit the frozen 2,500-geometry preparation bound. No candidate passed the examined prefix, so no coordinated addition or final S1 audit exists. This does not prove that the feature is mechanically unrecoverable: most potential alignments were not examined.

## Frozen inputs and opening evidence

The original M11C.1 result and masks were preserved. The M11A consumer verified source and pose hashes, canonical transform, two-plate foundation offset and source frames, then independently rebuilt and audited the 1,916-piece baseline with its 39 foundation pieces and 6,336 historical exception memberships. The identical feature has 868 cells, of which 535 are original target cells: 263 covered and 272 missing. Those 535 are permitted and none lie in the saved cavity mask. S0 local nominal/authored pooled losses are 7.286084 / 7.408199 mm; whole nominal/authored losses are 4.598214 / 4.645661 mm. Original local and whole camera frames were reused.

Before treatment, `protocol.json` froze the candidate order, bounds and unchanged acceptance thresholds. The source-derived handle bounds, expanded one cell, define the lifted search scope `(0,17,43)` through `(32,31,76)` in studs/plates; this is a broad component-derived attachment scope, not a verified pair of anatomical attachment zones. A list of 1,944 reviewed baseline stud interfaces within the expanded support scan was saved after execution and agrees with the treatment count. These are **potential** interfaces; the list alone does not establish that every stud is exposed or supports a valid candidate.

The largest enclosed background component in the frozen local front source frame contains 378 pixels. It is a projected source-background witness, not certified 3D empty volume: the source mesh is open and the renderer clips by triangle bounds. S0 authored geometry already projects into 28 of these rays, leaving 350 clear. The new candidate rule would reject a candidate whose nominal body projection intrudes into any witness pixel, but no examined candidate reached that projection test. The intended opening and its full physical preservation therefore remain **unavailable**, not passed.

## Actual bounded search

The offline extension aligns reviewed receiver coordinates for all 14 conventional and six specialised black identities to retained reviewed studs, using integer upright poses and the existing canonical geometry. Candidate positions must lie in the frozen feature/attachment scope and touch a currently missing feature target cell. Existing permissions and historical cavity checks, spatial neighbour queries, continuous-body and stud clearance, and a grounded reviewed support edge are required before a candidate is retained. Eligible candidates would be ranked deterministically by missing-cell coverage and canonical pose, with explicit bounded retention; a selected path could grow through up to four individually validated, connected additions. Retained owners are never removed. The full old M11C.1 candidate enumeration was not repeated.

The single treatment observed:

| Work or outcome | Count |
| --- | ---: |
| Potential reviewed retained stud interfaces in scope | 1,944 |
| Potential stud/receiver-template alignments | 346,032 |
| Examined alignment operations | 14,484 |
| Outside scope / no target opportunity / duplicate pose | 1,343 / 9,522 / 1,118 |
| Generated canonical poses | 2,501 |
| Candidate geometries prepared | 2,500 |
| Rejected by material permission | 2,470 |
| Rejected by body collision | 30 |
| Retained mechanically eligible extensions | 0 |
| Candidate-to-retained pair checks | 126 |
| Coordinated proposals / selected pieces | 0 / 0 |

The 2,501st generated pose was not prepared because of the 2,500-geometry cap. Consequently 331,548 potential alignments remained unexamined; these are connector-template combinations, not a count of distinct feasible poses. In the examined prefix, material permission is the dominant first rejection and retained-body collision is the other observed rejection. The recorded `no eligible extension` stop describes that examined prefix, not the entire universe. No inference about unexamined stud-clearance, support or opening failures is justified. After the run, accounting was corrected to record unexamined alignments at geometry truncation and the stop wording was clarified for future runs; neither change alters the saved record or the frozen attempt, which was not repeated.

Search took 5.266 seconds after baseline and frame replay, which took 44.765 seconds. Peak process working set at the end was 598,884,352 bytes; it is an observation rather than an enforced hard memory cap. Counters include 1,995,992 candidate coverage memberships, 13,728 protection queries, 724 SAT calls and 496 stud-clearance checks. The existing independent baseline audit passed; there is no separate final S1 audit because no S1 exists. No part, owner, foundation or historical exception was modified by this attempt.

Frozen treatment limits were 30,000 alignment operations, 2,500 geometry preparations, 3,000,000 occupancy memberships, 20,000 pair checks, at most 768 concurrently retained candidates, 24 proposals, four pieces in a path, 32 total new pieces, 120 seconds, 2,500 total assembly pieces and 4 MB output. The actual run stopped at the smaller geometry bound. Existing work budgets also bound validation and charged raster work. Several limits remain cooperative rather than hard: candidate geometry may allocate before its membership check, independent audit and fidelity rendering do not have independent hard deadlines or memory caps, and no S1 evaluation was reached. Retained-pose truncation would be counted and ranked deterministically; it was not reached in this run. The existing full-model joint solver bounds were not increased.

## Fidelity and acceptance

The S0 measurements and source/baseline images remain in `artifacts/catalog-expansion/milestone-11c/m11c1/treatment-01/`. There are no recovered poses or recovered images. The original 10% local authored improvement, 20% missing-cell reduction (at least 55 of 272 cells), 2% whole-depth and 0.005 whole-view IoU non-regression thresholds, opening preservation and final audit cannot be assessed without an S1. A meaningful next step would require a separately frozen search or reviewed policy for the permitted-material bottleneck; this run neither justifies relaxing the masks nor proves that changing them is necessary. No mechanical, permission, cavity, target or exception rule was relaxed.

## Verification and files

**31 focused and relevant tests passed**, covering deterministic connector-aligned generation, unreachable candidates, a grounded two-piece extension, retention truncation, projected opening rejection, unchanged retained parts, historical exception non-transfer, part/work limits and independent-audit failure propagation. Ruff, formatting, strict mypy and `git diff --check` passed. The 121 M11A freeze entries and all 29 authored JSON plus 156 DAT hashes matched. Full regression and Docker were not run; no paid provider or cloud service was used.

Changed files in this follow-up are `backend/scripts/recover_structure_m11c1.py`, `backend/scripts/run_support_first_m11c1b.py`, `backend/tests/test_structure_first_m11c1.py`, `docs/architecture/structure-first-reconstruction.md`, and this report. The earlier uncommitted M11C.1 files remain present; ignored evidence and the unrelated untracked file remain excluded. Nothing was staged or committed.

Windows CMD from repository root. The treatment runner refuses to overwrite its saved result; do not repeat the treatment to seek a better result.

```cmd
cd backend
.venv\Scripts\python.exe -m pytest -q tests\test_structure_first_m11c1.py tests\test_historical_cavity_protection.py tests\test_independent_baseline_replay.py tests\test_independent_treatment.py
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m ruff format --check .
.venv\Scripts\python.exe -m mypy app
cd ..
backend\.venv\Scripts\python.exe artifacts\catalog-expansion\milestone-11b\m11b2\verify-evidence.py
git diff --check
```
