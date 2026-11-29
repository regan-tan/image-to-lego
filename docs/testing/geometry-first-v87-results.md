# V8.7 continuous exterior refinement

V8.7 selected a mechanically connected hollow assembly with **7,498 parts**.
At the same 512 mm width, its head normalized combined depth loss decreased
**4.25% relative**, and its full-sculpture loss decreased **0.72% relative**.
The original 22-stud head remains visibly stepped, especially around the eyes,
mouth and crown. Geometry improved while mean head colour error rose slightly.
The acceptance status remains **incomplete**.

[Export manifest](../../artifacts/v8/human-bust-64-v87/artifact-manifest.json)
[Coloured comparison](../../artifacts/v8/human-bust-64-v87/head-comparison.png)
[Monochromatic comparison](../../artifacts/v8/human-bust-64-v87/head-monochromatic.png)
[Full sculpture](../../artifacts/v8/human-bust-64-v87/full-sculpture.png)

## Baseline and boundary evidence

The source hash is
`498b297b44ba6b4fce1547454290be06d2cd6ea977e46c266ba2c7d4f00f4456`.
The V8.6 artifacts confirm a 64 x 64 x 160 grid, 512 mm width, 8 mm
requested shell thickness, 6,785 subject parts and 599 foundation parts.
The baseline used 4,609 ordinary rectangular bricks, 2,774 rectangular plates
and one `3040b` across 15 part IDs, with only 0 and 90 degree orientations.
The nominal head crop intersects 1,982 placement envelopes. Of these, 988
have a one-stud footprint and 1,287 are full brick height. These counts
include buried placements.
The runner rebuilt its connector graph and matched its saved occupancy,
coverage and frozen fidelity before edits. The exact same 599 foundation pose
and colour rows appear in the final export. The original alignment, cameras
and head ROI carry forward. [Baseline verification](../../artifacts/v8/human-bust-64-v87/baseline-verification.json)
[Export audit](../../artifacts/v8/human-bust-64-v87/export-audit.json)

V8.6 scans continuous triangles along cell-centre lines to collect crossing
evidence and infer volume. The downstream binary masks discard the
triangle identity, position within a cell and local normal. The shell planner
uses those masks and local descending routes. Packing consumes only the
permitted shell and reinforcement, while V8.6 reconstruction scores local
continuous rays after generating candidate poses. Its 180 trials included 144
protected-space and 19 direct-support rejections, and recovered two net
shell cells. Of 1,846 missing shell cells, 1,845 had no occupied cell
directly below and 15 had no route in the one-stud model. The saved head
silhouette IoUs are 0.9698 source-to-discretized, 0.9918 discretized-to-LEGO,
and 0.9653 source-to-LEGO. Each figure compares its own pair of projections.

The new grid-aligned triangle index performs a separating-axis triangle-box
test after an AABB filter. It queries the cell and its 26 immediate neighbors,
at the centre and eight quarter/three-quarter offsets. Each sample records the
nearest point among those indexed triangles, unsigned distance, face ID and
normal. The mean unit-normal length gives orientation agreement and matching
face IDs retain visibility votes from the fixed camera frames. There were
27,865 sampled cells and 8,129 exact crossings absent from the historical
observed mask. The source has 405 boundary edges and four non-manifold edges
after the V8 source topology weld. Inside/outside stays unknown at the samples.
V8.6 classified zero confident interior cells and 111,671 inferred interior
cells. Fractional occupancy remains unspecified.

| Historically excluded observed cells | Full | Head |
| --- | ---: | ---: |
| Coherent crossing with triangle visibility evidence | 9,206 | 2,326 |
| Crossing without sampled triangle visibility | 126 | 0 |
| Crossing with orientation disagreement | 328 | 43 |
| Total | 9,660 | 2,369 |

