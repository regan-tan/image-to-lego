# V8.6 high-resolution hollow bust

The single principal run used the pinned bust and the offline V8 runner. Its
64 × 64 × 160 grid contains 655,360 cells and spans 512 × 512 × 512 mm.
The continuous Y-up source was uniformly scaled to 512.00 × 510.86 × 509.96 mm.
The subject’s nominal body envelope measured 512 × 376 × 508.8 mm.
The foundation measured 512 × 368 × 6.4 mm and the combined body envelope
was 512 × 376 × 515.2 mm. Dimensions exclude protruding studs. The head ROI
is the saved V8.5 physical crop multiplied by 4/3, with fractional boundaries
retained for rendering and snapped outward for cell counts. The occupied
head-region span increased from 16 × 22 studs × 56 plates to
22 × 29 studs × 75 plates. The source width within that crop is 177.09 mm,
equivalent to 22.14 studs at the new scale.

## Material and mechanical results

| Subject material | Cells | Interpretation |
| --- | ---: | --- |
| Original classified solid | 112,517 | Independent geometric reference |
| Planned shell | 42,131 | 40,285 built, 95.62% coverage |
| Planned reinforcement | 2,781 | 2,653 built, 95.40% coverage |
| Intentional hollow | 67,605 | 60.08% of the original solid, 13.85 L of nominal cell volume |
| Actual subject body proxy | 42,938 | 8.79 L of nominal cell volume, 38.16% solid coverage |
| Foundation body proxy | 2,998 | Authorized below the source plane |

The requested 8 mm retains one stud on each horizontal axis and three plates
(9.6 mm) vertically along flat boundaries of the eroded evidence. Observed
crossings, geometry uncertainty, openings, diagonal neighborhoods and structural
routes can increase local material. The masks describe nominal LEGO cells.
No comparable 64-stud solid assembly was built to measure part-count savings.

An axis-aligned thickness check counted uninterrupted shell runs from an
intentional cavity to the solid-mask boundary. It excluded lines that
encountered reinforcement before reaching the boundary. Median planned runs
were 24 mm in X, 24 mm in Y and 19.2 mm in Z. The medians of the occupied
prefixes starting at the cavity were 16 mm, 16 mm and 12.8 mm, respectively.
Some prefixes are zero because the first planned cell is missing. These runs
describe local nominal material thickness along grid axes.

The assembly uses 6,785 subject parts and 599 foundation parts, totaling **7,384
of 10,000**. The subject has 5,918 parts touching the planned shell and 867
reinforcement-only parts. No reinforcement-only part was first-visible in the
five orthographic measurement views. The foundation uses 300 `3020` plates and
299 `3023` plates. A single `3040b` was accepted. The other reviewed
specialized families had no placements. Twenty colour splits and two local
geometry patches were accepted. Shell omissions decreased from 1,848 to 1,846.

Independent mixed validation found one connector component, with 10,071
connector edges and zero isolated, unsupported, ungrounded, colliding,
protected-space, out-of-bounds or unevaluated placements. The foundation made
880 direct interface edges, attaching all 364 original ground placements
and linking all 151 original subject components. Mechanical connectivity
passed. Both historical exact coverage and offline hollow acceptance are
**incomplete**. There are 1,846 missing shell cells, 128 missing reinforcement
cells and 648 missing observed cells within the permitted target. The head
accounts for 671 missing shell cells and 337 of the missing observed cells.
Another 9,660 observed cells fall outside the original permitted target,
including 2,369 in the head crop. The source is open and a crossing records
boundary evidence rather than the volume a part may occupy.

Of the 1,846 missing shell cells, 1,845 have no occupied cell directly below.
This describes a bottleneck without proving that every cell lacked a legal
bridge. Fifteen shell cells had no route under the planner’s one-stud model.
The local trials reached their fixed attempt limit. They recorded 144
protected-space rejections and 19 direct-support rejections. The overall run
stayed below its hard time, candidate, and part limits. Force-based stability,
clutch strength, tipping resistance and human assembly feasibility remain
unevaluated.

## Matched fidelity

Both subjects were evaluated without their foundations using the same five
400-pixel orthographic views and source-relative frames. The width-normalized
combined depth metric uses union rays and a common penalty of 16/384 of source
width for a missing or excess ray. Shared errors are capped at that same
relative threshold for this metric. The frozen physical V8 depth metric is
also recorded with its original 16 mm cap at each scale.

