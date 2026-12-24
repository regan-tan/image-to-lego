import { readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { createLegoPartsList, createPurchaseReadyPartsList } from "./legoPartsList";
import { deriveLegoBuildSteps } from "./legoBuildInstructions";
import { generatedPartRenderGeometry, sharedPartRenderGeometry } from "./legoRenderGeometry";
import { legoModelSchema } from "./schemas/legoModels";
import tile from "../../backend/app/conversion/part_geometry_assets/3070b.json";
import roundPlate from "../../backend/app/conversion/part_geometry_assets/6141.json";
import roundBrick from "../../backend/app/conversion/part_geometry_assets/3062b.json";
import cornerPlate from "../../backend/app/conversion/part_geometry_assets/30357.json";

import rightWing from "../../backend/app/conversion/part_geometry_assets/43722.json";
import leftWing from "../../backend/app/conversion/part_geometry_assets/43723.json";

import squareTile from "../../backend/app/conversion/part_geometry_assets/3068b.json";
import rectangularTile from "../../backend/app/conversion/part_geometry_assets/3069b.json";
import roundTile from "../../backend/app/conversion/part_geometry_assets/14769.json";

import cornerBrick from "../../backend/app/conversion/part_geometry_assets/3063b.json";
import invertedSlope from "../../backend/app/conversion/part_geometry_assets/3747b.json";
import smallRoundTile from "../../backend/app/conversion/part_geometry_assets/98138.json";

const m12c2Assets = [tile, roundPlate, roundBrick, cornerPlate];
const turns = [0, 90, 180, 270] as const;
const batches = [
  { label: "M12C.5", directory: process.env.M12C5_OUTPUT, assets: [cornerBrick, invertedSlope, smallRoundTile] },
  { label: "M12C.2", directory: process.env.M12C2_OUTPUT, assets: m12c2Assets },
  { label: "M12C.3", directory: process.env.M12C3_OUTPUT, assets: [rightWing, leftWing] },
  { label: "M12C.4", directory: process.env.M12C4_OUTPUT, assets: [squareTile, rectangularTile, roundTile] },
];

for (const {label, directory, assets} of batches) {
  const cases = assets.flatMap(asset => turns.map(angle => ({ asset, angle, name: `${asset.partId}-${angle}` })));
  describe.skipIf(!directory)(`${label} audited canonical fixtures`, () => {
  it.each(cases)("reconciles $name through authored geometry, inventory, layers and GLB", async ({ asset, angle, name }) => {
    const folder = resolve(directory!, name);
    const model = legoModelSchema.parse(JSON.parse(readFileSync(resolve(folder, "canonical-artifact.json"), "utf8")));
    const provenance = JSON.parse(readFileSync(resolve(folder, "provenance.json"), "utf8"));
    expect(model.metadata.sourceSha256).toBe(provenance.sourceSha256);
    expect(model.placements.map(p => ({ partId: p.partId, position: [p.position.x, p.position.y, p.position.z], rotation: p.orientationDegrees, colour: p.color }))).toEqual(provenance.poses);
    const subject = model.placements.find(p => p.partId === asset.partId)!;
    expect(subject).toMatchObject({ geometryAsset: asset.partId, orientationDegrees: angle, colorId: "ldraw:0", colorHex: "#05131D" });
    expect(sharedPartRenderGeometry(subject)).toBeNull();
    expect(sharedPartRenderGeometry(subject, "canonical-upright-v1")).not.toBeNull();
    const mesh = generatedPartRenderGeometry(subject, model)!;
    expect(Array.from(mesh.indices)).toEqual(asset.indices);
    expect(mesh.vertices.length).toBe(asset.positions.length);
    const { lengthStuds: l, widthStuds: w } = subject.dimensions;
    const { x: ax, y: ay, z: az } = subject.position;
    for (let i = 0; i < asset.positions.length; i += 3) {
      const [rawX, rawY, z] = asset.positions.slice(i, i + 3);
      const offset = asset.partId === "14769" ? -0.0000252455 : 0;
      const x = rawX + offset, y = rawY + offset;
      const rotated = { 0: [x, y], 90: [y, l - x], 180: [l - x, w - y], 270: [w - y, x] }[angle];
      expect(mesh.vertices[i]).toBeCloseTo(ax + rotated[0] - model.dimensions.widthStuds / 2, 5);
      expect(mesh.vertices[i + 1]).toBeCloseTo((az + z - model.dimensions.heightPlates! / 2) * 0.4, 5);
      expect(mesh.vertices[i + 2]).toBeCloseTo(ay + rotated[1] - model.dimensions.depthStuds / 2, 5);
    }
    const inventory = createLegoPartsList(model);
    expect(inventory.valid).toBe(true);
    if (!inventory.valid) throw new Error("Conflicting inventory");
    const expected = new Map<string, number>();
    for (const p of model.placements) {
      const key = `${p.partId}/${p.colorId}`;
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
    for (const [file, value] of [["inventory.json", inventory], ["instructions.json", steps], ["frontend-readback.json", { placements: model.partCount, authoredVertices: mesh.vertices.length / 3, inventory: inventory.totalPartCount, purchaseReady: purchase.parts.length }]]) {
      writeFileSync(resolve(folder, file as string), JSON.stringify(value, null, 2) + "\n", { flag: "wx" });
    }
  });
});
}
