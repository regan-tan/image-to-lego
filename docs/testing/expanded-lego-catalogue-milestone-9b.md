# M9B: matched expanded-stock real-model evaluation

Seven of eight intended runs produced independently audited assemblies. The
Duck curved-only arm reached the unchanged cooperative deadline before an
auditable state existed; it is **incomplete**, not a negative fidelity result.
It was not rerun. Both controls exactly reproduced their saved B1 placements,
transactions, metrics, candidate records and deterministic work counters.

The combined stock raised Duck whole-model authored loss by 0.003023 mm
(0.0672%) versus its B1 control. It reduced Mansion loss by 0.001822 mm
(0.0373%). Mansion's wedge-only arm reduced loss by 0.002254 mm (0.0462%)
with six additional parts. These are small changes, observed on two models and
one operational run per arm; no broad generalisation or physical buildability
is established. Both wedge identities were selected on Mansion, and 24307 was
selected on Duck. No 93606 survived any completed arm.

## Frozen protocol and control verification

The original locked Duck and Mansion source files and placements were used in
every arm. Their source SHA-256 values are respectively
`77093bb7325d2024bd60a4828510746d53f6b38ba8f9425f30d41cb43f11379e` and
`d1a9618613f251d528eccc12f99460f9a64c39e83b8b9267e2c4a2b923919510`;
locked pose hashes are
`bcde8aa2db77df57f65dc103f299d32d73ea40709ea6aa2bc1352986805fd496` and
`12544c67726f9e99c1e2a7e38cf0013ebcd1400a3c78ad88747b29d878a6d25e`.
Counts are 1,975 and 1,330. The freeze SHA-256 is
`0e54eb76f77bf37bb36ed635fcb9b7291307f8b65e1ac03d4f94bb8c04f76256`.
The existing loader checked frozen source, ordered poses, mask and protocol
hashes, historical-cavity registry, foundation, baseline audit, camera and
source-depth hashes, and the frozen 256 mm width and frame metadata. It uses
the original retained colours, permission and protection masks. No assembly
was regenerated or replaced with the improved B1 result.

Each treatment uses B1 material-aware generation with 2,268 cumulative
inspections, 756 per region, 96 planned candidates per region, 768 global
candidates, 1,536 trials, eight transactions, 20 million validation work,
200 million raster work, a 2,500-part cap and a 120-second cooperative
deadline. All other defaults, frozen regions, frames, scoring, ordering,
mechanics and protection remain as in M6A.3B. Black is the only new-candidate
colour. `4032` is yellow-only and `3941` has no verified colour, so neither is
admitted. The arm sets are A = 54200/3039/3298; B = A + 93606; C = A +
24299/24307; D = A + 93606/24299/24307.

Fresh A controls matched the saved Duck and Mansion B1 results in ordered final
poses, inventory, transactions, nominal and authored metrics, candidates,
rejection counters, final audit and work counters. Their starting metrics also
exactly match the saved B0 metrics. Every completed treatment's baseline hashes
and starting metrics also match its A control. Only runtime/resource measurements were
excluded from this equality. All seven completed arms stopped at the screening
limit and received a fresh independent final audit with one connected grounded
component. Inherited historical cavity exceptions remain scoped to the original
registry; the audit rejects new material, collision, protection, support and
dependency violations under that contract. It does not evaluate physical clutch,
stability or insertion feasibility.

## Results

Losses are frozen-frame aggregate mean depth errors in millimetres. Local uses
the 15 fixed regional views and whole uses five fixed whole-model views. A lower
value is better. `Δ A` and `Δ B0` are authored whole-model differences, followed
by percentage relative to that reference; negative means improvement. Missing
and excess counts are aggregate authored pixels, local then whole. Per-view
values, IoUs, all transactions and detailed counters are retained in the
ignored `summary.json` and individual `result.json` files.

