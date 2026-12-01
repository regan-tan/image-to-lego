# Expanded LEGO catalogue: Milestone 4A physical bodies and nominal interfaces

Implemented locally on `feature/expanded-lego-catalog`, 2026-12-01. No fitting
admission, production routing, source geometry, colour combination, dependency,
solver or candidate ranking changed. No commit, push or deployment was performed.

## Qualification outcome and boundary

All four parts have **conservative nominal body**, occupancy and continuous body
collision contracts. 54200, 3039 and 3298 additionally have independently
corroborated, scoped upright vertical interfaces. 50950 has **unevaluated
mechanical interfaces**: its available shadow records predate the corrected
2026-06 source and do not establish compatibility with the selected underside
ridges. Body clearance beneath its step does not establish a receiving interface.

`backend/app/conversion/specialised_qualification.py` is an explicit offline
qualification seam, following the existing scoped wedge/physical-fixture pattern.
It uses central `PART_BY_ID`, the existing visual loader, `PartLocalFrame`,
`rotate_part_local`, connector dataclasses, provenance vocabulary, stock resolver
and vertical matcher. It is not imported by conversion modes, candidate
generation, the public API, workers or historical experimental admission.
There is no second general catalogue, geometry loader or mechanical matcher.

The existing `shape="visual_only"` records remain unchanged. Ordinary
`local_physical_geometry` still rejects them, ordinary mechanical resolution still
returns `None`, and V8.3/V8.4 AssemblyIndex still rejects them. A body qualification
or fixture contact never changes an eligibility list.

## Preserved pre-change evidence

The portable `backend/tests/fixtures/catalogue_milestone_4a_before.json` captures
all 24 records and colour subsets, exact fitter and experimental order, 24 frames,
24 asset hashes, 126 DAT hashes, ordinary mechanical metadata, and historical
physical fingerprints/counts. The complete physical cell arrays are retained in
ignored `artifacts/catalog-expansion/milestone-4a/before.json`.
Milestone 2's existing snapshots additionally pin V8.4 triangles, both masks and
connectors, offset registry/pairs and lateral adapter metadata. Their preservation
tests were reused without changing previous evidence or historical reports.

| Invariant | Before / after |
| --- | --- |
| Central identities / visual assets | 24 / 24 |
| Production fitter-enabled | 15, same order |
| V8.3 eligible | 15, same order |
| Expanded V8.4 eligible | 18, same order |
| DAT files | 126, all SHA-256 unchanged |
| Authored geometry assets | 24, all SHA-256 unchanged |
| Manufactured colour subsets | All unchanged; no new combinations |

Production and V8.3 order remains:

```text
3001 3002 3003 3010 3622 3020 3021 3004 3022 3710 3005 3623 3023 3024 4286
```

Expanded V8.4 appends `11477 15068 3040b`. Wedge, offset, lateral and V8.19
initial-packing code and admission are unchanged.

## Physical representations

Local X/Y use studs (8 mm), local up Z uses plates (3.2 mm). Each exact source
variant/frame is inherited from Milestone 3A, without rebasing or replacing the
authentic visual assets. Root/subpart hashes, frames, explicit facet coordinates,
body volume and interface records are in
[`milestone-4a-qualification.json`](../../part_geometry/milestone-4a-qualification.json).

The body is the union of closed, consistently outward-wound convex longitudinal
prisms. Adjacent prisms share boundary faces, not interior volume. Each component
is watertight; the inspection mesh contains internal component walls and is not
claimed to be a single manufacturing boundary mesh. Underside clutch recesses,
tubes and reinforcement are conservatively filled. These are nominal envelope
volumes, **not plastic material volumes**. Top studs remain separate interfaces.
None of the specialised bodies is substituted by its full rectangular bounds.

| Part / selected subpart | Nominal studs x studs x plates | Profile and conservative scope | Envelope mm³ | Centre / positive microcells |
| --- | --- | --- | ---: | ---: |
| 54200 / `s/54200s01.dat` 2022-03 | 1 x 1 x 2 | Toe `(0,.5)`, inclined roof through `(.8,1.7)` to `(.966665,1.95)`, short flat edge to X=1; transverse rounding filled | 255.829376 | 80 / 96 |
| 3039 / `s/3039s01.dat` 2024-02 | 2 x 2 x 3 | Exact toe `(0,.5)` to `(1,3)`, plateau X=1..2; hollow underside filled; two studs excluded | 1945.6 | 608 / 656 |
| 3298 / `s/3298s01.dat` 2025-09 | 3 x 2 x 3 | Exact toe `(0,.5)` to `(2,3)`, plateau X=2..3; split-tube underside filled; two studs excluded | 2662.4 | 832 / 896 |
| 50950 / `s/50950s01.dat` 2026-06 | 3 x 1 x 3 | Actual six decimal-source curvature facets; underside floor Z=0 for X<2 and Z=1 for X>2; ridges/cavities filled | 1152.415889 | 360 / 392 |

