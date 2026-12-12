# M10B: bounded support-aware replacement

## Scope and mechanism

This is an offline opt-in on the indexed iterative experiment. Defaults and
candidate scheduling remain unchanged. The existing planner first attempts its
empty support plan. Within the same per-candidate support-plan allowance, the
new mode can then inspect a single local conventional owner whose unmatched
studs actually intersect the candidate's reviewed conservative body. It retiles
that owner into verified one-stud columns, shortening an interfering column by
one plate. It retains the existing primary and its ordinary repacking, and
removes no more than one additional owner. The pre-existing removal, addition,
part, permission, protection, clearance, connectivity, dependency, transaction,
work and deadline limits apply. The transaction is only committed after the
existing independent audit and fidelity checks. A foundation or specialised
owner is not eligible for this additional removal; inherited protected-stud
owners are excluded. This is a narrow heuristic, not a general support solver.

The existing removal set is determined by overlapping rectangular envelopes;
repacking tiles their remaining cells, while support planning offers an empty
plan followed by limited grounded columns at reviewed receivers. Mechanical
validation uses continuous bodies and reviewed interfaces, rejects unmatched
stud penetration, and checks retained attachments and the full grounding and
connectivity graph. Consequently a missing support may be repairable by adding
a column; an obstructing stud on a removable conventional owner may be
repairable by the new retiling. A foundation, protected volume, unreviewed
interface, disconnected retained dependency or unsuitable placement cannot be
assumed repairable. Failure labels alone do not identify which situation holds.

## Development fixtures

The script writes its fixture manifest before executing either arm. Both use
black 3020 plates at (0,0,0) and (0,0,1), a 4 by 2 by 8 permission grid,
cap 30, identical candidate domains and the same independently specified
target for both arms. Wedge uses an independently specified triangular prism
at z=2..3 and admits 24299; curved uses an independently specified segmented
convex profile and admits 93606. These are development fixtures, not unseen
model evidence.

The wedge control accepted no transaction. The treatment removed the
non-foundation 3020 and installed six 3024 plates and a 24299 at (0,0,2),
rotation 270. Four alternative plans passed the incremental mechanical checks;
the accepted final state passed the separate independent audit.
Nominal mean loss fell from 3.030816 to 1.396029 mm per ray. This demonstrates
a new support arrangement and a fidelity improvement in this fixture. A
separate authored-mesh evaluation of the saved outputs changed from 2.902457
to 2.204570 mm per ray.

The curved control and treatment both accepted the same 93606 at (0,0,2),
rotation 0, without a support repair; both passed audit and had nominal loss
5.434107 mm per ray from 10.281970. The fixture therefore did **not** establish
a repairable curved obstruction as requested. Only the reviewed four base
receivers were used. This is a limitation of the fixture and cannot support a
claim that the mechanism repairs curved support. The gate for real-model runs
was met by the independently audited new wedge arrangement.
Authored loss was 5.163408 in both curved arms.

The fixture records were generated before adding charges for each examined SAT
pair and retiling column to existing validation-work counters. That accounting
change does not alter its candidate decisions, but its recorded work counters
do not include those later charges. The real-model treatment uses the amended
accounting.

M10D subsequently corrected the opt-in planner to charge inherited protected
owner discovery to the existing protection-work budget and check the deadline
while scanning those records. The results below are the original pre-correction
runs; their protection-work totals exclude that discovery. The correction can
cause an opt-in run to reach its existing limit earlier, so exact P1 work and
termination are not claimed to reproduce after it. The experiments were not
rerun; the default planner and the historical protection contract are unchanged.

## Matched model results

Both controls exactly reproduced the saved combined-stock M9B/M10A control
placements, candidate records, deterministic work, nominal loss, stop and
metrics. All four arms stopped at the 2,268-pose screening limit and passed
independent final audit. Each ended with one connected, grounded component and
one accepted, surviving transaction. Duck started with 1,975 parts and ended
with 1,978; Mansion started with 1,330 and ended with 1,333. The selected
placements were identical in P0 and P1: black 24307 at (16,11,19), rotation
270 for Duck, and black 24307 at (29,16,39), rotation 0 for Mansion. Neither
selected transaction used an additional owner.

| Model, either arm | Nominal local / whole | Authored local / whole | Authored missing / excess local | Authored missing / excess whole |
| --- | --- | --- | --- | --- |
| Duck | 3.926754 / 4.406835 | 3.954404 / 4.500514 | 5810 / 2939 | 8148 / 6464 |
| Mansion | 5.798719 / 4.839337 | 5.808346 / 4.876869 | 22869 / 5426 | 12035 / 22393 |

Authored whole-view IoUs in front/side/rear/top/opposite order were
0.945790/0.951573/0.945790/0.971279/0.951573 for Duck and
0.937058/0.903785/0.937058/0.841908/0.903785 for Mansion, unchanged between
arms. Treatment changes versus the equal-stock control were zero. Versus the
saved three-part B1 whole authored losses of 4.497491 and 4.878691, treatment
was respectively 0.0672% worse for Duck and 0.0373% better for Mansion.

| Model/arm | Original / alternative trials | Repair attempts / feasible | Validation / raster work | Search / audit seconds | Peak MiB |
| --- | --- | --- | --- | --- | --- |
| Duck P0 | 201 / 0 | 0 / 0 | 4,975,799 / 33,786,784 | 47.797 / 12.422 | 632.51 |
| Duck P1 | 201 / 12 | 12 / 2 | 5,114,253 / 34,721,216 | 50.500 / 11.360 | 639.25 |
| Mansion P0 | 119 / 0 | 0 / 0 | 2,953,711 / 21,423,730 | 33.812 / 10.000 | 590.57 |
| Mansion P1 | 119 / 0 | 0 / 0 | 2,975,545 / 21,423,730 | 34.406 / 9.969 | 595.74 |

