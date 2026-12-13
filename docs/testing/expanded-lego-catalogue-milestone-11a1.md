# M11A.1: independent corpus preparation — blocked inputs

At checkpoint `410f0e28a4a64f090c1d5c0178fae02b1ff94ca5`, the inspected source locations contain **zero demonstrated independent real models**. No model was selected, no baseline was generated, no assembly was qualified and no treatment was run. This is a partial preparation, not an eight-model benchmark or an execution-ready freeze. The ignored `artifacts/catalog-expansion/milestone-11a/` contains the local source inventory, its reproduction script and a proposed experiment manifest. The source inventory records measured hashes, dimensions, topology, materials and component triangle counts; measurements use the existing loader at 32 studs, not a claim that these excluded sources are eligible.

## Source and exposure assessment

| Source | SHA-256 | Assessment |
| --- | --- | --- |
| `artifacts/m7b-corpus/model (duck).glb` | `77093bb7325d2024bd60a4828510746d53f6b38ba8f9425f30d41cb43f11379e` | Exclude: repeated B1/M9B/M10A development and evaluation; organic. |
| `artifacts/m7b-corpus/model (mansion).glb` | `d1a9618613f251d528eccc12f99460f9a64c39e83b8b9267e2c4a2b923919510` | Exclude: repeated B1/M9B/M10A development and evaluation; architectural. |
| `artifacts/m7b-corpus/model (realistic man).glb` | `0891024ef635f797e83f6c99569714e12fad9c23722e69140c3b1720e6088bce` | Exclude: prior M7B–M13 reconstruction and optimisation results informed the experimental direction; complex figure. |
| `artifacts/v8/synthetic-cylinder.glb` | `d25f8e3e3c1d0fa604a3e312a60a8331a07b0da1cd537de1e2697d12a31f4ec6` | Exclude: previously evaluated synthetic fixture. |
| Previously documented private `sam_altman.glb` input | `498b297b44ba6b4fce1547454290be06d2cd6ea977e46c266ba2c7d4f00f4456` | Exclude: extensively evaluated bust, including V8.15–V8.18. |

The three M7B inputs are application image-to-3D outputs, marked private local evaluation only in their manifest; no separate licence is recorded. The bust is a private frozen GLB, with licence unspecified. The cylinder is an offline synthetic source. The five source hashes are distinct; that only excludes byte-identical duplicates among these five, not geometry-equivalent variants. V8 output GLBs are assemblies, visual proxies or test fixtures rather than independent source objects, and the bust resolution variants refer to the same source. No exhaustive geometric-equivalence proof was attempted. The source inspection was restricted to the named corpus, V8 input/manifest records and the explicitly documented bust path; it does not establish that no other files exist elsewhere.

Eight source slots remain missing: two organic, two architectural, two manufactured and two complex-topology objects. Supply original local GLB meshes with known provenance, licence/permission, up axis, colour/material metadata, and a documented history showing their reconstructions did not inform these mechanisms or their parameters. Supply distinct objects, not variants, duplicates, rescalings, synthetic fixtures or prior development models. External acquisition is not authorised here. Independent eligibility and category assignment require source-level review; baseline failure must remain recorded and must not trigger quality-based replacement.

## Historical baseline and remaining freeze work

B1 consumes the archived V8.18 locked conventional assembly, not a newly generated B1 assembly. `scripts/v818_benchmark.py` constructs it with `pack_volume(..., volume_first=True)` against adaptive shell/reinforcement and permission masks, plans the foundation, then replays packing with the foundation deducted from the construction cap. V8.18 transfer inputs used 32 studs = 256 mm along the oriented **first horizontal width axis**, not the maximum extent. `prepare_source` maps the declared up axis into canonical Z, shifts the minimum to zero and uses 8 x 8 x 3.2 mm cells. Duck and Mansion used Y-up. Source colour is enabled and retained; foundation is two plates high. Frozen positions, masks and source identities are then checked by `run_catalogue_milestone_6ap2_baseline.py` and `run_catalogue_milestone_6ap2_pilot.py`.

