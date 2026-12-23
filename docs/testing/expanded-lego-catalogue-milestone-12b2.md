# M12B.2 automated specialised placement selection

- **Mechanical validity.** All 12 final assemblies passed independent nominal audit. Each was fully grounded, had one connected component and preserved its frozen foundation.
- **Automated selection.** The B2 selector committed 3037 on the incline and 88930 on the broad curve. It enumerated 93273 on every B2 target. The bridge trials failed before scoring, and 93273 had no final placements. The flat control retained conventional stock in every arm.
- **Measured utility.** Compared with B1, B2 reduced local authored depth loss by 64.6% on the incline and 93.6% on the broad curve. Both met the frozen fidelity gate. The bridge's fidelity matched B1 and missed the improvement gate. The flat control passed its non-regression gate.

## Frozen comparison

`protocol.json` was saved before any arm completed. Its SHA-256 is
`a122cf0b7bb3d021e508a7a0dd82e2f1a56ddaf39026ba4d10836dfe5410c4a5`.
It records the exact conventional starting poses, foundation owners, grid and
allowed cells, protected microcells, seeds, analytic surface sections and source
frame hashes. The initial preflight detected conservative base-stud clearance
rounding at the bridge. The first draft is retained as
`protocol-invalid-preflight.json`. The protected band starts a quarter plate
higher in the primary protocol, still inside the opening. Each initial assembly
was validated before this protocol was sealed. The only attempted arm on the
first draft was B0 with admission disabled, and its baseline audit halted before
any arm result or specialised search.

The 14 conventional identities in packing-stock order are `3001, 3002, 3003,
3010, 3622, 3020, 3021, 3004, 3022, 3710, 3005, 3623, 3023, 3024`. The existing
iterative retiler uses exactly these identities in its established volume and
identity order. The 22-identity stock is an opt-in packer configuration. Using
it here would require changing the iterative retiler's palette and tie order.
All three arms use the 14-identity palette. The protocol also records the exact
ordered oriented retiling shapes.

| Arm | Ordered stock |
| --- | --- |
| B0 | 14 conventional identities in the order above |
| B1 | B0, then `54200, 3039, 3298, 93606, 24299, 24307` (M9B arm D stock) |
| B2 | B1, then `3037, 93273, 88930` |

B0 invokes the same iterative entry point with its conventional-only baseline
and disabled specialised admission. B1 and B2 use ordinary local enumeration
with the same four quarter turns, bounded anchors and deterministic order. Each
target has one fixed coarse region seed. The engine attempts the same retiling
and support plans, checks the same hard gates and ranks by its existing changed-ray
objective. No random seed is required. All arms have the same cap of 20 parts,
512 candidate operations, 1,536 trials, one transaction and a 60-second
cooperative search deadline. The grids are `7 × 5 × 7` studs/studs/plates and
all parts use verified design-family black. Search requires at least six
changed rays and 0.2 mm mean gain, applies the existing regional loss gate and
refreshes regional loss before publication. The five 128-pixel-square
orthographic directions are front, side, rear, top and opposite side. Local
views clip to the frozen subject region. Whole views use a fixed frame shared
by every target and arm.

The source targets use flat slabs, vertical extrusions and independent roof
functions. Coordinates below are in studs horizontally and plates vertically.

| Target | Independent roof and support |
| --- | --- |
| Incline | `z = 1.65 + 2.30 min(y − 1, 1)` across a four-stud-wide transverse strip. A 3020 plate supports the initial 3001 brick. |
| Bridge | `z = 2.55 + 1.40 (1 − ((x − 3)/2)²)` sampled every eighth stud. The underside steps from `z = 2` at the ends to `z = 3` in the centre. A 3710 foundation and two 3024 posts support a 3010 brick. The permissions and explicit protection preserve the opening below the bridge. |
| Broad curve | `z = 1.60 + 1.35 (1 − ((3 − y)/2)²)` sampled every eighth stud. The broad transverse roof begins above a full base. The initial assembly is three stacked 3020 plates, including the foundation. |
| Flat | `z = 4` over the same footprint and starting assembly as the incline. |

The frozen utility gate borrows M11C's 10% local-authored improvement scale
and M11A's 2% whole-depth regression and 0.005 per-view silhouette loss bounds.
The per-view check applies to every local and whole camera. For the flat control,
the gate allows at most 2% local and whole depth regression and requires zero
specialised substitution. Coverage, excess material and part count are reported
as separate diagnostics. The existing authored evaluator renders the pinned part
assets for every final placement. Nominal loss uses the established analytic
bodies and is reported separately.

## Selection and independent audit

