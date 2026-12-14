# M12A.3B: regression corrections and checkpoint status

**M12A is closed as an experimental checkpoint ready for push.** The user subsequently
ran the full backend regression outside the sandbox: **1,697 passed, 45 skipped,
zero failures in 1,560.39 seconds (0:26:00)**. The skips comprise one Linux
procfs test and 44 PostgreSQL integration tests requiring `TEST_DATABASE_URL`.
After the omitted source dependencies were committed, the user ran
`tests/test_catalogue_12a1_sources.py`, `tests/test_catalogue_specialised_geometry.py`
and `tests/test_part_geometry.py`: **34 passed in 4.44 seconds**. Both staged and
cumulative Git whitespace checks passed. M12B straight and curved surface geometry
qualification is the next development phase. This checkpoint does not establish
production readiness or general real-model superiority.

Earlier, the user?s host run reported 10 failed,
1,687 passed and 45 skipped in 1,658.69 seconds. The skips were one Linux procfs
case and 44 PostgreSQL tests without TEST_DATABASE_URL. Codex reproduced all ten
in the three affected files: 10 failed, 57 passed. After correction those same
files passed 67 tests in 16.62 seconds. A new full run in this sandbox again
stopped producing output after three progress markers and was interrupted; no
full-suite pass was claimed from that attempt. No verified disposable PostgreSQL database was used.

Eight failures came from asking the historical V8.3 reference to resolve new
identities outside its historical stock. The reference remains unchanged. The
cache test now independently constructs nominal boxes from explicit dimensions,
clockwise poses and millimetre units for all four rotations. It compares all six
world-space faces, their vertices and complementary triangle diagonals, checks
read-only arrays and repeated cache reuse. Different valid diagonals and triangle
ordering explain why face equivalence is used for the eight additions; historical
identities retain exact triangle-array equality. The other two failures were
outdated explicit membership expectations. The test now includes precisely the
eight identities in catalogue, frame, asset and source-closure expectations, and
the geometry-reference set includes them explicitly. Historical assertions and
reference resolution remain in place. No application code or asset was changed
by this correction.

An additional 17 evidence, export and experiment-contract tests passed.
Focused mechanics, expanded packing, protection-aware packing, historical cavity
protection, coordinates, consolidation and catalogue tests: 113 passed in 8.66s.
Ruff check, Ruff format check (425 files), strict mypy (173 source files), and
`git diff --check` passed. Two consecutive catalogue regenerations produced
SHA-256 `8eca815797fa31e08dde376bcdd4217212ad6d7ca8f17124eb99b3fd92648264`.

Fresh hash checks found all 185 historical source snapshot entries (29 authored
assets and 156 DATs) matched, and all eight M12A manifest asset and source hashes
matched, and each manifest source closure was independently resolved and matched.
The 121-entry M11A freeze had 118 matches and only the three intentional
mismatches documented with both hashes in M12A.3. The correction introduced no
additional frozen implementation changes. The executable counts remain 15
production fitter, 14 historical conventional, 22 opt-in conventional, 32
experimental assembly and 37 central records and authored assets; nominal review
is 33 including restricted stock. Ordering and membership are covered by the
focused tests. M11B/M11C saved evidence was structurally reviewed in M12A.3; their
existing verification scripts write historical evidence and require an unchanged
M11A freeze, so they were not rerun against this intentionally changed worktree.
No complete independent hash inventory is available for all evidence files.

The user reports successful host Docker builds: backend `docker build -t
image-to-lego-api:m12a3 backend` (16 steps, 4.3s) and frontend `docker build -f
frontend/Dockerfile -t image-to-lego-frontend:m12a3 .` (20 steps, 22.4s), with
dependency layers cached. Backend inspection showed 37 authored assets, all eight
identities, and generated catalogue, visual offsets and candidate protection.
Frontend inspection showed index.html, 50x.html, three hashed JS/CSS assets,
cat.svg, favicon.svg, three inspiration images and runtime-config.template.js;
no standalone fixture pages or experimental evidence appeared in the served file
listing. This is user-observed file presence, not byte-level integrity proof.
The current correction changes tests and documentation only; two regenerations
left the generated catalogue hash unchanged, so no identical Docker rebuild is
required for this correction.

The user reports eight of eight manual Chrome observations at
`http://127.0.0.1:5173/dev/checkpoint-fixture.html`: 3009 (1x6 brick), 3008
(1x8 brick), 2456 (2x6 brick), 3007 (2x8 brick), 3666 (1x6 plate), 3460
(1x8 plate), 3795 (2x6 plate), and 3034 (2x8 plate). Each showed six parsed
placements, the expected identity, a black assembly with visible studs and
apparently consistent positioning and dimensions. Black material obscures seams.
These observations do not establish GPU instance counts, console cleanliness,
authored versus fallback selection, or all four orientations in the browser;
automated authored-geometry tests are separate evidence.

Prior frontend results remain 229 passed, two fixture-dependent skips, lint and
production build passed; no frontend input changed in this correction. Preserve
the previous unsuccessful Codex verification in M12A.3. The following command was provided for the subsequent full regression, from the
repository root in Windows CMD:

```cmd
cd backend
.venv\Scripts\python.exe -m pytest -q -ra
```

The actual subsequent result is recorded above. PostgreSQL tests still need a
verified disposable local test database.

