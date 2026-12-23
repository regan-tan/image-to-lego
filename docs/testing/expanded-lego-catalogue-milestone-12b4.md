# M12B.4 consolidated experimental checkpoint verification

**Experimental checkpoint closed for planning, ready for the human Git checkpoint.**
Saved qualification, source integrity, automated regression and local image
content checks passed. All six browser fixtures are assumed to render correctly
for planning purposes at the user's direction. Interactive WebGL rendering and
console observations have not been independently verified. This
checkpoint covers explicit offline experimental use. Production fitting and
purchase-ready sourcing keep their existing eligibility rules.

Baseline `5454070543155f709ab59cde01bc962a56cee91c` on
`feature/expanded-lego-catalog`. Original protocols, results, source assets
and historical evidence were preserved. Logs, hash records and the reviewed
staging command are in ignored `artifacts/catalog-expansion/milestone-12b/m12b4/`.

## Executable capability and qualification

| Capability | Identities |
| --- | ---: |
| Central catalogue | 40 |
| Authored geometry | 40 |
| Broader nominal mechanical review | 36 |
| Explicit experimental assembly | 35 |
| Opt-in conventional packing | 22 |
| Historical conventional packing | 14 |
| Production fitter | 15 |

3037, 93273 and 88930 qualify for explicit offline experimental assembly.
50950 is restricted. The offline assembly audits establish the reviewed
nominal contacts and grounding. Physical strength, insertion and exact black
mould availability are outside the qualification.

The fresh read-back reconciled all 12 original synthetic arms with their
repeat after removing only timing fields. It recomputed the frozen comparison
gates and independently audited all 12 final assemblies. The original
protocol, bridge preflight draft, saved results and repeat remain in `m12b2/`.
The freeze SHA-256 is
`a122cf0b7bb3d021e508a7a0dd82e2f1a56ddaf39026ba4d10836dfe5410c4a5`.

| Synthetic target | B2 result against B1 |
| --- | --- |
| Incline | Committed one 3037. Passed the utility gate with 64.56% lower local authored loss. |
| Bridge | Enumerated 16 poses of 93273 and committed zero. Failed the utility gate. |
| Broad curve | Committed one 88930. Passed the utility gate with 93.55% lower local authored loss. |
| Flat | Passed the control gate and kept the conventional assembly. |

The four sealed Duck and Mansion B1/B2 results record passing independent
mechanical audits. B2 committed zero placements of 3037, 93273 and 88930
in both models. The real-model utility result is **zero of two passes**.

| Model | B1 → B2 |
| --- | --- |
| Duck | Local authored loss rose 0.04316% and whole loss rose 0.00667%. Placements fell from 1,980 to 1,978 and accepted transactions from two to one. New identities used 320 of 768 candidate operations. |
| Mansion | Final poses, coverage and fidelity were identical. Candidate operations rose from 324 to 564. |

### Deferred to M13 optimisation

The three new identities generated 560 proposals across Duck and Mansion.
Material permissions rejected 406, bounds rejected 146 and body collisions
rejected eight. The Duck candidate cap bound both treatments. Candidate
budget allocation, geometric suitability filtering and material-aware
enumeration warrant future investigation.

The bridge preflight removed the lowest 32 protected microcells before the
comparison, raising the protected floor from 1.5 to 1.75 plates and retaining
the starting assembly, target and foundation. The two
aligned 93273 poses at 0° and 180° both failed collision validation. The
reviewed roof reached 12.800128 mm and the preserved 3710 upper plate started
at 12.8 mm, a 0.000128 mm overlap in the conservative nominal envelope.
Establishing physical incompatibility would require separate evidence.
The collision tolerance, roof pad, target and acceptance rules were retained.

## Saved downstream evidence

All 230 entries of the M12B.3 evidence manifest matched. The read-only
verification reconciled 14 saved assemblies and 36 placements.

| Saved origin | Assemblies | Placements |
| --- | ---: | ---: |
| Automated incline with 3037 | 1 | 2 |
| Automated broad curve with 88930 | 1 | 2 |
| Grounded 3037 quarter-turn fixtures | 4 | 12 |
| Grounded 93273 quarter-turn fixtures | 4 | 12 |
| Grounded 88930 quarter-turn fixtures | 4 | 8 |

