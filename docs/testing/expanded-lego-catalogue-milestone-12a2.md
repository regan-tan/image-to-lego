# M12A.2: matched real-model packing, incomplete qualification

Eight matched constructions ran against Avocado, Lantern, BoomBox and WaterBottle.
No model produced a complete comparable pair: every packing reported uncovered
target cells, and seven of eight fresh mechanical audits rejected a protected
cavity stud. Lantern R0 alone passed its mechanical audit. Subject exceptions
from historical owners were not transferred. These are observed incomplete
results, not evidence that the longer parts are mechanically incompatible.

| Model | Target cells | R0 covered / missing / excess | R1 covered / missing / excess | Subject R0 -> R1 | Foundation | Total R0 -> R1 | R0 / R1 audit |
| --- | ---: | --- | --- | --- | ---: | --- | --- |
| Avocado | 6,916 | 6,373 / 543 / 5,042 | 6,344 / 572 / 7,091 | 1,324 -> 1,236 | 2 | 1,326 -> 1,238 | cavity / cavity |
| Lantern | 2,453 | 1,927 / 526 / 414 | 1,919 / 534 / 445 | 235 -> 178 | 13 | 248 -> 191 | passed / cavity |
| BoomBox | 8,801 | 7,506 / 1,295 / 6,766 | 7,571 / 1,230 / 7,601 | 1,877 -> 1,785 | 39 | 1,916 -> 1,824 | cavity / cavity |
| WaterBottle | 23,983 | 17,920 / 6,063 / 6,040 | 17,292 / 6,691 / 6,818 | 3,193 -> 3,047 | 129 | 3,322 -> 3,176 | cavity / cavity |

Excess means occupied subject cells outside the adaptive shell/reinforcement
target, within the existing permission mask; it is not an assertion of outside-
permission material. Both arms preserved the saved foundation poses and colours.
R0 total counts match the four historical counts, but source-coloured historical
subject poses were not compared byte-for-byte with the new black subject poses;
this is not an exact historical replay. All R1 assemblies used longer parts.
The raw unqualified total reductions were 6.64%, 22.98%, 4.80% and 4.39% in
table order. They must not be reported as utility passes. WaterBottle R1 exceeds
2,500 by 676 pieces and its audit failed; it did not meet the cap objective.

| Model | Coverage R0 / R1 | Operations R0 / R1 | Packing seconds R0 / R1 |
| --- | --- | --- | --- |
| Avocado | 92.15% / 91.73% | 182,897 / 430,629 | 1.12 / 2.54 |
| Lantern | 78.56% / 78.23% | 74,426 / 148,842 | 0.45 / 0.80 |
| BoomBox | 85.29% / 86.02% | 313,991 / 743,121 | 1.93 / 4.27 |
| WaterBottle | 74.72% / 72.10% | 922,004 / 2,383,812 | 5.65 / 13.74 |

Single-run times are descriptive, not statistical performance evidence. The new
stock increased measured packing work in all four runs. No fidelity metrics,
visual comparisons or downstream artifacts were produced: the matched pairs did
not meet the completion and audit preconditions. In particular, no claim about
fidelity preservation is supported. The frozen utility criteria pass **0 of 4
selected models**; there are **0 complete comparable pairs**, so the conditional
pass rate has denominator zero. Retain the stock experimentally for further
investigation, but these results do not justify a real-model superiority claim.

The ignored `artifacts/catalog-expansion/milestone-12a/m12a2/protocol.json`
records source and input hashes, stock lists, colour policy, limits, criteria and
whole-view camera parameters before construction. Source target masks were
recomputed using the original 32-stud scale and checked against saved masks;
the saved shell, reinforcement, permission, cavity and foundation masks were
reused. The original historical reinforcement was recomputed from each verified
source using the existing shell planner. Each `prepared.json` and `prepared.npz`
was saved before any arm ran. The three eligible models' files were verified
against the M11A corpus seal. WaterBottle's source and recorded mask/pose hashes
matched, but its blocked baseline was not part of that eligible-model seal. It
had no archived source frames; source-derived camera parameters were frozen, but
source frames were not rasterized. Historical strict replay checks were not
modified or bypassed; this is a separate consumer of verified saved inputs.

Each `R0.json`/`R1.json` contains actual poses, identity counts, operations,
coverage and audit failure; `summary.json` records comparability. The independent
validator used the existing cavity mask with an empty exception set, so no
historical subject exception was inherited. Audit failures are preserved without
repair. The 10,000 construction allowance and 2,500 qualification cap remain
separate; no construction was truncated to meet the cap. Interactive browser
rendering remains an M12A.3 checkpoint and was not attempted in this experiment.

The original 29 asset and 156 DAT hashes, and eight expanded source closures and
assets, matched. Of 121 M11A execution-freeze entries, the only differences are
the previously documented intentional changes to `part_coordinates.py`,
`experimental_assembly.py`, and `packing_v8.py`. Historical M11B/M11C evidence
was not changed. New tracked files are `backend/scripts/run_catalogue_12a2.py`,
`backend/tests/test_catalogue_12a2.py`, this report and the architecture-plan
update; earlier uncommitted work and the unrelated untracked file remain.

Windows CMD from repository root (the runner requires a fresh `m12a2` output
path; preserve or move the existing evidence before reproducing):

```cmd
set PYTHONPATH=backend
backend\.venv\Scripts\python.exe backend\scripts\run_catalogue_12a2.py
cd backend
.venv\Scripts\python.exe -m pytest -q tests\test_catalogue_12a2.py tests\test_catalogue_12a1b2_packing.py tests\test_catalogue_12a1b1_mechanics.py tests\test_historical_cavity_protection.py
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
```

Focused tests passed (51), as did Ruff, formatting, strict mypy and
`git diff --check`. Full regression and Docker were not run. The requested
matched fidelity, visual and downstream evaluation remains incomplete.
