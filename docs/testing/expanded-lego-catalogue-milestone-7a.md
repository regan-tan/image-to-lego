# Milestone 7A: partial rendering slice

This milestone is **not complete**. This document records the implemented slice,
not a capability matrix or a qualification of the remaining downstream paths.

The browser previously registered the 3001 and 4286 visual assets explicitly.
It now also registers the checked-in 54200, 3039 and 3298 assets. Those three
assets were checked against the canonical body origin in milestone 3A. Their
vertices use canonical clockwise quarter turns: `(x,y)`, `(y,L-x)`,
`(L-x,W-y)` and `(W-y,x)`. The browser maps canonical x, z and y to Three.js
x, y and z respectively; one plate is 0.4 stud pitches. The existing historical
3001 and 4286 rendering transform remains unchanged. An asset whose identity
conflicts with a supplied part ID is rejected by the authored-geometry path.
The existing procedural fallback still applies when an asset cannot be used;
it must not be interpreted as verified specialised geometry.

The existing viewer and geometry thumbnails share `LegoPartMesh`. No mechanical
qualification, production fitter eligibility, sourcing eligibility, export or
instruction semantics were changed. Assets are statically imported and the
current implementation constructs transformed arrays per placement; it is not
yet the requested catalogue-driven registry or reusable geometry solution.

The focused frontend geometry and thumbnail tests passed: 2 files, 24 tests.
They cover the four rotations of one asymmetric 54200 asset vertex and asset
identity selection for 3039 and 3298. This is not a full geometry or visual
readback test. `npm run lint` and `npm run build` passed. The production build
reported a 1,772.11 kB main JS chunk (479.04 kB gzip) and a 72.85 kB viewer
chunk (21.72 kB gzip); no comparable baseline was captured. Vite reported its
existing large-chunk and runtime-config script warnings.

From the repository root in Windows CMD:

```cmd
cd frontend
npm run lint
npm run test -- --run src/legoRenderGeometry.test.ts src/components/LegoPartThumbnail.test.tsx
npm run build
```

Remaining work includes a catalogue-derived bounded asset registry, asset-origin
verification for all other identities, resource reuse, explicit specialised
fallbacks, full asymmetric rotation and visual tests, inventory and instruction
reconciliation, LDraw and GLB readback, all-identity capability matrix,
demonstration artifacts, Duck inspection, backend checks, and a complete report.
No screenshot or export evidence was generated. This slice is not milestone
closure and does not establish physical buildability.

## M7A.1 follow-up: registry and reuse

The Vite build constructs a sorted virtual registry from the generated central
catalogue and the reviewed-origin list in `frontend/vite.config.ts`. It imports
only six reviewed assets, checking canonical ID, asset ID and exact LDraw
source variant. The list is a visual-origin review gate, not a second catalogue
or a mechanical-admission list. Missing or mismatched reviewed files cause a
build error; malformed vertex/index arrays at runtime use the fallback. Future
assets require origin review and an entry in that small gate. The build currently
does not watch those external catalogue and asset files for hot reload.

The current renderer caches at most four `BufferGeometry` objects per admitted
identity (24 total at the current gate size). Position and colour are instance
properties; they do not change the shared arrays. Each geometry is built on
first use and retained for the module lifetime. R3F receives it as a primitive,
so unmounting an instance does not dispose it; per-instance materials and
outlines remain owned by the component. Normals are calculated once. The
importer's source winding is not uniformly qualified, so the material displays
both sides; this is not evidence that every source face has outward winding.
The cached historical transforms remain as before. No cache performance or
50-part benchmark has been run.

The shared mesh is used by the viewer and geometry thumbnails. Specialised
parts in the parts-list illustration mode now use the geometry thumbnail;
when a specialised asset is unavailable, the viewer displays an amber wireframe
box without studs. A legacy rectangular part without an authored asset keeps its
procedural box and studs. The fallback is an approximation, not an authored
shape. Historical 3001 and 4286 remain on their historical browser transform;
the four milestone-3A parts use the reviewed canonical transform. No new
representation marker was added to historical artifacts.

### Catalogue rendering review

All 24 checked-in assets exist. `Explicit` below refers to the central
`geometryAsset` field. `Legacy` means the earlier browser transform is retained;
`canonical` means the milestone-3A source frame agrees with mesh rebasing.
`Fallback` means this implementation does not claim correct authored rendering.
Unreviewed origin means the available asset is not sufficient evidence by itself.
This table conveys visual handling only, not mechanical or fitter eligibility.

| ID | Asset | Explicit | Origin/path | Current browser handling |
| --- | --- | --- | --- | --- |
| 11477 | 11477 | yes | source frame recorded; rebased origin not admitted | specialised fallback |
| 15068 | 15068 | yes | historical/source frame differs; not admitted | specialised fallback |
| 3001 | 3001 | yes | calibrated; legacy transform | authored legacy |
| 3002 | 3002 | no | calibrated source frame; not admitted | rectangular fallback |
| 3003 | 3003 | no | calibrated source frame; not admitted | rectangular fallback |
| 3004 | 3004 | no | source frame recorded; not admitted | rectangular fallback |
| 3005 | 3005 | no | source frame recorded; not admitted | rectangular fallback |
| 3010 | 3010 | no | calibrated source frame; not admitted | rectangular fallback |
| 3020 | 3020 | no | calibrated source frame; not admitted | rectangular fallback |
| 3021 | 3021 | no | calibrated source frame; not admitted | rectangular fallback |
| 3022 | 3022 | no | calibrated source frame; not admitted | rectangular fallback |
| 3023 | 3023 | no | calibrated source variant 3023b; not admitted | rectangular fallback |
| 3024 | 3024 | no | source frame recorded; not admitted | rectangular fallback |
| 3039 | 3039 | yes | canonical, milestone 3A | authored canonical |
| 3040b | 3040b | yes | source frame recorded; not admitted | specialised fallback |
| 3298 | 3298 | yes | canonical, milestone 3A | authored canonical |
| 3622 | 3622 | no | source frame recorded; not admitted | rectangular fallback |
| 3623 | 3623 | no | source frame recorded; not admitted | rectangular fallback |
| 3710 | 3710 | no | source frame recorded; not admitted | rectangular fallback |
| 41769 | 41769 | yes | source variant 41769a; rebase not admitted | specialised fallback |
| 41770 | 41770 | yes | source variant 41770a; rebase not admitted | specialised fallback |
| 4286 | 4286 | yes | calibrated; legacy transform | authored legacy |
| 50950 | 50950 | yes | canonical, milestone 3A | authored canonical |
| 54200 | 54200 | yes | canonical, milestone 3A | authored canonical |

The visual-only fixture `artifacts/catalog-expansion/milestone-7a/visual-fixture.json`
contains four rotations each of 3001, 54200, 3039 and 3298, at nonzero positions.
It is ignored and is not an assembly-feasibility claim. No screenshot was taken:
the application currently has no local JSON-fixture import interface. The
focused test command below exercises the fixture's relevant transformations;
visual inspection still requires wiring the JSON into a local viewer instance.

Immediate pre-M7A.1 build: main 1,772.11 kB (479.04 gzip), viewer 72.85 kB
(21.72 gzip), total JS 1,844.96 kB (500.76 gzip). Follow-up build: main
1,792.58 kB (482.00 gzip), viewer 72.85 kB (21.72 gzip), total JS 1,865.43 kB
(503.72 gzip). The main increase is 20.47 kB (2.96 gzip). Rendering modules
are still loaded in the main entry because existing workspace imports are eager;
this remains an optimization opportunity. Both builds report the runtime-config
script and large-chunk warnings. Six assets are imported, not all 24.