| Measurement | V8.5 at 48 studs | V8.6 at 64 studs |
| --- | ---: | ---: |
| Full normalized combined loss, % of source width per union ray | 1.3642% | 1.1820% |
| Head normalized combined loss, % of source width per union ray | 0.9718% | 0.7895% |
| Full mean silhouette IoU | 0.8932 | 0.9003 |
| Head mean silhouette IoU | 0.9561 | 0.9653 |
| Head shared-ray mean absolute depth, mm | 3.425 | 3.685 |
| Head shared-ray depth, % of source width | 0.892% | 0.720% |
| Head symmetric visible distance normalized by source diagonal | 0.003435 | 0.002909 |
| Head symmetric visible distance P95, mm | 4.979 | 5.779 |
| Full mean CIEDE2000, compatible rays | 8.475 | 8.447 |
| Head mean CIEDE2000, compatible rays | 10.014 | 9.944 |

The normalized depth loss decreased by 13.4% overall and 18.8% in the head.
Physical errors are mixed at the larger display scale. Per-view errors,
normals, source-to-discretized and discretized-to-LEGO comparisons are in
the [fidelity metrics](../../artifacts/v8/human-bust-64-v86/fidelity-metrics.json).
For example, mean head silhouette IoU is 0.9698 from source to discretized
exterior and 0.9918 from discretized exterior to LEGO. The original V8.5
raw depth totals were reproduced to rounding. Historical head colour
error of 10.0291 uses a different documented shared-ray subset.

The [matched head images](../../artifacts/v8/human-bust-64-v86/head-comparison.png)
show smaller silhouette steps and more definition between the nose and cheek.
Crown gaps and strongly stepped facial features remain, with some contrasting
colour patches near the forehead and eye. The [cutaway](../../artifacts/v8/human-bust-64-v86/interior-cutaway.png)
hides whole parts to show the descending supports. The normal assembly
renders use the exported poses and colours with 3,929 checked-in LDraw meshes
and 3,455 nominal proxies under the preview triangle limit.

## Resource use and artifacts

The run took 122.265 seconds. Classification took 0.219 s, shell and support
planning 0.125 s, packing and initial validation 9.562 s, refinement 26.500 s,
final validation and foundation 9.531 s, canonical exports and material
diagnostics 8.063 s, comparative fidelity 31.984 s, and rendering 28.750 s.
Startup, mesh preparation and baseline verification account for the balance.
The run counted 2,076,290 scan operations, 888,215 packing evaluations and
2,788 foundation operations. It tried 96 colour splits and 180 local geometry
candidates. A full-resolution boolean mask is 0.625 MiB and the int32
ownership grid is 2.5 MiB. These are array sizes. Peak process memory was
unavailable. The GLB contains 449,990 triangles and the 30 exports occupy
38,980,600 bytes.

The [artifact manifest](../../artifacts/v8/human-bust-64-v86/artifact-manifest.json)
lists every principal output. Both canonical/LDraw pairs were checked
placement by placement for part IDs, aliases, transforms and colours.
Both inventories reconcile. All PNGs and the GLB decoded, and the occupancy
audit confirmed the material partition, protected voids and foundation
translation. The [run-state](../../artifacts/v8/human-bust-64-v86/run-state.json)
records stage outcomes. Fractional occupancy was deferred because the current
centre-crossing evidence does not resolve interior fractions near open
boundaries.

## Verification

The selected regression suite passed all 220 tests. It included the six new
hollow tests plus V8, V8.3–V8.5, M15A/M15B, fidelity, catalogue, connectors,
wedge mechanics and V4 surface-grid regressions. The six hollow tests also
passed independently after the final runner checks. The cylinder CLI smoke
run built 214 total parts in one nominal component. It left 612 cells of
intentional hollow, filled all 92 reinforcement cells and missed 36 shell
cells. No observed cells inside the permitted cylinder target were missing.

The historical V8.5 report is the available record of the intermittent
capped-preview failure. The original failed subprocess log and state were
unavailable. In the V8.6 regression suite and a separate run the capped case
returned code 1 with `incomplete` and `part cap`. No test was weakened.
The original cause remains unresolved. Repository backend Ruff lint,
application and runner mypy, changed Python formatting, and whitespace
checks passed.

## Windows CMD reproduction

Run from CMD with the repository’s existing backend virtual environment.
Choose a fresh destination. Exit code 1 records the incomplete coverage
outcome and leaves the exports in place.

```cmd
cd /d "C:\Users\Regan\Desktop\image-to-lego-reliability\backend"
.venv\Scripts\python.exe scripts\run_geometry_first_v8.py ^
  --source "C:\Users\Regan\Desktop\lego-fidelity-experiments\inputs\sam_altman.glb" ^
  --expected-sha256 498b297b44ba6b4fce1547454290be06d2cd6ea977e46c266ba2c7d4f00f4456 ^
  --width-studs 64 --up-axis y --max-parts 10000 ^
  --construction-mode hollow-reinforced --shell-thickness-mm 8 --source-color ^
  --connect-foundation --compare-baseline ..\artifacts\v8\human-bust-48-v85 ^
  --output-dir ..\artifacts\v8\human-bust-64-v86-repro ^
  --max-operations 4000000 --max-stage-seconds 150 --max-wall-seconds 480
```
