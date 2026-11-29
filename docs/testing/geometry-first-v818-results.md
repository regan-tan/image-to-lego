# V8.18 multi-source reconstruction and resolution control

V8.18 reproduced the dependency and lateral-attachment findings on
the locked 64-stud bust. Widening the exact-boundary search from 24 to
48 owners produced no accepted bust improvements in nine frozen
regions. At 72 studs the matched fresh build reduced normalized head
depth loss by 10.8% relative to the fresh 64-stud build and used 6,582
combined parts. Its absolute visible-surface P95 increased. V8.9
remains selected, and V8.15 Arm B is the strongest evaluated 64-stud
construction checkpoint.

## Replay and frozen protocol

The private source digest was
`498b297b44ba6b4fce1547454290be06d2cd6ea977e46c266ba2c7d4f00f4456`.
The reference stage independently rebuilt the V8.9 and V8.15 Arm B
mechanics, frozen masks and fidelity. It verified the canonical poses,
LDraw, inventory, actual GLB triangles and palette. It replayed the
V8.16 graph exactly and checked all 108 manifest entries from V8.17.

Arm B retained 943 adaptive omissions, with 939 optimistic upright
routes in empty volume and zero optimistic direct add-only routes in
the fixed layout. The reproduced graph contained 652 bounded
retained-anchor witnesses. The remaining 287 empty-volume routes
lacked bounded witnesses. Four locations were intrinsically
unreachable in the finite reviewed upright repertoire. The V8.17
replay produced 21 material-permitted lateral proposals and zero
accepted changes. The graph permits mutually conflicting individual
routes, so 652 witnesses do not establish simultaneous feasibility.
The four intrinsic cells were `(12, 33, 3)`, `(27, 23, 158)`,
`(27, 30, 158)` and `(29, 27, 158)`.

The bust control keeps its original 512 mm width, 64 × 64 × 160
grid, head ROI, cameras, 599 foundation placements, 364 subject
ground placements and 2,044 exact foundation engagements. It uses
7,534 combined parts and retains 67,603 intentional cavity centres.
The benchmark also locked the M7B duck and mansion at 32 studs and
reused the archived analytic cylinder at 32 studs. Their scene hashes
and transforms are in the frozen protocol. Their respective geometries
exercise organic curvature and protrusions, architectural edges and
openings, and regular convex curvature. The 16-stud V8.17 trials
remain historical records. Cross-source arms share a 10,000-part
cap and match their own starting stock, cameras and masks.

[Diagnosis](../../artifacts/v8/multi-source-v818/diagnosis.json) ·
[Baseline replay](../../artifacts/v8/multi-source-v818/verified-baselines.json) ·
[Frozen protocol and source hashes](../../artifacts/v8/multi-source-v818/frozen-protocol.json)

## Regional reconstruction

The original spatial R2 policy is the search control. It retains its
existing boundary rules. The B tiers preserve every existing external
engagement at the same coordinate, polarity and retained owner. They
replay and extend the bounded dependency witnesses. They enumerate
strictly permitted poses, identify complete intersected owners and
add a dependent owner when every current ascending support would
disappear. The solver operates on the candidate stock and retained
boundary. Internally it values potential recovery of continuous
first-hit depth residuals from the frozen source view, then evaluates
the actual authored change. Whole-owner envelopes, inherited material,
manufactured colours and positive-volume permission constrain the
search.

| B tier | Owner limit | Extent, studs × studs × plates | Shortlist | Route poses per seed | Seeds per group | Solver wall / deterministic time, s |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| Small | 24 | 10 × 10 × 12 | 650 | 240 | 1 | 0.6 / 0.08 |
| Medium | 36 | 13 × 13 × 16 | 900 | 420 | 2 | 1.1 / 0.16 |
| Large | 48 | 16 × 16 × 20 | 1,200 | 600 | 3 | 1.8 / 0.24 |

Each tier uses one solver worker and a fixed random seed. The growth
bound is six parts per regional transaction. A cheap nominal review
checks the broader affected owner region. An additional common authored
crop uses the existing views and actual LDraw geometry. It requires
positive absolute depth gain and guards depth, silhouette, normals and
colour in each available view. Every admitted transaction also passes
a rebuild of the entire retained assembly and independent material,
ground, exact foundation and cavity checks. Rows are independent
trials against the locked initial stock. Larger search regions or visual
crops can overlap. Their results are never accumulated.

