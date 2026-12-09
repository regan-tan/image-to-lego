import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

// Reviewed mesh origins. Legacy transforms preserve existing artifact appearance.
const reviewedOrigins: Record<string, "legacy" | "canonical" | "canonical-only"> = {
  "3001": "legacy", "4286": "legacy",
  "3039": "canonical", "3298": "canonical", "50950": "canonical", "54200": "canonical",
  "3040b": "canonical-only", "11477": "canonical-only",
};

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
        const asset = JSON.parse(assetText) as { partId: string; source: { file: string } };
        if (asset.partId !== part.partId || asset.source.file !== `parts/${part.ldrawId}.dat`) {
          throw new Error(`Geometry identity or LDraw source mismatch for ${part.partId}`);
        }
        imports.push(`import asset${index} from ${JSON.stringify(path.replaceAll("\\", "/"))};`);
        records.push(`${JSON.stringify(part.partId)}: { asset: asset${index}, assetId: ${JSON.stringify(part.geometryAsset)}, mode: ${JSON.stringify(reviewedOrigins[part.partId])}, dimensions: [${part.lengthStuds}, ${part.widthStuds}, ${part.heightPlates}] }`);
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

