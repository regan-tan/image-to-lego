import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

// Reviewed mesh origins. Legacy transforms preserve existing artifact appearance.
const canonicalConventionalParts = [
  "3002", "3003", "3004", "3005", "3010", "3020", "3021", "3022",
  "3023", "3024", "3622", "3623", "3710",
];
const reviewedOrigins: Record<string, "legacy" | "canonical" | "canonical-only"> = {
  ...Object.fromEntries(canonicalConventionalParts.map((partId) => [partId, "canonical-only" as const])),
  "3001": "legacy", "4286": "legacy",
  "3040b": "canonical-only", "11477": "canonical-only",
};
const offsetsRequired = new Set<string>();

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
        const conventional = canonicalConventionalParts.includes(part.partId);
        const assetId = part.geometryAsset ?? (conventional ? part.partId : null);
        const sourceId = part.ldrawId ?? (conventional ? part.partId : null);
        if (!assetId || !sourceId || !/^[a-zA-Z0-9_-]+$/.test(assetId)) {
          throw new Error(`Invalid reviewed geometry metadata for ${part.partId}`);
        }
        const path = resolve(root, "part_geometry_assets", `${assetId}.json`);
        let assetText: string;
        try {
          assetText = read(path, "utf8");
        } catch {
          throw new Error(`Unable to read reviewed geometry asset for ${part.partId}: ${assetId}`);
        }
        const asset = JSON.parse(assetText) as { partId?: string; source?: { file?: string } };
        if (asset.partId !== part.partId || asset.source?.file !== `parts/${sourceId}.dat`) {
          throw new Error(`Geometry identity or LDraw source mismatch for ${part.partId}`);
        }
        const offset = offsetsRequired.has(part.partId) ? offsets[part.partId] : (offsets[part.partId] ?? [0, 0, 0]);
        if (!Array.isArray(offset) || offset.length !== 3 || !offset.every((value) => typeof value === "number" && Number.isFinite(value))) {
          throw new Error(`Invalid reviewed visual offset for ${part.partId}`);
        }
        imports.push(`import asset${index} from ${JSON.stringify(path.replaceAll("\\", "/"))};`);
        records.push(`${JSON.stringify(part.partId)}: { asset: asset${index}, assetId: ${JSON.stringify(assetId)}, mode: ${JSON.stringify(reviewedOrigins[part.partId])}, dimensions: [${part.lengthStuds}, ${part.widthStuds}, ${part.heightPlates}], offset: ${JSON.stringify(offset)} }`);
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