| Locked bust arm | Development screened / shortlisted | Fresh screened / shortlisted | Largest group | Nominal solver OPTIMAL / FEASIBLE / UNKNOWN | Accepted development / fresh |
| --- | ---: | ---: | ---: | ---: | ---: |
| Spatial R2 | 1,515 / 1,460 | 2,323 / 2,068 | 19 | 6 / 2 / 1 | 0 / 0 |
| B-small | 897 / 786 | 597 / 597 | 18 | 8 / 0 / 1 | 0 / 0 |
| B-medium | 1,365 / 1,320 | 2,342 / 2,248 | 23 | 7 / 0 / 2 | 0 / 0 |
| B-large | 1,571 / 1,571 | 2,735 / 2,735 | 48 | 6 / 1 / 2 | 0 / 0 |

Fifteen incumbents crossed original connector groups and one fragmented
connector paths. Other proposals failed nominal colour, normal or depth
checks, or failed authored depth or normal checks. The search returns
one incumbent for independent review per arm and site. An optimal
solver result is optimal only for its finite candidate model and
objective. A rejected optimum leaves open the possibility of a lower
ranked, valid assembly. A timeout or unknown solver result provides
no infeasibility certificate.

[Bust regional ledger, routes and rejection counts](../../artifacts/v8/multi-source-v818/bust/regional-ledger.json) ·
[Locked bust metrics](../../artifacts/v8/multi-source-v818/bust/results.json)

### Bottleneck evidence

| Candidate bottleneck | Evidence |
| --- | --- |
| Retained packing | The locked layout has zero optimistic add-only routes. Empty-volume upright reachability covers 939 of 943 omissions and the archive identifies 652 bounded individual witnesses, so the retained arrangement is the larger observed restriction under the tested repertoire. |
| Owner and support conflicts | On the bust, 15 incumbents violated original connector groups and one fragmented connector paths. Five route probes hit an immutable retained owner. The regions preserve existing interfaces and ground stock. |
| Candidate generation | B-large shortlisted all 4,306 screened bust placements, compared with 1,383 of 1,494 in B-small. Enlarging the shortlisted stock did not produce an admitted bust transaction. Missing compatible candidate families and alternative colour or support choices remain possible outside the finite pool. |
| Search limits | Six of the 36 bust trials ended with solver status UNKNOWN. The solver submitted a single incumbent for later mechanical and authored review. The results do not rule out a second feasible candidate. |
| Strict permission | The four intrinsic cells lack a permitted upright route. The bust route ledger recorded 14,493 permission or out-of-grid probe failures and 272 probes with a missing anchor plane. These are proposal counts with repeats across tiers. |
| Physical resolution | The matched 72-stud control lowers normalized depth loss, with higher absolute P95 and a different set of strict no-route centres. |
| Combined part budget | Arm B retained 2,466 open slots and fresh 72 retained 3,418. No accepted result was held back by the combined cap in these trials. The six-part local growth limit was a separate search bound. |

The ledgers record detected failures at their owning stage. Reasons
hidden inside an unqualified solver outcome cannot be assigned to
a particular mandatory centre or external engagement.

## Transfer across sources

All arms use identical geometry and assessment scale within each
source. Head scope is the whole grid for the 32-stud transfer
subjects. Full-depth and colour here use the original frozen
measurement definitions.

| Locked control | Grid | Combined / subject / foundation parts | Adaptive shell / reinforcement missing | Full normalized depth | Absolute depth, mm·rays | Silhouette IoU | Mean CIEDE2000 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Bust | 64 × 64 × 160 | 7,534 / 6,935 / 599 | 646 / 297 | 1.170428% | 1,800,063.30 | 0.901528 | 8.46013 |
| Duck | 32 × 50 × 80 | 1,975 / 1,956 / 19 | 957 / 273 | 1.465331% | 1,285,942.29 | 0.962174 | 6.34755 |
| Mansion | 32 × 19 × 63 | 1,330 / 1,249 / 81 | 556 / 114 | 1.357934% | 1,508,211.29 | 0.944008 | 11.72463 |
| Analytic cylinder | 32 × 32 × 96 | 5,395 / 5,259 / 136 | 26 / 240 | 0.969035% | 1,359,617.82 | 0.993831 | Source colour unavailable |