Crucially V8.18 constructed these transfer assemblies with a **10,000 combined-part cap**; the later M6AC/B1 qualification used **2,500**. Direct construction with a 2,500 cap is not demonstrated equivalent. A new protocol must reproduce the historical construction and then independently reject over-cap or invalid assemblies, without trimming, before any treatment. The historical source-specific cavity exception registry is tied to exact inherited stud memberships; it cannot be granted wholesale to a new source. The existing input loader, expected counts, frozen masks, camera archives and three seeds are hard-coded to Duck and Mansion. V8.18 has deterministic `ray_priority` and `choose_sites` based on source depth deficits, adaptive shell, feature scores and coordinate tie-breaking. Its optional graph can filter by retained witnesses, it selects missing cells only, and its development/fresh cohort and exclusion rules do not by themselves reproduce the three pilot excess seeds. A source-independent baseline runner, source-specific protection policy and a reviewed, tested region rule for this benchmark remain unfinished; no region rule is frozen here. Do not reuse their old seeds, exception records or improved placements for new sources.

Proposed pre-treatment selection: assign each independently reviewed distinct source one primary category from its geometry and provenance, before baseline or treatment evaluation. Within each category sort eligible source SHA-256 values lexicographically and select the first two. Document duplicate and uncertain exposure review, category rationale, and each selected source's hash before baseline execution. This selection rule is provisional until the missing sources and their category assignments are reviewed. Do not choose based on refinement results or replace a selected baseline failure based on quality.

## Proposed matched evaluation (not executed)

Use A conventional only; B original B1 (`54200`, `3039`, `3298`); C B1 plus `93606`, `24299`, `24307`; D the same six with M10A `surface` scheduling. The same ordered baseline, source, permissions, protection, three regions and frozen source frames must be used across arms. Retain existing colours; new candidates are black only. Exclude `4032` and `3941`; keep the original support planner and nominal selector. No support-aware planner or authored selector. The historical three regions use five 160-pixel regional orthographic views and five 400-pixel whole views; seed selection for new models remains unresolved. Use reviewed authored assets and offsets.

M9B/M10A specify 2,268 cumulative inspections (756 per region), 96 candidates per region invocation, 768 global candidates, 1,536 trials, eight transactions, 20 million validation work, 200 million raster work, 2,500 parts and a 120-second cooperative deadline. Other `Budgets`, `Limits` and S2 comparison caps remain exactly as in code; these values are not permission to increase any bound. Final independent audit is mandatory.

Primary outcome is whole-model authored depth loss, lower being better. Report per-model absolute and relative paired changes for B–A, C–B, D–C; local/whole nominal and authored loss, silhouette IoU, missing/excess pixels, actual identities, parts, audit and cost. Report medians, ranges, improved/unchanged/regressed counts and blocked/incomplete cases, plus category breakdown with small-sample caveats. Retain the 2% whole-depth and 0.005 silhouette non-regression bounds. The historical two-of-four continuation criterion remains historical. The proposed separate engineering threshold is median relative improvement of at least 1%, positive improvement on at least six of eight intended models, no completed treatment beyond either bound, and independent audit of every successful treatment. It is not a validated perceptual or statistical threshold. Blocked and incomplete cases are not successes, and the eight-model criterion cannot be claimed on a partial corpus. Do not tune on this corpus after seeing outcomes.

## Verification and reproduction

At the repository root, using the existing offline environment:

```powershell
backend\.venv\Scripts\python.exe artifacts\catalog-expansion\milestone-11a\inventory-local.py
backend\.venv\Scripts\python.exe -c "import json,hashlib,pathlib; d=json.loads(pathlib.Path('artifacts/catalog-expansion/milestone-9a/m9a2-fixture/source-hashes.json').read_text()); bad=[e['path'] for e in d['files'] if not pathlib.Path(e['path']).is_file() or hashlib.sha256(pathlib.Path(e['path']).read_bytes()).hexdigest()!=e['sha256']]; print(len(d['files']),bad); assert not bad"
git diff --check
cd backend
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
.venv\Scripts\python.exe -m pytest -q tests/test_catalogue_9b_protocol.py tests/test_catalogue_9a_sources.py tests/test_catalogue_8a_depth.py
```

The inventory script intentionally refuses to overwrite its output; move it to a new ignored output name before reproducing. The source-hash snapshot matched all 29 authored JSON assets and 156 DAT files. Ruff, formatting, strict mypy and 14 focused tests passed. No full suite or Docker build was run, as requested. There is no new production code or new preparation utility to test; the local inventory script is exploratory evidence and does not establish duplicate or eligibility validation.