The checks hashed the actual source records, compared ordered poses through
`canonical-upright-v1`, independently rebuilt and audited each assembly and
reconciled inventory, layer indices and poses, offline sourcing JSON and CSV,
LDraw type-1 records and GLB nodes. Each specialised placement resolved to its
own authored asset. All 36 placements were black `ldraw:0`. Offline sourcing
admitted 36 pieces by design family and the production purchase-ready consumer
admitted zero. The layer guide groups anchor elevations.

The maximum LDraw vertex error was `1.42e-14 LDU` under `1e-8 LDU`. The
maximum GLB vertex error and GLB-to-LDraw difference were `3.85e-9 m` under
`3e-8 m`. The automated frontend tests separately checked authored geometry
dispatch and vertex probes for all four turns, plus layer and sourcing
consumers and a saved GLB through the viewer loader.

## Historical integrity

The original 29 authored assets and 156 DAT hashes matched. All eight M12A
and three M12B authored assets and source closures matched, including
byte-identical regeneration from the projected commit file set. The regenerated
catalogue matched `generated_part_catalogue.json` byte for byte. The historical
catalogue SHA-256 for this checkpoint is
`c31f7202abe1b3a2cf435e1918b8286835f5fd7f45c846f5c999bdee854367dc`.
Fitter order, conventional stock and defaults, joint stock and frozen retiling
order passed their executable checks and remain unchanged. The production fitter
still contains 15 identities in historical order, the default conventional stock
contains 14 and the existing opt-in conventional stock contains 22. Both pinned
local archives matched.

| Archive | SHA-256 |
| --- | --- |
| LDraw `milestone-3a/complete.zip` | `5aa29ab0e89f8956922eb3ccee8bdc98b99c1b51f2766ca3419315b9ad210241` |
| LDCad `source-library-cache/ldcad-shadow-9b1131f.zip` | `eb62298a8f6aaff1d2ca143807d588f3477b3e83f886c8581afe960995be663a` |

The sealed M11A execution freeze has 121 entries and SHA-256
`2f69788194ae5a819fcbb364b925435277d20198955c4e7ac7cd4af86eae025b`.
112 entries matched exactly. The following nine intentional differences
retain their recorded M12B.3 hashes. `packing_v8.py` is already in the M12A
baseline and contributes no file to the cumulative M12B inventory.

| File under `backend/app/conversion/` | Frozen SHA-256 | Current SHA-256 |
| --- | --- | --- |
| `experimental_assembly.py` | `d8b31c5e64c31a606c0a4c44807d52c7a23fd26e753609e1d8da86b67673032c` | `b8b8a9b37310880891606356e236c3f7dd438934adff0e63a52505e3e8373c63` |
| `iterative_reconstruction.py` | `2df3e240bdf81dc4d0c71fead444b109dfec06000e1738e5ef123eeacc5295d3` | `110f4e72f60d24e63d93f065dc6aa84701c8ad1408eaf2d555e1e26135686a79` |
| `mechanical_connectors.py` | `b5b9c9bea5546c53b32ad82797c9bea5aa3f0ca00838183e89c5b9b04339f519` | `f781848f0420886aa20fe962ec1f0eb25fcc3c790476234efb803c23045d02bf` |
| `mixed_stock_qualification.py` | `59915355d6cdd66ff0ee56a5b28e76840c2bc1176b1bcb03d7e09c1c8f9151a3` | `152e51b58c60ce15c0b186e8dd56555ebbdff4fd7ae24b763c57d0dab460f9b3` |
| `packing_v8.py` | `df4fb6cae695d1ecc1429c206234cf268035ba234a3ca229535d05bf64353612` | `78304a010d8cd6c1319cae5881077364f5739ff7ddcf745e7528388ccff9c5bf` |
| `part_coordinates.py` | `8e5ae783c5331e96dd3399f301c784ab706d749e792b950113125de7e25a7c3a` | `207d743910813068b10c51b455bf77afc20796d7b7f85d3758eba1361e437548` |
| `specialised_qualification.py` | `ab3cc8d4862e63270e5cb8d6411c0c5b0f84a19f55db0af6039cc21477e312ff` | `82132acd0503f0b75795f386515ad71af03479b73d96962a97ae6be8742a0dd3` |
| `specialised_reconstruction.py` | `db6c81c4eaf55e78c98a66690138e72abcf17df41d7d4af0f44fb2e644adc85a` | `92177984035319012629375e78411e9f1d03ac2de861e8aa247c5f012d8d27c4` |
| `v8_outputs.py` | `c8e486e08e449ec39c570a5dba3b6cad1b94af30da2fc5f6a18020aec54369c3` | `65e945b755fddf103e649316697be4e4ae2678d0065c1f48c0114bcc7e737d8c` |