| Source | Sites, development / fresh | Spatial R2 accepted | B-small accepted | B-medium accepted | B-large accepted |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bust | 4 / 5 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Duck | 3 / 3 | 0 / 0 | 0 / 1 | 0 / 0 | 0 / 0 |
| Mansion | 3 / 3 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Analytic cylinder | 3 / 1 | 0 / 0 | 0 / 0 | 1 / 0 | 1 / 0 |

The duck has one accepted fresh B-small transaction at
`(0, 26, 20)`. It adds five parts and recovers five adaptive
centres. The authored depth improvement in the shared local crop is
1,051.02 mm·rays. The independently rebuilt model uses 1,980 combined
parts and has one foundation-connected component. Full normalized
depth moves from 1.465331% to 1.464395% and absolute depth loss from
1,285,942.29 to 1,284,891.27 mm·rays. Silhouette IoU and absolute P95
are unchanged, and mean CIEDE2000 increases from 6.34755 to 6.34801.
Neither widened tier matched the duck outcome. The mansion has no
accepted change in any arm.

The medium and large tiers both recovered the same cylinder
development region at `(2, 16, 95)`, with 4,400.00 mm·rays of local
authored depth improvement in each replay. This is one distinct
regional outcome. One additional part recovered four adaptive and
twelve historical shell centres. Full normalized depth fell from
0.969035% to 0.965088%, and absolute depth fell from 1,359,617.82 to
1,351,873.82 mm·rays. Silhouette and P95 were unchanged. The one
fresh cylinder site produced no accepted
change. Benefit transferred to a fresh duck site and a cylinder
development site. Wider search did not yield repeatable fresh gains
across source geometries.

All locked controls and both accepted regional exports had one
foundation-connected component and zero reported collisions,
unsupported, ungrounded, isolated or unevaluated poses. The duck,
mansion and cylinder locked controls have 70, 347 and 672 exact
foundation engagements respectively. The independent export audit
compares actual GLB meshes and palettes to exact LDraw poses.

[Multi-source baseline records](../../artifacts/v8/multi-source-v818/multi-source-baseline-comparison.json) ·
[Duck results](../../artifacts/v8/multi-source-v818/duck/results.json) ·
[Duck authored regional comparison](../../artifacts/v8/multi-source-v818/visuals/duck-regional-before-and-after.png) ·
[Mansion results](../../artifacts/v8/multi-source-v818/mansion/results.json) ·
[Cylinder results](../../artifacts/v8/multi-source-v818/cylinder/results.json)

## 72-stud resolution control

The separate resolution comparison constructs a fresh 64 and fresh 72
from the same source, alignment convention, adaptive packing policy,
colour assignment and cap. The smaller build separates resolution
from the substantial reconstruction history of locked Arm B. The
larger physical width is 576 mm. LEGO pieces retain their real
dimensions. Its ROI is the original head ROI uniformly scaled by
72/64 and its masks and foundation are regenerated.

| Metric | Locked Arm B, 64 | Fresh 64 | Fresh 72 |
| --- | ---: | ---: | ---: |
| Width, mm | 512 | 512 | 576 |
| Grid | 64 × 64 × 160 | 64 × 64 × 160 | 72 × 72 × 180 |
| Effective head width, studs | 22.13569 | 22.13569 | 24.90265 |
| Total / subject / foundation parts | 7,534 / 6,935 / 599 | 5,150 / 4,694 / 456 | 6,582 / 6,026 / 556 |
| Spare parts | 2,466 | 4,850 | 3,418 |
| Head / full normalized depth loss, % | 0.745951 / 1.170428 | 0.807292 / 1.186410 | 0.720230 / 1.127544 |
| Head / full absolute combined depth loss, mm·rays | 1,245,384.76 / 1,800,063.30 | 1,335,350.50 / 1,823,265.65 | 1,303,870.22 / 1,812,989.20 |
| Head / full shared-ray mean error, mm | 3.52163 / 4.45334 | 3.78306 / 4.53572 | 3.72632 / 4.61992 |
| Head / full visible symmetric P95, mm | 5.45962 / 39.04334 | 6.02306 / 39.04369 | 6.10871 / 42.87969 |
| Head / full visible symmetric P95 as % of width | 1.06633 / 7.62565 | 1.17638 / 7.62572 | 1.06054 / 7.44439 |
| Head / full silhouette IoU | 0.96886 / 0.90153 | 0.96402 / 0.89963 | 0.96612 / 0.90170 |
| Head / full mean CIEDE2000 | 9.96032 / 8.46013 | 10.14763 / 8.50818 | 9.92672 / 8.44387 |
| Full adaptive shell / reinforcement missing | 646 / 297 | 798 / 317 | 1,016 / 365 |
| Head adaptive shell / reinforcement missing | 298 / 70 | 425 / 199 | 536 / 219 |
| Full adaptive shell / reinforcement coverage | 96.17% / 92.73% | 95.26% / 92.24% | 95.27% / 93.30% |
| Head adaptive shell / reinforcement coverage | 93.35% / 94.61% | 90.52% / 84.68% | 90.69% / 88.98% |
| Full historical shell / reinforcement missing | 1,710 / 128 | 8,066 / 1,067 | 11,685 / 799 |
| Retained intentional cavity centres | 67,603 | 67,605 | 101,459 |
| Foundation-connected nominal components | 1 | 1 | 1 |
| Combined connector edges | 10,281 | 6,879 | 8,697 |
| Ground parts / exact foundation engagements | 364 / 2,044 | 366 / 2,076 | 431 / 2,547 |