Focused results: frontend lint passed; 3 Vitest files and 33 tests passed;
production build passed. The tests verify translated bounds and quarter turns
for the three target slopes, cache identity across colours and positions,
separate orientations, and existing historical expectations. They do not yet
independently establish all surface normals, disposal/remount in a WebGL context,
or a full visual round trip. `git diff HEAD` reports no changes to the 24
tracked asset JSON files, 126 tracked source DAT files, or catalogue files;
the fitter and historical eligibility definitions were not changed. This is a
tracked-byte comparison, not an independently rerun historical parity suite.

Changed files in this follow-up: `frontend/vite.config.ts`,
`frontend/src/types/reviewedGeometry.d.ts`, `frontend/src/legoRenderGeometry.ts`,
`frontend/src/legoRenderGeometry.test.ts`, `frontend/src/components/LegoPartMesh.tsx`,
`frontend/src/components/LegoPartThumbnail.tsx`, and this report.
Reproduce the checks from Windows CMD with the commands in the earlier section,
adding `src/components/PartThumbnailLists.test.tsx` to the Vitest command.
Further work remains for complete all-identity visual admission, explicit
fallback labelling in the 3D scene, independent winding and visual inspection,
missing-file build fallback, and the rest of M7A.1's requested demonstration and
resource-lifecycle tests. M7A and M7A.1 are not claimed complete.

## M7A.1B follow-up: winding and local preview

The six admitted identities and the preceding 24-row table remain unchanged.
3040b and 11477 still display amber wireframes. Their source frames are
respectively `(1.5, .5, 3)` and `(1, .5, 0)` with source Z along local X.
The 6A.1 review records 3040b's roof and receiver positions; 6AC separately
reviews the authored 11477 body. These facts do not establish a safe distinction
between the existing historical V8.4 artifact and a future canonical rendering
representation. The same identity occurs in historical artifacts, and the
existing test requires its historical fallback. No current representation
version is available to select a different path without altering those artifacts.
Admission therefore remains blocked on an explicit representation contract and
mesh-to-source anchor verification, not on a mechanical eligibility change.

The Three.js axis mapping `(x,y,z) -> (x,z,y)` has determinant -1. Each
canonical upright quarter turn has determinant +1. A test uses an actual
asymmetric 54200 triangle whose canonical cross product is +X; the transformed
triangle normals are -X, +Z, +X and -Z at 0, 90, 180 and 270 degrees. The
calculated vertex normal agrees with each geometric triangle normal. This
verifies the transformation of that triangle, not the original winding of every
LDraw face. Double-sided rendering remains in use for unqualified source faces.

Malformed geometry arrays now fail validation safely, including missing arrays,
non-finite coordinates, bad indices and mismatched IDs. The registry continues
to fail its build for a missing required reviewed file or an ID/source mismatch;
those destructive fault cases were not separately exercised. Runtime unknown
specialised geometry uses the amber wireframe, and the viewer now explains it
in a visible warning. Legacy rectangular fallback stays unchanged.

The cache identity test confirms that position and colour changes reuse the
same geometry, and different orientations have distinct objects. Shared
geometry remains a module-owned R3F primitive and per-instance materials and
outlines are component-owned. Actual WebGL unmount/remount and disposal calls
were not tested; the available environment did not provide a browser host.
The cache bound remains six identities times four orientations.

The development-only fixture is now implemented at
`frontend/dev/visual-fixture.html` and uses `LegoModelViewer` itself. It shows
four turns of 3001, 4286, 54200, 3039, 3298, 50950, 3040b and 11477 plus an
unknown specialised part. The latter three currently show wireframes. Its
positions are nonzero and it is a visual fixture, not a validated assembly.
An equivalent ignored JSON snapshot is at
`artifacts/catalog-expansion/milestone-7a/visual-fixture.json`. It is not a
production import feature and is not included as a production HTML entry.

From the repository root in Windows CMD:

```cmd
cd frontend
npm run dev -- --host 127.0.0.1
```

Open `http://127.0.0.1:5173/dev/visual-fixture.html`, then orbit and zoom to
inspect each labelled row and the fallback warning. Vite successfully
transformed the HTML and TSX in middleware mode. HTTP/WebGL inspection was not
possible here: loopback connections returned EACCES and the browser access host
was unavailable. No screenshot is claimed. The exact visual appearance,
including orientation and the legend, still requires manual browser inspection.

After these changes, frontend lint and the production build passed; the three
focused Vitest files passed 38 tests. Main JS is 1,792.97 kB (482.16 gzip),
the viewer chunk is 72.85 kB (21.72 gzip), and total JS is 1,865.82 kB
(503.88 gzip). The runtime-config and large-chunk build warnings remain.
All 24 tracked geometry assets, 126 DAT files and catalogue files still match
HEAD. No backend implementation was changed or backend benchmarks run.

The complete uncommitted change includes the files listed in the preceding
section plus `frontend/src/components/LegoModelViewer.tsx`,
`frontend/src/styles.css`, `frontend/tsconfig.app.json`,
`frontend/dev/visual-fixture.html`, and `frontend/dev/visual-fixture.tsx`.
M7A.1 is not claimed closed: browser inspection, actual disposal/remount tests,
required-file fault tests and the 3040b/11477 representation decision remain.

## M7A.1C: focused rendering closure

M7A.1 is closed within the six-identity rendering scope described here; M7A as a whole remains open. This section supersedes earlier statements that browser inspection and the required-file fault tests remain outstanding. The next sub-milestone is M7A.2, inventory, sourcing and build instruction compatibility.

The user ran the development fixture in the actual application viewer and reviewed four screenshots from different camera angles. They observed 3001's rectangular body and eight studs; the slopes and upper studs of 4286, 3039 and 3298; the small 54200 slope without fabricated upper studs; and 50950's recognisable curve and stepped underside. Quarter-turn orientations, amber wireframes for 3040b, 11477 and an unknown specialised identity, the fallback warning, orbit and zoom were visible. No obvious major geometry defect was observed. This was user-performed visual inspection, not numerical vertex readback, complete underside inspection, console audit or WebGL lifecycle testing. Screenshots are not claimed as repository artifacts.

The registry fault tests inject isolated reads: a missing 54200 file, a conflicting asset identity and an incorrect LDraw source each fail fast with the affected identity and problem in the diagnostic. Runtime validation tests reject mismatched IDs, missing arrays, non-finite vertices and out-of-range indices. Malformed runtime geometry continues to use the explicit fallback; the actual pinned files were not altered for these tests.

Focused tests verify reuse across position and colour, distinct orientation objects and quarter-turn transforms. A component element check confirms that multiple instances reference the same geometry, opt out of R3F primitive disposal, retain separate material elements, and leave the cached vertex array unchanged when elements are created again; a disposal spy observes no disposal during those calls. This is not a mounted R3F unmount/remount test and does not prove GPU memory behavior or immutability against arbitrary mutation. The code bounds the cache to six admitted identities and four schema-supported orientations (24 geometries); no eviction or GPU resource measurement was performed. Real WebGL lifecycle verification, including unmount/remount and per-instance resource disposal, is deferred to final M7A integration verification.

Authored rendering remains limited to 3001, 4286, 54200, 3039, 3298 and 50950. Rectangular procedural and specialised amber wireframe fallbacks remain in place. Authored 3040b and 11477 rendering is deferred because historical and canonical placements cannot yet be safely distinguished by the artifact representation contract. This is a downstream compatibility limitation, not a mechanical eligibility determination. No physical buildability is established.

Final checks: `npm run lint` passed; the four focused Vitest files passed **42 tests**; `npm run build` passed (824 modules, main JS 1,792.97 kB and viewer JS 72.85 kB). Vite reported the runtime-config script and large-chunk warnings. The build emitted only `index.html` as its HTML entry; no visual-fixture file was emitted. Git comparison with HEAD shows the 24 tracked geometry JSON assets, 126 tracked DAT files, catalogue files and backend fitter code unchanged. Historical rendering transforms and fallback expectations are covered by focused tests, but full historical parity and full backend/frontend regression are deferred to final M7A closure.

