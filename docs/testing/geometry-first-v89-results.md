# V8.9 geometry-first conversion results

V8.9 selected a 7,507-part refinement of the V8.7 bust. Three upright
patches reduced frozen head normalized depth loss by 0.00208858 percentage
points, approximately 0.276% relative, and also reduced full-bust loss.
The changes are localized. The bust uses strict historical protection
with zero experimental material exceptions.

## Frozen input and replay

The runner rehashed the original `sam_altman.glb` as
`498b297b44ba6b4fce1547454290be06d2cd6ea977e46c266ba2c7d4f00f4456`.
It verified the 64 × 64 × 160 subject grid, 512 mm width, frozen head ROI
and cameras, full-precision measurements, 7,498 canonical/LDraw rows,
122 inventory rows, 599 foundation placements, 10,223 connector edges
and 880 foundation interface edges against the saved checkpoint.

All 24 historical regions, candidate counts, first failures and evaluated
V8.8 outcomes reproduced. The 48 offset proposals were regenerated with
their original exact poses. Independent checks on each proposal found:

| Independent finding | Proposals |
| --- | ---: |
| Positive nominal volume in a historically protected cell | 48 |
| Unknown continuous boundary side at those intersections | 48 |
| Positive-volume nominal body collision with retained stock | 12 |
| Unverified stud clearance | 31 |
| Insufficient reviewed jumper receiver engagements | 48 |
| Both expected studs present even under the legacy connector geometry | 0 |
| At least one expected legacy stud present | 7 |
| Frozen depth gates pass on hypothetical geometry | 14 |

The first V8.8 failure was protected space for 40 proposals and a retained
body or reserved envelope for eight. Those eight also intersected protected
space later in the historical loop. The diagnostics distinguish exact
rectangular collision, nominal specialized hull intersection, and a
conservative specialized reservation. An unsigned nearest-source probe has
a distinct meaning from exterior intrusion. Each protected clip records its
nominal material volume, nearest surface sample, normal, unsigned maximum
bounds, topology proximity and archived visibility class. The matrix also
records exact anchor coordinates, neighboring stock, the verified black
jumper and cap, and incremental part count. Hypothetical depth trials were
excluded from installation and assembly export.

## Continuous permission and controlled validation

The policy certifies connected, outward-oriented, closed convex source
geometry using its original vertices, planes and faces. It checks topology,
convex supporting-plane agreement and minimum source thickness. The candidate
path intersects the exact nominal body with coarse permission cells, then
bounds the entire body once an exception is requested. Convexity lets the
maximum point-to-solid distance occur at a box corner. Adaptive interval
subdivision bounds exterior volume without a dense voxel field or an
invented signed distance. Unknown space, explicit openings, and intentional
hollow block permission. Outward displacement is limited to 0.6 mm,
the exterior-volume upper bound to 4 mm³ per exception body, and accumulated
exterior volume to 8 mm³. These are offline pilot thresholds fixed before
the bust experiment.

The 14 controlled cases include boxes, a wedge, a curved faceted surface,
thin closed material, a sheet, a shell and aperture, closely spaced
surfaces, flipped winding and a non-manifold edge. Both eligible cases
passed. All 12 prohibited cases were rejected. The certificate classified
both probes in six cases and abstained in eight. The legal half-stud box
case independently contains 3.2 mm³ of exterior material and returned a
3.2 mm³ interval to numerical precision. The curved fixture's tested body
clip has zero analytic exterior volume. The curved test certifies the
faceted source as supplied. Calibration gives no statistical guarantee
for general meshes or opening intent.

The bust archive indexes 28,504 cells, including 27,865 with valid samples.
It has 19,281 historical observed cells, including 9,660 excluded historical
observations. Among 2,369 excluded head observations, 2,326 have the
archived coherent crossing and visibility evidence. A further 8,129 exact
crossings are absent from the historical observed mask. The independent
topology query found 405 boundary edges and four non-manifold edges, with
709 indexed cell centers within 8 mm of these edges. Visibility and
orientation remain unsigned evidence. The source failed the certificate,
and opening intent remains unknown. No mask was expanded and no source
repair was applied.

## Joint reconstruction and regional ablation

The bounded joint search evaluates a primary hull, alternate vertical
origins, connector-aligned plate bridges, and two rectangular stock
tiling orders. It may remove up to four rectangular neighbors and uses
the existing 18-part patch cap. The mixed local check queries nearby
coarse buckets and retains specialized reservations where clearance
is unknown. It recognizes the section-reviewed 3023-to-15573 and
15573-to-3024 interfaces, keeps neighboring external contacts, and
requires the supporting stock to stand on independently grounded
legacy stock. It does not certify other stud pairs retroactively.
The original 15573 and 3024 exact poses, frozen coordinate mappings,
black palette and source-backed nominal stud clearance are retained.
The mixed fixture and joint replacement tests do not establish
real-world clutch or stability.

