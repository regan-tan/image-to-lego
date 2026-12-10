import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { reviewedGeometryRegistry } from "../vite.config";

describe("reviewed geometry registry faults", () => {
  it.each(["missing", "identity", "source", "missing-source"])("reports the affected asset for %s", (fault) => {
    const read = ((path: Parameters<typeof readFileSync>[0], ...args: unknown[]) => {
      if (String(path).replaceAll("\\", "/").endsWith("/part_geometry_assets/54200.json")) {
        if (fault === "missing") throw new Error("ENOENT");
        const asset = JSON.parse(readFileSync(path, "utf8"));
        if (fault === "identity") asset.partId = "wrong";
        if (fault === "source") asset.source.file = "parts/wrong.dat";
        if (fault === "missing-source") delete asset.source;
        return JSON.stringify(asset);
      }
      return Reflect.apply(readFileSync, undefined, [path, ...args]);
    }) as typeof readFileSync;
    const registry = reviewedGeometryRegistry(read);
    expect(() => registry.load("\0virtual:reviewed-lego-geometry")).toThrow(
      fault === "missing" ? /read.*54200/i : /(?:identity|source).*54200/i,
    );
  });
  it.each(["missing", "malformed"])("rejects %s canonical offset metadata", (fault) => {
    const read = ((path: Parameters<typeof readFileSync>[0], ...args: unknown[]) => {
      if (String(path).replaceAll("\\", "/").endsWith("/reviewed_visual_offsets.json")) {
        const offsets = JSON.parse(readFileSync(path, "utf8"));
        if (fault === "missing") delete offsets["24307"];
        else offsets["24307"] = [0.075, "bad", 0];
        return JSON.stringify(offsets);
      }
      return Reflect.apply(readFileSync, undefined, [path, ...args]);
    }) as typeof readFileSync;
    expect(() => reviewedGeometryRegistry(read).load("\0virtual:reviewed-lego-geometry"))
      .toThrow(/offset.*24307/i);
  });
});
