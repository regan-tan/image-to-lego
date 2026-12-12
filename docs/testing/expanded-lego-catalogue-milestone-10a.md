# M10A: surface-aware candidate scheduling

## Frozen design before treatment runs

S0 is the unchanged B1 combined-stock order. S1 groups the existing unique
domain by identity, interleaves each group's original order round-robin and
similarly interleaves permission-passing candidates before the existing
per-invocation planning cap. Exhausted groups are skipped. S2 uses the same
identity interleaving but sorts each identity's existing poses by its source
compatibility; ties use the original order. Neither mode rejects a pose on its
score or changes the final changed-ray objective, permissions, support,
retiling, mechanics, rollback or independent audit. Both are explicit opt-ins;
the B0/B1/B2/C1/C2 defaults are unchanged.

For each frozen orthographic regional view, sample every 16 pixels. A sample
requires the centre and its four adjacent pixels to be visible and finite; a
neighbour differing by more than 4 mm invalidates it. With pixel density `p`
and depth `d`, the physical gradients are `(d_right-d_left)*p/2` and
`(d_up-d_down)*p/2`. The canonical world normal is the normalized vector
`basis_depth - gradient_x*basis_right - gradient_y*basis_up`. Points use the
same orthographic basis, centre, pixel spacing and depth. This does not treat
visibility boundaries or depth jumps as curvature.

Candidate descriptors are face centres and unit normals from the actual
reviewed nominal body triangles at each identity and quarter turn. For source
samples within the nominal footprint and one plate of its vertical extent, use
at most 16 deterministically spaced samples. For sample `s` and face `f`,
compatibility is `abs(dot(n_s,n_f)) * exp(-abs(dot(p_s-p_f,n_f))/8 mm)`;
the pose score is the mean of the best face score for each sample. This uses
actual orientation and complementary wedge faces; multiple source normals and
candidate facets can express curvature. It is a heuristic, not an exact surface
distance, physical validity or selection score. Fewer than three samples or
uniform axis-aligned normals use deterministic balanced order. The 0.995 cosine
threshold defines that ambiguity. No parameters were selected from treatment
results.

The reviewed bound per ordering invocation is 2,436 domain poses, five views of
at most 160² pixels, at most 100 five-pixel stencils per view, 28 identity/turn
descriptors and 16 samples per pose. Each nominal descriptor has at most 72
faces. Eight regions and at most nine state iterations bound invocations at 72:
at most 180,000 examined stencil pixels, 175,392 pose scores and 2,016 geometry
descriptors in the absolute bound. A separate cumulative cap stops before more
than 5,000,000 sample/face comparisons; the existing 120-second cooperative
deadline is checked while sampling and scoring. This additional cap does not
increase any existing work allowance. Source pixels, valid samples, descriptors,
faces, pose scores, face comparisons, ordering count, retained descriptor bytes
and elapsed ranking microseconds are recorded. Descriptor bytes exclude transient
NumPy arrays; this is not a process peak-memory measurement. No extra raster or
collision operation is performed by ranking.

The existing frozen pilot supplies the same six black-compatible IDs, source
and pose hashes, permissions, three seeds, frame archives, 2,268 inspections,
756 per region, 96 planned per invocation, 768 candidates, 1,536 trials, eight
transactions, 2,500 part cap and other M9B limits. 4032 and 3941 remain excluded.
The original Duck and Mansion S0 runs exactly match their saved M9B D results
for ordered placements, transactions, candidate records, metrics, deterministic
work counters, stop and final audit. Results and limitations follow after the
four new opt-in runs.

## Results

All six runs stopped at the inspection limit and passed the independent final
audit. Replays of S0 after implementation also exactly reproduced the saved M9B
D deterministic results and default result fields. Values below are authored
whole-model loss in mm per ray; lower is better. Each result is one run, not a
statistical estimate.

| Model | S0 | S1 | S2 | Original three-part B1 |
| --- | ---: | ---: | ---: | ---: |
| Duck | 4.500514 | 4.499785 | 4.497479 | 4.497491 |
| Mansion | 4.876869 | 4.876869 | 4.875571 | 4.878691 |

Relative to S0, S1 changed Duck by -0.0162% and Mansion by 0%; S2 changed
Duck by -0.0674% and Mansion by -0.0266%. Relative to S1, S2 changed Duck by
-0.0513% and Mansion by -0.0266%. Relative to the original three-part B1, S2
changed Duck by -0.00027% and Mansion by -0.0639%. These small, model-specific
differences do not establish general improvement or justify a default change.

