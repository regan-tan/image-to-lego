# M11B.1B expanded joint reconstruction: partial experiment

**Status: incomplete.** The expanded candidate adapter ran four matched sampled-occupancy fixtures and all eight returned optima passed independent mechanical audits. The requested pre-frozen source meshes, source depth frames and cameras were not prepared before solving, the diagonal authored evaluation was not completed, and the full pre-allocation, evaluation and memory limits were not implemented. The later authored checks below are exploratory and cannot establish the frozen continuation gate. No architectural superiority or production readiness is claimed.

## Method and results

All arms share a 4 x 2 x 4-plate domain, fixed black 3020 foundation, no protected cells, full material permission, cap of eight, and a quarter-stud by quarter-plate sampling grid. The runner saves the four analytic target sample sets and exact candidate lists in a protocol before solving; it enumerates permitted anchors and quarter turns, using square/rectangular symmetry only for conventional pieces. J0 has 120 conventional candidates; J1 has the identical 120 plus 154 specialised placements. The nonrectangular occupancy score uses the existing nominal centre samples. The runner records the protocol SHA-256 and all selected poses in ignored `m11b1b/results.json`; no candidate set was silently truncated. The protocol does not include the required source mesh hashes, cameras or depth frames.

| Fixture | J0 primary error | J1 primary error | J1 specialised inventory | Audits |
| --- | ---: | ---: | --- | --- |
| Incline | 144 | 128 | two 54200 | both passed |
| Curve | 152 | 120 | four 54200 | both passed |
| Diagonal | 96 | 96 | none | both passed |
| Flat | 0 | 0 | none | both passed |

All statuses were OPTIMAL with bound equal to objective. J0 had 2,390 conflicts, 1,040 support edges, 1,656 variables and 3,987 constraints; J1 had 15,193, 2,466, 1,810 and 16,894 respectively. Total generation/solve/audit elapsed approximately 4–5 seconds per J0 and 22–24 seconds per J1 on this machine; phases were not timed separately. The weighted objectives use different multipliers between arms. Selected specialised pieces are only 54200; no evidence here shows a curved or wedge piece is useful. Full poses and candidate counts are in the ignored results.

After solving, an exploratory existing-raster evaluation reconstructed the preserved incline, curve and flat analytic roofs as closed triangle meshes and chose five 160-pixel orthographic cameras. The curved roof is a piecewise planar approximation sampled every quarter stud. These post-solve choices do not satisfy the requested pre-freeze. Pooled union-ray authored loss was 2.318 to 1.785 mm on incline, 1.736 to 1.902 mm on curve, and 1.325 to 1.325 mm on flat. Pooled nominal loss was 2.593 to 2.444, 2.307 to 1.902, and zero to zero respectively. Thus lower sampled occupancy error did not imply an authored improvement on the curve. Curve side-view silhouette IoU fell from 0.9403 to 0.9190. Per-view depth, missing/excess counts, IoU and red/cyan authored silhouette overlays are saved in `posthoc-fidelity.json` and PNGs. The diagonal has no authored metric or image. Under these limitations the 5% two-of-three gate and non-regression requirements are **unresolved**; the post-solve curve regression would itself exceed the proposed non-regression threshold. The M11B.1A results and forced-slope diagnosis remain untouched.

## Correctness and bounds

The restricted exhaustive oracle now exercises all six specialised identities using four subsets each, including valid and rejected poses, and checks audited feasibility and objective agreement. Pair order is checked both ways, and dedicated tests cover unmatched stud clearance, disconnected elevated support, and retained final audit failure. These small cases do not prove completeness for all larger candidate universes. Existing contracts preserve asymmetric wedge geometry, restricted receivers and no specialised-to-specialised support.

The prototype keeps the existing 512-candidate limit and 60-second single-worker solver wall and deterministic limits. A 256-cell fixture-domain check was added after these runs; their 32-cell domain satisfies it. Existing pair, occupancy-membership and support-edge bounds remain, but geometry construction and constraint construction are not fully checked before allocation, the preparation deadline is cooperative, fidelity work has no explicit independent limit, and peak memory was not measured or capped. These gaps are a technical blocker to representing this as a fully bounded completed milestone.

Fresh focused/mechanical checks: 138 passed. All 29 JSON and 156 DAT snapshot hashes matched. Ruff, format and strict mypy were run; the final check status is reported in the response. Full regression and Docker were not run. Original ignored evidence, prior uncommitted files and the unrelated untracked file remain preserved.

Changed files include `backend/app/conversion/joint_reconstruction.py`, `backend/tests/test_joint_reconstruction.py`, `backend/scripts/run_joint_reconstruction_m11b1b.py`, `backend/scripts/evaluate_joint_reconstruction_m11b1b.py`, this report and `docs/architecture/joint-surface-structure-reconstruction.md`, alongside the earlier M11B.1A uncommitted files and M11A.3 whitespace correction. Nothing was staged.

Windows CMD from repository root:

```cmd
cd backend
.venv\Scripts\python.exe -m pytest -q tests/test_joint_reconstruction.py tests/test_specialised_qualification.py tests/test_mixed_stock_qualification.py tests/test_curved_93606_qualification.py
.venv\Scripts\python.exe -m scripts.run_joint_reconstruction_m11b1b
.venv\Scripts\python.exe -m scripts.evaluate_joint_reconstruction_m11b1b
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m ruff format --check .
.venv\Scripts\python.exe -m mypy app
cd ..
git diff --check
```
