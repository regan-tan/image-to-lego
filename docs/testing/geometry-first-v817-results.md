# V8.17 alternative LEGO attachment at 64 studs

V8.17 verified two nominal lateral attachments in controlled fixtures.
Their upright anchors are modified bricks 4070 or 87087, each with a
sideways 3005 leaf. The frozen bust comparison found no accepted lateral
change. Strict positive-volume permission ruled out the screened pairs
at all four intrinsic omissions. Elsewhere, permitted pairs encountered
retained stock or lacked a compatible upright anchor. V8.9 remains the
selected model and V8.15 Arm B remains the strongest evaluated 64-stud
construction checkpoint.

## Verified references

The original private GLB matched SHA-256
`498b297b44ba6b4fce1547454290be06d2cd6ea977e46c266ba2c7d4f00f4456`.
The replay checked the V8.9, V8.12, V8.15 and V8.16 manifests, regenerated
the frozen masks and metrics, and reproduced all four archived connector
plane arrays and four-cell records. It rebuilt the independent nominal
assembly check, matched the exact canonical poses to LDraw and inventory,
and compared every authored archived GLB triangle and palette group to
the decoded LDraw rows. This used the original 64 × 64 × 160 grid, 512 mm
width, 22.135687985461033-stud effective head width, frozen source alignment,
cameras and head ROI.

| Verified metric | V8.9 | V8.15 Arm B |
| --- | ---: | ---: |
| Total / subject / foundation parts | 7,507 / 6,908 / 599 | 7,534 / 6,935 / 599 |
| Remaining slots under 10,000 | 2,493 | 2,466 |
| Head / full normalized depth loss, % | 0.7538654506033301 / 1.1730029126657793 | 0.7459514826088571 / 1.1704280537540686 |
| Head / full physical combined loss, mm·rays | 1,259,287.0549 / 1,804,611.3349 | 1,245,384.7646 / 1,800,063.3007 |
| Head / full mean shared-ray error, mm | 3.5634331710 / 4.4717160155 | 3.5216295000 / 4.4533416106 |
| Head / full visible symmetric P95, mm | 5.5448713387 / 39.0433365944 | 5.4596247194 / 39.0433365944 |
| Head / full silhouette IoU | 0.9688631119 / 0.9015279036 | 0.9688631119 / 0.9015279036 |
| Head / full mean CIEDE2000 | 9.9666234070 / 8.4607364965 | 9.9603181173 / 8.4601292700 |
| Head missing / excess rays | 6,206 / 4,520 | 6,206 / 4,520 |
| Full missing / excess rays | 51,667 / 2,583 | 51,667 / 2,583 |
| Full adaptive shell / reinforcement omissions | 686 / 304 | 646 / 297 |
| Head adaptive shell / reinforcement omissions | 326 / 76 | 298 / 70 |
| Full historical shell / reinforcement omissions | 1,762 / 128 | 1,710 / 128 |
| Head historical shell / reinforcement omissions | 587 / 14 | 548 / 14 |
| Observed head centres missing | 285 | 272 |
| Combined nominal edges | 10,236 | 10,281 |
| Foundation interface edges / exact engagements | 880 / 2,044 | 880 / 2,044 |
| Immutable ground placements / retained cavity centres | 364 / 67,603 | 364 / 67,603 |
| Authored GLB triangles checked | 1,832,414 | 1,839,122 |

| Historical coverage gate | Minimum | V8.9 occupied | Arm B occupied |
| --- | ---: | ---: | ---: |
| Full shell | 39,948 | 40,369 | 40,421 |
| Full reinforcement | 2,626 | 2,653 | 2,653 |
| Head shell | 9,293 | 9,392 | 9,431 |
| Head reinforcement | 971 | 980 | 980 |

Both references have one nominal foundation-connected component and
zero reported collisions, unsupported, isolated, ungrounded or
unevaluated configurations. The inherited two occupied cavity centres
were reproduced. Arm B covers 43,076 body centres and intersects 43,089
cells by positive volume, with 43,050 full and 39 partial cells. The
reviewed nominal subject body volume is 8,821,484.052345421 mm³. Stud
engagement volume is outside this body accounting. Per-view normals,
directional visible-surface distances and localized colour are preserved
in the replay and regional records.

[Verified baselines](../../artifacts/v8/human-bust-64-v817/verified-baselines.json) ·
[Checkpoint audit](../../artifacts/v8/human-bust-64-v817/checkpoint-audit.json) ·
[V8.9](../../artifacts/v8/human-bust-64-v89/) ·
[V8.15 Arm B](../../artifacts/v8/human-bust-64-v815/arm-b/)

## Four intrinsic omissions

