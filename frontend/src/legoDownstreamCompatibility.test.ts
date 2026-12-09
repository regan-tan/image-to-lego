import { describe, expect, it } from "vitest";
import catalogue from "../../backend/app/conversion/generated_part_catalogue.json";
import { deriveLegoBuildSteps } from "./legoBuildInstructions";
import { createLegoPartsList, createPurchaseReadyPartsList } from "./legoPartsList";
import { legoModelSchema } from "./schemas/legoModels";

const specs = [
  ["3001", 0, "ldraw:0"], ["3020", 90, "ldraw:4"],
  ["54200", 180, "ldraw:0"], ["3039", 270, "ldraw:0"],
  ["3298", 90, "ldraw:0"], ["3039", 0, "ldraw:0"],
] as const;

describe("offline placement downstream compatibility", () => {
  it("reconciles canonical identities, colours and poses through inventory and steps", () => {
    const placements = specs.map(([id, rotation, colorId], index) => {
      const part = catalogue.find((entry) => entry.partId === id)!;
      return {
        brickType: part.family, partId: id, partName: part.name, shape: part.shape,
        geometryAsset: part.geometryAsset, dimensions: { lengthStuds: part.lengthStuds, widthStuds: part.widthStuds, heightPlates: part.heightPlates },
        position: { x: index * 4, y: 1, z: index % 2 }, orientationDegrees: rotation,
        color: colorId === "ldraw:4" ? "red" : "black", colorId,
        partColorVerified: part.verifiedColorIds.includes(colorId),
        externalIds: { bricklink: { partId: part.bricklinkId, colorId: colorId === "ldraw:4" ? 5 : 11 } },
      };
    });
    const grid = { widthStuds: 24, depthStuds: 4, heightPlates: 5 };
    const model = legoModelSchema.parse({ partCount: 6, placements, dimensions: { ...grid, widthMm: 192, depthMm: 32, heightMm: 16 }, metadata: { algorithmVersion: "offline-canonical-adapter-v1", sourceSha256: "fixture", occupiedCellCount: 0, gridSize: grid, candidateCount: 0, occupancyMode: "fixture", partColorVerificationVersion: "catalogue-v1" } });
    const canonical = legoModelSchema.parse({ ...model, metadata: { ...model.metadata, placementRepresentation: "canonical-upright-v1" } });
    expect(legoModelSchema.parse(JSON.parse(JSON.stringify(canonical))).metadata.placementRepresentation).toBe("canonical-upright-v1");
    expect(model.metadata.placementRepresentation).toBeUndefined();
    expect(legoModelSchema.safeParse({ ...model, metadata: { ...model.metadata, placementRepresentation: "unsupported" } }).success).toBe(false);
    const inventory = createLegoPartsList(model);
    expect(inventory.valid).toBe(true);
    if (!inventory.valid) throw new Error("Inventory did not reconcile");
    expect(inventory.totalPartCount).toBe(6);
    expect(inventory.parts.find((part) => part.partId === "3039")?.quantity).toBe(2);
    expect(inventory.parts.map((part) => part.partId).sort()).toEqual(["3001", "3020", "3039", "3298", "54200"]);
    const steps = deriveLegoBuildSteps(model);
    expect(steps.flatMap((step) => step.placementIndices).sort((a, b) => a - b)).toEqual([0, 1, 2, 3, 4, 5]);
    expect(steps.flatMap((step) => step.placementGuidance).sort((a, b) => a.placementIndex - b.placementIndex).map((p) => p.orientationDegrees)).toEqual([0, 90, 180, 270, 90, 0]);
    expect(steps.reduce((sum, step) => sum + step.parts.reduce((total, part) => total + part.quantity, 0), 0)).toBe(6);
    const sourcing = createPurchaseReadyPartsList(inventory.parts, model.metadata.algorithmVersion, model.metadata.partColorVerificationVersion);
    expect(sourcing.parts).toHaveLength(0);
    expect(sourcing.unresolvedParts.reduce((sum, entry) => sum + entry.part.quantity, 0)).toBe(6);
  });

  it("retains catalogue source variants and external aliases", () => {
    const ids = (id: string) => catalogue.find((part) => part.partId === id);
    expect(ids("3040b")).toMatchObject({ ldrawId: "3040b", bricklinkId: "3040" });
    expect(ids("3023")).toMatchObject({ ldrawId: "3023b", bricklinkId: "3023" });
    expect(ids("41769")).toMatchObject({ ldrawId: "41769a", bricklinkId: "41769" });
    expect(ids("41770")).toMatchObject({ ldrawId: "41770a", bricklinkId: "41770" });
  });
});
