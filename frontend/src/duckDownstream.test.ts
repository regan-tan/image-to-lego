import { createHash } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import { deriveLegoBuildSteps } from "./legoBuildInstructions";
import { createLegoPartsList, createPurchaseReadyPartsList } from "./legoPartsList";
import { legoModelSchema } from "./schemas/legoModels";

interface SavedPose { partId: string; colour: string; position: [number, number, number]; rotation: number }
interface SavedResult { result: { finalPlacements: SavedPose[] } }

const sourcePath = process.env.DUCK_DOWNSTREAM_SOURCE;
const outputPath = process.env.DUCK_DOWNSTREAM_OUTPUT;

describe.skipIf(!sourcePath || !outputPath)("saved Duck downstream reconciliation", () => {
  it("reconciles the actual saved ordered poses using the application consumers", () => {
    const sourceBytes = readFileSync(sourcePath!);
    const saved = JSON.parse(sourceBytes.toString()) as SavedResult;
    const poses = saved.result.finalPlacements;
    const directory = resolve(outputPath!);
    const provenance = JSON.parse(readFileSync(resolve(directory, "provenance.json"), "utf8"));
    expect(createHash("sha256").update(sourceBytes).digest("hex")).toBe(provenance.inputSha256);
    const raw = JSON.parse(readFileSync(resolve(directory, "canonical-artifact.json"), "utf8"));
    const model = legoModelSchema.parse(raw);
    expect(model.metadata.placementRepresentation).toBe("canonical-upright-v1");
    expect(model.placements).toHaveLength(1979);
    expect(poses).toHaveLength(model.placements.length);
    const mismatch = { identity: 0, colour: 0, anchor: 0, rotation: 0 };
    const sourceGroups = new Map<string, number>();
    for (const [index, pose] of poses.entries()) {
      const placement = model.placements[index]!;
      if (placement.partId !== pose.partId) mismatch.identity++;
      if (placement.color !== pose.colour) mismatch.colour++;
      if (JSON.stringify(Object.values(placement.position)) !== JSON.stringify(pose.position)) mismatch.anchor++;
      if (placement.orientationDegrees !== pose.rotation) mismatch.rotation++;
      const key = JSON.stringify([pose.partId, pose.colour]);
      sourceGroups.set(key, (sourceGroups.get(key) ?? 0) + 1);
    }
    expect(mismatch).toEqual({ identity: 0, colour: 0, anchor: 0, rotation: 0 });
    const inventory = createLegoPartsList(model);
    expect(inventory.valid).toBe(true);
    if (!inventory.valid) throw new Error("Inventory metadata conflict");
    expect(inventory.totalPartCount).toBe(1979);
    const inventoryGroups = new Map(inventory.parts.map((part) => [JSON.stringify([part.partId, part.color]), part.quantity]));
    expect(inventoryGroups).toEqual(sourceGroups);
    expect(inventoryGroups.get(JSON.stringify(["3039", "black"]))).toBe(2);
    expect(model.placements.filter((placement) => placement.partId === "3039").map((placement) => ({
      color: placement.color, position: placement.position, rotation: placement.orientationDegrees,
    }))).toEqual([
      { color: "black", position: { x: 0, y: 27, z: 22 }, rotation: 180 },
      { color: "black", position: { x: 16, y: 11, z: 20 }, rotation: 90 },
    ]);
    const steps = deriveLegoBuildSteps(model);
    const indices = steps.flatMap((step) => step.placementIndices);
    const unique = new Set(indices);
    const missing = model.placements.length - unique.size;
    const duplicate = indices.length - unique.size;
    expect(missing).toBe(0);
    expect(duplicate).toBe(0);
    for (const step of steps) {
      expect(step.parts.reduce((sum, part) => sum + part.quantity, 0)).toBe(step.placements.length);
      expect(step.placements).toEqual(step.placementIndices.map((index) => model.placements[index]));
      const expectedGroups = new Map<string, number>();
      for (const placement of step.placements) {
        const key = JSON.stringify([placement.partId, placement.colorId]);
        expectedGroups.set(key, (expectedGroups.get(key) ?? 0) + 1);
      }
      expect(new Map(step.parts.map((part) => [JSON.stringify([part.partId, part.colorId]), part.quantity]))).toEqual(expectedGroups);
      for (const guide of step.placementGuidance) {
        expect(guide.position).toEqual(model.placements[guide.placementIndex]!.position);
        expect(guide.orientationDegrees).toBe(model.placements[guide.placementIndex]!.orientationDegrees);
      }
    }
    const sourcing = createPurchaseReadyPartsList(inventory.parts, model.metadata.algorithmVersion, model.metadata.partColorVerificationVersion);
    expect(sourcing.parts).toHaveLength(0);
    expect(sourcing.unresolvedParts.reduce((sum, row) => sum + row.part.quantity, 0)).toBe(1979);
    expect(sourcing.unresolvedParts.every((row) => row.reason === "unsupported_algorithm_version")).toBe(true);
    const report = {
      inputSha256: provenance.inputSha256, sourcePlacementCount: poses.length, adaptedPlacementCount: raw.placements.length,
      parsedPlacementCount: model.placements.length, inventoryTotal: inventory.totalPartCount,
      instructionTotal: indices.length, groups: inventory.parts.map(({ partId, color, colorId, quantity }) => ({ partId, color, colorId, quantity })),
      mismatch, missingPlacements: missing, duplicatePlacements: duplicate,
      instructionMode: "layer fallback; not a validated assembly sequence",
      unsupportedCases: ["Insertion, stability and other physical assembly constraints were not evaluated"],
      sourcing: { eligible: 0, excluded: 1979, reason: "unsupported_algorithm_version" },
    };
    for (const [name, value] of [["inventory.json", inventory], ["instructions.json", steps], ["reconciliation.json", report]] as const) {
      writeFileSync(resolve(directory, name), JSON.stringify(value, null, 2) + "\n", { flag: "wx" });
    }
  });
});