The prior finite upright scan exposes 24 rectangular and 16 additional
reviewed upright profiles. It allows overlapping routes and any legal
floor anchor. The replay reproduces 943 adaptive omissions, 939
optimistically reachable from an empty grid, zero optimistic add-only
routes in the retained upright layout, and 652 bounded V8.16 dependency
witnesses. The other 287 have an optimistic upright route without a
bounded witness. The local records include the original continuous
triangles and normals, permission volume, existing owner poses, and
exact nearby connector planes.

| Grid centre | Subject centre, mm | Permitted upright exterior poses | Required upright receiver, LDU |
| --- | --- | --- | --- |
| (12, 33, 3) | (100, 268, 11.2) | 3005, 3024, two 11477 quarter turns | (250, 670, 24) |
| (27, 23, 158) | (220, 188, 507.2) | 3024 | (550, 470, 1264) |
| (27, 30, 158) | (220, 244, 507.2) | 3024 | (550, 610, 1264) |
| (29, 27, 158) | (236, 220, 507.2) | 3024 | (590, 550, 1264) |

Each permitted covering pose lacks a permitted upright stud producer.
The 3024 sideways screen found 160 strict body fits at the lower
location, all overlapping existing reservations. The three crown
locations had zero strict fits for either sideways ordinary part, the
tilted curved slope or the two wing plates. The assembled side-adapter
probes used independently placed lateral receiver coordinates.
Each site had 12 centre-covering 87087/3005 probes, 12 4070/3005 probes,
40 99207/3024 probes and 40 99207/3005 probes. All failed strict
compound body permission at all four sites. The four reviewed jumper
options per site also failed strict body permission. No proposal reached
verified target engagement, full retained-assembly validation, cell
recovery or continuous improvement at these locations.

[Replayed upright diagnosis](../../artifacts/v8/human-bust-64-v817/intrinsic-four-cells.json) ·
[Connector planes](../../artifacts/v8/human-bust-64-v817/intrinsic-planes.npz) ·
[Original triangles and local interfaces](../../artifacts/v8/human-bust-64-v817/four-location-source-and-attachment.json)

## Candidate evidence and fixtures

The study screened exact integer translations for sideways 3024 and
3005. For the rotated 11477 and upright wing plates it used a bounded
half-stud/half-plate lattice and positive-volume tests against the
profile prisms. Adapter pairs used exact whole-grid upright receiver
origins and aligned lateral caps. With the 8 LDU 3024 cap, both single-stud
bricks fall short of the adjacent centre, so their candidate pairs use
the 24 LDU 3005 instead. The 99207 bracket can reach an adjacent centre
with 3024. Its larger vertical flange always intersects retained stock
in the pilot, so it remained diagnostic. The 11477 and wing-plate probes
also remained geometry-only.

The runner reads the installed Studio 2.26.8_1 DATs and the matching
local element catalogue. It pins the resolved LDraw source files and
Studio metadata by digest. The side studs on 87087 and 4070 originate
at (10, 0, 14) and (10, 4, 14) local LDU respectively, facing local −Y.
Both have 6 LDU nominal radius and 4 LDU engagement depth. Four measured
receiver sections through each selected mould returned 6 LDU nominal
clearance. Direct open-stud DAT references and authentic surface
vertices establish the corresponding stud locations and directions.
The admission fixtures are built with manufactured black elements
4558954 for 87087, 407026 for 4070, and black 3005/3024 stock.

The upright and half-stud regressions passed. The 4070 and 87087
fixtures passed at four quarter turns each. The leaf engages a single
side stud with an opposing receiver and is anchored by one upright
retained rectangular stud. The checks reject an LDU of misalignment,
body overlap, blocked stud sweep, incompatible directions, absent
anchors, protected space, unreviewed bracket receivers and cap
violations. Each accepted fixture was independently checked against a
full scan of its retained stock. Its canonical pose JSON, inventory,
LDraw, authored GLB and preview use the same geometry. The verified
contract covers nominal attachment and clearance.

[Part provenance and gauges](../../artifacts/v8/human-bust-64-v817/candidate-part-metadata.json) ·
[Mechanical fixture results](../../artifacts/v8/human-bust-64-v817/mechanical-fixtures.json) ·
[Authored fixtures](../../artifacts/v8/human-bust-64-v817/fixtures/)

## Controlled regional comparison

The frozen protocol uses 4 known locations, 7 development regions and
7 fresh regions. It uses generic criteria for protrusions, curvature,
elevated terminals, overhangs, reinforcement, exposed shell and absence
of a bounded upright witness. Prior seed exclusion used a 4 × 4 × 6
distance rule and new seed separation used a 9 × 9 × 13 rule. The
initial adapter pilot inspected whole-population geometry and anchor
presence. Printed example locations were excluded and the pilot did
not observe fresh mechanics or fidelity outcomes. The wider authored
appearance crops can overlap.