All excluded historical observations have exact triangle-box contact. The
visibility count is evidence about sampled triangles. It cannot establish
volume on either side of a sheet, identify a defective sheet with certainty,
or tell whether a gap was intentional. V8.6 did not save individually labeled
openings. The unchanged historical protected mask therefore protects all
openings and all excluded boundary cells. The sparse evidence, historical
protection, permitted solid target, planned shell, reinforcement, intentional
cavity and foundation permission are saved independently.
[Boundary report](../../artifacts/v8/human-bust-64-v87/boundary-evidence.json)
[Excluded-boundary map](../../artifacts/v8/human-bust-64-v87/excluded-observed-boundary.png)

## Support, adaptive stock and mechanics

The solver alternates visible underfill and excess seeds and prioritizes
camera-supported errors, with additional weight for the fixed head crop.
Where a target point lies across a grid plane, it can try the first permitted
shell cell along the ray. The search considers upright bars up to four studs,
vertical infill and stepwise bridges to nearby studs. It can replace local
pieces and retile retained stock around a new primary part. It tries larger
rectangles for retained material and actual plate terraces where independent
plate levels can change the contour. Same-shape splits are excluded by the
changed-ray gate. Candidate selection uses depth gain per additional part.
Specialized ranking uses closest points on the actual reviewed part hull,
with an orientation penalty. Final scoring re-rasterizes changed poses and
occluding retained parts against the original cameras. The protection,
connectors, cavity, part cap, raw depth and missing-ray gates apply throughout.

The final strict pass considered 2,215 options across 118 seeds, scored 155,
and kept 56 patches. Of these, 46 were exterior support repairs and ten were
specialized fits. The rejected options include 1,404 protected-space, 437
lost-direct-support, 146 no-local-route, 37 insufficient-depth-improvement
and 62 lower-gain-per-part alternatives. Contour-only plate trims did not
survive the bust pass. Brick-to-plate changes did survive within structural
repacking, including replacing an existing brick with stacked bonding plates
to recover the adjacent surface. The synthetic test also verifies that a
standalone plate contour wins when the source supports it. There was no broad
colour pass. New poses use the existing source correspondence and verified
palette, and unchanged poses keep their V8.6 colours.
[Patch log](../../artifacts/v8/human-bust-64-v87/refinement.json)
[Support example](../../artifacts/v8/human-bust-64-v87/support-reconstruction.png)
[Brick-to-plate example](../../artifacts/v8/human-bust-64-v87/adaptive-replacement.png)

Ten `3040b` and one `11477` are installed. The `4286` and `15068` hulls
were evaluated but no fit survived. Lost direct support accounted for 35
recorded `4286` candidate outcomes and 47 `15068` outcomes. The original
V8.6 search generated protected-envelope candidates frequently and reached
its trial ceiling after only two local geometry acceptances. The first V8.7
strict trial ranked slopes successfully but missed rectangular bridging
opportunities and regressed nominal observed coverage. That trial is archived
under `artifacts/v8/human-bust-64-v87-initial-trial/`. The selected run used
the same baseline, resolution and limits with corrected local support
repacking and a guard against net loss of historical observed coverage.
There was no additional boundary permission stage. The open source evidence
did not establish a credible outside-target permission.
[Installed specialized geometry](../../artifacts/v8/human-bust-64-v87/specialized-parts.png)

| Material and mechanics | V8.6 | V8.7 |
| --- | ---: | ---: |
| Total parts / cap | 7,384 / 10,000 | 7,498 / 10,000 |
| Subject / foundation parts | 6,785 / 599 | 6,899 / 599 |
| Planned shell filled / 42,131 | 40,285 | 40,364 |
| Missing head shell / 9,979 | 671 | 592 |
| Observed cells missing inside the target | 648 | 601 |
| Observed cells missing inside the head target | 337 | 290 |
| Planned reinforcement filled / 2,781 | 2,653 | 2,653 |
| Intentional cavity cells retained | 67,605 | 67,603 |
| Connected components | 1 | 1 |
| Connector edges | 10,071 | 10,223 |

