import { heightInPlates, type LegoModel } from "./schemas/legoModels";
import { BufferAttribute, BufferGeometry } from "three";
import reviewedGeometry from "virtual:reviewed-lego-geometry";
import catalogue from "../../backend/app/conversion/generated_part_catalogue.json";

const PLATE_HEIGHT_UNITS = 0.4;
const STUD_HEIGHT_UNITS = 0.18;

// Placements use x right, y back, z up. Three.js uses x right, y up, z towards the viewer.
// Canonical y must therefore become negative render z: copying it unchanged mirrors the model.
export interface RenderedBrick {
  size: [number, number, number];
  center: [number, number, number];
}

export interface RenderedPartGeometry {
  vertices: Float32Array;
  indices: Uint32Array;
}

export interface RenderedStud {
  center: [number, number, number];
}

// At most four geometries per transform contract and identity, retained for module lifetime.
const geometryCache = new Map<string, BufferGeometry>();

export function isSpecialisedPlacement(placement: LegoModel["placements"][number]): boolean {
  const catalogued = catalogue.find((part) => part.partId === placement.partId);
  return (catalogued !== undefined && catalogued.shape !== "rectangular")
    || (placement.shape !== undefined && placement.shape !== "rectangular")
    || placement.brickType.startsWith("slope_") || placement.brickType.startsWith("curved_")
    || placement.geometryAsset !== undefined;
}

function reviewedAsset(placement: LegoModel["placements"][number], representation?: LegoModel["metadata"]["placementRepresentation"]) {
  const entry = placement.partId === undefined ? undefined : reviewedGeometry[placement.partId];
  if (!entry || (placement.geometryAsset !== undefined && placement.geometryAsset !== entry.assetId)) return null;
  if (entry.mode === "canonical-only" && representation !== "canonical-upright-v1") return null;
  if (placement.dimensions.lengthStuds !== entry.dimensions[0] || placement.dimensions.widthStuds !== entry.dimensions[1]
    || heightInPlates(placement.dimensions) !== entry.dimensions[2]) return null;
  if (!validGeometryAsset(entry.asset, placement.partId!)) return null;
  return entry;
}

export function validGeometryAsset(asset: unknown, partId: string): boolean {
  if (typeof asset !== "object" || asset === null || !("partId" in asset) || asset.partId !== partId
    || !("positions" in asset) || !Array.isArray(asset.positions)
    || !("indices" in asset) || !Array.isArray(asset.indices)) return false;
  const positions: unknown[] = asset.positions;
  const indices: unknown[] = asset.indices;
  return positions.length > 0 && positions.length % 3 === 0 && positions.every((value) => typeof value === "number" && Number.isFinite(value))
    && indices.length > 0 && indices.length % 3 === 0
    && indices.every((index) => typeof index === "number" && Number.isInteger(index) && index >= 0 && index < positions.length / 3);
}

export function sharedPartRenderGeometry(placement: LegoModel["placements"][number], representation?: LegoModel["metadata"]["placementRepresentation"]): BufferGeometry | null {
  const entry = reviewedAsset(placement, representation);
  if (!entry) return null;
  const canonical = entry.mode !== "legacy" || representation === "canonical-upright-v1";
  const key = `${placement.partId}:${canonical ? "canonical" : "legacy"}:${placement.orientationDegrees}`;
  const cached = geometryCache.get(key);
  if (cached) return cached;
  const positions: number[] = [];
  const localPlacement = { ...placement, position: { x: 0, y: 0, z: 0 } };
  for (let i = 0; i < entry.asset.positions.length; i += 3) {
    const [x, y] = transformedHorizontalPosition(localPlacement, entry.asset.positions[i]! + entry.offset[0], entry.asset.positions[i + 1]! + entry.offset[1], canonical);
    positions.push(x, (entry.asset.positions[i + 2]! + entry.offset[2]) * PLATE_HEIGHT_UNITS, -y);
  }
  const geometry = new BufferGeometry();
  geometry.setAttribute("position", new BufferAttribute(new Float32Array(positions), 3));
  geometry.setIndex(new BufferAttribute(new Uint32Array(entry.asset.indices), 1));
  geometry.computeVertexNormals();
  geometryCache.set(key, geometry);
  return geometry;
}

