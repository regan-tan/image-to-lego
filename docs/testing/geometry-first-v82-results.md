# V8.2 high-resolution bust

The offline 48-stud run produced **4,144 parts** with a 6,000-part cap and covered
**47,166 of 47,681 target cells (98.92%)**. It retained 515 uncovered cells and 90
connector components, so the model remains **incomplete**. It used the verified private
source, Y-up, solid construction, the original aspect ratio and the default work and
triangle ceilings. The run evaluated 474,097 candidates with at most one live candidate.
The original 32-stud artifacts are in a separate directory.

## Physical and effective resolution

All grid bounds below use inclusive minima and exclusive maxima. Physical dimensions
refer to the source surface or nominal occupied cells as indicated.

| Region | Grid or occupied size, studs × studs × plates | Width × depth × height |
| --- | ---: | ---: |
| Full grid | 48 × 48 × 120 | 384 × 384 × 384 mm |
| Source mesh | 48.00 × 47.89 × 119.52 equivalent cells | 384 × 383.14 × 382.47 mm |
| Target occupancy | 48 × 35 × 120 | 384 × 280 × 384 mm |
| Assembly occupancy | 48 × 35 × 119 | 384 × 280 × 380.8 mm |
| Source head region | 16.60 × 22.30 × 56.52 equivalent cells | 132.81 × 178.43 × 180.87 mm |
| Assembly head region | 16 × 22 × 56 | 128 × 176 × 179.2 mm |

The assembly bounds are `[0,0,0]–[48,35,119)`. The manually selected head inspection
box is `[13,9,63]–[33,35,120)`. It includes the neck at the lower clip plane. Within it
the mesh spans `[119.86,87.63,201.60]–[252.68,266.05,382.47]` mm. The target spans
17 × 22 × 57 cells and the assembly spans `[15,11,63]–[31,33,119)`, with 10,150 of
10,427 ROI target cells present. A comparable crop of the saved 32-stud occupancy measured
11 × 14 × 38 cells.

| Vertical plate range | Assembly width × depth in studs |
| --- | ---: |
| 0–15 | 48 × 35 |
| 15–30 | 42 × 25 |
| 30–45 | 42 × 24 |
| 45–60 | 38 × 18 |
| 60–75 | 15 × 18 |
| 75–90 | 15 × 22 |
| 90–105 | 16 × 21 |
| 105–120 | 16 × 18 |

## Geometry, depth and mechanical checks

| Historical silhouette IoU | Source → target | Target → LEGO | Source → LEGO |
| --- | ---: | ---: | ---: |
| Front | 0.974517 | 0.993956 | 0.973336 |
| Side | 0.966500 | 0.985733 | 0.960481 |
| Top | 0.595489 | 1.000000 | 0.595489 |
| Perspective | 0.889611 | 0.994062 | 0.890405 |

The sampled source-to-assembly surface means were 13.59 mm source to LEGO and
7.00 mm LEGO to source. The symmetric 95th percentile was 26.84 mm, with a symmetric
mean of 10.29 mm (0.015509 of the source diagonal). The metric uses 2,048 deterministic
area-weighted samples per surface and sample-to-sample distances. LEGO samples come
from the exposed nominal cell envelope. The JSON records all three surface pairs.

| First-surface depth | Shared rays | Missing / excess rays | Mean / P95 absolute error |
| --- | ---: | ---: | ---: |
| Full front | 64,810 | 1,113 / 659 | 3.92 / 10.33 mm |
| Full side | 48,621 | 1,275 / 758 | 3.71 / 9.83 mm |
| Full rear | 64,810 | 1,113 / 659 | 3.67 / 8.69 mm |
| Full top | 71,466 | 49,446 / 141 | 5.81 / 14.56 mm |
| Head front | 69,513 | 2,360 / 1,025 | 4.02 / 12.92 mm |
| Head side | 71,235 | 3,028 / 766 | 2.74 / 7.10 mm |
| Head rear | 69,513 | 2,360 / 1,025 | 4.41 / 12.79 mm |
| Head top | 51,032 | 1,579 / 956 | 3.70 / 12.22 mm |

These depth samples use the source mesh and the nominal occupied-cell envelope in
the same physical frame, with 400 × 400 pixels and no geometric registration.
Missing and excess rays are counted separately from depth errors. Studs, tube
details and seams are outside the nominal comparison surface.

