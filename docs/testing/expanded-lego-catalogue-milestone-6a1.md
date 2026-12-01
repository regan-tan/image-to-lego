# Catalogue Milestone 6A.1: mixed historical and specialised stock

Implemented and locally verified on `feature/expanded-lego-catalog`.
This is an explicit offline experiment, not production admission or a physical
buildability certification. No M6A.2 scalability or ranking change is included.

## Change and scope

Changed files:

| File | Responsibility |
| --- | --- |
| `backend/app/conversion/mixed_stock_qualification.py` | Separate conservative continuous bodies and scoped interfaces for 3040b/4286; independent full-assembly validation |
| `backend/app/conversion/specialised_reconstruction.py` | Explicit `mixed_stock=False` default; select compatibility checks only when enabled; restrict historical removal to fully covered owners |
| `backend/scripts/run_catalogue_milestone_6a1.py` | Reproduce original historical/rectangular controls, mixed fixtures and authored visual audit in fresh directories |
| `backend/tests/test_mixed_stock_qualification.py` | Source-derived geometric expectations, admission, collision, support, clearance, dependencies, owner replacement and rollback |
| `README.md` | Truthful experimental status link |
| `docs/architecture/expanded-lego-catalogue-plan.md` | Current experimental boundary |
| This report | Contracts, results, limitations and M6A.2 recommendation |

No authentic asset, DAT, catalogue record, manufactured colour combination,
production consumer, shared historical geometry/mechanics/scorer, initial
packing, V8.19, manifest or lockfile was changed. New identities remain admitted
only by the existing M5A `Admission` set. 50950 remains excluded. No dependency,
commit, push, merge, deployment or paid/production service call was introduced.

## Baseline preservation

Before behavioral edits, the actual local M5A
`inspection-final-verified/results.json` was inspected: **all six fixtures have
matchedHistoricalControls**, including actual historical placements. Reproduction
of missing controls was therefore unnecessary. The full JSON was copied to
`artifacts/catalog-expansion/milestone-6a1/m5a-results-preserved.json`; the exact
M5A adapter source was also copied to `m5a_reconstruction.py`.
`baseline-hashes.json` pins the adapter, qualification module and evidence JSON;
`m5a-invariants.json` preserves the prior portable catalogue/colour/frame,
historical physical/mechanical, ordered eligibility and asset/source snapshot.
Existing evidence was not replaced.

The unchanged M4A snapshot tests verify all 24 records, 15 production identities,
15 V8.3 identities, 18 V8.4 identities, exact order, colours, source frames,
physical/mechanical records and **all 150 hashes (24 assets + 126 DATs)**.
M4A qualification source/evidence and M5A generation, limits, scoring thresholds,
retile policy, dependency checks and rollback remain unchanged by default.
Final replay comparisons check every M5A experimental-record field except
runtime, plus original rectangular metrics and historical controls.

## Diagnosis: distinct rejection categories

M5A `reconstruct` rejects any baseline identity outside `COUNTERPART_IDS`
before iterating region seeds. `validate_trial` repeats the rectangular/new-stock
identity gate, and M4A qualification independently rejects historical counterparts.
Thus 3040b/4286 rejected **even spatially unrelated** candidates; no candidate
generation or scoring occurred. This was an admission/representation boundary,
not proof of a connector problem for every historical part.

| Situation | M6A.1 decision |
| --- | --- |
| Distant reviewed historical body | Evaluate whole assembly; presence alone is not a rejection |
| Nearby/touching bodies | Continuous positive-volume SAT, then stud clearance; touching alone supplies no attachment |
| Continuous overlap, including below occupancy resolution | Reject; centre samples never authorize clearance |
| Existing historical-to-rectangular attachment | Preserve exact upright metadata/contact scope, independently check body and stud clearance |
| New historical-to-rectangular attachment | Only the same reviewed historical counterpart scope; no general family promotion |
| Historical/new or new/new specialised mating | Prohibited in either direction, even at an exact stud/receiver coordinate |
| Existing historical specialised-to-specialised attachment | Still blocked in this adapter; historical matching alone does not prove conservative clearance |
| Local historical owner fully covered by primary envelope | Eligible for complete dependency/support/material/protection validation and unchanged selection |
| Partial historical owner removal | Reject before retile: historical whole-envelope retiling does not establish safe remaining physical coverage |
| Unknown or unresolved representation | Fail closed before generating candidates |