Duck examined 1,102 nearby alternative owners, generated 12 plans and visited
66 retiled columns. Mansion examined 1,259 owners and found no qualifying
obstruction. The two feasible Duck repairs were 24307 at (15,11,21), rotation
0, and 24299 at the same position, rotation 180; both previously failed stud
clearance, then failed the unchanged fidelity selection policy with mean gains
of -7.9375 and -10.3250 mm. Feasibility did not improve the final model.
The ten other Duck alternative trials failed support reachability (eight) or
stud clearance (two).
Original-plan counts in P0 equal its total trials; P1 explicitly counts each
original and alternative trial. Full candidate failures, added parts, timings,
work and per-view results are in the ignored machine-readable records.

## Bounded diagnosis

The predeclared replay selects the first two first-state records per model for
each of stud clearance, support unreachable and a cavity label from the M10A S0
records, which also reproduce M9B D. It returned eight cases: two stud-clearance
and two support-unreachable poses per model. Their original plans remained
infeasible and the narrow alternative generated no plan. This does not prove
that other plans or owner removals cannot work. The predeclared cavity label did
not match the stored `protected cavity stud volume` wording, so no cavity cases
were sampled; classify those as insufficient evidence for this replay, not as
repairable. Absolute protected cavities and foundation owners are outside the
contract. Duck's two actual P1 cases above provide direct evidence of potential
repair under the contract, while most historical rejection labels alone remain
insufficient to classify. This deliberately small sample is not a prevalence or
generalisation estimate.

These results support retaining the mechanism as experimental. Given that its
real-model feasible repairs failed fidelity selection and the curved fixture
did not demonstrate the intended obstruction, independent eligible models and
a stronger curved control are better justified than promotion or further
parameter tuning. Authored evaluation remains important when comparing any
subsequent accepted arrangement. Neither audit nor connectivity establishes
physical strength or human assembly feasibility.

## Verification and reproduction

The focused regression run passed 289 tests; after adding an addition-limit
control, the support-specific file passed eight tests. These cover the new
retile, immutable foundation, removal/addition and part caps, permissions,
protected cells, exhausted plan allowance, deadline/work interruption and a
corrupted alternative audit. Existing focused assembly and qualification tests
cover retained dependency, unmatched studs, unreviewed receivers,
specialised-to-specialised attachment and rollback. Ruff, Ruff format check,
strict mypy and `git diff --check` passed. All 29 geometry assets and 156 DAT
files matched the saved hashes. The full backend regression and Docker builds
were not run, as requested.

The six-identity control and treatment runs below use fresh output paths and
require the existing frozen pilot inputs. The first command writes the fixture
definitions before either arm. The diagnosis reads M10A S0 records and writes
its sampling manifest before replaying cases. Run from the repository root in
Windows CMD:

```cmd
cd backend
uv run python -m scripts.run_catalogue_milestone_10b_fixtures --output ../artifacts/catalog-expansion/milestone-10b-replay/fixtures
uv run python -m scripts.run_catalogue_milestone_9b --model duck --arm D --output ../artifacts/catalog-expansion/milestone-10b-replay/duck-p0
uv run python -m scripts.run_catalogue_milestone_9b --model duck --arm D --output ../artifacts/catalog-expansion/milestone-10b-replay/duck-p1 --support-aware
uv run python -m scripts.run_catalogue_milestone_9b --model mansion --arm D --output ../artifacts/catalog-expansion/milestone-10b-replay/mansion-p0
uv run python -m scripts.run_catalogue_milestone_9b --model mansion --arm D --output ../artifacts/catalog-expansion/milestone-10b-replay/mansion-p1 --support-aware
uv run python -m scripts.diagnose_catalogue_milestone_10b --output ../artifacts/catalog-expansion/milestone-10b-replay/diagnosis
uv run ruff check .
uv run ruff format --check .
uv run mypy app
uv run pytest -q tests/test_support_retile.py tests/test_surface_prioritisation.py tests/test_catalogue_9b_protocol.py tests/test_iterative_reconstruction.py tests/test_specialised_reconstruction.py tests/test_specialised_qualification.py tests/test_mixed_stock_qualification.py tests/test_wedge_9a3_geometry.py tests/test_curved_93606_qualification.py
```

M10B changed these tracked or new files; the first two and architecture plan
already contained M10A work, which remains in the same files:

```text
backend/app/conversion/iterative_reconstruction.py
backend/scripts/run_catalogue_milestone_9b.py
backend/scripts/diagnose_catalogue_milestone_10b.py
backend/scripts/run_catalogue_milestone_10b_fixtures.py
backend/tests/test_support_retile.py
docs/architecture/expanded-lego-catalogue-plan.md
docs/testing/expanded-lego-catalogue-milestone-10a.md
docs/testing/expanded-lego-catalogue-milestone-10b.md
```

For a cumulative M10A plus M10B review, add the following pre-existing M10A
files to that explicit staging list:

```text
backend/app/conversion/surface_prioritisation.py
backend/scripts/inspect_m10a_first_state.py
backend/tests/test_surface_prioritisation.py
```

Ignored evidence and the unrelated pre-existing untracked file are not included.
No files have been staged or committed. The fixture's separately calculated
authored results are saved as `fixtures/authored-evaluation.json`; the fixture
runner itself records nominal results and audit evidence.