| Model / arm | Start → final | Transactions | Nominal local / whole | Authored local / whole | Δ A mm (%) | Δ B0 mm (%) | Missing / excess local; whole |
| --- | ---: | ---: | --- | --- | --- | --- | --- |
| Duck A | 1975 → 1979 | 2 | 3.906069 / 4.404031 | 3.933239 / 4.497491 | 0 | -0.003506 (-0.0779%) | 5798 / 2907; 8142 / 6464 |
| Duck B | 1975 → unknown | unknown | incomplete | incomplete | — | — | — |
| Duck C | 1975 → 1978 | 1 | 3.926754 / 4.406835 | 3.954404 / 4.500514 | +0.003023 (+0.0672%) | -0.000483 (-0.0107%) | 5810 / 2939; 8148 / 6464 |
| Duck D | 1975 → 1978 | 1 | 3.926754 / 4.406835 | 3.954404 / 4.500514 | +0.003023 (+0.0672%) | -0.000483 (-0.0107%) | 5810 / 2939; 8148 / 6464 |
| Mansion A | 1330 → 1330 | 0 | 5.824624 / 4.841165 | 5.834210 / 4.878691 | 0 | 0 | 22869 / 5426; 12035 / 22393 |
| Mansion B | 1330 → 1330 | 0 | 5.824624 / 4.841165 | 5.834210 / 4.878691 | 0 | 0 | 22869 / 5426; 12035 / 22393 |
| Mansion C | 1330 → 1336 | 2 | 5.796709 / 4.838902 | 5.806340 / 4.876436 | -0.002254 (-0.0462%) | -0.002254 (-0.0462%) | 22869 / 5426; 12035 / 22393 |
| Mansion D | 1330 → 1333 | 1 | 5.798719 / 4.839337 | 5.808346 / 4.876869 | -0.001822 (-0.0373%) | -0.001822 (-0.0373%) | 22869 / 5426; 12035 / 22393 |

The saved Duck B0 authored local/whole means are 3.955520461/4.500997014;
Mansion's are 5.834209765/4.878690799. Exact saved B1 authored means are
3.933238906947043/4.497490906290453 for Duck and
5.834209764586798/4.8786907991068755 for Mansion.

Whole authored IoU, in front/side/rear/top/opposite-side order:

| Model / arm | Five whole-view IoUs |
| --- | --- |
| Duck A | 0.945790 / 0.951642 / 0.945790 / 0.971279 / 0.951642 |
| Duck B | incomplete |
| Duck C, D | 0.945790 / 0.951573 / 0.945790 / 0.971279 / 0.951573 |
| Mansion A, B, C, D | 0.937058 / 0.903785 / 0.937058 / 0.841908 / 0.903785 |

The largest loss in any of the 20 authored IoUs versus A was 0.0012501 for
Duck C/D and zero for completed Mansion arms, below the frozen 0.005 limit.
All completed arms also stayed within the 2% whole-depth regression bound.
The separate two-of-four principal-case continuation criterion is not met:
only Duck and Mansion are evaluable here, and the observed Mansion gain is
small. Bust and synthetic cylinder remain outside the existing pilot cap or
compatibility contract; neither was evaluated. The frozen pilot has no common
coarse occupancy metric for these final assemblies, so none is invented here.

## Candidate ablation and cost

Each region's initial unique generated domain contained 252 poses each for
54200 and 3039, 260 for 3298, 268 for 93606 when enabled, and 252 per wedge
when enabled. These are enumerated domains, not counts inspected or feasible.
The engine records aggregate inspections and complete planned-candidate rows;
it does not record inspected screening identities. Feasible counts below are
mechanically eligible **trials**, not distinct poses or accepted transactions.

