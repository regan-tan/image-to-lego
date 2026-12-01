# Catalogue Milestone 6A.C: bounded curved-stock compatibility

Implemented and locally verified on `feature/expanded-lego-catalog`. **11477 is
qualified for retained nominal mixed-stock compatibility. 15068 and 50950 remain
deferred.** This is an offline compatibility result, not production admission,
strength, stability, insertion feasibility or complete buildability evidence.
The real-model pilot is prepared and has not been executed.

## Changed files

| File | Purpose |
| --- | --- |
| `backend/app/conversion/mixed_stock_qualification.py` | Separate authored-decimal 11477 body, curved permission envelope and scoped historical receiver |
| `backend/app/conversion/experimental_assembly.py` | Recognize qualified retained curve, include decimal roof fringe, prohibit curved-owner removal |
| `backend/app/conversion/iterative_reconstruction.py` | Recognize compatibility scope and reject curved-owner removal before retiling |
| `backend/app/conversion/specialised_reconstruction.py` | Extend explicit mixed-stock exhaustive checks with the same identity/permission/removal rules |
| `backend/scripts/run_catalogue_milestone_6ac.py` | Reproducible analytic C0/C1 controls with exclusive output creation |
| `backend/tests/test_curved_stock_qualification.py` | Source/frame, body, receiver, oracle, protection, dependency and transaction regressions |
| `backend/tests/test_mixed_stock_qualification.py`, `backend/tests/test_iterative_reconstruction.py` | Move 11477 out of superseded exclusion cases; its new positive and negative contract is tested separately; other excluded identities remain negative cases |
| `part_geometry/milestone-6ac-qualification.json` | Curated per-part decisions, exact source/asset hashes and independently retrieved evidence pins |
| `README.md`, `docs/architecture/expanded-lego-catalogue-plan.md` | Current experimental status |
| This report | Scope, measured results, limitations and diagnostic protocol |

No authentic asset, historical DAT, central catalogue record, colour subset,
historical eligibility, production fitter, scoring objective, tie order,
threshold, initial-packing code, V8.19 code, dependency or default budget changed.
The existing explicit new-part Admission set remains 54200/3039/3298.

## Baseline and evidence preservation

All local evidence is under `artifacts/catalog-expansion/milestone-6ac/`.
`baseline-manifest.json` pins 508 pre-change source, test, geometry and document
files. `c0/backend/` preserves the actual corrected M6A.2b app and runner tree,
not the earlier pre-optimization P0. `frozen-5a-hashes.json`,
`frozen-6a1-hashes.json`, `frozen-6a2-hashes.json` and
`frozen-6a2b-hashes.json` pin existing JSON evidence without overwriting it.
The pre-existing unrelated untracked file is untouched.

Preservation tests and `final-preservation.json` verify all **150** geometry/source
hashes (24 authentic assets, 126 DATs), all 24 records and manufactured colour
subsets, ordered 15-part production and V8.3 eligibility, and ordered 18-part
expanded V8.4 eligibility. M4A qualification code/evidence remains unchanged.
Historical profiles, general physical proxies, coordinate frames and mechanics
resolvers remain unchanged. Existing M6A.2/M6A.2b evidence remains frozen.

## Reviewed geometry and mechanical decisions

### 11477: qualified retained stock

The exact roots are `parts/11477.dat` (2013-01) and `parts/s/11477s01.dat`
(2023-01), including their checked-in primitive closure. LDraw origin maps to
`(1,.5,0)`; raw Z becomes canonical X. Dimensions are 2 by 1 studs by 2 plates.
The roof runs from the low X toe to the high X end. No upward studs exist.

The new body uses the seven literal decimal boundary points of
`p/48/1-8cyli.dat` transformed by the authored root matrix. It does not reuse
V8.4's ideal trigonometric six-facet approximation as a collision contract.
The longitudinal coordinates are `2-2*cosine+2*sine`; heights are
`(28.9719*(cosine+sine)-24.972)/8`. The toe fills the tiny source gap to .5
plates. The existing named 0.000002-plate roof pad covers decimal asset rounding.
The source roof reaches 2.000008 plates; the conservative roof reaches
2.0000096225. Neither the source nor body is clipped or rescaled to height 2.

