# M12C.6A controlled automated selection qualification

**3747b and 98138 passed their synthetic gates with both isolated and combined stock.**
3062b was selected in both arms and improved depth loss, but exceeded the
per-view silhouette regression limit. The other nine identities did not survive
on their corresponding targets. All three negative controls retained their C0
assemblies. Recommend 3747b and 98138 for individually controlled real-model
evaluation in M12C.6B. Keep combined-stock competition in that evaluation,
because 98138 caused an authored fidelity regression on the studded round-plate
target when all candidates competed.

## Checkpoint and scope

Branch `feature/expanded-lego-catalog`, HEAD `36eb79bdfe194e35b3798b6badcdfe1988dcd4fb`,
local upstream ahead/behind `0/0`. The checkpoint replay verified 53 registered
and authored assets, 48 nominal reviews and 47 experimental assembly identities.
It checked the prior 49 assets and their source closures, regenerated the four
M12C.5 assets and replayed 36 historical M12C.2–M12C.4 assembly audits. The four
M12C evidence seals matched all 1,836 recorded files, including the 859-file
M12C.5 seal. The unrelated untracked path was verified through the M12C.5 replay.
The architecture plan and existing reports establish the accepted mechanical
contracts and experiment history. [M12C.5 checkpoint](expanded-lego-catalogue-milestone-12c5.md)

The offline iterative selector requires explicit M12C admission. It uses the
reviewed nominal body triangles for proposals and preserves the independent
transaction audit. New eligibility is restricted to the 12 assembly-qualified
identities in C2. 60474, 3941, 15573 and 50950 remain excluded. The production
fitter, conventional stock, support planner, scoring, contact rules, protection
contracts and geometry tolerances retain their historical implementations.

## Frozen protocol

`protocol.json` SHA-256 is
`066359225f496408d3a3d4e93c7ed048816e3f4e1049272866ff55f6eee363a7`.
It was written before any arm produced a result. It records the frozen starting
poses, independently audited grounding and edges, one fixed region seed per
target, 128-pixel cameras, source mesh and frame hashes, material permissions,
empty cavity and explicit protected-volume masks, stock, colour, work limits and
thresholds. Each `*-source.npz` stores the analytic triangles, permission grid,
and ten camera depth, visible-face and weight arrays. Shapes are ideal polygons,
columns, slabs, studs and an inverted ramp in stud/plate units. Authored LDraw
geometry is used only to measure the output. Black is scoped to existing verified
design-family `ldraw:0` permission. The test defines no real-model inputs.

C0 uses the ten historical default identities in this order `54200, 3039, 3298,
4032, 93606, 24299, 24307, 3037, 93273, 88930`. The saved M12B.2/M12B.3 B2 arm
used nine by omitting 4032, whose manufactured eligibility is checked by the
existing colour gate. Each C1 appends one identity to C0. C2 appends `3070b,
6141, 3062b, 30357, 43722, 43723, 3068b, 3069b, 14769, 3063b, 3747b, 98138`.
The 14 conventional identities and oriented retiling shapes retain their
historical order, recorded in the protocol. [M12B.2](expanded-lego-catalogue-milestone-12b2.md) and [M12B.3](expanded-lego-catalogue-milestone-12b3.md)

Candidate enumeration uses ordinary local anchors and four upright turns.
Every arm has 768 candidates, 1,536 trials, one accepted transaction, a 20-part
cap and a 60-second cooperative search limit. The engine charges validation,
protection and raster work under its existing `Budgets` and supports structured
limits and a bounded incumbent. Across the 84 primary arms the aggregate
ceilings were 64,512 candidates, 129,024 trials, 5,040 search seconds and 84 MB
of candidate diagnostics. The study ran serially, retaining one fixture's ten
128² frames and a single arm's search state at a time.