These reflect the M12A opt-in packing work, M12B coordinate and mechanical
review, explicit iterative selection, and M12B.3 canonical export admission.
There were zero additional discrepancies. The retained historical hash
inventory also rechecked 168 M11A, 154 M11B, 34 M11C, 196 M12A and 17 M12B
rows. That claim is limited to the named frozen, manifest and saved evidence
inventories.

## Regression and static verification

- Focused backend suites completed with **527 passed** and **98 passed**,
  zero skipped in each. The second run covered additional geometry cache
  parity and historical defaults. The exact catalogue and geometry membership
  checks passed. Historical reference tests stayed within their supported
  stock, and M12B's own cache tests exercised the three new identities.
- Ruff lint, Ruff format check for 434 files and strict mypy for 173 app files
  passed.
- The full Windows host backend run collected **1,786 tests** and completed
  once using the locked virtual environment. **1,741 passed, 45 skipped,
  zero failed** in 2,223.45 seconds (37:03). One test requires Linux procfs.
  The other 44 require `TEST_DATABASE_URL` for a disposable PostgreSQL
  database. The URL was cleared for this run because a verified disposable
  database was unavailable.
- The full frontend suite passed **249 tests, zero skipped**, across 23
  files. All opt-in fixture groups ran. The M9A consumer was exercised with
  4032 in the full suite and separately passed with 93606. Frontend lint and
  the production build passed. Vite reported the existing non-module
  runtime-config script and chunks exceeding 500 kB. Vitest emitted the
  existing Three.js CommonJS deprecation warning.

The frontend fixture variables pointed to fresh output copies in `m12b4/`.
The original `M12B3_OUTPUT` input was `milestone-12b/m12b3/downstream`,
`M12A1C_OUTPUT` came from `milestone-12a/m12a1c`, and `M12A3_SOURCE` was
`milestone-12a/m12a2b`. `M12A3_OUTPUT` was the fresh copy parent. The Duck
consumer used `milestone-6a3b/duck-b1-01/result.json` and the
`milestone-9c/verification-01/duck` artifact. The M9A consumers used
`milestone-9a/m9a1a-fixture/results.json` and
`milestone-9a/m9a2-final/results.json` with the corresponding `4032` and
`93606` artifacts under `milestone-9c/verification-01/`. All paths in this
paragraph are relative to `artifacts/catalog-expansion/`.

## Local Docker packages

Both images built on Docker Desktop outside the sandbox. The following
Windows CMD commands reproduce the local builds and read the payloads from
temporary network-disabled containers. The checkpoint evidence includes the
build logs, image IDs and `image-content-check.json`.

```cmd
cd /d C:\Users\Regan\Desktop\image-to-lego-reliability
docker build -t image-to-lego-api:m12b4 backend
docker build -f frontend/Dockerfile -t image-to-lego-frontend:m12b4 .
set "M12B4=artifacts\catalog-expansion\milestone-12b\m12b4"
set "M12B4_CHECK=artifacts\catalog-expansion\milestone-12b\m12b4-docker-recheck"
mkdir "%M12B4_CHECK%"
docker run --rm --network none --entrypoint tar image-to-lego-api:m12b4 -C /app/app -cf - conversion > "%M12B4_CHECK%\backend-image-conversion.tar"
docker run --rm --network none --entrypoint tar image-to-lego-frontend:m12b4 -C /usr/share/nginx/html -cf - . > "%M12B4_CHECK%\frontend-image-webroot.tar"
backend\.venv\Scripts\python.exe "%M12B4%\inspect-packages.py" "%M12B4_CHECK%"
```

