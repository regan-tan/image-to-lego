# M10C: paired nominal and authored objective diagnostic

## Method and frozen sample

This offline diagnostic does not change the selector or mechanical checks. The
unchanged local `patch_gain` renders nominal removed and added shapes against
all retained owners in each relevant ray slab. It scores changed rays using
the existing capped depth loss, requires at least six changed rays and mean gain
at least 0.2 mm, and applies regional non-regression within 1e-6. After local
selection, `refresh` rerenders the full nominal assembly and checks aggregate
regional loss before committing. Mechanical bodies, permissions, connectivity
and support are separate from those visual checks.

Before authored evaluation, `sampling-manifest.json` froze the first two
scored version-zero policy rejections, the first selected transaction and first
`better local arrangement` per model where present, plus the two specifically
identified Duck P1 repairs. It contains five Duck and four Mansion cases. The
replay rebuilds the pinned starting assembly and source cameras, repeats the
original candidate's bounded support planning, independently audits the whole
prospective assembly, and only accepts a recovered arrangement if original
nominal gain and changed-ray count match the saved candidate. Extra owner IDs,
retiling placements, colours and orientations are saved with the results;
retained owners are the pinned baseline less the recorded removal set.

For each recovered complete before/after assembly, the diagnostic renders the
actual authored assets with reviewed canonical offsets and nominal-footprint
rotations, including retained geometry, studs and cavities. No visible-owner
map is used to discover occluders. It also performs independent full-frame
nominal renders and compares their changed-ray gains with the operational local
computation. Both use the same `_loss`, source frames and depth noise. Authored
and nominal changed-ray masks may differ. The separate whole-model views report
loss, missing/excess pixels and silhouette IoU; whole-model loss is evaluated
independently of local gain. The full numerical regional gains and per-view
evidence are in the ignored result JSON.

The predeclared bounds per model were at most six arrangements, 20 distinct
views, 6,000 authored placement-geometry builds, 20 billion raster fragment
candidates, 100 million validation work and 900 seconds of cooperative
diagnostic runtime. These are diagnostic limits, not increased operational
search budgets. Mechanical geometry builds are separately bounded by the
existing assembly/cache limits, bounded candidate plans and diagnostic work
and deadline; the manifest's geometry-build figure specifically counts authored
placement builds. Batches run sequentially, preserving completed cases when a
cooperative limit is reached. Frozen input verification precedes the timed
batch. This is a small, intentionally selected diagnostic, not a statistical
sample or independent-model generalisation test.

## Duck results

All five version-zero arrangements were recovered exactly, and all five
independent assembly audits passed. Local nominal scores agreed with the
independent full-frame nominal scores to floating-point precision, including
identical changed-ray counts. Authored full-frame results are:

| Source / primary | Nominal gain mm / rays | Authored gain mm / rays | Nominal / authored policy | Authored whole loss change mm |
| --- | --- | --- | --- | ---: |
| P0 24299 (29,28,17), 0 | -0.038504 / 1535 | -0.317239 / 1450 | reject / reject | -0.000261 |
| P0 24307 (29,28,17), 180 | 0.069861 / 1535 | -0.071794 / 1450 | reject / reject | -0.000274 |
| P0 selected 24307 (16,11,19), 270 | 0.286288 / 568 | 0.014018 / 528 | accept / reject | -0.000483 |
| P1 repair 24307 (15,11,21), 0 | -7.937547 / 285 | -7.278829 / 285 | reject / reject | +0.002442 |
| P1 repair 24299 (15,11,21), 180 | -10.325024 / 141 | -8.399047 / 141 | reject / reject | +0.001641 |

Negative whole loss change means improvement. The nominally selected Duck
arrangement would fail the unchanged authored local threshold even though its
authored whole loss improves slightly. Both rejected P1 repairs remain rejected
and worsen authored whole loss. The two early nominally rejected alternatives
slightly improve whole loss, but neither passes the authored local policy; an
improvement in whole loss alone does not meet the decision gate. The repairs
removed owners 495 and 565 and added the specialised primary, four black
retiling parts and two yellow 3024 support/retiling plates; their complete
recorded poses are in `duck.json`.

## Mansion results and decision

All four sampled version-zero arrangements were recovered exactly and passed
independent assembly audit. Full-frame nominal gains and changed-ray counts
matched the original local computation. Whole authored loss before each
arrangement was 4.878691 mm per ray.

| Primary | Nominal gain mm / rays | Authored gain mm / rays | Nominal / authored policy | Authored whole loss change mm |
| --- | --- | --- | --- | ---: |
| 24299 (1,14,16), 0 | 0 / 126 | 0 / 126 | reject / reject | 0 |
| 24307 (1,14,16), 180 | 0 / 126 | 0 / 126 | reject / reject | 0 |
| selected 24307 (29,16,39), 0 | 13.465239 / 510 | 13.465239 / 510 | accept / accept | -0.001822 |
| other 24307 (29,15,39), 0 | 5.465239 / 510 | 5.465239 / 510 | accept / accept | -0.000740 |