The stable specialised order appends only the three explicitly listed IDs.
Candidate scoring uses the same qualified body triangles as assembly refresh.
The experimental validator uses the existing continuous collision, stud
clearance and support checks. Body permission uses positive-volume microcells
from the mapped facets, including the descending bridge roof, raised underside
and small roof fringe. The geometry cache retains its process-local contract and
full-pose keys. A fresh permission and geometry rebuild audited every final
assembly, with a separate mixed-stock fixture validation for each. The audit
compared the rebuilt graph to the committed graph, checked the final inventory
against its arm stock and matched every foundation pose to the frozen input. The
protected bridge opening required zero historical exception records.
`transaction-audit.json` checks retained-owner dependencies for all three
committed transactions against fresh initial and final support graphs.

| Identity | B2 proposals per target | Selected pose | Reviewed body and enabled interfaces |
| --- | ---: | --- | --- |
| 3037 | 32 | Incline, `(1, 1, 1)`, 0°, black | Two transverse prisms, eight base receivers, four upper studs |
| 93273 | 16 | Zero committed placements | Fourteen facets, two base end receivers, two disabled raised receivers, zero upper studs |
| 88930 | 32 | Broad curve, `(1, 1, 1)`, 0°, black | Six transverse facets, eight base receivers, zero upper studs |

All three identities entered actual B2 enumeration on all four targets. They
were outside the B0 and B1 candidate lists. The table counts the final outcome
per proposal, including selection. Trial-level counts, which include rejected
support-plan attempts for the same proposal, are in `summary.json` and `runs/`.
None of the new-identity trials ended at a connector, support or protection
gate on these fixtures. Negative tests exercise those gates independently.

| Target | Identity | Bounds | Material permission | Foundation / removal gate | Body collision | Score policy / outranked | Accepted |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Incline | 3037 | 8 | 22 | 0 | 0 | 1 / 0 | 1 |
| Incline | 93273 | 4 | 10 | 0 | 0 | 2 / 0 | 0 |
| Incline | 88930 | 8 | 22 | 0 | 0 | 1 / 1 | 0 |
| Bridge | 3037 | 8 | 24 | 0 | 0 | 0 / 0 | 0 |
| Bridge | 93273 | 4 | 10 | 0 | 2 | 0 / 0 | 0 |
| Bridge | 88930 | 8 | 24 | 0 | 0 | 0 / 0 | 0 |
| Broad curve | 3037 | 8 | 0 | 24 | 0 | 0 / 0 | 0 |
| Broad curve | 93273 | 4 | 10 | 0 | 0 | 2 / 0 | 0 |
| Broad curve | 88930 | 8 | 22 | 0 | 0 | 1 / 0 | 1 |
| Flat | 3037 | 8 | 22 | 0 | 0 | 2 / 0 | 0 |
| Flat | 93273 | 4 | 10 | 0 | 0 | 2 / 0 | 0 |
| Flat | 88930 | 8 | 22 | 0 | 0 | 2 / 0 | 0 |

The bridge's two aligned 93273 trials at `(1, 1, 2)`, turns 0° and 180°, both
displaced the 3010 brick. The existing retiler preserved its top course as a
3710 at `(1, 1, 4)`. Its underside begins at 12.800000 mm and intersects the
reviewed roof, which reaches 12.800128 mm. Both attempts were rejected and the
starting bridge survived intact. The retained end posts can support the bare
part in the diagnostic test. On the incline, broad curve and flat targets,
93273 passed mechanical trials for two poses each, then failed the ordinary
0.2 mm mean-gain gate. The measured gains were −3.755, −3.227 and −4.133 mm,
respectively. `bridge-rejection.json` records the rejected geometry and
retiling from the frozen run.

## Reconstruction measurements

Material counts use quarter-cell positive volume over the whole assembly,
including foundations. Studs are excluded. Coverage units are occupied target
cells, with independent missing and excess counts. Historical wedge permissions
retain their conservative envelope policy. Depth loss is in mm per ray, local
then whole. Work is candidates / trials / charged search-validation operations.
Times are observed search / independent final audit seconds and exclude metric
rendering. All B0 runs stopped at `admission disabled`. Both incline treatments
and broad-curve B2 stopped at `transaction limit`. The remaining B1/B2 runs
stopped at `regions exhausted`.

