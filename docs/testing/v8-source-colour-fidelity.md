# V8 source base-colour fidelity

The comparison starts from main at `2f7aff1` (PR #130) and uses the original
`artifacts/catalog-expansion/milestone-11a/inputs/SheenChair.glb`. Its SHA-256 is
`f0af2a2b102d28d540236306ae19f8fb36842df76bd38cf76f063f9bd2853399`.

## Implementation review

| Changed file | Reviewed responsibility |
| --- | --- |
| `backend/app/conversion/core.py` | Separates scene loading from the existing flattening operation. Classic still calls the same loader and flattening with merged visuals. V8 drops multipart visuals before flattening. |
| `backend/app/conversion/geometry_first_v8.py` | Prepares geometry once and supplies separate incumbent planning and corrected final-colour observations. |
| `backend/app/conversion/high_fidelity.py` | Enables final-colour observations for the opt-in V8 path. Packing, foundation, piece cap and independent mechanical audit use the incumbent contract. |
| `backend/app/conversion/v8_appearance.py` | Associates primitive defaults with ordered instance face ranges, samples supported glTF appearance, and enforces texture and instance limits. |
| `backend/app/conversion/v83_surface.py` | Carries sample validity through geometric correspondence and leaves placements without colour evidence on their existing fallback. |
| `backend/tests/test_geometry_first_v8.py` | Covers primitive and instance binding, reflected winding, authored transforms, materials and budget fallback, and shared texture pixels. |
| `docs/testing/high-fidelity-integration.md` | Records the current atlas-free source preparation contract. |
| `docs/testing/v8-source-colour-fidelity.md` | Records qualification, performance and known limits. |

Triangle primitive order relies on the pinned trimesh GLB loader's insertion
order. Each active instance's flattened face range is checked against its
local indices in either identical or reversed corner order. Different
primitive modes, mismatched ranges and unreviewed appearance configurations
use fallback. Retest association when upgrading that loader. Textures are
shared by GLB image index within a job. A singleton also reuses the decoded
planning image after validation against the embedded image dimensions and
format. Final surface sampling bypasses grouping for a singleton and reuses
all valid correspondence rows directly. Limits remain 256 appearance
primitives and instances and 4,194,304 decoded base-colour pixels in aggregate.

V4 remains the default and V8 remains opt-in at a maximum of 2,500 pieces.
The change set contains no schema, Terraform or release workflow changes.

## Sheen Chair source

The default scene has four mesh nodes, each instancing a distinct mesh with one
triangle primitive. The total is 39,936 triangles. The fabric, wood and metal
nodes have identity transforms. The label node has translation
`(-0.0006629925, 0.23622, 0.0596007444)` and XYZW rotation quaternion
`(-0.0436193831, 0, 0, 0.999048233)`. All four primitives include
`TEXCOORD_0` and `TEXCOORD_1`. The active base-colour textures use UV set 0.
Factors below are linear RGBA, and rotations are in radians.

| Primitive | Triangles | Default material | Base-colour factor | Base-colour texture and transform |
| --- | ---: | --- | --- | --- |
| Fabric | 26,176 | 0, Mango Velvet | (0.883, 0.035, 0, 1) | 512×512 grayscale fabric albedo, scale (7, 7), offset (-3, 3) |
| Wood | 9,792 | 1, Brown | (0.14, 0.07, 0.01, 1) | 512×512 grayscale wood albedo, scale (3, 3), rotation 0.08726647, offset (-0.8635584, 1.12502563) |
| Metal | 3,840 | 2, Metal | (0.28, 0.26, 0.23, 1) | Factor only |
| Label | 128 | 3, Label | (1, 1, 1, 1), implicit | 1024×512 RGB label with identity transform |

The seven embedded images are PNGs. The four other maps are a 1024×1024 fabric
normal map, a shared 512×512 occlusion map, and two 512×512 wood
metallic-roughness maps. The fabric normal map uses UV set 0 with scale (2, 2)
and offset (-0.5, 0.5). The occlusion map uses UV set 1 with identity transform.
The two wood metallic-roughness maps use the wood albedo transform. The shared
sampler uses repeat wrapping, linear magnification and trilinear minification.
Offline point samples use the magnification filter at the embedded image's
base level.

`KHR_texture_transform` is required. Sheen and material variants are optional.
The default fabric and wood indices are 0 and 1. The Peacock Velvet mapping
would select indices 4 and 5, with factors (0, 0.094, 0.099, 1) and
(0.036, 0.036, 0.036, 1), respectively. The conversion has no variant
selection and therefore uses the primitive defaults. Sheen changes the lit
view of the fabric. LEGO colour matching uses base colour.

## Root causes

V8's incumbent `SourceAppearance.status` was
`unsupported multiple primitives or instances`. Scene preparation discarded
the multipart visuals before flattening to preserve PR #127's memory bound.
Every eligible surface match was then counted as `materialUnavailable`. The
placed parts kept the packer's verified fallback colours.

The corrected sampler associates each primitive with its instance face ranges
and checks triangle order against the flattened mesh. It applies the authored
affine transform to the UV corners, interpolates them with the rasterizer's
barycentric weights, applies sampler wrapping, and filters decoded sRGB texels
in linear space. It multiplies the linear result by the material factor
before encoding the sampled RGB for palette matching. The sampler
shares embedded images across instances and retains the atlas-free flattening.
Synthetic cases cover a linear factor, two materials in one mesh,
reflected repeated instances, a UV set override, transformed wrapping,
optional sheen and variants, alpha-mask fallback and the texture budget.

Classic V4 uses the merged trimesh texture atlas. In the pinned trimesh 4.12.2
implementation, atlas baking multiplies byte RGB texels by the byte-valued
material factor and casts to uint8 without normalization. For example, a
fabric texel with intensity 238 and factor bytes (225, 9, 0) wraps to
(46, 94, 0). The atlas also omits the authored UV transforms. The byte wrap
explains the hue shift, as varying grayscale inputs change channel ordering
after the cast, even without a transform error.

| Primitive | Flattened face | V4 centroid RGB | Independent source centroid RGB | V4 nearest swatch |
| --- | ---: | --- | --- | --- |
| Fabric | 13,767 | (110, 176, 0) | (210, 44, 0) | Lime |
| Fabric | 13,778 | (70, 113, 0) | (232, 50, 0) | Green |
| Fabric | 13,760 | (228, 178, 0) | (231, 50, 0) | Yellow |
| Wood | 3,971 | (44, 150, 25) | (70, 49, 14) | Green |

Classic Balanced reproduced 683 pieces, including 381 lime, 102 green and
52 yellow. Its colouring pass logged 39,936 texture samples and five
fallback placements. Classic remains the default. The correction is confined
to High Fidelity's final colouring.

## Fixed-geometry validation

Both V8 runs used Y up and the 2,500-piece limit. The baseline uses the
incumbent sampler for both planning and colouring. The correction keeps the
incumbent planning input and replaces the colouring samples after packing.
The independently decoded base-colour reference uses the original GLB
buffers, default materials, texture transforms and sampler settings. Five
matched 400×400 orthographic views compare palette RGB against the reference
on shared rays within 8.62 mm depth. This evaluation does not reuse the
production RGB samples. Production sample coverage uses its additional
normal-alignment gate. The fallback counts refer to subject placements with
zero valid matches.

| Fixture | Total pieces | Valid samples / eligible | Subject fallback placements | Baseline mean / p95 ΔE00 | Corrected mean / p95 ΔE00 |
| --- | ---: | --- | --- | --- | --- |
| Sheen Chair | 737 | 0 → 168,720 / 168,720 | 694 → 120 / 694 | 38.98 / 47.42 | 8.05 / 10.86 |
| BoomBox | 2,192 | 308,168 / 308,168 | 683 / 2,149 | 12.82 / 73.11 | 12.82 / 73.11 |
| Barramundi Fish | 928 | 44,658 / 44,658 | 56 / 923 | 11.38 / 17.38 | 11.38 / 17.38 |
| Duck | 1,432 | 208,097 / 208,097 | 292 / 1,417 | 7.26 / 14.22 | 7.26 / 14.22 |
| Avocado | 1,611 | 165,004 / 165,004 | 82 / 1,608 | 12.03 / 18.61 | 12.03 / 18.61 |
| Falcon 9 and Dragon 2 | 509 | 0 / 125,710 | 376 / 376 | 37.99 / 46.43 | 37.99 / 46.43 |

Sheen Chair rejected 46,281 rays on distance and 14,538 on normal alignment in
both runs. `materialUnavailable` dropped from 168,720 to zero. The palette
changed from 737 light bluish gray pieces to 444 red, 163 light bluish gray,
115 dark brown, 12 reddish brown, two dark tan and one dark orange.

| Sheen Chair region | Matched rays | Median reference RGB | Baseline mean / p95 ΔE00 | Corrected mean / p95 ΔE00 |
| --- | ---: | --- | --- | --- |
| Fabric cushions | 134,132 | (227, 49, 0) | 36.44 / 37.37 | 7.89 / 9.73 |
| Wooden legs | 46,449 | (74, 52, 15) | 46.61 / 48.56 | 8.26 / 17.38 |
| Metal details | 456 | (144, 139, 132) | 10.54 / 10.54 | 33.80 / 38.25 |

Red covered 98.3% of matched cushion rays. Dark brown and reddish brown
covered 94.8% of matched wood rays. The small visible metal region shares
parts with larger neighbouring surfaces and its error rose. Each placement
can use only one verified colour. The label had no depth-matched rays.

All six kept identical ordered poses, part identities, occupied geometry and
foundation structure. Independent audits matched for groundedness, support
edges, collisions, cavity permission and cavity exceptions. Sheen Chair
retained 6,932 occupied cells, 43 foundation pieces, 942 protected cavity
cells, 1,028 support edges, one grounded component and zero unsupported
placements or cavity exceptions. Inventory and instruction placement
indices reconcile with the canonical output.

Falcon exceeds the decoded texture budget. An initial partial-budget replay
sampled 3,527 of its 125,710 eligible rays and raised p95 error to 72.71. The
scene-wide budget fallback restores the incumbent canonical result, including
its colours. The final control artifacts are byte-identical to baseline.

## Packaged Linux worker

The job processor replayed the API, queue-job processing and canonical
artifact publication path with local repository and Blob fakes. Each
container had no network, one CPU, 2 GiB of memory with swap disabled, and
a 900-second timeout. Linux and Windows artifacts matched byte for byte.
Baseline and final wall times were measured in separate batches with
different host contention. They establish envelope compliance.

| Fixture | Baseline worker seconds / peak cgroup MiB | Initial qualification worker seconds / peak cgroup MiB |
| --- | --- | --- |
| Sheen Chair | 37.03 / 350.20 | 87.05 / 386.00 |
| BoomBox | 112.34 / 653.30 | 170.41 / 666.41 |
| Barramundi Fish | 52.84 / 457.98 | 112.07 / 470.91 |
| Duck | 48.18 / 425.52 | 102.14 / 435.95 |
| Avocado | 66.79 / 615.49 | 145.59 / 608.06 |
| Falcon 9 and Dragon 2 | 24.89 / 274.32 | 65.82 / 279.23 |

The highest peak process RSS in that replay was 697.46 MiB on BoomBox. The largest
assembly used 2,192 of the 2,500 allowed pieces.

### Paired integration timing

The earlier resource runs used concurrent workloads. The paired replay used
one benchmark container at a time, the same locked dependencies and worker
limits, and alternated main then candidate with candidate then main. Both
images ran the same offline job processor wrapper and fixture bytes. Timers
are wall-clock observations from the packaged process. Appearance preparation
covers the incumbent and corrected samplers. Source sampling is a subset of
surface capture, which also covers matched raster frames, correspondence and
palette error calculation. Validation includes foundation construction,
permission checks and the independent assembly audit. Worker time also
includes serialization and local artifact publication. The phases do not
sum to worker time.

The preliminary two-pair replay reproduced an extra 0.156 seconds of mean
appearance preparation on BoomBox. Embedded image work accounted for the
extra preparation. The worker deltas were −0.27 and +4.77 seconds across
the two pairs, with packing and validation varying by seconds. The final
implementation shares the already decoded singleton image and avoids grouping
or copying rows when every sample is usable.

| Fixture | Appearance preparation (s) | Source sampling (s) | Surface capture (s) | Packing (s) | Foundation and validation (s) | Worker (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Sheen Chair | 0.000 → 0.034 | 0.000 → 0.094 | 1.48 → 3.22 | 17.06 → 16.52 | 11.81 → 11.62 | 36.81 → 37.70 |
| BoomBox | 0.064 → 0.049 | 0.154 → 0.152 | 5.78 → 5.78 | 32.35 → 34.49 | 30.20 → 30.98 | 92.17 → 95.38 |
| Falcon 9 and Dragon 2 | 0.005 → 0.143 | <0.001 → <0.001 | 1.03 → 1.06 | 7.28 → 7.59 | 8.52 → 9.03 | 25.51 → 26.59 |

Values are means of two final runs per version, shown as main → candidate.
Worker deltas in run order were +0.57 and +1.21 seconds for Sheen Chair,
−2.14 and +8.56 seconds for BoomBox, and +0.19 and +1.97 seconds for Falcon.
Sheen Chair consistently spends about 1.7 seconds more in capture with
168,720 recovered colour samples. Falcon consistently spends about 0.14
seconds more preparing appearance before falling back. The sampled-colour
work on BoomBox stayed flat after decoder reuse. In its slower pair,
packing and validation together accounted for 7.43 seconds of the 8.56-second
wall gap. Packing inputs and operations, poses and audit results agreed.
The paired controls showed no consistent material worker-time increase
attributable to the appearance path. Peak candidate cgroup memory was
362.66 MiB for Sheen Chair, 659.15 MiB for BoomBox and 277.08 MiB for Falcon.
Raw paired measurements are saved under `paired-v1/` and `paired-final/`
in the evidence directory.

The final image also replayed Barramundi Fish, Duck and Avocado at the same
limits. Those three outputs and the paired outputs matched the previously
qualified canonical artifacts byte for byte, preserving the earlier mechanical
audit, inventory, instruction and browser evidence. All five controls still
match main byte for byte. The longest final replay was 98.27 seconds and the
highest final peak process RSS was 691.63 MiB, both on BoomBox.

Ruff lint, Ruff formatting and strict mypy passed. The final focused
backend run passed 112 tests and skipped ten opt-in local workflow tests.
An earlier run hit a packing-limit failure on the synthetic 2,500-cap box.
The failure did not recur in the final suite, in the dedicated high-fidelity
test run, or when running that case from clean main.
After the singleton performance adjustment, Ruff, formatting and strict mypy
passed again, along with eight targeted colour, texture and fallback regressions.

The local evidence directory is `artifacts/source-colour-fidelity/`. Each
fixture has five side-by-side PNGs with the independent original, incumbent
and corrected base-colour views, plus comparison metrics, canonical output,
inventory and build guide. Source files and generated evidence stay local.

## Authenticated local application

The isolated browser app imported the original and ran High Fidelity at
2,500. The published artifact matched the controlled result. In the model
viewer, the live Three.js material counts matched all 737 canonical
placements. All 44 inventory rows matched canonical part and colour
quantities. Build guide step 17 rendered its six active pieces in the
canonical material colours, including one red piece. The guide also
applies its existing active-piece highlighting. The 125-step guide accounted
for every placement. The browser used only loopback services. Captures and
the browser verification summary are in the evidence directory's `browser/`.
