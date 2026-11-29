# M15A — Scalable incremental LEGO conversion architecture and proof of concept

## Decision

**Use incremental construction with bounded local candidate generation as the
first M15 proof of concept.** Do not introduce a new global optimizer or a
spatially partitioned production path yet.

The implementation is deliberately offline-only:
`backend/app/conversion/m15a_incremental_packing.py` is not imported by
`convert_glb()`, the V3--V7 router, APIs, workers, or frontend settings. It
uses the canonical `LegoModel` and existing source occupancy, protected-empty
space, physical collision, and `stud-connectivity-v1` validators, so a later
experiment can compare output without changing export contracts.

## Existing mechanisms reused

| Existing mechanism | M15A use |
| --- | --- |
| V3 greedy construction | Establishes deterministic cell-order packing, but is not reused as a support-chain search. |
| V4/V5/V6 source occupancy and protected empty space | Builds the source surface, safe interior support volume, and protected exterior cells. |
| V5/V6 physical geometry | Runs `colliding_placement_pairs()` against the completed assembly. |
| Mechanical connector metadata and buildability analysis | Runs `analyze_buildability()` for direct support, connector edges, connected components, and isolated placements. |
| Frozen fidelity evaluator | Reports unchanged front, side, top, and mean silhouette IoU. |
| M14B run-state practice | The runner writes a durable `running`, `completed`, `failed`, or `interrupted` JSON record. |

M14B's `_support_closed_selection()` is intentionally not reused: it explores
recursive alternate support chains, which was the documented unbounded-in-practice
bottleneck. The M15A proof has no recursion, backtracking, CP-SAT model, or
global rectangular-candidate enumeration.

## Alternative assessment

| Alternative | Scalability / candidate space | Buildability and geometry | Complexity / recommendation |
| --- | --- | --- | --- |
| A. Bottom-up deterministic greedy + local refinement | Local/on-demand candidates make work proportional to accepted cells plus bounded attempts. A hard cap and operation/time limits are direct. | Direct support and collision can be checked before or after each acceptance; protected cells remain a local rejection. A later bounded local repair can improve fidelity. | Simplest credible starting point. **Selected for M15A.** |
| B. Hierarchical spatial regions | Bounds each regional solve, but boundary candidate and hand-off state grow with interfaces. | Region outputs require explicit cross-region direct-support and connector contracts. Independently valid regions do not prove a valid combined model; preserving openings across boundaries is difficult. | Defer. It needs a reviewed boundary contract before implementation. |
| C. Incremental construction + bounded local CP-SAT | Avoids M14B's global candidate model if each repair neighbourhood has a firm cell/candidate/time cap. | Can optimize local silhouette loss while preserving frozen neighbours, collision, support, connectivity, and protected-space constraints. | Recommended M15B direction, only after a useful greedy seed exists. |

## Proof-of-concept design

The prototype accepts GLB bytes, explicit `GridSize`, and `IncrementalPackingLimits`.
It chooses the already mechanically evaluated canonical 1x1 plate (`3024`) only.
For each source surface cell in stable `(z, y, x)` order it creates that cell's
vertical support column, bottom-up. A support cell may be a source surface cell
or a safe watertight-source interior cell. Protected exterior cells are never
available. If any required vertical cell is unavailable, it fails with a
specific error rather than recursively searching for alternate chains or
adding unsupported material.

This makes the three spatial meanings explicit:

- **Surface occupancy:** cells that must be represented.
- **Allowable support volume:** surface cells plus only proven safe interior
  cells.
- **Actual occupied LEGO geometry:** accepted 1x1 plate body cells; this is
  separately collision-checked.

The global hard part cap is checked before each placement. `maxOperations` and
`maxWallSeconds` bound construction. At completion the prototype validates
direct support, physical collisions, and protected-empty violations; it records
connector-derived connected-component, largest-component, and isolated-part
diagnostics. It does not claim that a connected component is stable or
hand-assemblable.

## Focused results

The synthetic tests create existing deterministic fixtures at runtime; no GLB
is committed. On 24 November 2026, the focused test completed with **6 passed**:

