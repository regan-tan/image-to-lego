# M15B — Multi-part support-aware incremental packing

## Scope

M15B is an offline experiment in
`backend/app/conversion/m15b_multipart_packing.py`. It is not registered in
`convert_glb()`, V3–V7, the API, workers, or browser. It leaves the production
algorithms unchanged and reuses their occupancy, protected-empty-space,
physical-body collision, and `stud-connectivity-v1` validation contracts.

## Construction contract

Only fitter-enabled rectangular bricks and plates whose metadata is already
mechanically verified are considered: 3001, 3002, 3003, 3004, 3005, 3010,
3020, 3021, 3022, 3023, 3024, 3622, 3623, and 3710. Square parts are considered
at 0 degrees; other rectangles use 0 and 90 degrees, matching the existing
placement-cell and connector transform convention.

Construction starts at allowed floor cells. Thereafter it generates placements
only from the top footprint cells of accepted parts. A non-floor placement must
have a real `directly_supports()` match from the existing build. This permits a
plate or brick to bridge across multiple existing studs, and it does not require
a column below every source surface cell. Every accepted placement must have
all conservative source cells in surface occupancy or proven safe interior,
must avoid protected empty cells, and must not overlap an accepted physical body.

The source meanings stay separate:

- Surface cells are desired coverage evidence.
- Safe interior plus surface cells are the allowable support volume.
- Accepted part body cells are actual LEGO geometry.

## Ranking and bounds

The local candidate ordering is deterministic: maximize newly covered surface
cells; minimize non-surface allowable cells; maximize direct support contacts;
maximize direct component connections; maximize cells covered per part; then
use `(z, y, x, part id, orientation)` as the stable tie break. It does not use
CP-SAT, recursion, backtracking, or a global rectangular candidate catalogue.

The runner and module enforce a hard part cap, generated-candidate cap,
evaluated-operation cap, live candidate-set cap, and construction wall-clock
limit. The limits cover construction; mesh loading, final validation, and
silhouette evaluation are reported separately. The runner writes `running`,
`completed`, `incomplete`, `budget_exhausted`, `failed`, or `interrupted`.
An external CI or process supervisor may impose a whole-process timeout around
the runner when needed.

An incomplete approximation is valid only after final global collision,
direct-support, protected-space, and cap checks. A no-coverage result is a
failure, never a successful conversion.

## Focused synthetic evidence

`test_m15b_multipart_packing.py` covers deterministic rectangular-solid
construction, a two-pillar multi-stud bridge, hard-part and operation budget
exhaustion, direct support, collision freedom, protected-space preservation,
and deterministic placement order. Existing M15A tests retain their sphere,
pyramid, ring/opening, cap, and operation-bound evidence. The bridge fixture is
the explicit case M15A's 1x1-only column policy cannot express as one
multi-stud bridge part.

The experiment has not yet completed the requested private-bust benchmark, so
it makes no V6 performance or fidelity claim. Run it only after the focused
tests pass, and retain private output outside Git.

## Windows CMD reproduction

```cmd
cd /d C:\Users\Regan\Desktop\image-to-lego-reliability\backend
uv run ruff check app\conversion\m15b_multipart_packing.py scripts\run_m15b_multipart_packing.py tests\test_m15b_multipart_packing.py
uv run mypy app\conversion\m15b_multipart_packing.py scripts\run_m15b_multipart_packing.py tests\test_m15b_multipart_packing.py
uv run pytest -q tests\test_m15a_incremental_packing.py tests\test_m15b_multipart_packing.py
uv run python scripts\run_m15b_multipart_packing.py --source C:\Users\Regan\Desktop\lego-fidelity-experiments\inputs\sam_altman.glb --grid 14 14 36 --max-parts 600 --max-operations 100000 --max-candidates 100000 --max-live-candidates 2000 --max-wall-seconds 30 --output ..\artifacts\m15b\sam-altman-14x14x36.json
```

Verify the supplied SHA-256 before interpreting a record. The runner records
coverage, candidate counts, construction and validation timing, connectivity,
mechanical validation, and frozen silhouette metrics; conversion time remains
separate from any optional external evaluation overhead.

## Limitations and next step

M15B considers only current local supporters and does not repair earlier
choices, optimize globally, prove stability, or prove insertion feasibility.
If the conservative allowable volume prevents a useful model, it reports that
rather than expanding into protected space. The next justified improvement is a
measured, bounded local replacement around an accepted bridge—not a return to
M14B recursive support closure or a new global solver.
