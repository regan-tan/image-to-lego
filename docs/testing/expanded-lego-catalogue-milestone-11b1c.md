# M11B.1C exploratory joint versus sequential comparison

**Outcome: architecture attribution unresolved.** The diagonal source and all eight saved joint assemblies were evaluated, but no valid J2 B1 result was produced. The established M11A residual-region preparation requires three separated regions, which cannot fit its spacing rule in this 4 x 2 x 4 domain. B1 itself accepts a caller-supplied region list; this evidence does not prove that the B1 engine cannot operate with fewer regions. Using a different selection rule would change the comparison protocol, so no substitute control was made.

## Evaluation and provenance

The original runner specifies the diagonal source as `z < 3` for `x + y < 4`, otherwise `z < 1`, within the four-by-two-stud footprint. The new explicit oriented triangle surface represents that solid; it has consistent winding and a correct analytic volume, but its triangulation contains T-junctions and is not topologically watertight. It is used as a raster surface, not a watertight volume proof. Source meshes, camera parameters, depth/visibility arrays, input and pose hashes, protocol and evaluator hashes were saved before the J2 attempts in ignored `artifacts/catalog-expansion/milestone-11b/m11b1c/retry/`. The freeze is retrospective relative to J0/J1. The original posthoc file and all eight solver results remain untouched; no joint solver was called. The initial `m11b1c/` attempt was retained: it stopped on an overly strict comparison after normalising the foundation colour metadata. The `retry/` run preserved the exact original foundation object while normalising generated parts to verified black. Its recorded runner hash identifies the version used for that run; the runner was subsequently changed to accept a fresh output name and to sort imports, so the current file hash differs.

All eight saved assemblies were rebuilt and independently audited; all passed with one connected component. Nominal and authored meshes were rendered in the same five 160-pixel orthographic cameras as the previous exploratory evaluation, using the existing rasterizer and capped union-ray loss. Prior incline, curve and flat values reproduced exactly. Pooled loss is the sum of per-ray losses across views divided by the total union-ray count; this is not an unweighted view average.

| Fixture | Arm | Occupancy error | Pieces | Nominal loss mm | Authored loss mm | Specialised |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Incline | J0 / J1 | 144 / 128 | 3 / 6 | 2.593 / 2.444 | 2.318 / 1.785 | none / two 54200 |
| Curve | J0 / J1 | 152 / 120 | 3 / 7 | 2.307 / 1.902 | 1.736 / 1.902 | none / four 54200 |
| Diagonal | J0 / J1 | 96 / 96 | 5 / 5 | 1.642 / 1.642 | 2.726 / 2.726 | none / none |
| Flat | J0 / J1 | 0 / 0 | 3 / 3 | 0 / 0 | 1.325 / 1.325 | none / none |

Diagonal J0 and J1 are **not identical placements**: J0 uses 3022 at (0,0,2) and 3024 at (2,0,2), while J1 uses 3623 at (0,0,2) and 3023 at (0,1,2); their other pieces match. Their rendered metrics nevertheless coincide. For both, authored front/side/rear/top/opposite-side losses in mm were 3.351 / 4.116 / 4.089 / 1.153 / 1.569; silhouette IoU was 0.7932 / 0.9019 / 0.7932 / 1.0000 / 0.9019; missing pixels were 536 / 0 / 536 / 0 / 0 and excess pixels 288 / 816 / 288 / 0 / 816. All per-view values, pose hashes and authored red/cyan fixed-view overlays are saved alongside the frozen source frames.

The post-solve J1/J0 authored differences are approximately +23.0% relative improvement on incline, -9.6% on curve, and 0% on diagonal and flat. The curve side-view IoU fell from 0.9403 to 0.9190. The catalogue gate cannot be established prospectively and the observed curve regression fails its non-regression criterion; the slope selections do not demonstrate curve-family or wedge-family benefit.

## Sequential attempt

The V8.18 `locked_pack` path creates a new two-plate foundation using `build_foundation`. Running that builder on the specified ground produced a 3023 at z=0 and 3020 at z=1, instead of the single fixed 3020 at z=0, so using that full path would change the fixture. An additional attempt used its existing `pack_volume` with the fixed 3020 as a reservation, the original full permission, eight-part cap, existing `PACKING_LIMIT`, volume-first packing and existing 14-part rectangular stock. The coarse target was formed from the already frozen quarter-grid samples at each coarse cell centre; this is an exploratory discretisation and differs from the historical shell/reinforcement pipeline. The packer emits light-bluish-grey parts by default, so newly generated pieces were assigned the verified black palette after packing; the reserved foundation was preserved exactly.

For each fixture this actual packer returned the foundation and a 3001 at z=1; the assemblies independently audited as connected. Packing used 24 operations for incline and 16 for each other fixture, with approximately 0.11–0.19 seconds including region preparation. These are intermediate conventional assemblies, **not completed J2 controls**. The actual established `select_regions` raised `only 1 separated residual regions` for each; it requires three and enforces 9 x 9 x 13-cell separation, larger than the entire domain in every axis. Therefore expanded-stock B1 was not invoked and no J2 authored comparison exists. J1 versus J2 and the 5% architecture-development threshold remain unresolved. Changing the region selector, foundation or source demand merely to obtain a control would be a new experimental protocol.

## Resource limits and verification

The new runner checks at most 100 source frames, 100,000 source or assembly triangles per mesh and fixed 160 x 160-pixel cameras, checks a cooperative 120-second deadline during source and joint evaluation, uses existing bounded packing and independent audit work, and creates a new output directory exclusively. These are not complete requested bounds: there is no enforced overall pixel/work counter, per-camera deadline or output-byte budget, no hard memory cap, and no recorded peak memory. Work-limit outcomes are not all converted to structured results. General joint-solver pre-allocation limits remain unresolved. The focused and mechanical suites passed 132 tests; Ruff, formatting, strict mypy and git diff --check passed, and 29 JSON and 156 DAT hashes matched their snapshot. No full regression, Docker, paid provider or cloud service was used.

Changed files for this milestone: `backend/scripts/run_joint_reconstruction_m11b1c.py`, `backend/tests/test_joint_reconstruction_m11b1c.py`, this report, `docs/architecture/joint-surface-structure-reconstruction.md`, and `docs/architecture/expanded-lego-catalogue-plan.md`. Earlier M11B files, the M11A.3 whitespace correction and unrelated untracked file remain in the working tree. Nothing was staged.

Windows CMD, from repository root (choose a fresh run name to preserve all evidence):

```cmd
cd backend
.venv\Scripts\python.exe -m scripts.run_joint_reconstruction_m11b1c --run-name fresh-review
.venv\Scripts\python.exe -m pytest -q tests/test_joint_reconstruction_m11b1c.py tests/test_joint_reconstruction.py tests/test_specialised_qualification.py tests/test_mixed_stock_qualification.py
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m ruff format --check .
.venv\Scripts\python.exe -m mypy app
cd ..
git diff --check
```