The complete uncommitted M7A rendering change consists of:

- `frontend/src/components/LegoModelViewer.tsx`, `LegoPartMesh.tsx`, and `LegoPartThumbnail.tsx`
- `frontend/src/legoRenderGeometry.ts` and `frontend/src/legoRenderGeometry.test.ts`
- `frontend/src/reviewedGeometryRegistry.test.ts` and `frontend/src/types/reviewedGeometry.d.ts`
- `frontend/src/styles.css`, `frontend/tsconfig.app.json`, and `frontend/vite.config.ts`
- `frontend/dev/visual-fixture.html` and `frontend/dev/visual-fixture.tsx`
- `docs/testing/expanded-lego-catalogue-milestone-7a.md`

Reproduce from `frontend/`:

```sh
npm run lint
npm run test -- --run src/reviewedGeometryRegistry.test.ts src/legoRenderGeometry.test.ts src/components/LegoPartThumbnail.test.tsx src/components/PartThumbnailLists.test.tsx
npm run build
npm run dev -- --host 127.0.0.1
```

For the optional visual inspection, open `http://127.0.0.1:5173/dev/visual-fixture.html`. No cloud services or paid providers are involved.

## M7A.2: partial downstream compatibility work

**M7A.2 remains open.** The existing artifact metadata does not explicitly distinguish historical from current canonical placement semantics. The V8 offline exporter uses algorithm versions, while the frontend schema strips unrecognized metadata; no new representation contract or serializer has been introduced in this partial work. In particular, 3040b and 11477 remain wireframe fallbacks. Their identity alone cannot select a safe transform. The source-frame/mesh-rebase evidence and a backward-compatible discriminator still need a coherent end-to-end implementation.

Inventory aggregation now marks conflicting dimensions, shape, geometry asset or part name for repeated part-and-colour groups and refuses to present such a model as a valid inventory. Missing optional legacy metadata alone is not a conflict. The focused test confirms the full quantity remains visible in the aggregated group and its verification flag is false. This is a consistency check, not catalogue validation of every placement.

A six-placement artifact-compatibility test passes the frontend parser, inventory and layer-based instruction consumer: 3001, 3020, 54200, 3039 (twice) and 3298, in black and red and four orientations. It reconciles six placements and their orientation indices, with two 3039 pieces. It is not a mechanically qualified assembly. It confirms the present sourcing gate excludes all six for the synthetic offline algorithm version; it does not add canonical sourcing support. Catalogue controls check 3040b/3040, 3023/3023b and both wedge source variants. No independent manufacture or market availability assertion is made.

The saved Duck B1 result was read directly: its ordered final list contains 1,979 poses, including two black 3039 poses at (0, 27, 22), 180 degrees and (16, 11, 20), 90 degrees. The saved final audit says passed and the transaction list has two entries. This is a readback of the saved result, not a reconciliation through frontend inventory or instructions; no reconstruction was rerun. No machine-readable M7A.2 evidence was generated. Full Duck reconciliation, a reusable offline adapter, verified sourcing CSV and a 24-identity capability table remain outstanding. No assembly feasibility claim follows from layer steps.

Changes made during this partial M7A.2 work: `frontend/src/legoPartsList.ts`, `frontend/src/legoPartsList.test.ts`, `frontend/src/legoDownstreamCompatibility.test.ts`, and this report. Earlier uncommitted M7A.1 files remain in the working tree. Frontend lint passed, the five focused test files passed 85 tests, and the production build passed with the existing runtime-config and large-chunk warnings. Backend checks were not run because backend code was not changed. Full regression and historical parity remain deferred.

Windows CMD reproduction from `frontend`:

```cmd
npm run lint
npm run test -- --run src/legoDownstreamCompatibility.test.ts src/legoPartsList.test.ts src/legoBuildInstructions.test.ts src/legoRenderGeometry.test.ts src/components/LegoPartThumbnail.test.tsx
npm run build
```

## M7A.2A: offline artifact adapter and Duck reconciliation

The new `app.conversion.experimental_artifact.adapt_experimental_poses` accepts the experimental pose-record format, validates upright integer anchors and quarter turns, and resolves part dimensions, labels, shape, geometry, LDraw ID and BrickLink part ID from the central catalogue. It resolves colours, BrickLink colour IDs and manufacture-evidence flags from the existing V8.3 reviewed palette. Unknown parts, colours and malformed or unsupported poses are rejected. A verified colour flag does not confer sourcing eligibility. The function assumes its caller has established that the supplied records are accepted; it does not perform a mechanical audit.

The existing model schema now preserves optional `metadata.placementRepresentation: "canonical-upright-v1"`; unknown values are rejected, and absence preserves historical parsing and behavior. The marker describes upright integer anchors in the documented canonical stud/plate frame and clockwise quarter turns. It is not inferred from identity or algorithm version. The experimental adapter uses `offline-experimental-pose-adapter-v1`, never a production algorithm version. Occupancy and candidate metrics are unavailable here and explicitly represented as zero with `occupancyMode: "not-evaluated"`. The renderer has not yet been changed to select historical versus canonical geometry based on this marker; 3040b and 11477 authored rendering remains deferred, and the six existing rendering paths retain their previous behavior. Historical artifact bytes and production routing are unchanged.

The offline runner checks the saved Duck/B1 identity, final audit, both independent transaction audits and 1,979 final placements before adapting the saved ordered pose list. It records the SHA-256 of the input file (`8c9e46b750d6c2be48403c5ca39ac8b1989bd186402563618ccc49d5209a02c1`) and the source's saved baseline hashes; these are recorded provenance, not an independent re-execution of the original source or mechanical audits. The actual artifact was then parsed by `legoModelSchema`, grouped by `createLegoPartsList`, and passed to `deriveLegoBuildSteps`. Source, adapted, parsed, inventory and instruction totals each equal **1,979**. Each source part/colour group matched inventory exactly; identity, colour, anchor and rotation mismatch counts were all zero, as were missing and duplicate instruction indices. The two 3039 pieces are black at (0,27,22)/180 and (16,11,20)/90. All 81 layer steps reconciled their own placement and inventory quantities. Layer fallback does not evaluate physical build order, insertion, clutch or stability. The existing sourcing gate excluded all 1,979 pieces as `unsupported_algorithm_version`.

Ignored machine-readable evidence is in `artifacts/catalog-expansion/milestone-7a/duck-downstream-01/` and the final run using the latest adapter and checks is in `duck-downstream-06/`: `canonical-artifact.json`, `provenance.json`, `inventory.json`, `instructions.json`, and `reconciliation.json`. Intermediate fresh runs 02-05 are also ignored. No private data was published. The runner refuses an existing output directory and the consumer test refuses overwriting evidence files. Use a new directory name for each reproduction.

M7A.2A files changed: `backend/app/conversion/experimental_artifact.py`, `backend/scripts/export_duck_downstream.py`, `backend/tests/test_experimental_artifact.py`, `frontend/src/schemas/legoModels.ts`, `frontend/src/legoDownstreamCompatibility.test.ts`, `frontend/src/duckDownstream.test.ts`, and this report. Existing uncommitted M7A.1/M7A.2 changes were preserved.

Backend Ruff check and format check passed; strict mypy passed for 169 source files; the adapter, catalogue and coordinate test selection passed **42 tests**. Frontend lint and production build passed; five focused compatibility/rendering files passed **85 tests**, and the opt-in Duck reconciliation test passed **1 test**. Vite retained its runtime-config and large-chunk warnings. Full regression, historical parity and actual WebGL lifecycle testing remain deferred. No tracked geometry assets, source DAT files, catalogue or fitter code, or historical result artifacts were modified.

