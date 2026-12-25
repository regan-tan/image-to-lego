# V8.2B general-input fidelity

V8.2B recovered both failing subjects at their V8.1 resolutions and 2,500-piece cap. Sheen Chair rose from 3.03% to 74.85% mean authored silhouette IoU. Barramundi Fish went from an empty pack to an independently audited build at 75.91% IoU. The four archived controls used the original construction path.

## Where geometry was lost

Both GLBs passed byte, finite-coordinate and triangle checks. The loader applied the scene graph transforms, then mapped Y-up to LEGO coordinates as `(x, -z, y)` and scaled uniformly from the transformed lower bounds. Neither trace dropped triangles. Self-intersections were outside the topology check.

- **Sheen Chair.** The label has a translated, five-degree node transform. The metal, wood and fabric nodes are at identity. The welded mesh has 39,936 triangles in 46 edge-connected components, with 1,304 open boundary edges, no non-manifold edges and consistent winding. Two components are closed. The fabric includes the major open surfaces of the seat and back. Open components are valid V8 inputs, but their ambiguous parity votes cannot establish solid material. At the 34 × 24 × 71 grid, the centre scans marked 9,177 volume-target cells and 4,397 surface cells, of which 2,330 lay outside the volume target. Only two cells under the feet made it into the ground layer. Continuous source triangles crossed 16 ground cells across the four feet. Material permission retained 8,235 cells and protected a 942-cell cavity mask. Only 22 of 3,516 shell cells had a layer-by-layer path to ground, and no reinforcement was routed. The packer exhausted candidates after 332,688 operations with 10 subject pieces through layer 10. The 15-piece foundation bonded the available subject. The independent audit and authored export both passed, faithfully reproducing the incomplete pack.
- **Barramundi Fish.** A node transform rotates the fish 180 degrees about Y. Its welded mesh has 3,864 triangles in three closed, consistently wound components and zero open or non-manifold edges. The source is long in depth. A width of 16 studs is the largest that fits the 100,000-cell envelope, giving a 16 × 73 × 81 grid. The scans observed two surface cells at the ground layer near a fin, but the parity and thin-interval target admitted neither. The 16,826-cell volume target began at layer 1 and ended at layer 65. Surface observations extended to layer 77, and triangle intersections to layer 80. The 6,780-cell cavity mask and 10,046-cell material mask left all 5,459 shell cells without a ground path. Packing stopped with uncovered target cells and zero pieces after 548,664 operations. Neither foundation construction nor independent audit or export ran.

The first loss was the centre-sampled material target. Its apparent shape was still plausible in the five orthographic views, at 89.46% mean target IoU for the chair and 90.58% for the fish. The lost structural contacts mattered more than the target's projected area. Both packs stayed below the operation and piece limits. Using the existing scan hits alone still left the chair's reachable region ending at layer 39.

## Correction

Keep V8.1 planning when at least half of its shell has a route to ground. Otherwise, including an empty shell, reuse the existing triangle/box intersection test to recover mesh-touched cells. The intersection tests use the remaining scanline sampling budget and bounded batches. Only directly intersected cells outside the original cavity become new material. The existing reinforcement planner runs over those permissions, and packing, candidate protection, foundation construction and independent validation use their existing limits. Both final cavity masks matched V8.1 cell for cell, with zero stud exceptions. An empty pack gets a distinct conversion error with guidance to check the up axis and connected base.

This admitted 3,323 additional cells for the chair and 4,370 for the fish. Reachable original shell cells increased from 22 to 2,696 for the chair and from 0 to 3,682 for the fish under the planner's one-step reachability model. The packed builds reached native layers 70 and 80 after 300,371 and 388,353 candidate operations. Coarse cells thicken thin surfaces, and the corrected demand masks had lower mean silhouette IoU, 85.11% and 88.43%. The authored assemblies recover the main shapes but leave gaps under the chair cushions and in the lower fish fins and tail. The fish's large depth loss reflects the remaining discrepancies in the matched frame.

## Matched results

The five orthographic cameras use 400 × 400 pixels in the same 32-stud source frame and align the top of each foundation with the source origin. The chair reuses the V8.1 camera bounds. The fish uses source-only bounds because V8.1 emitted no geometry. Both corrected exports fit all five camera frames. Authored depth loss averages over the union of visible rays, charges missing and excess rays 16 mm, and caps matched-ray error at 16 mm. The two changed cases use normal V8.2B CLI outputs and Windows worker-compute timings, including serialization but excluding readback and benchmarking. Peak memory is process peak working set. The archived control times and peaks are single Linux worker samples.

| Model | Subject + foundation | Demand cells covered | Authored depth loss, mm | Mean IoU | Missing / excess rays | Worker s / peak MiB | Independent support edges |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Chair, V8.1 | 10 + 15 | 22 / 3,516 | 15.849 | 3.03% | 242,742 / 5,652 | 5.83 / 330 | 24 |
| Chair, V8.2B | 694 + 43 | 5,219 / 7,637 | 8.164 | 74.85% | 25,008 / 44,767 | 33.69 / 368 | 1,028 |
| Fish, V8.1 | 0 + 0 | 0 / 5,459 | — | — | — | 3.72 / 319 | — |
| Fish, V8.2B | 923 + 5 | 7,024 / 10,011 | 13.510 | 75.91% | 20,844 / 14,091 | 43.71 / 475 | 1,202 |
| Duck, reused | 1,417 + 15 | 5,691 / 7,109 | 4.539 | 95.66% | 5,173 / 7,628 | 56.63 / 457 | 1,818 |
| Avocado, reused | 1,608 + 3 | 7,281 / 7,856 | 3.681 | 95.94% | 5,801 / 3,575 | 77.82 / 649 | 2,032 |
| Mansion, reused | 1,535 + 74 | 9,150 / 9,870 | 4.576 | 91.36% | 10,495 / 19,981 | 87.21 / 650 | 2,160 |
| BoomBox, reused | 2,149 + 43 | 8,690 / 10,491 | 4.099 | 94.71% | 12,365 / 10,936 | 151.24 / 719 | 2,824 |