Each trial starts from Arm B. All three arms share the same spatial R2
control, which inherits the 24-owner, 10 × 10 × 12 extent, 650-shortlist,
six-growth-part and 0.6-second solver limits. Arm B additionally tries
four exact jumper options per seed. Arm C tries the two verified
lateral attachment types and screens up to two complete conflicting
owners, requiring mandatory centres and exact external engagements.
The geometry-only bracket and other diagnostic shapes cannot be
installed. These added checks exercise different search spaces while
sharing the same upright result, snapshot and hard part cap.

| Cohort | Upright screened / generated | Upright accepted | Jumper options / strict passes | Selected lateral options / strict passes | Accepted lateral |
| --- | ---: | ---: | ---: | ---: | ---: |
| Known | 434 / 434 | 0 | 16 / 0 | 96 / 0 | 0 |
| Development | 3,609 / 2,677 | 0 | 28 / 0 | 168 / 6 | 0 |
| Fresh | 3,094 / 3,052 | 2 | 28 / 0 | 168 / 15 | 0 |

The two upright controls recovered three unique adaptive shell centres
and three first-hit centres. The changes used seven additional parts
over two separate snapshots and verified no stock savings. At
`(49, 30, 2)`, a four-part net change recovered two centres and
improved local depth loss by 202.55 mm·rays. At `(28, 13, 15)`, a
three-part net change recovered one centre and improved local depth
loss by 52.45 mm·rays. Both improved absolute full-model depth loss
slightly. The first increased normalized full depth from
1.1704280537540686% to 1.1704334481917342%. The second reduced it to
1.1704236406638688%. Both retained the baseline head metrics,
silhouette and mean CIEDE2000.

All 21 permitted lateral probes collided with retained bodies or
conservative reservations. The two-owner screening attributed the
failures to immutable ground (5), mandatory centres requiring other
stock (11), too many intersecting owners (4), and an existing specialized
owner (1). No candidate reached regional installation. The report
keeps the exact forbidden cells and the required centres that would
have been removed. A broader multi-owner reconstruction remains
outside these measured trial bounds.

Across the 943-cell add-only diagnostic, 4070 produced 2,719 permitted
pair probes and 87087 produced 838. Retained body or envelope collision
rejected 2,633 and 802 respectively. All remaining probes lacked a
unique compatible upright anchor. There were no mechanically admitted
add-only pairs. Repeated poses can be counted against different target
centres in this diagnostic.

[Frozen protocol](../../artifacts/v8/human-bust-64-v817/frozen-protocol.json) ·
[Regional trials and rejection ledgers](../../artifacts/v8/human-bust-64-v817/regional-comparison.json) ·
[Population diagnostic](../../artifacts/v8/human-bust-64-v817/population-add-only-diagnostic.json) ·
[Upright transaction 49-30-2](../../artifacts/v8/human-bust-64-v817/upright-control-49-30-2/) ·
[Upright transaction 28-13-15](../../artifacts/v8/human-bust-64-v817/upright-control-28-13-15/)

## Transfer, promotion and reproduction

The two private local transfer inputs are the M7B duck and mansion.
They were chosen for curved organic and architectural geometry.
Their source provenance and hashes are frozen in the protocol.
Both models use a 16-stud width and the same 256-part combined cap
and 160-part subject bound for the locked construction comparison.
The empty-volume physical
probe at that scale is a separate reachability bound. The analytic
permission controls cover sloped and curved surfaces, thin material,
openings, offsets and ambiguous volume classification.

| Source | Upright parts | Shell covered | Reinforcement covered | Full depth loss | Mean CIEDE2000 | Exposed centres outside optimistic upright bound |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Duck | 169 | 953 / 3,203 | 52 / 96 | 3.78631% | 32.20563 | 0 |
| Mansion | 183 | 1,145 / 2,079 | 0 / 0 | 3.58217% | 31.96288 | 30 |

Both packed controls passed independent nominal and export validation.
The mansion produced 40 strict 4070 poses and eight strict 87087
poses, with zero reachable upright anchor planes for either family.
The expanded arm left both locked assemblies at their baseline scores
under the tested rule. Real-source probes were limited to exposed
centres outside the optimistic upright bound.

The separate three-part analytic comparison uses one shared footing.
Upright and lateral variants both covered all seven required centres.
With actual authored meshes, the upright control had lower five-view
depth loss on both the square overhang (59,767.47 vs 116,960.00 mm·rays)
and the continuous sloped overhang (77,020.80 vs 134,213.33 mm·rays).
The lateral pair correctly rejected the protected opening. Identical
centre coverage concealed a substantial continuous shape difference.

