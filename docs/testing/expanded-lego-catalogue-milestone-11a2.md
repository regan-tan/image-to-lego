# M11A.2: matched independent-source reconstruction evaluation

Nine refinement runs were completed once each on three replay-qualified public models. All reached the 2,268-inspection screening limit and passed independent final mechanical audit with one grounded connected component. These are exploratory partial-corpus results: Avocado and Lantern were preparation-exposed pilots; Boom Box is the additional source. No B/C/D run was repeated, and no eight-model success criterion is met or assessable as a success here.

## Inputs and verification

The pre-treatment `artifacts/catalog-expansion/milestone-11a/m11a2/execution-freeze.json` pins the runner and conversion code, experiment/protocols, corpus seal and three source-frame verification results; the corpus seal pins each original source and saved baseline artifacts. The original seals were retrospective, not independent timestamps. For each source all 20 original source views were independently rerasterized from the pinned source with the saved orthographic cameras and two-plate lift. Depth including invisible `-inf`, visibility, face indices and barycentric weights matched exactly. No saved frame was overwritten. Source and starting pose hashes are in each run record and match M11A.1D.

The runner was compared with M9B: B uses `54200,3039,3298`; C adds `93606,24299,24307`; D uses the same six and `surface` scheduling. All use the same sealed model-specific parts, permissions, protection, foundation and three regional frames, black candidate colour, original support planner and nominal selector. `4032` and `3941` remain excluded. Existing `Budgets`, `DEFAULT_LIMITS`, `CandidateExperiment`, 2,500 cap and ranking constants are unchanged. Each model/arm starts from the original baseline. The first real execution, Avocado B, passed final audit and is retained. The runner now records enumeration, search work and candidate outcomes, audit time/work, connectivity and incomplete/audit-failure states. New focused tests exercise dispatch, interruption handling, exception owner/colour/identity protection, and over-cap result retention. No scheduling or reconstruction logic changed.

## Fidelity and part use

Loss is mean depth error in mm per ray, lower is better. Nominal and authored local/whole values and whole authored missing/excess pixel counts below use the existing frozen evaluator; detailed per-view IoUs, local pixel counts, inventory, exact poses, all candidate records and work counters are in the ignored `summary.json` and individual `result.json` files. A is the saved conventional reference, not a new treatment.

| Model | Arm | Nominal local / whole | Authored local / whole | Whole missing / excess | Parts | Retained specialised | Search / final audit seconds |
| --- | --- | --- | --- | --- | ---: | --- | --- |
| Avocado | A | 4.576073 / 4.376192 | 4.584267 / 4.382740 | 6,682 / 4,516 | 1,326 | none | reference |
| Avocado | B | 4.558196 / 4.373361 | 4.560941 / 4.379157 | 6,712 / 4,462 | 1,330 | 54200 x2 | 46.00 / 9.84 |
| Avocado | C | 4.569606 / 4.375183 | 4.574375 / 4.381102 | 6,704 / 4,484 | 1,327 | 54200 x1 | 28.89 / 9.73 |
| Avocado | D | 4.558196 / 4.373361 | 4.560941 / 4.379157 | 6,712 / 4,462 | 1,330 | 54200 x2 | 43.86 / 8.73 |
| Lantern | A | 7.394246 / 7.239663 | 7.352493 / 7.198291 | 15,508 / 4,658 | 248 | none | reference |
| Lantern | B | 7.394246 / 7.239663 | 7.352493 / 7.198291 | 15,508 / 4,658 | 248 | none | 16.44 / 1.66 |
| Lantern | C | 7.394246 / 7.239663 | 7.352493 / 7.198291 | 15,508 / 4,658 | 248 | none | 17.02 / 1.84 |
| Lantern | D | 7.394246 / 7.239663 | 7.352493 / 7.198291 | 15,508 / 4,658 | 248 | none | 19.97 / 1.64 |
| Boom Box | A | 7.969047 / 4.598214 | 8.079479 / 4.645661 | 17,702 / 11,030 | 1,916 | none | reference |
| Boom Box | B | 7.969047 / 4.598214 | 8.079479 / 4.645661 | 17,702 / 11,030 | 1,916 | none | 21.67 / 12.62 |
| Boom Box | C | 7.948579 / 4.595047 | 8.059726 / 4.642584 | 17,622 / 11,030 | 1,920 | 24299 x1 | 39.48 / 13.14 |
| Boom Box | D | 7.948579 / 4.595047 | 8.059726 / 4.642584 | 17,622 / 11,030 | 1,920 | 24299 x1 | 36.28 / 11.48 |

