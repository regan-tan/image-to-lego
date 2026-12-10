declare module "virtual:reviewed-lego-geometry" {
  const registry: Record<string, {
    assetId: string;
    mode: "legacy" | "canonical" | "canonical-only";
    dimensions: [number, number, number];
    offset: [number, number, number];
    asset: { partId: string; positions: number[]; indices: number[] };
  }>;
  export default registry;
}
