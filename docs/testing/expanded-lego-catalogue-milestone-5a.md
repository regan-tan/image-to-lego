# Expanded LEGO catalogue: Milestone 5A local reconstruction

Implemented locally on `feature/expanded-lego-catalog`, 2026-12-01. This is a
bounded, opt-in **colour-neutral nominal mechanical experiment**, separately
screened against manufactured identity/colour evidence. It establishes candidate
generation, mechanical eligibility and actual controlled installation for 54200,
3039 and 3298. It does not establish exact mould/colour mechanical compatibility,
private principal-model fidelity, insertion feasibility, strength, stability,
public exporter compatibility or production readiness. 50950 remains blocked.

## Changed files and integration choice

| File | Responsibility |
| --- | --- |
| `backend/app/conversion/specialised_reconstruction.py` | Explicit admission, bounded local candidates, hard gates, immutable transactions and funnel records |
| `backend/app/conversion/v84_reconstruction.py` | Optional triangle adapter in `patch_gain`; its default, objective and implementation otherwise remain unchanged |
| `backend/scripts/run_catalogue_milestone_5a.py` | Reproducible offline ideal-target fixtures, A/B arms, negative controls and authentic inspection PNG/JSON output |
| `backend/tests/test_specialised_reconstruction.py` | 51 focused admission, geometry, hard-gate, scoring, transaction, rollback and limit regressions |
| `docs/architecture/expanded-lego-catalogue-plan.md` | Current scoped implementation status; historical roadmap retained |
| `README.md` | Discoverable link and accurate scope for the offline adapter |
| This report | Evidence, results, limits and remaining blockers |

The seam extends V8.4's local **seed -> envelope-covering anchors -> owner
selection -> rectangular repack -> ray-gain selection** workflow. Callers can
supply the existing ranked local-region iterator; the fixture runner freezes one
independently specified region per target. Neither initial packing nor production
routing imports this adapter. The original `AssemblyIndex` is never mutated.
One invocation can install at most one independently validated transaction.

The only shared change is a keyword-only `triangles` callback in `patch_gain`.
Historical calls still use the exact old `_triangles` function. Rectangular
experimental stock also uses that function. Specialised scoring supplies the
Milestone 4A continuous conservative body triangles. It retains the original
changed-ray loss, clipping, occlusion treatment, 6-ray minimum, 0.2 mm mean gain,
regional non-regression check, strict greater-total-gain ranking and tie ordering.
No V8.19 scorer, new objective, weighting, solver or learned ranking was added.

Alternatives reviewed: promoting catalogue flags/AssemblyIndex eligibility would
change historical contracts; extending V8.10's physical pose repertoire would
introduce irrelevant offsets/sideways poses and its different evaluator; V8.14-
V8.16 whole-owner solver/routing machinery is unnecessary for these small upright
controls. The chosen adapter reuses V8.4 `repack`, V8.7 `_column`, central parts,
Milestone 4A occupancy/collision/connectors and its independent fixture validator.
There is no second body definition, receiver registry or reconstruction solver.
Historical V8.3 mechanics/refinement/surface, V8.4 parts/reconstruction, V8.7,
V8.9, V8.10, V8.13-V8.16, V8.19, physical geometry, buildability, connector and
family-opportunity modules informed this boundary review.

## Admission and hard constraints

`Admission()` is disabled. `Admission(frozenset({"54200"}))` enables only that
identity; any subset of the exact three reviewed IDs is supported. 50950, unknown
IDs and historical IDs requested through this admission object raise `ValueError`.
Qualification remains separate from admission. All central `fitter_enabled`
flags, ordinary `visual_only` rejections, and historical 15/15/18 ordered
production/V8.3/V8.4 lists remain unchanged.

All poses use exact central records, nonnegative integer stud/plate anchors and
upright 0/90/180/270 turns. Square footprints retain all four directions.

| Part | Candidate contract |
| --- | --- |
| 54200 | Reviewed inclined/flattened cheese body, one bottom receiver, no top stud; exposed finishing placement with reviewed rectangular support |
| 3039 | Its own 2 x 2 x 3 profile, four bottom receivers and two high-end plateau studs; roof cannot support upper stock |
| 3298 | Its own 3 x 2 x 3 profile and longer run, six bottom receivers and two plateau studs; never the historical 4286 profile |
| 50950 | Body qualification exists, but admission, generation and installation are prohibited |