Choose a fresh output directory for each recheck and use the existing
`frontend/dist` build for the image comparison.
The backend package contained 40 authored assets, including 3037, 93273 and
88930. All 40 matched checkout bytes, as did the generated catalogue, visual
offsets and 12 relevant application modules. The nginx web root contained the
production index, application and viewer bundles, checked-in public assets
and the stock `50x.html`. All nine application files matched `frontend/dist`
byte for byte. The inspected application bundle contained matching full
position and index arrays, bounds and source metadata for all three new
canonical-only entries.

The served-file inventory contained no development pages, saved experiment
files or source-library cache payload. The byte inspection searched every
served file for 191 known evidence hashes and ten further experiment or cache
markers. None matched. The scan covers exact files, exact hashes and those
markers. The Docker `npm ci` log reported 17 dependency audit findings
(12 moderate, three high and two critical). These are recorded separately
from the build warnings. No image was pushed or deployed.

## Manual browser and WebGL check

Run from Windows CMD.

```cmd
cd /d C:\Users\Regan\Desktop\image-to-lego-reliability
cd frontend
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Open `http://127.0.0.1:5173/dev/checkpoint-fixture.html` in a WebGL-capable
browser. Open DevTools **Console**. Select each JSON file with the viewer's
local picker. Check the placement count and identities printed above the
canvas, then orbit and zoom to inspect the profiles and contact surfaces.
Clear the console between fixtures and record any parsing, rendering, WebGL,
or failed asset errors. The loopback server returned HTTP 200 for the HTML
and transformed viewer module. Browser automation could not open the local
page in this session. Each of the six fixtures below has browser status
**assumed correct for planning**. The listed landmarks are expected observations;
no independent interactive rendering or console result was obtained.

| Repository-relative canonical artifact | Count | Specialised piece | Colour | Geometry to inspect |
| --- | ---: | --- | --- | --- |
| `artifacts/catalog-expansion/milestone-12b/m12b3/downstream/incline-B2/canonical-artifact.json` | 2 | 3037 at 0° | Black `ldraw:0` | Straight transverse incline from low edge to studded ridge, seated on one 3020. |
| `artifacts/catalog-expansion/milestone-12b/m12b3/downstream/broad-curve-B2/canonical-artifact.json` | 2 | 88930 at 0° | Black `ldraw:0` | Smooth transverse curve from low lip to high edge and the authored underside, seated on one 3020. |
| `artifacts/catalog-expansion/milestone-12b/m12b3/downstream/93273-0/canonical-artifact.json` | 3 | 93273 at 0° | Black `ldraw:0` | Four-stud span along X. Two curved ends climb to the middle. Raised central underside clears the gap between two 3024 supports. |
| `artifacts/catalog-expansion/milestone-12b/m12b3/downstream/93273-90/canonical-artifact.json` | 3 | 93273 at 90° | Black `ldraw:0` | Four-stud span rotates onto Y. Check both end supports and clearance under the middle. |
| `artifacts/catalog-expansion/milestone-12b/m12b3/downstream/93273-180/canonical-artifact.json` | 3 | 93273 at 180° | Black `ldraw:0` | Reversed X turn. Check the double curve and end seating with the central underside raised. |
| `artifacts/catalog-expansion/milestone-12b/m12b3/downstream/93273-270/canonical-artifact.json` | 3 | 93273 at 270° | Black `ldraw:0` | Reversed Y turn. Check the same end seating and continuous curved crown. |

All six specialised pieces have canonical anchor `(1, 1, 1)`. Black resolves
to `#05131D`. The double-ended shape can look alike in opposite turns. The
saved pose and automated vertex checks establish the exact quarter turn.

## Cumulative Git inventory and staging

**50 intended files**, comprising 16 tracked modifications and 34 additions.
They include 10 backend application/catalogue files, three authored assets,
three scripts, nine backend tests, six documentation files, three frontend
files, 12 DATs and four source or mechanical provenance manifests. The
`cumulative-change-inventory.json` evidence records every path and SHA-256.

<details>
<summary>Reviewed paths against the baseline</summary>

