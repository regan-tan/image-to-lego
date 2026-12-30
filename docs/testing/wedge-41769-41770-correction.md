# Correction of the 41769 and 41770 wedge geometry

**Both wedges now match their LDraw sources, and no enabled production output changed.** 41769 and 41770 stay disabled (`fitterEnabled: false`).

The fix was found and postponed during the V8 catalogue audit. The records of that audit are kept separately and describe the parts as they were then.

## Defect

LDraw `41769a.dat` and `41770a.dat` are the reference. No physical part was measured.

There were two errors in each part:

1. **Mirrored mesh.** The coordinate mapping for parts that are long in LDraw Z was a reflection. A wedge has a left and a right version, so each mesh became the other part.
2. **Turned outline.** The outline used for fitting and collision was the part's own mesh turned by 180°.

| Part | Version | Width at x = 0 | Width at x = 4 | Straight edge |
| --- | --- | ---: | ---: | ---: |
| 41769 (right) | LDraw source | 1 | 2 | y = 0 |
| | Old mesh | 1 | 2 | y = 2 |
| | Old outline | 2 | 1 | y = 0 |
| | **Corrected mesh and outline** | 1 | 2 | y = 0 |
| 41770 (left) | LDraw source | 1 | 2 | y = 2 |
| | Old mesh | 1 | 2 | y = 0 |
| | Old outline | 2 | 1 | y = 2 |
| | **Corrected mesh and outline** | 1 | 2 | y = 2 |

Widths and positions are in studs. The two parts were checked separately. A control test confirms that no quarter-turn makes one part into the other.

## Changed files

| File | Change |
| --- | --- |
| [part_coordinates.py](../../backend/app/conversion/part_coordinates.py) | Each source frame has a `width_sign`. It is −1 for the two wedges and +1 for every other part |
| [ldraw_importer.py](../../backend/app/conversion/ldraw_importer.py) | Uses the same sign when it builds a mesh |
| [connector_evidence.py](../../backend/app/conversion/connector_evidence.py) | Uses the same sign for connector directions |
| [wedge_41769_41770.py](../../backend/app/conversion/wedge_41769_41770.py) | The two outlines |
| [m12a_wedge_mechanics.py](../../backend/app/conversion/m12a_wedge_mechanics.py) | Studs and receivers of 41769, moved with the body |
| [v8_inspection.py](../../backend/app/conversion/v8_inspection.py) | The GLB exporter reverses triangles only when the mapping is a reflection |
| `part_geometry_assets/41769.json`, `41770.json` | Regenerated with the repository importer |
| Five existing test files | Expected wedge coordinates and hashes |
| [test_wedge_geometry.py](../../backend/tests/test_wedge_geometry.py) (new) | 32 regression tests |
| [part-coordinate-system.md](../architecture/part-coordinate-system.md), [connector-evidence-foundation.md](../architecture/connector-evidence-foundation.md), [geometry-first-v8.md](../architecture/geometry-first-v8.md), [part_geometry/README.md](../../part_geometry/README.md) | Mapping, coordinates and hashes |

The importer, the connector directions and the M12A connectors were not named separately in the approval. They are included because they hold copies of the same coordinate convention. Leaving them would have separated the wedge connectors from the wedge body.

The five existing test files are `test_part_coordinates.py`, `test_m12a_wedge_mechanics.py`, `test_m12b_wedge_assembly_validation.py`, `test_m12c_wedge_fidelity_experiment.py` and `test_catalogue_consolidation.py`. The historical catalogue fixture was not edited. The last test lists the two wedge hashes as explicit exceptions.

| Asset | Old SHA-256 | New SHA-256 |
| --- | --- | --- |
| 41769 | `a0e9fad37353af27f0e33b67db62a205f6ba4c6e4410089987ce576596e707cc` | `67b5b6d1f003e2f6e2dab11dcd04b047dba9b719a3973b123da3817c99666fbe` |
| 41770 | `5f11777e9edc341498c0b523afe131d192e6afcfe3f63716a560a1fd1100b1ac` | `2d31975fd241e4859511a363936908fdfa0865bc0ec60447b90c7376b4e386f2` |

## Geometry and export evidence

The new tests cover handedness, agreement of outline, mesh and collision body in all four quarter-turns, connectors inside the body, the stud row, GLB outline and outward-facing triangles, and the disabled status. 29 of the 32 fail on the old code. All 32 pass on the corrected code. One of them turns a stud sideways, because the real wedges have only vertical connectors and no other test covered the sideways direction.

The mapping is still a reflection for 4286, 11477 and 3040b. A test confirms that these three are symmetric across their width, so their shape is unaffected.

## Production compatibility

"Before" is a read-only export of commit `9547493`.