The validation found zero nominal body collisions, unsupported or ungrounded
placements, out-of-bounds parts, unevaluated parts and protected cells filled.
There were 8,550 connection edges and 85 isolated parts. The largest of 90
components had 4,030 of 4,144 parts (97.25%). The run failed the connectivity
gate. Force, stability and assembly sequence feasibility were outside this check.

## Ground and foundation

The source contains a broad near-planar sheet under the subject. Its one-plate
slab includes 2,367 triangles over the full source width and depth. A separate
welded-edge check placed 2,133 slab triangles in the main 21,943-triangle component
that reaches the crown. The other 230 slab triangles form the two smaller
components. The slab diagnostic reports 268 shared edges with triangles outside
the slab. This provides evidence that most of the sheet shares topology with the
subject, while its intended role remains unknown.

On the 400-pixel top projection, 65,375 of 119,681 sheet pixels overlie target
ground-layer cells (54.62%). The same pixels overlie the assembly ground layer.
The target-to-assembly top IoU is 1.0, and the largest complete top gap occurs
during source-to-target classification. The source and ground policy were
preserved. No foundation was added. See the
[ground policy](../architecture/geometry-first-v8.md#ground-policy).

## Colour, previews and geometry assets

The bust's embedded 1024 × 1024 opaque texture and UVs yielded 289,772 accepted
surface samples across 2,215 of 4,144 placements. One visible placement had no
accepted colour sample. Another 103 nominal exterior placements did not appear
in the five sampling views, and 1,825 were nominal interior. These fallback groups
use Light Bluish Gray. The result used nine verified colours. The coloured
canonical export, BOM and LDraw file agree on the catalogue colour of every
part and preserve the exact monochromatic positions and orientations.

| Selected colour | Parts |
| --- | ---: |
| Light Bluish Gray | 1,974 |
| Black | 1,652 |
| Dark Brown | 263 |
| Dark Bluish Gray | 143 |
| Reddish Brown | 84 |
| Tan | 20 |
| Dark Green | 6 |
| Blue | 1 |
| Dark Blue | 1 |

Thirteen of the used part IDs have all 16 canonical colours verified. The local catalogue
verifies 14 for 3002, which lacks Dark Green and Dark Brown. The
colour report flags 106 parts with strong variation across samples. The renders
preserve the dark shirt and hair regions. The face has only 16 studs of occupied
width at its broadest and several parts span distinct features. Age and colour
nuance in the source face remain difficult to read in the assembly, and gray
facial patches reflect the restricted palette and one-colour-per-placement rule.

The shaded preview uses 449,776 triangles. It includes LDraw meshes for 940
placements, 939 of them exterior. The 3,204 other placements use nominal body
proxies because no asset is checked in (1,898) or because of the triangle cap
(1,306). The proxy reasons are reported per placement, and both contact sheets
label the mixed geometry. The six part IDs without checked-in assets are 3004,
3005, 3024, 3622, 3623 and 3710. The separate frozen silhouette path uses 581
LDraw meshes and 3,563 nominal proxies.

## Artifacts

All outputs are local to `artifacts/v8/human-bust-48-v82/`.

| Files | Contents |
| --- | --- |
| `shaded-comparison.png`, `roi-shaded-comparison.png` | Labelled full and head contact sheets |
| `[roi-]{source,lego,source-color,lego-color}-{front,side,rear,top,perspective}.png` | 40 individual 800 × 800 shaded images |
| `silhouette-{source,discretized,lego}-{front,side,top,perspective}.png` | 12 separate frozen binary masks |
| `comparison.png`, `volume-sections.png`, `discretized-{front,side,top,perspective}.png` | Historical comparison and target inspection |
| `diagnostic-[source-color-]{canonical-lego-model.json,parts-list.json,model.ldr}` | Monochromatic and colour assembly exports |
| `incomplete-visual-LDraw-and-nominal-proxies.glb` | Coloured visual assembly in metre units |
| `geometry-classes.npz`, `assembly-occupancy.npz` | Source volume classes and occupancy |
| `run-state.json`, `source-metadata.json`, `geometry-diagnostics.json`, `packing-diagnostics.json`, `mechanical-validation.json` | Run and mechanical records |
| `resolution-diagnostics.json`, `ground-diagnostics.json`, `preview-geometry.json`, `fidelity-metrics.json`, `colour-diagnostics.json` | Inspection and comparison records |

## Runtime and reproduction

| Stage | Seconds |
| --- | ---: |
| Startup | 1.516 |
| Mesh preparation | 0.312 |
| Volume classification | 0.063 |
| Source and volume previews | 0.641 |
| Construction | 3.015 |
| Mechanical validation | 1.375 |
| Assembly export | 0.313 |
| Frozen fidelity | 3.234 |
| Resolution and geometry audit | 1.250 |
| Shaded previews, depth and appearance | 54.000 |
| Sum of initial run stages | 65.719 |
| Final contact-shadow preview refresh from the saved assembly | 48.844 |

The final preview refresh reused the exported parts, colours and occupancy. The
command below applies the final lighting within the initial run. Run it from the
repository root in Windows CMD with the backend environment installed.

```cmd
cd backend
set "UV_CACHE_DIR=%CD%\.uv-cache"
set "OPENBLAS_NUM_THREADS=1"
uv run --offline --no-sync python scripts\run_geometry_first_v8.py ^
  --source "C:\Users\Regan\Desktop\lego-fidelity-experiments\inputs\sam_altman.glb" ^
  --expected-sha256 498b297b44ba6b4fce1547454290be06d2cd6ea977e46c266ba2c7d4f00f4456 ^
  --output-dir "..\artifacts\v8\human-bust-48-v82-repro" ^
  --width-studs 48 --max-parts 6000 --up-axis y --construction-mode solid ^
  --roi 13 9 63 33 35 120 --source-color --max-wall-seconds 180 --max-stage-seconds 75
```

Use a fresh output directory. Exit code 1 accompanies the retained incomplete layout.

## Validation

The initial V8 smoke run passed 18 tests. The first expanded suite passed 22
and the contact-shadow run passed 23 in 36.88 s. The final V8 run, including the
colour export regression, passed 24 in 36.28 s.
The selected legacy suite passed 29 in 34.81 s. Backend Ruff lint, Ruff formatting
for the nine listed conversion, runner, test and importer files, and mypy across
126 modules passed. No full suite or Docker build was run for this offline milestone.
All 12 frozen 32-stud IoUs and the existing sampled distances reproduced from
the saved baseline geometry. The output audit decoded 40 shaded images and 12
binary masks, checked the visual GLB triangle and colour accessors, and verified
the colour catalogue, BOM and LDraw data against all 4,144 placements.

```cmd
uv run --offline --no-sync pytest -q tests\test_geometry_first_v8.py --basetemp ..\artifacts\v8\pytest-v82-export-final-repro
uv run --offline --no-sync pytest -q ^
  tests\test_converter.py::test_v3_target_parts_approximately_changes_part_count ^
  tests\test_surface_grid_v4.py::test_v4_is_the_default_algorithm_version ^
  tests\test_surface_grid_v4.py::test_reliable_version_is_explicit_and_preserves_a_hard_cap ^
  tests\test_surface_grid_v4.py::test_shape_aware_version_is_explicit_and_uses_the_reliable_fallback ^
  tests\test_connectivity_experiment.py::test_v7_requires_an_explicit_hard_part_limit ^
  tests\test_connectivity_experiment.py::test_v7_cylinder_improvement_survives_the_production_conversion_entry_point ^
  tests\test_fidelity.py tests\test_m14b_high_resolution_feasibility.py ^
  tests\test_m15a_incremental_packing.py tests\test_m15b_multipart_packing.py ^
  --basetemp ..\artifacts\v8\pytest-v82-legacy-repro
uv run --offline --no-sync ruff check . ..\scripts\import_ldraw_geometry.py
uv run --offline --no-sync ruff format --check app\conversion\geometry_first_v8.py app\conversion\packing_v8.py app\conversion\v8_outputs.py app\conversion\v8_appearance.py app\conversion\v8_visuals.py app\conversion\v8_inspection.py scripts\run_geometry_first_v8.py tests\test_geometry_first_v8.py ..\scripts\import_ldraw_geometry.py
uv run --offline --no-sync mypy --explicit-package-bases app scripts\run_geometry_first_v8.py tests\test_geometry_first_v8.py
```