```text
M  backend/app/conversion/experimental_assembly.py
M  backend/app/conversion/generated_part_catalogue.json
M  backend/app/conversion/iterative_reconstruction.py
M  backend/app/conversion/mechanical_connectors.py
M  backend/app/conversion/mixed_stock_qualification.py
M  backend/app/conversion/part_coordinates.py
A  backend/app/conversion/part_geometry_assets/3037.json
A  backend/app/conversion/part_geometry_assets/88930.json
A  backend/app/conversion/part_geometry_assets/93273.json
M  backend/app/conversion/specialised_qualification.py
M  backend/app/conversion/specialised_reconstruction.py
M  backend/app/conversion/v8_outputs.py
A  backend/scripts/qualify_catalogue_12b3.py
A  backend/scripts/run_catalogue_12b2.py
A  backend/scripts/run_catalogue_12b3_real.py
A  backend/tests/test_catalogue_12b2_selection.py
A  backend/tests/test_catalogue_12b3_export.py
A  backend/tests/test_catalogue_3037_geometry.py
A  backend/tests/test_catalogue_3037_mechanics.py
A  backend/tests/test_catalogue_88930_mechanics.py
A  backend/tests/test_catalogue_93273_mechanics.py
M  backend/tests/test_catalogue_specialised_geometry.py
M  backend/tests/test_part_catalogue.py
M  backend/tests/test_part_geometry.py
M  docs/architecture/expanded-lego-catalogue-plan.md
A  docs/testing/expanded-lego-catalogue-milestone-12b1a.md
A  docs/testing/expanded-lego-catalogue-milestone-12b1b.md
A  docs/testing/expanded-lego-catalogue-milestone-12b2.md
A  docs/testing/expanded-lego-catalogue-milestone-12b3.md
A  docs/testing/expanded-lego-catalogue-milestone-12b4.md
M  frontend/dev/checkpoint-fixture.tsx
A  frontend/src/catalogue12b3.test.tsx
M  frontend/vite.config.ts
M  lego_catalogue/parts.json
A  part_geometry/ldraw_source/p/48/1-4cyli.dat
A  part_geometry/ldraw_source/p/48/1-4edge.dat
A  part_geometry/ldraw_source/p/48/1-8cylo.dat
A  part_geometry/ldraw_source/p/rect2a.dat
A  part_geometry/ldraw_source/parts/3037.dat
A  part_geometry/ldraw_source/parts/88930.dat
A  part_geometry/ldraw_source/parts/93273.dat
A  part_geometry/ldraw_source/parts/s/3037s01.dat
A  part_geometry/ldraw_source/parts/s/61068s01.dat
A  part_geometry/ldraw_source/parts/s/61068s02.dat
A  part_geometry/ldraw_source/parts/s/88930s01.dat
A  part_geometry/ldraw_source/parts/s/93273s01.dat
A  part_geometry/milestone-12b1a2-3037-provenance.json
A  part_geometry/milestone-12b1a3-3037-mechanics.json
A  part_geometry/milestone-12b1b-88930-provenance.json
A  part_geometry/milestone-12b1b-93273-provenance.json
```

</details>

From Windows CMD at the repository root, the reviewed command is

```cmd
call artifacts\catalog-expansion\milestone-12b\m12b4\stage-m12b4.cmd
```

The command lists each path explicitly, checks the baseline and empty index,
and runs staged and cumulative whitespace checks. The unrelated untracked file
and ignored historical and fresh evidence are excluded. Closure checks resolve
the source references in a projected tree containing only baseline Git paths
and the twelve listed new DATs. The DATs use Git's source-byte preservation
attributes. Git whitespace checks passed for tracked changes and the review
checked each added file separately. The staging commands are ready for the
human checkpoint step under the stated browser assumption. No files are staged.

After reviewing the staged inventory of exactly 50 files and confirming that
the staging script succeeded, run the following from the repository root in
Windows CMD.

```cmd
git commit -m "Complete M12B experimental catalogue checkpoint"
git push origin feature/expanded-lego-catalog
```

## Host verification reproduction

The browser assumption closes the planning checkpoint. Independent browser
observations can be recorded later using the commands and paths above. The
completed full backend run can be
reproduced using the existing locked environment from Windows CMD.

```cmd
cd /d C:\Users\Regan\Desktop\image-to-lego-reliability
cd backend
set TEST_DATABASE_URL=
.venv\Scripts\python.exe -m pytest -q -ra
```
