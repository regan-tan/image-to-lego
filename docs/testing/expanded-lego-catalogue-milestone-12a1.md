# M12A.1: restricted source import (incomplete)

Subsequent black colour and source-interface evidence is recorded in the [M12A.1B follow-up](expanded-lego-catalogue-milestone-12a1b.md). The following is the original checkpoint.

This is a partial source and catalogue slice, not qualification of the requested
expanded conventional stock. The eight identities below are `visual_only` and
have no verified colours. They cannot be admitted to the production fitter or the
experimental assembly through this change. `visual_only` deliberately prevents
the generic rectangular mechanical rule from conferring unreviewed connectors.
No R0/R1 comparison or automated placement selection was performed.

| Identity | Nominal dimensions (studs x studs x plates) | Source / asset | Remaining qualification |
| --- | --- | --- | --- |
| 3009 | 1 x 6 x 3 | 3009.dat / 3009.json | All gates below |
| 3008 | 1 x 8 x 3 | 3008.dat / 3008.json | All gates below |
| 2456 | 2 x 6 x 3 | 2456.dat / 2456.json | All gates below |
| 3007 | 2 x 8 x 3 | 3007.dat / 3007.json | All gates below |
| 3666 | 1 x 6 x 1 | 3666.dat / 3666.json | All gates below |
| 3460 | 1 x 8 x 1 | 3460.dat / 3460.json | All gates below |
| 3795 | 2 x 6 x 1 | 3795.dat / 3795.json | All gates below |
| 3034 | 2 x 8 x 1 | 3034.dat / 3034.json | All gates below |

For every row, central registration and authored source mesh exist; manufactured
colour evidence, mould and BrickLink mapping review, stud and receiver review,
mechanical tests, four-turn placement parity, expanded stock admission, actual
packer selection, independent assembly audit, browser registration, inventory,
instructions, LDraw and GLB export, and experimental sourcing remain unverified.
The provisional BrickLink IDs do not confer sourcing permission. No commercial
availability or physical strength is claimed. These are unfinished reviews, not
assertions that the identities are unsuitable.

## Evidence and preservation

The previously pinned official LDraw complete archive, SHA-256
`5aa29ab0e89f8956922eb3ccee8bdc98b99c1b51f2766ca3419315b9ad210241`,
provides the eight source roots; each names James Jessiman as author and declares
CC BY 4.0. The [source manifest](../../part_geometry/milestone-12a1-source-manifest.json)
records all dependency and generated asset hashes. Twenty new DAT files were
added. Eight existing shared primitives differ in bytes from the archive; they
were preserved and the generated assets from the merged closure matched those
from the pinned archive byte-for-byte. The eight source frames use the long X
axis and centred origins; tests compare all source vertices against the authored
mesh and nominal extents, including the half-plate stud height. This does not
establish underside or connector eligibility.

The prior source snapshot verified all 29 assets and 156 DAT files. The M11A
execution freeze has 121 entries: 120 matched; the intentionally extended
`backend/app/conversion/part_coordinates.py` differs because it now names the
eight source frames. No historical hash or evidence was rewritten. The existing
29 catalogue records are retained; totals are now 37 records and 37 assets,
with the previous 25 nominally reviewed, 24 experimental assembly and 15
production fitter identities unchanged. The 14 conventional reconstruction
identities remain the historical stock; no expanded stock is enabled.

## Verification

The catalogue builder was run twice with identical output. The new eight
source-frame tests and the selected existing catalogue, mechanics, qualification
and coordinate tests passed (170 tests). Ruff check, Ruff format check and mypy
passed. These are offline tests; no provider or cloud service was contacted.
Frontend tests/build, downstream export checks, full regression, Docker and
historical treatments were not run. The original untracked file and ignored
M11B/M11C evidence were preserved.

Changed files: `lego_catalogue/parts.json`, its generated backend catalogue,
`part_coordinates.py`, eight geometry JSONs, eight root and twelve dependency
DAT files, the new source manifest and test, the existing catalogue-count test,
this report and the architecture plan. The ignored `artifacts/catalog-expansion/
milestone-12a/m12a1/reproduced/` contains the regenerated meshes.

Windows CMD from the repository root:

```cmd
backend\.venv\Scripts\python.exe scripts\build_lego_catalogue.py
backend\.venv\Scripts\python.exe scripts\import_ldraw_geometry.py part_geometry\ldraw_source artifacts\catalog-expansion\milestone-12a\m12a1\reproduced --part-ids 3009 3008 2456 3007 3666 3460 3795 3034
cd backend
.venv\Scripts\python.exe -m pytest -q tests\test_catalogue_12a1_sources.py tests\test_catalogue_9a_sources.py tests\test_specialised_qualification.py tests\test_mechanical_connectors.py tests\test_part_coordinates.py tests\test_part_catalogue.py tests\test_lego_catalogue_pipeline.py
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
```