Promotion still requires all 16,846 adaptive shell and 4,084 adaptive
reinforcement centres. The four historical minima are 39,948 and 2,626
full, and 9,293 and 971 head. The head normalized depth cap remains
0.7161721780731636%, with the full-depth, silhouette, colour, normal,
mechanical, export and visible-improvement gates fixed. The principal
run also required two validated inaccessible regions, two validated
regions outside the known four, two fresh wins with ≥1,000 mm·rays of
authored depth gain per win, and at least eight additional unique
adaptive centres in those wins. The regional gate failed. No combined
full-bust experiment or new promotion was attempted.

The next benchmark should use several distinct source geometries and
freeze their assessment before comparing construction policies. A
separate 72-stud control can help distinguish strict material
discretization from attachment constraints. Keep the 64-stud scores,
scale and policy archived.

[Transfer outcomes](../../artifacts/v8/human-bust-64-v817/transfer-geometry.json) ·
[Matched analytic builds](../../artifacts/v8/human-bust-64-v817/analytic-transfer.json) ·
[Principal gate](../../artifacts/v8/human-bust-64-v817/principal-decision.json) ·
[Run state](../../artifacts/v8/human-bust-64-v817/run-state.json) ·
[SHA-256 manifest](../../artifacts/v8/human-bust-64-v817/artifact-manifest.json)

## Runtime and verification

| Supervised stage | Child wall time | Peak working set |
| --- | ---: | ---: |
| Frozen reference and GLB audit | 58.08 s | 684.5 MiB |
| Cohort and protocol freeze | 0.94 s | 163.5 MiB |
| Regional comparison, controls, and population diagnostic | 131.38 s | 861.8 MiB |
| Real-source transfer | 18.73 s | 267.2 MiB |
| Matched analytic builds | 4.30 s | 128.4 MiB |

Total recorded child time was 213.42 seconds. The 1,500 MiB working
set limit is checked at bounded checkpoints. Each subprocess has a
separate wall deadline. The final audit rehashed 108 manifest entries
and decoded all five authored PNGs. The trial archives retain the two
reference pilots, the initial regional run, and the analytic footing
pilot. The last pilot exposed that the upright packer had to reserve
the shared plate explicitly to keep the footing matched.

The 220-test targeted V8, connector, geometry and LDraw suite passed.
Backend Ruff lint, formatting of changed Python files, app and runner
mypy, and the local Docker build passed. The broader backend run
with Windows loopback access exceeded its 240-second limit.
PostgreSQL integration was excluded.

Git inspection was read-only on
`feature/conversion-fidelity-improvements`. The status comparison
found only the expected V8.17 paths. Earlier tracked modifications,
untracked research code, and historical artifacts were preserved.

### Windows CMD

From the repository root, with the locked backend environment and
Studio installed. Use a new output directory for each reproduction.

```cmd
cd backend
set "V817_SOURCE=C:\Users\Regan\Desktop\lego-fidelity-experiments\inputs\sam_altman.glb"
set "V817_STUDIO=C:\Program Files\Studio 2.0"
set "V817_OUTPUT=..\artifacts\v8\human-bust-64-v817-reproduction"
.venv\Scripts\python.exe -B -m scripts.run_geometry_first_v817 "%V817_SOURCE%" --studio "%V817_STUDIO%" --output "%V817_OUTPUT%"
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check app\conversion\ldraw_importer.py app\conversion\v817_screening.py app\conversion\v817_lateral.py scripts\run_geometry_first_v817.py scripts\v817_evidence.py scripts\v817_regional.py tests\test_v817_lateral.py
.venv\Scripts\mypy.exe app
.venv\Scripts\mypy.exe -m scripts.run_geometry_first_v817 -m scripts.v817_regional -m scripts.v817_evidence --explicit-package-bases --follow-imports=silent
set "TEST_DATABASE_URL="
.venv\Scripts\python.exe -B -m pytest -q -m "not postgres_integration" --basetemp ..\artifacts\v8\pytest-v817-reproduction
cd ..
docker build -t image-to-lego-api:local backend
git --no-optional-locks status --short --branch
git --no-optional-locks diff --check
```

| Changed paths | Responsibility |
| --- | --- |
| `backend/app/conversion/v817_screening.py` | Geometry-only screening and exact candidate poses |
| `backend/app/conversion/v817_lateral.py` | Contact, clearance and grounded leaf validation |
| `backend/app/conversion/ldraw_importer.py` | Opt-in declared winding for the local Studio source |
| `backend/scripts/run_geometry_first_v817.py` | Study supervision, frozen protocol, audit and regional comparison |
| `backend/scripts/v817_evidence.py` | Part evidence and authored export audit |
| `backend/scripts/v817_regional.py` | Owner checks, matched appearance and transfer |
| `backend/tests/test_v817_lateral.py` | Focused nominal contract regressions |
| `docs/architecture/geometry-first-v8.md` and this report | Offline architecture and results |
