# M12A.1B: colour and interface evidence (incomplete)

The later [M12A.1B.1 follow-up](expanded-lego-catalogue-milestone-12a1b1.md) qualifies the nominal receiver grids and experimental assemblies. The text below records the earlier checkpoint.

The requested mechanical and automated packing qualification is **not complete**.
All eight entries remain `visual_only`, outside the production fitter and the
experimental assembly. This follow-up adds black (`ldraw:0`, BrickLink colour
11) to each identity's verified design-family palette, and checks source-level
stud and underside features. It does not establish exact mould-specific colour,
receiver compatibility, current stock, or commercial availability.

| Part | Black appearance evidence | Source studs | Underside primitives | Mechanical / packing / audit |
| --- | --- | ---: | --- | --- |
| 3009 | [BrickLink](https://www.bricklink.com/catalogItemIn.asp?P=3009&colorID=11&in=A&ov=Y&srt=0&srtAsc=A&v=0) | 6 | 5 small tubes | Not qualified |
| 3008 | [BrickLink](https://www.bricklink.com/catalogItemIn.asp?P=3008&in=A&itemYear=2001&v=3) | 8 | 7 small tubes | Not qualified |
| 2456 | [BrickLink](https://www.bricklink.com/catalogItemIn.asp?P=2456&colorID=11&in=A) | 12 | 5 ring tubes | Not qualified |
| 3007 | [BrickLink](https://www.bricklink.com/v2/catalog/catalogitem.page?P=3007) | 16 | 7 ring tubes | Not qualified |
| 3666 | [BrickLink](https://www.bricklink.com/catalogItemIn.asp?P=3666&colorID=11&in=A) | 6 | 5 small tubes | Not qualified |
| 3460 | [BrickLink](https://www.bricklink.com/catalogItemIn.asp?P=3460&colorID=11&in=A) | 8 | 7 small tubes | Not qualified |
| 3795 | [BrickLink](https://www.bricklink.com/catalogItemIn.asp?P=3795&catID=927&in=A&v=3) | 12 | 5 ring tubes | Not qualified |
| 3034 | [BrickLink](https://www.bricklink.com/catalogItemIn.asp?P=3034&in=A&v=3) | 16 | 7 ring tubes | Not qualified |

Sources were inspected through indexed BrickLink Known Colors/appearance pages.
Those are catalogue design-family assertions; 3009's catalogue notes different
cross-support depths and distinguishes other bottom-tube moulds. Similar moulds
and aliases were not admitted as separate identities. The evidence does not
establish that the exact LDraw underside variant was manufactured in black.

For each identity, the existing extractor found the entire expected upward stud
grid and the stated downward underside features in the preserved LDraw closure.
Tests check four rotated top grids. The underside primitive centres are between
stud centres and are not themselves the receiver grid: additional review and
assembly tests are required before applying the trusted rectangular contract.
The source manifest and authored assets remain unchanged. Machine-readable
feature coordinates are in ignored `artifacts/catalog-expansion/milestone-12a/m12a1b/source-evidence.json`.
No fixture packings were run, so no automated selection, comparison, independent
assembly audit or utility result is claimed. Browser, inventory, instructions and
exports remain future work.

Counts remain 37 catalogue identities and assets, 25 previously reviewed nominal
mechanical identities, 24 experimental assembly identities, 14 historical
conventional identities and 15 production fitter identities. All eight new
identities are colour-evidenced but mechanically restricted. The original 185
asset/source hashes and all eight expanded source-manifest closures match. Of 121
M11A freeze entries, only `part_coordinates.py` differs as already documented:
old SHA-256 `8e5ae783c5331e96dd3399f301c784ab706d749e792b950113125de7e25a7c3a`,
current `bca49981b96105f25bce1ae4bda8b478b4d45bf931c9929cec834c0e5031eb37`.
No historical freeze or M11B/M11C evidence was changed.

Changed in this follow-up: the eight colour lists in `lego_catalogue/parts.json`
and generated catalogue, `backend/tests/test_catalogue_12a1_sources.py`, the new
`backend/tests/test_catalogue_12a1b_evidence.py`, this report, a link in the M12A.1
report and the architecture plan. Existing uncommitted M12A.1 files are retained.

From repository root, Windows CMD:

```cmd
backend\.venv\Scripts\python.exe scripts\build_lego_catalogue.py
cd backend
.venv\Scripts\python.exe -m pytest -q tests\test_catalogue_12a1b_evidence.py tests\test_catalogue_12a1_sources.py tests\test_mechanical_connectors.py tests\test_part_coordinates.py tests\test_part_catalogue.py tests\test_lego_catalogue_pipeline.py tests\test_catalogue_6a3a_a2.py tests\test_catalogue_6a3a_a3.py
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
```

These checks passed (110 tests). No full regression, Docker build, frontend check,
historical treatment, paid service or cloud call was run.