Files changed by M12A.3B: `backend/tests/test_catalogue_performance.py`,
`backend/tests/test_catalogue_specialised_geometry.py`,
`backend/tests/test_part_geometry.py`, this report, the M12A.3 report and
`docs/architecture/expanded-lego-catalogue-plan.md`. Existing cumulative work
is preserved. Ignored fresh evidence is under
`artifacts/catalog-expansion/milestone-12a/m12a3b/`.

The following cumulative staging commands are for human review only, were not
run, and exclude ignored evidence and the unrelated untracked file:

```cmd
git add -- "backend/app/conversion/candidate_protection.py"
git add -- "backend/app/conversion/experimental_assembly.py"
git add -- "backend/app/conversion/generated_part_catalogue.json"
git add -- "backend/app/conversion/packing_v8.py"
git add -- "backend/app/conversion/part_coordinates.py"
git add -- "backend/app/conversion/part_geometry_assets/2456.json"
git add -- "backend/app/conversion/part_geometry_assets/3007.json"
git add -- "backend/app/conversion/part_geometry_assets/3008.json"
git add -- "backend/app/conversion/part_geometry_assets/3009.json"
git add -- "backend/app/conversion/part_geometry_assets/3034.json"
git add -- "backend/app/conversion/part_geometry_assets/3460.json"
git add -- "backend/app/conversion/part_geometry_assets/3666.json"
git add -- "backend/app/conversion/part_geometry_assets/3795.json"
git add -- "backend/scripts/evaluate_catalogue_12a2b.py"
git add -- "backend/scripts/export_catalogue_12a1c.py"
git add -- "backend/scripts/run_catalogue_12a2.py"
git add -- "backend/scripts/run_catalogue_12a2b.py"
git add -- "backend/scripts/run_catalogue_milestone_12a1b2.py"
git add -- "backend/tests/test_catalogue_12a1_sources.py"
git add -- "backend/tests/test_catalogue_12a1b1_mechanics.py"
git add -- "backend/tests/test_catalogue_12a1b2_packing.py"
git add -- "backend/tests/test_catalogue_12a1b_evidence.py"
git add -- "backend/tests/test_catalogue_12a1c_export.py"
git add -- "backend/tests/test_catalogue_12a2.py"
git add -- "backend/tests/test_catalogue_12a2b_protection.py"
git add -- "backend/tests/test_part_catalogue.py"
git add -- "docs/architecture/expanded-lego-catalogue-plan.md"
git add -- "docs/testing/expanded-lego-catalogue-milestone-12a1.md"
git add -- "docs/testing/expanded-lego-catalogue-milestone-12a1b.md"
git add -- "docs/testing/expanded-lego-catalogue-milestone-12a1b1.md"
git add -- "docs/testing/expanded-lego-catalogue-milestone-12a1b2.md"
git add -- "docs/testing/expanded-lego-catalogue-milestone-12a1c.md"
git add -- "docs/testing/expanded-lego-catalogue-milestone-12a2.md"
git add -- "docs/testing/expanded-lego-catalogue-milestone-12a2b.md"
git add -- "docs/testing/expanded-lego-catalogue-milestone-12a3.md"
git add -- "frontend/dev/checkpoint-fixture.html"
git add -- "frontend/dev/checkpoint-fixture.tsx"
git add -- "frontend/src/catalogue12a1c.test.ts"
git add -- "frontend/src/catalogue12a3.test.ts"
git add -- "frontend/vite.config.ts"
git add -- "lego_catalogue/parts.json"
git add -- "part_geometry/ldraw_source/p/box3u5p.dat"
git add -- "part_geometry/ldraw_source/p/boxjcyl4.dat"
git add -- "part_geometry/ldraw_source/p/stug-1x6.dat"
git add -- "part_geometry/ldraw_source/p/stug-1x8.dat"
git add -- "part_geometry/ldraw_source/p/stug3-1x5.dat"
git add -- "part_geometry/ldraw_source/p/stug3-1x7.dat"
git add -- "part_geometry/ldraw_source/p/stug4-1x7.dat"
git add -- "part_geometry/ldraw_source/parts/2456.dat"
git add -- "part_geometry/ldraw_source/parts/3007.dat"
git add -- "part_geometry/ldraw_source/parts/3008.dat"
git add -- "part_geometry/ldraw_source/parts/3009.dat"
git add -- "part_geometry/ldraw_source/parts/3034.dat"
git add -- "part_geometry/ldraw_source/parts/3460.dat"
git add -- "part_geometry/ldraw_source/parts/3666.dat"
git add -- "part_geometry/ldraw_source/parts/3795.dat"
git add -- "part_geometry/ldraw_source/parts/s/3007s01.dat"
git add -- "part_geometry/ldraw_source/parts/s/3008s01.dat"
git add -- "part_geometry/ldraw_source/parts/s/3009s01.dat"
git add -- "part_geometry/ldraw_source/parts/s/3460s01.dat"
git add -- "part_geometry/ldraw_source/parts/s/3666s01.dat"
git add -- "part_geometry/milestone-12a1-source-manifest.json"
git add -- "backend/tests/test_catalogue_performance.py"
git add -- "backend/tests/test_catalogue_specialised_geometry.py"
git add -- "backend/tests/test_part_geometry.py"
git add -- "docs/testing/expanded-lego-catalogue-milestone-12a3b.md"
```