Each arm had a ceiling of 96 construction operations and three frozen ray
evaluations per region. The holdout was frozen before candidate evaluation
using the next 24 distinct high-error regions. A and B were evaluated on
both cohorts. C and D were gated on source certification and used zero
candidate or evaluation budget. Work counts include early rejections and
can differ within the same ceiling. Percentages below use unique
constructed options as the denominator.

| Cohort | Arm | Operations | Unique | Material pass | Mechanical pass | Jointly feasible | Multi-stock feasible | Rays | Frozen passes |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | A strict restricted | 567 | 169 | 121 | 24 | 15 | 8 | 8 | 4 |
| Original | B strict joint | 979 | 435 | 387 | 79 | 36 | 17 | 25 | 6 |
| Holdout | A strict restricted | 682 | 262 | 222 | 54 | 46 | 12 | 26 | 22 |
| Holdout | B strict joint | 1,386 | 730 | 690 | 128 | 77 | 26 | 49 | 27 |

No offset alternative passed on either cohort. The regional JSON preserves
paired outcomes, gain quantiles, first and independent failure counts,
estimated local alignment, cavity counts and part deltas. Scanline depth
was evaluated for individual arms. Regional colour and normal changes were
not independently re-rendered for every trial. The principal assembly
uses the actual frozen colour and normal measurements.

## Principal refinement

The strict upright arm supplied five opportunities across four seed cells
that beat the matched restricted option and had positive head gain.
The integrator keeps transactions in candidate snapshots and rebuilds
mechanics and frozen fidelity before publishing a checkpoint. It keeps
the original foundation positions and checks exact interface coordinates.
One of the final three patches was found when the accepted neighborhood
was reseeded. Newly visible pieces use verified manufactured colours and
compatible source first-hit samples where available.

| Seed | Selected change |
| --- | --- |
| (32, 35, 86) | Replaced three stock parts with six parts including one 15068 curved slope |
| (26, 40, 105) | Retiled one brick with six plates and added bonded exterior support |
| (28, 41, 105) | Added a bonded plate route after neighbor reseeding |

| Frozen metric | V8.7 | V8.9 |
| --- | ---: | ---: |
| Full normalized depth loss | 1.173422755757% | 1.173002912666% |
| Head normalized depth loss | 0.755954028133% | 0.753865450603% |
| Full frozen depth loss (mm·rays) | 1,805,267.289074 | 1,804,611.334941 |
| Head frozen depth loss (mm·rays) | 1,262,548.860628 | 1,259,287.054878 |
| Head silhouette IoU | 0.968786672876 | 0.968863111872 |
| Head mean shared-ray depth error (mm) | 3.573190167489 | 3.563433171012 |
| Head visible-surface P95 (mm) | 5.570045167521 | 5.544871338746 |
| Head mean CIEDE2000 | 9.967741710699 | 9.966623406989 |
| Head front normal discrepancy (degrees) | 45.564808505001 | 45.564808505001 |
| Head side normal discrepancy (degrees) | 35.000513647496 | 35.010003311926 |
| Head missing rays | 6,260 | 6,206 |
| Head excess rays | 4,494 | 4,520 |

The slight side-normal regression and 26 extra head rays remain visible in
the frozen comparison. The supplemental side view records 62 recovered and
17 regressed rays, with 947.0 mm·rays of capped gain within its worst 5%
of V8.7 source-visible rays. The rear view records 342 improvements and
26 regressions. The front view has no depth change. The worst individual
side-ray regression reaches the 21.33 mm loss cap. These are view-level
diagnostics using a local normal-variation weight and a common union of
rays. They do not change the frozen acceptance metrics.

| Material and mechanics | V8.7 | V8.9 |
| --- | ---: | ---: |
| Total parts, 10,000 cap | 7,498 | 7,507 |
| Foundation parts | 599 | 599 |
| Foundation interface edges | 880 | 880 |
| Mechanical components | 1 | 1 |
| Connector edges | 10,223 | 10,236 |
| Missing planned shell cells | 1,767 | 1,762 |
| Missing head shell cells | 592 | 587 |
| Missing planned reinforcement | 128 | 128 |
| Missing observed head cells inside target | 290 | 285 |
| Retained intentional cavity cells | 67,603 | 67,603 |
| Unauthorized protected cells occupied | 0 | 0 |

The V8.9 subject has 43,024 cell-center occupations and 43,037 positive
nominal body intersections, including 39 partial cells. These alternate
measurements preserve the historical coverage definition. Foundation
geometry, exact 2,044 foundation engagement coordinates and the 880
part-to-part interface edges were verified. The assembly passed the
reviewed nominal mechanical contract. Physical stability and assembly
sequence remain unevaluated. Shell and reinforcement completion remain
incomplete. Specialized additions use the existing manufactured palette.
The experiment did not replace retained specialized parts whose alternative
engagements were outside the validated local registry.

