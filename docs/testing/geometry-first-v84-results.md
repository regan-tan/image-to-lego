# V8.4 offline bust evaluation

## V8.3 replay

The source SHA-256 matched
`498b297b44ba6b4fce1547454290be06d2cd6ea977e46c266ba2c7d4f00f4456`.
The run checked the saved poses, source transform, target classes, protected
mask, and rebuilt occupancy before use. The 4,199-part V8.3 assembly was the
starting point. It covered 47,166 of 47,681 target cells. The head ROI
`13 9 63 33 35 120` contained 277 uncovered cells and 212 observed source
intersections among them. The saved arrangement supplied zero direct
one-stud plate supports in those 277 cells.

| Historical V8.3 outcome | Candidates |
| --- | ---: |
| Screened for protected-space intrusion | 5,511 |
| Would cut a retained rectangular placement | 1,997 |
| Would cut a retained placement and exceed four removals | 1,239 |
| Scored, below the 0.2 mm improvement threshold | 57 |
| Total | 8,804 |

The candidate list finished within its cap and deadline. No out-of-bounds
placement or other ineligible rotation was counted after shortlist generation.
The shortlist itself considered only over-deep shared rays in the top view,
upright 4286 poses, and anchors above the ground.

The replay reproduced every reported count. The 57 historical gains ranged
from −9.088 mm to approximately zero per changed ray, with a mean of
−4.496 mm. Re-evaluating the same removals and poses with retained geometry
correctly revealed behind the removed parts gave a range of −8.000 to
0.000 mm and a mean of −3.619 mm. The counterfactual mechanical checks
returned 29 passes, 25 losses of direct support, and three fragmented
connector paths. No shortlisted trial failed a body collision or lacked a
part-level connector contract. These were counterfactual checks because the
original code ran the improvement gate first. The complete scores, changed
rays, poses, removal IDs and gate results are in
[v83-slope-diagnosis.json](../../artifacts/v8/human-bust-48-v84/v83-slope-diagnosis.json).

The largest exclusions came from the protected mask and dependence on the
existing rectangular layout. The surviving single-slope proposals had no
measurable benefit even with the corrected occlusion scoring. The old
selection and replacement scope were therefore more consequential than the
gain threshold. Local support and connector paths still constrained roughly
half of the scored proposals.

## Part catalogue

| Part | Body and dimensions in studs × studs × plates | Upright connector contract in part-local units |
| --- | --- | --- |
| 4286 | Existing 3 × 1 × 3 shallow slope. The roof rises from 0.5 plates over two studs before a one-stud plateau. | Three bottom receivers at standard stud centres and one top stud at (2.5, 0.5, 3). |
| 3040b | 2 × 1 × 3, pinned 45° regular slope with one plateau stud. | Bottom receivers at (0.5, 0.5, 0) and (1.5, 0.5, 0). Top stud at (1.5, 0.5, 3). |
| 11477 | 2 × 1 × 2, curved cap with a one-plate rise in the underside. | Low-row receiver (0.5, 0.5, 0). |
| 15068 | 2 × 2 × 2, wide curved cap with the same profile along local Y. | Low-row receivers (0.5, 0.5, 0) and (1.5, 0.5, 0). |

