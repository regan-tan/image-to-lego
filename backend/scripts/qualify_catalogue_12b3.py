"""Reconcile saved M12B assemblies through offline canonical consumers."""

import argparse
import csv
import subprocess
import sys
from collections import Counter
from itertools import product
from pathlib import Path, PureWindowsPath

import numpy as np
import trimesh

from app.conversion.experimental_artifact import adapt_experimental_poses
from app.conversion.experimental_assembly import Assembly, Work
from app.conversion.specialised_reconstruction import M12B_SURFACE_IDS
from app.conversion.v8_inspection import canonical_glb_export
from app.conversion.v8_outputs import canonical_ldraw_export
from scripts.export_canonical_glb import readback as glb_readback
from scripts.export_canonical_ldraw import readback as ldraw_readback
from scripts.export_canonical_ldraw import source_vertices
from scripts.run_catalogue_12b2 import assembly_inputs, compare, decode, save, surface
from scripts.run_catalogue_12b3_real import OUTPUT, ROOT, SYNTHETIC, digest, protocol, read

TURNS = (0, 90, 180, 270)
TARGETS = ("incline", "bridge", "broad-curve", "flat")
FIXTURES = {
    "3037": "m12b1a3/assemblies-audited.json",
    "93273": "m12b1b/93273-assemblies.json",
    "88930": "m12b1b/88930-assemblies.json",
}
# Reviewed source frames stated independently in the M12B.1 geometry reports.
SOURCE_FRAMES = {
    "3037": ((0, 2), (2, 1.5, 3)),
    "93273": ((2, 0), (2, 0.5, 0)),
    "88930": ((0, 2), (2, 1, 0)),
}


def rebuild(poses: list, allowed: np.ndarray, protected: frozenset, cap: int):
    work = Work()
    state = Assembly.build(tuple(map(decode, poses)), allowed, protected, cap, work)
    state.audit(cap, work)
    if len(state.groups) != 1 or len(state.grounded) != len(poses):
        raise ValueError("Saved assembly is not one fully grounded component")
    return state, {
        "status": "passed",
        "grounded": sorted(state.grounded),
        "edges": sorted(state.edges),
        "groups": [sorted(group) for group in state.groups],
        "work": dict(work.counts),
    }


