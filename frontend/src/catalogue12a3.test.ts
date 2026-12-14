import { readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import { deriveLegoBuildSteps } from "./legoBuildInstructions";
import { createLegoPartsList, createPurchaseReadyPartsList } from "./legoPartsList";
import { legoModelSchema } from "./schemas/legoModels";

const root = process.env.M12A3_SOURCE;
const output = process.env.M12A3_OUTPUT;
describe.skipIf(!root || !output)("saved audited real-model consumers", () => {
  it("reconciles actual R1 placements through inventory and layer instructions", () => {
    for (const name of ["lantern", "avocado", "BoomBox"]) {
      const folder = name === "lantern" ? root! : resolve(root!, name);
      const artifact = name === "lantern" ? "lantern-R1-P-canonical.json" : "R1-P-canonical.json";
      const model = legoModelSchema.parse(JSON.parse(readFileSync(resolve(folder, artifact), "utf8")));
      const saved = JSON.parse(readFileSync(resolve(folder, "R1-P.json"), "utf8"));
      expect(saved.audit).toBe("passed");
      expect(model.placements.map((p) => ({ partId: p.partId, position: [p.position.x,p.position.y,p.position.z], rotation: p.orientationDegrees, colour: p.color }))).toEqual(saved.poses);
      const inventory = createLegoPartsList(model);
      expect(inventory.valid).toBe(true);
      if (!inventory.valid) throw new Error("Conflicting inventory");
      expect(inventory.totalPartCount).toBe(model.partCount);
      const steps = deriveLegoBuildSteps(model);
      expect(steps.flatMap((step) => step.placementIndices).sort((a,b) => a-b)).toEqual(model.placements.map((_, i) => i));
      const purchase = createPurchaseReadyPartsList(inventory.parts, model.metadata.algorithmVersion, model.metadata.partColorVerificationVersion);
      expect(purchase.parts).toHaveLength(0);
      expect(purchase.unresolvedParts.reduce((sum, row) => sum + row.part.quantity, 0)).toBe(model.partCount);
      writeFileSync(resolve(output!, `${name}-inventory.json`), JSON.stringify(inventory, null, 2) + "\n");
      writeFileSync(resolve(output!, `${name}-instructions.json`), JSON.stringify(steps, null, 2) + "\n");
    }
  });
});
