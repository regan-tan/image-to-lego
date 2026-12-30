# V8 geometry-first conversion

V8 is an offline GLB-to-LEGO path for measuring geometry loss before and after assembly. The
32-stud private bust reached 98.26% target coverage with 1,402 parts and remained incomplete.
A separate 32-stud synthetic cylinder completed with 4,336 parts and a single connector component.

## V8.2 offline inspection

V8.2 takes the same fixed-scale classifications, bounded rectangular packing and mechanical
gates described below. The runner writes the accepted or diagnostic placement exports before
the optional appearance work. One placement list drives monochromatic and source-colour
previews, BOMs and LDraw exports.

- **Visual inspection.** A bounded pixel-centre depth buffer resolves triangle occlusion in
  five shared cameras at 800 × 800. Directional lighting and screen-space contact shadows
  reveal steps without changing positions or normals. Front looks from −Y, side from +X,
  rear from +Y and top from +Z. The perspective camera uses the historical direction.
  The output includes a mixed-geometry GLB in metre units and the LDraw assembly in LDU.
  The renderer prioritizes exposed placements when authentic triangles reach the existing
  preview cap, and records every proxy and its reason by placement index. The historical
  320-pixel raster, its original LEGO geometry policy and its four silhouette metrics remain
  separate. See [LDraw source provenance](../../part_geometry/README.md).
- **Resolution and depth.** The full grid derives from the chosen width and original aspect
  ratio. Reports distinguish the continuous source bounds, occupied target and final nominal
  cell envelope, including eight vertical regions. Optional oriented stud/stud/plate ROI
  bounds clip both inspection surfaces and leave packing inputs intact. First-surface
  orthographic depth comes from the original triangles versus the exposed nominal cell
  envelope on shared 400-pixel frames. Positive signed error is toward the camera. Absolute
  error uses shared pixels only, with counts for missing and excess rays. Distances from
  2,048 samples per surface retain their existing interpretation and sampling error.
- **Appearance.** The optional colour path supports one mesh primitive and instance with
  opaque glTF base colour. It uses embedded image and UV data retained by the mesh loader,
  linear base-colour factors, `TEXCOORD_0`, `KHR_texture_transform`, and glTF wrap modes.
  Filtering uses the magnification setting without mipmaps. Unsupported alpha, vertex
  colours, alternate UV sets, material extensions and multi-primitive sources explicitly
  fall back. Orthographic rays sample original surfaces and vote on the visible LEGO
  placement only when the first-surface depths are within 1.5 cell diagonals. Per-part
  channel medians select the nearest CIE Lab colour from verified catalogue pairs. Unmatched
  and nominal interior parts use verified Light Bluish Gray. The report includes samples,
  available colours and placement indices where the 10th–90th percentile range in an sRGB
  channel reaches 64 byte values.

### Ground policy

1. **Preserve the supplied source by default.** Keep the original source as the render and
   evaluation reference and let the normal volume classifier determine the target. Report
   the ground slab, its connection to higher triangles and its target/assembly retention.
2. **If the ground is confirmed extraneous**, introduce an explicit, reviewed removal option
   with a recorded face selection. Evaluate against both the unchanged source and the
   modified target so changes to sheet coverage remain visible.
3. **If a foundation is wanted**, treat it as an explicit construction addition with a
   bounded footprint, its own occupancy report and verified mechanical connections to the
   sculpture. It must respect protected openings. Any geometry outside the original target
   needs a separately opted-in foundation region and separate excess reporting.

V8.2 implements the first policy. The single 48-stud build and the evidence for this choice
are recorded in the [V8.2 results](../testing/geometry-first-v82-results.md).

### Candidates for surface refinement

| Part family | Render asset and orientations | Stud and receiver contract | Body and verification |
| --- | --- | --- | --- |
| 4286 straight slope | `4286.json`, official `4286.dat`; four upright quarter-turns | One source-backed top stud at (2.5, 0.5, 3), three curated receivers at (0.5/1.5/2.5, 0.5, 0), in local stud/plate coordinates | Existing directional slope prism and microcell collision proxy. V6 and the shared vertical connector contract evaluate it. |
| 41769 right wedge | `41769.json`, official unchamfered `41769a.dat`; four upright quarter-turns | M12A evaluates four top studs at x=0.5, 1.5, 2.5, 3.5, y=0.5, z=1, and five variant-specific LDCad-backed receivers at z=0. The four at y=0.5 use the same x values; the fifth is (3.5, 1.5, 0). These are the [corrected](../testing/wedge-41769-41770-correction.md) coordinates; M12A and M12B need revalidation with them. | M12A–M12C use a handed one-plate convex prism with positive-volume collision tests and restricted stud contacts. The shared catalogue still marks this part unevaluated. |
| 41770 left wedge | `41770.json`, official unchamfered `41770a.dat`; four candidate upright quarter-turns | Visible top and underside features exist. The reviewed 41769a receiver contract does not transfer without part-specific evidence. | Mirrored polygon suitable for fractional coverage research. Shared mechanics are unevaluated. |
| 15068 curved slope | `15068.json`, official `15068.dat`; four candidate upright quarter-turns | Two primitive references have distinct elevations. Mechanical stud and receiver coordinates remain unresolved. | Provisional quarter-cylinder body proxy and directional height approximation. Shared mechanics are unevaluated. |

Start with 4286 in a small, bounded surface neighbourhood selected by shallow depth error
or coherent local normals. Use actual part triangles for surface scoring alongside the
existing conservative body representation for overlap checks. Keep the dense rectangular
owner grid for the broad phase, including oriented candidate envelopes in the index. Before
substituting a shape, evaluate partial-cell occupancy, exact or conservative local body
overlap, protected space and transformed vertical stud contacts separately. Rebuild the
affected support edges and check global connectivity after each accepted local change.
Retain the original placement if any gate fails. The same bounded local edit model could test
splitting a rectangular exterior placement at a strong colour boundary, subject to the
part cap, verified palette and support gates. V8.2 introduces neither replacement step.

## Original V8 design and measurements

## V8.19 experimental initial-packing seam

