# V8.3 offline surface refinement

The verified 48-stud V8.2 bust was reused. The source SHA-256, Y-up coordinates,
384 mm physical width, 48 × 48 × 120 grid, target classes, saved occupancy and
6,000-part cap matched. The 4,144-part baseline and its artifacts were preserved.
The final diagnostic assembly has **4,199 parts** and remains **incomplete**.

The head render shows substantially fewer gray and near-black interruptions
across the face. Geometry remains stepped, with the eyes, lips and cheeks much
less defined than the source.

## Colour attribution

V8.2 matched first visible pixels by depth alone, admitted differences up to
17.64 mm, took a per-channel median and matched that RGB to the restricted
palette in Lab. At the head ROI, 117 nominal exterior placements were gray.
Of those, **115 already had accepted V8.2 source samples**. The remaining two
were fallback assignments. The revised mapper, still on exactly the original
placements, reduced gray head placements to 11. Black head placements went
from 230 to 175. Dark Brown went from 219 to 253, mostly where the old palette
had chosen Black or a different dark hue. Some source shadows remain.

Re-evaluating the original 16 colours with the revised correspondence and
loss reduced head per-part error from 12.28 to 11.79. Adding the six reviewed
colours reduced it further to 10.28 on the same samples. This attribution
uses sample-count weighting across all sampled placements intersecting the
ROI. The table below uses equal-frame, area-weighted ROI rays. Single-colour
parts over visible colour boundaries still contributed measurable error.

The source GLB has one opaque base-colour texture, an identity factor,
TEXCOORD_0 and default sampling. Inspection found no texture transform or
material extension. Texture and UV fixtures confirm top-left glTF addressing
and linear-light filtering. The coloured preview GLB uses normalized linear
vertex colours as glTF requires. These paths supplied no evidence of an
inverted UV or double-gamma defect. Dark values are present in the sampled
texture itself and darken further under the preview's directional and contact
lighting. The original lighting and material colour cannot be independently
recovered from this texture.

V8.3 associates visible nominal body faces with the first visible source hit in
five fixed orthographic projections. A correspondence needs agreeing normals
(dot product at least 0.5) and an axial distance up to 8.62 mm. Projected
samples apportion approximate physical surface area by source normal. Matching
minimizes weighted CIEDE2000 with a capped loss for outliers. Unmatched and
occluded exterior parts have explicit fallback reasons. Across full-frame
shared rays on unchanged placements, the new gate rejected 20,887 for distance
and 38,229 for normal mismatch. There were zero rejected for undecodable
material. Those counts describe the gate, and cannot establish that every
rejected V8.2 correspondence was wrong.

| Mean CIEDE2000 on identical compatible rays | V8.2 colour | Corrected colour | After splits and final | Rays |
| --- | ---: | ---: | ---: | ---: |
| Full model | 9.24919 | 8.55594 | 8.46475 | 239,212 |
| Head ROI | 12.16416 | 10.26895 | 9.99802 | 261,519 |