Avocado B and D retained 54200 at physical grid positions `(22,5,117)` and `(9,5,95)`; C retained the first. Boom Box C and D retained 24299 at `(4,22,59)`. Their rotations, all other placements and transactions are in the results. Avocado B/D accepted two transactions, C one; Boom Box C/D accepted one each; the others accepted none. No 93606 or 24307 survived. Search time includes engine baseline build/refresh but excludes input replay, final audit and metric rendering; process peak working set at search end ranged approximately 469–835 MiB and includes prior loader work. These single-run timings are not benchmarks of a stable production service.

## Paired whole-model authored comparisons

Absolute change is treatment minus reference in mm; relative improvement is `100*(reference-treatment)/reference`, so positive is better. The range and median are over the three completed valid pairs.

| Comparison | Avocado Δ mm / improvement | Lantern Δ mm / improvement | Boom Box Δ mm / improvement | Median; range (%) | Improved / unchanged / regressed |
| --- | --- | --- | --- | --- | --- |
| B vs A | -0.003583 / +0.0817% | 0 / 0% | 0 / 0% | 0%; 0 to +0.0817 | 1 / 2 / 0 |
| C vs B | +0.001945 / -0.0444% | 0 / 0% | -0.003077 / +0.0662% | 0%; -0.0444 to +0.0662 | 1 / 1 / 1 |
| D vs C | -0.001945 / +0.0444% | 0 / 0% | 0 / 0% | 0%; 0 to +0.0444 | 1 / 2 / 0 |

There are zero incomplete treatment runs among these three and three blocked selected sources outside the treated set. No pair exceeded the 2% whole-depth regression or 0.005 maximum per-view silhouette loss bounds; the largest paired per-view IoU decrease was 0.002968 for Avocado C versus B. Against A, no treatment lost authored IoU in any of the 20 views. All nine final audits passed. The 1% median and six-positive-of-eight proposal remains unchanged and is not met: three selected sources are already blocked, so even qualification of both missing architectural sources would leave at most five successes. This observation is not a statistical or perceptual threshold.

Every treatment inspected 2,268 poses, 756 per region. D recorded 378 inspected per identity per model. The existing B/C path records aggregate inspections but not inspected identity, so per-identity inspected counts cannot be recovered reliably and are not fabricated. Initial enumerated domains, planned candidate and mechanically eligible trial counts by identity, per-view IoUs, accepted poses, validation/raster work and termination are in the machine records. For D, ranking face comparisons were 1,523,184 (Avocado), 551,472 (Lantern) and 1,212,432 (Boom Box). Search validation work ranged 0.64–4.61 million and raster work 5.1–43.9 million. These observations are within the frozen limits.

## Visuals and assessment

The ignored `m11a2/{model}-visuals/` directories contain source, A/B/C/D authored-mesh depth renderings and 20 mm-saturation error maps in the same fixed whole-front view and all three frozen regional front views. The images label surviving specialised part counts; exact identities and poses are above and in the records. The displays are depth-shaded orthographic comparisons, not colour photographs. In the whole-front Avocado comparison the arms are visually very similar at the supplied display scale; small differences cannot be claimed perceptually meaningful without a separate human study. Inspect the other model/region images alongside numerical results.

Original B improved Avocado by 0.0817% and left the other two unchanged. Expanded C improved Boom Box by 0.0662% versus B while slightly worsening Avocado and leaving Lantern unchanged. Surface-aware D recovered Avocado's B result relative to C and changed neither other result. A 24299 was actually retained on Boom Box; these observations establish limited opportunities, not broad generalisation. The observed search and audit costs are substantial relative to these tiny whole-model changes, though one run per configuration is insufficient for robust runtime conclusions.

The underlying packing covered 92.15%, 78.56% and 85.29% of the adaptive shell/reinforcement target cells on Avocado, Lantern and Boom Box respectively, with the remaining cells and substantial excess occupancy reported in M11A.1D. These are centre-occupancy diagnostics, not direct perceptual scores. Two selected sources failed to provide foundation ground contacts and one exceeded the 2,500-part qualification cap. They constrain applicability of this protocol, not the possibility of LEGO reconstruction generally.