V8.19 is incomplete and unbenchmarked. The offline experiment optionally supplies `packing_v8.pack_volume` with a
candidate-specific geometry scorer. The scorer consumes sparse visible source samples
and actual reviewed part triangles, de-duplicates claimed rays, and contributes only
after material, occupancy, and support checks pass. Joint exterior/support hypotheses
and a small deterministic layout beam are implemented in
`v819_initial_packing.py`. Authored multi-view evaluation remains authoritative; the
cheap score is calibration evidence, not a replacement metric. The default packer call
without `geometry_scorer` is unchanged, and this experimental seam is not used by
production conversion routing. It has no principal assembly or benchmark evidence and
must not be described as a completed capability. V8.9 remains the selected experimental
reference; V8.15 Arm B remains the strongest evaluated 64-stud diagnostic.

## Why physical resolution comes first

The recorded V6 bust results rose from a mean silhouette IoU of 0.684887 at 8 × 8 × 21 to
0.816118 at 14 × 14 × 36. M14A improved collision filtering, and its successful 14 × 14 × 36 run
took 126.960 s versus 352.486 s previously. At 23 × 23 × 57, M14B retained 140,401 placement
candidates, with 158,273 solver variables and 150,204 constraints. The bounded search returned
no incumbent. Recursive support closure ran for more than 20 minutes before interruption.
M15A required independent vertical columns. M15B tried multipart bridges but could find no
meaningful supported source coverage on the private bust. These observations motivate separating
physical sampling from placement search. [M14A](../testing/milestone-14a-locked-body-collision-filter.md)
[M14B](../testing/milestone-14b-high-resolution-feasibility.md)
[M15A](../testing/milestone-15a-incremental-packing.md)
[M15B](../testing/milestone-15b-multipart-packing.md)

| Existing contract | What V8 reuses or changes |
| --- | --- |
| V3 packs locally from occupancy, but its legacy brick representation uses a single plate of height. | V8 uses real catalogue body heights and a layer-local scan with bridging and joint staggering. |
| V4 optimizes projected coverage. V5 adds a hard cap and protected space. The reliable path couples its grid target to `maxParts / 4` and guards against grids above 250,000 cells. | Explicit dimensions determine the V8 grid first. The part cap limits placement only. Existing conversion routes and limits stay in their current modules. |
| V6 verifies local 4286 replacements. V7 can optimize connector connectivity with bounded fallback. | V8 composes the same connector transform and match rules. Its rectangular body mask and footprint index replace microcell expansion and whole-layer pair comparisons for this part family. |
| The existing watertight interior flood fill can return no trusted interior for an open mesh. | V8 uses three-axis parity with abstentions and records inferred volume separately. |
| M7–M13 distinguish projection, shape, mechanics, and objective alignment. Historical distance V1 caps surfaces at 20,000 triangles. V2 caps source triangles at 50,000 and uses chunked sample-to-triangle checks. | V8 uses its own aligned render metrics and compact surface samples. Historical definitions and records remain available for reproduction. |
| The worker serializer also orders instructions and runs insertion analysis. The client accepts a canonical model with optional instructions. | V8 emits the same client shape from one validated placement list, shares catalogue data and coordinates, and omits instructions. |

See [core.py](../../backend/app/conversion/core.py), [surface_grid_v4.py](../../backend/app/conversion/surface_grid_v4.py),
[physical_geometry.py](../../backend/app/conversion/physical_geometry.py),
[part_coordinates.py](../../backend/app/conversion/part_coordinates.py),
[buildability.py](../../backend/app/conversion/buildability.py),
[the M7–M8 review](lego-fidelity-architecture-review.md), and
[the M13F consistency audit](../testing/milestone-13f-evaluation-consistency-audit.md).

## Research reviewed