| Model / arm | Planned by identity (`ID: count`) | Eligible trials by identity | Search / audit s; peak MiB | Validation / raster work |
| --- | --- | --- | --- | --- |
| Duck A | 54200:164, 3039:83, 3298:41 | 28, 35, 12 | 62.328 / 11.109; 637.6 | 8033312 / 59260404 |
| Duck B | incomplete; no counters saved before runner returned | unknown | deadline; audit not performed | unknown |
| Duck C | 54200:85, 3039:46, 3298:23, 24299:59, 24307:58 | 20, 14, 3, 6, 5 | 50.141 / 11.828; 635.5 | 5466578 / 36425872 |
| Duck D | 54200:62, 3039:27, 3298:13, 93606:15, 24299:42, 24307:42 | 20, 11, 2, 0, 4, 4 | 43.750 / 11.750; 623.2 | 4975799 / 33786784 |
| Mansion A | 54200:152, 3039:12, 3298:4 | 16, 0, 0 | 18.421 / 8.860; 580.7 | 2095651 / 15492340 |
| Mansion B | 54200:149, 3039:12, 3298:4, 93606:3 | 13, 0, 0, 0 | 20.672 / 9.203; 579.7 | 2073502 / 13384852 |
| Mansion C | 54200:110, 3039:12, 3298:4, 24299:20, 24307:20 | 8, 0, 0, 5, 5 | 46.969 / 9.937; 599.1 | 4385252 / 31532774 |
| Mansion D | 54200:68, 3039:12, 3298:4, 93606:3, 24299:16, 24307:16 | 4, 0, 0, 0, 4, 4 | 32.141 / 10.156; 598.6 | 2953711 / 21423730 |

Every completed arm consumed all 2,268 logical inspections and stopped at the
screening limit. Planned original candidates decreased when wedge identities
were added; because accepted edits change later state and screening shares,
these totals do not isolate a pure per-identity displacement rate. Among
planned Duck C wedges, 47 each failed stud clearance; in Mansion C, 15 each did.
93606's three planned Mansion B/D candidates failed protected-cavity stud
volume; Duck D's 15 failed support reachability or protected-cavity stud volume.
Detailed per-identity rejection records and work counters are in each result.
Peak working set is process peak, including setup/evaluation; search and audit
times are separate measured intervals, not controlled performance benchmarks.

Surviving new poses, all black:

- Duck A: 3039 at `(0,27,22)` / 180° and `(16,11,20)` / 90°.
- Duck C and D: 24307 at `(16,11,19)` / 270°; the two A slopes did not survive.
- Mansion C: 24299 at `(1,15,16)` / 0° and 24307 at `(29,16,39)` / 0°.
- Mansion D: 24307 at `(29,16,39)` / 0°. Mansion A and B accepted nothing.

The curved-only Duck failure occurred after input qualification, during the
bounded reconstruction before an auditable state was produced. Its initial
domain and baseline are retained in `duck-b/manifest.json`, and the deadline
outcome in `duck-b/incomplete.json`; the original runner version did not save
partial counters for this failure. Later runner failures record those counters.
It would be misleading to infer a curved-stock result from Duck D.

## Visual evidence and interpretation

Ignored `duck-visual/` and `mansion-visual/` each contain `whole-front.png` and
`region-2-front.png`, using the pre-existing whole and region-2 front cameras,
source depth and actual authored final assemblies. Each has source and A/B/C/D
columns, a shared depth scale, and a 20 mm-saturated depth-error row. Duck B is
explicitly blank and labelled incomplete. These are frozen-view comparisons,
not physical models or fabricated improvements. Full per-view quantitative
metrics remain authoritative; region 2 was chosen before seeing results.

The wedge family merits further controlled evaluation because it produced real
selected placements, but Mansion's 0.0462% whole-model improvement is small and
Duck regressed relative to its stronger B1 result. No completed arm selected a
curve; Mansion's curved-only run was unchanged and Duck's was incomplete.
Do not prioritise another catalogue expansion based on these two models alone:
first resolve the missing curved-only comparison under a separately agreed
repeat protocol and evaluate independent eligible cases. Do not interpret
screening-limited outcomes as proof that no useful candidate exists.

## Verification and reproduction

All 29 authored JSON and 156 DAT hashes matched the M9A.2 snapshot. No new
assets, colours, production routing or fitting eligibility were introduced.
The focused selection passed **164 tests**. Ruff, format check, strict mypy
and `git diff --check` passed. No full regression, Docker build, cloud service or
paid provider was run. All inputs, generated frames and results stay local and
ignored under `artifacts/catalog-expansion/milestone-9b/`.