Across the nine sampled arrangements, six were rejected under both policies,
one passed nominal and failed authored, none failed nominal and passed authored,
and two passed both. Among sampled same-state candidates there was no ranking
reversal: the selected Mansion arrangement outranked its eligible alternative
and also achieved the better authored whole-model loss. Duck's nominally
selected arrangement would fail the authored threshold, but the sample has no
competing authored-policy-passing improvement. No sampled arrangement meets
the specified actionable-opportunity gate. This is a limited finding, not proof
that another candidate or model could not expose a disagreement.

**Decision:** stop after M10C.1. No authored selector was implemented, and no
conditional operational four-arm comparison was run. Independent eligible
models are the next justified evaluation; the M10B curved-fixture and cavity
sampling limitations remain open. In particular, the observed P1 repairs do
not justify combining support-aware and authored selection experiments.

## Actual diagnostic cost

The Duck batch completed in 219.250 seconds after input verification, with
815.82 MiB peak working set, 1,993 authored geometry builds, 67,154,312
rasterized triangles, 204,111,505 raster fragment candidates and 9,128,823
validation work. Mansion completed in 170.656 seconds, 739.84 MiB peak,
1,345 authored builds, 47,694,616 triangles, 230,616,572 raster work and
6,013,271 validation work. These include full-frame nominal and authored
reference renders and independent transaction audits; they are not free
preprocessing. All sampled arrangements completed within the predeclared limits.

The cooperative-interruption handling was subsequently extended to save a
partial record if interrupted during initial assembly validation or by a
keyboard interrupt, and to retain an incomplete status for unrecovered cases.
The diagnostic policy flag was also extended to include the aggregate regional
non-regression check used at commit. Applying that check to all saved results
did not change any recorded decision. These post-run corrections do not change
the completed scores.

The later M10D protected-owner scan accounting correction also applies when
replaying the two support-aware repairs. The results here retain the original
pre-correction work counters; a replay with current code charges that discovery
to the diagnostic work budget and may therefore have different work or timing.

## Verification and reproduction

The focused suite passed 241 tests, including independent full-frame versus
local-crop authored rendering when a removed part reveals retained geometry,
changed-ray/regional policy behavior, existing canonical transforms and export,
handed wedge and curved qualification, mechanical rejection, work limits,
rollback and independent audit. For the nine real-model arrangements the
original local and full-frame nominal changed-ray counts were identical, and
regional gain sums differed by at most 1.9e-12 mm-rays. Ruff, Ruff format
check, strict mypy and `git diff --check` passed. All 29 authored assets and
156 DAT files matched their recorded hashes. No full regression or Docker
build was run, as requested.

From the repository root in Windows CMD, with the frozen M6A.2 and M10B inputs
available, run the following into a fresh directory. The first command freezes
the complete sample and bounds; each following command processes one model and
refuses to overwrite its result.

```cmd
cd backend
uv run python -m scripts.run_catalogue_milestone_10c --prepare --output ../artifacts/catalog-expansion/milestone-10c-replay
uv run python -m scripts.run_catalogue_milestone_10c --model duck --output ../artifacts/catalog-expansion/milestone-10c-replay
uv run python -m scripts.run_catalogue_milestone_10c --model mansion --output ../artifacts/catalog-expansion/milestone-10c-replay
uv run pytest -q tests/test_catalogue_10c_diagnostic.py tests/test_support_retile.py tests/test_iterative_reconstruction.py tests/test_canonical_glb_export.py tests/test_canonical_ldraw_export.py tests/test_part_coordinates.py tests/test_wedge_9a3_geometry.py tests/test_curved_93606_qualification.py tests/test_mixed_stock_qualification.py
uv run ruff check .
uv run ruff format --check .
uv run mypy app
cd ..
git diff --check
```

The M10C changes are `backend/scripts/run_catalogue_milestone_10c.py`,
`backend/tests/test_catalogue_10c_diagnostic.py`, this report and the
architecture plan. The cumulative explicit M10A/M10B/M10C staging list after
review is:

```text
backend/app/conversion/iterative_reconstruction.py
backend/app/conversion/surface_prioritisation.py
backend/scripts/run_catalogue_milestone_9b.py
backend/scripts/inspect_m10a_first_state.py
backend/scripts/diagnose_catalogue_milestone_10b.py
backend/scripts/run_catalogue_milestone_10b_fixtures.py
backend/scripts/run_catalogue_milestone_10c.py
backend/tests/test_surface_prioritisation.py
backend/tests/test_support_retile.py
backend/tests/test_catalogue_10c_diagnostic.py
docs/architecture/expanded-lego-catalogue-plan.md
docs/testing/expanded-lego-catalogue-milestone-10a.md
docs/testing/expanded-lego-catalogue-milestone-10b.md
docs/testing/expanded-lego-catalogue-milestone-10c.md
```

Ignored diagnostic artifacts and the unrelated pre-existing untracked file are
excluded. No staging or commit was performed.