Fresh 72 also lowered full normalized depth loss by 5.0% relative to
fresh 64. Its head normalized loss was 3.4% lower than locked Arm B.
Its absolute full and head combined losses were both higher than Arm
B, and absolute P95 was higher than either 64-stud build. The volume
masks have different denominators. Reachability found nine strict
upright no-route required centres at 72, compared with four at 64.
Both fresh assemblies independently passed nominal connectivity,
clearance, strict material, verified stock and export checks. The
72-stud control is a feasible resolution experiment with mixed
fidelity gains. It has no standing in the 64-stud promotion contract.

The supplemental front and side comparison decodes authored LDraw
triangles from all three exports and scales the 72-stud mesh into
the 512 mm comparison frame. In that shared frame, the fresh
64-to-72 combined depth loss decreased from 413,107.49 to
370,653.23 mm·rays and the sampled symmetric P95 decreased from
7.76774 to 7.07356 mm. This separate two-view result uses the
rendered frames and their sampling grid.

[Resolution results](../../artifacts/v8/multi-source-v818/resolution-comparison.json) ·
[Matched authored comparison](../../artifacts/v8/multi-source-v818/visuals/bust-matched-resolution.png) ·
[Width-normalized authored depth errors](../../artifacts/v8/multi-source-v818/visuals/bust-matched-resolution-depth-errors.png) ·
[Supplemental authored metrics](../../artifacts/v8/multi-source-v818/visuals/bust-matched-resolution-authored-metrics.json)

## Checkpoint and next experiment

V8.9 remains selected. The fresh 64-stud control fails the historical,
complete adaptive and head depth gates. The historical minima are
39,948 and 2,626 full, and 9,293 and 971 head. All 16,846 adaptive
shell and 4,084 adaptive reinforcement centres and a head normalized
depth loss at or under 0.7161721780731636% remain required. The
remaining frozen appearance, mechanics, export and visible-approval
thresholds also apply. The 72-stud control has a
separate scale, masks and promotion scope. The V8.18 regional protocol
did not schedule a combined reconstruction. Nominal attachment results
do not establish strength, tipping resistance or assembly sequence.

The next experiment should test a geometry-scored initial pack before
owners and connector partitions are frozen. Keep the existing multi-
source controls and compare that policy blind at a fixed scale before
running a new resolution sweep. Give the solver hard partition
constraints and a predeclared budget for alternate incumbents when
the first candidate fails authored review. The existing retrospective
regional results suggest that enlarging the same owner window alone
does not address these bottlenecks.

## Runtime and verification

| Stage | Successful child wall time | Peak working set |
| --- | ---: | ---: |
| Reference, witness and lateral replay | 103.47 s | 684.0 MiB |
| Frozen stock and protocol | 84.56 s | 359.3 MiB |
| Bust regional trials | 144.53 s | 349.7 MiB |
| Duck continuation and export | 55.48 s | 362.3 MiB |
| Mansion continuation | 27.11 s | 332.2 MiB |
| Cylinder continuation and export | 26.28 s | 642.3 MiB |
| Matched resolution assemblies | 77.36 s | 1,015.7 MiB |
| Authored views and materials | 54.72 s | 753.7 MiB |

Successful child stages totalled 573.52 seconds. Duck, mansion and
cylinder each reached a 155-second deadline first. Continuations
reused all completed sites, with the original solver and candidate
limits. The cylinder supervisor also encountered a Windows log
handle still held after the initial timeout. The recovered run
kept the original ledger and timed-out log. The supervisor now
stops the Windows process tree before archiving a timed-out attempt.
The 1,500 MiB working-set limit is checked at stage checkpoints.

