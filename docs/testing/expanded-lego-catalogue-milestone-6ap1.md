# Milestone 6A.P1: protection compatibility remains blocked

Neither baseline is fully qualified and neither pilot arm was run. The historical
cavity mask is not an absolute prohibition on the stud boxes used by the current
experimental validator. A literal translation would reject existing studs in
both baselines. Compact storage would not resolve that semantic conflict. No
protection rule, cap, source, mask, baseline or pilot configuration was changed.

## Evidence and scope

The local, ignored `artifacts/catalog-expansion/milestone-6ap1/audit.py` and
`intersections.json` record the diagnostic, including every affected owner and
coarse coordinate. Run from `backend/` with `$env:PYTHONPATH='.'` and
`.\.venv\Scripts\python.exe ..\artifacts\catalog-expansion\milestone-6ap1\audit.py`.
The existing 6A.P preflight, not rerun here, records matching source, pose,
mask and protocol hashes, exact ordered placement/colour/transform replay and
the incomplete empty-protection mechanical probes. The 6A.P report remains
unchanged. This investigation ran the cavity inventory and the historical
foundation validator for both models; it did not complete a current protected
baseline audit or produce source/assembly overlays.

The frozen archives are `artifacts/v8/multi-source-v818/duck/frozen-masks.npz`
(SHA-256 `b6d8f1143c59a83446ac2c03dcf0c792e7dff56d75f8929ea044401e8e5a60dd`)
and `artifacts/v8/multi-source-v818/mansion/frozen-masks.npz` (SHA-256
`aa59c66c176c449113b0ffd4f0972ebe5d81d0a8676d0ebdebfe11d38eafb111`).
Each archive's target, observed, permission, adaptive shell/reinforcement,
cavity, historical shell/reinforcement and subject arrays are Boolean, in
`(x,y,z)` order, with respective shapes `(32,50,80)` and `(32,19,63)`.
True means membership of the named set, false non-membership; false is not
automatically exterior. Foundation permission is Boolean `(32,50,2)` and
`(32,20,2)` respectively. `roi` is float64 `(2,3)` physical bounds;
`surfacePriority` is uint8 on the subject grid, a diagnostic priority, not a
protection mask. Complete counts appear in the 6A.P preflight JSON.

## Historical to current contract

* `geometry_first_v8.classify_volume` classifies exterior separately from
  inferred/interior and observed surface. `v86_shell.plan_shell` erodes
  trusted interior within the target, excludes observed surface, and reserves
  reinforcement; the remaining interior is `hollow`. Thus cavity is a planned
  interior volume, not all exterior or all empty space. `v812_planning.adaptive_shell`
  retains this historical hollow and sets permission to historical shell OR
  reinforcement. `scripts/v818_benchmark.py:369` freezes those arrays.
* `locked_pack` and `v83_mechanics.inside_protection` require positive body
  cells inside permission. `AssemblyIndex.replace` also checks added body
  permission. In the V8.18 regional path, `review` checks added bodies and
  `verify_transaction` checks unchanged cavity **centre occupancy**, unchanged
  ground interface and equality of positive body cells outside permission to
  the inherited baseline (`v818_benchmark.py:674,714`; `run_geometry_first_v815.py:916`).
  The latter is cell-level equality, not an owner-specific grandfathering rule.
  `run_geometry_first_v814.py:463` has a separate older subset check when an
  inherited mask is passed. Neither establishes permission to introduce an
  arbitrary new stud into a cavity under the current pilot contract.
* `v813_coverage.center_occupancy` excludes studs; `v89_measurements.measure_physical`
  explicitly reports that studs and receiver clutch volume are excluded. Historical
  cavity counts are therefore body-centre diagnostics and transaction constraints,
  not a complete physical stud-volume audit. Historical permission remains a
  hard body constraint, while cavity also informs coverage metrics.
* `experimental_assembly.permissions` checks material permission against the
  reserved quarter-cell envelope, body coverage against explicit protected
  microcells, and conservative stud boxes against those microcells. `propose`
  and `complete_validation` both call that check. `specialised_qualification`
  and `mixed_stock_qualification` supply the reviewed body and stud geometry;
  `iterative_reconstruction` passes the protected set into `Assembly.build`.
  No exception for a particular historical owner is present. Its 100,000 limit
  bounds the explicit set length; stud checks also scan that set and charge
  validation work separately (`experimental_assembly.py:51,80,401,481`).

