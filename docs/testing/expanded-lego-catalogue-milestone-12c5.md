# M12C.5 - final structural and curved geometry expansion

**Recommend closing the upright vocabulary expansion at 47 qualified explicit
experimental assembly identities.** 3063b, 3747b and 98138 pass the scoped
nominal mechanical and downstream gates. 60474 is registered with exact authored
visual geometry but fails the unchanged lower-contact clearance gate. 3941's
exact unreinforced-mould colour blocker remains unresolved; 15573 stays deferred.
No arbitrary additional identity was selected to meet a numerical target.

## Baseline and preserved boundaries

Branch `feature/expanded-lego-catalog`, HEAD
`36eb79bdfe194e35b3798b6badcdfe1988dcd4fb`. Local upstream ahead/behind was
0/0. The shell remote lookup failed DNS resolution; a read-only connected GitHub
branch API lookup independently returned that same SHA. No Git refs were changed.
The entry inventory contains all 75 intended cumulative M12C.1–M12C.4 files and
the unrelated untracked filename ending U+F022. Previous uncommitted reports,
source files, authored assets and saved evidence were preserved.

| Capability | Before | After |
| --- | ---: | ---: |
| Registered catalogue identities | 49 | 53 |
| Authored assets | 49 | 53 |
| Nominally reviewed identities | 45 | 48 |
| Explicit experimental assembly identities | 44 | 47 |
| Production fitter | 15 | 15 |
| Historical / expanded conventional packing | 14 / 22 | 14 / 22 |
| Historical specialised candidate stock | 10 | 10 |
| Joint reconstruction stock | 20 | 20 |

The four registered additions have `visual_only` catalogue shape and disabled
fitting. Only the three passing identities enter explicit offline assembly and
canonical export admission. Production fitter membership/order, conventional
stocks, specialised and iterative candidate ordering, joint stock, connector/SAT
tolerances, cavity protection and historical exception ownership remain intact.
The 43722/43723 exact mirrored 312-cell contracts, all earlier terminal tiles,
50950 restrictions, raised 93273 receiver restrictions and specialised-to-specialised
support rejection remain in force. No off-grid anchors or new coordinate system
were introduced.

## Sources, identity, colour and provenance

The pinned archives were verified before source import:

| Archive under `artifacts/catalog-expansion/` | SHA-256 |
| --- | --- |
| `milestone-3a/complete.zip` | `5aa29ab0e89f8956922eb3ccee8bdc98b99c1b51f2766ca3419315b9ad210241` |
| `source-library-cache/ldcad-shadow-9b1131f.zip` | `eb62298a8f6aaff1d2ca143807d588f3477b3e83f886c8581afe960995be663a` |

The [checked-in provenance](../../part_geometry/milestone-12c5-provenance.json)
records every exact dependency and retained/archive hash, author, licence,
revision/history, generated geometry hash, source frame, visual offset, independent
Shadow record and reviewed colour source. Exact closures comprise 24 files for
3063b, 20 for 3747b, 35 for 60474 and 12 for 98138. Thirty-five new DAT files
were retained. Existing shared DAT bytes were never replaced; archive/retained
differences are recorded. Independent regeneration from each archive closure and
the retained closure reproduces all four assets byte-for-byte. Two central
catalogue generations match the runtime catalogue SHA-256
`0ee48f8d6bf30c12f700ba244967800a2a83ed9f51fad1ce4c6742268126c0ad`.

All four canonical, LDraw and BrickLink IDs are explicitly the same strings in
this slice. Names and source variant descriptions were checked independently:
3063b is the notched macaroni brick, not 3063a; 3747b has the authored ribs,
not the ribless 3747a or hollow-bottom 2752; 60474 includes its central snap;
98138 is the exact grooved round tile, without substituting its alternate
catalogue-family IDs. Sources retain LDraw CC BY 4.0 headers. Independent Shadow
records retain LDCad Shadow Library authorship, history and CC BY-SA 4.0 licence.