Before scoring, trials check canonical identity/pose, manufactured colours,
bounds, every conservative positive-volume microcell's coarse material
permission, protected body/interface microcells, continuous convex-body collision,
per-stud clearance, exact mating pair, grounding, retained attachment directions,
retained connected paths, connected replacement stock and part cap. Protection
uses quarter-stud/quarter-plate microcells; centre occupancy is diagnostic only.
Specialised receivers require rectangular stud support rather than the floor
alone. Newly grounded replacement stock must also connect to retained assembly
stock; separate grounded islands are rejected.

Stud exceptions require that particular stud to match a reviewed receiver on that
particular other placement, plus the reviewed pair's nominal contact. A different
matching contact cannot exempt an intrusion. Specialised-to-specialised mating
fails. Reviewed rectangular counterparts are exactly:

```text
3001 3002 3003 3010 3622 3020 3021 3004 3022 3710 3005 3623 3023 3024
```

All retained nonrectangular stock is conservatively rejected before generation:
its interactions with the new profiles have not been independently reviewed.
The adapter does not assume clearance from historical masks. Baselines must
already pass independent nominal validation, material/protection checks and cap.

## Replacement, support and rollback

Only owners intersecting a primary's local envelope can be removed. Foundations,
more than six removed owners, disconnected removed owners and unreviewed stock
are rejected. V8.4 retiling preserves the removed rectangular remainder outside
the primary's reservation. V8.7 rectangular columns can fill a bounded receiver
drop to ground or retained nominal studs; no speculative lateral bridge is
inferred. All new rectangular stock uses the same requested, independently
checked colour as the primary. The original baseline remains available.

Every plan builds a new tuple, validates all bodies and stud sweeps against all
retained stock, and checks retained dependency directions and connected paths.
Only a fully eligible plan reaches the unchanged scorer. The best valid candidate
is marked selected, then the complete assembly is rebuilt through Milestone 4A
`validate_fixture`. Only that successful rebuild returns the new assembly. All
failed plans or final rejections return the original tuple and preserve owners,
links, lineage, colours and ID allocation. A regression injects an independent
final rejection after successful scoring to verify complete rollback.

## Deterministic limits and diagnostics

| Work | Default limit |
| --- | ---: |
| Local regions | 8 |
| Distinct anchors per admitted part/region | 24 |
| Directional orientations | 4 |
| Generated candidates per region | 96 |
| Replacement/support trials | 192 |
| Validation pair-visit reservations | 100,000 |
| Input assembly parts | 128 |
| Coarse material-grid cells | 100,000 |
| Protected microcells | 100,000 |
| Supplied source frame pixels | 2,000,000 |
| Vertical support drop | 3 plates |
| Support plans per candidate, including no added support | 6 |
| Cooperative wall deadline | 30 seconds |
| Accepted transactions per invocation | 1 |

Pair reservations conservatively charge `64 * (baseline parts + trial parts)^2`
before a trial, covering body, connector, stud, dependency and independent
rebuild pair visits for this stock. They are work bounds, not measured SAT calls.
Input validation is separately bounded by the input limits. The deadline is
cooperative between bounded operations, not process preemption or an OS memory
limit. Triangle complexity comes from the fixed reviewed catalogue; historical
repack's 18-added-part limit remains in force. There is no whole-model placement
enumeration or random sampling.

Results retain source seed/region, poses, conservative prisms, centre/positive
occupancy, reviewed interfaces, removed and retained owners, rectangular
replacement stock/cost, shared material/protected constraints, passed stages,
first failure and additional support-plan failures. Funnel keys include part,
orientation and region; the enclosing record supplies fixture/arm identity.
Runtime, trial count, work reservations, rollbacks and truncation/stop reasons
are recorded. First-failure counts plus final survivors reconcile to generation;
selection, independent acceptance and survival are separate stages.
If a valid best trial survives a deadline/trial-limit stop, its final acceptance
retains the search termination reason in `truncations`. Validation-work exhaustion
stops further generation immediately rather than consuming the remaining region.

## Independently specified synthetic targets and installations