Windows CMD reproduction from the repository root (choose a new output directory if `duck-downstream-07` exists):

```cmd
cd backend
.venv\Scripts\python.exe -m scripts.export_duck_downstream ..\artifacts\catalog-expansion\milestone-6a3b\duck-b1-01\result.json ..\artifacts\catalog-expansion\milestone-7a\duck-downstream-07
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
.venv\Scripts\pytest.exe -q tests\test_experimental_artifact.py tests\test_part_catalogue.py tests\test_part_coordinates.py
cd ..\frontend
set DUCK_DOWNSTREAM_SOURCE=../artifacts/catalog-expansion/milestone-6a3b/duck-b1-01/result.json
set DUCK_DOWNSTREAM_OUTPUT=../artifacts/catalog-expansion/milestone-7a/duck-downstream-07
npm run test -- --run src/duckDownstream.test.ts
npm run test -- --run src/legoDownstreamCompatibility.test.ts src/legoPartsList.test.ts src/legoBuildInstructions.test.ts src/legoRenderGeometry.test.ts src/components/LegoPartThumbnail.test.tsx
npm run lint
npm run build
```


## M7A.2B: offline sourcing and representation-aware rendering

This section supersedes the earlier rendering deferral for canonical 3040b and 11477. M7A.2 is complete within the offline reviewed scope below; full regression, historical parity, actual WebGL lifecycle testing and manual inspection of the new preview remain for final integration.

`offline_sourcing` evaluates the existing frontend inventory against the central generated catalogue and V8.3 palette, including the reviewed supplemental element-photo pairs. It checks canonical identity, dimensions, name, shape, geometry ID, canonical colour, recorded external IDs and the actual reviewed part/colour pair. It excludes conflicting metadata, unknown identities or colours, incorrect/missing external IDs and unverified pairs, and records the reason and quantity. A supplied `partColorVerified` flag or representation marker is not positive evidence; an explicitly false flag on an otherwise reviewed pair is treated as a conflict. The check operates on a supplied inventory and cannot authenticate its provenance or prove physical assembly. The existing production algorithm-version gate and its CSV are unchanged. The separate offline CSV uses the existing column contract; catalogue evidence establishes a recorded manufactured combination, not present stock, price or availability.

The actual 06 Duck inventory produced `duck-sourcing-02/sourcing.json` and `sourcing.csv` in a fresh ignored directory. The independently read CSV has 65 part/colour rows totalling **1,979**, of which **1,979 are eligible and zero excluded** under this evidence check. Canonical 3039/black has quantity 2, LDraw colour `ldraw:0`, BrickLink part `3039` and BrickLink colour `11`. The JSON records exact per-row quantities and external mappings, exclusion quantities and the input inventory SHA-256. This does not add the experimental version to the production allowlist.

The renderer now carries the explicit model representation into viewer and thumbnail geometry selection. Existing unmarked artifacts retain historical transforms. For canonical placements, 3001 and 4286 use canonical quarter turns; the four previously canonical assets retain their established turns. The cache key includes the transform contract and remains bounded at 40 geometries (eight identities, including two with both historical and canonical contracts, times four orientations). Rectangular procedural fallback retains its footprint bounds. The 3040b and 11477 meshes are admitted only for explicitly canonical artifacts; historical artifacts still use their specialised fallback. No mechanical eligibility changed; 11477 remains retained-only in its existing experiment.

Source verification recursively resolved the pinned LDraw triangle hierarchies for all eight identities. For each, the checked-in JSON reproduced byte-for-byte and the source-coordinate minima plus the reviewed `part_coordinates.py` source anchor equal the canonical origin (within 1e-6); source axes are the recorded long-axis mapping. In particular, 3040b uses source Z along canonical X and anchor (1.5, 0.5, 3); 11477 uses source Z along canonical X and anchor (1, 0.5, 0). The source audit is distinct from inferring an anchor from mesh minima. Focused rendering tests exercise their asymmetric first vertices and horizontal bounds at all four turns and a nonzero placement, plus historical fallback. These checks and the prior manual fixture inspection are not an actual WebGL lifecycle or fresh visual inspection of the new canonical variants.

The development-only preview uses the application viewer, parts list and optional layer guide. It accepts a local canonical artifact and an offline sourcing report through file inputs; it does not embed private model data or send selected files to a service. It checks the report's quantities against the selected inventory, but does not authenticate a selected report. The browser can download a CSV from that report. The page labels the layer sequence as physically unverified and does not show zero occupancy or candidate counts as measurements. Vite started locally, but loopback access was unavailable in this environment; no browser visual inspection or screenshots are claimed. Production build emitted only `index.html`, not the development preview.

The following compact capability matrix distinguishes direct evidence from generic handling. `Duck` means the actual 1,979-placement inventory, offline sourcing and layer consumer exercised that identity; `Fixture` means the focused synthetic parser/inventory/instruction fixture exercised it; `Source` means source/transform tests exercised it. `Generic` means the shared identity-preserving code can represent the catalogue entry but that identity was not independently exercised here. Offline sourcing always remains conditional on the exact reviewed colour and matching metadata; the production gate is separate.

| Canonical identities | Inventory / instructions | Offline sourcing | Authored rendering |
| --- | --- | --- | --- |
| 3001 | Duck + Fixture | Duck + black control | Source; legacy and canonical |
| 3002, 3003, 3004, 3005, 3010 | Duck | Duck | rectangular fallback |
| 3020 | Duck + Fixture | Duck | rectangular fallback |
| 3021, 3022, 3023, 3024, 3622, 3623, 3710 | Duck | Duck | rectangular fallback |
| 3039 | Duck + Fixture | Duck + black control | Source, canonical |
| 3298, 54200 | Fixture | reviewed black and unverified controls | Source, canonical |
| 3040b | generic | reviewed black / BrickLink 3040 control | Source, canonical only; legacy fallback |
| 11477 | generic | generic evidence lookup | Source, canonical only; legacy fallback |
| 4286 | generic | generic evidence lookup | Source; legacy and canonical |
| 50950 | generic | generic evidence lookup | Source, canonical |
| 15068, 41769, 41770 | generic | generic evidence lookup | specialised fallback |

M7A.2B changes: `backend/app/conversion/offline_sourcing.py`, `backend/scripts/export_offline_sourcing.py`, `backend/tests/test_offline_sourcing.py`, `backend/tests/test_render_source_frames.py`; `frontend/src/legoRenderGeometry.ts`, `legoRenderGeometry.test.ts`, `legoPartsList.ts`, `legoBuildInstructions.ts`, `components/LegoModelViewer.tsx`, `components/LegoPartMesh.tsx`, `components/LegoPartThumbnail.tsx`, `components/LegoPartThumbnail.test.tsx`, `types/reviewedGeometry.d.ts`, `vite.config.ts`; `frontend/dev/duck-preview.html`, `frontend/dev/duck-preview.tsx`; and this report. Earlier M7A changes remain uncommitted.

Backend Ruff, format check and strict mypy passed; the focused adapter, source-frame, catalogue, coordinate and sourcing selection passed **60 tests**. Frontend lint and build passed, and seven focused files passed **103 tests**. The build retains the runtime-config and large-chunk warnings. All 24 pinned geometry JSON files, all 126 DAT files, catalogue and fitter files remain unchanged relative to HEAD; this is a tracked diff check, not a rerun of the full historical parity suite. Saved historical results were not edited. No reconstruction, cloud service or paid API was invoked.

Windows CMD reproduction from the repository root, using a fresh output directory:

```cmd
cd backend
.venv\Scripts\python.exe -m scripts.export_offline_sourcing ..\artifacts\catalog-expansion\milestone-7a\duck-downstream-06\inventory.json ..\artifacts\catalog-expansion\milestone-7a\duck-sourcing-03
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
.venv\Scripts\pytest.exe -q tests\test_offline_sourcing.py tests\test_experimental_artifact.py tests\test_part_catalogue.py tests\test_part_coordinates.py tests\test_render_source_frames.py
cd ..\frontend
npm run lint
npm run test -- --run src/legoRenderGeometry.test.ts src/legoPartsList.test.ts src/legoBuildInstructions.test.ts src/components/LegoPartThumbnail.test.tsx src/components/PartThumbnailLists.test.tsx src/legoDownstreamCompatibility.test.ts src/reviewedGeometryRegistry.test.ts
npm run build
npm run dev -- --host 127.0.0.1
```

Open `http://127.0.0.1:5173/dev/duck-preview.html`. Select `artifacts\catalog-expansion\milestone-7a\duck-downstream-06\canonical-artifact.json`, then `artifacts\catalog-expansion\milestone-7a\duck-sourcing-02\sourcing.json` (or the freshly generated report). The model, report and CSV remain local. If port 5173 is in use, use the port Vite prints instead.

## M7A.3: user-reported preview and CSV evidence; exports not completed

The user reports inspecting the Duck preview from front, side, rear and elevated
angles. The screenshots showed a recognisable head, beak, body and tail, visible
studs, and no obvious amber wireframes or detached geometry at the displayed
scale. The preview showed 1,979 placements, 81 layer steps, 1,979
sourcing-eligible pieces and zero exclusions; step 3 showed 19 pieces, matching
the five displayed quantities. The user supplied two downloaded CSV files for
independent comparison. That comparison found 1,979 pieces and 65 part/colour
combinations in each, 15 canonical part identities, no quantity or name
mismatches, and two black 3039 slopes with `ldraw:0`, BrickLink part 3039 and
colour 11. All rows recorded verified status under
`offline-v83-lego-element-photos-20261124`. The screenshots and uploaded CSV
copies are user-supplied evidence, not repository artifacts. These observations
do not establish physical feasibility, commercial availability, exact
vertex-level browser equivalence, GPU disposal, or reconstruction improvement.

The saved B1 result SHA-256 is
`8c9e46b750d6c2be48403c5ca39ac8b1989bd186402563618ccc49d5209a02c1`,
matching the downstream provenance's `inputSha256`. The saved canonical artifact
SHA-256 is `6ff1be46b3b4a8f36849b69623618cb9e15d58f82ce762cb2d7257dec0349084`.
The focused artifact, coordinate and source-frame tests passed (42 tests).

Canonical LDraw and GLB export, independent readback, the export capability
matrix and the requested Duck files remain **unfinished**. The historical
LDraw adapter explicitly uses a different source-axis convention for Z-long
parts, and must not be substituted for the canonical mapping. The canonical
source mapping's axis exchange requires explicit handedness and winding review.
No export compatibility or Studio import is claimed here. The 24 geometry JSON
assets and 126 DAT files are present; the tracked geometry, source, catalogue,
core fitter and referenced historical palette/part files have no working-tree
diff. This is not a complete historical parity or artifact-hash audit.

## M7A.3A: canonical LDraw export

The explicit `canonical-upright-v1` artifact path in `v8_outputs.py` writes
ordered LDraw type-1 part references. It rejects missing or unknown
representation markers, unknown or conflicting identity/colour/dimension
metadata, missing source frames, invalid anchors/quarter turns, and the four
not-yet-reviewed specialised identities listed below. Historical `model_export`
and `_ldraw_transform` retain their existing behavior. The path does not grant
mechanical or fitter eligibility. The runner refuses an existing output
directory. It uses the saved B1 result only to check provenance; no
reconstruction is run. A fresh adaptation of its ordered poses equals the
saved canonical artifact in full.

### Coordinate contract and handedness

All matrices below operate in LDU (20 per stud, 8 per plate, 0.4 mm per LDU).
For source `(sx,sy,sz)`, the source-to-canonical linear map `A` is
`(sx,sz,-sy)` for X-long sources and `(sz,sx,-sy)` for Z-long sources. The
reviewed source origin `a` is separately converted from stud/plate units to LDU.
For quarter-turn linear map `R`, footprint shift `d` is `(0,0,0)`,
`(0,20L,0)`, `(20L,20W,0)` or `(20W,0,0)` for 0/90/180/270 degrees.
Anchor `t` is `(20x,20y,8z)`. The single world basis is `B(x,y,z)=(x,-z,y)`;
there is no global offset. Thus the record has `M=BRA` and
`v=B(Ra+d+t)`. Matrix determinants are `det(B)=det(R)=+1`, `det(A)=+1`
for X-long and `-1` for Z-long sources. All are orthogonal; distances are
preserved. The negative determinant is the actual reviewed canonical axis
exchange, a width reflection of the source, not a rotation or a BFC operation.