The selected assembly recovered 89 missing shell cells and exposed 10 new
nominal shell omissions. It recovered 57 historical observed cells and left
10 newly missing, a net recovery of 47. One patch at subject cell
`[30, 36, 88]` consumed two cavity cells, recovered three shell cells and
recovered one observed cell. The other 55 patches consumed zero cavity cells.
Overall shell coverage rose from 95.62% to 95.81%. Reinforcement coverage is
95.40%, and 2,502 parts remain under the cap. Historical solid coverage and
hollow acceptance are both incomplete.
Independent mixed validation reports zero collisions, protected-space
intrusions, unsupported, ungrounded, isolated, out-of-bounds or unevaluated
placements. All 880 foundation edges remain. Force-based stability, clutch
strength, tipping and human assembly feasibility remain unevaluated.
[Material and coverage](../../artifacts/v8/human-bust-64-v87/material-savings.json)
[Mechanical validation](../../artifacts/v8/human-bust-64-v87/mechanical-validation.json)
[Interior cutaway](../../artifacts/v8/human-bust-64-v87/interior-cutaway.png)

## Fidelity at fixed scale and cameras

| Measurement | V8.6 | V8.7 |
| --- | ---: | ---: |
| Full normalized combined depth loss | 1.1820% | 1.1734% |
| Head normalized combined depth loss | 0.7895% | 0.7560% |
| Head mean silhouette IoU | 0.9653 | 0.9688 |
| Head shared-ray mean absolute depth, mm | 3.685 | 3.573 |
| Head front / side shared-ray depth error, mm | 4.120 / 3.158 | 3.998 / 3.047 |
| Head front / side mean normal discrepancy, degrees | 45.534 / 34.640 | 45.565 / 35.001 |
| Head source-to-build / build-to-source mean visible distance, mm | 2.485 / 2.664 | 2.418 / 2.603 |
| Head symmetric visible surface P95, mm | 5.779 | 5.570 |
| Head missing / excess rays | 7,728 / 4,306 | 6,260 / 4,494 |
| Full missing / excess rays | 52,069 / 2,515 | 51,677 / 2,573 |
| Head mean compatible-ray CIEDE2000 | 9.944 | 9.968 |
| Full mean compatible-ray CIEDE2000 | 8.447 | 8.461 |

The same frozen 16 mm capped depth loss also decreased, from 1,818,117.79
to 1,805,267.29 mm-rays full and 1,312,832.37 to 1,262,548.86 mm-rays in the
head. Normalized losses use V8.6's width-scaled missing/excess-ray penalty.
The head has fewer missing rays and more excess rays, and front and side
normal discrepancies are slightly higher. The matched images show localized
recovery along the profile and lower face. The source comparison still shows
substantial blockiness in the facial features and incomplete crown detail.

The one orange part had 381 compatible head samples in both versions.
Its mean source sRGB was approximately (183, 144, 122) versus exported
(254, 138, 24), with mean CIEDE2000 of 19.26. Dark-bluish-gray samples were
unchanged at 13.39. Light-bluish-gray parts had mean error 19.87 to 20.20
with a slightly different set of matched rays, while dark orange was
12.60 to 12.64. These are colour-of-export groups of actual compatible
surface samples, with the sampled RGB and coverage recorded.
[Frozen fidelity and colour samples](../../artifacts/v8/human-bust-64-v87/fidelity-metrics.json)
[Depth error maps](../../artifacts/v8/human-bust-64-v87/continuous-surface-error-head.png)
[Missing observed map](../../artifacts/v8/human-bust-64-v87/missing-observed-surface.png)
[Crown](../../artifacts/v8/human-bust-64-v87/crown-closeup.png)
[High-error crop](../../artifacts/v8/human-bust-64-v87/high-error-closeup.png)