Changed tracked deliverables: this report and `docs/architecture/expanded-lego-catalogue-plan.md`. Explicit staging selection, if later desired: `git add docs/testing/expanded-lego-catalogue-milestone-11a1.md docs/architecture/expanded-lego-catalogue-plan.md`. Ignored private evidence and the unrelated pre-existing untracked file are excluded. No staging or commit was performed.


## M11A.1B: public source acquisition and preflight (partial)

Three public GLBs were downloaded on 2026-12-12 into the ignored `milestone-11a/inputs/` directory, after recording `acquisition-shortlist.json`. The bounded shortlist uses source category and licence, with the earlier ascending SHA-256 rule when a category has more than two eligible objects; no baseline or treatment outcomes were used. The pinned upstream commit is `e124e8d8d7330a5372bc2b4d00d39a4a9d7997ea`. The upstream [catalogue and licence credits](https://github.com/KhronosGroup/glTF-Sample-Assets/blob/e124e8d8d7330a5372bc2b4d00d39a4a9d7997ea/Models/Models.md) lists all three as CC0-1.0; attribution is not required, but credits are retained below. glTF uses Y-up. The inputs are public authored models, not necessarily representative of application-generated 3D meshes.

| Model and official page | Credits | SHA-256 | Bytes | Current result |
| --- | --- | --- | ---: | --- |
| [Avocado](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/e124e8d8d7330a5372bc2b4d00d39a4a9d7997ea/Models/Avocado) | Microsoft | `ccc9c3ce56423720b09399c2351537207cd5a65f859f9e6e2f30922762f3abd4` | 8,110,040 | Organic fruit. Loader preflight passed; baseline not prepared. |
| [Toy Car](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/e124e8d8d7330a5372bc2b4d00d39a4a9d7997ea/Models/ToyCar) | Guido Odendahl; Eric Chadwick | `01a60862de55cd4b9f3acfab0b0def86451800f9c42467fcd61052c16cb9838c` | 5,422,412 | Manufactured vehicle. **Blocked:** exceeds existing GLB triangle safety limit. No simplification or limit increase was applied. |
| [Lantern](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/e124e8d8d7330a5372bc2b4d00d39a4a9d7997ea/Models/Lantern) | Microsoft; Frank Galligan | `a79458c4b02d695187a952f23a63b8bf278e7bc3d316a3c2a314f2d6974181f1` | 9,564,264 | Tentative complex topology; loader preflight passed. Opening and baseline eligibility still need review. |

Exact pinned download URLs, local filenames, source sizes and licence metadata are in ignored `download-manifest.json`; the URL template is `https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/e124e8d8d7330a5372bc2b4d00d39a4a9d7997ea/Models/{name}/glTF-Binary/{name}.glb`. The downloaded files have distinct hashes from each other and the five previously inventoried sources. No matching names appeared in repository documentation or scripts, but this does not prove independence or rule out geometry-equivalent variants. Mesh details are in `download-inspection.json` and `preflight-results.json`. Avocado has 406 vertices, 682 triangles, two welded components and 38 boundary edges; Lantern has 4,145 vertices, 5,394 triangles, 17 components and 48 boundary edges. Both have texture/material information. The source loader normalised the first horizontal width to 256 mm; that is a preflight observation, not a qualified baseline.

A source-independent **preflight**, `backend/scripts/preflight_independent_sources.py`, now verifies an explicit manifest, rejects repeated IDs or source hashes, checks each source hash, invokes the existing Y-up/32-stud loader and records blocked inputs. Output creation uses exclusive creation. It does not generate placements, protection, regions, frames, audits or metrics, and it never invokes treatments. Its duplicate check is byte identity only; it cannot establish geometric independence. This is not the requested general baseline preparation runner. The M11A.1B objective remains **incomplete**: no eight-source freeze, protection derivation or complete missing/excess region rule has been established, and no baseline was generated or independently audited. Existing historical registries must not be transplanted. No selected source should be replaced because of baseline quality.

The remaining corpus requires at least one additional organic object, two architectural objects, one additional manufactured object, and one additional complex-topology object, assuming Avocado and Lantern ultimately pass source review. Toy Car remains a recorded blocked candidate. Supply additional distinct, static, self-contained, licence-cleared GLBs with known creators, up axis and prior-exposure history; their geometry must pass existing safety limits without modification. More than five may be needed if candidates fail independence or baseline qualification. Additional acquisition and a frozen source list remain necessary; manual downloads are not required to resolve the network issue because the authorised pinned downloads succeeded.

The unchanged proposed A/B/C/D arms, limits and decision criteria above are not an executable matched experiment until that work is complete. No treatments, paid services, full suite or Docker builds were run. Ruff, Ruff formatting (384 files), strict mypy (171 app files), 16 focused tests and the 29 JSON/156 DAT snapshot checks passed. `git diff --check` was also run. New preflight tests cover repeated hashes/IDs and retained hash/missing-file failures; they do not cover the unimplemented baseline, protection, region or camera requirements.

Windows CMD reproduction from repository root (use a fresh output filename):

```cmd
cd backend
set PYTHONPATH=.
.venv\Scripts\python.exe scripts\preflight_independent_sources.py ..\artifacts\catalog-expansion\milestone-11a\preflight-manifest.json ..\artifacts\catalog-expansion\milestone-11a\preflight-NEW.json
.venv\Scripts\python.exe -m pytest -q tests\test_independent_source_preflight.py tests\test_catalogue_9b_protocol.py tests\test_catalogue_9a_sources.py tests\test_catalogue_8a_depth.py
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
cd ..
backend\.venv\Scripts\python.exe -c "import json,hashlib,pathlib; d=json.loads(pathlib.Path('artifacts/catalog-expansion/milestone-9a/m9a2-fixture/source-hashes.json').read_text()); bad=[e['path'] for e in d['files'] if not pathlib.Path(e['path']).is_file() or hashlib.sha256(pathlib.Path(e['path']).read_bytes()).hexdigest()!=e['sha256']]; print(len(d['files']),bad); assert not bad"
git diff --check
```

Changed files for the combined uncommitted M11A.1/M11A.1B work are the architecture plan, this report, `backend/scripts/preflight_independent_sources.py` and `backend/tests/test_independent_source_preflight.py`. Explicit staging selection, if desired: `git add docs/architecture/expanded-lego-catalogue-plan.md docs/testing/expanded-lego-catalogue-milestone-11a1.md backend/scripts/preflight_independent_sources.py backend/tests/test_independent_source_preflight.py`. The ignored assets/evidence and unrelated pre-existing untracked file are excluded. Nothing was staged.

## M11A.1C: conventional preparation pilots

The source-independent offline runner `backend/scripts/prepare_independent_baseline.py` was executed for Avocado and Lantern, without specialised treatments. The construction freeze is `artifacts/catalog-expansion/milestone-11a/m11a1c-protocol.json`; a separate region rule was recorded in `m11a1c-region-protocol.json` after the first construction/audit pass and before the first region-selection pass. Thus the region rule was not frozen before construction, but was frozen before observing region or fidelity results. The first run stopped after audit because the region mechanism was not yet implemented; its records remain intact. The complete evidence is under ignored `m11a1c-pilot-03/`.

The runner verifies explicit input hashes, uses the existing Y-up `prepare_source` and V8.18 adaptive shell, `locked_pack` and foundation logic, with 32 studs along canonical X, source colours and the historical 10,000-part construction cap. It separately applies the 2,500-part qualification cap. It saves original ordered canonical poses, source geometry, stock, masks, part inventory and construction outcome before qualification. It derives original subject-stud/cavity microcell memberships and verifies each using the existing exact rectangular-stud and diagnostic registry checks; `HistoricalProtection` binds exceptions to the exact original ordered placements. Foundation stud exemptions, cavity body exemptions and transferred registries are not granted. `Assembly.build` and its independent `audit` perform the existing colour, permission, collision, stud, cavity, grounding and graph checks; this runner additionally requires one connected component. This does not establish physical stability, clutch or insertion feasibility.

For region discovery the fixed whole-subject frame uses the existing five orthographic directions at 400 pixels, with source and nominal assembly lifted two plates. Raster depth increases toward the camera. For each ray, a closer source first hit is missing, a closer assembly hit is excess; one-sided visibility uses the existing 16 mm missing-ray cost. Each residual is mapped from its corresponding first-hit triangle and barycentric coordinates to the canonical grid. The largest residual per cell and class is retained. Candidates sort by descending residual, missing before excess on ties, then lexicographic cell coordinates. A candidate is accepted only if it is outside the strict `(9, 9, 13)` cell separation box of every selected seed. Fewer than three blocks preparation. This is a new predeclared pilot rule, not a replay of the historical excess seed selection; it does not alter the candidate scheduler. The complete score grid is saved. Fixed local bounds and the 160/400-pixel, five-view evaluation follow the prior pilot. Twenty source depth, visibility, face and barycentric frames plus camera metadata and hashes are saved. Baseline metrics use the existing nominal and authored evaluator and reviewed offsets; per-view IoUs are retained in `evidence.json`.

| Pilot | Conventional parts / foundation | Inherited stud memberships | Independent audit | Selected subject-grid seeds (missing = M, excess = E) | Whole nominal / authored depth loss mm per ray |
| --- | ---: | ---: | --- | --- | --- |
| Avocado | 1,326 / 2 | 2,672 | passed; one component | `(23,4,114)` M; `(23,4,101)` M; `(8,4,91)` M | 4.376192 / 4.382740 |
| Lantern | 248 / 13 | 0 | passed; one component | `(3,3,117)` M; `(12,3,117)` M; `(9,6,132)` E | 7.239663 / 7.198291 |

Both packs reported `uncovered target cells`, which is preserved as an actual construction outcome rather than repaired. Avocado and Lantern passed the mechanical and evidence stages of this preparation protocol; this is not a claim of complete source coverage, overall physical buildability, or representativeness. Pose hashes are respectively `2c400e24f11d6ef48daaffe6ca48095f4724b4e9fbef6f798273f063d8ee3e5a` and `629e9f0b99a4ef20c27d225c076a039b0cb09d7599bdee4a2614bd862ac2afaf`. A repeated run reproduced both pose hashes, selected regions and nominal/authored metrics. Result files include physical dimensions, mask hashes, foundation and inventory; evidence files retain all views, counts and per-view IoUs. The saved evidence has not yet been exercised by a future matched-treatment loader, so replay compatibility must be verified before that experiment. These sources have now had baseline preparation exposure and must not be selectively retained based on the measured fidelity. The eight-model selection and remaining source acquisition remain separate future work; Toy Car's previous limit failure is unchanged.

Verification: 34 focused tests passed, including new source-hash, retained-failure, depth-sign, deterministic-spacing and overwrite checks, plus historical baseline/pilot/9B tests. Ruff, formatting (386 files), strict mypy (171 app files), `git diff --check`, and the 29 authored JSON / 156 DAT snapshot hashes passed. The tests do not yet independently exercise every requested case: full source-specific exception non-transfer, unsupported stock, independent audit failure, cap overflow and frozen-frame replay need further focused coverage. No full suite or Docker build was run.

Windows CMD, from repository root; use a fresh output directory:

```cmd
cd backend
set PYTHONPATH=.
.venv\Scripts\python.exe scripts\prepare_independent_baseline.py ..\artifacts\catalog-expansion\milestone-11a\m11a1c-protocol.json ..\artifacts\catalog-expansion\milestone-11a\m11a1c-pilot-NEW
.venv\Scripts\python.exe -m pytest -q tests\test_independent_baseline_preparation.py tests\test_independent_source_preflight.py tests\test_catalogue_6ap2_baseline.py tests\test_catalogue_6ap2_pilot.py tests\test_catalogue_9b_protocol.py
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
cd ..
backend\.venv\Scripts\python.exe -c "import json,hashlib,pathlib; d=json.loads(pathlib.Path('artifacts/catalog-expansion/milestone-9a/m9a2-fixture/source-hashes.json').read_text()); bad=[e['path'] for e in d['files'] if not pathlib.Path(e['path']).is_file() or hashlib.sha256(pathlib.Path(e['path']).read_bytes()).hexdigest()!=e['sha256']]; print(len(d['files']),bad); assert not bad"
git diff --check
```

Cumulative changed files: `docs/architecture/expanded-lego-catalogue-plan.md`, this report, `backend/scripts/preflight_independent_sources.py`, `backend/tests/test_independent_source_preflight.py`, `backend/scripts/prepare_independent_baseline.py`, and `backend/tests/test_independent_baseline_preparation.py`. Explicit staging list, if later requested: `git add docs/architecture/expanded-lego-catalogue-plan.md docs/testing/expanded-lego-catalogue-milestone-11a1.md backend/scripts/preflight_independent_sources.py backend/tests/test_independent_source_preflight.py backend/scripts/prepare_independent_baseline.py backend/tests/test_independent_baseline_preparation.py`. Ignored inputs/evidence and the unrelated untracked file are excluded. Nothing was staged.

## M11A.1D: partial corpus and baseline replay

The pre-download source-level shortlist and selection rule are recorded in ignored `m11a1d-shortlist.json`; the selected partial corpus was frozen in `m11a1d-corpus.json` before the four new baselines were attempted. It has six sources: Avocado and Lantern are retained M11A.1C preparation-exposed pilots; Barramundi Fish, Boom Box, Water Bottle and Sheen Chair were not found by exact-name search in the repository's docs/scripts. This search is not proof of no prior exposure or geometry equivalence. Two architectural slots remain unfilled. The source-level category for the chair is its openings/overhangs around and beneath its seat; Lantern is a framed lantern. No baseline or treatment performance was used to replace a selected source. None of the later four had treatment outcomes examined. Source-loader-only Toy Car remains separately blocked by its existing triangle limit.

All four newly downloaded assets are pinned to Khronos glTF Sample Assets commit `e124e8d8d7330a5372bc2b4d00d39a4a9d7997ea` and listed as CC0-1.0 in the [upstream catalogue](https://github.com/KhronosGroup/glTF-Sample-Assets/blob/e124e8d8d7330a5372bc2b4d00d39a4a9d7997ea/Models/Models.md). The ignored `m11a1d-acquisition.json` records exact asset pages, URLs, credits, sizes, SHA-256 values, Y-up and duplicate/exposure caveats; `m11a1d-preflight-results.json` records dimensions, mesh counts, topology and material availability. Microsoft is credited for Fish, Boom Box and Water Bottle; Eric Chadwick for Sheen Chair. The originals were used unchanged. All four passed loader preflight; distinct SHA-256 values establish only byte inequality. These public authored models are not necessarily representative of the application's generated meshes.

| Source | Category | Frozen baseline outcome | Coverage of packing target | Replay |
| --- | --- | --- | ---: | --- |
| Avocado | organic; preparation pilot | 1,326 parts; audit passed; uncovered target cells | 6,373 / 6,916 (92.15%); excess 5,042 | passed |
| Lantern | complex topology; preparation pilot | 248 parts; audit passed; uncovered target cells | 1,927 / 2,453 (78.56%); excess 414 | passed |
| Barramundi Fish | organic | **Blocked:** historical foundation builder found no ground-contact placements | unavailable | not applicable |
| Boom Box | manufactured | 1,916 parts; audit passed; uncovered target cells | 7,506 / 8,801 (85.29%); excess 6,766 | passed |
| Water Bottle | manufactured | **Blocked:** constructed 3,322 parts, above 2,500 qualification cap; 129 foundation parts | 17,920 / 23,983 (74.72%); excess 6,040 | not eligible |
| Sheen Chair | complex topology | **Blocked:** historical foundation builder found no ground-contact placements | unavailable | not applicable |

Coverage is a diagnostic, not an eligibility or selection threshold. The denominator is the historical pack target, adaptive shell OR reinforcement; occupied means V8.13 subject placement centre occupancy. The counts exclude the foundation and do not imply physical buildability. Subject counts are 1,324, 235, 1,877 and 3,193 respectively for the four constructed assemblies. The selected failures are retained in `m11a1d-baselines-01/` and were not rescaled, trimmed or replaced. Three of six selected models have replayed assemblies; the remaining three are blocked, and the two missing architectural models have no source or baseline.

`backend/scripts/replay_independent_baseline.py` is a baseline-only consumer. It verifies source, construction/region protocol and artifact pins, the geometry snapshot and visual offsets, operational defaults, decoded stock against ordered canonical poses, source scale/geometry, foundation, source-specific exception derivation, masks, selected regions, 20 saved cameras and depth/visibility frame arrays. It rebuilds and independently audits each assembly and re-evaluates nominal/authored baseline metrics. The saved arrays are hash-checked and consumed, not overwritten; the replay does not independently rerasterize the source frames. Pilot pose hashes, exception counts, region records and metrics matched the original M11A.1C records. Boom Box also replayed and audited successfully. The integrity seals were created **retrospectively** from existing files; they detect subsequent changes, but are not proof that all original files were independently timestamped when first prepared. The original pilot evidence remains unchanged.

`m11a1d-experiment-v2.json` records the A/B/C/D identities, black-only candidate policy, default `Budgets`, `Limits`, `CandidateExperiment`, original nominal selection and support planner, S2 only for D, and the previously declared evaluation criteria. The new `run_independent_treatment.py` loads and audits the sealed baseline before executing a requested arm. Only the baseline-only Arm A was run here, for Boom Box; it completed and reproduced the frozen metrics. B, C and D were not executed and their new runner integration has not been validated against a real treatment outcome. Before relying on them, review the runner and conduct the requested matched evaluation; do not interpret the Arm A run as a treatment. No eight-model success criterion can be met with this partial corpus. Report Avocado and Lantern separately as preparation-pilot sensitivity cases.

Focused tests cover saved-artifact hash corruption including source, poses, masks, exceptions, evidence and frames; source-specific memberships; original owner, rotation and removal binding; the baseline-only no-reconstruction path; historical validation; and prior preparation checks. These checks do not exhaust all requested independent negative cases: in particular, altered identity/colour, direct body intrusion, complete over-cap retention and injected independent-audit failure in the new runner, and source-frame rerasterization remain outstanding. The architectural sources and three blocked selected baselines also prevent completion of the intended benchmark. A retrospectively sealed set must be reviewed rather than treated as an independently witnessed freeze.

Windows CMD from the repository root; use fresh output names. These commands run only replay or Arm A, never B/C/D:

```cmd
set PYTHONPATH=backend
backend\.venv\Scripts\python.exe backend\scripts\replay_independent_baseline.py artifacts\catalog-expansion\milestone-11a\m11a1d-corpus-seal.json artifacts\catalog-expansion\milestone-11a\m11a1d-replay-NEW
backend\.venv\Scripts\python.exe backend\scripts\run_independent_treatment.py artifacts\catalog-expansion\milestone-11a\m11a1d-experiment-v2.json BoomBox A artifacts\catalog-expansion\milestone-11a\m11a1d-arm-a-NEW
cd backend
.venv\Scripts\python.exe -m pytest -q tests\test_independent_baseline_preparation.py tests\test_independent_baseline_replay.py tests\test_independent_treatment.py tests\test_independent_source_preflight.py tests\test_catalogue_6ap2_baseline.py tests\test_catalogue_6ap2_pilot.py tests\test_catalogue_9b_protocol.py tests\test_iterative_reconstruction.py
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
cd ..
backend\.venv\Scripts\python.exe -c "import json,hashlib,pathlib; d=json.loads(pathlib.Path('artifacts/catalog-expansion/milestone-9a/m9a2-fixture/source-hashes.json').read_text()); bad=[e['path'] for e in d['files'] if not pathlib.Path(e['path']).is_file() or hashlib.sha256(pathlib.Path(e['path']).read_bytes()).hexdigest()!=e['sha256']]; print(len(d['files']),bad); assert not bad"
git diff --check
```

The 29 JSON and 156 DAT snapshot hashes match. No full regression suite, Docker build or specialised treatment was run. Changed files for the cumulative work are the architecture plan, this report, the three preparation/preflight/replay scripts, `backend/scripts/run_independent_treatment.py`, and their four corresponding test files. Explicit cumulative staging selection, if later requested: `git add docs/architecture/expanded-lego-catalogue-plan.md docs/testing/expanded-lego-catalogue-milestone-11a1.md backend/scripts/preflight_independent_sources.py backend/scripts/prepare_independent_baseline.py backend/scripts/replay_independent_baseline.py backend/scripts/run_independent_treatment.py backend/tests/test_independent_source_preflight.py backend/tests/test_independent_baseline_preparation.py backend/tests/test_independent_baseline_replay.py backend/tests/test_independent_treatment.py`. Ignored inputs and evidence and the unrelated untracked file are excluded. Nothing was staged.

Verification for the final M11A.1D changes: 115 focused tests passed; Ruff, Ruff formatting (390 files), strict mypy (171 app files), the 185-file geometry snapshot and `git diff --check` passed. The focused suite was run offline and did not call cloud or paid services.