def check_synthetic(output: Path) -> dict:
    frozen = read(SYNTHETIC / "protocol.json")
    protocol()  # Check exact synthetic stock, score, order and protocol digest.
    if (SYNTHETIC / "protocol.json").read_bytes() != (
        SYNTHETIC / "replay/protocol.json"
    ).read_bytes():
        raise ValueError("Saved repeat protocol differs")
    comparisons = read(SYNTHETIC / "comparisons.json")
    if comparisons != read(SYNTHETIC / "replay/comparisons.json"):
        raise ValueError("Saved repeat comparisons differ")
    transaction_audit = read(SYNTHETIC / "transaction-audit.json")
    summary = read(SYNTHETIC / "summary.json")["arms"]
    arms = {}
    for target in TARGETS:
        spec = frozen["targets"][target]
        _, allowed, protected = assembly_inputs(spec, tuple(frozen["grid"]))
        _, target_cells = surface(spec)
        for arm in ("B0", "B1", "B2"):
            name = f"{target}-{arm}"
            path = SYNTHETIC / f"runs/{name}.json"
            original = read(path)
            repeated = read(SYNTHETIC / f"replay/runs/{name}.json")
            for row in (original, repeated):
                row.pop("searchSeconds")
                row["audit"].pop("seconds")
                row["result"].pop("timings")
            if original != repeated:
                raise ValueError(f"Repeat differed beyond timings: {name}")
            saved = read(path)
            result = saved["result"]
            poses = result["finalPlacements"]
            state, audit = rebuild(poses, allowed, protected, frozen["cap"])
            counts = Counter(p["partId"] for p in poses)
            if (
                saved["audit"]["status"] != "passed"
                or audit["grounded"] != saved["audit"]["grounded"]
                or audit["groups"] != saved["audit"]["groups"]
                or len(poses) != saved["partCount"]
                or counts != saved["identityUsage"]
                or not counts.keys() <= set(frozen["orderedStocks"][arm])
                or [p for p in poses if p["position"][2] == 0] != spec["foundation"]
                or transaction_audit[name]["audit"] != "passed"
                or len(transaction_audit[name]["acceptedTransactions"])
                != len(result["transactions"])
            ):
                raise ValueError(f"Saved mechanical or transaction audit disagrees: {name}")
            all_candidates = Counter(p["partId"] for p in result["candidates"])
            for key, entry in saved["newIdentities"].items():
                proposals = [p for p in result["candidates"] if p["partId"] == key]
                if (
                    all_candidates[key] != entry["proposedPlacements"]
                    or entry["enteredEnumeration"] != bool(proposals)
                    or entry["finalCommittedPlacements"] != [p for p in poses if p["partId"] == key]
                    or entry["acceptedTransactions"]
                    != sum(p.get("selected", False) for p in proposals)
                ):
                    raise ValueError(f"Saved selection evidence disagrees: {name}/{key}")
            if sorted(state.edges) != [tuple(edge) for edge in saved["audit"]["edges"]]:
                raise ValueError(f"Saved support edges disagree: {name}")
            occupied = set().union(*(shape.positive_volume for shape in state.shapes.values()))
            covered = len(occupied & target_cells)
            if saved["material"] != {
                "target": len(target_cells),
                "covered": covered,
                "coverage": covered / len(target_cells),
                "missing": len(target_cells - occupied),
                "excess": len(occupied - target_cells),
            } or any(summary[name][key] != saved[key] for key in ("fidelity", "material")):
                raise ValueError(f"Saved fidelity or coverage evidence disagrees: {name}")
            for fidelity in saved["fidelity"].values():
                for scope, prefix in (("local", "region-"), ("whole", "whole-")):
                    views = [v for key, v in fidelity["views"].items() if key.startswith(prefix)]
                    aggregate = fidelity[scope]
                    for metric in ("rays", "missing", "excess", "lossSumMmRays"):
                        if not np.isclose(sum(v[metric] for v in views), aggregate[metric]):
                            raise ValueError(
                                f"Saved view aggregate disagrees: {name}/{scope}/{metric}"
                            )
                    if not np.isclose(
                        aggregate["lossSumMmRays"] / aggregate["rays"], aggregate["meanLossMm"]
                    ):
                        raise ValueError(f"Saved depth mean disagrees: {name}/{scope}")
            arms[name] = {**saved, "freshAudit": audit, "sha256": digest(path)}
        for pair, measured in comparisons[target].items():
            treatment, reference = pair.split("-")
            if (
                compare(
                    arms[f"{target}-{reference}"],
                    arms[f"{target}-{treatment}"],
                    target,
                    frozen["utilityThresholds"],
                )
                != measured
            ):
                raise ValueError(f"Saved gate differs: {target}/{pair}")
    before = read(SYNTHETIC / "protocol-invalid-preflight.json")["targets"]["bridge"]
    after = frozen["targets"]["bridge"]
    comparable = set(after) - {"sourceFrames", "protectedMicrocells"}
    removed = sorted(
        set(map(tuple, before["protectedMicrocells"]))
        - set(map(tuple, after["protectedMicrocells"]))
    )
    if (
        any(before[key] != after[key] for key in comparable)
        or set(map(tuple, after["protectedMicrocells"]))
        != set(product(range(8, 16), range(4, 8), (7,)))
        or set(removed) != set(product(range(8, 16), range(4, 8), (6,)))
        or any(
            (SYNTHETIC / f"runs/{name}.json").stat().st_mtime_ns
            < (SYNTHETIC / "protocol.json").stat().st_mtime_ns
            for name in arms
        )
    ):
        raise ValueError("Saved bridge preflight adjustment or protocol ordering differs")
    collisions = read(SYNTHETIC / "bridge-rejection.json")["collidingAttempts"]
    if (
        [row["proposal"]["rotation"] for row in collisions] != [0, 180]
        or any(
            row["committed"]
            or not row["nominalOverlap"]
            or row["proposal"]["failure"] != "body collision"
            or row["proposal"] not in arms["bridge-B2"]["result"]["candidates"]
            or row["retiling"]
            != [{"partId": "3710", "position": [1, 1, 4], "rotation": 0, "colour": "black"}]
            for row in collisions
        )
        or arms["bridge-B2"]["result"]["finalPlacements"] != after["startingAssembly"]
    ):
        raise ValueError("Saved bridge collision evidence differs")
    save(
        output / "m12b2-readback.json",
        {
            "readbackOnly": True,
            "protocolSha256": digest(SYNTHETIC / "protocol.json"),
            "armRecordsMatchedExcludingTimings": len(arms),
            "arms": arms,
            "comparisons": comparisons,
            "bridgePreflight": {"removedMicrocells": removed, "alignedRejections": collisions},
        },
    )
    return frozen


