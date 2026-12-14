# M12A.1B.1: longer rectangular nominal mechanics

The subsequent [M12A.1B.2 report](expanded-lego-catalogue-milestone-12a1b2.md) records opt-in automated packing comparisons. The following describes the earlier mechanical checkpoint.

All eight identities are admitted to the offline experimental assembly validator
with upright integer-grid placement, four quarter turns and the existing black
colour scope. This is nominal geometric connectivity, not proof of strength,
clutch, load-bearing capacity, stability or human insertion feasibility. Exact
mould-specific manufacture in black remains unverified. There is no change to
production fitter or historical candidate stock, and no packing comparison was run.

| Part | Independent receiver source | Top studs / nominal receivers | Four-turn end-supported assembly |
| --- | --- | ---: | --- |
| 3009 | `parts/s/3009s01.dat` | 6 / 6 | 4 audits passed |
| 3008 | `parts/s/3008s01.dat` | 8 / 8 | 4 audits passed |
| 2456 | `parts/2456.dat` | 12 / 12 | 4 audits passed |
| 3007 | `parts/s/3007s01.dat` | 16 / 16 | 4 audits passed |
| 3666 | `parts/3666.dat` | 6 / 6 | 4 audits passed |
| 3460 | `parts/3460.dat` | 8 / 8 | 4 audits passed |
| 3795 | `parts/3795.dat` | 12 / 12 | 4 audits passed |
| 3034 | `parts/3034.dat` | 16 / 16 | 4 audits passed |

The independent records are from the community-maintained [LDCad Shadow
Library](https://github.com/RolandMelkert/LDCadShadowLibrary) at commit
`9b1131fb1991f8c0bfc072325e4e12f6271aba35`, by Roland Melkert / the LDCad
Shadow Library, CC BY-SA 4.0. The original raw records are retained under ignored
`artifacts/catalog-expansion/milestone-12a/m12a1b1/shadow/`; the existing
`artifacts/catalog-expansion/milestone-4a/shadow/LICENSE.md` retains its licence.
The 1-wide female snaps specify centred 6- or 8-position grids with square
section S 6; 2-wide snaps specify centred 6x2 or 8x2 grids with round section
R 6. Their entry planes are source Y=24 LDU for bricks and Y=8 for plates,
matching the existing calibrated receiver convention and standard stud snap.
These are female mating coordinates, not the centres of the underside tubes.
The source parts have the same 20-LDU repeated spacing and underside primitive
families as the existing 1-wide 3004/3622/3010 and 3023/3623/3710, and 2-wide
3002/3001 and 3021/3020 references. Three brick shadow records attach to the
identity-transform LDraw subpart. The shadow records predate some LDraw source
revisions; this review is limited to their common nominal interface geometry.

Raw shadow SHA-256, in table order:

```text
3009 eaf3f57d37f299d7f73847b1ef230212cf87c532b4b99d69bce63f261a61eadc
3008 253247d342419a4d6abfbeeb89957dd4d82734eccccc4ada58f00bd8a66722f2
2456 81aecac244d114b3a67f969f16e639131d21563d1ba760a2003ecc3ba5f42790
3007 d3b3635f4bb68fe5d1705a3e41ed012b62d5c16251554d593aea0a56f9e42195
3666 b398e150b74050ece45ea3b06b9e37bb55b3e91d41e348e24211f4955c62420a
3460 f004fad490f226e618ad94b82ff32936162dd822aec9faa4a7e9ebd3550d2efa
3795 433761785b4e50021fa08246a7075b839b0413be7c9b41e1456b5d886535296e
3034 2349216116112645966a764f479369076a2f8f9d3c3ccde4cfd499d61a1c1337
```

The existing rectangular resolver generates the matching nominal stud/receiver
grids from the central dimensions. The conservative body fills internal cavities;
separate stud-clearance checks allow only reviewed contacts. Each fixture places
two 1x1 plates beneath opposite footprint corners, the long part above them and
two 1x1 plates on its opposite ends. The independent audit rebuilds geometry,
permissions, pair checks and connectivity. The 32 audited results and actual
poses are saved in `artifacts/catalog-expansion/milestone-12a/m12a1b1/assemblies.json`.
Parameterized negative tests reject floating parts, overlap, unmatched stud
penetration against a wedge, wrong colour, permission and protection violations,
and out-of-bounds placements. Rectangular body occupancy and world receiver
grids are checked for all four turns.

There are now 37 central identities and 37 authored assets, 33 nominally reviewed
identities and 32 experimental assembly identities. The production fitter remains
15 parts, in the original order; `packing_v8.structural_parts()` remains the
original ordered 14. The packer uses `FITTER_PARTS`; historical specialised and
joint candidate paths retain their existing explicit stock. The experimental
validator deliberately accepts the eight additional identities when explicitly
supplied. Reconstruction selection, expanded stock and downstream compatibility
remain outside this task.

All 29 original geometry assets and 156 DAT hashes matched, as did the eight
new source-manifest closures and assets. Of 121 M11A freeze entries, 119 match.
The earlier `part_coordinates.py` mismatch remains old
`8e5ae783c5331e96dd3399f301c784ab706d749e792b950113125de7e25a7c3a`, new
`bca49981b96105f25bce1ae4bda8b478b4d45bf931c9929cec834c0e5031eb37`.
The shared experimental validator intentionally changed to add explicit IDs and
use the already qualified rectangular triangles for those IDs: old
`d8b31c5e64c31a606c0a4c44807d52c7a23fd26e753609e1d8da86b67673032c`, new
`4818cbdc7f7ba5dbecd9420427a09db42cff8603ba76ddf53bc9a7cc47705f9f`.
The frozen evidence was not rewritten; historical candidate ordering tests and
existing assembly tests passed. M11B/M11C saved evidence was not modified.

Follow-up changed `lego_catalogue/parts.json`, the generated catalogue,
`experimental_assembly.py`, the previous source test, the new mechanics test,
this report, the M12A.1B report link and architecture plan. Earlier uncommitted
M12A work and the unrelated untracked file remain present.

Windows CMD from repository root:

```cmd
backend\.venv\Scripts\python.exe scripts\build_lego_catalogue.py
cd backend
.venv\Scripts\python.exe -m pytest -q tests\test_catalogue_12a1b1_mechanics.py tests\test_catalogue_12a1b_evidence.py tests\test_catalogue_12a1_sources.py tests\test_mechanical_connectors.py tests\test_specialised_qualification.py tests\test_curved_stock_qualification.py tests\test_part_coordinates.py tests\test_part_catalogue.py tests\test_lego_catalogue_pipeline.py tests\test_catalogue_6a3a_a2.py tests\test_catalogue_6a3a_a3.py
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
```

The focused suite passed 248 tests; the expanded negative fixture test passed
again after adding unmatched-stud coverage. Ruff, formatting, mypy, deterministic
catalogue regeneration and `git diff --check` passed. No full regression, Docker,
frontend, historical treatments, paid provider or cloud service was run.
