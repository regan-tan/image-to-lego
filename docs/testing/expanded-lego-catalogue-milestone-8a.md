# M8A: reconstruction fidelity and next catalogue batch

This offline evaluation reuses the saved M6A.3B runs and produces baseline
fixed-camera depth images. It did not run another reconstruction. Duck shows a
small measured improvement; Mansion shows none. The evidence does not satisfy
the plan's requirement for positive authored depth benefit on at least two of
four principal cases with actual new-family selections. An unavailable or
blocked case is neither a pass nor a measured failure. The synthetic cylinder
is not a real-world case. B0 remains the default; B1 remains the preferred
experiment, with B2 and C1/C2 non-preferred experiments.

## Saved matched comparisons

The four `result.json` files under `artifacts/catalog-expansion/milestone-6a3b/`
were read directly. Their source, pose, mask and protocol pins match within
each model, as documented in [M6A.3B](expanded-lego-catalogue-milestone-6a3b.md).
The same input, source, 32-stud scale, colour permissions, masks, frames and
2,500 part cap apply to both arms. B1 admits 54200, 3039 and 3298; retained
stock and black-only new candidates are unchanged. Each final audit passed.

| Model / arm | Start → final | Transactions / surviving new parts | Local nominal / authored mm | Whole nominal / authored mm | Local missing / excess | Whole missing / excess |
| --- | --- | --- | --- | --- | --- | --- |
| Duck B0 | 1975 → 1975 | 0 / 0 | 3.928350 / 3.955520 | 4.407547 / 4.500997 | 5994 / 2851 | 8172 / 6452 |
| Duck B1 | 1975 → 1979 | 2 / two black 3039 | 3.906069 / 3.933239 | 4.404031 / 4.497491 | 5798 / 2907 | 8142 / 6464 |
| Mansion B0 | 1330 → 1330 | 0 / 0 | 5.824624 / 5.834210 | 4.841165 / 4.878691 | 22869 / 5426 | 12035 / 22393 |
| Mansion B1 | 1330 → 1330 | 0 / 0 | 5.824624 / 5.834210 | 4.841165 / 4.878691 | 22869 / 5426 | 12035 / 22393 |

Duck's exact authored means are 3.9555204608123327 →
3.933238906947043 locally and 4.500997014213613 → 4.497490906290453
whole: approximately 0.5633% and 0.0779% relative improvement respectively.
Mansion's exact means are unchanged at 5.834209764586798 and
4.8786907991068755. Local and whole are separately frozen ray aggregates;
they are not disjoint contributions to total model error.

Whole authored IoU, in front/side/rear/top/opposite-side order: Duck B0
0.945790/0.951427/0.945790/0.971279/0.951427; B1
0.945790/0.951642/0.945790/0.971279/0.951642. Mansion both arms:
0.937058/0.903785/0.937058/0.841908/0.903785. Full per-view values and
nominal metrics remain in the saved results.

| Model / arm | Validation / raster work | Search / audit seconds | Peak MiB | Stop |
| --- | --- | --- | --- | --- |
| Duck B0 | 1,504,290 / 5,891,636 | 12.406 / 9.141 | 573.7 | regions exhausted |
| Duck B1 | 8,033,312 / 59,260,404 | 51.875 / 7.875 | 639.9 | screening limit |
| Mansion B0 | 1,207,283 / 5,643,796 | 9.546 / 7.000 | 565.6 | regions exhausted |
| Mansion B1 | 2,095,651 / 15,492,340 | 14.782 / 6.640 | 571.4 | screening limit |

The B1 limit is 2,268 cumulative inspections, partitioned into 756 per
region, not a guarantee of complete candidate plans. The frozen limits include
96 planned candidates per region, 768 overall candidates, 1,536 trials, 20m
validation and 200m raster work, eight transactions and a cooperative 120s
deadline. These are bounds, not fixed runtime guarantees. M6A.3B contains the
full per-view, candidate, work and transaction records.

## Additional input eligibility