def export_fixture(directory: Path, poses: list, source: Path, origin: str, audit: dict) -> dict:
    artifact = adapt_experimental_poses(poses, digest(source))
    directory.mkdir()
    path = directory / "canonical-artifact.json"
    save(path, artifact)
    artifact = read(path)
    ldraw_path = directory / "model.ldr"
    ldraw_path.write_text(canonical_ldraw_export(artifact), encoding="utf-8", newline="\n")
    ldraw = ldraw_path.read_text(encoding="utf-8")
    ldraw_report = ldraw_readback(artifact, ldraw)
    glb_path = directory / "model.glb"
    glb_path.write_bytes(canonical_glb_export(artifact))
    scene = trimesh.load(glb_path, file_type="glb", force="scene", process=False)
    glb_report, instances = glb_readback(artifact, scene, ldraw)
    records = [line.split() for line in ldraw.splitlines() if line.startswith("1 ")]
    transforms = []
    for i, pose in enumerate(poses):
        key = pose["partId"]
        if key not in SOURCE_FRAMES:
            continue
        axes, origin_studs = SOURCE_FRAMES[key]
        raw = source_vertices(key)
        local = np.round(raw[:, (*axes, 1)] / (20, 20, -8) + origin_studs, 6)
        asset = read(ROOT / f"backend/app/conversion/part_geometry_assets/{key}.json")
        np.testing.assert_allclose(local, np.asarray(asset["positions"]).reshape(-1, 3), atol=1e-6)
        # Probe canonical surfaces from the pinned DAT, independent of the render registry.
        bounds = np.asarray(asset["bounds"]["maximum"])
        probes = np.unique(
            np.concatenate(
                (
                    np.argmin(local, axis=0),
                    np.argmax(local, axis=0),
                    np.linspace(0, len(local) - 1, 17, dtype=int),
                )
            )
        )
        glb_transform, _ = scene.graph[instances[i]["node"]]
        matrix = np.array(records[i][5:14], dtype=float).reshape(3, 3)
        if not np.isclose(np.linalg.det(glb_transform[:3, :3]), 1):
            raise ValueError(f"GLB instance changed handedness: {key}")
        if int(np.linalg.det(matrix)) != (-1 if key == "93273" else 1):
            raise ValueError(f"LDraw source handedness differs: {key}")
        transforms.append(
            {
                "placementIndex": i,
                "partId": key,
                "angle": pose["rotation"],
                "sourceAxes": axes,
                "sourceOrigin": origin_studs,
                "visualOffset": [0, 0, 0],
                "ldrawTransform": records[i][2:14],
                "glbNodeTransform": glb_transform.tolist(),
                "authoredExtent": bounds.tolist(),
                "probes": [{"index": int(j), "local": local[j].tolist()} for j in probes],
            }
        )
    provenance = {
        "origin": origin,
        "source": source.relative_to(ROOT).as_posix(),
        "sourceSha256": digest(source),
        "poses": poses,
        "audit": audit,
    }
    save(directory / "provenance.json", provenance)
    save(
        directory / "export-readback.json",
        {
            "ldraw": ldraw_report,
            "glb": glb_report,
            "glbInstances": instances,
            "transforms": transforms,
            "files": {file.name: digest(file) for file in (path, ldraw_path, glb_path)},
        },
    )
    return {"partCount": len(poses), "origin": origin, "transforms": transforms}


