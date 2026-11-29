# Geometry-first V8.19 results (incomplete and unbenchmarked)

V8.19 is an offline experimental milestone. It adds a bounded, candidate-specific
geometry score to the existing initial packer through an optional callback. The
default call path is unchanged, so existing V8 conversion behavior is not altered.

It is not a completed conversion capability or an evaluated promotion candidate.
No V8.19 construction benchmark, principal assembly, comparison result, or promotion
decision exists. V8.9 remains the selected experimental reference, and V8.15 Arm B
remains the strongest evaluated 64-stud diagnostic.

## Implementation status

Implemented locally:

- `app.conversion.v819_initial_packing` provides sparse source observations,
  candidate-specific contribution scoring, claimed-ray de-duplication, deterministic
  joint support-plan selection, bounded beam retention, and cheap/authored rank
  calibration.
- `packing_v8.pack_volume` accepts a geometry scorer and an accepted-placement callback.
  When supplied, its geometry score ranks eligible placements before the legacy packing
  criteria; hard material and support eligibility remain unchanged. The callback consumes
  source-ray credit only after an actual accepted placement.
- No production route, worker, database, cloud service, paid provider, or catalogue
  policy was changed.

The cheap scorer uses actual supplied candidate triangles and source normals, but its
nearest-triangle-centre calculation is intentionally conservative. It is not a
replacement for the authored multi-view evaluator.

## Integration audit

| Requirement | Status | Evidence / limitation |
| --- | --- | --- |
| Actual reviewed candidate geometry | Partial | Candidate placements use reviewed body triangles. Full authored LDraw meshes are not yet the cheap-stage input. |
| Marginal contributions | Implemented | Accepted-placement callback claims visible source rays after installation. |
| Ray de-duplication | Implemented | Claimed rays receive no later credit. |
| Occlusion and hidden stock | Partial | Invisible source samples receive no credit; a current-assembly depth buffer is not yet included in the cheap scorer. |
| Geometry affects packing | Implemented | The optional score leads ranking among hard-eligible candidates; default packing is unchanged. |
| Support reservations / beam construction | Not integrated | Helpers exist but do not yet reserve or construct support stock through `pack_volume`. |
| Specialized reviewed parts | Not integrated | Initial packing continues to use the verified rectangular structural repertoire. |
| Multi-source arms and exports | Not run | A dedicated V8.19 supervisor is still required. |

This audit supersedes the earlier statement that the scorer was only a tie-breaker.

## Experimental interpretation

No V8.19 principal assembly was generated in this implementation pass. Therefore no
claim is made about bust, duck, mansion, cylinder, matched-budget, coverage, or
promotion improvements. V8.18 checkpoints remain the baselines and are untouched.

The scorer can only influence a candidate after hard material and support checks pass;
geometry cannot authorize collisions, protected-volume occupation, unsupported parts,
or unauthorized material. Claimed rays are consumed once, and hidden candidates with
no visible source contribution receive no geometry credit.

## Verification

Targeted tests cover double-count prevention, distant/occluded rejection, support
reservation conflicts, deterministic beam ordering, calibration, explicit limits, and
real `pack_volume` scorer/callback invocation.
Run from `backend`:

```cmd
uv run pytest -q tests/test_v819_initial_packing.py
uv run ruff check app/conversion/v819_initial_packing.py app/conversion/packing_v8.py tests/test_v819_initial_packing.py
uv run mypy app/conversion/v819_initial_packing.py
```

The broader V8.19 benchmark, authored calibration fixtures, artifact manifest, and
promotion decision remain pending a deliberate offline benchmark run.
