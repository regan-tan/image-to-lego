import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { reviewedGeometryRegistry } from "../vite.config";

describe("reviewed geometry registry faults", () => {
  it.each(["missing", "identity", "source"])("reports the affected asset for %s", (fault) => {
    const read = ((path: Parameters<typeof readFileSync>[0], ...args: unknown[]) => {
      if (String(path).replaceAll("\\", "/").endsWith("/part_geometry_assets/54200.json")) {
        if (fault === "missing") throw new Error("ENOENT");
        const asset = JSON.parse(readFileSync(path, "utf8"));
        if (fault === "identity") asset.partId = "wrong";
        if (fault === "source") asset.source.file = "parts/wrong.dat";
        return JSON.stringify(asset);
      }
      return Reflect.apply(readFileSync, undefined, [path, ...args]);
    }) as typeof readFileSync;
    const registry = reviewedGeometryRegistry(read);
    expect(() => registry.load("\0virtual:reviewed-lego-geometry")).toThrow(
      fault === "missing" ? /read.*54200/i : /(?:identity|source).*54200/i,
    );
  });
});