def export_saved(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    frozen = check_synthetic(output)
    downstream = output / "downstream"
    downstream.mkdir()
    fixtures = {}
    for target, identity in (("incline", "3037"), ("broad-curve", "88930")):
        source = SYNTHETIC / f"runs/{target}-B2.json"
        poses = read(source)["result"]["finalPlacements"]
        if sum(p["partId"] == identity for p in poses) != 1:
            raise ValueError(f"Expected one automatically selected {identity} in {target}")
        _, allowed, protected = assembly_inputs(frozen["targets"][target], tuple(frozen["grid"]))
        _, audit = rebuild(poses, allowed, protected, frozen["cap"])
        name = f"{target}-B2"
        fixtures[name] = export_fixture(
            downstream / name, poses, source, "automatic M12B.2 B2", audit
        )
    for key, relative in FIXTURES.items():
        source = SYNTHETIC.parent / relative
        saved = read(source)
        if [row["angle"] for row in saved] != list(TURNS):
            raise ValueError(f"Fixture turns differ: {key}")
        for row in saved:
            poses = [
                {
                    "partId": p["part"],
                    "position": p["position"],
                    "rotation": p.get("angle", p.get("orientation")),
                    "colour": p.get("colour", p.get("color")),
                }
                for p in row["placements"]
            ]
            _, audit = rebuild(poses, np.ones((10, 10, 6), dtype=bool), frozenset(), len(poses))
            if (
                row["audit"] != "passed"
                or [tuple(edge) for edge in row["edges"]] != audit["edges"]
                or row["grounded"] != audit["grounded"]
                or [p["rotation"] for p in poses if p["partId"] == key] != [row["angle"]]
            ):
                raise ValueError(f"Saved mechanical fixture disagrees: {key}/{row['angle']}")
            name = f"{key}-{row['angle']}"
            fixtures[name] = export_fixture(
                downstream / name, poses, source, "manual grounded qualification fixture", audit
            )
    save(downstream / "fixtures.json", fixtures)


def source_inventories(output: Path) -> None:
    downstream = output / "downstream"
    summary = {}
    for name in read(downstream / "fixtures.json"):
        directory = downstream / name
        input_path = directory / "inventory.json"
        dest = directory / "offline-sourcing"
        subprocess.run(
            [
                sys.executable,
                str(ROOT / "backend/scripts/export_offline_sourcing.py"),
                str(input_path),
                str(dest),
            ],
            check=True,
        )
        sourcing = read(dest / "sourcing.json")
        placements = read(directory / "canonical-artifact.json")["placements"]
        expected = Counter((row["partId"], row["colorId"]) for row in placements)
        instructions = read(directory / "instructions.json")
        indices = [i for step in instructions for i in step["placementIndices"]]
        with (dest / "sourcing.csv").open(newline="", encoding="utf-8") as handle:
            csv_quantities = {
                (row["Part ID"], row["Color ID"]): int(row["Quantity"])
                for row in csv.DictReader(handle)
            }
        actual = {(p["partId"], p["colorId"]): p["quantity"] for p in sourcing["parts"]}
        if (
            expected != actual
            or expected != csv_quantities
            or len(actual) != len(sourcing["parts"])
            or sourcing["excludedQuantity"]
            or sourcing["eligibleQuantity"] != len(placements)
            or sorted(indices) != list(range(len(placements)))
        ):
            raise ValueError(f"Consumer counts differ: {name}")
        summary[name] = {
            "inventory": dict(
                (f"{part}/{colour}", count) for (part, colour), count in expected.items()
            ),
            "placements": len(placements),
            "instructionPlacements": len(indices),
            "offlineEligible": sourcing["eligibleQuantity"],
            "purchaseReady": 0,
        }
    save(downstream / "consumer-reconciliation.json", summary)


def historical_integrity(output: Path) -> None:
    previous = read(SYNTHETIC / "integrity.json")
    freeze = ROOT / "artifacts/catalog-expansion/milestone-11a/m11a2/execution-freeze.json"
    prior_freeze = previous["executionFreeze"]
    if digest(freeze) != prior_freeze["sealSha256"]:
        raise ValueError("Historical execution freeze bytes changed")
    for assets in previous["originalSourcesAndAssets"].values():
        for name, sha in assets.items():
            if digest(ROOT / name) != sha:
                raise ValueError(f"Historical source or asset changed: {name}")
    from app.conversion.ldraw_importer import referenced_source_files

    library = ROOT / "part_geometry/ldraw_source"
    for phase in ("m12aClosures", "m12bClosures"):
        for key, row in previous[phase].items():
            if (
                digest(ROOT / f"backend/app/conversion/part_geometry_assets/{key}.json")
                != row["assetSha256"]
                or {
                    p.relative_to(library).as_posix(): digest(p)
                    for p in referenced_source_files(library, f"{key}.dat")
                }
                != row["sources"]
            ):
                raise ValueError(f"Authored asset or closure changed: {phase}/{key}")
    for phase in previous["retainedHistoricalEvidence"].values():
        for name, sha in phase.items():
            if digest(ROOT / name) != sha:
                raise ValueError(f"Retained historical evidence changed: {name}")
    matches, mismatches = {}, {}
    for name, sha in read(freeze)["files"].items():
        current = digest(ROOT.joinpath(*PureWindowsPath(name).parts))
        if current == sha:
            matches[name] = current
        else:
            mismatches[name] = {"frozenSha256": sha, "currentSha256": current}
    old_mismatches = prior_freeze["intentionalMismatches"]
    new_mismatch = "backend\\app\\conversion\\v8_outputs.py"
    if set(mismatches) != set(old_mismatches) | {new_mismatch} or len(matches) != 112:
        raise ValueError("Unexpected historical execution mismatch")
    for name, row in old_mismatches.items():
        if any(mismatches[name][key] != val for key, val in row.items() if key in mismatches[name]):
            raise ValueError(f"M12B.2 intentional mismatch changed again: {name}")
        mismatches[name] = row
    current_protocol = protocol()
    from app.conversion import joint_reconstruction as joint
    from app.conversion import specialised_qualification as qualification
    from app.conversion.experimental_assembly import REVIEWED_IDS
    from app.conversion.packing_v8 import EXPANDED_PART_IDS, structural_parts
    from app.conversion.part_catalogue import ALL_PARTS, FITTER_PARTS

    geometry = ROOT / "backend/app/conversion/part_geometry_assets"
    conventional = [p.part_id for p in structural_parts()]
    stock = {
        "catalogue": [p.part_id for p in ALL_PARTS],
        "authored": sorted(p.stem for p in geometry.glob("*.json")),
        "nominalReviewed": sorted(REVIEWED_IDS | set(qualification.ROUND_PART_IDS)),
        "assemblyReviewed": sorted(REVIEWED_IDS),
        "expandedConventional": conventional + list(EXPANDED_PART_IDS),
        "historicalConventional": conventional,
        "productionFitter": [p.part_id for p in FITTER_PARTS],
    }
    if stock != previous["stockIdentities"] or sorted(joint.STOCK) != previous["jointStock"]:
        raise ValueError("Executable historical stock or ordering changed")
    save(
        output / "historical-integrity.json",
        {
            **previous,
            "stockIdentities": stock,
            "orderedStocks": current_protocol["orderedStocks"],
            "orderedRetilingShapes": current_protocol["orderedRetilingShapes"],
            "experimentalSurfaceIdentities": M12B_SURFACE_IDS,
            "executionFreeze": {
                **prior_freeze,
                "matches": matches,
                "intentionalMismatches": mismatches,
            },
        },
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("export", "readback", "source", "integrity"))
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    operations = {
        "export": export_saved,
        "readback": check_synthetic,
        "source": source_inventories,
        "integrity": historical_integrity,
    }
    operations[args.command](args.output)


if __name__ == "__main__":
    main()
