# V8.5 connected foundation evaluation

The offline run replayed the original 48 × 48 × 120 V8.4 model at 8 mm per
stud and 3.2 mm per plate. The source hash matched
`498b297b44ba6b4fce1547454290be06d2cd6ea977e46c266ba2c7d4f00f4456`.
Both canonical models, the source transform and classified masks, and the
stored occupancy and mixed-body mechanical counts matched their rebuilds.
Full-frame and head-region depth losses also matched their archived values.
The V8.4 search, checkpoint, source sheet and artifacts were preserved.

## Ground attachment and construction

The original 90 components included 85 singleton placements and five groups
of 4,335, 13, 11, 3 and 2 placements. Eighty-eight components had one
ground placement each. The remaining two had 124 and two. The 214 ground
placements exposed 1,225 compatible plane receivers. All receiver cells
overlapped the projected one-plate source slab in the diagnostic map.
The per-component records report nominal bounds, placement membership,
part inventory, receiver coordinates, descending connector-path parents, and
overlap with inferred source cells and the projected source slab. The slab
projection is evidence of overlap in plan view. The connector match is
evaluated independently of the source triangles.

The upper layer uses 163 verified 2 × 4 plates (3020), arranged in contiguous
row spans joined through a common column. The lower layer uses 162 verified
1 × 2 plates (3023) across the required seams. The row spans minimize lateral
extension for this selected set of receiver tiles and common-column layout.
The run makes no claim of a globally minimal footprint or part count. The
upper layer occupies 1,304 cells across a 48 × 32 stud envelope. The
interlocking lower bridges occupy 324 cells and leave gaps between them.
The foundation colour uses the existing default verified light bluish grey.

| Nominal body envelope | Width × depth × height |
| --- | --- |
| V8.4 subject | 384 × 280 × 380.8 mm |
| V8.5 foundation | 384 × 256 × 6.4 mm |
| Exported assembly | 384 × 280 × 387.2 mm |

For the Y-up source, the original mapping is `(x, -z, y)`, followed by
subtracting the oriented minimum and multiplying by 382.7750079793675 mm
per source unit. The oriented minimum is included in the export metadata.
The foundation spans `[-6.4, 0]` mm in the original vertical frame. Canonical
JSON, LDraw and GLB put its underside at zero by translating the original
subject up 6.4 mm. All 1,628 foundation body cells lie below the source
volume. The saved permission mask is scoped to those two layers, separate
from the original target and protected-space masks. Nominal body dimensions
exclude protruding studs.

## Validation and fidelity

| Measurement | V8.4 subject | V8.5 assembly |
| --- | ---: | ---: |
| Parts | 4,449 | 4,774 |
| Connector components | 90 | 1 |
| Isolated placements | 85 | 0 |
| Connector edges | 8,938 | 9,806 |
| Unsupported, ungrounded, colliding, out-of-bounds, unevaluated or protected-space violations | 0 | 0 |

The foundation is one connector component. Its 544 direct interface edges
attach all 214 original ground placements. The original subject's connector
edges and all 4,449 placements were preserved, including all 17 3040b,
nine 4286 and three 11477 placements. No subject part was removed, recoloured
or repaired. The two head preview rows matched pixel for pixel.

The exact completion status remains **incomplete**. There are **461 uncovered
target cells** at **99.0332%** coverage. The head contains 223 of those missing
cells, of which 142 intersect observed source surfaces. The independent
whole-assembly report also records
`mechanicallyConnectedApproximation: true`. Structural stability, clutch
strength, tipping and human insertion feasibility were unevaluated.

When evaluated in the same source and camera frames, the original and final
subject had identical fidelity. Combined depth loss was 1,862,584 mm-rays for
the full subject and 1,304,281 mm-rays for the head. The historical head
colour error on rays shared with V8.3 remains 10.0291 mean CIEDE2000. The
current head measurement on all matched V8.4 rays is 10.0136 for both
subjects. Visible head hull distance means are 2.172 mm source-to-LEGO and
2.389 mm LEGO-to-source, with a symmetric P95 of 4.979 mm.

The full assembly reached 1,887,194 mm-rays of depth loss, an increase of
24,610 mm-rays. The visible nearest-sample source-to-LEGO mean changed from
9.285 to 8.713 mm and the reverse mean from 2.537 to 2.562 mm. These
full-assembly values include the intentional base and therefore do not
reflect a change in subject fidelity.

## Artifacts and reproduction

The [artifact manifest](../../artifacts/v8/human-bust-48-v85/artifact-manifest.json)
lists all 26 outputs in the ignored local directory. The file audit decoded
the five PNGs and GLB, matched both 4,774-line LDraw exports to their verified
catalogue IDs and colours, and reconciled both BOMs against their canonical
placements. It also verified that the original placement rows and LDraw
transforms differed only by the declared elevation.