| Fixture / condition | Result | Evidence |
| --- | --- | --- |
| Rectangular solid | Completed twice with identical placement order. | Hard cap, direct support, no physical collisions, and no protected-space violations asserted. |
| Ring with opening | Completed on the small fixed grid. | Candidate set peak is one; protected-space violations are zero. |
| Sphere (curved) | Explicit failure. | Its lower curved edge needs a support cell outside the allowed volume. |
| Pyramid (overhang/sloped feature) | Explicit failure. | Same direct-support-column rule prevents invented support. |
| One-part cap / one-operation limit | Explicit failure. | Proves both hard operational bounds fail closed. |

This is feasibility evidence for the architecture's bounded construction
mechanism, not a fidelity result for curved objects. The deliberately
conservative failures are useful: they show the prototype does not weaken
mechanical or protected-space constraints merely to complete a model.

The pinned private `sam_altman.glb` run was performed natively on Windows with
the documented 14 x 14 x 36 grid, 600-part cap, 100,000-operation cap, and
30-second construction limit. It failed before exhausting a computational
budget with `No allowable direct-support column exists for a source surface
cell.` The failure record is retained only as the ignored local diagnostic
`backend/artifacts/m15a/sam-altman-14x14x36.json`; neither the private GLB nor
that artifact is committed.

This is a policy limitation, not evidence that the implementation needs more
time or operations. A curved bust has surface cells whose vertical path to the
floor crosses exterior/protected space. M15A requires every occupied surface
cell to be the top of a strict 1x1 vertical column, so it cannot represent a
curved edge or an overhang without inventing material outside the proven source
volume. Multi-stud direct support is the narrow next experiment; it can bridge
from valid supporters without asserting that every source cell needs its own
column.

## Bounded runner and diagnostics

The runner is `backend/scripts/run_m15a_incremental_packing.py`. It records:

- completion status, source SHA-256, grid, and limits;
- actual part count and front/side/top/mean silhouette IoU;
- generated/evaluated candidates and peak candidate-set size;
- construction and validation runtime;
- unsupported placements, collision pairs, connectivity metrics, isolated
  placements, and protected-empty violations.

Memory observations are unavailable: this small proof does not introduce a
memory sampler, so it does not report a fictional peak-memory value. The
current runner prints immediate progress and safely leaves a durable state
record if Python receives Ctrl+C.

## Exact Windows CMD reproduction

Run checks from a Windows Command Prompt:

```cmd
cd /d C:\Users\Regan\Desktop\image-to-lego-reliability\backend
uv run ruff check app\conversion\m15a_incremental_packing.py scripts\run_m15a_incremental_packing.py tests\test_m15a_incremental_packing.py
uv run mypy app\conversion\m15a_incremental_packing.py scripts\run_m15a_incremental_packing.py tests\test_m15a_incremental_packing.py
uv run pytest -q tests\test_m15a_incremental_packing.py
```

The optional bounded private-source run writes only an ignored artifact:

```cmd
cd /d C:\Users\Regan\Desktop\image-to-lego-reliability\backend
uv run python scripts\run_m15a_incremental_packing.py --source C:\Users\Regan\Desktop\lego-fidelity-experiments\inputs\sam_altman.glb --grid 14 14 36 --max-parts 600 --max-operations 100000 --max-wall-seconds 30 --output ..\artifacts\m15a\sam-altman-14x14x36.json
```

Verify the supplied source SHA-256 before interpreting any record. A failure
is an expected, valid result for this proof; do not increase bounds or relax
constraints to force completion.

## Limitations and M15B recommendation

The proof has intentionally poor part efficiency: one plate per required
support cell, no colour selection, no shape-aware parts, no source-distance
ranking, no local replacement, and no attempt to bridge unsupported overhangs.
It can also return multiple connected components, which it records but does
not equate with physical stability.

For M15B, retain this bounded support-first order and add exactly one local
neighbourhood operation: replace a bounded rectangular plate cluster with
mechanically evaluated multi-stud rectangles, accepted only when it preserves
coverage, direct support, collision freedom, protected space, the hard cap,
and does not worsen frozen silhouette metrics. Measure candidate count and
runtime per neighbourhood before considering local CP-SAT. Do not partition
the model into independently packed regions and do not revive M14B's recursive
support-chain construction.