The gate requires the intended identity to survive, an independent audit, a
single grounded assembly, preserved dependencies, the part cap, at least 5%
local authored gain, at most 1% whole authored loss regression and at most
0.005 IoU loss in each local and whole view. A zero baseline loss cannot
improve, and a zero whole-model baseline requires zero treatment loss. Controls
require identical final poses and all applicable non-regression gates. Each
primary arm ran twice. Exact records matched after excluding phase and elapsed
timings. The initial invocation exposed a guard placed in the support planner
and stopped before emitting an arm record. The guard was moved to the legacy
entry point, and the sealed input, objective and budgets were reused.

## Identity results

Percentages are authored loss reductions versus matched C0. Positive values
mean lower loss. `C1` and `C2` columns show local and whole reductions in that
order. Candidate inventory for arms that changed appears in the last column.
The full per-view absolute values, poses and candidate and trial outcomes are
in `runs/` and `comparisons.json`.

| Identity and target | C0 local / whole mm per ray | C1 local / whole gain | C2 local / whole gain | Outcome |
| --- | ---: | ---: | ---: | --- |
| 3070b, small smooth square | 2.6373 / 1.7765 | 0% / 0% | 0% / 0% | Existing selection policy rejected the tile. |
| 6141, small studded circle | 0.6823 / 0.5506 | 0% / 0% | −315.18% / −270.49% | C1 retained conventional stock. C2 chose 98138 and lost 0.2404 IoU in the worst view. |
| 3062b, narrow studded cylinder | 1.2089 / 0.9464 | +18.17% / +11.50% | +18.17% / +11.50% | Selected in both arms. Worst-view IoU fell 0.0391, failing both gates. |
| 30357, broad round horizontal corner | 2.2226 / 1.8640 | 0% / 0% | +5.40% / +4.89% | Candidate reached stud clearance. C2 selected 3068b with conventional infill. |
| 43722, diagonal in one hand | 3.6063 / 2.4178 | 0% / 0% | +0.99% / +1.23% | Candidate reached stud clearance. C2 selected 6141 with conventional infill. |
| 43723, mirrored diagonal | 3.6063 / 2.4205 | 0% / 0% | +0.99% / +1.24% | Candidate reached stud clearance. C2 selected 6141 with conventional infill. |
| 3068b, broad smooth square | 2.0980 / 1.6303 | 0% / 0% | 0% / 0% | Existing selection policy rejected the tile on its own target. |
| 3069b, narrow smooth strip | 2.9029 / 1.6581 | 0% / 0% | 0% / 0% | Existing selection policy rejected the tile. |
| 14769, broad smooth circular cap | 3.1140 / 2.4074 | 0% / 0% | 0% / 0% | All 16 isolated proposals failed material permission under the frozen footprint. |
| 3063b, rounded vertical wall | 1.9816 / 1.6326 | 0% / 0% | 0% / 0% | Candidate reached stud clearance. Each arm retained the C0 assembly with 54200. |
| 3747b, supported widening | 4.8375 / 4.2997 | +37.42% / +36.38% | +37.42% / +36.38% | **Passed both.** One 3747b over a grounded 3023. |
| 98138, small smooth circular cap | 3.3102 / 2.3180 | +93.10% / +87.51% | +93.10% / +87.51% | **Passed both.** One 98138 over a grounded 3024. |

All 84 final assemblies passed audit. There were 58 region-exhausted searches
and 26 accepted-transaction stops. Maximum candidates and trials per arm were
384 and 606 respectively. No candidate, trial, raster or deadline budget was
exhausted. No separate pose-screening experiment was enabled. Candidate and
nested trial records retain the mechanical and scoring rejections that fired.
Primary runs took about 180 seconds in aggregate including metrics and images,
with a maximum arm duration of 12.15 seconds. Per-arm memory observations from
separate identical-input replay are under `memory/`.