The error map uses red for excess depth, blue for recess, purple for missing
rays and orange for excess rays. The principal sheets use matched cameras,
crops and lighting and include the original source. All 1,330 sampled
head-visible V8.7 parts and all 1,227 V8.6 parts used checked-in LDraw meshes.
The full V8.7 preview uses 2,464 LDraw meshes and 5,034 nominal proxies
under the 450,000-triangle cap. The GLB decoded with 449,984 triangles.
All 12 PNGs decoded. Canonical JSON, LDraw poses, colours and inventory
reconciled for both assemblies.
[Canonical model](../../artifacts/v8/human-bust-64-v87/canonical-lego-model.json)
[LDraw](../../artifacts/v8/human-bust-64-v87/model.ldr)
[Parts inventory](../../artifacts/v8/human-bust-64-v87/parts-list.json)
[Visual GLB](../../artifacts/v8/human-bust-64-v87/incomplete-visual-LDraw-and-nominal-proxies.glb)

## Bounds and reproduction

The selected run took 110.735 seconds including startup. Boundary indexing
and diagnostics took 6.000 s and used 6,968,825 bounded operations. Refinement
took 17.485 s and reached the 155-ray-trial cap. The solver's per-seed ray
limit is three. Its global option limit is 12,000 and its support search bounds
are five plates down and eight frontier entries per layer. Cavity limits are
eight cells per patch and 420 across the pass. Final validation and comparative
fidelity took 18.062 s and render took 46.828 s. The 31 files total about
44.2 MB. Peak process memory was unavailable. The selected canonical model
is checkpointed before rendering; individual local acceptances are written
during refinement. [Durable run state](../../artifacts/v8/human-bust-64-v87/run-state.json)

The targeted conversion suite passed 194 tests, including the unchanged
capped-preview regression and seven new V8.7 tests. A separate wedge
mechanics, assembly and fidelity suite passed 43 tests. Repository lint,
application and runner mypy, and formatting for the seven Python files
touched here passed. Repository-wide formatting reports 34 unrelated files
that would be reformatted. The full backend test run stalled when the Windows
asyncio event loop tried to create its local socket pair, which reproduced
in an isolated artifact-route test. Docker build validation was blocked by
Docker Desktop access permissions.

Run from Windows CMD with the repository's installed backend virtual
environment. The destination must be fresh. Exit code 1 records incomplete
coverage and leaves the selected artifacts in place.

```cmd
cd /d "C:\Users\Regan\Desktop\image-to-lego-reliability\backend"
.venv\Scripts\python.exe scripts\run_geometry_first_v8.py ^
  --source "C:\Users\Regan\Desktop\lego-fidelity-experiments\inputs\sam_altman.glb" ^
  --expected-sha256 498b297b44ba6b4fce1547454290be06d2cd6ea977e46c266ba2c7d4f00f4456 ^
  --width-studs 64 --up-axis y --max-parts 10000 --construction-mode hollow-reinforced ^
  --refine-boundary --reuse-baseline ..\artifacts\v8\human-bust-64-v86 ^
  --output-dir ..\artifacts\v8\human-bust-64-v87-repro ^
  --max-stage-seconds 150 --max-wall-seconds 480
.venv\Scripts\ruff.exe check .
.venv\Scripts\mypy.exe app scripts\run_geometry_first_v8.py
.venv\Scripts\pytest.exe -q tests/test_geometry_first_v8.py tests/test_v83_refinement.py tests/test_v84_reconstruction.py tests/test_v85_foundation.py tests/test_v86_shell.py tests/test_v87_boundary_refinement.py
```

Changed source files are `v87_boundary.py`, `v87_refinement.py`,
`v87_inspection.py`, `v87_run.py`, `v8_inspection.py`,
`backend/scripts/run_geometry_first_v8.py` and
`backend/tests/test_v87_boundary_refinement.py`. The architecture and results
documents record the offline workflow and measured outcomes. Generated artifacts
are ignored by Git. Branch `feature/conversion-fidelity-improvements` still
tracks its original upstream; Git was used only to inspect status and diffs.
