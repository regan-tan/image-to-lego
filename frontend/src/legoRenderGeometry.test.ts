import { describe, expect, it } from "vitest";
import { BufferAttribute, BufferGeometry } from "three";

import {
  generatedPartRenderGeometry,
  placementRenderGeometry,
  rectangularStudRenderPositions,
} from "./legoRenderGeometry";
import { legoModelSchema, type LegoModel } from "./schemas/legoModels";
import { aggregateLegoPlacements, createLegoPartsList, createPurchaseReadyPartsList } from "./legoPartsList";

const model = {
  partCount: 1,
  dimensions: { widthStuds: 8, depthStuds: 6, heightBricks: 3, widthMm: 64, depthMm: 48, heightMm: 28.8 },
  metadata: { algorithmVersion: "v1", sourceSha256: "a", targetParts: 1, occupiedCellCount: 1, gridSize: { widthStuds: 8, depthStuds: 6, heightBricks: 3 }, candidateCount: 1, occupancyMode: "surface" },
  placements: [],
} satisfies LegoModel;

describe("placementRenderGeometry", () => {
  it.each([
    ["11477", "curved_slope_2x1", 2, "11477"],
    ["3040b", "slope_45_2x1", 3, "3040"],
  ] as const)("preserves %s artifact, inventory and viewer fallback contracts", (partId, shape, heightPlates, bricklinkId) => {
    const placement = {
      brickType: partId === "11477" ? "curved_1x2" : "slope_1x2",
      partId, shape, geometryAsset: partId,
      dimensions: { lengthStuds: 2, widthStuds: 1, heightPlates },
      position: { x: 0, y: 0, z: 0 }, orientationDegrees: 0 as const,
      color: "light_bluish_gray", colorId: "ldraw:71",
      externalIds: { bricklink: { partId: bricklinkId, colorId: 86 } },
      partColorVerified: true,
    };
    const artifact = {
      ...model, partCount: 1, placements: [placement],
      metadata: { ...model.metadata, algorithmVersion: "geometry-first-v8.4" },
    };
    const parsed = legoModelSchema.parse(JSON.parse(JSON.stringify(artifact)));
    expect(parsed).toEqual(artifact);
    expect(createLegoPartsList(parsed)).toMatchObject({
      valid: true, totalPartCount: 1,
      parts: [expect.objectContaining({ partId, quantity: 1, externalIds: placement.externalIds })],
    });
    const sourcing = createPurchaseReadyPartsList(
      aggregateLegoPlacements(parsed.placements), parsed.metadata.algorithmVersion, "catalogue-v1",
    );
    expect(sourcing.parts).toEqual([]);
    expect(sourcing.unresolvedParts[0]?.reason).toBe("unsupported_algorithm_version");
    // These assets were never registered in the browser. Consolidation must not
    // silently replace the historical fallback or grant production sourcing.
    expect(generatedPartRenderGeometry(parsed.placements[0], parsed)).toBeNull();
    expect(placementRenderGeometry(parsed.placements[0], parsed).size).toEqual([
      2, expect.closeTo(heightPlates * 0.4), 1,
    ]);
    // The historical curved_1x2 fallback adds two generic studs. Correcting that
    // visual mismatch belongs with authored browser registration, not identity.
    expect(rectangularStudRenderPositions(parsed.placements[0], parsed)).toHaveLength(
      partId === "11477" ? 2 : 0,
    );
  });

  it("renders existing conventional assets for canonical V8 placements", () => {
    const placement = {
      brickType: "plate_1x1", partId: "3024", geometryAsset: "3024",
      dimensions: { lengthStuds: 1, widthStuds: 1, heightPlates: 1 },
      position: { x: 1, y: 2, z: 3 }, orientationDegrees: 90 as const, color: "black",
    };
    const canonical = {
      ...model, metadata: { ...model.metadata, placementRepresentation: "canonical-upright-v1" as const },
    };
    expect(generatedPartRenderGeometry(placement, canonical)).not.toBeNull();
    expect(generatedPartRenderGeometry(placement, model)).toBeNull();
  });

  it("accepts legacy brick-height artifacts", () => {
    expect(legoModelSchema.parse(model)).toEqual(model);
  });

  it("maps 0-degree footprint and centers a brick without changing its source", () => {
    const placement: LegoModel["placements"][number] = { brickType: "brick_2x4", dimensions: { lengthStuds: 4, widthStuds: 2, heightBricks: 1 }, position: { x: 2, y: 1, z: 1 }, orientationDegrees: 0, color: "gray" };
    const rendered = placementRenderGeometry(placement, model);
    expect(rendered.size).toEqual([4, expect.closeTo(1.2), 2]);
    expect(rendered.center).toEqual([0, expect.closeTo(0), -1]);
    expect(placement.position).toEqual({ x: 2, y: 1, z: 1 });
  });

  it("swaps the footprint for 90 degrees and preserves brick-height scaling", () => {
    const placement: LegoModel["placements"][number] = { brickType: "brick_2x4", dimensions: { lengthStuds: 4, widthStuds: 2, heightBricks: 2 }, position: { x: 1, y: 2, z: 0 }, orientationDegrees: 90, color: "gray" };
    const rendered = placementRenderGeometry(placement, model);
    expect(rendered.size).toEqual([2, expect.closeTo(2.4), 4]);
    expect(rendered.center[0]).toBe(-2);
    expect(rendered.center[1]).toBeCloseTo(-0.6);
    expect(rendered.center[2]).toBe(1);
  });

  it("renders a one-plate part at one plate layer", () => {
    const plate: LegoModel["placements"][number] = { brickType: "plate_2x4", dimensions: { lengthStuds: 4, widthStuds: 2, heightPlates: 1 }, position: { x: 2, y: 1, z: 1 }, orientationDegrees: 0, color: "blue" };
    const plateModel = { ...model, dimensions: { ...model.dimensions, heightPlates: 4, heightBricks: undefined } };

    const rendered = placementRenderGeometry(plate, plateModel);
    expect(rendered.size).toEqual([4, 0.4, 2]);
    expect(rendered.center).toEqual([0, expect.closeTo(-0.2), -1]);
  });

  it("renders 3001 through the generated geometry path", () => {
    const placement: LegoModel["placements"][number] = {
      brickType: "brick_2x4",
      partId: "3001",
      geometryAsset: "3001",
      dimensions: { lengthStuds: 4, widthStuds: 2, heightPlates: 3 },
      position: { x: 2, y: 1, z: 0 },
      orientationDegrees: 0,
      color: "blue",
    };

    const rendered = generatedPartRenderGeometry(placement, model);

    expect(rendered).not.toBeNull();
    expect(rendered?.vertices.length).toBeGreaterThan(0);
    expect(rendered?.indices.length).toBeGreaterThan(0);
    const geometry = new BufferGeometry();
    geometry.setAttribute("position", new BufferAttribute(rendered!.vertices, 3));
    geometry.setIndex(new BufferAttribute(rendered!.indices, 1));
    expect(geometry.getAttribute("position").count).toBe(rendered!.vertices.length / 3);
    geometry.dispose();
  });

  it.each([
    [0, [-1, -1]],
    [90, [-1, -1]],
    [180, [2, -1]],
    [270, [-1, 2]],
  ] as const)("transforms the 4286 local origin at %i degrees", (orientationDegrees, expectedOrigin) => {
    const placement: LegoModel["placements"][number] = {
      brickType: "slope_1x3",
      partId: "4286",
      partName: "Slope 33 3 x 1",
      shape: "slope_33_3x1",
      geometryAsset: "4286",
      dimensions: { lengthStuds: 3, widthStuds: 1, heightPlates: 3 },
      position: { x: 3, y: 2, z: 0 },
      orientationDegrees,
      color: "red",
    };

    const rendered = generatedPartRenderGeometry(placement, model);

    expect(rendered).not.toBeNull();
    const hasExpectedOrigin = rendered?.vertices.some((value, index, vertices) => (
      index % 3 === 0
      && Math.abs(value - expectedOrigin[0]) < 0.00001
      && Math.abs(vertices[index + 1] + 1.8) < 0.00001
      && Math.abs(vertices[index + 2] - expectedOrigin[1]) < 0.00001
    ));
    expect(hasExpectedOrigin).toBe(true);
  });

  it("keeps the rectangular fallback for a legacy placement without an asset", () => {
    const placement: LegoModel["placements"][number] = {
      brickType: "brick_2x3",
      partId: "3002",
      dimensions: { lengthStuds: 3, widthStuds: 2, heightPlates: 3 },
      position: { x: 0, y: 0, z: 0 },
      orientationDegrees: 0,
      color: "red",
    };

    expect(generatedPartRenderGeometry(placement, model)).toBeNull();
    expect(placementRenderGeometry(placement, model).size).toEqual([3, expect.closeTo(1.2), 2]);
    expect(rectangularStudRenderPositions(placement, model)).toHaveLength(6);
  });

  it("adds a top stud for every rectangular fallback footprint cell and none for slopes", () => {
    const rectangular: LegoModel["placements"][number] = {
      brickType: "plate_2x3",
      dimensions: { lengthStuds: 3, widthStuds: 2, heightPlates: 1 },
      position: { x: 0, y: 0, z: 0 },
      orientationDegrees: 90,
      color: "blue",
    };
    const slope: LegoModel["placements"][number] = {
      brickType: "slope_1x3",
      shape: "slope_33_3x1",
      dimensions: { lengthStuds: 3, widthStuds: 1, heightPlates: 3 },
      position: { x: 0, y: 0, z: 0 },
      orientationDegrees: 0,
      color: "red",
    };

    expect(rectangularStudRenderPositions(rectangular, model)).toHaveLength(6);
    expect(rectangularStudRenderPositions(slope, model)).toEqual([]);
  });
});