54200's two-plate nominal height remains distinct from its 1.95-plate visual/body
maximum. Its intermediate rounded-corner vertex `(.9175,1.87625)` lies slightly
below the upper longitudinal projection; including that point as a roof notch
would undercut a source triangle. The conservative projection fills this notch
and transverse rounding, while retaining the real inclined profile and flattened
edge. No upward stud is invented.

50950 uses the actual `48/1-8cyli.dat` decimal vertices under the selected root's
`-84.8536` longitudinal and `-68.2828` vertical transforms. It does not use an
ideal cylinder, 11477 or 15068. Its small source toe/primitive rounding gap is
filled; a named two-millionth-plate roof pad (0.0000064 mm), capped at Z=3,
covers differing source and asset quantisation. The profile is split at X=2 to
retain the real underside step. There is no full flat roof row.

Each body is tested against the actual visual vertices, triangle centroids and
edge midpoints below the interface plane. These checks complement explicit
source-plane/profile review; finite surface sampling alone is not a proof for an
arbitrary mesh. All approximation allowances are outward or cavity-filling and
may reject otherwise possible nesting.

Centre occupancy samples 1/4-stud x 1/4-stud x 1/4-plate cells (2 x 2 x 0.8 mm).
Positive-volume coverage analytically intersects each facet's X interval and
bottom/roof against each cell, including thin roof slivers missed by its centre.
The centre set is a strict subset of positive coverage for each part. Masks are
diagnostic/coverage representations, **not continuous collision proof**.

Continuous body intersection uses component AABBs for broad phase and convex
separating-axis tests with both face-normal and cross-edge axes for narrow phase,
in millimetres. Touching axis planes are allowed; positive overlap is rejected.
The named 1e-10-mm separation roundoff bound conservatively treats uncertain
negative projected gaps as collision, without erasing small positive overlaps.
An independent 1e-7-mm overlap fixture demonstrates detection below cell scale.
The scope is these convex components and existing upright quarter turns, not
arbitrary poses, manufacturing tolerances or insertion trajectories.

Fixture validation also checks conservative 2.4-mm-radius, 1.6-mm-height stud
clearance boxes. Penetration into a filled receiver body is exempted only for the
reviewed exact nominal stud/receiver pair; other stud intrusion is rejected.
Protected volume includes these stud boxes as well as the nominal main body.
Stud boxes can over-reject near a round stud corner; they do not authorize extra
clutch clearance. Contact alone does not replace fixture-wide validation.

## Independent mechanical evidence