The offline palette adds Dark Tan, Light Nougat, Medium Nougat, Nougat, Sand
Red and Dark Orange. Each permitted part-colour pair in
[v83_palette.py](../../backend/app/conversion/v83_palette.py) includes a
reviewed LEGO manufacturer element photo ID. Rebrickable inventory and open
element identifiers were used for discovery. The checked-in allowlist records
only the reviewed element IDs, and includes no dataset contents or copied
product imagery. The LDraw swatches come from
[LDConfig](https://www.ldraw.org/article/547.html). BrickLink colour IDs were
checked against the [BrickLink Color Guide](https://v2.bricklink.com/en-us/catalog/color-guide).
For example, the manufacturer shows the
[3004 Medium Nougat 1×2 brick, element 4569382](https://www.lego.com/cdn/product-assets/element.img.lod5photo.192x192/4569382.jpg)
and the [4286 Medium Nougat slope, element 6403913](https://www.lego.com/cdn/product-assets/element.img.lod5photo.192x192/6403913.jpg).
This is evidence of manufacture. The run did not check purchase availability.

## Geometry and mechanics

- **39 of 240** tested split options were retained, adding **55 parts**. The
  other 201 comprise 162 with insufficient colour improvement, 25 outranked by
  a retained split, 11 with lost direct support and 3 with fragmented local
  connector paths. Retained splits fill exactly the original body cells.
- The reviewed 4286 family is eligible in all four upright rotations. The
  local fitter uses the LDraw moulding's solid outer hull (0.5 plates at the
  tip, rising 2.5 plates across two studs, then a one-stud high plateau), with
  the existing curated vertical connectors. Geometry screening excludes
  positive-volume protected-cell intrusion and reserved envelope overlap.
  The fitter can substitute one rectangular part or a small locally connected
  patch. Wedges and the curved 15068 lacked the connector qualification for
  this route. Their visual meshes did not confer eligibility.
- 5,511 slope anchors failed protected-space screening and 3,236 would have
  cut a retained part or exceeded the four-part local patch bound. All 57
  scored candidates failed the local continuous-depth-gain gate. **The bust
  contains no specialized parts.** A deterministic supported fixture retained
  4286 and measured better continuous depth at lower cell coverage.
- The final reconstruction from placements found zero collision pairs,
  unsupported or ungrounded placements, out-of-bounds placements, protected
  cells filled or unevaluated placements. It retained the original connector
  component partition (90 groups and 85 isolated placements). Edges rose from
  8,550 to 8,620. The largest component grew from 4,030 to 4,085 placements.
  Stability and human assembly feasibility were unevaluated.
- 47,166 of 47,681 target cells are covered (98.919905%). Missing and excess
  target cells remain 515 and 0. Of 277 missing in the head ROI, 212 intersect
  the observed source surface, 257 border non-target cells and 20 are
  target-interior. None has a directly occupied cell below or an eligible
  supporting stud. Any rectangular addition restricted to current vacancies
  therefore lacks the required direct support. The saved placements establish
  this limitation, while per-cell original packing-order decisions were
  unavailable. Recovering those details requires changing the local support
  arrangement.
- Frozen source-to-LEGO silhouette IoU stayed at 0.973336 front, 0.960481
  side, 0.595489 top and 0.890405 perspective. The original ground sheet remains
  in the source. Assembly ground-layer coverage is 65,375 of 119,681 top
  sheet pixels. No foundation change was attempted.

The new evaluator measures actual body hulls on fixed 400×400 ray grids.
A missing or excess ray contributes a 16 mm loss. Shared-ray error is capped
at 16 mm only in the combined loss. The separate shared-ray mean and P95 use
the full observed error. Measurements are quantized to each camera's
pixel pitch and describe first visible geometry. Occluded or underside
surfaces, studs, seams and photometric likeness are outside the depth metric.

| Head view | Mean / P95 depth error before and after (mm) | Combined loss before and after (mm) | Missing / excess rays before and after |
| --- | ---: | ---: | ---: |
| Front | 4.0165 / 12.9216 | 4.3816 | 2,360 / 1,025 |
| Side | 2.7394 / 7.0968 | 3.3432 | 3,028 / 766 |
| Opposite side | 3.2923 / 9.0669 | 3.7450 | 3,028 / 766 |
| Rear | 4.4120 / 12.7926 | 4.5816 | 2,360 / 1,025 |
| Top | 3.6975 / 12.2243 | 3.7210 | 1,579 / 956 |

All six missing rectangular assets were generated from the official LDraw
archive, with hashes and regeneration instructions in
[part geometry provenance](../../part_geometry/README.md#v83-rectangular-preview-meshes).
The final shaded preview uses 449,988 triangles. 1,961 of 2,374 exterior
placements use authentic LDraw meshes, up from 939 of 2,319. The remaining 413
exterior proxies are due to the preview triangle ceiling. Geometry fit, collision
hulls and visual geometry are separate. Images render the exported placements.

## Reproduction and output

Run from Windows CMD with the locked backend environment already installed.
The run reuses the saved baseline and refuses to write into a nonempty output
directory. Use the fresh output path shown below when reproducing the result.
Exit code 1 with `run-state.json` marked `incomplete` is expected here.

```cmd
cd /d "C:\Users\Regan\Desktop\image-to-lego-reliability\backend"
set "UV_CACHE_DIR=%CD%\.uv-cache-codex"
uv run --offline --no-sync python scripts\run_geometry_first_v8.py --source "C:\Users\Regan\Desktop\lego-fidelity-experiments\inputs\sam_altman.glb" --expected-sha256 498b297b44ba6b4fce1547454290be06d2cd6ea977e46c266ba2c7d4f00f4456 --width-studs 48 --up-axis y --max-parts 6000 --roi 13 9 63 33 35 120 --refine-exterior --reuse-baseline ..\artifacts\v8\human-bust-48-v82 --output-dir ..\artifacts\v8\human-bust-48-v83-repro --max-wall-seconds 240 --max-stage-seconds 90
```

The inspected run is in `artifacts/v8/human-bust-48-v83/`.
`artifact-manifest.json` names every file. Start with the full and head
`shaded-comparison.png` sheets and `roi-coloured-before-after.png`.
`corrected-colour-*` and `colour-split-*` include intermediate actual models.
Final colour and monochrome model, LDraw and BOM exports use the
`diagnostic-*` prefix. The visual GLB is
`incomplete-visual-LDraw-and-nominal-proxies.glb`. The fallback heatmap uses
magenta for fallback and teal for matched. The colour-error heatmap progresses
from green to red and uses magenta for fallback. In the depth heatmap, red
indicates nearer geometry, blue indicates farther or missing geometry and
magenta indicates excess visible geometry.

| Stage | Seconds |
| --- | ---: |
| Startup | 1.359 |
| Mesh preparation | 0.313 |
| Volume classification | 0.125 |
| Baseline verification | 5.859 |
| Visible colour correspondence | 15.203 |
| Colour-boundary splitting | 3.094 |
| Local slope fitting | 13.109 |
| Whole-assembly validation | 4.047 |
| Validated assembly exports | 1.188 |
| Shape-aware and frozen evaluation | 5.656 |
| Shaded comparisons | 50.062 |
| **Total** | **100.015** |

The focused V8 suite passed 34 tests. Selected mechanical, part and colour
regressions passed 138 tests. Selected converter regressions passed another
83 tests. Ruff, mypy and whitespace checks passed. The exported canonical
models, LDraw files and BOMs agree on the verified part-colour pairs. The
visual GLB contained the expected normalized linear palette values, and all
70 PNGs decoded.

## Source changes

| Directory | Files |
| --- | --- |
| `backend/app/conversion/` | `part_coordinates.py`, `v8_inspection.py`, `v8_outputs.py`, `v83_mechanics.py`, `v83_palette.py`, `v83_refinement.py`, `v83_run.py`, `v83_surface.py` |
| `backend/scripts/` | `run_geometry_first_v8.py` |
| `backend/tests/` | `test_v83_refinement.py` |
| `backend/app/conversion/part_geometry_assets/` | `3004.json`, `3005.json`, `3024.json`, `3622.json`, `3623.json`, `3710.json` |
| `part_geometry/` | `README.md` |
| `part_geometry/ldraw_source/parts/` | `3004.dat`, `3005.dat`, `3024.dat`, `3622.dat`, `3623.dat`, `3710.dat` |
| `part_geometry/ldraw_source/parts/s/` | `3004s01.dat`, `3005s01.dat`, `3024s01.dat`, `3622s01.dat`, `3623s01.dat`, `3710s01.dat` |
| `part_geometry/ldraw_source/p/` | `stug-1x3.dat`, `stug3-1x2.dat` |
| `docs/testing/` | `geometry-first-v83-results.md` |