For the six supported Z-long identities, tests reflect the pinned source in
its X axis and compare one vertex, centroid and edge midpoint per triangle against
the original surface; maximum sampled distances are below `1e-8` LDU. This
supports width symmetry for those sampled surfaces, not an exact proof for
every point or a physical manufacturing claim. The sloping direction is
independently checked using actual asymmetric 3039 roof vertices. Per the
[LDraw BFC specification](https://www.ldraw.org/article/415.html), readers
account for a negative matrix determinant when interpreting winding;
`INVERTNEXT` is not used before part references. BFC changes winding
interpretation, not the reflected geometry. No assertion is made that every
original source triangle is uniformly outward or that an external viewer has
been tested.

The 14 rectangular Duck identities use source names 3001, 3002, 3003, 3004,
3005, 3010, 3020, 3021, 3022, **3023b** (canonical 3023), 3024, 3622, 3623,
and 3710. For catalogue records whose `ldrawId` is null, the separately
reviewed source-frame registry supplies the source identity; it is not a
BrickLink substitution. The specialised source roots are 4286, 3040b, 11477,
54200, 3039 and 3298. Their source anchors and long axes come from the reviewed
registry. Source-frame tests additionally check the 14 rectangular source
identities, explicit origins and resolved vertex minima. 11477's prior
retained-only mechanical qualification is unchanged. The implementation rejects
15068, 41769, 41770 and 50950 pending this export review; source files alone
are not export qualification.

### Actual file readback

`fixture-ldraw-01/fixture.ldr` contains 36 records: nine identities, four turns
each, two colours and nonzero anchors. It is an export-coordinate fixture, not
a mechanically validated assembly. Actual-file readback resolves the pinned
DAT hierarchy, parses records independently, checks source and colour, matrix
orthogonality and determinant, and compares every transformed source vertex
with scalar canonical source/origin/rotation/world equations. A separate test
fixes the exact 3039 matrices and translations for all four turns; the source
roof quad `(20,20,-30)` to `(20,0,-10)` checks height, scale and direction.
Tests deliberately corrupt pose, source and record count to verify rejection.

`duck-ldraw-01/duck.ldr` contains **1,979 ordered type-1 records**, all
reconciled with the saved input: 15 canonical identities and 65 source/colour
combinations. Order and multiplicity are compared record by record; this does
not assume records are unique. The maximum observed source-vertex coordinate
error is `2.842170943040401e-14` LDU against a `1e-8` LDU tolerance. This
compares every resolved source vertex for each placement and therefore checks
translated positions, matrices and bounds, including source-origin offsets.
The two black `3039.dat` records are input indices 1971 and 1973 (zero-based):

| Anchor / turn | Translation LDU | Low and high roof landmarks in exported LDU |
| --- | --- | --- |
| `(0,27,22)` / 180 | `(10,-200,560)` | `(40,-180,540)`, `(20,-200,540)` |
| `(16,11,20)` / 90 | `(340,-184,230)` | `(360,-164,260)`, `(360,-184,240)` |

The complete parsed quantities, matrices, bounds and measured errors are in
`artifacts/catalog-expansion/milestone-7a/duck-ldraw-01/ldraw-readback.json`.
The manifest records the artifact, result, provenance and exported-file hashes;
the Duck LDraw SHA-256 is
`7bafd8e8b6f7b1abe3822724d42c8d2453f8b5b43ccce23a2a0a5dbfb9412cff`.
These private local files remain ignored. This is LDraw record and source
geometry verification, not a Studio import, physical assembly validation, or
proof of commercial availability. If a compatible LDraw application and its
parts library are already installed, open `duck.ldr` there; it must resolve
the referenced source variants. No such manual import is claimed here.

M7A.3A changes are `backend/app/conversion/v8_outputs.py`,
`backend/scripts/export_canonical_ldraw.py`,
`backend/tests/test_canonical_ldraw_export.py`, and this report. Existing M7A
changes remain uncommitted. No geometry, DAT, catalogue, fitter, routing,
reconstruction, rendering, or historical artifact file was intentionally
changed. GLB export and full regression remain deferred.

The listed focused selection passed **127 tests**; the separate M4 preservation
snapshot test passed and checked all 24 geometry assets and 126 DAT hashes,
catalogue records and ordered production/V8.3/V8.4 eligibility. Backend Ruff,
Ruff format check and strict mypy passed. Tracked geometry/source, catalogue,
fitter and coordinate files have no working-tree diff. Historical result files
were not modified by this work; a complete hash audit of all ignored historical
artifacts and full parity captures was not run.

Windows CMD reproduction from repository root; choose fresh output names:

```cmd
cd backend
.venv\Scripts\python.exe -m scripts.export_canonical_ldraw ..\artifacts\catalog-expansion\milestone-7a\fixture-ldraw-02 --fixture
.venv\Scripts\python.exe -m scripts.export_canonical_ldraw ..\artifacts\catalog-expansion\milestone-7a\duck-ldraw-02 --artifact ..\artifacts\catalog-expansion\milestone-7a\duck-downstream-06\canonical-artifact.json --provenance ..\artifacts\catalog-expansion\milestone-7a\duck-downstream-06\provenance.json --result ..\artifacts\catalog-expansion\milestone-6a3b\duck-b1-01\result.json
.venv\Scripts\pytest.exe -q tests\test_canonical_ldraw_export.py tests\test_geometry_first_v8.py tests\test_experimental_artifact.py tests\test_part_coordinates.py tests\test_render_source_frames.py tests\test_part_catalogue.py tests\test_catalogue_consolidation.py
.venv\Scripts\pytest.exe -q tests\test_specialised_qualification.py::test_all_records_hashes_frames_colours_mechanics_and_eligibility_preserved
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
```

## M7A.3B: canonical GLB export

This section supersedes the earlier GLB deferral. `canonical_glb_export` extends
the existing offline visual-export module with an explicitly marked canonical
path. It applies the M7A.3A representation and identity validation and uses the
same 20 reviewed identities and source frames: the 14 rectangular parts plus
4286, 3040b, 11477, 54200, 3039 and 3298. It rejects 15068, 41769, 41770 and
50950, and fails if an authored asset is missing. There are no box substitutions.
Historical GLB export behavior remains unchanged. The LDraw and GLB runners share
the same result/provenance hash checks, and both refuse existing output
directories. The tests and execution are offline.

Each checked-in authored asset is instanced in the scene once per placement,
with a reusable mesh for each part/colour pair. Names encode the ordered input
index on nodes and canonical part ID and LDraw colour on mesh names. The export
manifest is produced only after reading back and checking each actual node,
mesh, transform and material; it records the node-to-input mapping and per-node
vertex error and is tied to the GLB SHA-256. An external tool that merges or
renames nodes could lose that mapping. Mesh count is not a part count.

### Coordinates, colours and winding

Canonical positions use 8 mm per stud and 3.2 mm per plate. GLB uses metres,
Y up and the same global world mapping as the historical GLB:
`(canonical_x, canonical_y, canonical_z) -> (x, z, -y)`. Unlike the browser's
centered display mapping `(x,z,y)`, this is a right-handed axis conversion;
the browser also uses stud-pitch display units and a model-centering offset.
No exact browser vertex-equivalence test was performed. LDraw world positions
map to GLB as `(ldraw_x, -ldraw_y, -ldraw_z) * 0.0004` metres.

The quarter-turn and footprint translation are applied to each canonical
mesh before that global mapping. The canonical-to-GLB and quarter-turn
matrices have determinant +1. For Z-long source frames, the reviewed
source-to-canonical mapping has determinant -1, so the exporter reverses each
triangle's indices to account for that reflection; X-long source indices are
left in their source-derived order. Materials are double-sided because uniform
outward source winding has not been established. This does not repair source
geometry or establish outward winding. Palette sRGB values are converted to
linear RGB for glTF material factors, quantized to 8-bit channels by the
existing trimesh material API; colour identity is retained in the material
and instance names, though that quantization can change displayed colour.

### Actual file and geometry checks

The 36-placement `fixture-glb-01/fixture.glb` is **148,528 bytes**, with 36
nodes and nine shared meshes. It exercises four quarter turns, nonzero anchors,
two colours, rectangular controls and all six reviewed specialised identities.
It is an export-coordinate fixture, not a mechanically validated assembly.
The actual GLB was loaded with trimesh and all nodes, scene-graph transforms,
triangle indices, material factors, double-sided flags and finite vertices
were checked. Tests use separately specified authored landmarks for all six
specialised identities, fixed fixture bounds and a 3039 roof-direction control.
Corrupted exported files with translated or scaled nodes, changed colour,
changed vertices or reversed triangle winding are rejected.

The `duck-glb-01/duck.glb` is **499,000 bytes**. Its readback found **1,979
placement nodes**, 65 part/colour groups and **65 shared geometries** across
15 identities. Every node's actual world vertices were checked against the
resolved pinned DAT source and independently calculated canonical coordinates,
and against the corresponding record in the saved LDraw file. The maximum
source difference was `1.5199184688619027e-9` m and maximum LDraw difference
was `1.519918524373054e-9` m, under the `3e-8` m tolerance. That tolerance
covers the six-decimal stud/plate asset rebase and float32 GLB mesh coordinates;
it is not a mechanical clearance. The fixture's maximum was
`1.7522203930864233e-9` m. Duck world bounds in metres were approximately
`(0, 0, -0.400)` to `(0.256, 0.264, 0)`, including studs.

The black 3039 instances at indices 1971 and 1973 retained their source, colour,
anchors and turns. Under the GLB conversion, the independently checked low/high
3039 roof landmarks are `(0.016, 0.072, -0.216)` / `(0.008, 0.080, -0.216)`
and `(0.144, 0.0656, -0.104)` / `(0.144, 0.0736, -0.096)` metres respectively.
All source vertices, not just bounds, are checked for these and the other
placements. The result establishes file-level geometry and colour assignment,
not physical feasibility, external viewer behavior or browser vertex equality.

The actual outputs are `artifacts/catalog-expansion/milestone-7a/fixture-glb-01/`
and `artifacts/catalog-expansion/milestone-7a/duck-glb-01/`, each containing
the GLB, `export-manifest.json` and `glb-readback.json`. The Duck GLB SHA-256 is
`0293a594aa58f56eccde31cd713ebe4b53bc5a83a55d80c4e690960e35c6ae07`.
A second fresh Duck run produced the same file hash. The private artifacts are
ignored and were not published.

M7A.3B changed `backend/app/conversion/v8_inspection.py`,
`backend/scripts/export_canonical_ldraw.py` (shared provenance check),
`backend/scripts/export_canonical_glb.py`,
`backend/tests/test_canonical_glb_export.py`, and this report. Existing M7A
work remains uncommitted. The focused test selection below includes the
historical GLB test and the M4 preservation snapshot for all 24 geometry
assets, 126 DAT files and ordered production/V8.3/V8.4 eligibility. No full
regression, full historical-artifact hash audit, Docker build, external viewer
test or reconstruction was run.

The focused selection passed **129 tests**. Ruff, Ruff formatting and strict
mypy passed; `git diff --check` was clean. A fresh Duck LDraw run after the
shared provenance refactor reproduced the prior LDraw SHA-256 exactly.

Windows CMD reproduction from the repository root, with fresh output names:

```cmd
cd backend
.venv\Scripts\python.exe -m scripts.export_canonical_glb ..\artifacts\catalog-expansion\milestone-7a\fixture-glb-03 --fixture --ldraw ..\artifacts\catalog-expansion\milestone-7a\fixture-ldraw-01\fixture.ldr
.venv\Scripts\python.exe -m scripts.export_canonical_glb ..\artifacts\catalog-expansion\milestone-7a\duck-glb-03 --artifact ..\artifacts\catalog-expansion\milestone-7a\duck-downstream-06\canonical-artifact.json --provenance ..\artifacts\catalog-expansion\milestone-7a\duck-downstream-06\provenance.json --result ..\artifacts\catalog-expansion\milestone-6a3b\duck-b1-01\result.json --ldraw ..\artifacts\catalog-expansion\milestone-7a\duck-ldraw-01\duck.ldr
.venv\Scripts\pytest.exe -q tests\test_canonical_glb_export.py tests\test_canonical_ldraw_export.py tests\test_v89_local_reconstruction.py tests\test_experimental_artifact.py tests\test_part_coordinates.py tests\test_render_source_frames.py tests\test_part_catalogue.py tests\test_catalogue_consolidation.py tests\test_specialised_qualification.py::test_all_records_hashes_frames_colours_mechanics_and_eligibility_preserved
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
```

## M7A.4: final integration verification

This section supersedes earlier partial-status statements. M7A establishes the
offline downstream paths and Duck evidence described below; it does not promote
the experimental algorithm to production or establish physical buildability,
external-viewer compatibility or general reconstruction fidelity. B1 remains
the preferred experiment and B0 remains the default. M8A broader fidelity
evaluation is the next development milestone, not part of this work.

### Complete catalogue capability matrix

All 24 identities have a pinned authored JSON geometry asset (`A`), but an
asset alone does not imply browser use, exporter qualification or mechanical
admission. `C`/`H` are canonical/historical browser handling: `auth` means
reviewed authored geometry, `rect` means rectangular procedural fallback and
`wire` means specialised amber fallback. `D` means the actual Duck exercised
the inventory/instruction consumer or offline sourcing for the identity;
`F` means a synthetic fixture/control exercised it; `G` means only generic
schema/evidence lookup, not independently exercised support. Offline sourcing
is conditional on matching metadata and an exact reviewed part/colour pair;
it does not establish availability. `Y` in export columns means the reviewed
canonical path, exercised on Duck (`D`) or export fixture (`F`); `no` rejects it.
`R` is reviewed retained mixed stock with its stated restrictions, `N` is one
of the three opt-in new candidates, `rect` is historical rectangular stock,
and `no` is excluded from the current specialised experiment. Production
column records the unchanged 15 enabled fitter identities.

| ID | Asset | Browser C | Browser H | Inventory | Offline sourcing | Layers | LDraw | GLB | Experimental | Retained / mechanics | Production |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 11477 | A | auth | wire | G | G | G | F | F | retained only | R; low-row scope, no owner removal | no |
| 15068 | A | wire | wire | G | G | G | no | no | no | historical V8.4 only; compatibility deferred | no |
| 3001 | A | auth | auth legacy | D/F | D | D/F | D/F | D/F | rect | rectangular scope | yes |
| 3002 | A | rect | rect | D | D | D | D | D | rect | rectangular scope | yes |
| 3003 | A | rect | rect | D | D | D | D | D | rect | rectangular scope | yes |
| 3004 | A | rect | rect | D | D | D | D | D | rect | rectangular scope | yes |
| 3005 | A | rect | rect | D | D | D | D | D | rect | rectangular scope | yes |
| 3010 | A | rect | rect | D | D | D | D | D | rect | rectangular scope | yes |
| 3020 | A | rect | rect | D/F | D | D/F | D/F | D/F | rect | rectangular scope | yes |
| 3021 | A | rect | rect | D | D | D | D | D | rect | rectangular scope | yes |
| 3022 | A | rect | rect | D | D | D | D | D | rect | rectangular scope | yes |
| 3023 | A | rect | rect | D | D | D | D/F | D/F | rect | rectangular scope | yes |
| 3024 | A | rect | rect | D | D | D | D | D | rect | rectangular scope | yes |
| 3039 | A | auth | auth | D/F | D | D/F | D/F | D/F | N | scoped nominal | no |
| 3040b | A | auth | wire | G | F | G | F | F | retained mixed | R; scoped nominal | no |
| 3298 | A | auth | auth | F | F | F | F | F | N | scoped nominal | no |
| 3622 | A | rect | rect | D | D | D | D | D | rect | rectangular scope | yes |
| 3623 | A | rect | rect | D | D | D | D | D | rect | rectangular scope | yes |
| 3710 | A | rect | rect | D | D | D | D | D | rect | rectangular scope | yes |
| 41769 | A | wire | wire | G | G | G | no | no | no | unevaluated here | no |
| 41770 | A | wire | wire | G | G | G | no | no | no | unevaluated here | no |
| 4286 | A | auth | auth legacy | G | G | G | F | F | retained mixed | R; scoped nominal | yes |
| 50950 | A | auth | auth | G | G | G | no | no | no | receiver qualification deferred | no |
| 54200 | A | auth | auth | F | F | F | F | F | N | scoped nominal | no |

`11477` is retained-only; the only newly admitted specialised candidate
identities are 54200, 3039 and 3298. 50950's visual support is not mechanical
admission. All instructions are placement representations; layer order is not
a verified assembly sequence. The 20 supported export identities do not change
the production fitter's 15 identities or their order.

### Consolidated Duck evidence

`final-verification-01/duck-reconciliation.json` independently checks the
saved B1 result's hash and regenerates the identical canonical artifact in
memory. The 1,979 ordered placements reconcile with 15 identities, 65
part/colour groups, the saved inventory, all 81 layer steps with no missing or
duplicate indices, the offline sourcing JSON/CSV (1,979 eligible, zero
excluded), 1,979 parsed LDraw records and 1,979 GLB nodes. It reuses the actual
LDraw and GLB source-geometry readbacks and verifies both file hashes against
their manifests. Both 3039s are black: index 1971 at `(0,27,22)` / 180 and
index 1973 at `(16,11,20)` / 90. The separately run private Duck consumer test
passed and confirms the production sourcing gate still rejects the experimental
algorithm. The earlier user-performed visual inspection and independently
compared user-uploaded CSV evidence are recorded in M7A.3 above; those uploads
and screenshots are not repository artifacts.

### Build and lifecycle review

The component-level tests demonstrate shared geometry identity, explicit R3F
primitive disposal opt-out, separate material elements and stable vertices on
element recreation. A real mounted WebGL unmount/remount, GPU disposal and
per-instance disposal check was not performed; jsdom tests and prior browser
screenshots cannot establish those behaviors. No browser automation or new
dependency was installed. The cache is bounded by the reviewed identities,
representation modes and four schema-supported quarter turns.

The frontend CI checks out the repository and builds from `frontend/`; its
container build uses the repository root as context. Inspection found the
existing Dockerfile omitted `generated_part_catalogue.json`, which the new
Vite registry imports. M7A.4 adds that single COPY. The CI change filter also
now selects frontend checks for changes to that catalogue or the imported
geometry assets, including when no `frontend/` file changes. Both backend and frontend
Docker images built successfully after host access to the Docker build lock.
The production build emitted only `index.html` as an HTML entry, with no dev
preview entrypoints or Duck input hash. Output sizes: main JS 1,811.30 kB
(484.20 gzip), viewer JS 72.85 kB (21.73 gzip), CSS 60.23 kB (12.16 gzip).
The existing runtime-config script and large-chunk warnings remain. Docker's
`npm ci` reported 15 audit findings (11 moderate, 3 high, 1 critical); no
dependency upgrades or audit fixes were made during this focused task.

### Historical checks and regression results

The M5A and M6A.1 replays match the preserved M6A.3C records after excluding
only `runtimeSeconds`. The M6A.2b P1 500-part correctness control matches all
remaining reference fields after excluding measured timing, peak memory and
diagnostic byte size: 500 to 498 parts, two accepted transactions and matching
audit. The 24-asset/126-DAT snapshot and production/V8.3/V8.4 ordered
eligibility checks are included in the backend test suite. Tracked catalogue,
geometry, source and fitter files have no working-tree changes. All eight V4
and twelve V8.4 captures matched their historical reference bytes. The focused
asset, catalogue, ordered eligibility and cavity-protection selection passed
32 tests in 8.20 seconds. Complete test output is retained under the ignored
`final-verification-01` directory.

Frontend full Vitest: **211 passed, one skipped** in 34.21 seconds (19 files,
18 passed and one skipped). The skip was the opt-in private Duck test, which
then passed separately in 6.62 seconds using copied inputs and a fresh output
directory. Frontend lint and production build passed. Backend Ruff, Ruff format
and strict mypy passed. The existing `git diff --check` reports no whitespace
errors. Both Docker builds passed; the backend build required host access to
the Docker buildx lock. A focused check of the CI path filter covered catalogue,
asset, frontend, unrelated backend and similarly named backup paths. The first
sandboxed backend suite stalled and was interrupted; it is not a completed
regression. The subsequent host-access run with `TEST_DATABASE_URL` cleared
completed with **1,437 passed, zero failed and 45 skipped in 1,895.35 seconds
(31:35)**. One test requires Linux procfs; the other 44 require the explicitly
configured disposable local PostgreSQL database. Complete output and exact
per-test skip locations are in `backend-pytest-host.log` under the ignored
verification directory. No production database or paid service was contacted.

M7A is closed within the verified offline scope. Outstanding limitations are
the deliberately skipped local PostgreSQL integration and Linux-only check,
unverified mounted WebGL/GPU disposal behavior, no external LDraw/GLB viewer
import, and the existing frontend dependency audit findings noted above. None
of these checks is claimed as passed.

Complete M7A work recommended for staging consists of these repository files;
the unrelated pre-existing untracked file and all ignored artifacts are
excluded:

- `backend/app/conversion/v8_inspection.py`, `v8_outputs.py`,
  `experimental_artifact.py`, `offline_sourcing.py`;
- `backend/scripts/export_canonical_glb.py`, `export_canonical_ldraw.py`,
  `export_duck_downstream.py`, `export_offline_sourcing.py`;
- `backend/tests/test_canonical_glb_export.py`, `test_canonical_ldraw_export.py`,
  `test_experimental_artifact.py`, `test_offline_sourcing.py`,
  `test_render_source_frames.py`;
- `frontend/Dockerfile`, `frontend/vite.config.ts`, `frontend/tsconfig.app.json`,
  `frontend/dev/duck-preview.html`, `duck-preview.tsx`, `visual-fixture.html`,
  `visual-fixture.tsx`;
- `frontend/src/components/LegoModelViewer.tsx`, `LegoPartMesh.tsx`,
  `LegoPartThumbnail.tsx`, `LegoPartThumbnail.test.tsx`;
- `frontend/src/legoBuildInstructions.ts`, `legoPartsList.ts`,
  `legoPartsList.test.ts`, `legoRenderGeometry.ts`, `legoRenderGeometry.test.ts`,
  `schemas/legoModels.ts`, `styles.css`, `types/reviewedGeometry.d.ts`,
  `duckDownstream.test.ts`, `legoDownstreamCompatibility.test.ts`,
  `reviewedGeometryRegistry.test.ts`;
- `.github/workflows/ci.yml`, this report and
  `docs/architecture/expanded-lego-catalogue-plan.md`.

For an explicit Windows CMD staging selection (shown for review; not executed):

```cmd
git add .github/workflows/ci.yml backend/app/conversion/v8_inspection.py backend/app/conversion/v8_outputs.py backend/app/conversion/experimental_artifact.py backend/app/conversion/offline_sourcing.py
git add backend/scripts/export_canonical_glb.py backend/scripts/export_canonical_ldraw.py backend/scripts/export_duck_downstream.py backend/scripts/export_offline_sourcing.py
git add backend/tests/test_canonical_glb_export.py backend/tests/test_canonical_ldraw_export.py backend/tests/test_experimental_artifact.py backend/tests/test_offline_sourcing.py backend/tests/test_render_source_frames.py
git add frontend/Dockerfile frontend/vite.config.ts frontend/tsconfig.app.json frontend/dev/duck-preview.html frontend/dev/duck-preview.tsx frontend/dev/visual-fixture.html frontend/dev/visual-fixture.tsx
git add frontend/src/components/LegoModelViewer.tsx frontend/src/components/LegoPartMesh.tsx frontend/src/components/LegoPartThumbnail.tsx frontend/src/components/LegoPartThumbnail.test.tsx
git add frontend/src/legoBuildInstructions.ts frontend/src/legoPartsList.ts frontend/src/legoPartsList.test.ts frontend/src/legoRenderGeometry.ts frontend/src/legoRenderGeometry.test.ts frontend/src/schemas/legoModels.ts frontend/src/styles.css frontend/src/types/reviewedGeometry.d.ts
git add frontend/src/duckDownstream.test.ts frontend/src/legoDownstreamCompatibility.test.ts frontend/src/reviewedGeometryRegistry.test.ts docs/testing/expanded-lego-catalogue-milestone-7a.md docs/architecture/expanded-lego-catalogue-plan.md
```

Windows CMD reproduction, with fresh output names and the pre-existing frozen
local inputs. Clearing the database variable avoids any accidental remote DB
connection; use the isolated local DB only under `docs/testing/README.md`:

```cmd
cd backend
set TEST_DATABASE_URL=
.venv\Scripts\python.exe -m pytest -q -rs
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
.venv\Scripts\python.exe -m scripts.capture_catalogue_parity --backend-root . --scope v4 --output-dir ..\artifacts\catalog-expansion\milestone-7a\NEW-v4 --compare-dir ..\artifacts\catalog-expansion\milestone-6a1\before-v4
.venv\Scripts\python.exe -m scripts.capture_catalogue_parity --backend-root . --scope v84 --output-dir ..\artifacts\catalog-expansion\milestone-7a\NEW-v84 --compare-dir ..\artifacts\catalog-expansion\milestone-6a1\before-v84
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_5a --output-dir ..\artifacts\catalog-expansion\milestone-7a\NEW-m5a
.venv\Scripts\python.exe -m scripts.run_catalogue_milestone_6a1 --output-dir ..\artifacts\catalog-expansion\milestone-7a\NEW-m6a1
.venv\Scripts\python.exe scripts\run_catalogue_milestone_6a2b.py --arm P1 --workload 500 --output ..\artifacts\catalog-expansion\milestone-7a\NEW-p1.json
cd ..\frontend
npm run test -- --run
npm run lint
npm run build
cd ..
git diff --check
docker build -t image-to-lego-api:local backend
docker build -f frontend/Dockerfile -t image-to-lego-frontend:local .
```