On the fixed V8.1 demand masks, the chair covered 2,593 of 3,516 cells, up from 22. The fish covered 3,958 of 5,459, up from zero. On their V8.2B masks the builds had 2,418 and 2,987 missing demand cells and 1,495 and 2,261 permitted subject body cells beyond demand. All successful builds passed the independent material, cavity, body/stud collision, dependency and grounding checks as one component. The authored GLB and LDraw readback verified every placement. Conversion success went from 1/2 to 2/2 for the failing subjects, or 5/6 to 6/6 including the four reused controls.

| Model | Front | Rear | Side | Opposite side | Top |
| --- | ---: | ---: | ---: | ---: | ---: |
| Chair, V8.1 | 1.34% | 1.34% | 1.80% | 1.80% | 8.86% |
| Chair, V8.2B | 70.00% | 70.00% | 70.29% | 70.29% | 93.69% |
| Fish, V8.2B | 75.13% | 75.13% | 70.95% | 70.95% | 87.37% |
| Duck, reused | 95.69% | 95.69% | 95.21% | 95.21% | 96.50% |
| Avocado, reused | 96.24% | 96.24% | 95.48% | 95.48% | 96.25% |
| Mansion, reused | 93.65% | 93.65% | 91.00% | 91.00% | 87.50% |
| BoomBox, reused | 92.91% | 92.91% | 95.26% | 95.26% | 97.22% |

All four archived workers had matching source and artifact digests, cap, native grid and canonical representations. V8.2B reproduced their material, cavity, reinforcement and demand masks and replayed the independent audits against the archived placements. Their published geometry, camera measurements and timing samples were reused. Classic V4 remains the default.

## Local evidence and replay

The shared workspace's ignored `artifacts/v82b-evidence/` directory contains `summary.json`, baseline masks, the verified worker outputs, and `matched/SheenChair/` and `matched/BarramundiFish/`. Each matched directory has source, voxel demand and authored geometry in the same camera, with missing rays in blue and excess in red. Control renders and camera measurements are in the original `artifacts/v8-adaptive-resolution-evidence/<model>-adaptive-2500/` directories. The V8.2A checkpoint is in `artifacts/v82a-part-selection/checkpoint/` alongside its original evidence.

From the V8.2B backend, using the repository's existing Python environment and local GLBs:

```powershell
python -m scripts.check_high_fidelity high-fidelity <source.glb> <new-output-folder> --max-parts 2500
```

The local `qualify.py` in the evidence directory replays both matched views and the four controls. Invoke it from this worktree's backend with `verified` as its argument to read the saved verified outputs:

```powershell
python -c "exec(open('../../../artifacts/v82b-evidence/qualify.py').read())" verified
```

The focused regressions exercise open and closed versions of a sub-stud support missed by the scanlines, plus exact cavity-mask preservation when a triangle crosses a protected cell. All 25 focused backend tests passed, along with Ruff lint and formatting, strict mypy and the local backend Docker build.

Across the broad backend runs and reruns, 1,026 cases passed and 50 were skipped. The packing-limit log assertion passed after preserving its existing wording. A legacy preview test hit a Windows state-file error during a parallel run and passed on an isolated rerun.

## Integration verification

The real conversion job processor ran from the built Linux backend image with networking disabled, one CPU, 2 GiB of memory and a 900-second timeout, using local repository and Blob fakes. The API queued the jobs and returned read URLs for the successfully published artifacts. Both canonical JSON files matched their archived Windows counterparts byte for byte.

| Model | Pieces | Linux worker seconds | Peak process RSS (MiB) |
| --- | ---: | ---: | ---: |
| Sheen Chair | 737 | 36.2 | 385 |
| Barramundi Fish | 928 | 110.2 | 491 |

The application viewer fixture loaded the published JSON for both models. All placements used authored geometry, and the inventory, build instructions and purchase-ready CSV quantities matched the canonical counts.

The focused tests cover an empty shell and both sides of the 50% ground-reachability threshold, including equality. Intersection tests cover true face contacts, bounding-box false positives and degenerate triangles. Recovery uses the unused portion of the 16-million-operation sampling budget and checks the triangle/cell pair count before visiting batches of up to 8,192 pairs. The existing 100,000-cell grid, four-million-operation packing budget and 24,000-body-cell audit limit continue to apply. When the sampling stage consumed the entire allowance in a forced Linux run, the worker recorded a safe terminal failure and produced no canonical artifact.

The mode identifier, persisted settings and canonical JSON format are unchanged. Completed jobs continue serving their saved artifacts. After a retry, the worker can reuse a matching canonical blob if publication was interrupted before finalization. If a V8.1 attempt left a blob whose bytes differ from V8.2B, the worker fails the retry with a canonical artifact conflict and preserves the existing blob. The release must account for in-flight attempts through the existing worker drain procedure.

These runs used local dependencies. Authenticated Azure staging and physical assembly remain unverified.
