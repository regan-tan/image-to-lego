# M12A.2B: protection-aware conventional packing

The opt-in candidate check prevented the demonstrated cavity-stud violations;
all eight corrected assemblies passed the independent mechanical audit with one
grounded component and unchanged frozen foundations. The packer terminated
normally with residual uncovered target cells in every arm. This is distinct
from complete target coverage. No historical exception was transferred and no
mask, scoring rule, production default or part cap changed.

The authoritative predicate is `experimental_assembly.permissions`: it checks
body coverage and each stud-box microcell against `HistoricalProtection` and
allows an exception only for the exact original owner and pose. In the original
Lantern R1, subject owner 9 was 3007 at `(4,3,3)`, rotation 0; stud 4 at
`(6.5,3.5,6)` intersected protected microcell `(24,12,24)`. Original Avocado
R0 also failed on historical 3020 at `(13,6,5)`, stud 6, microcell `(64,24,24)`;
the problem was not exclusive to longer stock. The frozen foundations passed a
separate audit without exceptions. The full representative box coordinates are
in ignored `m12a2b/diagnosis.json`.

The packer now offers an optional candidate predicate. The offline checker uses
a sound early rejection for coarse cavity cells occupied by a rectangular body
or its stud centres; every survivor is passed to the existing authoritative
geometry and permission predicates. Candidate work and protection queries are
bounded by the existing `Budgets` deadline and validation/protection limits.
Budget exhaustion returns a distinct `candidate protection limit`; defaults and
candidate scoring/order are unchanged. No new subject receives an exception.

| Model | R0-P subject + foundation = total | R1-P subject + foundation = total | Target covered R0/R1 | Missing R0/R1 | Excess R0/R1 | Cavity-stud candidate rejections R0/R1 | Audit |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Lantern | 235 + 13 = 248 | 208 + 13 = 221 | 1,927 / 1,914 of 2,453 | 526 / 539 | 414 / 411 | 63 / 104 | both pass |
| Avocado | 1,321 + 2 = 1,323 | 1,197 + 2 = 1,199 | 6,367 / 6,348 of 6,916 | 549 / 568 | 4,784 / 6,586 | 449 / 504 | both pass |
| BoomBox | 1,803 + 39 = 1,842 | 1,622 + 39 = 1,661 | 7,218 / 7,240 of 8,801 | 1,583 / 1,561 | 6,202 / 6,974 | 1,609 / 2,134 | both pass |
| WaterBottle | 3,140 + 129 = 3,269 | 2,742 + 129 = 2,871 | 17,537 / 16,145 of 23,983 | 6,446 / 7,838 | 5,992 / 6,093 | 464 / 892 | both pass; both over cap |

Excess denotes occupied subject cells outside the target, within permission.
The observed total reductions are 10.89%, 9.37%, 9.83%, and 12.18% respectively.
WaterBottle R1 is 371 parts over the 2,500 cap and its target coverage drops
5.80 percentage points; its specific objective fails. Packing operations R0/R1
were 74,426/156,882, 183,981/422,351, 335,939/791,439 and 955,346/2,608,563.
Packing seconds were 5.02/4.79, 30.38/37.28, 27.08/35.61 and 47.71/56.89.
These single runs are not statistically robust performance measurements. Peak
memory and separate audit runtime were not captured. Complete identity counts,
poses, rejection categories and protection work counters are in each saved arm.

| Model | Nominal pooled depth loss R0/R1 mm | Authored pooled depth loss R0/R1 mm | Largest authored IoU drop | Frozen utility gate |
| --- | --- | --- | --- | --- |
| Lantern | 7.2397 / 7.3063 | 7.1983 / 7.2667 | 0.01237 | fail: IoU |
| Avocado | 4.3654 / 4.3466 | 4.3718 / 4.3532 | 0.00709 | fail: IoU |
| BoomBox | 4.4750 / 4.4753 | 4.5237 / 4.5246 | 0.00242 | pass |
| WaterBottle | not evaluated | not evaluated | not evaluated | fail: cap and coverage |