export function placementRenderOffset(placement: LegoModel["placements"][number], model: LegoModel): [number, number, number] {
  const z = model.dimensions.heightPlates === undefined ? placement.position.z * 3 : placement.position.z;
  return [placement.position.x - model.dimensions.widthStuds / 2,
    (z - heightInPlates(model.dimensions) / 2) * PLATE_HEIGHT_UNITS,
    model.dimensions.depthStuds / 2 - placement.position.y];
}

export function placementRenderGeometry(
  placement: LegoModel["placements"][number],
  model: LegoModel,
): RenderedBrick {
  const length = placement.orientationDegrees === 0 || placement.orientationDegrees === 180
    ? placement.dimensions.lengthStuds
    : placement.dimensions.widthStuds;
  const depth = placement.orientationDegrees === 0 || placement.orientationDegrees === 180
    ? placement.dimensions.widthStuds
    : placement.dimensions.lengthStuds;
  const height = heightInPlates(placement.dimensions) * PLATE_HEIGHT_UNITS;
  const positionZ = model.dimensions.heightPlates === undefined
    ? placement.position.z * 3
    : placement.position.z;
  return {
    size: [length, height, depth],
    center: [
      placement.position.x + length / 2 - model.dimensions.widthStuds / 2,
      positionZ * PLATE_HEIGHT_UNITS + height / 2 - heightInPlates(model.dimensions) * PLATE_HEIGHT_UNITS / 2,
      model.dimensions.depthStuds / 2 - placement.position.y - depth / 2,
    ],
  };
}

export function generatedPartRenderGeometry(
  placement: LegoModel["placements"][number],
  model: LegoModel,
): RenderedPartGeometry | null {
  const geometry = sharedPartRenderGeometry(placement, model.metadata.placementRepresentation);
  if (!geometry) return null;
  const offset = placementRenderOffset(placement, model);
  const positions = geometry.getAttribute("position").array;
  const vertices = Array.from(positions, (value, index) => value + offset[index % 3]!);
  return {
    vertices: new Float32Array(vertices),
    indices: new Uint32Array(geometry.index!.array),
  };
}

/**
 * Returns top-stud centers for the simple rectangular fallback. Detailed part assets already
 * include their own LEGO geometry, while slopes keep their existing fallback shape unchanged.
 */
export function rectangularStudRenderPositions(
  placement: LegoModel["placements"][number],
  model: LegoModel,
): RenderedStud[] {
  if (placement.shape === "slope_33_3x1" || placement.brickType.startsWith("slope_")) return [];

  const brick = placementRenderGeometry(placement, model);
  const [length, height, depth] = brick.size;
  const left = brick.center[0] - length / 2;
  const front = brick.center[2] - depth / 2;
  const top = brick.center[1] + height / 2;
  const studs: RenderedStud[] = [];

  for (let x = 0; x < length; x += 1) {
    for (let z = 0; z < depth; z += 1) {
      studs.push({ center: [left + x + 0.5, top + STUD_HEIGHT_UNITS / 2, front + z + 0.5] });
    }
  }

  return studs;
}

export { STUD_HEIGHT_UNITS };

function transformedHorizontalPosition(
  placement: LegoModel["placements"][number],
  length: number,
  width: number,
  canonical: boolean,
): [number, number] {
  if (canonical) {
    switch (placement.orientationDegrees) {
      case 0: return [placement.position.x + length, placement.position.y + width];
      case 90: return [placement.position.x + width, placement.position.y + placement.dimensions.lengthStuds - length];
      case 180: return [placement.position.x + placement.dimensions.lengthStuds - length, placement.position.y + placement.dimensions.widthStuds - width];
      case 270: return [placement.position.x + placement.dimensions.widthStuds - width, placement.position.y + length];
    }
  }
  switch (placement.orientationDegrees) {
    case 0:
      return [placement.position.x + length, placement.position.y + width];
    case 90:
      return [placement.position.x + width, placement.position.y + length];
    case 180:
      return [
        placement.position.x + placement.dimensions.lengthStuds - length,
        placement.position.y + width,
      ];
    case 270:
      return [
        placement.position.x + width,
        placement.position.y + placement.dimensions.lengthStuds - length,
      ];
  }
}
