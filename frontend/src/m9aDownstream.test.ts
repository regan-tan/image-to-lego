import { createHash } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import { deriveLegoBuildSteps } from "./legoBuildInstructions";
import { createLegoPartsList } from "./legoPartsList";
import { legoModelSchema } from "./schemas/legoModels";

const sourcePath = process.env.M9A_FIXTURE_SOURCE;
const outputPath = process.env.M9A_FIXTURE_OUTPUT;

describe.skipIf(!sourcePath || !outputPath)("audited M9A fixture reconciliation", () => {
  it("preserves the saved poses through the application inventory and layer guide", () => {
    const source = readFileSync(sourcePath!);
    const saved = JSON.parse(source.toString());
    const directory = resolve(outputPath!);
    const provenance = JSON.parse(readFileSync(resolve(directory, "provenance.json"), "utf8"));
    expect(createHash("sha256").update(source).digest("hex")).toBe(provenance.inputSha256);
    const model = legoModelSchema.parse(JSON.parse(readFileSync(resolve(directory, "canonical-artifact.json"), "utf8")));
    const poses = saved.arms.treatment.finalPlacements;
    expect(model.placements).toHaveLength(2);
    expect(model.placements.map((p) => ({ partId: p.partId, colour: p.color, position: [p.position.x, p.position.y, p.position.z], rotation: p.orientationDegrees }))).toEqual(poses);
    const inventory = createLegoPartsList(model);
    expect(inventory.valid).toBe(true);
    if (!inventory.valid) throw new Error("Inventory metadata conflict");
    expect(inventory.totalPartCount).toBe(2);
    const groups = new Map(inventory.parts.map((p) => [`${p.partId}/${p.color}`, p.quantity]));
    expect(groups).toEqual(new Map(poses.map((p: { partId: string; colour: string }) => [`${p.partId}/${p.colour}`, 1])));
    const steps = deriveLegoBuildSteps(model);
    const indices = steps.flatMap((step) => step.placementIndices);
    expect([...indices].sort()).toEqual([0, 1]);
    for (const step of steps) {
      expect(step.placements).toEqual(step.placementIndices.map((index) => model.placements[index]));
    }
    for (const [name, value] of [["inventory.json", inventory], ["instructions.json", steps], ["reconciliation.json", { sourceSha256: provenance.inputSha256, placements: poses, instructionIndices: indices, inventoryTotal: inventory.totalPartCount, instructionMode: "layer guide; physical build order not evaluated" }]] as const) {
      writeFileSync(resolve(directory, name), JSON.stringify(value, null, 2) + "\n", { flag: "wx" });
    }
  });
});