The locally available 64-stud bust source and poses hash to
`498b297b44ba6b4fce1547454290be06d2cd6ea977e46c266ba2c7d4f00f4456` and
`32073706b6ff14dc62c5e6c4880810c8c81eac1afbd1d1494622418b22dc841c`.
Its 7,534 placements exceed the current pilot cap; its exact historical stock
is in `milestone-6ac/local-input-inventory.json` and includes one 15068,
which the current independent validator does not admit. Its historical cap was
10,000, width 512 mm, and its saved material/foundation mask hash is
`00ac777c4b4d1428d542e809d0a950455a6beb9c1af1c01db76f88e3f6bfa565`.
Historical validation is not current qualification. Its historical head/full
frames and site definitions are in the inventory and V8.15/V8.18 protocol;
they are not a frozen M6A.P2 comparison. The established bust gate still
requires at least 5% head improvement and at most 2% whole regression, among
the other plan gates. It was not evaluated here.

The available 48-stud bust's 4,449-placement JSON hashes to
`7fb3da383b3210e10b49adc596fd69007a14e09cae614e5ba1e199a728cdf11f6`.
Its exact stock is recorded in the inventory, including 3040b, 4286 and
11477. It also exceeds 2,500 and has no current pilot freeze and independent
qualification. Historical specialised stock alone is not proof of failure, nor
of compatibility. Its historical frames, foundation and material/protection
must be preserved and qualified before comparison; they were not converted
into a new protocol here.

The cylinder source and poses hash to
`d25f8e3e3c1d0fa604a3e312a60a8331a07b0da1cd537de1e2697d12a31f4ec6` and
`f568deea67109b3d1895207fe2c99209f9a0525ba078ae7e6ed43fa5aca06a58`.
Its 5,395 historical placements exceed the pilot cap. The inventory records
its exact rectangular stock, historical scale, masks and frame metadata; no
current-validator audit or matched current pilot freeze was established.
It is an analytic diagnostic. The local V8.18 model inventory contains Duck,
Mansion, bust and cylinder; no further compatible previously unevaluated real
model was established. No stock was removed, scale changed or cap raised.

## Fixed-frame geometric evidence

`depth-01` under the ignored M8A artifact directory contains six actual
source-depth / baseline authored-depth / error images and `depth-summary.json`.
The runner uses the existing input loader, which checks the frozen archive,
camera and depth hashes and audits the baseline. The images are orthographic
depth, not colour renders. Error saturates at 20 mm. Common-ray mean absolute
depth below excludes silhouette-only rays and therefore differs from the
established aggregate loss, which includes them. Overlapping cameras and
regions cannot be summed to claim model-wide causal percentages.

| Frozen view | Common-ray mean absolute depth mm | Missing / excess rays | Observation, qualitative |
| --- | ---: | --- | --- |
| Duck whole-front | 5.764 | 2329 / 2153 | Rounded head/body and bill show stepped silhouette and bands of depth error. |
| Duck region-1-opposite-side | 2.633 | 0 / 0 | Local depth mismatch despite complete silhouette overlap; inclined/curved surface approximation is plausible. |
| Duck region-2-front | 3.051 | 0 / 0 | Depth mismatch within the projected surface; this view alone cannot identify its cause. |
| Mansion region-0-front | 3.207 | 928 / 377 | Missing silhouette at local boundaries. |
| Mansion region-2-side | 8.117 | 1200 / 61 | The opening and adjoining silhouette differ; thin details and protection may limit replacement. |
| Mansion whole-top | 11.986 | 2643 / 7915 | Excess around outline and gaps; roof/interior depth bands remain. |

The Duck image supports curved and inclined families as hypotheses; the
Mansion top supports investigation of plan contours and rectangular packing.
Coarse 8 mm studs and 3.2 mm plate layers also produce steps and cannot be
eliminated merely by increasing identity count. Rounded/cylindrical features
are plausible candidates but these views do not isolate a cylinder's error
contribution. Thin openings are bounded by actual source resolution and
protected spaces. The images do not separate geometry from projection or
occlusion: M6A.3A independently showed examples of occlusion and raster
equivalence. Texture/colour differences are not measured by depth and should
not be attributed to part shape. No family-specific percentage is defensible
from these projections.

## Why selection was limited

B1 Duck screening passed material on 603 of 1,806 in-bounds inspections;
Mansion passed 172 of 1,856. These are sequential screening counts, not
independent probabilities. Duck's 288 planned trials include 185 first
support-unreachable, 16 cavity-stud and 12 retained-dependency failures;
Mansion's 168 include 108, 28 and 16 respectively. Retiling can create the
protected stud or unsupported placement, and removing an owner can break a
retained directed contact. M6A.3A's separate diagnostic recorded 82 negative,
36 zero and eight positive Duck nominal gains among eligible plans, and 12
negative/four zero Mansion gains; overlapping threshold failures included
insufficient gain and regional regression. Zero changed rays can reflect
occlusion or raster equivalence. B1 exhausted screening shares, and planning
cutoffs omitted candidates; their outcomes are unknown. Limited shape
diversity is a plausible additional restriction, not an explanation for
every failure. M6A.3C's additional scheduling did not improve these outcomes.