| Target / arm | Final identity usage | Covered / target | Missing / excess | Authored local / whole | Nominal local / whole | Transactions | Work | Seconds |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Incline B0 | 2 · 3020, 3001 | 1840/1840 | 0/208 | 3.6691 / 2.7618 | 2.6067 / 1.8465 | 0 | 0 / 0 / 0 | 0.000 / 0.047 |
| Incline B1 | 4 · 3020, 3039, 3004×2 | 1832/1840 | 8/104 | 3.2796 / 2.3762 | 2.2111 / 1.4623 | 1 | 108 / 124 / 6829 | 2.093 / 0.047 |
| Incline B2 | 2 · 3020, 3037 | 1824/1840 | 16/0 | 1.1622 / 0.9055 | 0.2450 / 0.1104 | 1 | 188 / 188 / 9305 | 3.015 / 0.047 |
| Bridge B0 | 4 · 3710, 3024×2, 3010 | 688/688 | 0/464 | 8.4019 / 6.7826 | 8.4019 / 6.1182 | 0 | 0 / 0 / 0 | 0.000 / 0.047 |
| Bridge B1 | 4 · 3710, 3024×2, 3010 | 688/688 | 0/464 | 8.4019 / 6.7826 | 8.4019 / 6.1182 | 0 | 108 / 144 / 6009 | 1.828 / 0.032 |
| Bridge B2 | 4 · 3710, 3024×2, 3010 | 688/688 | 0/464 | 8.4019 / 6.7826 | 8.4019 / 6.1182 | 0 | 188 / 252 / 8985 | 0.953 / 0.031 |
| Broad curve B0 | 3 · 3020×3 | 1376/1376 | 0/160 | 4.2129 / 3.0083 | 2.8331 / 1.8980 | 0 | 0 / 0 / 0 | 0.000 / 0.078 |
| Broad curve B1 | 3 · 3020×3 | 1376/1376 | 0/160 | 4.2129 / 3.0083 | 2.8331 / 1.8980 | 0 | 108 / 44 / 4362 | 0.515 / 0.063 |
| Broad curve B2 | 2 · 3020, 88930 | 1376/1376 | 0/16 | 0.2716 / 0.1808 | 0.2716 / 0.1808 | 1 | 188 / 84 / 7027 | 1.047 / 0.047 |
| Flat B0 | 2 · 3020, 3001 | 2048/2048 | 0/0 | 1.2516 / 1.0225 | 0.0000 / 0.0000 | 0 | 0 / 0 / 0 | 0.000 / 0.047 |
| Flat B1 | 2 · 3020, 3001 | 2048/2048 | 0/0 | 1.2516 / 1.0225 | 0.0000 / 0.0000 | 0 | 108 / 124 / 6720 | 2.188 / 0.062 |
| Flat B2 | 2 · 3020, 3001 | 2048/2048 | 0/0 | 1.2516 / 1.0225 | 0.0000 / 0.0000 | 0 | 188 / 188 / 9270 | 2.953 / 0.047 |

Authored silhouette IoUs are listed in frozen front, side, rear, top,
opposite-side order. Identical arms share a row. Full-precision per-view loss,
nominal IoU and authored silhouette missing/excess pixels are in the arm files.

| Target / arms | Local authored IoU | Whole authored IoU |
| --- | --- | --- |
| Incline B0, B1 | .9091, .7180, .9091, 1, .7180 | .9220, .7907, .9220, 1, .7907 |
| Incline B2 | .9091, .9191, .9091, 1, .9191 | .9220, .9509, .9220, 1, .9509 |
| Bridge B0, B1, B2 | .3292, .6500, .3292, 1, .6500 | .5050, .7547, .5050, 1, .7547 |
| Broad curve B0, B1 | .8696, .6512, .8696, 1, .6512 | .9000, .7585, .9000, 1, .7585 |
| Broad curve B2 | 1, .9725, 1, 1, .9725 | 1, .9815, 1, 1, .9815 |
| Flat B0, B1, B2 | .9091, .9091, .9091, 1, .9091 | .9220, .9302, .9220, 1, .9302 |

| Primary comparison B2 vs B1 | Local authored loss reduction | Whole authored loss reduction | Largest authored IoU drop | Utility gate |
| --- | ---: | ---: | ---: | --- |
| Incline | 64.56% | 61.90% | 0 | Pass |
| Bridge | 0.00% | 0.00% | 0 | Fail, local gain |
| Broad curve | 93.55% | 93.99% | 0 | Pass |
| Flat | 0.00% | 0.00% | 0 | Pass, no substitution |

On the incline, B2 gained fidelity and eliminated B1's 104 excess microcells
while adding eight missing microcells. Coverage moved from 99.57% to 99.13%.
The broad curve preserved complete coverage and reduced excess material from
160 to 16 microcells. B0 provides the starting conventional reference. The
other two pairings are recorded at full precision in `comparisons.json`.

## Integrity and reproduction