| Model/arm | Nominal local / whole loss | Authored local / whole loss | Parts | Transactions | Search / audit seconds | Peak MiB |
| --- | --- | --- | ---: | ---: | --- | ---: |
| Duck S0 | 3.926754 / 4.406835 | 3.954404 / 4.500514 | 1978 | 1 | 40.172 / 10.453 | 620.59 |
| Duck S1 | 3.925434 / 4.406340 | 3.952591 / 4.499785 | 1980 | 1 | 47.703 / 12.172 | 640.16 |
| Duck S2 | 3.904953 / 4.403753 | 3.932725 / 4.497479 | 1979 | 2 | 67.969 / 12.328 | 637.20 |
| Mansion S0 | 5.798719 / 4.839337 | 5.808346 / 4.876869 | 1333 | 1 | 31.063 / 9.437 | 596.53 |
| Mansion S1 | 5.798719 / 4.839337 | 5.808346 / 4.876869 | 1333 | 1 | 33.094 / 10.266 | 592.06 |
| Mansion S2 | 5.792907 / 4.838034 | 5.802544 / 4.875571 | 1335 | 2 | 51.485 / 10.672 | 597.64 |

Whole-view IoUs in front/side/rear/top/opposite order were Duck S0
0.945790/0.951573/0.945790/0.971279/0.951573, S1
0.945790/0.951722/0.945790/0.971279/0.951722 and S2
0.945790/0.951708/0.945790/0.971279/0.951708. All Mansion arms had
0.937058/0.903785/0.937058/0.841908/0.903785. Duck local missing/excess
counts were 5810/2939, 5614/3011 and 5798/2893; whole counts were
8148/6464, 8118/6482 and 8142/6458, respectively. Mansion local and whole
counts were 22869/5426 and 12035/22393 in all arms.

Duck S0 selected 24307; S1 selected 3039; S2 selected 3039 and 24307.
Mansion S0 and S1 selected the same 24307 pose; S2 selected 24299 and that
same 24307 pose. No 93606 was retained. Duck S2 had one eligible 93606 trial.
All selected parts were black. Full placements, per-view and per-identity
failure records are in the ignored run artifacts.

### Allocation and cost

In the following lists the ID order is 54200, 3039, 3298, 93606, 24299,
24307. Planned counts across the run were Duck S0 `[62,27,13,15,42,42]`,
S1 `[38,37,22,26,41,41]`, S2 `[52,52,41,37,54,52]`; Mansion S0
`[68,12,4,3,16,16]`, S1 `[72,12,4,3,16,16]`, S2
`[86,8,4,3,24,24]`. Eligible trial counts were Duck S0 `[20,11,2,0,4,4]`,
S1 `[8,16,4,0,5,4]`, S2 `[8,19,11,1,6,5]`; Mansion S0 and S1 both
`[4,0,0,0,4,4]`, and S2 `[4,0,0,0,6,6]`.

Initially each region enumerated `[252,252,260,268,252,252]` poses. S0
inspected `[124,120,128,136,124,124]` per region; both new modes inspected
126 per identity per visited region. First-state permission-passing counts by
region were Duck S0 `[96,24,13,17,44,44]`, `[0,0,0,1,4,4]`,
`[44,17,9,9,29,29]`; Duck S1 `[98,24,13,16,44,44]`, `[2,2,0,1,4,4]`,
`[46,19,9,9,29,29]`; Duck S2 `[94,23,9,6,28,28]`, `[40,42,21,22,45,47]`
before the second region accepted a transaction. Mansion S0 counts were
`[28,0,0,0,4,4]`, all zero, `[40,12,4,3,12,12]`; S1
`[30,0,0,0,4,4]`, all zero, `[42,12,4,3,12,12]`; S2
`[44,0,0,0,12,12]` before the first region accepted a transaction. Later
regions in those S2 states were not visited; they are not zero-permission
measurements. The baseline first-state counts were independently recounted.

Validation/raster work was Duck S0 4,975,799/33,786,784, S1
4,882,743/32,785,256, S2 7,211,032/46,069,196; Mansion S0
2,953,711/21,423,730, S1 2,972,783/21,423,730, S2
4,269,448/30,752,262. S2 ranking examined 20,000/17,500 source pixels,
retained 3,277/2,239 valid samples, scored 12,288/10,752 poses and made
1,985,664/1,925,856 sample-face comparisons for Duck/Mansion. It constructed
192/168 descriptors with 6,528/5,712 faces, retaining at most 59,856/55,440
descriptor bytes; measured ranking time was 1.031/0.922 seconds. S1 ordered
9,216 poses on each model. Its elapsed ranking counter rounded to zero at the
host clock resolution, so its actual ranking cost is not measurable here. The
5,000,000 comparison cap was not reached. S2 search took approximately 20
seconds longer than S1 on each model; different search histories prevent
attributing that entire difference to ranking.