Targets are analytic extruded object profiles, not copied imported visual meshes.
Horizontal dimensions are studs, vertical dimensions are plates, and all have an
independent one-plate base. The bevel target rises from z=1.5 to z=3 across one
stud; the short plane rises from z=1.5 to z=4 over one stud and has a one-stud
plateau; the longer plane rises over two studs with a one-stud plateau. Widths
are respectively 1, 2 and 2. In particular the ideal bevel differs from 54200's
rounded/flattened conservative roof. Authentic visuals are used only for inspection.

Controlled original assemblies are 3 x 3024; 3022 + 3003; and 3021 + 3002.
All requested colours are black, cap is 12, physical scale is 8 mm/stud and
3.2 mm/plate, and source evidence uses the same five 160-pixel orthographic
frames in every arm. These are functional controls, not a fidelity benchmark.

| Incline fixture | Installed specialised placement | Final stock | A0 loss mm | A1 loss mm |
| --- | --- | --- | ---: | ---: |
| Small bevel | 54200 at (0,0,1), 0 degrees, black | 3024 + 54200 | 2.471780 | 0.125021 |
| Short plane | 3039 at (0,0,1), 0 degrees, black | 3022 + 3039 | 1.918644 | approximately 0 |
| Longer plane | 3298 at (0,0,1), 0 degrees, black | 3021 + 3298 | 2.808138 | approximately 0 |

Here A0/A1 are admission-disabled/enabled transactions on the **same controlled
rectangular baseline**. A0 returns that baseline exactly; A1 enables all three.
Corresponding independent single-part arms install the same correct part and pose.
The error is the existing capped visible-ray surface loss over the union of
visible source/assembly rays, aggregated in the same fixed frames. Tiny residuals
for the two planar targets are floating point roundoff, not proof of fidelity on
other objects. The bevel retains 384 missing silhouette pixels; other positive
controls have zero missing/excess silhouette pixels. All accepted controls have
zero nominal collisions, unsupported/unevaluated placements or protected-volume
violations, one connected component and no retained dependency loss.
Measured retained-attachment diagnostics remove one old edge and add one new edge
in each positive replacement, with zero lost support directions. Flat controls
change no edges. Edge replacement is recorded separately from dependency loss.

Flat controls for all three footprints retain every original rectangular part
and have zero source loss in both arms. No positive fixture needs additional
support beyond its retained base. A separate regression replaces a 1x1 brick
with a higher 54200 and an actual retiled 3024 support at z=1; the final assembly
contains three parts and the unchanged scorer accepts it.

## Funnel and initial A/B work

The A1 enabled arm generates 44 candidates per fixture: 4 for 54200, 16 for 3039
and 24 for 3298. Negative anchors and oversized rotated envelopes fail bounds;
they are not silently discarded from generation totals. All generated candidates
are unique in these one-region controls.

| Incline | Generated | In bounds / mechanically eligible / scored | Selected / accepted / surviving | Bounds failures | Selection failures | Better arrangement |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Bevel | 44 | 4 / 4 / 4 | 1 / 1 / 1 | 40 | 3 | 0 |
| Short plane | 44 | 8 / 8 / 8 | 1 / 1 / 1 | 36 | 4 | 3 |
| Longer plane | 44 | 10 / 10 / 10 | 1 / 1 / 1 | 34 | 2 | 7 |

Each in-bounds count also passes colour, material, protected volume, body,
stud, connector, support, dependency and cap gates. In respective **single-part**
arms the funnels are 4 -> 4 -> 1, 16 -> 4 -> 1 and 24 -> 2 -> 1 (generated ->
mechanically eligible/scored -> final survivor). JSON retains the full breakdown
by all orientations and IDs, including losing parts in the combined arm.

The flat A1 funnels are 44 -> 4 -> 0, 44 -> 8 -> 0 and 44 -> 10 -> 0;
every mechanically eligible candidate loses under the existing selection policy.
The final control run measured combined-arm incline times of 0.625,
1.500 and 1.438 s;
trial counts 4, 8 and 10; reservations 6,400, 24,832 and 29,184; failed-plan or
selection rollback counts 3, 4 and 2. Better-ranked alternatives were never
committed. Single-part times were 0.593, 0.609 and 0.297 s. These are local smoke
timings, not performance claims; final reproduction measurements are in JSON.

