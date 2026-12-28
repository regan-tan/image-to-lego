# Classic V4 source base-colour qualification

Baseline `1c9a8eb` (PR #131) and candidate
`fix/v4-source-colour-fidelity` use the same original GLB bytes. Classic
runs use Y up and Balanced, with a target of 300 and no hard cap.
High Fidelity runs use Y up and the opt-in hard cap of 2,500.

The final implementation is the compatibility follow-up below. The
original proposal and Falcon out-of-memory runs are retained as historical
evidence.

## Final integration scope

Classic loads and flattens geometry once with materials skipped. It uses
the existing surface grid and feeds the unreserved surface cells directly
to the existing projection hull and solver. After packing, it reads
glTF base colour at face centroids, streaming one embedded image at a
time. RGB votes still enter the existing cell, scene fallback and
verified part-colour selection in face order. Existing completed jobs
continue to serve their recorded artifacts. The publication fence and
canonical conflict handling still apply to interrupted jobs.

Qualification is limited to the recorded fixtures and settings. Shape
details omitted by the grid and solver remain outside the colour pass.
The connector audit and body collision proxies describe the nominal
assembly geometry. Physical assembly was not tested.

## Compatibility follow-up

The [failed compatibility gate](../../artifacts/v4-colour-compatibility/compatibility-report.md)
identified two publishing Classic GLBs that lost their red and blue
appearance when the original proposal applied V8's aggregate
4,194,304-pixel limit. Each exceeded that limit by 2,048 pixels.
Classic needs one centroid sample per triangle, so it can finish all
sampling for a texture before releasing it. High Fidelity uses the
resident sampler for later, arbitrary queries and keeps its existing
policy.

Classic binds the same primitive metadata to flattened face ranges,
then groups those ranges by embedded image index. Each supported used
image is opened and decoded once, even through multiple texture or
material records and repeated instances. Each range still uses its own
UV set and transform, wrap and filter, linear base-colour factor and
interpolated linear vertex colour. Uniform centroid weights make
reflected corner order immaterial. The same sampler resolves nearest
and linear-light bilinear queries. Only an RGB byte triple and validity
bit stored as a Boolean byte per face survive the image pass. Face
votes reach the existing palette and placement code in original face
order.

| Resource | Classic limit and rationale |
| --- | --- |
| Resident decoded pixel buffers | One image at a time, at most 5,242,880 pixels and 8,192 pixels per edge. The 80 MiB accounting budget allows 16 bytes per pixel for decoder scratch, Pillow source and RGB buffers and NumPy pixel export. Pillow's PNG metadata limits still apply. Whole-worker memory is measured separately. |
| Cumulative decode work | At most 20,971,520 pixels across 64 distinct used image indices and at most 16 MiB of referenced encoded image bytes, including aliases across distinct indices. The pixel budget is charged before decoding, including attempts that fail. |
| Sample and binding buffers | At most 500,000 flattened faces and 1,500,000 flattened vertices, with the existing 256-primitive and 256-instance limits. Retained face UV and vertex RGB arrays occupy at most 60 MB together. Compact RGB and mask evidence takes at most 2 MB. Accessor expansion is temporary and sampling works in batches of at most 8,192 faces. |

If a scene exceeds a resource limit, Classic uses the neutral scene
fallback for the whole model, even if preceding images provided votes.
Unsupported, animated or unreadable individual images contribute no
local votes. Valid headers are charged before the animation check or
RGB decode. A header that cannot be opened has no dimensions to charge
and still counts toward encoded image work. The Pillow core is closed
and its metadata reference released before sampling the NumPy RGB
array. That array is released before the next image is opened.
Supported primitives retain the existing local and scene palette
fallback behavior. The resource limits are additional
appearance bounds within the existing 1 CPU, 2 GiB, 900-second worker
envelope. They do not alter geometry admission or packing.

Classic supports opaque base colour from supported embedded PNG or
JPEG images, supported material factors and supported vertex-colour
accessors. The sampler uses the base image level. Lighting, metallic
and sheen response, non-opaque materials and unsupported formats or
extensions remain outside the qualified sampling contract.

### Follow-up changed files

| File | Change |
| --- | --- |
| `backend/app/conversion/core.py` | Consume compact Classic evidence in face order and apply the existing neutral path directly when evidence is unavailable. The pending atlas-free geometry changes remain in place. |
| `backend/app/conversion/v8_appearance.py` | Share primitive binding and sampling math, with distinct Classic sequential and V8 resident texture policies. |
| `backend/tests/test_converter.py` | Check separate policies, shared image and instance sampling, vertex colour, bounded batches, buffer release and deterministic fallback. |
| `docs/testing/v4-source-colour-fidelity.md` | Record the revised decision, limits, verification and acceptance verdict. |

New local evidence lives under `artifacts/v4-colour-streaming/`. The
failed gate, original qualification and Falcon diagnostic remain in
their respective directories.

### Compatibility gate results

All three corrected artifacts are byte-identical to the corresponding
`1c9a8eb` artifacts. Each contains two red and two blue pieces, zero
fallback placements and the same four ordered poses, authored bodies,
36 occupied cells, two connector components and edges, zero isolated
or unsupported placements, zero body collision proxy pairs, and two
reconciled build steps. The below-budget control is also byte-identical
to the prior proposal. The independent direct-GLB comparison used the
same 153,720 overlapping rays per fixture as the failed gate.

| Fixture | Mean / p95 ΔE00, prior proposal → corrected | Decodes / pixels | Worker s | Cgroup peak / process RSS peak MiB |
| --- | ---: | ---: | ---: | ---: |
| Singleton below | 13.624 / 46.888 → 13.624 / 46.888 | 1 / 4,192,256 | 2.06 | 186.38 / 246.88 |
| Singleton above | 36.627 / 39.507 → 13.624 / 46.888 | 1 / 4,196,352 | 1.93 | 186.27 / 246.73 |
| Multipart above | 36.627 / 39.507 → 13.624 / 46.888 | 2 / 4,196,352 | 1.73 | 158.06 / 219.32 |

The restored red and blue regions have respective mean errors of
0.000 and 23.278 ΔE00 on 63,749 and 89,971 matched rays in the multipart
case. The p95 increases back to the baseline because it again includes
blue reference rays covered by red pieces. The full material, inventory
and canonical comparisons are saved under `comparison/`.

### Resource boundary results

The adversarial fixtures use easily compressed RGBA PNGs, so encoded
size gives little indication of decoded cost. Each ran through the
packaged Linux worker with one CPU, 2 GiB, no swap or network, and a
900-second deadline. Counts track actual RGB decode calls, and the
two memory columns are whole-worker peaks.

| Case | Result | Decodes / pixels | Worker s | Cgroup peak / process RSS peak MiB |
| --- | --- | ---: | ---: | ---: |
| One 2,560 × 2,048 texture | At resident pixel limit, sampled | 1 / 5,242,880 | 13.00 | 205.55 / 266.52 |
| One 2,560 × 2,049 texture | Individual limit, neutral fallback | 0 / 0 | 17.23 | 144.86 / 205.05 |
| Four 2,560 × 2,048 textures | At cumulative limit, all sampled | 4 / 20,971,520 | 35.54 | 209.35 / 269.21 |
| Five 2,560 × 2,048 textures | Cumulative limit, all votes discarded | 4 / 20,971,520 | 28.87 | 209.96 / 270.04 |
| One 8,193 × 1 texture | Edge limit, neutral fallback | 0 / 0 | 22.31 | 144.58 / 204.83 |
| One 2,560 × 2,048 texture, repeated instance | Both instances sampled | 1 / 5,242,880 | 3.29 | 200.77 / 261.65 |

### Initial streaming corpus and Falcon

All six jobs published within the unchanged worker envelope. The five
non-Falcon runs are byte-identical to the prior Classic colour proposal
and preserve their recorded independent colour results. The new
comparisons against `1c9a8eb` again match ordered poses, non-colour
fields, authored geometry, connector audit and body collision proxies.
The inventory and guide reconcile against each artifact.

| Fixture | Corrected mean / p95 ΔE00 | Decodes / pixels | Worker s | Cgroup peak / process RSS peak MiB |
| --- | ---: | ---: | ---: | ---: |
| Sheen Chair | 9.570 / 31.375 | 3 / 1,048,576 | 57.81 | 1,079.10 / 1,137.66 |
| BoomBox | 16.956 / 54.688 | 1 / 4,194,304 | 133.22 | 1,579.68 / 1,637.10 |
| Barramundi Fish | 14.434 / 30.470 | 1 / 4,194,304 | 154.07 | 1,396.58 / 1,454.71 |
| Avocado | 20.270 / 43.049 | 1 / 4,194,304 | 142.86 | 1,381.19 / 1,438.04 |
| Duck | 7.764 / 17.035 | 1 / 1,048,576 | 102.39 | 1,270.46 / 1,327.43 |
| Falcon 9 and Dragon 2 | 38.667 / 74.513 | 7 / 18,874,368 | 98.75 | 1,394.70 / 1,453.73 |

Falcon sampled 96,317 face centroids. The largest decoded images are
2,048 × 2,048 and the seven-image total is 18 Mi pixels, within both
Classic bounds. Its 713-piece palette changed from all light bluish gray
to 568 white, 124 yellow and 21 black. Placements without local colour
votes fell from 713 to 523 and still use the existing scene palette
fallback. Its canonical SHA-256 is
`7f814c92f53d02a1052fd5424cade00e85c38b7fac580f20bb5b09e17997f063`.
The review-image replay decoded the same seven images, published the
same bytes in 169.72 seconds and peaked at 1,401.32 MiB cgroup memory
and 1,456.45 MiB process RSS.
The colour comparison uses the prior atlas-free neutral proposal. The
original atlas-bearing production Falcon ran out of memory before publication.
All 713 ordered poses, 2,410 occupied cells, 186 connector components,
552 connector edges, 120 isolated placements, zero unsupported
placements and zero collision proxy pairs match the neutral artifact
and historical geometry-only proof.

On 6,611 matched Falcon rays, mean ΔE00 moved from 38.883 to 38.667
while p95 rose from 46.425 to 74.513. The 1,543 railing rays improved
from 35.450 to 9.431 mean ΔE00. The 2,688 main body material rays
regressed from 40.366 to 56.807 mean ΔE00 and from 46.425 to 74.513 p95
as those surfaces changed from light bluish gray to white pieces.

#### Falcon sampling and placement diagnostic

An independent GLB reader decoded raw accessor and image buffer views
and applied UV interpolation, wrap, filtering and the linear material
factor separately from the production sampler. All 96,317 face
centroid RGB values matched exactly across 16 material groups. Example
samples include face 136 on the railing (255, 210, 0), face 18,880 on
the main body material (40, 40, 40), and faces 1,882 and 33,827 on
the first-stage skin (241, 241, 241) and (55, 55, 55).

The diagnostic traced the five orthographic views through the published
placement footprints. On the main body material, the ray and centroid
palette keys differed on 716 of 2,688 rays, showing variation within
faces. Of those 2,688 rays, 2,333 landed on pieces with no local vote and
used the scene's white fallback. The other 355 landed on pieces whose
local votes chose white, even though most of those rays sampled black.
Palette quantization happens before cell voting. The final verified
part-colour lookup changed zero of the 713 winning swatches. The
correspondence between source surfaces and occupied cells, centroid
sampling and one swatch per piece account for the observed colour loss
within this diagnostic. No Falcon-specific tuning was added.

The 523 fallback pieces represent 73.4% of the assembly. The independent
geometry diagnostic reproduced the ordered poses, including the 186
connector components and 120 isolated placements. These are limitations
of the existing Classic assembly on this fixture.

### Authenticated application replay

Fresh test accounts in the isolated loopback stack imported both
over-budget GLBs and converted them in Classic mode at the UI's Simple
target of 100. Each canonical artifact contained 395 red and nine blue
pieces. The Three.js viewer matched the 404 canonical swatches. All
21 inventory rows and the purchase CSV matched the canonical part
and colour quantities. The 68-step guide used the canonical placement
indices and colours. The first rendered step matched its six red
canonical pieces. Browser logs recorded only loopback traffic. An
initial singleton project-creation timeout cleared on retry with a
fresh browser profile. Captures and summaries are under
`browser/<fixture>/` in the follow-up evidence directory, with a
separate `browser-review/<fixture>/` replay on the review image.

### Reproduction and evidence

The follow-up harnesses under `artifacts/v4-colour-streaming/` use
the original input GLBs and direct-GLB comparison code. The worker
launcher uses the real conversion job processor with local repository
and Blob fakes. Each worker container runs with no network, one CPU,
2 GiB of RAM, no swap and a 900-second timeout. Docker exit inspections,
canonical hashes, phase times and decode sizes are saved with the
artifacts. Times are single-run observations. The independent
comparison uses five 400 × 400 orthographic views and the existing
8.62 mm depth tolerance.

```powershell
$evidence = 'artifacts/v4-colour-streaming'
docker build --pull=false -t image-to-lego-api:v4-colour-streaming-review backend
& backend/.venv/Scripts/python.exe "$evidence/make-adversarial.py"
& "$evidence/run-worker.ps1" -Suite @('compatibility','v4','v8','adversarial') `
  -Image image-to-lego-api:v4-colour-streaming-review -RunSuffix replay
```

For the preserved run layout, use the copied comparison scripts from
`backend/` with `PYTHONPATH=.` and the fixture keys shown in
`run-worker.ps1`. The report paths in those scripts refer to the
unsuffixed corpus. Point them to the new run directories when comparing
a replay. `verify-results.py` checks the initial outputs, parity
and resource bounds. The final review image adds explicit Pillow
metadata release between images and handles malformed decoder headers
as unreadable textures. Its two conversion modules match the working
tree by SHA-256. Review-image runs are kept alongside the corpus and
recheck both over-budget cases, the below-budget control, the resource
boundaries and Falcon.

### Other conversion mode contracts

All six High Fidelity replays are byte-identical to both the qualified
V8 references and the saved `1c9a8eb` V8 runs. The revised policy is
Classic-only. The V8 replays completed in 26.24–135.96 seconds and
peaked at 322.81–700.37 MiB of cgroup memory. Their per-fixture hashes
and peaks are in `verification-summary.txt`.

The packaged V3, V5 and V6 replays published the same canonical bytes
as `1c9a8eb`. The packaged V7 replay matches after excluding only the
existing `metadata.connectivityAware.solverRuntimeSeconds` diagnostic.
The V7 geometry, colours, inventory and instructions match.

The final backend Docker image runs as non-root and returned HTTP 200
from both health routes with networking disabled. The recorded local
browser replay used a separately built frontend. The frontend
runtime-entrypoint modification is outside this qualification diff.

### Final production image and artifact verification

The final production image is
`sha256:64101b4e2512438c73db12daf904a55cd24d8bf95738f0d49488c7718d445a8f`.
All 192 tracked production application files in the image match the
reviewed source files. The image excludes the local-development module
as specified by the production Docker context. The packaged `core.py`
and `v8_appearance.py` SHA-256 values are
`9f95a2d8b7d300a1ded276a4627a5941e8a8856340ca0f70fa940084b95e92d2`
and `2bada5a16e512e45be433e165f819aff770c6fd01646dea01117920f45955378`,
respectively.

| Original V4 compatibility case | Canonical SHA-256 reproduced by the final image |
| --- | --- |
| Singleton above the initial budget | `30f163ca61af85b4819e7f7acfdf7170099522f6861f0274ca9f21246864447a` |
| Multipart above the initial budget | `1a6846d1e6602b2c26a8464ac6eab0ca39506d190537c35b242fdae1d6eaea4a` |
| Singleton below the initial budget | `cf1a0369b121ec0e5afe0d18977d863b13d0c49d8f65673b04c3a05cfcf488d8` |

The final-image comparison checks raw canonical JSON bytes against
the saved compatibility artifacts, the prior corrected V4 outputs
and both sets of V8 references. Artifact SHA-256 values also match
the worker publication records. The compatibility and adversarial
replays use the same image ID as the final corpus runs. The adversarial
checks verify decode counts, cumulative work and whole-scene neutral
fallback at the over-limit boundaries. The final legacy-mode replay
uses the same production image and the same synthetic GLB as the
saved original V4-era control.

The local final evidence is under `artifacts/v4-colour-streaming/`.
It includes the diagnostic trace, image IDs and exit inspections,
worker records, artifact hashes and `final-integration-verification.txt`.
The metric tables for the initial corpus retain their original
timing measurements. Byte parity is what carries the paired colour,
inventory, instruction and ordered-pose results to the final image.

| Final Classic replay | Worker seconds | Cgroup peak MiB |
| --- | ---: | ---: |
| Sheen Chair | 63.96 | 1,075.36 |
| BoomBox | 155.24 | 1,547.89 |
| Barramundi Fish | 159.59 | 1,443.12 |
| Avocado | 125.48 | 1,428.57 |
| Duck | 122.31 | 1,270.36 |
| Falcon 9 and Dragon 2 | 169.72 | 1,401.32 |

The final V8 replays took 33.53–121.06 seconds and peaked at
322.45–700.23 MiB. The highest cgroup peak among the final-image
adversarial controls was 209.96 MiB. A second Falcon run on the
same image reproduced the canonical hash in 111.99 seconds and
peaked at 1,394.49 MiB.

### Final acceptance

**Accepted for draft integration with the explicit Falcon exception.**
Both over-budget compatibility fixtures match original V4 byte for byte,
and the below-budget control matches both previous versions. The five
non-Falcon Classic fixtures preserve the prior corrected canonical
artifacts. All six Classic jobs complete within the existing worker
envelope. All six V8 controls match both qualified and original V8 bytes.
The V3, V5 and V6 controls preserve canonical bytes. The V7 control
preserves the canonical payload apart from its measured solver runtime.

**Falcon exception.** Unchanged production V4 ran out of memory before
publication at both 2 and 4 GiB. The separate geometry-only diagnostic
reproduced the ordered poses and nominal mechanical audit. Colour
qualification compares the streaming output with the earlier atlas-free
neutral proposal. The project owner accepted the missing production
artifact and the mixed colour results, including the higher overall p95
and the higher main-body mean and p95. The acceptance covers the
documented corpus and does not establish general byte compatibility
or physical buildability.

Ruff lint and formatting and strict mypy passed. Backend checks passed
10 Classic appearance cases, five existing colour regressions, six V8
appearance and source limit cases, 15 packing and mechanical cases,
and 65 API, worker, queue, instruction and palette cases. The 10 opt-in
local workflow tests were skipped in pytest. The authenticated
browser replay exercised the two requested inputs separately. An
optional extended backend replay was stopped before completing. The
local application was returned to its previously stopped state after
verification, with its volumes and test projects preserved.

## Original qualification (historical)

## Root cause and implementation

Classic used the v3 colour pass to prepare its preliminary assembly, then
loaded and flattened the same scene again for final colouring. Trimesh
4.12.2's atlas baker multiplies sRGB bytes by its byte-valued PBR factor
and casts the unnormalized product to `uint8`. On Sheen Chair, a fabric
texel of 238 and factor bytes (225, 9, 0) yield (46, 94, 0). The
wraparound can reverse the order of red and green, and different
grayscale intensities produce different hues.

The hash of the original chair GLB is
`f0af2a2b102d28d540236306ae19f8fb36842df76bd38cf76f063f9bd2853399`.
In a separate in-memory diagnostic, removing the authored base-colour
UV transforms left every baseline atlas sample identical. It changed
the independent reference on the same faces. This reproduces both
problems independently of the candidate sampler.

| Face | Material | Baseline RGB | Reference RGB | Reference without authored transform |
| ---: | --- | --- | --- | --- |
| 13,767 | Fabric | 110, 176, 0 | 210, 44, 0 | 233, 50, 0 |
| 13,778 | Fabric | 70, 113, 0 | 232, 50, 0 | 227, 49, 0 |
| 13,760 | Fabric | 228, 178, 0 | 231, 50, 0 | 233, 50, 0 |
| 3,971 | Wood | 44, 150, 25 | 70, 49, 14 | 69, 48, 14 |

Classic asks trimesh for geometry with materials skipped and flattens it once.
The shared sampler from [V8 source-colour qualification](v8-source-colour-fidelity.md)
binds primitive defaults to ordered instance face ranges and handles reflected
winding. It reads supported embedded base-colour images only. The sampler
applies the authored UV set and affine transform, interpolates the UV,
wraps it, and filters nearest or bilinear at the base level. It decodes
sRGB texels before filtering and applies the linear base-colour factor
and optional linear vertex multiplier before encoding sRGB.

An assigned material without a base-colour texture or factor supplies the
glTF default of white. A primitive without authored material or vertex
colour supplies no palette evidence, preserving Classic's neutral model
fallback for uncoloured input. A part with no usable local votes keeps the
most frequent supported palette colour in the scene, or the neutral
light bluish gray when the scene supplies no evidence. Unsupported material
features use the same fallback. The shared limits are 256 appearance
primitives and instances and 4,194,304 decoded pixels, counted per distinct
embedded image. Exceeding the pixel budget discards scene appearance
rather than favouring a prefix of materials.

Classic grid sizing and wedge reservations depend on geometry. V3's
rectangles cover exactly the unreserved surface cells, so V4 can feed
those cells directly into the same projection hull and CP-SAT solver.
The solver and optional wedge refinement choose parts, poses and order
without source colours. After packing, Classic still samples triangle
centroids, casts each face vote into the same vertex and centroid cells,
and applies the same palette and verified part-colour selection.
The worker serializes those final placements and their instruction guide
and publishes the canonical artifact through the existing create-only
upload and attempt fence. Existing completed jobs still serve the
artifacts recorded for those jobs. An interrupted publication with
different regenerated bytes follows the existing canonical conflict path.

## Changed files

| File | Change |
| --- | --- |
| `backend/app/conversion/core.py` | Classic atlas-free loading, reuse of the existing grid rule, and post-packing source face votes. |
| `backend/app/conversion/v8_appearance.py` | Shared accessor decoding and Classic's opt-in implicit material factor and vertex multiplier handling. |
| `backend/tests/test_converter.py` | Classic fixture coverage for atlas avoidance, transformed and wrapped UVs, linear factors, repeated multipart instances and scene-wide budget fallback. The malformed-UV test now exercises the GLB input path. |
| `docs/testing/v4-source-colour-fidelity.md` | Qualification, Falcon diagnosis, reproduction steps and limitations. |

The original Falcon follow-up changed only this report among the four qualification files.
The pre-existing line-ending change in
`frontend/docker-entrypoint.d/40-runtime-config.sh` is unrelated.

## Method and reproduction

The original files are in the same locations as in the V8 qualification.
Four are under `artifacts/catalog-expansion/milestone-11a/inputs/`
(`SheenChair.glb`, `BoomBox.glb`, `BarramundiFish.glb`, `Avocado.glb`).
Duck is `artifacts/m7b-corpus/model (duck).glb`. Falcon is
`spacex_falcon_9_and_dragon_2.glb` in the local Downloads folder.
Worker reports record the input SHA-256 and canonical SHA-256 for each run.

New files and measurements are local under
`artifacts/v4-source-colour-fidelity/`. Use that directory's
`run-worker.ps1`, `profile-worker.py`, `worker.py` and `compare.py` for
replay. Archive `1c9a8eb` into a fresh directory and build its `backend`
as `image-to-lego-api:v4-colour-1c9a8eb`. Build the candidate `backend` as
`image-to-lego-api:v4-colour-candidate`. The Docker builds share base
image digests and the frozen dependency layer. Each invocation runs the
real job processor with a local repository and Blob fake. The container
has no network, one CPU, 2 GiB of RAM, no swap and a 900-second deadline.
Run the pairs one container at a time, reversing the baseline/candidate
order between fixtures. Pass `-Evidence` to the launcher to use a fresh
output directory. For `compare.py`, copy the comparison script to that
directory as a sibling of the historical `source-colour-fidelity` directory.

```powershell
$fixture = 'SheenChair'
$out = 'artifacts/v4-source-colour-fidelity'
& "$out/run-worker.ps1" $fixture baseline v4
& "$out/run-worker.ps1" $fixture candidate v4

Push-Location backend
$env:PYTHONPATH = '.'
.venv/Scripts/python.exe ../artifacts/v4-source-colour-fidelity/compare.py SheenChair
Pop-Location
```

Use the fixture keys `boombox`, `BarramundiFish`, `avocado`, `duck`
and `falcon` for the other inputs. Pass `v8` to the worker launcher for
the High Fidelity replay. Run `summarize.py` from the evidence directory
with Python's `-X utf8` flag to compare V8 bytes with the saved references.

The comparison reuses the direct-GLB reference implementation saved with
the V8 evidence. It reads buffer views and decodes pixels independently
of the corrected production sampler. It rasterizes the source and actual
authored LEGO bodies in the V4 grid frame in five orthographic views at
400 by 400 pixels. Only shared rays within 8.62 mm depth contribute to
CIEDE2000. Per-material coverage includes visible reference rays and
those that have a depth match. These ray measurements are separate from
the face votes used to colour the model. The comparisons also reconcile
verified inventory counts and every instruction placement index and
step quantity against the canonical JSON.

## Classic results

Results are baseline → candidate. Peak memory is the container's cgroup
peak. Raw `phases.json` files show scene loading, flattening, grid selection,
occupancy, packing, fidelity, face sampling and placement colouring.
Some timers nest, so the phases do not sum to worker time.

| Fixture | Matched rays | Mean / p95 ΔE00 | Pieces | Fallback placements | Worker seconds | Peak MiB |
| --- | ---: | --- | ---: | --- | --- | --- |
| Sheen Chair | 101,315 | 55.414 / 66.613 → 9.570 / 31.375 | 683 | 214 → 214 | 66.43 → 60.45 | 1181.49 → 1072.09 |
| BoomBox | 178,544 | 17.427 / 66.468 → 16.956 / 54.688 | 749 | 340 → 340 | 141.71 → 136.85 | 1674.43 → 1564.07 |
| Barramundi Fish | 39,286 | 14.610 / 30.894 → 14.434 / 30.470 | 854 | 336 → 336 | 197.05 → 128.32 | 1515.20 → 1453.26 |
| Avocado | 90,499 | 20.270 / 43.049 → 20.270 / 43.049 | 853 | 575 → 575 | 113.92 → 96.46 | 1410.27 → 1379.27 |
| Duck | 122,264 | 7.765 / 17.084 → 7.764 / 17.035 | 649 | 257 → 257 | 104.05 → 106.29 | 1253.51 → 1269.80 |
| Falcon 9 and Dragon 2 | 6,611 candidate | — → 38.883 / 46.425 | — → 713 | — → 713 | OOM → 90.33 | 2 GiB limit hit → 1373.76 |

The same 683 chair placements, ordered poses, part identities, authored
geometry and 2,506 occupied cells were reproduced. Both runs have one
component, 916 connector edges, zero unsupported pieces and two existing
body collision proxy pairs. The 115 instruction steps cover each piece
exactly once. The corrected canonical inventory has 423 red, 233 dark
brown, 25 light bluish gray and 2 reddish brown pieces. The baseline had
381 lime, 102 green and 52 yellow, among other colours. The inventory
and the guide's per-step part counts change wherever a placement's
verified colour changes.

| Material | Matched / visible reference rays | Baseline mean / p95 ΔE00 | Candidate mean / p95 ΔE00 |
| --- | ---: | ---: | ---: |
| Sheen Chair fabric | 82,330 / 163,424 | 56.231 / 66.408 | 8.845 / 10.231 |
| Sheen Chair wood | 18,718 / 67,874 | 52.262 / 70.442 | 12.502 / 31.385 |
| Sheen Chair metal | 267 / 617 | 24.554 / 35.703 | 27.344 / 38.251 |
| Sheen Chair label | 0 / 0 | — | — |
| BoomBox body | 178,544 / 407,483 | 17.427 / 66.468 | 16.956 / 54.688 |
| Barramundi Fish body | 39,286 / 114,743 | 14.610 / 30.894 | 14.434 / 30.470 |
| Avocado body | 90,499 / 221,624 | 20.270 / 43.049 | 20.270 / 43.049 |
| Duck body | 122,264 / 272,739 | 7.765 / 17.084 | 7.764 / 17.035 |

Falcon's candidate-only report lists all 16 material groups in
`comparison/falcon/comparison.json`. The largest matched groups were
the main body material (2,688 / 106,044 rays, 40.366 / 46.425 ΔE00),
first-stage skin (2,188 / 43,389, 40.761 / 45.889) and railing
(1,543 / 1,632, 35.450 / 35.450). The embedded images exceed the shared
decoded pixel budget. The 713 placements use the scene-wide neutral fallback.

The small metal region shares placements with the surrounding fabric
and wood, and the best colour for those larger regions also changes
the colour seen on some metal rays. The Classic grid and palette allow
one verified colour per piece. Wood's upper tail includes rays falling
on neighbouring red placements. BoomBox is a singleton with an implicit
identity factor. Its changed inventory comes from switching from the
incumbent nearest texel lookup to the shared linear-space bilinear
lookup under the default wrap and filter.

Barramundi Fish and Duck use the same singleton lookup change. Their
palette quantities shift slightly and their mean and p95 errors improve.
Avocado's canonical artifact is byte-identical because its changed face
samples did not change any final verified swatch. For every successful
pair, ordered poses, part identities, authored bodies and all fields
other than colours and the derived per-step inventory are identical.
The Classic connector audit and independent body-collision proxy agree
between the baseline and candidate. The proxy counts are pre-existing
contacts flagged by that approximation.

| Fixture | Occupied cells | Components / edges / isolated / unsupported | Body collision proxy pairs | Inventory rows | Guide steps |
| --- | ---: | --- | ---: | --- | ---: |
| Sheen Chair | 2,506 | 1 / 916 / 0 / 0 | 2 | 91 → 40 | 115 |
| BoomBox | 3,434 | 3 / 893 / 1 / 0 | 33 | 43 → 42 | 128 |
| Barramundi Fish | 3,235 | 1 / 1,055 / 0 / 0 | 37 | 46 → 44 | 153 |
| Avocado | 3,441 | 1 / 1,068 / 0 / 0 | 18 | 47 → 47 | 145 |
| Duck | 2,527 | 1 / 802 / 0 / 0 | 24 | 34 → 34 | 112 |
| Falcon 9 and Dragon 2, candidate | 2,410 | 186 / 552 / 120 / 0 | 0 | 13 | 120 |

Canonical V4 SHA-256:

| Fixture | Baseline | Candidate |
| --- | --- | --- |
| Sheen Chair | `15ab3acbfe68d96812d5205b29dd10c1e86d8f1f672e3fac6951a74ba16268f0` | `f7451ad7157be3e5aba84025706dedfcac4c89c86226fab18c2081a815746bf8` |
| BoomBox | `d07b6d615069bdf2f6db145782b2dccc39c47460f5c62c9295d44adc8dce412f` | `9895b3eb3c618aa7f3fdce17794f183950a69a92e556e37c1aa4694ca82fd812` |
| Barramundi Fish | `1e8e9020133be0d0beb345433e099b5ed90d1771c5085edfeac768aa2506831c` | `ea1393fd80e9a0a486f19586c2352bedf071c4b3f2ba74006a61bb6b166aa24d` |
| Avocado | `98f0e87283a39f827341aa073c04f3ef08c74be653b6074bed703ec31dafd224` | same |
| Duck | `bc8b3b3a0718cb41fb64594a5e352ef85c213ccc3dfd9e41685be7e073aa37ac` | `1167f0c84845a3200b20cf3f752b3f60d05f3f7ee7c8aebcc868af800869ef42` |
| Falcon 9 and Dragon 2 | No artifact | `b2b8ccef8142941e1bded810e34138111347be57d72c5a4c55a74dd8ec1f1f68` |

## Performance observations

These are sequential, single-run pairs. Other host activity, including
the local application check, overlapped early measurements. The rows
below therefore describe observed worker costs. Packing dominates total
time. Its unchanged inputs and published poses help distinguish solver
timing variation from the effect of the new appearance code. The large
Barramundi time difference tracks the unchanged solver phase. Duck's
small wall-time and peak increases coincide with more time in packing,
while flattening and colour work decreased.

| Classic fixture | Flattening seconds | Face sampling seconds | Packing seconds | Peak process RSS, MiB |
| --- | --- | --- | --- | --- |
| Sheen Chair | 0.86 → 0.07 | 0.63 → 0.09 | 51.03 → 50.73 | 1186.97 → 1130.27 |
| BoomBox | 1.40 → 0.01 | 0.18 → 0.15 | 134.28 → 131.93 | 1732.02 → 1621.99 |
| Barramundi Fish | 1.15 → 0.01 | 0.11 → 0.16 | 188.88 → 123.06 | 1573.29 → 1511.23 |
| Avocado | 0.81 → <0.01 | 0.10 → 0.11 | 108.41 → 92.46 | 1466.66 → 1437.59 |
| Duck | 0.14 → 0.02 | 0.24 → 0.06 | 98.42 → 101.85 | 1311.48 → 1328.03 |
| Falcon 9 and Dragon 2 | — → 0.23 | — → 0.10 | — → 74.18 | — → 1431.94 |

All six candidate Classic jobs fit the worker limits. The slowest took
136.85 seconds and the largest cgroup peak was 1564.07 MiB, both on
BoomBox. The candidate Falcon worker published its artifact within the
same limits. Baseline Falcon exited 137 with an empty publication
directory. A diagnostic replay that retained the stopped container
confirmed `OOMKilled=true` with both Docker memory settings equal to
2,147,483,648 bytes. No baseline colour, pose or mechanical numbers can
be derived from that run.

## Falcon follow-up

The follow-up used the unchanged `1c9a8eb` production image and the
existing candidate image. Both ran the same worker harness, locked
dependencies, Y-up Balanced settings and the original fixture with SHA-256
`df889dccbaec88942a95e691062a6af7135955876d3d2462e5a1d7b7e7cf55cc`.
The pair ran sequentially with no network, one CPU, 4 GiB, no swap and
a 900-second timeout. This was a diagnostic cap. The application worker
keeps its 2 GiB cap. A second candidate run confirmed the original envelope.

| Run | Exit | Worker seconds | Cgroup peak MiB | Canonical result |
| --- | ---: | ---: | ---: | --- |
| Baseline, original 2 GiB | 137, OOM | — | Limit hit | No publication |
| Baseline, diagnostic 4 GiB | 137, OOM | — | Limit hit | No publication |
| Candidate, diagnostic 4 GiB | 0 | 86.36 | 1399.71 | 713 pieces |
| Candidate, repeat at 2 GiB | 0 | 84.97 | 1394.07 | 713 pieces |

Both successful follow-up replays are byte-identical to the original
2 GiB candidate artifact listed above. Their inventory and instruction
reconciliation therefore agree with the original. The candidate had
1,459.47 MiB peak process RSS at 4 GiB and 1,450.58 MiB in the 2 GiB
repeat. These are resource observations, with no successful baseline
timing for a Falcon comparison.

A separate trace of the baseline mesh load identified the allocation.
`Scene.to_geometry()` calls `Scene.dump()`, which copies each mesh instance
and retains all the copies through concatenation. `TextureVisuals.copy()`
copies the PBR material, and `PBRMaterial.copy()` copies each live Pillow
texture. The 2 GiB kill occurred while copying a 4,096 × 4,096 RGB image
with 1,985.42 MiB already charged. The 4 GiB kill occurred while copying
a 2,048 × 2,048 RGB image with 4,088.48 MiB charged. Completed copies
of those sizes raised the charge by about 64 and 16 MiB, respectively.
Neither trace reached the atlas packer. In this fixture, per-instance
image duplication exhausts the worker before atlas arithmetic or CP-SAT
can run. No further increase was attempted.

The geometry-only diagnostic compared node transforms, ordered face
indices and vertices from the material-bearing and material-skipping
loads. It then used the baseline grid, preliminary rectangle coverage,
projection hull and solver with equivalent geometry and sampled no
appearance. The 100 mesh instances yielded the same 96,317 triangles.
The 510 preliminary rectangles covered exactly the 3,535 unreserved
surface cells. There were no locked wedges on Falcon. The 8,572 solver
cells and 2,449 required projection pixels matched. The geometry-only
solver reproduced all 713 ordered candidate part identities and poses,
2,410 occupied cells, zero body collision proxy pairs, 186 components,
552 connector edges, 120 isolated placements and zero unsupported
placements. The fragmented assembly is a limitation of Classic packing
and is reproducible independently of the appearance correction. This
diagnostic proves geometry and mechanical equivalence under the same
inputs. Canonical baseline publication still failed before packing.

The Falcon source uses seven distinct embedded base-colour images
totalling 18,874,368 pixels, versus the shared 4,194,304-pixel budget.
The largest images each consume the entire budget on their own.
The candidate therefore discards the scene's appearance evidence and
applies the existing neutral swatch to all 713 pieces. This is the
candidate's documented budget behaviour. The baseline's published
colour coverage, per-material error, palette and inventory cannot be
compared. The candidate's 6,611 matched reference rays and per-material
errors are recorded in `comparison/falcon/comparison.json` in the
follow-up evidence.

To reproduce the 4 GiB baseline worker run, use a fresh local output
directory and the same Docker image as the original qualification.
Substitute `v4-colour-candidate` and `falcon-v4-candidate` for the paired
candidate run. For the envelope repeat, use `2g` for both memory flags.

```powershell
$root = (Get-Location).Path
$harness = (Resolve-Path artifacts/v4-source-colour-fidelity).Path
$out = (New-Item -ItemType Directory artifacts/v4-falcon-replay).FullName
$falcon = (Get-Item ~/Downloads/spacex_falcon_9_and_dragon_2.glb).FullName
docker run --name itl-v4-falcon-replay --pull never --network none --cpus 1 `
  --memory 4g --memory-swap 4g --env OPENBLAS_NUM_THREADS=1 --env PYTHONPATH=/app `
  --mount "type=bind,source=$root/artifacts,target=/evidence,readonly" `
  --mount "type=bind,source=$harness,target=/harness,readonly" `
  --mount "type=bind,source=$out,target=/out" `
  --mount "type=bind,source=$falcon,target=/control/spacex_falcon_9_and_dragon_2.glb,readonly" `
  image-to-lego-api:v4-colour-1c9a8eb timeout 900 python /harness/profile-worker.py `
  /harness/worker.py /evidence falcon /out/falcon-v4-baseline surface-grid-v4
docker inspect --format 'exit={{.State.ExitCode}} oomKilled={{.State.OOMKilled}}' itl-v4-falcon-replay
```

Use unique container names and output subdirectories for each replay.
To isolate the failing load, mount the follow-up evidence directory as
`/out` and invoke `timeout 900 python /out/trace-atlas.py` with the
same baseline image, fixture mount, environment and CPU/memory flags.
`geometry-proof.py` uses that same setup at 2 GiB, with the 4 GiB
candidate artifact available under `/out/falcon-v4-candidate/`.

New evidence is under `artifacts/v4-falcon-diagnostic/`, separate from
the original 2 GiB evidence. It includes the bounded worker logs and
Docker exit states, `trace-atlas.py` and the two `load-trace-*.log` files,
`geometry-proof.py`, `falcon-texture-budget.json`, `chair-metal-placements.json`
and the candidate's measured comparison.

### Geometry and shared contracts

For each V3 rectangle, the fit check requires its entire footprint to
be a subset of the remaining cells. The ordered traversal visits every
remaining cell, and the catalogue includes a verified single-cell
plate. Accepted rectangles remove exactly their footprints. Consequently
the union of V3 rectangles equals the unreserved surface set, including
the empty-set case. The old V4 path used the union only; it did not pass
V3 rectangular order or colours to CP-SAT. Wedge selection consumes the
same source surface and supplies the same ordered slopes and reserved
cells to the same projection hull. Classic emits those ordered slopes
before the solver rectangles. The existing buildability check still runs
after colouring.

The colour vote and verified-pair fallback rules are per placement.
The global fallback depends on the available face samples, not on which
placements are in the call. Combining the slope and rectangle colour
passes preserves that rule and their ordering. Supported samples may
change the global swatch as intended. The non-Classic paths keep their
legacy appearance calls and the same grid arithmetic, and V8 keeps its
prior appearance policy. The existing upload, input-size and triangle
limits remain in force.

### Sheen Chair metal

The same 267 matched metal rays land on 22 placements. Of those,
197 metal rays land on 15 pieces that also cover fabric or wood.
On those mixed pieces the summed metal error rises by 859.11 ΔE00,
while the summed fabric and wood error falls by 102,312.22 ΔE00.
The other seven pieces show a net metal error decrease of 114.17 ΔE00.
For example, placement 0 covers 283 wood rays and 17 metal rays. Its
swatch changes from light bluish gray to dark brown, substantially
reducing wood error while increasing metal error. This accounts for
the small region-level regression under the existing one-swatch-per-piece
Classic rule.

## V8 preservation

Each candidate is byte-identical to the fresh `1c9a8eb` result and to
the prior qualified artifact. The Falcon reference comes from
`source-colour-fidelity/paired-final/falcon/1/candidate/`. The older
`linux-final/falcon/` file contains the superseded partial-budget result
documented in the V8 qualification. The other five references are under
`source-colour-fidelity/linux-final/`. The largest canonical model
remains 2,192 pieces under the 2,500 cap.

| Fixture | Pieces | Canonical SHA-256 | Worker seconds | Cgroup peak MiB |
| --- | ---: | --- | --- | --- |
| Sheen Chair | 737 | `483575f62a4f91dcb7bb4c3fd1ecc8596a60525dbb92cca8905b2a115f092524` | 37.84 → 36.12 | 394.17 → 392.95 |
| BoomBox | 2,192 | `250c170e25ca6b95fafbac3078fab8daacf2957e77273bde38fc129c5e9209b4` | 89.61 → 89.08 | 702.13 → 679.75 |
| Barramundi Fish | 928 | `279ed211bac394933574fc23426bed907d42be6105c78d10fe712de0f4c0a85f` | 47.11 → 48.02 | 486.16 → 484.86 |
| Avocado | 1,611 | `531c3f3776d6aff3a5b1ec795a19e0ffc6cebba92646db957ecb35cc7c8cc21b` | 62.40 → 63.06 | 622.25 → 621.18 |
| Duck | 1,432 | `d7a376e49a2d2e8f00510814d954eecbcacae69c0e890e2d75b8d4b3ec93e50e` | 45.75 → 49.12 | 453.81 → 457.96 |
| Falcon 9 and Dragon 2 | 509 | `da01f60718458f84dc7d805481b66c9737cae03d9382ff3d91579b3228b70b24` | 26.24 → 26.35 | 323.86 → 297.37 |

## Authenticated local application

The isolated loopback stack ran the candidate API, dispatcher and worker
against its existing local volumes. A synthetic browser account imported
the original chair and used the default Classic V4 mode at Balanced
complexity. The downloaded canonical JSON matched the packaged worker
artifact. The Three.js placement-body materials matched all 683 canonical
pieces. The first build step showed six pieces with the expected colours,
and all 115 steps used the canonical placement indices and colours.
The 40 inventory rows and 40 downloaded purchase CSV rows matched the
canonical part-and-colour quantities. The browser recorded only loopback
requests. No application migration or remote service was needed.

The captures are `browser/original-viewer.png`, `browser/corrected-viewer.png`,
`browser/corrected-inventory.png` and `browser/corrected-build-guide.png`
under the new evidence directory. `browser/summary.json` records the
viewer and guide colours. The matched unlit source, baseline and
candidate renders are in `comparison/<fixture>/`. The live viewer applies its
normal lighting, and the guide also highlights active parts.

## Regression checks and acceptance

Ruff lint, Ruff formatting, strict mypy and the production backend Docker
build passed. The focused backend run passed 167 tests with 11 skips.
The additional Classic solver and buildability run passed 128 tests.
The early texture regression exposed a fixture assumption. At UVs 0.1
and 0.9, periodic bilinear sampling mixes texels across the seam. The
exact red/blue assertion now uses texel centres. The multipart case
separately checks an authored offset crossing the repeat boundary and
checks the exact RGB after linear-space multiplication.

The follow-up repeated Ruff lint and formatting and strict mypy and
verified that the candidate image contains the same two conversion
files as the working tree. The targeted regression run passed 46 tests
with one skip. It covered wedge reservations and the empty rectangular
solve, canonical V4 publication, authored texture and vertex colour,
fallback, V8 appearance and local GLB admission. The six V8 artifacts
were compared again with both sets of reference bytes.

A packaged replay of the same synthetic textured GLB produced identical
canonical bytes for V3, V5 and V6. The V7 raw hashes differed. Comparing
both V7 payloads isolated the difference to the existing
`metadata.connectivityAware.solverRuntimeSeconds` field. Placements,
colours, instructions and all other metadata matched. The hashes and V7
payloads are saved in the follow-up evidence directory.

**Original verdict (superseded).** Full acceptance required a human exception. The chair
correction, authenticated flow, five published Classic pairs, six
byte-identical V8 controls and all candidate resource checks passed.
The geometry-only Falcon diagnostic also reproduced the candidate's
poses and mechanical results. The unchanged Falcon worker ran out of
memory at both 2 and 4 GiB before it could publish. A canonical
baseline-to-candidate colour and inventory comparison remains unavailable.

The original recommendation was to integrate only if human review accepted
Falcon's missing baseline publication as an exception to the original
paired-artifact criterion and accepts neutral fallback for this
over-budget input. Keep the existing bounds and record Falcon as a
candidate-only appearance qualification with independently checked
geometry. If textured Falcon output is required, scope a separate
appearance-budget design and qualify its memory use and palette quality.

Classic still chooses one verified colour per piece from centroid votes.
Thin, occluded and shared-material regions can lose detail. Colour
matching uses the opaque base-colour channel at the original image
level. Lighting, sheen, alpha modes other than opaque, unsupported
texture formats and decoded images over the aggregate budget are
outside that sampling contract. The connector and body-proxy results
describe nominal geometry. Physical assembly was not tested.