## Independently reviewed compatibility contract

Canonical units are 8 mm/stud horizontally and 3.2 mm/plate vertically; upright
quarter turns use the established local transform, then placement translation.
Tests derive the literal sloped face from each authored root DAT and transform
its vertices independently for all four turns. No origin comes from mesh minima.

| Identity | Exact source/frame | Continuous closed body in local XZ; extruded width | Interfaces and scope |
| --- | --- | --- | --- |
| 3040b | `parts/3040b.dat`, subfile `s/3040s01.dat`; raw origin maps to `(1.5,.5,3)`, longitudinal raw Z | Bottom 0, roof `(0,.5) → (1,3) → (2,3)`, width 1 | Existing V8.4 receivers `(.5,.5,0),(1.5,.5,0)`; plateau male `(1.5,.5,3)`; rectangular counterparts only |
| 4286 | `parts/4286.dat`, subfile `s/4286s01.dat`; raw origin maps to `(2.5,.5,3)`, longitudinal raw Z | Bottom 0, roof `(0,.5) → (2,3) → (3,3)`, width 1 | Existing curated receivers `(.5,.5,0),(1.5,.5,0),(2.5,.5,0)`; male `(2.5,.5,3)`; rectangular counterparts only |
| 11477 | Historical frame origin `(1,.5,0)` and six-facet curved approximation | Not qualified by this adapter | Historical low-row implementation is not automatic continuous-body qualification |
| 15068 | Historical source origin `(1,1,2)` and profile along Y; general proxy runs along X | Not qualified by this adapter | Coordinate/proxy disagreement and decimal curved-roof reconciliation remain unresolved |

Both supported bodies fill hollow mould recesses conservatively and exclude
studs from body volume. Two closed convex longitudinal prisms provide continuous
collision components. Studs use conservative 2.4 mm-radius bounding boxes, height
1.6 mm. A clearance exception requires the **specific intruding stud** to match a
reviewed receiver on that exact other placement, and the pair must be an allowed
nominal contact. One valid pair does not exempt another stud or another placement.

