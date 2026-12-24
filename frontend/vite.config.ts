import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

// Reviewed mesh origins. Legacy transforms preserve existing artifact appearance.
const reviewedOrigins: Record<string, "legacy" | "canonical" | "canonical-only"> = {
  "3001": "legacy", "4286": "legacy",
  "3039": "canonical", "3298": "canonical", "50950": "canonical", "54200": "canonical",
  "3040b": "canonical-only", "11477": "canonical-only",
  "4032": "canonical-only", "93606": "canonical-only", "24299": "canonical-only",
  "24307": "canonical-only", "3941": "canonical-only",
  "3009": "canonical-only", "3008": "canonical-only", "2456": "canonical-only", "3007": "canonical-only",
  "3666": "canonical-only", "3460": "canonical-only", "3795": "canonical-only", "3034": "canonical-only",
  "3037": "canonical-only", "93273": "canonical-only", "88930": "canonical-only",
  "3070b": "canonical-only", "6141": "canonical-only", "3062b": "canonical-only", "30357": "canonical-only",
  "43722": "canonical-only", "43723": "canonical-only",
  "3068b": "canonical-only", "3069b": "canonical-only", "14769": "canonical-only",
  "3063b": "canonical-only", "3747b": "canonical-only", "60474": "canonical-only", "98138": "canonical-only",
};
const offsetsRequired = new Set(["4032", "93606", "24299", "24307", "3941", "14769", "60474"]);

export function reviewedGeometryRegistry(read: typeof readFileSync = readFileSync) {
  const virtualId = "virtual:reviewed-lego-geometry";
  return {
    name: "reviewed-lego-geometry",
    resolveId(id: string) { return id === virtualId ? `\0${virtualId}` : undefined; },
    load(id: string) {
      if (id !== `\0${virtualId}`) return undefined;
      const root = resolve(import.meta.dirname, "../backend/app/conversion");
      const catalogue = JSON.parse(read(resolve(root, "generated_part_catalogue.json"), "utf8")) as Array<{
        partId: string; geometryAsset: string | null; ldrawId: string | null;
        lengthStuds: number; widthStuds: number; heightPlates: number;
      }>;
      const offsets = JSON.parse(read(resolve(root, "reviewed_visual_offsets.json"), "utf8")) as Record<string, unknown>;
      const entries = catalogue.filter((part) => reviewedOrigins[part.partId] !== undefined)
        .sort((a, b) => a.partId.localeCompare(b.partId));
      if (entries.length !== Object.keys(reviewedOrigins).length) throw new Error("Reviewed geometry is missing from the catalogue");
      const imports: string[] = [];
      const records: string[] = [];
      entries.forEach((part, index) => {
        if (!part.geometryAsset || !part.ldrawId || !/^[a-zA-Z0-9_-]+$/.test(part.geometryAsset)) {
          throw new Error(`Invalid reviewed geometry metadata for ${part.partId}`);
        }
        const path = resolve(root, "part_geometry_assets", `${part.geometryAsset}.json`);
        let assetText: string;
        try {
          assetText = read(path, "utf8");
        } catch {
          throw new Error(`Unable to read reviewed geometry asset for ${part.partId}: ${part.geometryAsset}`);
        }
        const asset = JSON.parse(assetText) as { partId?: string; source?: { file?: string } };
        if (asset.partId !== part.partId || asset.source?.file !== `parts/${part.ldrawId}.dat`) {
          throw new Error(`Geometry identity or LDraw source mismatch for ${part.partId}`);
        }
        const offset = offsetsRequired.has(part.partId) ? offsets[part.partId] : (offsets[part.partId] ?? [0, 0, 0]);
        if (!Array.isArray(offset) || offset.length !== 3 || !offset.every((value) => typeof value === "number" && Number.isFinite(value))) {
          throw new Error(`Invalid reviewed visual offset for ${part.partId}`);
        }
        imports.push(`import asset${index} from ${JSON.stringify(path.replaceAll("\\", "/"))};`);
        records.push(`${JSON.stringify(part.partId)}: { asset: asset${index}, assetId: ${JSON.stringify(part.geometryAsset)}, mode: ${JSON.stringify(reviewedOrigins[part.partId])}, dimensions: [${part.lengthStuds}, ${part.widthStuds}, ${part.heightPlates}], offset: ${JSON.stringify(offset)} }`);
      });
      return `${imports.join("\n")}\nexport default {${records.join(",")}};`;
    },
  };
}

export default defineConfig({
  plugins: [react(), reviewedGeometryRegistry()],
  server: {
    port: 5173,
  },
  test: {
    environment: "jsdom",
    setupFiles: "./src/test/setup.ts",
    css: true,
  },
});