Reviewed the community-maintained
[LDCad Shadow Library](https://github.com/RolandMelkert/LDCadShadowLibrary) at
commit `9b1131fb1991f8c0bfc072325e4e12f6271aba35`, retrieved 2026-12-01,
and the author's [meta syntax](https://www.melkert.net/LDCad/tech/meta).
This is independent nominal snapping evidence, not manufacturer certification.
The existing repository uses the same pinned source for reviewed 4286/wedge work.

For the reviewed cylinder records, female entry positions and centred grids are
expanded in source space and converted through the exact part frame. No tube
centre is promoted to a receiver. The calibrated `p/stud.dat` shadow supplies a
matching round standard stud section. Original raw evidence and CC BY-SA 4.0
licence are retained locally under `milestone-4a/shadow/`; the portable JSON records
their URLs, hashes, authorship and factual review decisions. No restricted Studio
asset was used. Existing LDraw CC BY 4.0 attribution/source bytes are untouched.

| Shadow path | Record history | SHA-256 |
| --- | --- | --- |
| `parts/s/54200s01.dat` | Roland Melkert, 2022-05-10 | `5e529728095306339673a8182947a5fdc471051cc97aadb457849a1632133ef4` |
| `parts/s/3039s01.dat` | Roland Melkert, 2014-02-07 | `622bafa4b62c2d45d2b0c27baef200ea6e52435e84fe19cf8e28291e44d0d2a2` |
| `parts/s/3298s01.dat` | Roland Melkert, 2014-02-08 | `50296775fe101c58771b729764e46ae7de2137859bb52d7712a8554df1e99138` |
| `parts/50950.dat` | Roland Melkert, 2014-02-19 | `23788775a3be79b0f4983e02390da066eddaae72a7586b2bd8109a4c0bf99559` |
| `p/stud.dat` | Roland Melkert, 2013-11-22 | `17a10054a52c05af7322cbad4fea65f1031a9c4289ef21c2cb53550a6e14757b` |

54200's female record is at source `(0,0,0)`. 3039 has centred source X=-10,+10
at Y=24, Z=-20,0. 3298 has centred source X=-10,+10 at Y=24, Z=-40,-20,0.
These entry planes are independently specified snapping coordinates. Their
different internal cylinder lengths do not change the nominal entry planes.

54200's selected underside contains a circular front relief: source `(0,-4,-6)`
maps to local `(.2,.5,.5)`, the front edge of a radius-.3-stud nominal stud at
`(.5,.5)`. Its lower cavity corners `(±6,-3.4,-6)` map to X=.2, Y=.2/.8,
Z=.425 and lie outside that stud circle. This distinction matters: a rectangular
clutch-cavity box alone would misdescribe the available receiving clearance.
These are source-backed corroborating facts, not an inferred receiver or a
measured clutch claim; the independent female snap record supplies the nominal
interface evidence.

The 3039 shadow predates the 2024 subpart rewrite. The current authored cavity,
bottom plane and standard pitch were reviewed separately against those records;
qualification is limited to the listed nominal entry positions, not a general
claim that all historical mould geometry or cylinder depths are equivalent.
3298's selected split-tube source is reviewed separately from 4286 and 30474.
54200's selected rounded/flattened source is not every cheese-slope alias.

50950's older record has square-section female snaps at source `(0,24,-20)`,
`(0,24,0)` and `(0,16,20)`, mapping to local `(.5,.5,0)`, `(1.5,.5,0)` and
`(2.5,.5,1)`. These remain **evidence only**. The corrected curve/ridge source
postdates that record, and square-section clearance/mould compatibility has not
been independently requalified. No receiver, partial receiver set or top stud
is exposed for 50950. Its body may be inspected grounded or in collision/clearance
fixtures; no mechanically supported stock placement is asserted.

### Exact supported nominal interfaces

Coordinates use local studs/plates. All receivers point -Z and mate to a +Z
`male_stud` at the same world coordinate/plane. Top studs point +Z and mate to a
-Z `stud_receiver` at the same plane. Receiver provenance is `curated_verified`
using the independent shadow review; plateau stud provenance is `source_backed`
and cross-checked using the existing recursive connector-evidence extractor plus
the independent standard-stud shadow. There is no inferred full roof row.

| Part | Receivers, local mating plane | Top studs, local mating plane |
| --- | --- | --- |
| 54200 | `(.5,.5,0)` | None |
| 3039 | `(.5,.5,0) (.5,1.5,0) (1.5,.5,0) (1.5,1.5,0)` | `(1.5,.5,3) (1.5,1.5,3)` |
| 3298 | `(.5,.5,0) (.5,1.5,0) (1.5,.5,0) (1.5,1.5,0) (2.5,.5,0) (2.5,1.5,0)` | `(2.5,.5,3) (2.5,1.5,3)` |
| 50950 | Unevaluated; no resolved interfaces | None |

Permitted counterparts are only the existing verified rectangular brick/plate
identities: `3001,3002,3003,3010,3622,3020,3021,3004,3022,3710,3005,3623,3023,3024`.
The project-trusted ordinary stock rule is reused; specialised-to-specialised,
wedge, offset and lateral counterparts are outside this review. Only upright
0/90/180/270 poses on a non-negative integer grid are accepted. Incorrect heights,
misaligned positions and unsupported counterpart identities fail closed.

These are colour-neutral nominal fixtures. Milestone 3A's manufactured-colour
subsets remain identity-level evidence; they do not prove this exact underside
mould exists in each colour. No claim is made about clutch force, measured
strength, stability, insertion feasibility or complete assembly feasibility.

## Fixtures, orientations and inspection

The 73 focused qualification tests cover analytic profiles/volume/scale,
component closure/winding, source containment, occupancy, continuous slivers,
protected body/stud volume, every reviewed receiver at all four turns, both
plateau studs, contact direction, wrong plane, misalignment, no grounding path,
retained-part collision, separation/touching, unsupported counterparts/poses,
exact-record checks and all existing guards. Existing historical tests supplement
these with V8.4, wedge, offset, lateral and initial-packing preservation.

Quarter-turn tests use independent expected index/point formulas, including
square-footprint directional 54200/3039. Local points use the existing clockwise
mapping: 90 `(y,L-x,z)`, 180 `(L-x,W-y,z)`, 270 `(W-y,x,z)`.
World body components, masks and connector planes share this transform.
Existing Milestone 3A tests verify the actual visual landmarks at each turn.

All four parts reject direct top stacking except the two reviewed plateau
positions on 3039/3298. Unsupported elevated components cannot invent their own
ground plane. For 50950, a plate body at X=2,Z=0 merely touches the recessed floor;
raising it to Z=1 collides. Its actual stud engagement is rejected as unverified.
A plate at X=1,Z=0 intersects retained low body material.

Four final 1600x1320 sheets were opened and reviewed:

```text
artifacts/catalog-expansion/milestone-4a/inspection-release/54200-inspection.png
artifacts/catalog-expansion/milestone-4a/inspection-release/3039-inspection.png
artifacts/catalog-expansion/milestone-4a/inspection-release/3298-inspection.png
artifacts/catalog-expansion/milestone-4a/inspection-release/50950-inspection.png
```

Each includes authentic top/underside geometry, closed body, body/visual side
overlay, both occupancies, interface directions, four quarter turns, stock contact
or explicit rejection, wrong-plane, collision, clearance/protection and unresolved
evidence panels. Matching `<id>-qualification.json` files record source scope,
per-turn connectors and actual positive/negative fixture outcomes: nine assembly
cases each for the first three parts, ten for 50950, all with expected results.
Early iteration artifacts remain local, distinct from the final reviewed sheets.
Bulk artifacts and downloaded evidence stay outside Git.
All eight final PNG/JSON artifacts were also regenerated into a fresh reproduction
directory and compared byte-for-byte successfully.

Reproduce into a fresh directory from `backend/`:

```powershell
$env:UV_CACHE_DIR = "$PWD/../.uv-cache"
uv run --offline --no-sync python -m scripts.inspect_specialised_qualification --output-dir ../artifacts/catalog-expansion/milestone-4a/inspection-reproduction
```

## Validation

All normal tests use the installed locked Python 3.12 environment, offline, with
no paid providers or production cloud calls. No lockfile or dependency changed.

| Check | Actual result |
| --- | --- |
| Qualification file | 73 passed in 2.29 s |
| Requested 17-file focused/historical set | 349 passed in 56.58 s |
| V4 parity | Eight outputs byte-identical to Milestone 3A |
| Scoped V8.4 parity | Twelve outputs byte-identical to Milestone 3A |
| `ruff check .` | Passed |
| `ruff format --check .` | Passed, 321 files |
| `mypy app` | Passed, 164 source files |
| Strict mypy on inspection script | Passed |
| Local Docker build | Passed; Docker lock required sandbox escalation |
| Full backend regression | 1098 passed, 45 skipped in 1623.00 s (27:03); no failures |

The completed full run used `uv run --offline --no-sync python -u -m pytest -q -ra`
from `backend/`. Its complete output is retained in
`milestone-4a/full-backend-approved.log`. Of the 45 skips, 44 are the optional
`test_worker_release_postgres.py` integration cases because `TEST_DATABASE_URL`
was not configured; one `test_v814_retiling.py` case requires Linux procfs and
cannot run on this Windows host. Those database and Linux-specific checks remain
unverified here. All 73 new qualification cases ran and passed.

The initial full run stalled in Windows sandbox event-loop construction and was
interrupted without a test result. A 15-second faulthandler diagnostic on
`test_artifact_read_urls.py` located `socket.accept -> _fallback_socketpair ->
asyncio.proactor_events._make_self_pipe` during pytest-asyncio fixture setup.
The same ten API tests outside the sandbox passed in 2.74 s. No application code
or test assertions were changed for this environment issue. The full suite was
then restarted outside the sandbox with streamed output; the initial stalled
attempt is not counted as a passing regression run. Diagnostic notes remain in
`milestone-4a/sandbox-hang-diagnostic.txt`.

The focused command used `uv run --offline --no-sync --project backend pytest -q`
from the root with these files under `backend/tests/`:

```text
test_specialised_qualification.py test_physical_geometry.py
test_mechanical_connectors.py test_connector_evidence.py test_buildability.py
test_part_coordinates.py test_part_geometry.py test_catalogue_consolidation.py
test_catalogue_specialised_geometry.py test_lego_catalogue_pipeline.py
test_v83_refinement.py test_v84_reconstruction.py test_m12a_wedge_mechanics.py
test_m12b_wedge_assembly_validation.py test_v88_physical_placement.py
test_v817_lateral.py test_v819_initial_packing.py
```

Parity reused the unchanged `backend/scripts/capture_catalogue_parity.py` with
fresh `milestone-4a/current-v4` and `milestone-4a/current-v84` output directories
and `--compare-dir` pointing to the matching Milestone 3A directories. All 20
before/after SHA-256 pairs are in `milestone-4a/parity-sha256.json`.
Full placements, colours, instructions and diagnostics are compared for V4;
model/BOM/LDraw/mechanics/preview triangles are compared for scoped V8.4 fixtures.
Private principal-model parity remains unverified. Frontend tests were not run
because no frontend/shared artifact contract changed.

## Exact changed files

```text
backend/app/conversion/specialised_qualification.py
backend/scripts/inspect_specialised_qualification.py
backend/tests/fixtures/catalogue_milestone_4a_before.json
backend/tests/test_specialised_qualification.py
docs/architecture/expanded-lego-catalogue-plan.md
docs/architecture/mechanical-connector-metadata.md
docs/testing/expanded-lego-catalogue-milestone-4a.md
part_geometry/README.md
part_geometry/milestone-4a-qualification.json
```

The new module owns this bounded qualification seam; the script owns inspection
and fixture evidence; the tests/snapshot own meaningful qualification and
preservation regressions; the JSON/report retain review provenance and limits.
Historical runtime modules, tests, benchmarks, sources and geometry assets were
not edited. Existing unrelated untracked work was left untouched.

## Remaining blockers and Milestone 5A recommendation

54200, then 3039, then 3298 may be considered in a separately reviewed, opt-in
candidate-generation design limited to these nominal contracts. Keep central
eligibility unchanged until that review explicitly approves a scoped admission
list. Reuse the qualified profile/positive coverage and continuous collision
checks, preserve retained parts/protected volume, and validate grounding and all
stud clearances independently before accepting a candidate. Do not derive
admission from `visual_only`, body availability or the central catalogue count.
Specialised-to-specialised contacts and candidate budgets/ranking need their own
review; no such mechanism was implemented here.

Keep 50950 blocked until independent evidence is reconciled with the selected
2026-06 underside, including square-section snap semantics, the raised receiving
plane and ridge clearances. For every part, exact mould/colour compatibility,
insertion/strength/stability and private-model replay remain unresolved as stated
above. No reconstruction improvement or complete physical buildability is claimed.

| Part | Visual | Physical body | Occupancy | Collision | Mechanical interfaces | Orientation | Candidate readiness | Experimental admission | Production admission | Unresolved evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 54200 | Qualified, unchanged | Conservative envelope | Centre + positive | Continuous nominal body + stud clearance | One nominal receiver; no top stud | Upright four turns | Scoped design review only | No | No | Exact alias/mould-colour scope; insertion/strength/stability |
| 3039 | Qualified, unchanged | Conservative envelope | Centre + positive | Continuous nominal body + stud clearance | Four receivers, two plateau studs | Upright four turns | Scoped design review only | No | No | Other undersides; shadow/source revision and mould-colour scope; insertion/strength/stability |
| 3298 | Qualified, unchanged | Conservative envelope | Centre + positive | Continuous nominal body + stud clearance | Six receivers, two plateau studs | Upright four turns | Scoped design review only | No | No | Alternative/split mould equivalence and colours; insertion/strength/stability |
| 50950 | Qualified, unchanged | Conservative stepped envelope | Centre + positive | Continuous nominal body; no receiver exemption | Unevaluated; no top stud | Four body turns; contacts unevaluated | Blocked | No | No | Old square snaps vs corrected 2026-06 ridges/mould; colours; insertion/strength/stability |