WaterBottle's fixed-camera fidelity and visual evaluation remain unfinished;
it is independently audited but not qualified, and no fidelity claim is made.
For the three evaluated pairs, authored IoU R0 -> R1 in front, side, rear, top,
opposite-side order was: Lantern `.66915 -> .66007`, `.86685 -> .86533`,
`.66915 -> .66007`, `.64446 -> .63209`, `.86685 -> .86533`; Avocado
`.96044 -> .96576`, `.94057 -> .93348`, `.96044 -> .96576`, `.94749 -> .94762`,
`.94057 -> .93348`; BoomBox `.90766 -> .90524`, `.94833 -> .94603`,
`.90766 -> .90524`, `.96781 -> .96791`, `.94833 -> .94603`. Exact per-view
loss, missing/excess pixels and full precision are saved in the fidelity JSONs.
The frozen criteria pass **1 of 4 selected models** and **1 of 3 fully evaluated
qualified pairs**. Exact coverage preservation fails for all three. These are
previously exposed development models, not evidence of general superiority.

The separately frozen protocol and all actual results are under ignored
`artifacts/catalog-expansion/milestone-12a/m12a2b/`. PNGs show source silhouette,
authored result and fixed-colour missing/excess silhouette maps; these are not
shaded or depth-error images. Lantern, Avocado and BoomBox have canonical, LDraw
and GLB outputs; downstream inventory/instruction reconciliation and WaterBottle
fidelity remain outstanding. No interactive browser verification was attempted.
Original M12A.2 evidence was hash-checked and preserved.

The original 29 authored assets and 156 DAT files, and the eight added source
closures/assets, match their recorded hashes. Of 121 M11A execution-freeze files,
only the prior intentional changes to `part_coordinates.py` and
`experimental_assembly.py`, and the extended `packing_v8.py`, differ. The latter's
historical SHA-256 is `df4fb6cae695d1ecc1429c206234cf268035ba234a3ca229535d05bf64353612`;
its current SHA-256 is `78304a010d8cd6c1319cae5881077364f5739ff7ddcf745e7528388ccff9c5bf`.
The original M12A.2 and M11B/M11C evidence was not overwritten.

Changed files: `backend/app/conversion/packing_v8.py`, new
`backend/app/conversion/candidate_protection.py`,
`backend/scripts/run_catalogue_12a2b.py`, `backend/scripts/evaluate_catalogue_12a2b.py`,
`backend/tests/test_catalogue_12a2b_protection.py`, this report and the
architecture plan. Earlier uncommitted changes remain. The script refuses to
overwrite saved arm results.

Windows CMD from repository root (the original output directory must be absent;
preserve it and use a separate workspace for a full reproduction):

```cmd
set PYTHONPATH=backend
backend\.venv\Scripts\python.exe backend\scripts\run_catalogue_12a2b.py
backend\.venv\Scripts\python.exe backend\scripts\evaluate_catalogue_12a2b.py lantern
backend\.venv\Scripts\python.exe backend\scripts\run_catalogue_12a2b.py avocado BoomBox WaterBottle
backend\.venv\Scripts\python.exe backend\scripts\evaluate_catalogue_12a2b.py avocado
backend\.venv\Scripts\python.exe backend\scripts\evaluate_catalogue_12a2b.py BoomBox
cd backend
.venv\Scripts\python.exe -m pytest -q tests\test_catalogue_12a2b_protection.py tests\test_catalogue_12a1b2_packing.py tests\test_catalogue_12a1b1_mechanics.py tests\test_historical_cavity_protection.py tests\test_v812_adaptive.py tests\test_v815_construction.py
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
```

Focused tests passed (75); Ruff, formatting, strict mypy and `git diff --check`
passed. No full backend regression, Docker, paid service or cloud call was run.
