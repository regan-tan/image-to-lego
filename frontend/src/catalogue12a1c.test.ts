import { readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import catalogue from "../../backend/app/conversion/generated_part_catalogue.json";
import { deriveLegoBuildSteps } from "./legoBuildInstructions";
import { createLegoPartsList, createPurchaseReadyPartsList } from "./legoPartsList";
import { generatedPartRenderGeometry } from "./legoRenderGeometry";
import { legoModelSchema } from "./schemas/legoModels";
import a3009 from "../../backend/app/conversion/part_geometry_assets/3009.json";
import a3008 from "../../backend/app/conversion/part_geometry_assets/3008.json";
import a2456 from "../../backend/app/conversion/part_geometry_assets/2456.json";
import a3007 from "../../backend/app/conversion/part_geometry_assets/3007.json";
import a3666 from "../../backend/app/conversion/part_geometry_assets/3666.json";
import a3460 from "../../backend/app/conversion/part_geometry_assets/3460.json";
import a3795 from "../../backend/app/conversion/part_geometry_assets/3795.json";
import a3034 from "../../backend/app/conversion/part_geometry_assets/3034.json";

const assets = { "3009": a3009, "3008": a3008, "2456": a2456, "3007": a3007, "3666": a3666, "3460": a3460, "3795": a3795, "3034": a3034 };
const grid = { widthStuds: 20, depthStuds: 20, heightPlates: 10 };
const model = legoModelSchema.parse({ partCount: 0, placements: [], dimensions: { ...grid, widthMm: 160, depthMm: 160, heightMm: 32 }, metadata: { algorithmVersion: "offline-experimental-pose-adapter-v1", sourceSha256: "a".repeat(64), occupiedCellCount: 0, gridSize: grid, candidateCount: 0, occupancyMode: "not-evaluated", placementRepresentation: "canonical-upright-v1" } });

describe("long rectangular authored geometry", () => {
  it.each(Object.entries(assets))("uses authored mesh for %s at every quarter turn", (id, asset) => {
    const part = catalogue.find((p) => p.partId === id)!;
    for (const angle of [0, 90, 180, 270] as const) {
      const placement = { brickType: id, partId: id, geometryAsset: id, dimensions: { lengthStuds: part.lengthStuds, widthStuds: part.widthStuds, heightPlates: part.heightPlates }, position: { x: 3, y: 2, z: 2 }, orientationDegrees: angle, color: "black" };
      const mesh = generatedPartRenderGeometry(placement, model);
      expect(mesh).not.toBeNull();
      expect(Array.from(mesh!.indices)).toEqual(asset.indices);
      for (let i = 0; i < asset.positions.length; i += 3) {
        const x = asset.positions[i]!, y = asset.positions[i + 1]!;
        const [rx, ry] = angle === 0 ? [x, y] : angle === 90 ? [y, part.lengthStuds - x] : angle === 180 ? [part.lengthStuds - x, part.widthStuds - y] : [part.widthStuds - y, x];
        expect(mesh!.vertices[i]).toBeCloseTo(rx - 7, 5);
        expect(mesh!.vertices[i + 1]).toBeCloseTo((asset.positions[i + 2]! - 3) * 0.4, 5);
        expect(mesh!.vertices[i + 2]).toBeCloseTo(ry - 8, 5);
      }
    }
  });
});
const directory = process.env.M12A1C_OUTPUT;
describe.skipIf(!directory)("saved packing artifacts", () => {
  it("reconciles inventory and instructions", () => {
    for (const fixture of ["6x1x3", "8x1x3", "6x2x3", "8x2x3", "6x1x1", "8x1x1", "6x2x1", "8x2x1"]) {
      const dir = resolve(directory!, fixture);
      const saved = legoModelSchema.parse(JSON.parse(readFileSync(resolve(dir, "canonical-artifact.json"), "utf8")));
      const inventory = createLegoPartsList(saved);
      expect(inventory.valid).toBe(true);
      if (!inventory.valid) throw new Error("Inventory metadata conflict");
      const steps = deriveLegoBuildSteps(saved);
      expect(steps.flatMap((step) => step.placementIndices).sort((a, b) => a - b)).toEqual(saved.placements.map((_, i) => i));
      expect(inventory.totalPartCount).toBe(saved.placements.length);
      const purchase = createPurchaseReadyPartsList(inventory.parts, saved.metadata.algorithmVersion, saved.metadata.partColorVerificationVersion);
      expect(purchase.parts).toHaveLength(0);
      expect(purchase.unresolvedParts.reduce((sum, row) => sum + row.part.quantity, 0)).toBe(saved.partCount);
      writeFileSync(resolve(dir, "inventory.json"), JSON.stringify(inventory, null, 2) + "\n");
      writeFileSync(resolve(dir, "instructions.json"), JSON.stringify(steps, null, 2) + "\n");
    }
  });
});