| Check | Result |
| --- | --- |
| Mapping, import, connectors, collision body, LDraw and GLB of the 18 other catalogue parts | Identical |
| Geometry assets | Only the two wedge files changed, out of 20 |
| New conversions with Classic V3 to V7 and V8, on Sphere, Cavity and Duck, limit 150 | 18 of 18 identical |
| Archived V8 outputs, limit 2,500 | 11 of 11 reproduced byte for byte |
| Backend test suite | 1,128 passed, 56 skipped, 0 failed |
| Backend test suite on `main` with only this correction, 2026-12-30 | 1,113 passed, 61 skipped, 0 failed |
| Ruff check, Ruff format, mypy on `app` | Clean |
| Frontend lint, tests and build | Clean, 192 tests passed |
| Local Docker build of the backend | Succeeded. The image was removed afterwards |

The 56 skipped tests did not run for these reasons:

| Tests | Reason given |
| ---: | --- |
| 44 | `TEST_DATABASE_URL` is required for PostgreSQL integration tests |
| 7 | Restarts the dedicated Compose stack |
| 4 | Requires the isolated Compose stack |
| 1 | Requires Linux procfs |

### Release checks on the isolated candidate, 2026-12-30

The candidate is `main` at `9547493` plus exactly the 19 files of this correction. It contains no research script and no import of one.

| Check | Result |
| --- | --- |
| Backend image build from the candidate | Succeeded. In the image, both wedges are disabled, both assets have the new hashes, and `/health` answers 200 |
| New conversions, Classic V3 to V7 and V8, on Sphere, Cavity and Duck | 18 of 18 identical to `main` |
| Archived V8 outputs, limit 2,500 | 11 of 11 reproduced byte for byte |
| Part snapshot | 41769 and 41770 changed, the other 18 parts identical |
| PostgreSQL tests with a temporary local database | 50 passed, none skipped. The full-suite rows above skip most of them |
| Linux run, including the test that needs Linux | 52 passed |
| Release safety scripts | Both passed |

**Not run:** the 11 tests that need the Compose stack. The five tests that need private evidence files are skipped on the candidate, but passed in the working folder.

**Still needed in GitHub Actions:** Backend, Backend image, Backend PostgreSQL integration and Release safety checks. Frontend and Terraform are skipped, because no such file changes. In the checked `main`, the deployment job is switched off in the workflow.

**Assessment:** no compatibility regression was found. The only converter path that can place a wedge is `experimental_staged_wedge_refinement`. It is off by default and the API does not set it. Stored models from enabled modes therefore contain no wedges and need no migration.

## Remaining limits

- **Neither wedge is qualified.** 41770 has no reviewed connectors. 41769 has recorded connectors but no completed revalidation.
- **Production export still refuses both wedges.** `canonical_ldraw_export` reports an unreviewed identity, and the GLB exporter depends on it. The GLB tests bypass that check to test the geometry.
- **Other code still assumes the old reflection for Z-long parts:** one branch of `canonical_ldraw_export` in `v8_outputs.py`, and the checkers `export_canonical_glb.py` and `export_canonical_ldraw.py`. Wedges cannot reach that branch, because the export refuses them first. The offline export does use it for 4286, 11477 and 3040b, which are symmetric, so their shape is right. No API, service or worker code calls it. All three places must be updated before wedge exports are reviewed. They were outside the approved scope.
- **Part fit, clutch and strength were not tested.**

## Effect on earlier work

The original records and artifacts were not changed.

| Work | Status |
| --- | --- |
| M12A wedge mechanics | Requires revalidation. Its connectors followed the mirrored mesh while the body followed the turned outline |
| M12B assembly fixtures | Requires revalidation. Collision results used the turned outline |
| M12C wedge fidelity | Invalid as evidence about 41769, because it scored a different shape. Its decision not to adopt the wedge stands |
| V8, A0, A1, V9 and SFAI results | Unaffected. They use rectangular parts only |
| V8 catalogue audit, wedge control | Kept as a historical record of commit `9547493`. The script and its result are unchanged and are not part of this correction. Its result (2 of 4 studs and 2 of 5 receivers outside the outline) describes the old geometry. It must not be read as a check of the corrected wedges, and a clean run on the new code does not qualify them. The new tests replace it as the check for current code |

The updated M12 tests check that the corrected code is consistent. They do not repeat the M12 research.

## Reproduce

Run from `backend/`:

```
uv run pytest -q tests/test_wedge_geometry.py tests/test_part_coordinates.py tests/test_catalogue_consolidation.py
```

Before and after snapshots, conversion logs and test logs are in `artifacts/wedge-correction/`, which Git ignores. The archive reproduction log is `artifacts/sfai/baseline/reproduction.jsonl`.