An additional `matchedHistoricalControls` record runs the actual unchanged V8.4
reconstruction pass in both arms before the optional adapter. It distinguishes
the rectangular installation controls above from competition after historical
stock has already fitted the surface. Both arms use the same original input,
region, evaluator, cap and work limits; historical results are independently
checked by the existing historical validator. Results are recorded separately
because new-part qualification does not license mixed interactions with old
nonrectangular stock.

The actual historical-path comparison is:

| Incline | Historical A0 final stock | A0 loss mm | A1 loss mm | New A1 survivors |
| --- | --- | ---: | ---: | --- |
| Bevel | 3 x 3024 | 2.471780 | 0.125021 | One 54200 |
| Short plane | 3022 + 3040b + 3004 | 1.442373 | 1.442373 | None: retained 3040b interaction unevaluated |
| Longer plane | 3021 + 4286 + 3622 | 1.941120 | 1.941120 | None: retained 4286 interaction unevaluated |

The historical pass makes 24, 44 and 44 attempts respectively and accepts zero,
one and one patch in both arms. The new bevel arm generates 44 candidates and
installs 54200; the other two enabled arms fail closed **before generation**,
preserving the historical result exactly. All flat historical controls retain
their rectangles with zero loss. Thus all three new parts have actual controlled
rectangular-baseline installations, but only 54200 currently installs after the
real historical pass. Mixed historical-stock validation is a concrete blocker,
not evidence that the other two parts won that competition.

## Negative controls

| Control | Observed rejection |
| --- | --- |
| No legal support | Four candidates reach support-unreachable; attempted column alternatives violate material permission |
| Retained body intersection | Continuous body collision |
| Protected volume | Four generated candidates reject protected volume, with no installed stock |
| Wrong mating plane | Body collision; no invented receiver exemption |
| Invalid orientation | Identity/pose gate |
| Unsupported counterpart (4286) | Unevaluated retained stock |
| Upper part on 54200 | No verified support path |
| Upper part through 3039 or 3298 roof | No verified support path |
| Specialised-to-specialised engagement | Stud-clearance rejection; no scoped pair exemption |
| Explicit 50950 admission | Admission raises before generation |
| Trial/candidate budget exhausted | Stops before trial; exact baseline retained |
| Part budget exhausted | Four primary candidates fail cap after mechanics; complete rollback |
| Flat replacement | Scored but rejected; exact baseline retained |
| Injected independent failure | Selected candidate rejects independent validation; complete rollback |

Additional regressions cover manufactured subset differences, positive-volume
fringe cells missed by centre sampling, protected plateau stud space, valid and
invalid support columns, retained attachments despite alternate grounding,
duplicate regions, anchor/orientation/region/deadline/input/validation-work limits,
scorer default parity and complete funnel reconciliation. Persisted negative
records distinguish hard-gate feasibility checks from full generated transactions.

## Preservation and verification

`artifacts/catalog-expansion/milestone-5a/before.json` reuses the portable M4A
snapshot of all 24 exact records/colours, ordered eligibility, frames, historical
mechanical/physical records and all 150 asset/DAT hashes. M2/M3A/M4A preservation
tests remain unchanged. `qualification-before.json` pins the complete unchanged
qualification module and evidence contract. `qualification-runtime.json` captures
all four qualified bodies, both occupancies and connectors at all quarter turns.
No geometry, source DAT, colour subset or eligibility changed.

Fresh pre-change V4 and V8.4 captures compared directly against M4A's
`current-v4`/`current-v84` outputs: 8 and 12 byte-identical artifact pairs.
Post-change scoped V8.4 matches all 12 pairs and post-change V4 matches all eight
pairs. Full-suite verification completed successfully; results follow.

| Check | Result |
| --- | --- |
| New focused regressions | 51 cases, all included in the final 136-case run |
| Final broader focused catalogue/mechanics/reconstruction set | 299 passed in 64.73 s; no failures |
| Final configuration/scoring cleanup regression | 57 passed in 21.45 s |
| Final support/termination boundaries, M4A and V8.4 regression | 136 passed in 24.79 s |
| Ruff | Passed |
| Ruff formatting | 324 files checked, passed |
| mypy app | 165 source files checked, passed |
| Local Docker build | Passed; access to Docker's lock required sandbox escalation |
| Full backend | 1143 passed, 45 skipped in 1683.98 s (28:03), zero failures |