The LDraw export and canonical poses reconcile all 7,507 identities,
transforms and colours with 123 inventory rows. The visual GLB decodes
1,832,414 authored triangles without proxy parts. Vertex positions, face
indices and encoded palette values were checked on GLB readback. The
supplemental artifact verification also independently recomposes the
LDraw transforms from serialized JSON. The matched colour and monochrome
views use authored geometry on both revisions. Clipped close-ups can show
coplanar surfaces at brick interfaces.

## Files and reproduction

- `backend/app/conversion/v89_boundary.py` implements the bounded
  candidate-specific permission prototype.
- `backend/app/conversion/v89_local.py` implements local joint search and
  mixed nominal-body and connector diagnostics.
- `backend/app/conversion/v89_experiment.py` replays and evaluates regions.
- `backend/app/conversion/v89_fixtures.py` calibrates permission and local
  mechanics.
- `backend/app/conversion/v89_measurements.py` computes supplemental per-view
  measurements and physical occupancy.
- `backend/scripts/run_geometry_first_v89.py` supervises the offline stages.
- `backend/scripts/v89_principal.py` validates and exports the principal assembly.
- `backend/tests/test_v89_local_reconstruction.py` exercises permission,
  reconstruction and mechanical diagnostics.
- `docs/architecture/geometry-first-v8.md` and this report record the design
  and results.
- `artifacts/v8/human-bust-64-v89/` contains the complete replay matrix,
  calibration, regional results, final checkpoint, exports, validation,
  inspection images, run state and SHA-256 manifest.

The regional replay used 496 nearest-point probes and 10,997,808 AABB
tests. Frozen verification took about 33 seconds and the regional stage
about 73 seconds. The second regional execution reproduced the outcomes
in 78.16 seconds and peaked at 394,051,584 bytes of working set. Arms A
and B used 8.42 and 21.55 seconds across both cohorts. Stage deadlines
were 120, 25, 170 and 220 seconds,
respectively. The first principal attempt failed to import the then
incomplete entry point. The second established the assembly checkpoint
but hit an optional SciPy dependency during GLB export. The corrected
export uses the project's existing dependencies and revalidated the
checkpoint. No stage deadline was increased. Peak working set was
unmeasured in the initial run. The run state records the retry timings.

All 94 targeted V8 conversion tests passed, including the capped-preview
regressions. Ruff repository lint, application mypy, changed-file formatting
and the local backend Docker build passed. The complete backend suite did not
finish. The Windows sandbox attempt stopped making progress in the
early API tests. The supervised retry outside that sandbox reached
approximately 15% before its 120-second deadline.

Use Windows CMD with the repository's Python 3.12 environment and the
frozen artifact directories in place. Select an empty output directory
for a complete reproduction. Use `--resume-principal` with that same
output directory to verify and export its saved principal checkpoint.

```cmd
cd /d C:\Users\Regan\Desktop\image-to-lego-reliability
git status --short --branch
set "V89_SOURCE=C:\Users\Regan\Desktop\lego-fidelity-experiments\inputs\sam_altman.glb"
certutil -hashfile "%V89_SOURCE%" SHA256
cd backend
.venv\Scripts\python.exe -m scripts.run_geometry_first_v89 "%V89_SOURCE%" --output ..\artifacts\v8\human-bust-64-v89-reproduction
.venv\Scripts\ruff.exe check .
.venv\Scripts\mypy.exe app
.venv\Scripts\ruff.exe format --check app\conversion\v89_boundary.py app\conversion\v89_experiment.py app\conversion\v89_fixtures.py app\conversion\v89_local.py app\conversion\v89_measurements.py scripts\run_geometry_first_v89.py scripts\v89_principal.py tests\test_v89_local_reconstruction.py
.venv\Scripts\python.exe -m pytest -q tests\test_geometry_first_v8.py tests\test_v83_refinement.py tests\test_v84_reconstruction.py tests\test_v85_foundation.py tests\test_v86_shell.py tests\test_v87_boundary_refinement.py tests\test_v88_physical_placement.py tests\test_v89_local_reconstruction.py
.venv\Scripts\python.exe -c "import subprocess,sys; subprocess.run([sys.executable,'-m','pytest','-q'],timeout=120,check=True)"
cd ..
docker build -t image-to-lego-api:local backend
git diff --check
git status --short --branch
```

The branch is `feature/conversion-fidelity-improvements`. Git commands
were read-only. The runner used the pinned local source and saved
artifacts. No paid services, production integration or deployment were
involved.