## Frames and measured intersections

The subject mask origin is the unlifted subject grid origin, in studs, studs,
plates; cell dimensions are `(8,8,3.2)` mm. The physical combined assembly
places the foundation at z plates `[0,2)` and translates the subject by two
plates (`v85_foundation.lift` and `validate_foundation`; `v85_run.py:247`).
Consequently subject cell `(x,y,z)` maps to physical cell `(x,y,z+2)`, or
quarter-cell indices `[4x,4x+4) × [4y,4y+4) × [4z+8,4z+12)`; its physical
lower corner is `(8x,8y,3.2(z+2))` mm. For example Duck owner 19 is a 3001
at subject `(16,20,1)`, rotated 90 degrees; its stud-box intersection with
cavity `(16,23,4)` lies in physical coarse cell `(16,23,6)`, whose lower
corner is `(128,184,19.2)` mm. The subject/source evaluation frame removes
the foundation lift (`v85_run.py:416`). This mapping is supported by code and
the existing exact pose replay, but a fresh source/assembly overlay was not
produced here.

For these rectangular baselines, the body envelope is the nominal body. The
audit intersects each unlifted body envelope with the cavity, and each lifted
conservative stud box with translated cavity cells using floor/ceil half-open
ranges. It reports owner/cell hits, not unique physical volume or measured
cylindrical stud volume. Boundary-only contacts and positive-volume subtleties
were not independently classified; floating-point floor/ceil can be
conservative at exact boundaries. The current validator also uses floor/ceil
microcell ranges for stud boxes, so these results establish a concrete reason
to investigate, not a completed fine-resolution oracle.

| Baseline | Cavity cells | Permission ∩ cavity | Archived subject centres ∩ cavity | Body owners | Stud-box owners / owner-cell hits |
| --- | ---: | ---: | ---: | ---: | ---: |
| Duck | 20,422 | 0 | 0 | 0 | 255 / 361 |
| Mansion | 1,739 | 0 | 0 | 0 | 27 / 67 |

The complete owner IDs, part identities, unlifted anchors, rotations and
overlapping cells are in the local JSON. No baseline body or reserved rectangular
envelope overlaps were found. Foundation occupies physical z below the translated
cavity; its body has no positive-volume intersection with that region. Foundation
stud boxes at the interface, boundary-only contacts, and exact physical stud
geometry were not separately audited. Existing subject stud-box overlaps were
not forbidden by the historical cavity-centre test; that is not evidence of an
owner-specific exception under the current contract. Newly added or increased
stud occupation is not justified by the historical centre test. Removing,
replacing or relocating an existing owner has no established current exemption.

## Baseline and blocker

Historical `validate_foundation` passed independently for each reconstructed
stock and frozen foundation with a 2,500-part cap. It checks foundation mask,
connectivity, ground attachment and preservation of internal subject edges.
The prior partial current-validator probes passed colours, material, pairwise
body/stud mechanics, grounding and support without protected cells, but this
does not prove the complete protected or retained-dependency contract. Duck
has 1,975 placements and Mansion 1,330. Neither is declared qualified.

Literal expansion requires 1,307,008 and 111,296 explicit microcells,
respectively, above the unchanged 100,000 set-size cap. More fundamentally,
using it as absolute protection would also prohibit the historical stud-box
occupations. Subtracting those cells would silently permit other owners or new
material there, and the historical cell-centre equality does not establish
owner-specific fine-volume grandfathering. The smallest proposed next step is a
reviewed pilot contract defining exact permitted inherited stud volumes and
owner/transaction behavior, followed by independent positive-volume and
boundary tests. If accepted, an opt-in compact mask with separate storage and
query-work bounds could then implement that contract in both validation paths;
it would be a changed pilot configuration, not the frozen original. No compact
adapter was implemented or correctness tests claimed in this investigation.

There are no candidate funnels, matched fidelity measurements or authentic
before/after pilot images because neither arm ran. No new code affecting the
application was changed, so M4A–M6A.C regressions, 150-hash preservation,
catalogue parity, lint, mypy, full suite and Docker were not rerun. The only
tracked addition is this report; the diagnostic and its output are ignored local
evidence. The unrelated pre-existing untracked file was left untouched. No
paid or production services were contacted.