The initial full suite stalled before its first result in the Windows sandbox,
matching M4A's documented event-loop limitation. It was interrupted and restarted
outside the sandbox; no assertion, event loop or application behavior was changed.
The completed command was `uv run --offline pytest -q -o faulthandler_timeout=180`.
Its diagnostic timer printed a stack in the existing high-part-count V4 solver
test; it did not interrupt or fail that test. The completed log is
`full-backend-approved.log`. The 45 skips are the existing 44 optional PostgreSQL
cases without `TEST_DATABASE_URL` and one Linux-procfs case on Windows; these
environment-specific checks remain unverified.
The full run started with the 45 new tests then present. Final review added six
isolated regressions rejecting floor-only specialised support and disconnected
new grounded islands, and preserving deadline/trial-limit diagnostics when a
previous best candidate is accepted. Those guards affect only the new adapter;
the final 136-case focused run covers all 51 new cases, the unchanged M4A contracts
and the shared V8.4 scorer. The 299-case broader run includes the first 49 cases.
Normal tests remain offline; no paid provider or production cloud call was made.
Frontend checks are inapplicable because no frontend/public output contract changed.

## Artifacts and reproduction

Artifacts live only under the ignored `artifacts/catalog-expansion/milestone-5a/`
directory. Existing evidence/benchmarks were not overwritten. The runner refuses
to reuse an output directory. `inspection-final-verified/results.json` contains target
triangles, all five arms per fixture, all candidate geometry/constraint/funnel
records, negatives, actual final poses and historical-path controls. Its six PNGs
show ideal target, rectangular baseline, accepted authentic final geometry and a
labelled proposal; orange outlines identify the selected region and green points
the nominal interfaces. A proposal panel never represents an accepted placement.
Blue is neutral inspection shading; requested manufactured colours are recorded
separately in JSON.
Collision/support outcomes and full rejection funnels are in JSON.

From `backend/`, with the existing uv environment:

```text
uv run --offline python -m scripts.run_catalogue_milestone_5a --output-dir ../artifacts/catalog-expansion/milestone-5a/new-run
uv run --offline pytest -q tests/test_specialised_reconstruction.py tests/test_specialised_qualification.py tests/test_v84_reconstruction.py
uv run --offline ruff check .
uv run --offline ruff format --check .
uv run --offline mypy app
uv run --offline pytest -q
```

On this Windows sandbox, `UV_CACHE_DIR` was set to `backend/.uv-cache` to avoid
the unwritable default cache. Artifact parity uses unchanged
`scripts/capture_catalogue_parity.py` with `--backend-root .`, `--scope v4` or
`v84`, fresh `--output-dir`, and `--compare-dir` pointing to M4A's corresponding
current capture. All captures retain their original directories.

The offline PNG exporter uses existing authentic assets and reviewed upright
`placement_triangles_mm` transforms. No public GLB/BOM/frontend compatibility is
implied; no rectangular mesh substitution is made for accepted specialised parts.

## Remaining blockers and Milestone 6A

There is an actual installed specialised part for every admitted identity under
the unchanged local selection policy. These controlled successes establish
functionality only. They do not establish principal-model generalisation or an
advantage over already fitted historical specialised stock.

Milestone 6A should freeze held-out analytic regions and calibrate ranking among
already feasible candidates using the existing evaluator first. Examine tie
behavior, lost silhouettes and conservative-versus-authentic roof differences,
with fixed scale, colours, cap, region seeds and work. Review mixed historical
nonrectangular interactions independently before allowing them. Extend beyond
one transaction only with a reviewed compatible rebuilt index and dependency
checks; do not feed these `visual_only` outputs into historical fitters.

Exact variant/mould-colour compatibility, support strength, stability and physical
insertion remain unresolved. 50950 requires independent current receiver evidence.
No private principal-model benchmark was run without original inputs/frozen
contracts. No new dependency, identity, initial-packing change, commit, push,
merge or deployment was made.