Seven closed convex prisms result after splitting at X=1. The underside is 0
for X<1 and 1 for X>=1. Hollow clutch recesses are filled. Continuous SAT tests
the union, including subcell intersections; touching is separation. The top
decimal fringe is included in broad-phase bounds and positive-volume occupancy.
Permission/protection conservatively reserves the entire microcell envelope,
including the fringe. This can reject nominally empty space above the curve; it
cannot authorize clearance. Centre occupancy remains diagnostic.

Independent evidence is the LDCad shadow subpart record at commit
`9b1131fb1991f8c0bfc072325e4e12f6271aba35`:
[11477 shadow](https://raw.githubusercontent.com/RolandMelkert/LDCadShadowLibrary/9b1131fb1991f8c0bfc072325e4e12f6271aba35/parts/s/11477s01.dat).
Its round female radius-6, length-4 low-row entry at raw `(0,0,-10)` maps to
`(.5,.5,0)`, corroborating the existing historical rectangular contact. The
independent [standard stud record](https://raw.githubusercontent.com/RolandMelkert/LDCadShadowLibrary/9b1131fb1991f8c0bfc072325e4e12f6271aba35/p/stud.dat)
uses the corresponding round section. The shadow's other entry maps to
`(1.5,.5,1)` but is **not enabled**: this milestone carries forward only the
existing low-row scope. Entry plane, dimensions and underside were cross-checked
against the selected authored subpart, rather than inferred from a cavity.

Interfaces reuse the existing connector types, quarter-turn operation order,
exact mating-plane matcher and historical rectangular counterpart scope:
`3001 3002 3003 3010 3622 3020 3021 3004 3022 3710 3005 3623 3023 3024`.
An exemption belongs to the particular matching stud and receiver on that pair;
another valid contact cannot exempt a different intruding stud.

### 15068: direction resolved, compatibility deferred

The selected root is 2014-01; subpart `s/15068s01.dat` is 2022-04. The frame
maps raw origin to `(1,1,2)` with raw X mapped to canonical X. The source's
longitudinal raw Z therefore maps to **canonical Y**, despite the square 2 by 2
footprint. Source vertices at Y=0 have maximum height .5; at Y=2 the roof reaches
2.000008. V8.4's Y-directed profile agrees with this direction. The general
physical proxy is an X-directed ideal quarter-cylinder with a different bottom
and toe. It is not interchangeable with the source-grounded stepped roof.
Neither representation, the visual asset nor historical fitting was changed.

The pinned independent
[15068 shadow](https://raw.githubusercontent.com/RolandMelkert/LDCadShadowLibrary/9b1131fb1991f8c0bfc072325e4e12f6271aba35/parts/s/15068s01.dat)
places nominal low-row entries at `(.5,.5,0)` and `(1.5,.5,0)`, plus a raised
row. However, these entries use **square** sections, while the standard stud
record uses a round section. The retrieved
[LDCad syntax](https://www.melkert.net/LDCad/tech/meta) identifies the section
types and inward direction but does not itself establish this cross-section
mating contract or exact updated mould applicability. This bounded review does
not promote that evidence to the nominal receiver type. No compatible continuous
body or receiver is admitted. Historical V8.4 behavior stays intact, and both
experimental compatibility adapters reject 15068.

### 50950: receiver qualification deferred

The authentic 2026-06 root/subpart, M4A stepped conservative body and original
qualification contracts are unchanged. Its raised underside starts at X=2,
Z=1. The corrected source explicitly adds `ridgea.dat` and `ridges.dat` under
the low rows; the authored ridge and cavity geometry cannot be replaced by
empty-space reasoning about the filled nominal body.

The pinned [50950 shadow](https://raw.githubusercontent.com/RolandMelkert/LDCadShadowLibrary/9b1131fb1991f8c0bfc072325e4e12f6271aba35/parts/50950.dat)
still contains the 2014 square-section entries corresponding to
`(.5,.5,0)`, `(1.5,.5,0)` and `(2.5,.5,1)`. The current `main` record was also
retrieved: its SHA-256 is the same
`23788775a3be79b0f4983e02390da066eddaae72a7586b2bd8109a4c0bf99559`.
No updated independent ridge-clearance or square-to-round stud qualification was
found in this bounded retrieval. The GitHub current-head API request failed
certificate verification; no unverified current commit is claimed. Missing
root-level shadows for 11477/15068 returned 404; their actual subpart records
were retrieved successfully.

The empty raised underside can clear a stud without mechanically receiving it.
Tests explicitly distinguish these cases and reject raised-plane support with
no reviewed receiver. No upper studs, candidate generation, fitting admission or
mixed-stock coexistence is inferred. 50950 stays blocked.

### Provenance, licences and limits

`part_geometry/milestone-6ac-qualification.json` records exact URLs, retrieval
date **2026-12-01**, SHA-256 values, selected source/asset hashes and decisions.
Raw evidence and licence are retained only in local ignored `evidence/`.
Attribution: LDCad Shadow Library / Roland Melkert, CC BY-SA 4.0. Original LDraw
CC BY 4.0 authorship/licence notices remain untouched. Curated factual receiver
coordinates are checked in; no imported shadow implementation or new loader is
introduced. Syntax HTML is retained locally, not redistributed in source.

Community nominal records do not prove exact mould availability in every
manufactured colour. Identity-level colour subsets are unchanged. No measured
clutch, strength, stability, insertion path or assembly-order claim is made.

## Supported interactions and correctness

11477 may remain spatially separated from or touch reviewed stock while retaining
its existing rectangular support. Presence, touching, contact and owner removal
are separate decisions. Every body, stud clearance and exact support path must
validate. New and pre-existing specialised-to-specialised mating remain blocked.
Curved-owner removal remains prohibited even when a primary covers its whole
envelope. Straight-owner whole-coverage rules remain unchanged. Unknown
identities, sideways/inverted/fractional poses and unreviewed receivers fail closed.

Tests cover literal source transforms at all four upright turns, authored vertices
and triangle-interior samples, the roof and stepped underside, centre/positive
occupancy and the roof fringe, continuous touching/separation/subcell overlap,
rectangular contacts, wrong heights/locations, exact-pair exemptions, specialised
mating, body/stud protection, material permission, retained support, nonlocal
support loss, owner-removal refusal and full independent rejection rollback.
Inspection exports are `11477-inspection.json` (continuous components,
interfaces, occupancy and all turns) and `11477-profile.svg`.

The new retained-curve feasibility matrix has **48/48** agreement among the
original exhaustive trial checker, incremental proposals and independently
rebuilt sweep validation. It supplements the existing 100-case feasibility
matrix and original replacement/dependency tests. The extended all-stock
physical-interaction discovery audit covers **160 poses**, **12,720 pairs** and
**7,112 physical interactions**. Hash and sweep discovery miss zero interactions.
All **126,708** optimized SAT decisions equal the unchanged original SAT function.
No SAT rule, clearance exemption, work bound or independent validator was weakened.

## Analytic mixed-stock reconstruction

The compact workload has **54 starting placements** on a connected rectangular
plate raft, retained 4286 and 11477, a retained upper plate dependent on 4286,
three independent ideal incline/bevel regions and protected empty space.
Targets are analytic boxes and profiles, not copied LEGO meshes. Both arms use
the same starting poses, black colour, 8 mm/stud, 3.2 mm/plate, 54-part cap,
three seeds, five fixed 160-pixel orthographic views and original default budgets.
`reviewed-c0.json` and `final-c1.json` record input, camera/source-depth,
implementation, permission and settings pins. Earlier exploratory records remain
separate; workload geometry was not changed to force the accepted results.

| Outcome | Corrected M6A.2b C0 | Curved-compatible C1 |
| --- | --- | --- |
| Baseline validation | Unevaluated retained stock; blocked before search | Passed |
| Generated / mechanically eligible / scored | 0 / 0 / 0 | 396 / 168 / 162 |
| Accepted transactions | 0 | 3 |
| Final placements | Original 54 | 53 |
| Stop | Baseline incompatibility | Regions exhausted |
| Continuous body / stud-clearance violations | Unevaluated | 0 / 0 |
| Unsupported / unevaluated final placements | Unevaluated baseline | 0 / 0 |
| Lost retained support/dependency paths | No transaction | 0 |

Six eligible cycle/duplicate proposals are excluded before scoring. Failures
also include bounds (128), part cap (64), retained component split (24),
foundation/removal (8) and unreachable support (4). Of 162 scored candidates,
158 fail the unchanged selection policy, one loses to a better arrangement and
three are accepted. Trials, complete candidate records and work counters are in
the JSON. The recorded first matched C1 search took 15.482 seconds locally;
fresh reproduction timing is recorded separately and is not a performance claim.
It charged 396 candidates, 260 trials, 138,467 validation work and 24,437,064
raster work, without increasing any budget.

| Transaction | Accepted part / anchor / upright turn |
| --- | --- |
| 1 | 54200 / `(1,0,2)` / 0 degrees |
| 2 | 3039 / `(1,2,2)` / 0 degrees |
| 3 | 3298 / `(5,2,2)` / 0 degrees |

Final inventory: 47 x 3023 and one each of 3024, 11477, 4286, 54200, 3039, 3298.
11477 remains exactly at `(8,0,2)`, 0 degrees, black. Its original owner/support
path survives. The dependent 3024 at `(10,3,5)` also survives unchanged. Every
accepted version receives the independent complete audit before publication.

| Fixed-frame diagnostic | Baseline | C1 final |
| --- | ---: | ---: |
| Nominal selection geometry mean visible loss, mm | 1.046734 | 0.222512 |
| Nominal loss numerator / evaluated rays | 18,994.039472 / 18,146 | 3,973.182869 / 17,856 |
| Nominal missing / excess silhouette pixels | 0 / 292 | 0 / 2 |
| Authored visual mean visible loss, mm | 2.144961 | 1.220005 |
| Authored loss numerator / evaluated rays | 40,779.999806 / 19,012 | 22,606.698847 / 18,530 |
| Authored missing / excess silhouette pixels | 0 / 1,158 | 0 / 676 |

Nominal selection deliberately retains historical curved scoring geometry;
collision geometry uses the new source-decimal body. Authored diagnostics include
actual studs and cavities and do not replace the selection objective. C0 cannot
legally optimize this baseline. These results demonstrate unblocked compatibility
and actual specialised replacements, not an isolated fidelity benefit from the
presence of curved stock or a real-model generalization claim.

## Regression verification

| Check | Observed result |
| --- | --- |
| Final broad focused backend selection | **406 passed**, zero failures, 120.77 s |
| Curved tests after added explicit rebuilt-oracle/cache assertions | **24 passed**, zero failures |
| Existing M5A and M6A.1 complete replay records | Exact equality after excluding runtime fields |
| Corrected M6A.2b 500-part control | Exact input/camera/settings, candidates, transactions, poses and nominal losses; 2 accepted edits, 498 final parts |
| Fresh V4 parity | **8/8 byte-identical** to M6A.2b |
| Fresh scoped V8.4 parity | **12/12 byte-identical** to M6A.2b |
| Catalogue, colours, eligibility, geometry/source hashes | Preserved; **150/150 hashes** |
| Ruff / format | Passed; 335 Python files formatted |
| Strict mypy | Passed; 168 app sources |
| Docker local backend build | Passed, actual process exit 0 |
| Diff whitespace | Passed |

The broad selection includes catalogue/coordinate/physical/visual/mechanical and
connector evidence tests, M4A, M5A, M6A.1, M6A.2, M6A.2b correctness and V8.4
reconstruction tests. The full backend suite is **deferred**: executable changes
are confined to explicit offline compatibility contracts and their experimental
integration. Generic SAT, production mechanics, geometry loaders, API and workers
were not modified. The previous 1,274-pass/45-skip full-suite result is historical,
not a newly run result. Frontend tests are inapplicable. Large performance tiers
were not rebenchmarked; their frozen evidence is preserved, not relabelled fresh.

Docker initially failed on the sandbox's existing buildx lock; the authorized
host build passed. Test-fixture development corrected barycentric arithmetic at
an exact underside plane and a protected-stud cell initially placed inside the
body. No production tolerance, existing assertion or failure rule was relaxed.
The superseded 11477 identity exclusions were replaced by its reviewed positive
and negative contract tests; 15068/50950 exclusions remain enforced.

## Available local inputs and frozen pilot recommendation

`local-input-inventory.json` records exact local paths, source/pose hashes,
complete inventories, historical configurations/frames and existing mechanical
reports. All original sources below were located and hashed; none was downloaded
or substituted. These private inputs and reconstruction bytes remain local.

| Input | Original source path | Source SHA-256 | Existing actual checkpoint / suitability |
| --- | --- | --- | --- |
| Bust | `C:/Users/Regan/Desktop/lego-fidelity-experiments/inputs/sam_altman.glb` | `498b297b44ba6b4fce1547454290be06d2cd6ea977e46c266ba2c7d4f00f4456` | V8.15 Arm B, 7,534 combined parts; contains deferred 15068; outside pilot range |
| Duck | `artifacts/m7b-corpus/model (duck).glb` | `77093bb7325d2024bd60a4828510746d53f6b38ba8f9425f30d41cb43f11379e` | V8.18 locked arm, **1,975** actual parts; all rectangular reviewed stock |
| Mansion | `artifacts/m7b-corpus/model (mansion).glb` | `d1a9618613f251d528eccc12f99460f9a64c39e83b8b9267e2c4a2b923919510` | V8.18 locked arm, **1,330** actual parts; all rectangular reviewed stock |
| Cylinder | `artifacts/v8/synthetic-cylinder.glb` | `d25f8e3e3c1d0fa604a3e312a60a8331a07b0da1cd537de1e2697d12a31f4ec6` | Archived analytic source; 5,395 actual parts; synthetic control, not a real model |

Duck/Mansion/Cylinder poses are at
`artifacts/v8/multi-source-v818/<case>/arm-a-locked/canonical-physical-poses.json`;
bust poses are at `artifacts/v8/human-bust-64-v815/arm-b/`.
The older V8.4 bust checkpoint at `artifacts/v8/human-bust-48-v84/` has 4,449
parts, including 3 x 11477, 17 x 3040b and 9 x 4286. Having reviewed identities
alone does not prove its existing contacts satisfy the new continuous contract.
The newer bust contains unsupported 15068 and cannot silently drop it.

Freeze **Duck and Mansion**, using their existing 32-stud-width locked poses,
inherited source Y-up frames, colours, material/protected masks and foundations.
Their grids are respectively 32 x 50 x 80 and 32 x 19 x 63. Historical settings
and evaluation contracts come from
`artifacts/v8/multi-source-v818/frozen-protocol.json`: earlier adaptive packing,
nominal/export audits and five 400-pixel orthographic whole-model diagnostics.
Existing reports show zero historical collision/unsupported/unevaluated counts,
but used different body/validation contracts. **A fresh independent baseline audit
is mandatory before scoring; neither model is declared currently validated.**

`pilot-freeze.json` pins sources, poses, protocol, actual counts, settings and
three seeds per model taken from the archived fresh cohort. Matched A0 disables
new-part admission; A1 enables the existing three-part Admission. Both preserve
the complete historical stock, 2,500-part cap, default work budgets, scale and
candidate colour black. Freeze actual camera matrices/source depths before both
arms; the local 160-pixel resolving-frame recipe is specified in the manifest,
with whole-model authored diagnostics outside search. Report all baseline
validation failures and all generated/eligible/scored/accepted counts honestly.

This is a separate bounded M6A.C diagnostic configuration, **not an exact replay
of the historical principal algorithm**. It needs no reduced-scale substitution
or stock-restriction ablation. If either independent audit fails, report the
blocker before any matched search; do not filter stock to obtain success. These
models have prior historical evaluations and are held out from this milestone's
implementation tuning, not an entirely unseen corpus. No pilot was run and no
experimental gains from these models were observed when selecting them.

## Readiness

| Dimension | 11477 | 15068 | 50950 |
| --- | --- | --- | --- |
| Authentic visual geometry | Preserved/qualified | Preserved/qualified | Preserved/M3A qualified |
| Physical body | Scoped source-decimal closed union | Historical Y body / general X proxy conflict documented; no compatible body admitted | Unchanged M4A conservative stepped body |
| Occupancy | Centre diagnostic + continuous positive-volume cells, fringe included | Compatibility unevaluated | Unchanged M4A qualified |
| Continuous collision | Qualified for scoped nominal body | Compatibility blocked | Unchanged M4A nominal body only |
| Mechanical interfaces | Existing low-row receiver, rectangular counterparts only | Square/round and variant reconciliation deferred | Current ridge/raised-plane and square/round qualification deferred |
| Retained mixed-stock compatibility | Qualified subject to complete validation | Blocked | Blocked |
| Historical-owner replacement | Blocked | Blocked | Blocked |
| New experimental fitting admission | None added | None added | Blocked |
| Production admission | Unchanged/excluded | Unchanged/excluded | Unchanged/excluded |
| Remaining evidence gaps | Raised receiver, mould/colour equivalence, physical performance | Scoped continuous body and independently supported nominal mating | Current receiver/ridge clearance and nominal mating |

The remaining 15068/50950 gaps do not prevent preparing a supported-stock pilot
on the unfiltered rectangular Duck/Mansion checkpoints. No principal benchmark,
ranking calibration, further expansion, commit, push, merge or deployment was run.

## Reproduction

From `backend/`, with the existing locked environment and writable uv cache:

```text
uv run --offline --no-sync python scripts/run_catalogue_milestone_6ac.py --arm C0 --output ../artifacts/catalog-expansion/milestone-6ac/new-c0.json
uv run --offline --no-sync python scripts/run_catalogue_milestone_6ac.py --arm C1 --output ../artifacts/catalog-expansion/milestone-6ac/new-c1.json
uv run --offline --no-sync pytest -q tests/test_curved_stock_qualification.py tests/test_mixed_stock_qualification.py tests/test_iterative_reconstruction.py tests/test_catalogue_performance.py tests/test_specialised_qualification.py tests/test_specialised_reconstruction.py tests/test_part_catalogue.py tests/test_part_coordinates.py tests/test_part_geometry.py tests/test_physical_geometry.py tests/test_mechanical_connectors.py tests/test_connector_evidence.py tests/test_catalogue_specialised_geometry.py tests/test_catalogue_consolidation.py tests/test_v84_reconstruction.py
uv run --offline --no-sync ruff check .
uv run --offline --no-sync ruff format --check .
uv run --offline --no-sync mypy app
```

C0 uses the preserved local `c0/backend` source tree; it is not reconstructed from
current definitions or monkeypatches. Fresh parity captures use the unchanged
`scripts/capture_catalogue_parity.py` with `--scope v4` or `v84`, fresh output
directories and `--compare-dir` pointing to M6A.2b's respective parity directory.
Raw evidence, immutable captures, source pins and inspection exports remain
under the local ignored artifact directory. Normal tests were offline and made
no paid-provider or production-cloud calls.