Initial manufactured-colour scope is black only (`ldraw:0`, BrickLink 11).
[3063b known-colour set appearances](https://www.bricklink.com/catalogItemIn.asp?P=3063b&colorID=11&in=A&ov=Y&srt=0&srtAsc=A&v=0)
and a [notched-design listing](https://www.crocobricks.com/products/lego-3063-brick-round-corner-2-x-2-macaroni-with-stud-notch)
support its black design family.
[3747b known colours](https://www.bricklink.com/v2/catalog/catalogitem.page?P=3747b&mobile-app=true&theme=dark)
and [colour/element records including 374726](https://www.bricklink.com/catalogColors.asp?itemNo=3747b&itemType=P&v=2)
corroborate the ribbed family. For 60474,
[known-colour appearances](https://www.bricklink.com/catalogItemIn.asp?P=60474&in=A&itemYear=2025&v=3)
and [Brickset element 4515350](https://brickset.com/inventories/60217-1/rare/rebrickable)
support black. For 98138,
[black set appearances](https://www.bricklink.com/catalogItemIn.asp?P=98138&colorID=11&in=A)
and an independent [UNH model inventory](https://www.ccom.unh.edu/sites/default/files/media/2025-03/unh-ccom_drix-model_c2401.pdf)
corroborate the black design family. Indexed evidence is saved in `colour-search.json`
and `colour-supplement.json`. Exact physical manufactured moulds were not inspected;
these records do not establish mould availability, stock or purchase-ready status.

## Identity decisions and mechanical contracts

### 3063b - notched rounded corner brick: qualified

The source origin maps to canonical `(0.5,1.5,3)` with LDraw X as the long
axis and zero visual offset. Its curved centre `(-10,10)` in source X/Z is
canonical `(0,2)`. The authored mesh retains the quarter-annular opening,
curved rim and basal stud notch. The conservative nominal body uses twelve
7.5-degree sectors, a conservative inset inner polygon and tangent outer bounds.
Only the safely contained interior of the notch, 37.5–52.5 degrees at radius
beyond the conservative 1.89-stud bound, opens over the bottom half plate.
Conservative boundary bands can reject arrangements that the authored surface
might clear; there is no rectangular-fill fallback across the missing quadrant.

The exact 3063b Shadow record explicitly includes 3063a at identity transform.
That inherited record specifies separate female R6 depth-20-LDU receivers at
source `(20,24,0)` and `(0,24,-20)`. The exact 3063b source confirms those two
openings and independently places ordinary `stud.dat` at the corresponding
top X/Z coordinates and source Y=0. Primitive Shadow `studC` corroborates
R6 height-four-LDU upper studs. The notch changes neither reviewed opening.
Source-sectional receiver clearance is at least about 5.918449 LDU, above
the conventional authored stud apothem 5.884762108 LDU.

Admitted local receivers are `(1.5,1.5,0)` and `(0.5,0.5,0)`; upper studs are
at the same X/Y positions and Z=3. No third/fourth footprint connector is
invented. Four grounded five-piece fixtures exercise both receivers and both
upper studs, with four graph edges per fixture. Notch clearance versus raised
rim interference, the inner opening, protected material and all four source-frame
rotations pass. Exact top decimals reach radius 2.000120997 studs, bounded by
the named 2.00013-stud outer envelope; the shared round radius is unchanged.

### 3747b - ribbed inverted 33-degree slope: qualified

Source Z maps to canonical length, with origin `(2.5,1,3)` and zero visual
offset. The exact side profile runs from source `(Z=-50,Y=3)` to
`(Z=-10,Y=24)`. Its nominal underside rises from local Z=0 at X=2 to
Z=2.625 at X=0, leaving a narrow basal strip X=2..3 and a widening body
above. A reversed roof prism preserves that sectional profile; internal ribs,
holes and notches are conservatively filled. The source's underside notch
decimals extend 0.000053125 plate below the main slope plane. A named
0.00006-plate body envelope bounds that extension and clamps at the base
plane; no shared collision or contact tolerance changes.

The direct Shadow female S6 depth-20-LDU grid establishes only source X=±10,
Z=0, Y=24 as the two basal receivers. Source sectional walls give 6 LDU
clearance. The exact authored `stug-2x1` and four `stud2a` placements, with
their independent primitive Shadow records, establish six upper studs at source
X=±10, Z=0,-20,-40 and Y=0. Canonical receivers are `(2.5,0.5,0)` and
`(2.5,1.5,0)`; the six top centres are `(x+0.5,y+0.5,3)` for x=0,1,2
and y=0,1. Underside tube details do not grant more receivers.

Four grounded nine-piece fixtures independently audit both lower contacts and
all six conventional upper contacts, eight edges per fixture. Sloping-body
interference, underside clearance and supported widening pass all rotations.
These grounded graphs do not establish cantilever strength, clutch or physical
insertion feasibility.

### 60474 - round 4 x 4 plate with hole: visual-only, mechanical admission deferred

The complete exact authored 35-file asset and canonical source frame are retained
for inspection. Source origin is `(2,2,1)`, long axis X. The importer rebases a
central decimal fringe; visual offset `(0,0,-0.0000375)` restores the exact
source frame. The outer R40 body, its circular grid and central opening/snap
were reviewed separately. The direct Shadow grids and authored upper groups
independently establish twelve candidate ordinary positions: source X=±30,±10
with Z=±10, plus X=±10 with Z=±30. Four corner positions do not exist.

At every sampled source section Y=4.001,5,6,7,7.999, each of the eight outer
receiver walls is about 5.884565887 LDU from the conventional grid centre.
That is **0.000196221 LDU inside** the conventional stud's 5.884762108-LDU
inscribed apothem. A surface point inside the stud's inscribed circle proves
nominal interference independently of facet orientation. The four inner
positions have about 6.139313 LDU receiver clearance, but exact central snap
vertices extend to Y=8.0003. Those vertices lie strictly inside each of the
four corresponding flat conventional support footprints below the Y=8 base
plane, causing a separate source-envelope interference of 0.0003 LDU.

`qualification-verified/60474-blocked-review.json` records all twelve positions,
five section measurements, the exact fringe vertices and the unmodified
conventional reference. Dedicated tests reproduce both blockers. No nominal
body, receiver, upper stud, central, barrel, axle, turntable or specialised snap
contact is admitted, and no clearance through the hole is granted. The plan
does not silently omit the fringe, move a support off-grid, use another mould,
weaken tolerances or transfer a historical exception. These numerical digital
source conflicts do not prove that manufactured pieces physically cannot fit.
Further exact-source/nominal-contract review is required before mechanical
admission; rim/grid/protected-volume assembly qualification is consequently not
claimed for this identity.

### 98138 - grooved round terminal tile: conditional blocker resolved, qualified

The bounded root/subpart/alias search found no exact direct Shadow record.
The independent missing evidence is instead in the exact inherited primitive:
`98138 -> s/98138s01 -> s/98138s02 -> p/stud4o`. Its Shadow record explicitly
declares female R6 depth 4, caps A and `scale=YOnly`. The authored reference
translates to Y=4 and reflects Y, placing the real cavity between Y=4 and the
opening Y=8. The exact source sectional apothem agrees with the conventional
stud at 5.884762108 LDU. Receiver eligibility therefore follows from an
independent matching primitive record and exact transformed geometry, rather
than footprint dimensions or resemblance to 6141.

Source origin is `(0.5,0.5,1)`, X-long, zero offset. The nominal round body
retains the radius-nine-LDU lower groove over Y=7..8 and radius-ten-LDU upper
body. One receiver is admitted at `(0.5,0.5,0)`, with **zero ordinary upper
studs**. Four grounded two-piece fixtures have one edge each. Groove clearance,
rim collision, empty-corner clearance, rejected upper stacking and all four
rotations pass. Alternate family numbers are not used to replace the authored
asset or infer additional contacts.

### 3941 and 15573: restrictions retained

The bounded colour investigation did not find new credible evidence tying a
manufactured colour to the exact unreinforced 3941 mould represented by the
historical asset. Newly found MOC inventories use the LDraw description, but
do not independently inspect manufactured underside reinforcement. Generic
3941 family/set/colour records and reinforced variants cannot resolve that
blocker. Its original asset, existing reviewed body/connectors and empty
verified-colour set remain unchanged, with no explicit assembly admission.
15573 remains unregistered/deferred: half-stud anchors, off-grid placement,
SNOT and a new coordinate architecture are outside this slice.

## Independent audits, adversarial tests and downstream reconciliation

The three admitted identities produce 12 fixtures and 64 placements: 20 for
3063b, 36 for 3747b and eight for 98138. Every fixture is rebuilt and independently
audited as one fully grounded component. Independent connector tables check
every admitted receiver/stud, elevation and quarter-turn transform. Body vertices
are checked against conservative convex-face halfspaces; ordinary upper vertices
are checked against their separate stud envelopes. Cached and uncached assembly
geometry, rotated positive-volume microcells and source closures reconcile.

Negative tests cover floating/disconnected components, invalid contacts,
imaginary receivers, rejected terminal upper support, unmatched stud penetration,
duplicate body collision, notch/rim/partial-body/inverted-slope interference,
wrong colours, bounds, non-quarter rotations, fractional anchors, denied body
and stud material, protected body/stud microcells, historical cavities and exact
exception ownership. Unsupported specialised pairs remain rejected. Shape-specific
clearance/interference probes run in all four rotations. The two new structural
identities explicitly reserve their stud clearance boxes against material denial;
that stricter new-identity contract does not modify historical permission rules.

Final canonical poses, actual audit work/edges/components, canonical artifacts,
LDraw and authored GLB are under `qualification-verified/downstream/`.
Automated authored viewer, inventory and layer readbacks, plus sourcing JSON/CSV,
are reconciled with those same exact identities, colours, positions, rotations
and counts. All 64 pieces are eligible only for the offline sourcing path, with
zero production purchase-ready pieces. Maximum LDraw vertex error is
`1.4210854715202004e-14 LDU` (limit 1e-8); maximum GLB vertex error and
GLB-to-LDraw difference are both `4.584317207095845e-9 m` (limit 3e-8).
The frontend verifies authored indices/vertices, exact canonical poses, inventory
quantities, layer indices and GLB instance loading. These are automated tests;
actual interactive WebGL rendering and browser-console observation were not
performed.

## Historical integrity and focused verification

All 49 previous authored assets and 226 previous DATs match the entry hashes
(275 files), and all 49 complete transitive source closures resolve to those
original hashes. Saved evidence hashes match for M12C.2 (343), M12C.3 (306)
and M12C.4 (328). All 36 original saved assemblies and 216 placements were
rebuilt from their saved poses and re-audited against their original grounded
sets, edges and components. Historical evidence inventory matches are M11A 168,
M11B 154, M11C 34, M12A 196, M12B 17 and the M12B.4 checkpoint 264.
Previous reports and the unrelated untracked file retain their entry hashes.

The untouched M11A execution freeze retains SHA-256
`2f69788194ae5a819fcbb364b925435277d20198955c4e7ac7cd4af86eae025b`.
Its 121 entries retain 112 matches and the same nine intentional historical
mismatches. `integrity-verified/integrity-and-qualification.json` lists frozen,
M12C.4 and current hashes for each mismatch. M12C.5 changes only the additive
source frames, scoped nominal bodies/connectors, canonical export IDs and the
new structural stud permission branch among those files. Historical iterative
selection, connector metadata, compatibility restrictions, packing and specialised
candidate files retain their M12C.4 hashes. No freeze record was rewritten.

Focused backend regression: **510 passed, zero failures/skips**, 169.50 seconds.
Four further independent rotated shape/coverage checks were then added; the final
dedicated mechanics suite passed **28 tests**, zero failures/skips, 12.79 seconds.
Ruff lint and format check (442 files) and strict mypy (173 app files) passed.
Focused frontend verification passed **99 tests in four suites**, zero failures
or skips, 15.40 seconds. Frontend lint and TypeScript/Vite production build passed.
Existing runtime-config/chunk-size notices and Three.js CommonJS deprecation
remain. `git diff --check` passed. Initial mechanics/preflight failures and a
frontend replay-path setup failure were corrected; only `qualification-verified`,
`frontend-verified`, final mechanics XML and final focused logs are authoritative.

The first uv invocation could not write its sandbox cache; checks succeeded with
a workspace-local `UV_CACHE_DIR`. PowerShell blocked the npm script wrapper;
the standard `npm.cmd` entry point succeeded. Neither required dependencies,
permission escalation or changes to the project manifests/locks.

No automated reconstruction admission, comparative treatment, full regression,
Docker build, staging, commit, push, merge, deployment or real paid/production
service test was performed. This is an offline nominal qualification checkpoint,
not a physical buildability or general reconstruction-quality result.

## Reproduction

Use the existing locked environment and fresh output directories; evidence writes
are exclusive. Run the backend commands from `backend/`:

```powershell
$env:UV_CACHE_DIR = Join-Path (Resolve-Path ..) 'artifacts/uv-cache'
uv run --offline --no-sync --python .venv/Scripts/python.exe python -m scripts.qualify_catalogue_12c5 ../artifacts/catalog-expansion/milestone-12c/m12c5-repeat/qualification
uv run --offline --no-sync --python .venv/Scripts/python.exe pytest -q tests/test_catalogue_12c5_mechanics.py
uv run --offline --no-sync --python .venv/Scripts/python.exe ruff check .
uv run --offline --no-sync --python .venv/Scripts/python.exe ruff format --check .
uv run --offline --no-sync --python .venv/Scripts/python.exe mypy app
```

From repository root, verify retained historical evidence, complete source
closures, saved assemblies, stocks and deterministic regeneration into a fresh
directory:

```powershell
backend/.venv/Scripts/python.exe artifacts/catalog-expansion/milestone-12c/m12c5/verify_integrity.py artifacts/catalog-expansion/milestone-12c/m12c5-integrity-repeat
backend/.venv/Scripts/python.exe scripts/import_ldraw_geometry.py part_geometry/ldraw_source artifacts/catalog-expansion/milestone-12c/m12c5-assets-repeat --part-ids 3063b 3747b 60474 98138
git diff --check
```

The exact 24-file focused pytest selection is saved in `verification-results.json`.
For frontend fixture replay, copy only canonical artifact, provenance and GLB
into fresh per-fixture directories, preserving the `<part>-<angle>` names.
M12C.2's originals are under `m12c2/downstream`; M12C.3/.4 originals are under
their respective `qualification/downstream`. Set `M12C2_OUTPUT`, `M12C3_OUTPUT`,
`M12C4_OUTPUT` and `M12C5_OUTPUT` to the corresponding fresh batch roots, then
run from `frontend/`:

```powershell
npm.cmd run test -- --run src/catalogue12c2.test.ts src/reviewedGeometryRegistry.test.ts src/legoRenderGeometry.test.ts src/legoDownstreamCompatibility.test.ts
npm.cmd run lint
npm.cmd run build
```

The frontend creates overwrite-protected inventory/instructions/readback files.
Run `python -m scripts.export_offline_sourcing <inventory.json> <fresh-sourcing-directory>`
from `backend/` for each new fixture; reconcile CSV quantities and identities
against the same canonical artifact. Saved results are in
`downstream-reconciliation.json` and the per-fixture `sourcing/` directories.

## Final vocabulary recommendation

Close upright vocabulary expansion at the achieved **47 explicit assembly
identities**, 48 nominally reviewed and 53 registered/authored. This meets the
requested approximate 47–49 range while retaining independent evidence gates.
60474 requires a separately reviewed exact-source/nominal-interface resolution;
3941 needs credible exact-mould colour evidence; 15573 needs a separate coordinate
decision. Further automatic selection and real-model utility require an independent
frozen evaluation protocol. These do not block closing this bounded vocabulary
slice or justify relaxing its mechanical requirements.

## Exact intended changed-file inventories

The following inventories are generated against the entry hashes, exclude the
unrelated untracked file, and preserve all 75 prior intended cumulative paths.
Evidence under the ignored artifact directory is listed separately by the
overwrite-protected `evidence-sha256.json` seal. No files are staged.

Incremental M12C.5: **56 files** (43 new, 13 modified from entry).
Cumulative M12C.1?M12C.5: **118 intended files**. The 75 earlier
intended paths remain present.

### Incremental M12C.5

```text
backend/app/conversion/experimental_assembly.py
backend/app/conversion/generated_part_catalogue.json
backend/app/conversion/part_coordinates.py
backend/app/conversion/part_geometry_assets/3063b.json
backend/app/conversion/part_geometry_assets/3747b.json
backend/app/conversion/part_geometry_assets/60474.json
backend/app/conversion/part_geometry_assets/98138.json
backend/app/conversion/reviewed_visual_offsets.json
backend/app/conversion/specialised_qualification.py
backend/app/conversion/v8_outputs.py
backend/scripts/qualify_catalogue_12c5.py
backend/tests/test_catalogue_12c5_mechanics.py
backend/tests/test_catalogue_specialised_geometry.py
backend/tests/test_part_catalogue.py
backend/tests/test_part_geometry.py
docs/architecture/expanded-lego-catalogue-plan.md
docs/testing/expanded-lego-catalogue-milestone-12c5.md
frontend/src/catalogue12c2.test.ts
frontend/vite.config.ts
lego_catalogue/parts.json
part_geometry/ldraw_source/p/1-4disc.dat
part_geometry/ldraw_source/p/1-4ring1.dat
part_geometry/ldraw_source/p/1-8ring6.dat
part_geometry/ldraw_source/p/1-8sphe.dat
part_geometry/ldraw_source/p/2-4cylc.dat
part_geometry/ldraw_source/p/2-4cyls.dat
part_geometry/ldraw_source/p/2-4disc.dat
part_geometry/ldraw_source/p/2-8sphe.dat
part_geometry/ldraw_source/p/4-4cylc.dat
part_geometry/ldraw_source/p/4-4ring7.dat
part_geometry/ldraw_source/p/4-4ring8.dat
part_geometry/ldraw_source/p/4-4ring9.dat
part_geometry/ldraw_source/p/48/1-16cyli.dat
part_geometry/ldraw_source/p/48/1-16cylo.dat
part_geometry/ldraw_source/p/48/1-16edge.dat
part_geometry/ldraw_source/p/48/1-24cyli.dat
part_geometry/ldraw_source/p/48/1-24cylo.dat
part_geometry/ldraw_source/p/48/1-24edge.dat
part_geometry/ldraw_source/p/48/1-48ring9.dat
part_geometry/ldraw_source/p/48/1-4aring.dat
part_geometry/ldraw_source/p/48/1-8ring1.dat
part_geometry/ldraw_source/p/48/1-8ring4.dat
part_geometry/ldraw_source/p/48/1-8ring8.dat
part_geometry/ldraw_source/p/48/4-4aring.dat
part_geometry/ldraw_source/p/box4-7a.dat
part_geometry/ldraw_source/p/stud18a.dat
part_geometry/ldraw_source/p/stud4o.dat
part_geometry/ldraw_source/p/t16o1429.dat
part_geometry/ldraw_source/parts/3063b.dat
part_geometry/ldraw_source/parts/3747b.dat
part_geometry/ldraw_source/parts/60474.dat
part_geometry/ldraw_source/parts/98138.dat
part_geometry/ldraw_source/parts/s/60474s01.dat
part_geometry/ldraw_source/parts/s/98138s01.dat
part_geometry/ldraw_source/parts/s/98138s02.dat
part_geometry/milestone-12c5-provenance.json
```

### Cumulative M12C.1?M12C.5

```text
backend/app/conversion/experimental_assembly.py
backend/app/conversion/generated_part_catalogue.json
backend/app/conversion/mixed_stock_qualification.py
backend/app/conversion/part_coordinates.py
backend/app/conversion/part_geometry_assets/14769.json
backend/app/conversion/part_geometry_assets/30357.json
backend/app/conversion/part_geometry_assets/3062b.json
backend/app/conversion/part_geometry_assets/3063b.json
backend/app/conversion/part_geometry_assets/3068b.json
backend/app/conversion/part_geometry_assets/3069b.json
backend/app/conversion/part_geometry_assets/3070b.json
backend/app/conversion/part_geometry_assets/3747b.json
backend/app/conversion/part_geometry_assets/43722.json
backend/app/conversion/part_geometry_assets/43723.json
backend/app/conversion/part_geometry_assets/60474.json
backend/app/conversion/part_geometry_assets/6141.json
backend/app/conversion/part_geometry_assets/98138.json
backend/app/conversion/reviewed_visual_offsets.json
backend/app/conversion/specialised_qualification.py
backend/app/conversion/v8_outputs.py
backend/scripts/qualify_catalogue_12c2.py
backend/scripts/qualify_catalogue_12c3.py
backend/scripts/qualify_catalogue_12c4.py
backend/scripts/qualify_catalogue_12c5.py
backend/tests/test_catalogue_12c2_mechanics.py
backend/tests/test_catalogue_12c3_mechanics.py
backend/tests/test_catalogue_12c4_mechanics.py
backend/tests/test_catalogue_12c5_mechanics.py
backend/tests/test_catalogue_performance.py
backend/tests/test_catalogue_specialised_geometry.py
backend/tests/test_part_catalogue.py
backend/tests/test_part_geometry.py
docs/architecture/expanded-lego-catalogue-plan.md
docs/testing/expanded-lego-catalogue-milestone-12c1.md
docs/testing/expanded-lego-catalogue-milestone-12c2.md
docs/testing/expanded-lego-catalogue-milestone-12c3.md
docs/testing/expanded-lego-catalogue-milestone-12c4.md
docs/testing/expanded-lego-catalogue-milestone-12c5.md
frontend/src/catalogue12c2.test.ts
frontend/vite.config.ts
lego_catalogue/parts.json
part_geometry/ldraw_source/p/1-4disc.dat
part_geometry/ldraw_source/p/1-4ndis.dat
part_geometry/ldraw_source/p/1-4ring1.dat
part_geometry/ldraw_source/p/1-8ring18.dat
part_geometry/ldraw_source/p/1-8ring19.dat
part_geometry/ldraw_source/p/1-8ring6.dat
part_geometry/ldraw_source/p/1-8ring8.dat
part_geometry/ldraw_source/p/1-8sphe.dat
part_geometry/ldraw_source/p/2-4cylc.dat
part_geometry/ldraw_source/p/2-4cyls.dat
part_geometry/ldraw_source/p/2-4disc.dat
part_geometry/ldraw_source/p/2-8sphe.dat
part_geometry/ldraw_source/p/3-4cylo.dat
part_geometry/ldraw_source/p/3-8cyli.dat
part_geometry/ldraw_source/p/3-8cylo.dat
part_geometry/ldraw_source/p/3-8edge.dat
part_geometry/ldraw_source/p/3-8ring3.dat
part_geometry/ldraw_source/p/4-4cylc.dat
part_geometry/ldraw_source/p/4-4ring4.dat
part_geometry/ldraw_source/p/4-4ring7.dat
part_geometry/ldraw_source/p/4-4ring8.dat
part_geometry/ldraw_source/p/4-4ring9.dat
part_geometry/ldraw_source/p/48/1-12cylo.dat
part_geometry/ldraw_source/p/48/1-16cyli.dat
part_geometry/ldraw_source/p/48/1-16cylo.dat
part_geometry/ldraw_source/p/48/1-16edge.dat
part_geometry/ldraw_source/p/48/1-24cyli.dat
part_geometry/ldraw_source/p/48/1-24cylo.dat
part_geometry/ldraw_source/p/48/1-24edge.dat
part_geometry/ldraw_source/p/48/1-48chrd.dat
part_geometry/ldraw_source/p/48/1-48cyli.dat
part_geometry/ldraw_source/p/48/1-48cylo.dat
part_geometry/ldraw_source/p/48/1-48edge.dat
part_geometry/ldraw_source/p/48/1-48ring9.dat
part_geometry/ldraw_source/p/48/1-4aring.dat
part_geometry/ldraw_source/p/48/1-8ring1.dat
part_geometry/ldraw_source/p/48/1-8ring4.dat
part_geometry/ldraw_source/p/48/1-8ring8.dat
part_geometry/ldraw_source/p/48/4-4aring.dat
part_geometry/ldraw_source/p/7-16ring3.dat
part_geometry/ldraw_source/p/box4-7a.dat
part_geometry/ldraw_source/p/stud18a.dat
part_geometry/ldraw_source/p/stud2a.dat
part_geometry/ldraw_source/p/stud4o.dat
part_geometry/ldraw_source/p/stud4od.dat
part_geometry/ldraw_source/p/stug-2x1.dat
part_geometry/ldraw_source/p/stug-3x1.dat
part_geometry/ldraw_source/p/stug4-2x2.dat
part_geometry/ldraw_source/p/t16o1429.dat
part_geometry/ldraw_source/parts/14769.dat
part_geometry/ldraw_source/parts/30357.dat
part_geometry/ldraw_source/parts/3062b.dat
part_geometry/ldraw_source/parts/3063b.dat
part_geometry/ldraw_source/parts/3068b.dat
part_geometry/ldraw_source/parts/3069b.dat
part_geometry/ldraw_source/parts/3070b.dat
part_geometry/ldraw_source/parts/3747b.dat
part_geometry/ldraw_source/parts/43722a.dat
part_geometry/ldraw_source/parts/43723a.dat
part_geometry/ldraw_source/parts/60474.dat
part_geometry/ldraw_source/parts/6141.dat
part_geometry/ldraw_source/parts/98138.dat
part_geometry/ldraw_source/parts/s/14769s01.dat
part_geometry/ldraw_source/parts/s/15535s02.dat
part_geometry/ldraw_source/parts/s/3062bs01.dat
part_geometry/ldraw_source/parts/s/3068bs01.dat
part_geometry/ldraw_source/parts/s/3069bs01.dat
part_geometry/ldraw_source/parts/s/3070bs01.dat
part_geometry/ldraw_source/parts/s/43722as01.dat
part_geometry/ldraw_source/parts/s/60474s01.dat
part_geometry/ldraw_source/parts/s/7904s01.dat
part_geometry/ldraw_source/parts/s/98138s01.dat
part_geometry/ldraw_source/parts/s/98138s02.dat
part_geometry/milestone-12c2-provenance.json
part_geometry/milestone-12c3-provenance.json
part_geometry/milestone-12c4-provenance.json
part_geometry/milestone-12c5-provenance.json
```