Support reachability, stud clearance and cavity protection remain prominent
rejection reasons. The present two models and small changes do not establish a
need to redesign support; independent cases and additional evaluation are a
more defensible next step than choosing a new default from these results.
Geometric validity and audit success do not prove physical strength or assembly
feasibility.

## Reproducibility and verification

The ignored `artifacts/catalog-expansion/milestone-10a/` directory contains the
six run outputs, baseline replays, independent first-state counts and the
pre-treatment freeze manifest. Both ranking algorithm files matched their
frozen hashes at M10A completion; the iterative file was subsequently changed
for M10B. After treatment, the runner was corrected to omit the optional
`schedulingMode` field for the default mode, preserving its original output
schema, and a comparison-cap regression test was added; their current hashes
therefore differ from the freeze manifest. Neither change altered treatment
ranking or the treatment results. Source assets and reviewed parts are not
modified. No production conversion route or default scheduler was changed.

Verification: `uv run ruff check .`, `uv run ruff format --check .`, and
`uv run mypy app` passed. The focused surface-prioritisation, M9B protocol,
iterative reconstruction, specialised and mixed-stock qualification, M6A.2
baseline/pilot, M9A source and wedge geometry, round 4032 and curved 93606 test
files passed: 322 tests. All 185 recorded source hashes (29 geometry assets
and 156 DAT files) matched. `git diff --check` passed. The full regression suite
and Docker builds were outside this milestone's requested verification scope.

### Windows CMD reproduction and staging

From the repository root, with the saved M6A.2/M9A fixture artifacts available,
run the six comparisons into fresh directories (the runner refuses to overwrite
an existing output directory):

```cmd
cd backend
uv run python -m scripts.run_catalogue_milestone_9b --model duck --arm D --output ../artifacts/catalog-expansion/milestone-10a-replay/duck-s0
uv run python -m scripts.run_catalogue_milestone_9b --model duck --arm D --output ../artifacts/catalog-expansion/milestone-10a-replay/duck-s1 --scheduling-mode balanced
uv run python -m scripts.run_catalogue_milestone_9b --model duck --arm D --output ../artifacts/catalog-expansion/milestone-10a-replay/duck-s2 --scheduling-mode surface
uv run python -m scripts.run_catalogue_milestone_9b --model mansion --arm D --output ../artifacts/catalog-expansion/milestone-10a-replay/mansion-s0
uv run python -m scripts.run_catalogue_milestone_9b --model mansion --arm D --output ../artifacts/catalog-expansion/milestone-10a-replay/mansion-s1 --scheduling-mode balanced
uv run python -m scripts.run_catalogue_milestone_9b --model mansion --arm D --output ../artifacts/catalog-expansion/milestone-10a-replay/mansion-s2 --scheduling-mode surface
uv run python -m scripts.inspect_m10a_first_state --model duck --s0 ../artifacts/catalog-expansion/milestone-10a-replay/duck-s0/result.json --output ../artifacts/catalog-expansion/milestone-10a-replay/duck-first-state.json
uv run python -m scripts.inspect_m10a_first_state --model mansion --s0 ../artifacts/catalog-expansion/milestone-10a-replay/mansion-s0/result.json --output ../artifacts/catalog-expansion/milestone-10a-replay/mansion-first-state.json
uv run ruff check .
uv run ruff format --check .
uv run mypy app
uv run pytest -q tests/test_surface_prioritisation.py tests/test_catalogue_9b_protocol.py tests/test_iterative_reconstruction.py tests/test_specialised_reconstruction.py tests/test_specialised_qualification.py tests/test_mixed_stock_qualification.py tests/test_catalogue_6ap2_baseline.py tests/test_catalogue_6ap2_pilot.py tests/test_catalogue_9a_sources.py tests/test_wedge_9a3_geometry.py tests/test_round_4032_qualification.py tests/test_curved_93606_qualification.py
```

The M10A cumulative staging list at completion was:

```text
backend/app/conversion/iterative_reconstruction.py
backend/app/conversion/surface_prioritisation.py
backend/scripts/run_catalogue_milestone_9b.py
backend/scripts/inspect_m10a_first_state.py
backend/tests/test_surface_prioritisation.py
docs/architecture/expanded-lego-catalogue-plan.md
docs/testing/expanded-lego-catalogue-milestone-10a.md
```

Stage these paths explicitly after reviewing their current contents; subsequent
M10B work can share files. Ignored artifacts and unrelated untracked files are
not in this list. No staging or commit is implied by this documentation.