The executable counts are 40 catalogue identities, 40 authored assets, 36
broader nominally reviewed identities, 35 experimental assembly identities,
22 opt-in conventional packing identities, 14 historical conventional
identities and 15 production fitter identities. The original 29 authored
assets and 156 DAT files matched their stored SHA-256 values. The eight M12A
and three M12B closures and assets matched their manifests. The M11A freeze
still has 121 entries, with 113 exact matches. Six mismatches carry forward
from M12B.1B. The other two cover the explicit candidate integration. The
historical freeze and M11A, M11B, M11C and M12A evidence were preserved.

| Additional changed M11A entry | Frozen SHA-256 | Current SHA-256 |
| --- | --- | --- |
| `iterative_reconstruction.py` | `2df3e240bdf81dc4d0c71fead444b109dfec06000e1738e5ef123eeacc5295d3` | `110f4e72f60d24e63d93f065dc6aa84701c8ad1408eaf2d555e1e26135686a79` |
| `specialised_reconstruction.py` | `db6c81c4eaf55e78c98a66690138e72abcf17df41d7d4af0f44fb2e644adc85a` | `92177984035319012629375e78411e9f1d03ac2de861e8aa247c5f012d8d27c4` |

`integrity.json` records all eight discrepancies and the M12B.1B hashes. Of the
six carried forward, `experimental_assembly.py` and `specialised_qualification.py`
advanced for reviewed permission coverage. `mechanical_connectors.py`,
`mixed_stock_qualification.py`, `part_coordinates.py` and `packing_v8.py` match
their M12B.1B hashes. Exact stock membership, ordering, executed defaults and
joint configurations were checked with the focused suite and integrity audit.

All 572 focused tests passed. The suite covers candidate admission and order,
canonical rotations, source closures, qualified geometry and cache parity,
raised receiver and studless roof rejection, rollback, historical correction
and protection, joint and iterative behavior, authored fidelity and the frozen
synthetic fixtures. Ruff lint, Ruff formatting, strict mypy on the backend
app, byte-for-byte catalogue regeneration and whitespace checks passed. An
independent second execution reproduced the protocol bytes and all 12 arm
records apart from timing fields. The full backend test suite and Docker builds
were outside this slice. All experiments ran offline.

Changed versionable files are the four conversion modules named above that
advanced in this slice, `backend/scripts/run_catalogue_12b2.py`,
`backend/tests/test_catalogue_12b2_selection.py`, this report and the architecture
plan. The ignored `artifacts/catalog-expansion/milestone-12b/m12b2/` directory
holds protocol, arm records, audits, comparisons, hashes, test logs, exact
changed-file inventory and the replay. `focused-command.txt` records the complete
focused test invocation.

Windows CMD from the repository root. Use a fresh output path for reproduction.

```cmd
set PYTHONPATH=backend
set M12B2_EVIDENCE=artifacts\catalog-expansion\milestone-12b\m12b2
set M12B2_REPLAY=artifacts\catalog-expansion\milestone-12b\m12b2-repro
backend\.venv\Scripts\python.exe backend\scripts\run_catalogue_12b2.py freeze --output %M12B2_REPLAY%
fc /b %M12B2_EVIDENCE%\protocol.json %M12B2_REPLAY%\protocol.json
backend\.venv\Scripts\python.exe backend\scripts\run_catalogue_12b2.py run --output %M12B2_REPLAY%
fc /b %M12B2_EVIDENCE%\comparisons.json %M12B2_REPLAY%\comparisons.json
backend\.venv\Scripts\python.exe %M12B2_EVIDENCE%\check_integrity.py --output %M12B2_REPLAY%\integrity.json
backend\.venv\Scripts\python.exe scripts\build_lego_catalogue.py --output %M12B2_REPLAY%\catalogue-regenerated.json
fc /b backend\app\conversion\generated_part_catalogue.json %M12B2_REPLAY%\catalogue-regenerated.json
git diff --check
cd backend
.venv\Scripts\python.exe -m pytest -q tests\test_catalogue_12b2_selection.py tests\test_iterative_reconstruction.py tests\test_specialised_reconstruction.py tests\test_catalogue_93273_mechanics.py tests\test_catalogue_88930_mechanics.py tests\test_catalogue_3037_mechanics.py tests\test_historical_cavity_protection.py tests\test_joint_reconstruction.py tests\test_fidelity.py
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\mypy.exe app
```

This evaluation covers controlled local replacements with at most one
transaction per target. The 93273 result is specific to the frozen bridge and
retiling policy. The fidelity improvements quantify similarity on these
analytic targets. Physical buildability, real-model utility and downstream
export or instruction behavior require separate evidence.
