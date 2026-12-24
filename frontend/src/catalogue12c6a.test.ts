import { readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { deriveLegoBuildSteps } from "./legoBuildInstructions";
import { createLegoPartsList, createPurchaseReadyPartsList } from "./legoPartsList";
import { generatedPartRenderGeometry, sharedPartRenderGeometry } from "./legoRenderGeometry";
import { legoModelSchema } from "./schemas/legoModels";

const directory = process.env.M12C6A_OUTPUT;
const names = directory ? Object.keys(JSON.parse(readFileSync(resolve(directory, "fixtures.json"), "utf8"))) : [];

describe.skipIf(!directory)("M12C.6A automatically selected assemblies", () => {
  it.each(names)("reconciles %s", async (name) => {
    const folder = resolve(directory!, name);
    const model = legoModelSchema.parse(JSON.parse(readFileSync(resolve(folder, "canonical-artifact.json"), "utf8")));
    const provenance = JSON.parse(readFileSync(resolve(folder, "provenance.json"), "utf8"));
    expect(model.metadata.sourceSha256).toBe(provenance.sourceSha256);
    expect(model.placements.map(p => ({ partId: p.partId, position: [p.position.x, p.position.y, p.position.z], rotation: p.orientationDegrees, colour: p.color }))).toEqual(provenance.poses);
    const authored = model.placements.filter(p => p.geometryAsset);
    expect(authored.some(p => p.partId === name.split("-")[0])).toBe(true);
    for (const placement of authored) {
      const mesh = generatedPartRenderGeometry(placement, model);
      expect(mesh).not.toBeNull();
      expect(mesh!.vertices.every(Number.isFinite)).toBe(true);
      expect(sharedPartRenderGeometry(placement, "canonical-upright-v1")).not.toBeNull();
    }
    const inventory = createLegoPartsList(model);
    expect(inventory.valid).toBe(true);
    if (!inventory.valid) throw new Error("Conflicting inventory");
    const expected = new Map<string, number>();
    for (const placement of model.placements) {
      const key = `${placement.partId}/${placement.colorId}`;
      expected.set(key, (expected.get(key) ?? 0) + 1);
    }
    expect(new Map(inventory.parts.map(p => [`${p.partId}/${p.colorId}`, p.quantity]))).toEqual(expected);
    const steps = deriveLegoBuildSteps(model);
    expect(steps.flatMap(s => s.placementIndices).sort((a, b) => a - b)).toEqual(model.placements.map((_, i) => i));
    for (const step of steps) {
      expect(step.placements).toEqual(step.placementIndices.map(i => model.placements[i]));
      expect(step.placements.every(p => p.position.z === step.layerZ)).toBe(true);
    }
    const purchase = createPurchaseReadyPartsList(inventory.parts, model.metadata.algorithmVersion, model.metadata.partColorVerificationVersion);
    expect(purchase.parts).toHaveLength(0);
    expect(purchase.unresolvedParts.reduce((sum, row) => sum + row.part.quantity, 0)).toBe(model.partCount);
    const bytes = Uint8Array.from(readFileSync(resolve(folder, "model.glb")));
    const { scene } = await new GLTFLoader().parseAsync(bytes.buffer, "");
    for (let i = 0; i < model.partCount; i++) expect(scene.getObjectByName(`placement_${String(i).padStart(6, "0")}`)).toBeDefined();
    for (const [file, value] of [["inventory.json", inventory], ["instructions.json", steps], ["frontend-readback.json", { placements: model.partCount, authoredMeshes: authored.length, purchaseReady: purchase.parts.length }]]) {
      writeFileSync(resolve(folder, file as string), JSON.stringify(value, null, 2) + "\n", { flag: "wx" });
    }
  });
});
