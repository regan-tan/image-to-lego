# Milestone 6A.P: incomplete preflight

The real-model pilot is **not complete**. Both baselines remain unverified and
neither A0 nor A1 was run. No fidelity comparison or conclusion about specialised
parts is available. The following is preliminary local evidence, not the
complete independent baseline audit required for this milestone.

| Model | Baseline | Generated / eligible / scored / accepted | Parts | Authored local / whole error | Search runtime / stop |
| --- | --- | --- | ---: | --- | --- |
| Duck | Unverified; protected-volume audit missing | Unavailable | 1,975 original | Unavailable | Not run |
| Mansion | Unverified; protected-volume audit missing | Unavailable | 1,330 original | Unavailable | Not run |

## Preflight evidence

The source GLB, canonical physical pose, frozen protocol and frozen mask hashes
match `pilot-freeze.json` for both cases. The stock records, after the historical
two-plate foundation lift and pose conversion, reproduce the ordered archived
physical placement records exactly, including colours and transforms. The
foundation counts also match. The preliminary colour check found no unverified
identity/colour pairs. The complete values and mask inventories are in the local
ignored `artifacts/catalog-expansion/milestone-6ap/preflight.json`.

Using the archived permission and foundation arrays, a preliminary
`experimental_assembly.Assembly.build` completed for each original assembly with
the 2,500-part cap and default work limits. It checked the current reviewed
geometry, body and stud interactions, permissions, support and grounding. Duck
charged 467,356 validation-work units; Mansion charged 261,337. **This probe
passed an empty protected set and is not a baseline qualification.** In
particular, it does not establish protected body or stud clearance, all
historical foundation rules, or retained dependency preservation for this pilot.

The frozen archives contain cavity masks, but their exact mapping to the current
microcell protected-body and protected-stud contract has not been established.
A literal expansion of each cavity cell into 64 microcells would require
1,307,008 cells for Duck and 111,296 for Mansion, exceeding the unchanged
100,000 protected-cell budget. This calculation does **not** establish that
literal expansion is the correct historical protection policy or prove that a
compatible bounded representation is impossible. The historical treatment of
inherited cavity occupation and the physical foundation lift must be reconciled
before either model can be fully audited. Do not pass an empty set or silently
increase the budget to qualify the models. If a shared assembly or mechanical
implementation change is necessary, stop and review that scope separately as
requested.

The original GLBs, poses, masks and other archived evidence were not modified.
The local preflight is reproducible from `backend/` with the existing environment:

```powershell
$env:PYTHONPATH='.'
.\.venv\Scripts\python.exe ..\artifacts\catalog-expansion\milestone-6ap\preflight.py
```

This is a diagnostic script, not a finished fail-closed pilot runner. It does not
freeze cameras, produce overlays, count candidate funnels, run matched arms or
calculate authored fidelity. No inspection images or accepted transactions were
produced. The existing historical images and fidelity records are not relabelled
as matched pilot results.

## Verification and next work

The preflight script ran for both cases. No M4A–M6A.C regression, parity,
catalogue preservation, Ruff, formatting, mypy, full backend suite or Docker check
was run for this incomplete work. The earlier M6A.C report's results remain
historical evidence, not new verification. The only tracked file added is this
report; the script, JSON and log are local ignored artifacts. The unrelated
untracked file present before this work was left untouched.

Next, establish the precise archived protection and inherited-cavity semantics,
then determine whether the existing bounded validator can represent them without
changing contracts or limits. Complete both independent audits before freezing
source cameras and proceeding with any qualifying matched experiment. Do not
choose a ranking or proposal algorithm change from these preliminary results.