- Luo et al. assume a coloured voxel input, keep a three-voxel shell in their reported results,
  merge small bricks to initialize a layout, and split and remerge near vulnerable regions.
  Their separate force-and-torque analysis motivates a separate stability step. V8 uses a
  deterministic local construction pass and keeps a solid target for its first slice.
  [Legolization paper, §§3–6](https://www.cg.it.aoyama.ac.jp/yonghao/siga15/luo-Legolization.pdf)
- Zhou et al.'s abstract describes extracting planarity, repeated structure, and shape detail,
  adapting those features to the brick grid and selecting more than one family of shapes. The
  method motivates fitting visible regions separately from internal support.
  [Automatic Generation of Vivid LEGO Architectural Sculptures](https://doi.org/10.1111/cgf.13603)
- Generalized winding numbers can classify imperfect triangle meshes with reasonably consistent
  orientation. The fast variant uses tree-based approximation for soups and clouds. Both are
  credible alternatives when multi-axis parity leaves too many ambiguous cells. The current
  Python environment lacks SciPy and rtree and the slice adds no dependency. Projected scanline
  intersections use NumPy and also preserve evidence about odd crossings.
  [Generalized winding numbers](https://igl.ethz.ch/projects/winding-number/)
  [Fast winding numbers](https://www.dgp.toronto.edu/projects/fast-winding-numbers/)
- BrickLink documents aspect-preserving base size, orientation, wall and base thickness,
  layer-wise construction and a separate connectivity check. StableLego documents force-based
  checks and a Gurobi dependency. BrickGPT documents independent placement validity and
  physics-aware rollback for a different text-to-assembly workflow.
  [Studio Sculpture](https://studiohelp.bricklink.com/hc/en-us/articles/6508264220183-Sculpture)
  [StableLego](https://github.com/intelligent-control-lab/StableLego)
  [BrickGPT](https://avalovelace1.github.io/BrickGPT/)
- The project READMEs describe several useful workflows. hbmartin provides CLI-to-LDraw export,
  image-to-bricks describes plate-sized voxelization and repair passes, brickalize describes
  center and multipoint sampling plus shell extraction, Legolizer is a course implementation of
  Luo et al., and MakeYourBrick describes shell/detail targets and separate colour-aware tiling.
  [hbmartin/legolization](https://github.com/hbmartin/legolization)
  [image-to-bricks](https://github.com/RinoReyns/image-to-bricks)
  [brickalize](https://github.com/CreativeMindstorms/brickalize)
  [Legolizer](https://github.com/debilin/Legolizer)
  [MakeYourBrick](https://github.com/lloydkwak/MakeYourBrick)

V8 uses an independent implementation. No external repository code, datasets, or new geometry
assets were imported. The hbmartin project declares GPL-3.0-or-later, and image-to-bricks and
brickalize display GPL-3.0. StableLego declares MIT, and MakeYourBrick displays Apache-2.0.
Existing LDraw-derived geometry retains its checked-in CC BY 4.0 provenance. Part geometry and
snapping evidence require independent mechanical review before a part family is enabled.
[Local asset provenance](../../part_geometry/README.md)
[LDraw Contributor Agreement](https://www.ldraw.org/article/349.html)
[LDraw official library](https://library.ldraw.org/)
[LDraw type 1 format](https://www.ldraw.org/article/218.html)
[LDCad shadow library](https://www.melkert.net/LDCad/tech/shadowLib)
[Local connector evidence](mechanical-calibration-source-corpus.md)

## Implemented pipeline

```mermaid
flowchart TD
    A[GLB and explicit physical size] --> B[Mesh diagnostics and uniform millimeter transform]
    B --> C[Three-axis volume classification]
    C --> D[Target and protected masks]
    D --> E[Layer-local brick and plate packing]
    E --> F[Indexed body and connector validation]
    B --> G[Aligned previews and fidelity]
    D --> G
    F --> G
    G --> H[Canonical or diagnostic JSON, BOM, and LDraw]
```

### Physical scale and volume

The input up-axis maps to model Z using the existing orientation convention. V8 translates the
oriented minimum to the origin and applies a single physical scale. A stud is 8 mm, a plate is
3.2 mm, and a three-plate brick is 9.6 mm high. The `--width-studs` presets of 16, 32, 48 and
64 correspond to 128, 256, 384 and 512 mm. `--width-mm` accepts other positive sizes.
Depth and height follow the source aspect ratio and round upward to bound the grid. An explicit
`--grid WIDTH DEPTH PLATES` is an envelope. The tightest axis limits isotropic scaling, and
unused space stays at the positive end of other axes. The occupied extent can differ from the
grid envelope when source detail falls below a cell.

The existing GLB loader resolves scene transforms. A separate topology copy welds coincident
positions irrespective of UV or normal splits. It records edge-adjacent components, degenerate
and duplicate triangles, opening edges, non-manifold edges, winding consistency and visual
metadata. Only scan participation changes for degenerate and duplicate faces. Evaluation uses
the original loaded triangles in the shared physical transform. There is no hole repair,
component pruning, or self-intersection detection.

For each axis, V8 tests jittered center scanlines inside each projected triangle's bounding
rectangle. It collects and sorts depth intersections, coalesces coincident hits, and uses
even-odd intervals to vote on centers. Odd lines abstain. Two interior votes admit a watertight
center. For open meshes two interior votes also require zero outside votes, and the result is
labelled inferred. Two exterior votes with zero interior votes mark exterior. Other evidence
remains uncertain. Both hits of a closed interval in the same cell can preserve a thin feature
even when the center falls outside. Observed surface crossings are stored separately from
center classification, and all cells outside the target are forbidden to placement. An open
source with zero unanimous interior centers produces diagnostics and fails the packing gate.
Sampled faces can be missed, especially disconnected sheets or features narrower than the
lateral scan pitch. An inferred solid can still misinterpret a defect as volume.

### Layer-local construction and mechanics

For each lowest unfilled layer, overhang anchors precede cells over seams, then ordinary
supported cells. A candidate covers the anchor and fits wholly in the available target. Above
ground it needs at least one lower stud location. Ranking prefers covered overhang cells,
joining distinct connector components, covered volume, and crossing joints. A compact owner
grid stamps each accepted rectangular body. Union-find scores potential joins, while the
independent validator reconstructs geometry and verifies contacts using the shared connector
rules. Ties and scan ordering are deterministic.

The validator checks catalogue identity, quarter-turn transforms, grid bounds, nominal body
collisions, part cap and protected cells. It indexes the bottom footprint of each placement to
find potentially mating lower parts and calls the existing connector matcher. It reports
direct support, paths of downward support to Z=0, connected components, the largest component
fraction and isolated parts. Multiple grounded components still fail. A successful run
requires full target coverage and one supported, grounded component. A hard cap returns a
diagnostic layout with a cap reason. That result records the greedy layout's limit and does
not solve for the minimum attainable part count. Stability, clutch force, stud-body contact
outside the rectangular mating contract and assembly sequence feasibility are outside this
validation scope.

| Catalogue group | V8 capability |
| --- | --- |
| Rectangular bricks | 3001, 3002, 3003, 3004, 3005, 3010, 3622 |
| Rectangular plates | 3020, 3021, 3022, 3023, 3024, 3623, 3710 |
| 4286 slope | V6 has a source mesh, body proxy and curated vertical support. V8 requires a geometry-aware candidate mask and collision gate before admitting it. |
| 41769a / 41770a wedges | Both have checked-in render assets. M12A–M12C verify a narrow one-variant offline contract for 41769a. The shared catalogue still excludes both wedges from general rectangular packing. |
| 15068 curved slope | Render asset available. The current curve proxy and unresolved connector semantics require review before fitting. |
| Jumpers, brackets, tiles, SNOT and other surface parts | Require source-backed occupancy, legal orientations, transformed connector metadata, an export coordinate frame and tested mechanical acceptance. |

All admitted pieces use catalogue-verified light bluish gray. The current source appearance
inspection records material and base texture availability. Feature colour sampling, palette
optimization and surface-to-part assignment are future work. The original GLB retains the
appearance information.

### Resource and measurement boundaries

The input defaults are 16 MiB, 100,000 triangles and 300,000 vertices, with CLI options for
stricter bounds. Defaults for the grid and sampling are 1 million cells and 6 million work
units. Sampling counts projected tests, collected hits and center votes. The scan uses
65,536-test chunks and compact arrays. The default placement ceiling is 10,000 with 2 million
local evaluations. At most one best candidate is retained per anchor, so there is no candidate
cache to tune. A candidate touches at most a 4 × 2 × 3 body. Geometry subdivision and all-grid
triangle comparisons are avoided. Sorting per-axis hits costs O(H log H) for H hits, and
prefix sums and dense data scale with grid cells. Validation on nonoverlapping layouts visits
body and connector neighbours locally. Diagnostic overlap sets can grow with actual overlaps
and are bounded by the number of placements and their footprints.

The renderer defaults to 450,000 triangles per representation and 320 × 320 pixels per view.
LEGO views use the checked-in LDraw mesh for 3001 when budget allows and nominal body proxies
for other parts. The render is depth-sorted rasterization, so intersecting triangles can have
incorrect local shading order. A parent subprocess supervisor records stage transitions and
terminates the worker if the 75-second stage or 180-second process default expires. Geometry,
packing and validation records are written independently as their stages finish. The terminal
status distinguishes completed, incomplete, failed, interrupted and resource exhausted.

Previews share one physical frame and four cameras. V8 reports front, side, top and perspective
silhouette IoU for source-to-target, target-to-LEGO and source-to-LEGO. It reports occupied
target coverage and excess nominal body cells. Distance measures use 2,048 deterministic,
area-weighted samples per exposed surface, reusing the benchmark sampler. Batched nearest
sample-to-sample distances approximate symmetric physical distance. They have a sampling error
floor, especially when two near-identical envelopes have different face tessellations or areas.
The LEGO distance surface is the exposed nominal body envelope. Depth differences,
fractional occupancy and independently referenced source volumetric IoU are unavailable.

## Offline observations

| Workload | Grid | Parts / cap | Coverage | Connector gate | Runtime |
| --- | --- | ---: | ---: | --- | ---: |
| Private bust, verified source digest | 32 × 32 × 80 | 1,402 / 3,000 | 13,981 / 14,228 (98.26%) | 42 components, 95.86% largest | 6.69 s total stage time |
| Existing synthetic cylinder | 32 × 32 × 96 | 4,336 / 6,500 | 75,648 / 75,648 | 1 component, passed | 12.63 s total stage time |

The private run's construction took 1.17 s. It recorded 2,584 connector edges and zero
nominal body collisions, protected cells filled, unsupported placements or ungrounded
placements. With 247 uncovered target cells and 42 components, only diagnostic JSON, BOM and
LDraw files were written. The source contains a broad near-planar ground sheet. The paired
volume policy retains only part of that sheet in the target. Source-to-target IoU was 0.965286
front, 0.945305 side and 0.596476 top. Source-to-diagnostic LEGO IoU was 0.963427, 0.938093 and
0.596476 on those views, with 0.887351 in perspective. These V8 metrics use different
rasterization and physical alignment from the frozen V6 metric and do not establish an
improvement over V6. The single private run was at 32 studs. No external converters or
paid services were used. The positive synthetic result establishes a working conversion and
export path at several thousand parts.

## Reproduce on Windows CMD

From the repository root, with the existing backend environment installed:

```cmd
cd backend
set "UV_CACHE_DIR=%CD%\.uv-cache"
uv run --offline --no-sync python scripts\run_geometry_first_v8.py --source "C:\Users\Regan\Desktop\lego-fidelity-experiments\inputs\sam_altman.glb" --expected-sha256 498b297b44ba6b4fce1547454290be06d2cd6ea977e46c266ba2c7d4f00f4456 --output-dir "..\artifacts\v8\human-bust-32-repro" --width-studs 32 --up-axis y --max-parts 3000 --max-wall-seconds 180 --max-stage-seconds 75
uv run --offline --no-sync pytest -q tests\test_geometry_first_v8.py
```

Choose an empty output directory for each run. Start with `run-state.json`, then inspect
`comparison.png` and `volume-sections.png`. The compressed masks provide full-resolution
source classes and sampled crossings, protected cells, target, actual occupancy, missing cells
and ground contact. A completed run gets `canonical-lego-model.json`, `parts-list.json` and
`model.ldr`. Diagnostic exports carry a filename prefix and an internal status. The observed
run outputs are in ignored directories `artifacts/v8/human-bust-32` and `artifacts/v8/cylinder-32`.

## Verification

The V8 suite passed 18 tests, including 64-stud sampling, deterministic packing, a supported
bridge, ring void and open mesh classification, canonical export, hard timeout and interruption.
Twenty-nine selected V3–V7, fidelity, M14B, M15A and M15B regressions passed. Backend Ruff lint,
mypy for the application and V8 runner and tests, and formatting for the five V8 Python files
passed. The repository-wide formatting check reported existing differences in 34 other files.
The existing frontend Zod schema accepted both the completed synthetic and private diagnostic
JSON. Docker build verification was blocked by local Docker permissions.
The full backend run and a broader conversion regression run were interrupted after prolonged
execution. The completed targeted regression command was:

```cmd
uv run --offline --no-sync pytest -q ^
  tests/test_converter.py::test_v3_target_parts_approximately_changes_part_count ^
  tests/test_surface_grid_v4.py::test_v4_is_the_default_algorithm_version ^
  tests/test_surface_grid_v4.py::test_reliable_version_is_explicit_and_preserves_a_hard_cap ^
  tests/test_surface_grid_v4.py::test_shape_aware_version_is_explicit_and_uses_the_reliable_fallback ^
  tests/test_connectivity_experiment.py::test_v7_requires_an_explicit_hard_part_limit ^
  tests/test_connectivity_experiment.py::test_v7_cylinder_improvement_survives_the_production_conversion_entry_point ^
  tests/test_fidelity.py tests/test_m14b_high_resolution_feasibility.py ^
  tests/test_m15a_incremental_packing.py tests/test_m15b_multipart_packing.py ^
  --basetemp ../artifacts/v8/pytest-conversion-focused
```

## Initial V8 follow-up plan

Use the uncovered-cell and connector diagnostics to evaluate a deterministic split-and-replace
pass in small neighbourhoods around ground seams and overhangs. Distinguish the planar source
sheet from the bust volume explicitly before testing any optional foundation policy. Hold scale
and budget fixed while testing whether local repair recovers target coverage and produces one
component. Once that works, use boundary-only fractional sampling to score 4286 replacement
against the original surface, including missing and excess volume, bidirectional distance,
normal mismatch and protected-space checks. Hollowing, larger catalogues, colour, force-based
stability, insertion planning and production integration remain subsequent work.

## V8.4 offline local reconstruction

V8.4 resumes the verified V8.3 canonical placements. The same mesh, physical
alignment, target and protected mask feed both evaluations. Five fixed
orthographic frames rank observed missing cells and protrusions. Each patch
trials small upright shapes or one- and two-layer rectangular bonds. The
remainder of cut rectangular stock is re-tiled locally. Curved candidates may
trim one plate of displaced stock above their footprint. Upper connections,
lower connections and any new support paths still have to pass the mixed-body
checks.

An accepted patch reduces capped first-visible depth loss by at least 0.2 mm
per changed ray across at least six changed rays, with no aggregate increase
in either the full frame or the optional ROI. Crops include all retained parts
along their projection rays, so a part uncovered by the patch can occlude
the reference just as it does in the independent whole-model raster. Missing
and excess rays each cost 16 mm. Continuous body hulls are used for fitting,
positive-volume cell masks for protection, and original LDraw meshes for
the visual exports within the existing triangle budget.

The supported catalogue adds 3040b, 11477 and 15068 in upright quarter turns.
Body overlap, reserved-envelope collisions and lost external attachments
are screened before scoring. The final validation rebuilds the connector
graph from every placement and checks each saved component's membership.
The atomic checkpoint records accepted replacement poses in application
order. The existing supervisor caps stage and process time. Run results,
provenance and Windows CMD reproduction are in
[the V8.4 evaluation](../testing/geometry-first-v84-results.md).

## V8.5 offline connected foundation

V8.5 loads both saved V8.4 canonical models, verifies their source hash and
transform, reclassifies the source masks, and rebuilds the mixed-part graph.
Ground-plane placement is a separate check from connector compatibility. The
builder probes each usable receiver against a verified 1 × 1 stud, then places
verified 2 × 4 plates over selected contacts. Row spans connect through a
common column. Verified 1 × 2 plates bridge each seam in the row-and-column
connection tree, using an interior column for the cross-row bonds so the
bridges cannot collide. The lower layer is open between the bridges.

The foundation permission mask applies solely below the original source
plane. Canonical exports translate the subject up by two plates. Subject
measurements reverse this translation and use the original source and camera
frames. The full-assembly evaluation includes the new foundation in those
same frames. The independent connector rebuild checks every translated
ground placement's attachment, the foundation's own connectivity, and
preservation of the original subject's connector edges. The conversion's
exact target-coverage gate still determines completion alongside the existing
mechanical gates. Structural stability, clutch, tipping and human insertion
remain unevaluated.

This replay uses the existing offline process supervisor. It has no search
or production entry point. See the [V8.5 results](../testing/geometry-first-v85-results.md)
for the measured run and Windows CMD reproduction.

## V8.6 offline hollow construction

`--construction-mode hollow-reinforced` keeps the original V8 solid classification
and observed crossings. The removable core must be supported by a full box of
interior evidence around each candidate cell. The box radius rounds up the
requested thickness independently on 8 mm stud axes and the 3.2 mm plate axis.
At 8 mm the radii are one stud in X and Y and three plates in Z. The mask uses
zero padding and treats observed crossings, protected voids and uncertain cells
as exclusions. For open meshes only unanimously inferred interior can qualify.
This retains more stock at corners, around openings and in thin features. The
thickness describes the discrete plan. Missing occupied cells and nonrectangular
parts can reduce the material actually present at a particular location.

The support pass first marks layer-local routes to the original ground plane
through vertical steps and one-stud lateral bonds. A descending pass requests
interior stock only where an intended shell or support cell needs a route.
Adjacent demands can share a one-stud bridge, with ties broken deterministically.
The unchanged rectangular packer assembles the mask bottom-up and prefers
overhangs and connector seams at each layer. The planning pass does not reserve
part footprints. The selected packing can block a planned bridge, which leaves
an explicit coverage defect. The existing bounded local reconstruction attempts
to recover visible defects while retaining ground parts and parts intersecting
required reinforcement. Colour splits run through the existing connector checks
and tile the original rectangular body. The V8.5 foundation adds an independent
permission mask and attaches through verified receivers without moving any
part relative to the subject.

The solid mask, shell, reinforcement, intentional hollow, occupied subject and
foundation are saved independently. Historical exact completion still requires
the original solid target to be covered. Offline `hollowAcceptance` requires a
nonempty intentional hollow, complete planned shell and reinforcement coverage,
one nominal connector component without isolated or invalid parts, a valid
foundation when requested and no construction resource exhaustion. Observed
surface gaps are counted both inside and beyond the permitted target. The
fractional diagnostic is deferred and the original protection applies throughout.
An 8 mm plan and nominal connector checks do not establish force-based stability,
clutch strength, tipping resistance or human assembly feasibility.

The shell-first material allocation and bounded local edits draw on the
initialization and refinement ideas in [Luo et al., §§3–6](https://www.cs.columbia.edu/~yonghao/siga15/luo-Legolization.pdf).
Their force-and-torque analysis is outside this implementation. Measurements and
Windows CMD reproduction are in the [V8.6 results](../testing/geometry-first-v86-results.md).

## V8.7 continuous boundary refinement

The offline runner starts from the saved V8.6 canonical placements, foundation,
source frame and shell masks. It verifies the source digest and rebuilds the
baseline connector graph and occupancy before accepting any edit. Historical
coverage and the source-relative camera frames carry forward.

```mermaid
flowchart LR
  A[Continuous source triangles] --> B[Bounded source boundary samples]
  A --> C[Saved V8.6 volume and protected mask]
  C --> D[Saved shell, reinforcement and cavity]
  D --> E[Saved packing and foundation]
  B --> F[Rank local exterior repairs]
  E --> F
  F --> G[Check the local parts and connectors]
  G --> H[Evaluate the changed continuous rays]
  H --> I[Rebuild whole assembly and compare frozen fidelity]
```

The boundary index bins triangle-box intersections and queries nine points in
and immediately around boundary cells. It retains closest-triangle positions,
unsigned distances, normals, orientation agreement and triangle visibility from
the existing camera frames. Samples remain unknown for inside/outside. The
historical protected mask is the only exterior permission boundary. The
boundary evidence is kept independently of the permitted volume.

Repairs start at visible recesses and excesses. The solver can replace
intersecting stock, use a multi-stud bridge or descend from the proposed part
to nearby verified studs using a bounded support search. It uses plate
contours and reviewed slope hulls where the changed depth rays justify the
additional material. Local transactions preserve existing connectors and the
foundation interface. A whole-assembly rebuild and unchanged full/head
fidelity definitions determine whether to select the candidate. The
[measured V8.7 result and CMD reproduction](../testing/geometry-first-v87-results.md)
records which repairs survived and the remaining limitations.
## V8.8 physical poses and regional feasibility

The V8.8 runner is offline. It uses the frozen V8.7 assembly as its selected
checkpoint and reports migration, construction fixtures, and regional trials
in separate artifacts. The production converter continues to use its existing
placement contract.

| Responsibility | Existing V8 path | V8.8 experiment |
| --- | --- | --- |
| Placement, structural occupancy and support | `core.GridPosition`, `BrickPlacement`, `packing_v8`, `v83_mechanics.AssemblyIndex`, `v84_parts`, `v85_foundation` | Exact LDU pose adapter and a separate sparse physical fixture validator |
| Visual source and transforms | `part_coordinates`, `ldraw_importer`, `part_geometry`, `v8_outputs`, `v8_inspection` | Authored LDraw coordinates decoded from exported type-1 rows |
| Connectors | `connector_evidence`, `mechanical_connectors`, `buildability`, `v84_parts` | Exact positions and signed-axis directions with curated upright engagement pairs |
| Material permission | V8.6 shell plan and V8.7 boundary evidence | Positive-volume intersections with strict historical permission |
| Geometry and candidate evaluation | `geometry_first_v8`, `v83_surface`, `v84_reconstruction`, `v87_refinement`, `v87_run` | Three matched regional trial arms reusing frozen local depth scoring |

`v88_pose` stores integer LDraw units along right-handed application +X,
+Y and +Z. +Z points up. A stud is 20 LDU (8 mm), a half stud is 10 LDU
(4 mm), a plate is 8 LDU (3.2 mm), and a brick is 24 LDU (9.6 mm).
Convert grid units before applying a rotation. Matrices are row-major proper
signed permutations with determinant +1. The pose origin is the part-local
bottom corner carried through the rotation. A rotated corner can differ
from the minimum world footprint coordinate.

World application `(x, y, z)` maps to LDraw `(x, -z, y)`. The part-source
basis for an X-longitudinal part maps source `(x, y, z)` to local
`(x, z, -y)`. The audited Z-longitudinal legacy parts use
`(z, -x, -y)` and their known part-specific source origins. The latter map
preserves the handedness of the historical type-1 export. Legacy visual
assets normalize the symmetric width of those parts in the opposite
direction. The migration checks the authentic vertex locations for the
actual moulds in the saved assembly. Its tolerance is 0.00002 LDU, which
covers six-decimal rounding of application grid units.

The physical JSON schema records exact identity, colour, source basis,
source origin, rotation and translation. The V8.7 migration can map back to
legacy semantics. The half-stud fixture's `legacyFrontendCompatible` flag
is false. The visual GLB is decoded from the physical LDraw transforms
and uses the existing application-to-glTF axes and metres.

The fixture's sparse buckets accept several body references per coarse
cell. Box intersection checks positive volume using integer coordinates.
A separate conservative stud sweep checks clearance and allows contact
only with the exact engaged receiver. The fixture requires two grounded
standard studs under the jumper and direct jumper anchoring for the
half-stud cap. Full-cell, centre and any-positive-volume counts have separate
definitions. Centre membership uses half-open bounds so a shared face
belongs to at most one body. Reviewed collision bodies and authored LDraw
visual triangles serve different purposes.

The regional validator evaluates jumper configurations against the frozen
upright subject. Both end receivers must align with existing flat studs.
A regional trial may swap a same-footprint 3023 plate after checking
that the plate has no upper attachment and the two lower engagements
are preserved. Other retained legacy envelopes stay reserved, and
unreviewed cap stud clearance is rejected. Historical openings and all
other forbidden cells retain strict protection. The saved open source
contains no local inside/outside classification suitable for granting
additional permission.

The matrix and connector transforms can express six Cartesian directions.
The fixture catalogue admits upright parts. A sideways part needs a
reviewed attachment and anchoring rule, collision geometry and colour
evidence before admission. The current regional path leaves whole-assembly
offset replacements and general mixed nonrectangular narrow-phase
validation outside the admitted scope. See the
[V8.8 results and reproduction guide](../testing/geometry-first-v88-results.md).

## V8.9 offline local reconstruction

V8.9 starts from the saved V8.7 placements, masks, source alignment and
evaluation cameras. The runner verifies the frozen export and replays V8.8
before testing deterministic reconstruction on the original and holdout
regions. Production conversion keeps its own entry points.

The permission experiment requires a bounded, connected, oriented, closed
convex boundary supported by the original faces. It uses supporting planes
for side classification and adaptive box intervals for exterior volume.
The historical allowed mask stays intact. Protected openings, intentional
hollow cells and unknown side classifications block exceptions. The bust's
open topology prevents certification, so both experimental-permission arms
are gated and the bust keeps strict protection.

The joint search starts from reviewed upright hulls and exact connector
planes. It tries neighboring plate bridges, alternate specialized heights
and two tiling orders for rectangular stock cut by the patch. The physical
jumper branch checks the two section-reviewed interfaces with exact LDU
poses. The mixed diagnostic separates nominal collision, retained
envelope reservation and unverified stud interference. Specialized stock
with unresolved clearance keeps its reserved envelope.

Whole-bust integration uses independently rebuilt upright transactions.
It preserves the foundation and checks its exact interface coordinates.
The runner recaptures both frozen camera sets before advancing the
checkpoint and reseeds near accepted patches using the new error frames.
The checkpoint can resume export after revalidation. The acceptance
contract covers forms, clearances and connections measured under the
reviewed nominal geometry. Clutch, assembly sequence and real-world
stability remain unevaluated. See [the V8.9 results](../testing/geometry-first-v89-results.md).


## V8.10 offline surface-first study

V8.10 independently reconstructs the V8.9 reference from its canonical
poses, the V8.7 material archive and the original continuous mesh. The
runner checks the entirety of the V8.9 checksum manifest, exact serialized
foundation rows, engagement coordinates, LDraw poses and inventory. The
V8.7 cell-centre coverage conventions and positive-volume material checks
remain distinct.

The regional experiment freezes a source-sample and camera archive before
candidate evaluation. A 25-pixel crop uses the pixel centres from one
historical head camera. The 3D window also has a fixed depth range. Geometry
is measured on authored LDraw triangles and the original source surface.
The full and head historical depth gates use the original reviewed nominal
assembly bodies and all frozen views. Those two measurements have different
purposes and units of comparison.

The geometry-only search sets a candidate exterior pose first and measures
it in a contextual replacement window. The original stock intersecting the
nominal body or its conservative enclosure can be temporarily omitted.
Strict material permission, actual reviewed engagement and historical
sampled fidelity are then evaluated by the construction arms. Authored
wing plates and sideways curved slopes are evidence of visual geometry
only. This study leaves their orientations and mixed bodies outside the
mechanical and export registry.

The upright surface-first planner keeps a bounded beam of exterior poses.
It searches plate bridges at exact receiver planes, may replace nearby
rectangular stock and tries two tiling orders for the remaining footprint.
The mixed planner starts at the exact cap pose, deduces the jumper receiver
plane and tests a ground path through a new 1-by-2 anchor with alternative
bearing routes. It retains each verified connector location on the cut
boundary. Nominal collision, conservative reserves, stud clearance,
historical protection, cavity occupation and the part cap are checked before
any proposal can enter whole-assembly evaluation.

```mermaid
flowchart LR
    A[Frozen source and V8.9] --> B[Authored exterior geometry]
    B --> C[Geometry-only regional measurements]
    C --> D[Candidate exterior poses]
    D --> E[Retile stock and plan exact anchors]
    E --> F[Review permission, interfaces and grounding]
    F --> G[Evaluate frozen regional and whole-assembly gates]
    G --> H[Retain V8.9 or checkpoint a passing upright assembly]
```

The bounded pilot does not infer signed material classification near open
source topology. It reports archived crossing evidence and distance to
topological defects as confidence diagnostics. Temporary geometry-only
configurations are excluded from canonical assembly exports. See the
[V8.10 results and reproduction guide](../testing/geometry-first-v810-results.md).

## V8.11 offline visibility and physical approximation

The V8.11 runner starts from the verified V8.9 checkpoint and reopens the
V8.10 frozen regional records. It replays the same placements and removal
IDs under the historical control, reviewed positive-volume intersection
accounting, and a candidate-local approximation screen. A fourth arm
retains authored triangle scores for geometry-only capability analysis.
The mechanical replay separately evaluates the mixed interfaces, stud
clearance and stock grounding. Its material-independent graph probe
uses a temporary permission copy and a dry-run transaction.

Sparse first-hit queries use the original aligned source triangles. Six
orthographic directions record the first hit, winding and crossing count
at a probe. A local nearest-triangle query records unsigned distance and
normal dispersion. A topology-only welded index locates nearby open,
non-manifold and orientation-defect edges. No-hit rays are unobserved,
and the space behind a visible face has unknown occupancy.

The fixture-calibrated approximation screen is limited to reviewed
nominal boxes near a locally complete plane. It requires coherent
source triangles, clearance from edge defects and consistent front and
rear crossings on three independently directed rays. The runner measures
the positive half-space volume of the full body and applies separate
deviation, volume, excess-ray, cavity and uncertainty limits. An
authored visual enclosure supplies diagnostic bounds. Reviewed upright
profiles use piecewise integration for nominal overlap with each historical
cell. Curved source patches and unclassified openings remain outside the
planar certificate.

The experiment retains the historical material mask and separates local
material evidence from connector, colour, foundation and export
requirements. The four fresh windows use frozen cameras and avoid prior
reconstruction neighborhoods. No bust candidate earned an approximation
exception in this run. The selected assembly remains V8.9. The separate
96-stud capped preview is an incomplete resolution control. See the
[V8.11 results and reproduction guide](../testing/geometry-first-v811-results.md).

## V8.12 adaptive reconstruction experiment

The [offline V8.12 report](../testing/geometry-first-v812-results.md) compares
feature-aware stock layouts at 64, 80 and 96 studs under a combined
10,000-part ceiling. V8.9 remains the frozen fallback. The experiment
derives a smaller shell demand from the original classifier and reserves
backing, reinforcement, exterior and cavities using the existing material
rules. It compares bounded stock layouts before reconstruction, reserves the
measured cost of a bonded foundation and budgets local surface patches with
the remaining capacity. The benchmark ROI only frames evaluation. Feature
scores use mesh and projected-cell evidence from the entire source.

## V8.13 checkpoint coverage and consolidation

The offline V8.13 runner replays the 80-stud V8.12-B checkpoint and
checks the archived source, physical poses, foundation and material
masks. It keeps the original centre-occupancy coverage definitions and
tracks reviewed partial body intersections separately. Its global
queue starts at unoccupied permitted cells, activates rectangular stock
through exact stud planes and can commit support and upper material
in one transaction. An optimistic attachment pass permits competing
routes to overlap for capacity estimation. Actual transactions and the
independently rebuilt final graph enforce clearance and the 10,000-part
cap.

A separate consolidation arm preserves nominal body and colour for exact
replacements. It also probes fully permitted non-projected backing
substitutions. Both require complete ownership of the replaced stock
and preserve external engagement coordinates and the frozen ground
interface. The tested one-piece substitutions saved zero parts at this
checkpoint. Direct recovery improved historical coverage and kept the
80-stud fidelity gains, but left both adaptive and historical deficits.
V8.9 remains selected. The offline runner, tests and diagnostics leave
the production converter and deployment contracts outside the experiment.
See the [V8.13 results and reproduction guide](../testing/geometry-first-v813-results.md).

## V8.14 support-aware construction and coordinated retiling

The offline V8.14 runner holds the 80-stud source transform, evaluation
cameras, material masks, coverage thresholds and 10,000-part cap fixed.
It compares the V8.13 insertion queue with two ways to replace whole
rectangular owners in regions selected before search. Ground receivers
and specialist placements stay fixed during local search. The window
expands to fit selected owners in full. Retained owners continue to
reserve their complete envelopes.

The deterministic search and CP-SAT use the same bounded pool. The
pool gives priority to stock intersecting old occupied cells, adaptive
omissions or up to three plate levels of possible support below them.
Every old body cell stays covered in its original manufactured colour.
The CP-SAT model constrains envelopes, exact retained engagements,
ascending support and part count. It has both a wall-clock deadline
and a deterministic work limit. The existing mechanical index checks
each proposed arrangement before commit. Independent foundation and
whole-assembly reconstruction checks the resulting assembly.

The runner also reproduces the compact V8.12 preflight layout and
tests one initial layout with connector lookahead. The packer scores
required material inside each candidate and the direct or adjacent
bridge opportunities at its actual upper stud plane. It uses the
same historical permission at all stages. The recovery pass spends
slots on adaptive gains or shared backing needed for an immediate
adaptive gain. Conditional rectangular capacity bounds are then
recomputed from the resulting layouts. Full and head gates retain
their original denominators.

Local mechanics certify nominal attachment and clearance. Authored
GLB, LDraw, and pose/inventory audits verify the exported assembly.
The [V8.14 results and reproduction guide](../testing/geometry-first-v814-results.md)
records the measured coverage, appearance and promotion decision.

## V8.15 same-scale construction benchmark

V8.15 replays the selected 64-stud assembly beside the archived V8.12-A
diagnostic. It verifies the source transform and the original historical
and adaptive demand masks before choosing regional windows. Fixed-layout
reachability starts at the assembly's existing studs and respects existing
envelopes. The separate empty-volume calculation starts at every permitted
floor cell and permits mutually overlapping alternatives. The difference
estimates fixed-layout lock-in under the tested upright rectangular stock
and historical permission.

The ordinary V8.14 lookahead is the matched control for fresh packing.
The planned arm traces a finite set of difficult demand candidates down
through verified connector planes. A route can join previously reserved
stock or use a checked ascending chain from the control. The bottom-up
packer reserves the bodies before choosing ordinary stock and installs
the planned placements at their actual connector heights. A single
support can serve more than one verified exterior receiver.

The regional control preserves exact old bodies, colours, and external
engagement coordinates. The alternative preserves covered adaptive and
visible material, preserves both historical reinforcement counts, and
keeps the ground interface exact. Other retained owners must keep an
engagement in every original direction and pass the independent
transaction validation. The shortlist can carry a high-value placement's
ascending dependencies. Changed patches must also pass local
source-relative depth, silhouette, normal, and colour tolerances.

The runner reuses the independent full-assembly and export checks,
keeps evaluated checkpoints separately, and applies the frozen promotion
policy at 64 studs. The [V8.15 results and reproduction guide](../testing/geometry-first-v815-results.md)
records the controlled and principal comparisons.

## V8.16 dependency-driven reconstruction

The V8.16 offline runner verifies the 64-stud V8.9 and V8.15 Arm B
checkpoints. An ascending grid scan propagates exact permitted receiver
and stud planes in layer order. Rectangular stock, reviewed slopes and
curved parts use their published vertical connector contracts. Body
permission uses every positive-volume cell of the closed nominal hull.
Coverage uses the reviewed cell-centre mask. The scan allows mutually
competing placements and therefore supplies an optimistic finite
repertoire bound.

A bounded descending search makes sparse records of the desired
placements, lower supporting poses, obstructing owners and retained
anchors. The region starts with complete blockers and can include an
upper owner when all of its current direct ascending supports would
be removed. It stops at recorded retained interfaces and observes
the existing owner, dimension and solver budgets. The solver can
shortlist related poses as a bundle. Exact and demand-preserving
formulations retain their existing transaction contracts, with
matched local appearance checks and independent assembly validation
for the benchmark.

Development and fresh results are recorded separately. A frozen
fresh-region threshold governs whether to replay transactions on the
full assembly. A live replay uses current body ownership, exact
engagements and demand priorities for each attempt. Promotion uses the
existing historical, adaptive, appearance, mechanics and export
policy. See the [V8.16 results](../testing/geometry-first-v816-results.md).

## V8.17 offline lateral attachment

V8.17 keeps the V8.15 Arm B snapshot, historical permission, adaptive
demand, foundation interface and V8.9 promotion policy fixed. The study
reuses the V8.8 integer-LDU pose and LDraw transform for geometry probes
and verified fixtures. Candidate bodies are screened against strict
positive-volume permission before attachment, using signed-permutation
poses and reviewed nominal solids. Authentic LDraw triangles are used
for authored previews, exports and continuous comparisons.

The fixture contract admits one upright 87087 or 4070 adapter and a
sideways 3005 leaf in four explicit quarter turns. A uniquely engaged
retained upright rectangular stud anchors the adapter. The lateral
connection requires coincident connector locations and opposing normals.
The conservative stud and body envelopes must clear every other
interface. Whole-owner trials protect mandatory coverage, immutable
ground, and retained engagement coordinates. An independent retained
stock scan checks the local spatial result. This contract models nominal
attachment and clearance. Strength, clutch, tipping and assembly
sequence require separate evidence.

The bracket, sideways curved slope and wing-plate probes remain
geometry diagnostics. Installed Studio source closures and catalogue
element records provide local provenance for the three adapter parts.
The runner records their digests for reproduction. Clockwise BFC
handling is opt-in for the offline Studio DAT reader, so prior authored
geometry remains reproducible.

The offline comparison uses the existing spatial R2 control, the
reviewed two-receiver jumper with its offset cap, and the bounded
side-facing pair on copies of the same snapshot. The regional gate
requires fresh replicated benefit before any combined bust run. The
[V8.17 results](../testing/geometry-first-v817-results.md) record the
admission boundary, remaining blockers and cross-model scope.

## V8.18 multi-source and resolution benchmark

V8.18 freezes source digests, scale, alignment, cameras, locked stock,
material masks and the development and fresh sites before regional
solves. It independently replays the V8.16 graph and V8.17 rejection
ledger on the archived 64-stud Arm B assembly. The duck, mansion and
analytical cylinder have their own 32-stud controls.

The spatial control keeps the original R2 settings. Three dependency
tiers extend the existing bounded route extraction and retiling
solver. Every tier preserves complete mutable owners, mandatory
centres, the retained boundary engagements, and immutable ground.
Quantized residuals from the continuous source's first-hit rays weight
candidate stock. The solver proposes one feasible incumbent per trial.
It must pass independent mechanics, material and foundation checks
and the shared authored appearance gate on a copy of the frozen
starting stock. Each site is recorded before the next starts, so
resuming a timed-out stage preserves completed comparisons and their
original search budgets.

The resolution control uses the same volume-first packing policy at
64 and 72 studs with independent foundations and scale-specific masks.
The locked Arm B model supplies a separate provenance-preserving
comparison. Original nominal acceptance metrics and supplemental
authored renders retain their own measurement records. The 72-stud
arm is a separate resolution result. See the [V8.18 results and
reproduction guide](../testing/geometry-first-v818-results.md).
