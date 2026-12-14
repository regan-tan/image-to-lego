# M12A.1B.2: opt-in conventional packing

The [M12A.1C follow-up](expanded-lego-catalogue-milestone-12a1c.md) exports these saved R1 results through downstream consumers.

The existing volume-first packer selected each of the eight longer identities in
dimension-matched qualification fixtures. All 18 complete R0/R1 assemblies
passed independent experimental assembly audits. This small controlled test is
not a real-model benchmark or evidence of physical strength.

R0 stock, in the unchanged historical order: `3001, 3002, 3003, 3010, 3622,
3020, 3021, 3004, 3022, 3710, 3005, 3623, 3023, 3024`. R1 is R0 followed by
`3009, 3008, 2456, 3007, 3666, 3460, 3795, 3034`. The packer expands rotations
and sorts candidate shapes by descending volume, part ID, then rotation, using its
existing score and tie rules. R1 is selected explicitly; the default stock and
colour remain historical. Both fixture arms specify black, the only currently
reviewed colour common to all 22 identities.

The fixture protocol was written before execution to ignored
`artifacts/catalog-expansion/milestone-12a/m12a1b2/protocol.json`. It fixes the
nine solid target dimensions, 8 x 2 x 5 grid, target origin `(0,0,2)`, 30-part
cap, 2,000,000 operation limit, volume-first scoring, empty protected set and
permission limited to target plus foundation. The identical reserved foundation
has two 2x4 plates at z=0 and three bridging plates at z=1; it is connected and
provides support to the subject. Coordinates are studs horizontally and plates
vertically. Full placements, relationships, coverage, work, timing and audit
records are in the adjacent `results.json`. No subject inventory was prescribed.

| Target (studs x studs x plates) | Cells covered R0/R1 | R0 subjects | R1 subjects | Parts R0 -> R1 (subject; total) | Operations R0/R1 | Runtime R0/R1 ms |
| --- | ---: | --- | --- | --- | ---: | ---: |
| 6 x 1 x 3 | 18 / 18 | 3004, 3010 | 3009 | 2 -> 1; 7 -> 6 | 76 / 52 | 1.48 / 1.07 |
| 8 x 1 x 3 | 24 / 24 | 3010 x2 | 3008 | 2 -> 1; 7 -> 6 | 64 / 52 | 1.07 / 1.02 |
| 6 x 2 x 3 | 36 / 36 | 3001, 3003 | 2456 | 2 -> 1; 7 -> 6 | 76 / 52 | 1.23 / 1.25 |
| 8 x 2 x 3 | 48 / 48 | 3001 x2 | 3007 | 2 -> 1; 7 -> 6 | 64 / 52 | 1.34 / 1.28 |
| 6 x 1 x 1 | 6 / 6 | 3023, 3710 | 3666 | 2 -> 1; 7 -> 6 | 76 / 52 | 1.44 / 2.70 |
| 8 x 1 x 1 | 8 / 8 | 3710 x2 | 3460 | 2 -> 1; 7 -> 6 | 64 / 52 | 1.04 / 1.01 |
| 6 x 2 x 1 | 12 / 12 | 3020, 3022 | 3795 | 2 -> 1; 7 -> 6 | 76 / 52 | 1.13 / 1.01 |
| 8 x 2 x 1 | 16 / 16 | 3020 x2 | 3034 | 2 -> 1; 7 -> 6 | 64 / 52 | 1.53 / 1.18 |
| 3 x 1 x 1 control | 3 / 3 | 3623 | 3623 | 1 -> 1; 6 -> 6 | 36 / 52 | 0.75 / 1.54 |

All arms had zero missing or excess permitted cells, five unchanged foundation
pieces, one grounded component and a successful independent complete audit;
termination was `complete`. The per-pose edges and actual colour and orientation
are preserved in the JSON. Timings are single local measurements and do not
establish a performance benefit. Each longer identity was selected in its
matching fixture. The negative control shows no part reduction and increased work.
The independently qualified 33 nominal identities and 32 experimental assembly
identities remain unchanged; catalogue and authored asset counts are 37, and the
production fitter remains 15.

Original 29 asset and 156 DAT hashes and the eight new source-manifest closures
matched. Of 121 M11A freeze entries, 118 match. `part_coordinates.py` and
`experimental_assembly.py` are the previously documented intentional extensions.
`packing_v8.py` now differs: old SHA-256
`df4fb6cae695d1ecc1429c206234cf268035ba234a3ca229535d05bf64353612`, new
`57253f3dbd7c209a3b5aec0cb3b0273b5ecf781490741d2773656d87d675c959`.
The change adds explicit stock and colour options, retaining the prior defaults
and scoring. The original freeze and M11B/M11C evidence remain untouched.
Default stock/order and deterministic packing are covered by focused regression
tests. No historical comparative treatments were rerun.

Changed in this slice: `backend/app/conversion/packing_v8.py`,
`backend/scripts/run_catalogue_milestone_12a1b2.py`,
`backend/tests/test_catalogue_12a1b2_packing.py`, this report, a reference in
the M12A.1B.1 report and the architecture plan. Prior uncommitted changes remain.

From repository root, Windows CMD; use a fresh output directory:

```cmd
backend\.venv\Scripts\python.exe scripts\build_lego_catalogue.py
set PYTHONPATH=backend
backend\.venv\Scripts\python.exe backend\scripts\run_catalogue_milestone_12a1b2.py artifacts\catalog-expansion\milestone-12a\m12a1b2-reproduction
cd backend
.venv\Scripts\python.exe -m pytest -q tests\test_catalogue_12a1b2_packing.py tests\test_catalogue_12a1b1_mechanics.py tests\test_mechanical_connectors.py tests\test_geometry_first_v8.py tests\test_v812_adaptive.py tests\test_v815_construction.py tests\test_part_catalogue.py tests\test_part_coordinates.py tests\test_joint_reconstruction_m11b1d.py tests\test_permission_first_m11c1c.py
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
```

The focused suite passed 157 tests. Ruff, formatting, mypy, deterministic catalogue regeneration and `git diff --check` passed. Full regression, Docker,
frontend, real-model comparisons and downstream integration were not run.