- [Original components](../../artifacts/v8/human-bust-48-v85/original-components.png)
- [Ground-contact map](../../artifacts/v8/human-bust-48-v85/ground-contact-map.png)
- [Foundation perspective, underside and side](../../artifacts/v8/human-bust-48-v85/foundation-views.png)
- [Sculpture comparison](../../artifacts/v8/human-bust-48-v85/sculpture-before-after.png)
- [Head comparison](../../artifacts/v8/human-bust-48-v85/head-before-after.png)
- [Coloured canonical model](../../artifacts/v8/human-bust-48-v85/canonical-lego-model.json)
- [Coloured LDraw](../../artifacts/v8/human-bust-48-v85/model.ldr)
- [Monochromatic LDraw](../../artifacts/v8/human-bust-48-v85/monochromatic-model.ldr)
- [Visual GLB](../../artifacts/v8/human-bust-48-v85/incomplete-visual-LDraw-and-nominal-proxies.glb)

The measured stages totalled 64.813 seconds. Construction and independent
validation took 6.296 seconds and 1,550 receiver probes and placement
proposals were counted. The run allowed one construction attempt,
65,536 operations, 4,096 padded horizontal cells, 150 seconds per stage and
480 seconds overall. Existing V8 source, grid and preview caps also applied
and are recorded in [run-state.json](../../artifacts/v8/human-bust-48-v85/run-state.json).
The visual mesh budget selected 2,179 LDraw meshes and 2,595 placement
proxies. Every placement is present in the LDraw and canonical exports.

## Verification

The six V8.5 tests cover a common foundation for disconnected columns,
staggered connector bonds, missing receivers, source protection, mixed-part
translation and export, cap and work limits, and competing mechanical and
coverage outcomes. The V8.5 and base V8 suite passed all 30 tests on a
separate run. The broader selected V8, M15, catalogue, connector, wedge and
surface-grid suite recorded 242 passes and one failure. The legacy V8
preview test's capped subprocess unexpectedly reported `failed` during
that run. It reported the expected `incomplete` status in the separate V8
run and in a standalone rerun. The cause of the intermittent result was
unconfirmed.

Backend Ruff lint, app and runner mypy, changed-file Ruff formatting,
whitespace checks and the export audit passed. Git was inspected read-only
on `feature/conversion-fidelity-improvements`.

## Windows CMD

From Windows CMD with the existing locked backend environment installed,
use a fresh output directory. The pinned real-world run returns exit code 1
with its coverage outcome and writes the validated diagnostic artifacts.

```cmd
cd /d "C:\Users\Regan\Desktop\image-to-lego-reliability\backend"
.venv\Scripts\python.exe scripts\run_geometry_first_v8.py ^
  --source "C:\Users\Regan\Desktop\lego-fidelity-experiments\inputs\sam_altman.glb" ^
  --expected-sha256 498b297b44ba6b4fce1547454290be06d2cd6ea977e46c266ba2c7d4f00f4456 ^
  --width-studs 48 --up-axis y --max-parts 6000 --roi 13 9 63 33 35 120 ^
  --connect-foundation --reuse-baseline ..\artifacts\v8\human-bust-48-v84 ^
  --output-dir ..\artifacts\v8\human-bust-48-v85-repro ^
  --max-operations 65536 --max-stage-seconds 150 --max-wall-seconds 480
```

## Next accuracy experiments

V8.4 accepted 69 of 6,874 primary trials. Protected-space screening rejected
4,758 trials and 966 lost direct support. The current source classifier does
not compute fractional occupancy. Those counts warrant measuring
boundary sampling and mechanical rejection independently before increasing
the search budget.

1. Supersample a bounded band of boundary cells. Estimate occupied fractions
   and record agreement among source rays. Keep uncertainty explicit near
   open mesh edges, and test on analytic shapes with known thin walls and gaps.
2. Add a physical tolerance in millimetres only for ambiguous boundary cells.
   Score intersections and distance to the source hull on fixed cameras.
   Keep a hard veto on confidently empty cells and measure leakage on fixtures
   with through-holes and thin open gaps before allowing any policy change.
3. Use the existing grid and envelopes as a broad phase. Evaluate calibrated
   continuous part bodies locally where envelope rejection dominates. Keep
   contact-only cases, true shallow intersections and connector engagement
   distinct in the fixtures.
4. Evaluate hollowing as a separate experiment. Hold the exterior and empty
   space fixed, then remove interior stock in bounded patches. Compare
   support paths, connector graph and reinforcement placement. Evaluate
   loads and insertion separately if those claims are needed.
5. Use the 48-stud result as the control before separate 64- and 96-stud
   attempts. Record coverage, per-region depth, part cap, sampling work,
   memory and stage timing at each scale. Predeclare caps and compare both
   absolute millimetre loss and loss relative to the source size.