All four allow 0°, 90°, 180° and 270° rotations on the integer stud/plate
grid. The upper halves of the curved caps can overhang. Their recessed
receiver rows and top surfaces supply no eligible support in this matching
contract. The small internal cylinder primitives on 15068 are underside
features. Source-backed 3040b studs and the independent LDCad female snap
records establish the admitted interfaces. Stud matching checks position,
direction, type and mating plane. The source frame for the existing 15068
visual asset exports with its LDraw origin on the bottom plane.
[3040b connector evidence](https://raw.githubusercontent.com/RolandMelkert/LDCadShadowLibrary/main/parts/s/3040s01.dat) ·
[11477 connector evidence](https://raw.githubusercontent.com/RolandMelkert/LDCadShadowLibrary/main/parts/s/11477s01.dat) ·
[15068 connector evidence](https://raw.githubusercontent.com/RolandMelkert/LDCadShadowLibrary/main/parts/s/15068s01.dat)

The closed nominal bodies use the reviewed LDraw outer slopes and six
facets of the curved roof. The hollow clutch recesses are filled in the body
proxy. The protection mask uses every cell of positive body volume. The
frozen coverage metric still samples cell centres. Contact between two
reserved envelopes is disallowed when they overlap in volume, even for
some geometrically clear body pairs. The visual model independently uses
the normalized official LDraw assets within the triangle cap. Source
attribution, CC BY 4.0 notices, hashes and regeneration instructions are in
[part geometry provenance](../../part_geometry/README.md#v84-slope-and-curved-cap-visual-assets).

The three added parts are restricted to their verified base colours and
reviewed supplemental pairs. Supplemental manufacturer element IDs are
11477 Dark Tan 6101254 and Medium Nougat 6167646, 15068 Light Nougat 6480363
and Medium Nougat 6312473, and 3040b Medium Nougat 6058135. LEGO's inventory
and element images provide manufacture evidence. For the normal light-grey
diagnostic export the corresponding elements are 6028813, 6102357 and
4211614. [11477 manufacturer listing](https://www.lego.com/de-de/pick-and-build/pick-a-brick?appearsIn=21371) ·
[15068 manufacturer listing](https://www.lego.com/pl-pl/pick-and-build/pick-a-brick?appearsIn=71861) ·
[3040 manufacturer listing](https://www.lego.com/en-gb/pick-and-build/pick-a-brick?appearsIn=75443)

M12A and M12B had independently located receiver evidence for the exact
41769a wedge variant. However, its old fit polygon and its connector
coordinates are inconsistent in orientation, including a top stud that
falls outside the fit polygon at the narrow end. The official LDraw file
also includes a bevel along that edge. A reviewed collision hull, matching
source transform and LDraw export are needed together before enabling it
in V8.4. The mirrored wedge, inverted slopes, rounds, sideways interfaces,
and half-stud offsets were deferred.
[M12A calibration](milestone-12a-verified-part-mechanics-results.md) ·
[M12C fidelity results](milestone-12c-wedge-fidelity-results.md)

## Search and acceptance

The fitter alternates exposed missing cells and excessive visible depth
across the five fixed orthographic cameras. The optional ROI gives those
seeds higher priority. It evaluates one-stud plate recovery, two-stud
overhangs, two-layer plate bonds, and the four reviewed nonrectangular
parts. A patch can cut through several existing pieces, trim a displaced
plate layer above curves, and re-tile the remainder in larger bricks or
plate layers. Existing ground-plane placements stay fixed.

For each eligible patch the exact five-view depth difference is compared
to the continuous source in fixed projected crops. Retained parts on the
same rays remain available for occlusion. Missing and excess first hits
cost 16 mm, shared rays use capped absolute depth error, and a patch needs
at least six changed rays and 0.2 mm per changed ray of combined gain.
Neither the full model nor the head ROI may increase its summed loss.
External neighbors must keep a direct attachment in each prior direction,
and all new parts must remain grounded and linked. An unsuccessful trial
does not mutate placements, owner cells, links or lineage.

The search supports up to six removals and 18 additions, up to 64 primary
poses or two-layer patterns per neighborhood with at most two deterministic
stock tilings per pose, and a 440-neighborhood and 180-acceptance ceiling.
This run allowed 8,000 primary trials, 150 seconds per stage and 480 seconds
across the process. The search saves an atomic replacement record after
each acceptance. The supervisor, and the independently rebuilt final
assembly, are reused from the V8 workflow. The cap stays at 6,000 parts.

## Real-world result

The single geometry search retained 69 patches and stopped at its stage
deadline after 6,874 primary trials, 574 scored candidates, and 135
neighborhoods. The final model has 4,449 placements, 250 more than V8.3,
with 1,551 available under the 6,000-part cap. The specialized inventory
contains 17 3040b, nine 4286 and three 11477. No 15068 candidate was
retained. Its largest exclusions were protected-space overlap (1,641),
lost direct support (268), displacement of a retained specialized part
(60), lost external attachment (55), and insufficient continuous gain
(48). Nine other 15068 candidates were outranked by a better patch.

| Rejection or screening outcome | Primary trials |
| --- | ---: |
| Protected space | 4,758 |
| Lost direct support | 966 |
| Insufficient continuous-surface improvement | 269 |
| Would displace an earlier specialized fit | 240 |
| Better local arrangement selected | 206 |
| Lost external attachment | 102 |
| Would cross original connector groups | 98 |
| Fragmented connector paths | 86 |
| Out of bounds | 40 |
| Fewer than six changed rays | 29 |
| Too many intersecting placements | 10 |
| Regional depth loss | 1 |
| **Total rejected** | **6,805** |

Coverage moved from 98.9199% to 99.0332%. The head had 277 missing target
cells before and 223 after. Of the 212 missing cells that originally
intersected observed source surfaces, 84 were recovered and 14 different
observed cells were newly uncovered after shaping, for a net reduction to
142. Attribution by the final placement identifies 33 recovered cells in
two-layer plate bonds, 19 in one-layer overhangs, 17 in 4286-led patches,
13 in 3040b-led patches, one in a 11477-led patch and one in a one-stud
plate patch. This counts re-tiled stock in the patch where it was placed.
Blank regions that remain lack evidence of a feasible fit under this
bounded search.

### Continuous head depth

Mean absolute depth uses rays with both hits. Combined loss includes the
missing and excess rays. Both datasets compare the same source and cameras.

| Head view | Mean absolute depth error in mm | Combined depth loss in mm | Missing rays | Excess rays |
| --- | ---: | ---: | ---: | ---: |
| Front | 4.0165 → 3.8571 | 4.3816 → 4.2328 | 2,360 → 2,358 | 1,025 → 993 |
| Side | 2.7394 → 2.6803 | 3.3431 → 3.1490 | 3,028 → 2,168 | 766 → 851 |
| Opposite side | 3.2923 → 3.0489 | 3.7450 → 3.4237 | 3,028 → 2,168 | 766 → 851 |
| Rear | 4.4120 → 3.9849 | 4.5816 → 4.1766 | 2,360 → 2,358 | 1,025 → 993 |
| Top | 3.6975 → 3.6596 | 3.7210 → 3.6930 | 1,579 → 1,579 | 956 → 956 |

The summed head ray loss fell 5.80%, from 1,384,536 to 1,304,281 mm-rays.
The full model fell 1.10%, from 1,883,224 to 1,862,584 mm-rays. Visible
sampled nearest-distance means in the head fell from 2.275 to 2.172 mm
source-to-LEGO and from 2.505 to 2.389 mm LEGO-to-source. The symmetric
head P95 fell from 5.440 to 4.979 mm. Full-model means fell from 9.338
to 9.285 mm and from 2.586 to 2.537 mm respectively. This nearest-sample
metric reuses the same source points on a 12-pixel lattice. It observes
first-visible hulls in five views, so includes sampling error and omits
hidden internal and underside geometry. Normal agreement varied by view.
The head opposite-side mean normal angle rose from 34.17° to 35.36° while
the top angle fell from 43.44° to 43.21°.

The frozen coarse-box metric reported a separate trade-off. Front silhouette
IoU rose from 0.973336 to 0.973606 and side IoU from 0.960481 to 0.963965.
Top IoU stayed at 0.595489 and perspective changed from 0.890405 to
0.890394. Its sampled mean source-to-LEGO distance rose from 13.585 to
13.648 mm and the reverse mean from 7.003 to 7.033 mm. Those distances
use historical cell-centre occupancy followed by a voxel surface. The
continuous evaluations use the exposed part bodies.

### Appearance and mechanics

The same normal and distance gates and verified palette were used for
the before and after colour correspondence. Among the rays that matched
both assemblies, head mean CIEDE2000 moved from 9.9983 to 10.0291 across
261,072 rays. The full model moved from 8.4640 to 8.4725 across 239,075
rays. Matched head rays grew from 261,519 to 264,955. This is a small colour
error increase alongside the geometric gains.

The independent mixed-body rebuild found zero collisions, out-of-bounds
placements, unevaluated placements, protected cells filled, unsupported
placements and ungrounded placements. The membership of all 90 original
connector components was preserved. The assembly still has 90 components
and 85 isolated placements. Connection edges rose from 8,620 to 8,938.
The model remains incomplete. Structural stability and human assembly
feasibility were unevaluated.

## Artifacts

The [manifest](../../artifacts/v8/human-bust-48-v84/artifact-manifest.json)
lists the generated outputs. The actual before and after comparisons are
available for the [monochromatic head](../../artifacts/v8/human-bust-48-v84/roi-monochromatic-before-after.png)
and the [coloured head](../../artifacts/v8/human-bust-48-v84/roi-coloured-before-after.png).
The [full shaded comparison](../../artifacts/v8/human-bust-48-v84/shaded-comparison.png)
and [local patch examples](../../artifacts/v8/human-bust-48-v84/local-reconstruction-examples.png)
use the exported part placements. The GLB includes verified placement
colours, with the existing visual mesh budget and explicit body proxies.
The production viewer's static part list has no entries for the added
parts. The offline GLB and LDraw exports carry their actual geometry.

- [Coloured canonical JSON](../../artifacts/v8/human-bust-48-v84/diagnostic-source-color-canonical-lego-model.json)
- [Coloured LDraw](../../artifacts/v8/human-bust-48-v84/diagnostic-source-color-model.ldr)
- [Coloured BOM](../../artifacts/v8/human-bust-48-v84/diagnostic-source-color-parts-list.json)
- [Visual GLB](../../artifacts/v8/human-bust-48-v84/incomplete-visual-LDraw-and-nominal-proxies.glb)
- [Mechanical validation](../../artifacts/v8/human-bust-48-v84/mechanical-validation.json)
- [Shape and colour metrics](../../artifacts/v8/human-bust-48-v84/shape-aware-fidelity.json)
- [Visible sample distances](../../artifacts/v8/human-bust-48-v84/visible-surface-distances.json)
- [Missing observed surface cells](../../artifacts/v8/human-bust-48-v84/missing-visible-surface.json)
- [Local candidate and patch decisions](../../artifacts/v8/human-bust-48-v84/local-reconstruction.json)
- [Durable run state and timings](../../artifacts/v8/human-bust-48-v84/run-state.json)

## Windows CMD reproduction

The geometry search ran once. The first executable reached final geometry
validation, but a missed texture-loading flag caused the colour sheet to
fail. The original search and its 69-patch checkpoint are preserved under
`artifacts/v8/human-bust-48-v84-search/`. The corrected runner reapplied
those poses, rechecked the mechanics, loaded the source texture and rebuilt
the final exports. The final run state records both sets of timings.
The original bounded search took 147.297 seconds. Replay of the accepted
patches took 0.422 seconds.

From Windows CMD with the locked backend environment installed, replay the
same accepted geometry into a fresh directory.

```cmd
cd /d "C:\Users\Regan\Desktop\image-to-lego-reliability\backend"
.venv\Scripts\python.exe scripts\run_geometry_first_v8.py --source "C:\Users\Regan\Desktop\lego-fidelity-experiments\inputs\sam_altman.glb" --expected-sha256 498b297b44ba6b4fce1547454290be06d2cd6ea977e46c266ba2c7d4f00f4456 --width-studs 48 --up-axis y --max-parts 6000 --roi 13 9 63 33 35 120 --reconstruct-surface --reuse-baseline ..\artifacts\v8\human-bust-48-v83 --replay-reconstruction ..\artifacts\v8\human-bust-48-v84\reconstruction-checkpoint.json --output-dir ..\artifacts\v8\human-bust-48-v84-repro --max-stage-seconds 150 --max-wall-seconds 480
```

For a fresh bounded search, omit the replay argument and pass
`--reconstruction-attempts 8000`. A stage deadline can choose an earlier
or later prefix of the deterministic search on different hardware. Exit
code 1 and `incomplete` in `run-state.json` are expected for this model.

## Implementation and checks

| Scope | Files |
| --- | --- |
| Offline catalogue and mechanical qualification | `v84_parts.py`, `v83_mechanics.py`, `v83_palette.py`, `part_coordinates.py` |
| Local patch search, scoring and audit | `v84_reconstruction.py`, `v83_refinement.py` |
| Saved baseline verification, replay and exports | `v84_run.py`, `v83_run.py`, `v8_outputs.py`, `scripts/run_geometry_first_v8.py` |
| Tests | `backend/tests/test_v84_reconstruction.py` |
| LDraw source and assets | `part_geometry/ldraw_source/`, `part_geometry/README.md`, `part_geometry_assets/11477.json`, `part_geometry_assets/3040b.json` |
| Documentation | `docs/architecture/geometry-first-v8.md`, this report |

The V8 and selected connector, catalogue, wedge and packing suite passed
137 tests. An additional 98 selected legacy surface-grid, staged wedge,
catalogue silhouette and M12C tests passed. The final V8.4 suite also
exercises a two-layer overhang and exact checkpoint replay. Ruff, mypy,
focused formatting and whitespace checks passed on the working copy.
The branch is `feature/conversion-fidelity-improvements`. Read-only
Git status shows existing in-progress changes alongside the V8.4 files.

The final V8.4 suite passed 12 tests. The artifact audit decoded all 71
PNGs, checked the GLB header and normalized colours, confirmed both
4,449-line LDraw exports against their canonical part and colour pairs,
and matched both BOMs to their models. The checkpoint replay reproduced
the exact pose sequence from the original search. The manifest covers
95 files. Final shaded comparisons and local examples took 52.422
seconds inside the replay process.