| Control | C0 / C2 local authored mm per ray | C0 / C2 whole authored mm per ray | Final poses |
| --- | ---: | ---: | --- |
| Studded flat | 0.00939 / 0.00939 | 0.00716 / 0.00716 | Two 3022 plates, no replacement. |
| Supported upper plate | 0.00619 / 0.00619 | 0.65727 / 0.65727 | Two 3022 plates and the retained 3024 above. |
| Rectangular studded volume | 0.00526 / 0.00526 | 0.00443 / 0.00443 | Grounded 3022 and 3003, no replacement. |

Local nominal loss fell from 3.9136 to 1.3851 mm/ray on the 3747b fixture,
while authored loss fell from 4.8375 to 3.0275. Occupied nominal microcells fell
from 1,280 to 1,016. On the small smooth circle, 98138 lowered nominal local
loss from 0.7971 to 0.2976 and authored loss from 3.3102 to 0.2284 with 128
occupied microcells in both arms. The count has quarter-cell quantization and
cannot establish surface fidelity. On the studded 6141 target, 98138 lowered
nominal local loss from 3.3128 to 2.8911 while authored loss rose from 0.6823 to
2.8327. The nominal body objective does not score stud surfaces. The authored
visual comparison captures them. Each first-repeat view PNG uses the same
camera for source and assembly silhouettes and a fixed 0–10 mm shared-ray
error scale. Blue and red in the error panel mark missing and excess rays.

## Downstream verification

All four passing arm records supplied their actual final placements for
canonical artifacts, authored specialised viewer meshes, inventory, layer
instruction indices, offline sourcing JSON/CSV, LDraw and authored GLB.
Each model has two placements and two offline-eligible parts. The experimental
artifact yields zero production purchase-ready items. Maximum LDraw vertex
error was `1.43e-14 LDU` and maximum GLB vertex error was `4.59e-9 m`, within the
existing `1e-8 LDU` and `3e-8 m` tolerances. Conventional foundation pieces use
the browser's ordinary rectangular preview path and authored geometry in the
GLB. Frontend checks exercised computed geometry, inventory and instruction
consumers with GLB readback. Interactive WebGL rendering was not measured.

## Limits of the finding

Each identity had one matched synthetic target and one fixed region. The
permission envelope and conventional starts materially constrain results.
In particular, the 14769 result measures rejection within the frozen material
envelope. Partial-body clearance failures establish what the planner did with
these starting studs and supports. The negative dependency control exercises
an existing connected upper placement. Explicit protected volumes and historical
cavities are empty in this experiment and exercised by existing regression
and replay evidence. The source target mask is saved as per-view visibility
rather than a separate target-only three-dimensional quarter-cell mask.
These results establish scoped automatic utility for two fixtures. Further
real-model comparison is needed before broadening any recommendation.

## Reproduction and file inventory

From `backend/`, choose a fresh output path and run the following with the project
Python environment.

```powershell
$experiment = "../artifacts/catalog-expansion/milestone-12c/m12c6a-replay"
python -m scripts.qualify_catalogue_12c6a freeze --output $experiment
python -m scripts.qualify_catalogue_12c6a run --output $experiment
python -m scripts.qualify_catalogue_12c6a compare --output $experiment
python -m scripts.qualify_catalogue_12c6a profile --output $experiment
```

From `frontend/`, set `M12C6A_OUTPUT` to the new absolute `downstream` path and
run `npm run test -- --run src/catalogue12c6a.test.ts`. Then, from `backend/`, set
`PYTHONPATH` to the backend directory and call
`scripts.qualify_catalogue_12b3.source_inventories` with the absolute experiment
path to produce and reconcile sourcing JSON and CSV. Use fresh output paths for
replays. The artifacts tree is Git-ignored by the repository.

The incremental intended source changes comprise two offline reconstruction
modules, the experiment runner and focused backend test, one frontend consumer
test, this report and the architecture plan. The full incremental and cumulative
inventories are under `artifacts/catalog-expansion/milestone-12c/m12c6a/`.