## Next batch: proposals, not demonstrated improvements

Current central catalogue: 24 distinct identities and 24 pinned assets;
20 reviewed experimental stock identities include restricted retained stock,
and 15 are production fitter-enabled. The target is approximately 50, not a
reason to count variants twice. 3039, 3298, 54200 and 50950 already exist;
50950 is a valuable separate existing-identity qualification candidate, but
its admission would not increase the count and is not authorised in M8A.
11477 remains retained-only; 15068, 41769, 41770 and 50950 remain outside the
reviewed specialised reconstruction scope.

Prioritise these five new identities for the next implementation and review,
subject to source closure and qualification. Dimensions are length × width ×
height in plates, as documented in the [architecture plan](../architecture/expanded-lego-catalogue-plan.md).
All require reviewed body occupancy, quarter-turn frame, permitted colours,
retained interfaces and collision/protection checks; asset availability alone
does not establish safe placement. No proposed root has a pinned local asset
or reviewed manufacturing-colour intersection yet. The M7A rendering, LDraw
and GLB contracts can accommodate reviewed canonical upright assets after
their explicit registration/source and pose checks; they do not automatically
support these new identities.

| Priority | Identity / established source | Shape and evidence | Qualification and limitation |
| --- | --- | --- | --- |
| 1 | 93606 / LDraw 93606 | 4×2×3 broad curved slope; Duck rounded body and depth bands motivate a complementary curve. | High: curve axis, body, underside receivers and upper studs require source review; large footprint may fail support or protection. |
| 2–3 | 24299 / 24299; 24307 / 24307 | 2×2×1 left/right wedge plates; Mansion top outline and Duck plan steps motivate a small mirrored contour pair. | High: pin source closure and handed frames separately; review asymmetric occupied volume, studs and underside contacts. Neither mirror proves the other. |
| 4 | 3941 / 3941 without reinforcement | 2×2×3 round brick; diagnostic option for rounded protrusions, complementary to a slope. | High: circular occupancy, underside/axle-hole variant and contacts need review; do not infer axle engagement. No isolated cylinder benefit measured here. |
| 5 | 4032 / 4032a | 2×2×1 round plate; a thin circular cap/slice at plate height complements 3941. | High: pin Type 1 source, round occupancy and receivers; no axle engagement inferred. Thin features may remain below resolution. |

The plan records the source identity evidence and caveats; source links there
are identity evidence, not a locally pinned asset or stock guarantee. The
larger rectangular bricks/plates mainly change packing choices, not the
distinct contours indicated here. 3037 is a plausible roof alternative but
its source root/underside variant is unresolved. 93273 height and axis and
88930 profile need review. 43722/43723 are a larger wedge alternative, with
43722a retrieval incomplete. Tiles 3070b/3069b/2431 and modified 15573,
4070, 87087, 99207 do not directly address the leading observed silhouette
patterns; modified parts also need offset or lateral contact contracts. No
claim is made that the five chosen parts will improve a model.

## Reproduction, changes and limitations

From Windows CMD, with the original private frozen inputs and a fresh output
name (existing output is refused):

```cmd
cd backend
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_8a --output ..\artifacts\catalog-expansion\milestone-8a\NEW-depth
.venv\Scripts\python.exe -m pytest -q tests/test_catalogue_8a_depth.py
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
```

The focused test passed; Ruff, formatting and strict mypy passed. No full
regression, Docker build, new comparison or production service call was run.
Changed files are this report, `backend/scripts/run_catalogue_milestone_8a.py`
and `backend/tests/test_catalogue_8a_depth.py`; ignored images and summary are
local only. The pre-existing unrelated untracked file is preserved. No pinned
asset, DAT, catalogue eligibility or historical artifact was modified.

Next implement and qualify the small complementary batch, with exact source,
colour, occupancy and connector evidence and deterministic tests, then measure
matched authored fidelity under predeclared constraints. This recommendation
does not waive the existing continuation or mechanical gates. The current
evidence has two real models, no independent novel real-model comparison,
and no physical stability or insertion-feasibility demonstration.