The final independent audit verified 147 manifest entries, decoded
all 17 visual PNGs and rebuilt the GLB pose and palette comparison for
seven authored assemblies. Ruff lint and formatting, app and runner
mypy, the local Docker build and all 223 targeted tests passed.
The broader offline backend suite timed out after 240 seconds during
the existing conversion tests, with 184 passing outcomes recorded.
PostgreSQL integration was excluded. Git inspection remained read-only
on `feature/conversion-fidelity-improvements`.

[Run state and attempt ledgers](../../artifacts/v8/multi-source-v818/run-state.json) ·
[Export and render audit](../../artifacts/v8/multi-source-v818/quality-audit.json) ·
[SHA-256 manifest](../../artifacts/v8/multi-source-v818/artifact-manifest.json) ·
[Backend timeout log](../../artifacts/v8/v818-backend-verification.log)

## Windows CMD

Use the locked Python 3.12 environment, the existing private source,
Studio installation, M7B corpus, and the archived benchmark outputs.
Use a new output path to preserve completed experiments.

```cmd
cd /d C:\Users\Regan\Desktop\image-to-lego-reliability
set "V818_SOURCE=C:\Users\Regan\Desktop\lego-fidelity-experiments\inputs\sam_altman.glb"
set "V818_STUDIO=C:\Program Files\Studio 2.0"
set "V818_OUTPUT=..\artifacts\v8\multi-source-v818-reproduction"
certutil -hashfile "%V818_SOURCE%" SHA256
cd backend
.venv\Scripts\python.exe -B -m scripts.run_geometry_first_v818 "%V818_SOURCE%" --studio "%V818_STUDIO%" --output "%V818_OUTPUT%"
.venv\Scripts\python.exe -B -c "from pathlib import Path; from scripts.run_geometry_first_v813 import verify_manifest; print(verify_manifest(Path(r'%V818_OUTPUT%')))"
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check app\conversion\v814_retiling.py app\conversion\v816_dependencies.py scripts\run_geometry_first_v818.py scripts\v818_benchmark.py scripts\v818_visuals.py tests\test_v818_reconstruction.py
.venv\Scripts\mypy.exe app
.venv\Scripts\mypy.exe -m scripts.run_geometry_first_v818 -m scripts.v818_benchmark -m scripts.v818_visuals --explicit-package-bases --follow-imports=silent
for %F in (tests\test_v8*.py) do @.venv\Scripts\python.exe -B -m pytest -q "%F"
.venv\Scripts\python.exe -B -m pytest -q tests\test_geometry_first_v8.py
for %F in (tests\test_part_geometry*.py tests\test_ldraw*.py tests\test_mechanical_connector*.py tests\test_connector_evidence*.py) do @.venv\Scripts\python.exe -B -m pytest -q "%F"
set "TEST_DATABASE_URL="
.venv\Scripts\python.exe -B -c "import subprocess,sys; raise SystemExit(subprocess.run([sys.executable,'-B','-m','pytest','-v','-m','not postgres_integration','--basetemp','../artifacts/v8/pytest-v818-backend-reproduction'],timeout=240).returncode)"
cd ..
docker build --pull=false -t image-to-lego-api:local backend
git --no-optional-locks status --short --branch
git --no-optional-locks diff --check
```

Use the same command plus `--resume` to reuse a verified partial
archive with completed stages or a deadline-limited regional stage.

| File | Change |
| --- | --- |
| `backend/app/conversion/v814_retiling.py` | Bounded solver configuration, exact retained interface option, ray-weighted finite objective |
| `backend/app/conversion/v816_dependencies.py` | Bounded route, owner expansion, inherited-stock exclusion and proposal ledger |
| `backend/scripts/run_geometry_first_v818.py` | Offline stages, historical replays, deadline recovery and digest manifest |
| `backend/scripts/v818_benchmark.py` | Frozen cases, authored admission, per-source trials and resolution comparison |
| `backend/scripts/v818_visuals.py` | Authored renders, normalized views, depth errors, material and owner overlays |
| `backend/tests/test_v818_reconstruction.py` | Budget, rollback, exact interface, immutable material and appearance regressions |
| `docs/architecture/geometry-first-v8.md` and this report | Experimental protocol and results |