The M9B additions are `backend/scripts/run_catalogue_milestone_9b.py`,
`backend/scripts/visualize_catalogue_milestone_9b.py`,
`backend/scripts/summarize_catalogue_milestone_9b.py`,
`backend/tests/test_catalogue_9b_protocol.py`, this report and the status update
in `docs/architecture/expanded-lego-catalogue-plan.md`. The M8A/M9A staging
boundaries in the M9A report remain unchanged; the architecture file is shared
and must be reviewed as a combined change.

From Windows CMD in `backend`, use a fresh ignored root named `NEW-9b`. Run
the two controls first and compare them with the saved B1 files before running
treatments. The explicit arms below are sequential and use their original
120-second limit. An incomplete result is not an invitation to rerun an arm
until it produces a preferred outcome.

```cmd
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a3b --model duck --arm B1 --output ..\artifacts\catalog-expansion\NEW-9b\duck-a
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a3b --model mansion --arm B1 --output ..\artifacts\catalog-expansion\NEW-9b\mansion-a
```

Compare each control's `result` stop, work, nominal loss, transactions,
candidates and final placements, along with before/after metrics and final audit,
against `milestone-6a3b/duck-b1-01/result.json` and
`milestone-6a3b/mansion-b1-01/result.json`. Stop if they do not match. Then:

```cmd
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_9b --model duck --arm B --output ..\artifacts\catalog-expansion\NEW-9b\duck-b
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_9b --model duck --arm C --output ..\artifacts\catalog-expansion\NEW-9b\duck-c
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_9b --model duck --arm D --output ..\artifacts\catalog-expansion\NEW-9b\duck-d
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_9b --model mansion --arm B --output ..\artifacts\catalog-expansion\NEW-9b\mansion-b
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_9b --model mansion --arm C --output ..\artifacts\catalog-expansion\NEW-9b\mansion-c
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_9b --model mansion --arm D --output ..\artifacts\catalog-expansion\NEW-9b\mansion-d
.venv\Scripts\python.exe -m scripts.summarize_catalogue_milestone_9b ..\artifacts\catalog-expansion\NEW-9b ..\artifacts\catalog-expansion\NEW-9b\summary.json
.venv\Scripts\python.exe -m scripts.visualize_catalogue_milestone_9b --model duck --results ..\artifacts\catalog-expansion\NEW-9b --output ..\artifacts\catalog-expansion\NEW-9b\duck-visual
.venv\Scripts\python.exe -m scripts.visualize_catalogue_milestone_9b --model mansion --results ..\artifacts\catalog-expansion\NEW-9b --output ..\artifacts\catalog-expansion\NEW-9b\mansion-visual
.venv\Scripts\python.exe -m pytest -q tests\test_catalogue_9b_protocol.py tests\test_catalogue_6ap2_baseline.py tests\test_catalogue_6ap2_pilot.py tests\test_catalogue_8a_depth.py tests\test_iterative_reconstruction.py tests\test_specialised_reconstruction.py tests\test_part_catalogue.py tests\test_catalogue_9a_sources.py
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
cd ..
git diff --check
```

For the M9A.2 asset/DAT snapshot command, see the M9A.4A section of the M9A
report. The summary script records control field equality and B0 comparison;
it does not relax the explicit requirement to verify the controls before
treatment execution.

M9B staging selection for human review only; not executed:

```cmd
git add backend/scripts/run_catalogue_milestone_9b.py backend/scripts/visualize_catalogue_milestone_9b.py backend/scripts/summarize_catalogue_milestone_9b.py backend/tests/test_catalogue_9b_protocol.py docs/testing/expanded-lego-catalogue-milestone-9b.md docs/architecture/expanded-lego-catalogue-plan.md
```

Ignored inputs, images, benchmark outputs and the unrelated pre-existing
untracked file are not included. No staging or commit was performed.