3040b's authored roof is explicit in its root face; its top stud is in the source
subfile. Independent receiver corroboration is the LDCad female snap entries at
raw `(0,24,0)` and `(0,24,-20)`, which map to the two stated bottom receivers.
The existing [V8.4 review](geometry-first-v84-results.md) identifies that evidence.
The [LDCad source](https://raw.githubusercontent.com/RolandMelkert/LDCadShadowLibrary/main/parts/s/3040s01.dat)
was additionally inspected during this milestone; its two female records agree.
4286 reuses the existing project-curated contract and pinned independent evidence
described in [mechanical metadata](../architecture/mechanical-connector-metadata.md).
The pinned remote 4286 URL could not be fetched during this run; no new external
qualification or changed receiver claim is made from that failed fetch.
Neither community metadata nor source triangles certify clutch, mould/colour
compatibility, strength, stability, insertion feasibility or assembly order.

Historical consumers remain intact: V8.4 uses its original profiles, coarse
centre/positive masks and reserved envelopes; general `physical_geometry` retains
its different 4286 roof `min(3,x+.5)` and 15068 proxy. The compatibility adapter
does not substitute either approximation for the reviewed continuous body.
For historical baseline permission/protection, the experimental gate conservatively
checks the entire envelope at microcell resolution; this can reject empty space
above a slope. It never uses centre occupancy to permit a collision or removal.
New-part permission still uses M4A positive-volume microcells, including fringe
cells missed by centre sampling. Protected stud boxes are checked separately.

## Coexistence, removal and whole-assembly validation

`mixed_stock=True` is required in addition to per-part M5A admission. It does not
enable a historical fitter to consume the returned `visual_only` assembly.
Separated or boundary-touching slopes may coexist while independently attached
to rectangular stock. Neither closeness nor a matching specialised pair supplies
a new mechanical path. Unknown curved stock still stops the whole invocation.

All trial bodies, including retained/retained pairs, undergo continuous checks;
all studs are checked against every other body. Grounding is rebuilt in bottom-up
order through allowed exact contacts. New specialised parts still need a rectangular
support path and cannot be grounded by simply placing them on the floor. Lost
direct retained attachment directions, component splits, disconnected replacement
paths, material/protected intrusion and cap overflow reject the complete trial.
Independent final validation rebuilds body, stud and grounding checks for the
entire selected output. The input owners, links, lineage, placements and next ID
are never mutated, including after injected independent rejection.

Owner removal remains bounded by the original removal count and foundation guard.
A historical owner is considered only when the proposed primary fully contains
its reserved envelope. That eliminates historical remnant retiling; its exact body
and interfaces are reviewed, and all lost retained dependencies must be replaced.
In the matched 3039 case the removed owners are 3040b plus the adjacent 3004; in
the 3298 case they are 4286 plus 3622. Each complete replacement independently
reconnects the original rectangular foundation. Partial coverage and removing a
plateau owner that supplies a retained bridge are rejected. This is restricted
whole-owner replacement, not general historical geometry removal or repair.

## Matched historical replay

`verified-replay/results.json` stores targets, source-frame cameras, seeds, actual
historical output, H0/H1/H2 final poses, per-pose rejection funnels, loss numerators
and denominators, silhouettes, dependencies, constraints, reservations and runtime.
H0 runs historical V8.4 alone; H1 follows it with unchanged default M5A behavior;
H2 enables only mixed-stock compatibility. All arms use the original synthetic
target, input assembly, seed, black requested colour, physical scale, cap 12 and
unchanged work limits/objective. Historical pass output is reused identically
between arms; its incidental light-grey historical replacement colours are kept.

| Incline | H0 loss mm | H1 loss mm | H2 loss mm | H2 final placements: `(x,y,z; turn; colour)` |
| --- | ---: | ---: | ---: | --- |
| 54200 | 2.471780 | .125021 | .125021 | 3024 `(0,0,0;0;black)`, 54200 `(0,0,1;0;black)` |
| 3039 | 1.442373 | 1.442373 | 9.29e-17 | 3022 `(0,0,0;0;black)`, 3039 `(0,0,1;0;black)` |
| 3298 | 1.941120 | 1.941120 | 1.93e-16 | 3021 `(0,0,0;0;black)`, 3298 `(0,0,1;0;black)` |

All corresponding flat controls retain the original rectangular assemblies at
zero nominal-body loss, with no accepted specialised part. Original rectangular
M5A incline controls and candidate results are preserved exactly, excluding time.

Each H2 incline generates 4 cheese, 16 3039 and 24 3298 poses; bounds/owner gates
then reduce the eligible set. H1 stops before generation in the 3039/3298 incline
arms. H2 scores respectively 4 cheese, 4 3039 and 2 3298 poses, and selects and
accepts one turn-0 replacement. Thus the improvement is access to previously
blocked valid candidates under the **same scorer**, not ranking calibration.
Reservations are respectively 6400, 6400 and 3200 pair visits; each terminates
`single transaction accepted`. All new final assemblies pass complete constraints,
with zero nominal collisions, clearance/protection violations, unsupported or
unevaluated placements, one connected component and zero lost retained directions.
Historical controls' original validator did not certify stud clearance; the report
adds a separately labelled M6A.1 audit, without changing that historical claim.

Eight independent mixed fixtures cover retained 3040b/4286 in every upright
quarter turn. Each generates, scores and accepts 54200 with the historical slope
still present and its rectangular attachment preserved. This separately proves
coexistence; the original historical inclines demonstrate owner replacement.

## Exact matched replay metrics

Numerators are mm-rays; denominators count the union of source and assembly visible rays. Runtime measures only the experimental reconstruction invocation, excluding this offline authored audit.

| Fixture / arm | Loss numerator / rays | Missing / excess pixels | Generated / scored / accepted | Reservations | Seconds |
| --- | ---: | ---: | --- | ---: | ---: |
| 54200-incline / H0 | 135097.6 / 54656 | 0 / 5246 | 0 / 0 / 0 | 0 | 0.000 |
| 54200-incline / H1 | 6177.2938 / 49410 | 384 / 0 | 44 / 4 / 1 | 6400 | 0.766 |
| 54200-incline / H2 | 6177.2938 / 49410 | 384 / 0 | 44 / 4 / 1 | 6400 | 0.813 |
| 54200-flat / H0 | 0 / 54656 | 0 / 0 | 0 / 0 / 0 | 0 | 0.000 |
| 54200-flat / H1 | 0 / 54656 | 0 / 0 | 44 / 4 / 0 | 6400 | 0.593 |
| 54200-flat / H2 | 0 / 54656 | 0 / 0 | 44 / 4 / 0 | 6400 | 0.609 |
| 3039-incline / H0 | 76249.6 / 52864 | 0 / 3192 | 0 / 0 / 0 | 0 | 0.000 |
| 3039-incline / H1 | 76249.6 / 52864 | 0 / 3192 | 0 / 0 / 0 | 0 | 0.000 |
| 3039-incline / H2 | 4.61553712e-12 / 49672 | 0 / 0 | 44 / 4 / 1 | 6400 | 0.671 |
| 3039-flat / H0 | 0 / 52864 | 0 / 0 | 0 / 0 / 0 | 0 | 0.000 |
| 3039-flat / H1 | 0 / 52864 | 0 / 0 | 44 / 8 / 0 | 24832 | 1.375 |
| 3039-flat / H2 | 0 / 52864 | 0 / 0 | 44 / 8 / 0 | 24832 | 1.438 |
| 3298-incline / H0 | 81309.6464 / 41888 | 0 / 2812 | 0 / 0 / 0 | 0 | 0.000 |
| 3298-incline / H1 | 81309.6464 / 41888 | 0 / 2812 | 0 / 0 / 0 | 0 | 0.000 |
| 3298-incline / H2 | 7.54614427e-12 / 39076 | 0 / 0 | 44 / 2 / 1 | 3200 | 0.328 |
| 3298-flat / H0 | 0 / 41888 | 0 / 0 | 0 / 0 / 0 | 0 | 0.000 |
| 3298-flat / H1 | 0 / 41888 | 0 / 0 | 44 / 10 / 0 | 29184 | 1.516 |
| 3298-flat / H2 | 0 / 41888 | 0 / 0 | 44 / 10 / 0 | 29184 | 1.437 |

All six H0/H1 final assemblies retain their exact earlier inventories. H0 and H1 differ only for the cheese incline; H1 stops at the admission gate for the two historical-slope inclines. Flat H1/H2 runs terminate `regions exhausted` with no selection. Each H2 final audit has one component, zero collisions, zero unsupported/unevaluated placements and no complete constraint failure. Detailed dependency edge changes and per-identity failure reasons remain in JSON.

## Authored geometry audit

Authentic LDraw-derived assets are loaded for every baseline and proposal using
the existing `placement_triangles_mm` transform and the identical original ideal
target/cameras. No mesh is replaced by a box. Measurements include studs and
authored hollow details, unlike nominal body scoring. These measurements do not
participate in candidate selection. Scored proposals are audited with their actual
retained stock and rectangular support, not isolated slope renders.

| Incline | Authored H0/H1 historical loss mm | Authored accepted H2 loss mm | Nominal H2 missing/excess | Authored H2 missing/excess |
| --- | ---: | ---: | --- | --- |
| 54200 | H0 3.543400; H1 .239958 | .239958 | 384 / 0 | 692 / 0 |
| 3039 | 2.296419 | .744834 | 0 / 0 | 0 / 2244 |
| 3298 | 2.772881 | .741351 | 0 / 0 | 0 / 1818 |

3039/3298 near-zero nominal losses **do not** survive authored evaluation.
Authored improvement remains positive on these synthetic controls, but protruding
studs and actual mould geometry disagree with the ideal stud-free target.
The 54200 roof is rounded and flattened, ending at 1.95 plates rather than the
target's ideal 2 plates. The nominal upper projection fills transverse corner
rounding and already misses 384 pixels; the authentic roof misses 692. Thus the
384 pixels are not explained by missing fitter admission. New missing pixels
are consistent with omitted corner rounding in the conservative projection;
the authored missing counts are 54 front, 54 rear, 292 on each side, and zero top. Per-view counts are retained in JSON. This is measurement disagreement, not
evidence that a forbidden alternative should have been selected.

No ranking reversal was observed among the scored incline proposals: in all three fixtures the selected proposal also has the lowest authored visual loss of the scored set. All flat proposals have worse authored loss than the retained baseline. This is a bounded fixture finding, not a general ranking guarantee.

The audit also records authentic measurements for every scored proposal to expose
selection/fidelity disagreements. A whole-assembly visible-ray mean and the
selection policy's changed-ray gain have different denominators; they must not
be treated as interchangeable ranking objectives. There is no new stud-stripped
authentic body classifier here, so the independent audit cannot attribute every
pixel to roof rounding versus studs/cavities. Nominal and complete authored
geometry are the two explicit policies; no unrelated evaluator was invented.

## Regression verification

| Final check | Result |
| --- | --- |
| Broad focused regression, after final app/test changes | **372 passed in 87.54 s**, zero failures/skips |
| New mixed fixture cases | **40 passed in 17.11 s**, separately recorded with test names |
| Ruff | Passed |
| Formatting | Passed, 327 files |
| Strict mypy | Passed, 166 app source files |
| Docker | Build completed; resulting local image independently inspected |
| Asset/source hashes | All 150 preserved |
| Exact artifact parity | Eight V4 and twelve scoped V8.4 pairs, before/after and against M5A |
| M5A defaults | Exact original H0/H1 records, rectangular candidate records and metrics, excluding runtime |
| Full backend suite | Deferred; isolated experimental seam only |


Focused scope includes all M4A/M5A contracts, all new mixed-stock regressions,
V8.3/V8.4 reconstruction, catalogue/source/colour invariants, physical geometry,
coordinate and connector evidence, mechanical matching, buildability and original
catalogue silhouette/pipeline tests. Results and final runtime are recorded in
`regression-final.log`, `mixed-fixtures-final.log` and `validation-summary.json`. The earlier 366-case run is also retained in `focused-final.log`; the final mixed-only run has 40 passing cases, including additional quarter-turn collision tests.

Fresh `before-v4`/`after-v4` and `before-v84`/`after-v84` directories compare exact
bytes against each other and M5A's preserved captures: eight V4 and twelve scoped
V8.4 artifact pairs. `preservation-final.json` records all 150 hash checks and
original H0/H1/rectangular field comparisons. No assertion was weakened.

Ruff, formatting and strict mypy are run over the backend. Local Docker validation
uses the existing image build; sandbox access to Docker's cache lock requires
escalation, as in M5A. No frontend/public API/container configuration changed.

The full backend suite is **deferred**, not claimed as passed: changes remain
entirely within the explicit experimental seam and offline runner/tests; shared
historical geometry, collision/mechanical consumers and reconstruction/scoring
modules are unchanged. The previous 1143-pass/45-skip result is M5A evidence only.
Frontend checks are inapplicable. Normal tests are deterministic and offline.

## Scalability audit and M6A.2 recommendation

No limit was raised. Assemblies remain capped at 128 input parts and one accepted
transaction. The original 100,000 pair-reservation budget and 30-second deadline
remain. They can constrain search before the part cap; changing a limit is not
a scalability improvement.

* The existing dense `owners` grid indexes whole envelopes and supports local
  candidate owner queries and padded neighbor scans. It is not a continuous-body
  spatial index; overlapping reservations cannot represent multiple occupants.
* Candidate lookup is local, but trial validation scans every body pair and each
  stud against every body. With bounded facets/studs this is O(N²); SAT also builds
  face-normal and cross-edge axes. Coordinates/prisms are rebuilt repeatedly.
* Dependency/contact graphs and retained component checks are reconstructed
  globally. Their pair scans are quadratic, with another independent full scan
  before acceptance. Retained dependency searches additionally visit removed
  owners and additions. There is no incremental dependency graph.
* Reservation is `64 * (baseline + retained + added)²` per plan. It is a conservative
  work reservation, not a measured SAT invocation count. Baseline qualification
  and accepted final checks also consume wall time outside individual plan charges;
  the deadline cannot preempt a running narrow-phase/validation/raster operation.
* Scoring uses existing ray crops and owner-grid slabs to recover occluded retained
  bodies. Runtime depends on views, raster size, triangle count and cropped area.
* Historical indexes are immutable throughout this experiment. No compatible
  specialised `AssemblyIndex` rebuild exists after acceptance, so simply invoking
  another transaction through the old index would use stale owners/dependencies.
* Runtime candidates retain pose, owner IDs, support and counters, not full body
  arrays. `Candidate.record()` materializes prisms, triangles, microcells and studs
  for inspection; serializing all K candidates costs O(K * geometry/occupancy),
  with additional raster buffers for audit. The new authored audit similarly
  loads full meshes; these are offline artifacts, not a scalable search cache.

For M6A.2, first profile pair checks, transformed-body construction, graph rebuild,
ray scoring and serialization separately at fixed fixtures and limits. Then
introduce one explicit compatible assembly index for the already reviewed parts:
stable owner IDs, conservative spatial buckets permitting multiple envelope owners,
cached immutable transformed bodies/interfaces, and exact attachment edges.
Use expanded body-and-stud AABBs for broad phase and existing SAT for narrow
phase; preserve nonlocal component paths through an explicit boundary graph.
Validate the frozen baseline once and each proposed delta locally, while keeping
independent complete validation at transaction boundaries as the correctness
oracle. Rebuild/update owners, dependencies and source-evidence ray state only
after an atomic accepted transaction; ensure failed updates restore every field.
Keep replay/parity fixtures and add equivalence checks between incremental and
full validation before allowing multiple iterations or larger assemblies.
Bound diagnostic geometry serialization separately from search. This is a plan,
not an implemented cache, index, concurrency scheme or scalability claim.

## Reproduction

From `backend/`, use the existing uv environment; on this sandbox set
`UV_CACHE_DIR` to `backend/.uv-cache` if the default cache is inaccessible.

```text
uv run --offline python -m scripts.run_catalogue_milestone_6a1 --output-dir ../artifacts/catalog-expansion/milestone-6a1/new-replay
uv run --offline pytest -q tests/test_mixed_stock_qualification.py tests/test_specialised_reconstruction.py tests/test_specialised_qualification.py tests/test_v84_reconstruction.py
uv run --offline ruff check .
uv run --offline ruff format --check .
uv run --offline mypy app
uv run --offline python -m scripts.capture_catalogue_parity --backend-root . --scope v4 --output-dir ../artifacts/catalog-expansion/milestone-6a1/new-v4 --compare-dir ../artifacts/catalog-expansion/milestone-6a1/before-v4
uv run --offline python -m scripts.capture_catalogue_parity --backend-root . --scope v84 --output-dir ../artifacts/catalog-expansion/milestone-6a1/new-v84 --compare-dir ../artifacts/catalog-expansion/milestone-6a1/before-v84
```

Run `docker build -t image-to-lego-api:local backend` from the repository root.
Ignored evidence stays under `artifacts/catalog-expansion/milestone-6a1/`.
The unrelated pre-existing untracked file is preserved.