Further tuning of local replacement on these three exposed outcomes risks overfitting and is not justified by the measured gains alone. A separately reviewed, bounded joint surface-and-structure prototype is a reasonable hypothesis to investigate because initial coverage, foundation and connectivity restrict available local replacements; this experiment does not prove such a prototype will perform better. No alternative was implemented here.

## Verification and reproduction

129 focused tests passed, including integration dispatch and interruption, historical mechanics and scheduling tests. Ruff, Ruff formatting (392 files), strict mypy (171 app files), all 29 authored JSON and 156 DAT snapshot hashes, and `git diff --check` passed. No full regression, Docker build, paid provider or cloud service was used. Exact Windows CMD commands below create fresh outputs; B/C/D commands are actual treatment executions and should not be repeated merely to seek improved outcomes.

```cmd
set PYTHONPATH=backend
backend\.venv\Scripts\python.exe backend\scripts\verify_independent_source_frames.py artifacts\catalog-expansion\milestone-11a\m11a1d-corpus-seal.json artifacts\catalog-expansion\milestone-11a\m11a2\frames-NEW
backend\.venv\Scripts\python.exe backend\scripts\run_independent_treatment.py artifacts\catalog-expansion\milestone-11a\m11a1d-experiment-v2.json avocado B artifacts\catalog-expansion\milestone-11a\m11a2\avocado-B-NEW
backend\.venv\Scripts\python.exe backend\scripts\visualize_independent_treatments.py artifacts\catalog-expansion\milestone-11a\m11a1d-corpus-seal.json artifacts\catalog-expansion\milestone-11a\m11a2 avocado artifacts\catalog-expansion\milestone-11a\m11a2\avocado-visuals-NEW
cd backend
.venv\Scripts\python.exe -m pytest -q tests\test_independent_treatment.py tests\test_independent_baseline_preparation.py tests\test_independent_baseline_replay.py tests\test_independent_source_preflight.py tests\test_catalogue_6ap2_baseline.py tests\test_catalogue_6ap2_pilot.py tests\test_catalogue_9b_protocol.py tests\test_iterative_reconstruction.py tests\test_surface_prioritisation.py
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
cd ..
backend\.venv\Scripts\python.exe -c "import json,hashlib,pathlib; d=json.loads(pathlib.Path('artifacts/catalog-expansion/milestone-9a/m9a2-fixture/source-hashes.json').read_text()); bad=[e['path'] for e in d['files'] if not pathlib.Path(e['path']).is_file() or hashlib.sha256(pathlib.Path(e['path']).read_bytes()).hexdigest()!=e['sha256']]; print(len(d['files']),bad); assert not bad"
git diff --check
```

For the other intended arms substitute the frozen model ID (`avocado`, `lantern`, `BoomBox`) and `B`, `C` or `D` with a new output directory. Existing results and original preparation evidence must not be overwritten.

Cumulative intended staging list, if later requested:

```cmd
git add docs/architecture/expanded-lego-catalogue-plan.md docs/testing/expanded-lego-catalogue-milestone-11a1.md docs/testing/expanded-lego-catalogue-milestone-11a2.md
git add backend/scripts/preflight_independent_sources.py backend/scripts/prepare_independent_baseline.py backend/scripts/replay_independent_baseline.py backend/scripts/run_independent_treatment.py backend/scripts/verify_independent_source_frames.py backend/scripts/visualize_independent_treatments.py
git add backend/tests/test_independent_source_preflight.py backend/tests/test_independent_baseline_preparation.py backend/tests/test_independent_baseline_replay.py backend/tests/test_independent_treatment.py
```

Ignored source models, results and images and the unrelated pre-existing untracked file are excluded. No staging, commit or deployment was performed.

Visual inspection of the frozen whole-front views also shows that the Lantern conventional assembly omits much of the projecting arm and hanging lamp, and the Boom Box assembly omits much of the handle. Those omissions remain visible across all four arms at this viewing scale. This is a qualitative observation of the shown orthographic views, not a physical-buildability or perceptual-study result. The execution-freeze recheck matched all 121 pinned files after the runs.
