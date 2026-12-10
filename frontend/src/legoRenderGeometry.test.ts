import { describe, expect, it, vi } from "vitest";
import { BufferAttribute, BufferGeometry, Vector3 } from "three";

import {
  generatedPartRenderGeometry,
  sharedPartRenderGeometry,
  placementRenderGeometry,
  rectangularStudRenderPositions,
  validGeometryAsset,
} from "./legoRenderGeometry";
import { legoModelSchema, type LegoModel } from "./schemas/legoModels";
import { aggregateLegoPlacements, createLegoPartsList, createPurchaseReadyPartsList } from "./legoPartsList";
import { LegoPartMesh } from "./components/LegoPartMesh";
import asset4032 from "../../backend/app/conversion/part_geometry_assets/4032.json";
import asset93606 from "../../backend/app/conversion/part_geometry_assets/93606.json";
import asset24299 from "../../backend/app/conversion/part_geometry_assets/24299.json";
import asset24307 from "../../backend/app/conversion/part_geometry_assets/24307.json";
import asset3941 from "../../backend/app/conversion/part_geometry_assets/3941.json";

const model = {
  partCount: 1,
  dimensions: { widthStuds: 8, depthStuds: 6, heightBricks: 3, widthMm: 64, depthMm: 48, heightMm: 28.8 },
  metadata: { algorithmVersion: "v1", sourceSha256: "a", targetParts: 1, occupiedCellCount: 1, gridSize: { widthStuds: 8, depthStuds: 6, heightBricks: 3 }, candidateCount: 1, occupancyMode: "surface" },
  placements: [],
} satisfies LegoModel;

describe("placementRenderGeometry", () => {
  it.each([
    ["4032", 2, 2, 1, asset4032, -0.0000262815, -0.0000262815],
    ["93606", 4, 2, 3, asset93606, 0, 0],
    ["24299", 2, 2, 1, asset24299, 0, 0],
    ["24307", 2, 2, 1, asset24307, 0.075, 0],
    ["3941", 2, 2, 3, asset3941, -0.0000252455, -0.0000252455],
  ] as const)("renders all source vertices for canonical %s at each quarter turn", (id, length, width, height, asset, ox, oy) => {
    const canonicalModel: LegoModel = { ...model, dimensions: { ...model.dimensions, heightBricks: undefined, heightPlates: 10 }, metadata: { ...model.metadata, placementRepresentation: "canonical-upright-v1" } };
    const placement: LegoModel["placements"][number] = { brickType: id, partId: id, geometryAsset: id, dimensions: { lengthStuds: length, widthStuds: width, heightPlates: height }, position: { x: 3, y: 2, z: 2 }, orientationDegrees: 0, color: "black" };
    expect(generatedPartRenderGeometry(placement, model)).toBeNull();
    ([0, 90, 180, 270] as const).forEach((orientationDegrees) => {
      const pose = { ...placement, orientationDegrees };
      const geometry = generatedPartRenderGeometry(pose, canonicalModel)!;
      const shared = sharedPartRenderGeometry(pose, "canonical-upright-v1")!;
      expect(sharedPartRenderGeometry({ ...pose, position: { x: 5, y: 4, z: 3 } }, "canonical-upright-v1")).toBe(shared);
      expect(Array.from(geometry.indices)).toEqual(asset.indices);
      for (let i = 0; i < asset.positions.length; i += 3) {
        const x = asset.positions[i]! + ox, y = asset.positions[i + 1]! + oy;
        const [rx, ry] = orientationDegrees === 0 ? [x, y] : orientationDegrees === 90 ? [y, length - x] : orientationDegrees === 180 ? [length - x, width - y] : [width - y, x];
        expect(geometry.vertices[i]).toBeCloseTo(rx - 1, 5);
        expect(geometry.vertices[i + 1]).toBeCloseTo((asset.positions[i + 2]! - 3) * 0.4, 5);
        expect(geometry.vertices[i + 2]).toBeCloseTo(ry - 1, 5);
      }
    });
  });
  it.each([
    ["3001", 4, 2, 3, 3.3, 1], ["4286", 3, 1, 3, 2.5, 0.8],
    ["54200", 1, 1, 2, 0.8, 0.8], ["3039", 2, 2, 3, 1.5, 0.8],
    ["3298", 3, 2, 3, 2, 1.3], ["50950", 3, 1, 3, 3, 0],
  ] as const)("uses canonical quarter turns for %s", (partId, lengthStuds, widthStuds, heightPlates, x, y) => {
    const placement: LegoModel["placements"][number] = {
      brickType: partId, partId, geometryAsset: partId,
      dimensions: { lengthStuds, widthStuds, heightPlates },
      position: { x: 3, y: 2, z: 1 }, orientationDegrees: 0, color: "black",
    };
    const expected = [[x, y], [y, lengthStuds - x], [lengthStuds - x, widthStuds - y], [widthStuds - y, x]];
    ([0, 90, 180, 270] as const).forEach((orientationDegrees, i) => {
      const geometry = sharedPartRenderGeometry({ ...placement, orientationDegrees }, "canonical-upright-v1");
      expect(geometry).not.toBeNull();
      expect(geometry!.getAttribute("position").getX(0)).toBeCloseTo(expected[i]![0]!);
      expect(geometry!.getAttribute("position").getZ(0)).toBeCloseTo(expected[i]![1]!);
    });
  });

  it("keeps historical and canonical geometry in separate cache entries", () => {
    const placement: LegoModel["placements"][number] = {
      brickType: "4286", partId: "4286", dimensions: { lengthStuds: 3, widthStuds: 1, heightPlates: 3 },
      position: { x: 0, y: 0, z: 0 }, orientationDegrees: 90, color: "red",
    };
    const legacy = sharedPartRenderGeometry(placement)!;
    const canonical = sharedPartRenderGeometry(placement, "canonical-upright-v1")!;
    expect(canonical).not.toBe(legacy);
    expect(canonical.getAttribute("position").getZ(0)).not.toBeCloseTo(legacy.getAttribute("position").getZ(0));
    expect(sharedPartRenderGeometry(placement, "canonical-upright-v1")).toBe(canonical);
  });
  it.each([["3040b", 3, 1, 0.5], ["11477", 2, 2, 1]] as const)(
    "renders %s only for explicitly canonical placements at all quarter turns", (partId, heightPlates, x, y) => {
      const canonicalModel = { ...model, metadata: { ...model.metadata, placementRepresentation: "canonical-upright-v1" as const } };
      const placement: LegoModel["placements"][number] = {
        brickType: partId, partId, geometryAsset: partId,
        dimensions: { lengthStuds: 2, widthStuds: 1, heightPlates },
        position: { x: 3, y: 2, z: 1 }, orientationDegrees: 0, color: "black",
      };
      const expected = [[x, y], [y, 2 - x], [2 - x, 1 - y], [1 - y, x]];
      ([0, 90, 180, 270] as const).forEach((orientationDegrees, i) => {
        const rotated = { ...placement, orientationDegrees };
        expect(generatedPartRenderGeometry(rotated, model)).toBeNull();
        const geometry = generatedPartRenderGeometry(rotated, canonicalModel)!;
        expect(geometry.vertices[0]).toBeCloseTo(expected[i]![0]! - 1);
        expect(geometry.vertices[2]).toBeCloseTo(expected[i]![1]! - 1);
        const xs = Array.from(geometry.vertices).filter((_, index) => index % 3 === 0);
        const zs = Array.from(geometry.vertices).filter((_, index) => index % 3 === 2);
        expect(Math.min(...xs)).toBeCloseTo(-1);
        expect(Math.max(...xs)).toBeCloseTo(-1 + (i % 2 ? 1 : 2));
        expect(Math.min(...zs)).toBeCloseTo(-1);
        expect(Math.max(...zs)).toBeCloseTo(-1 + (i % 2 ? 2 : 1));
      });
    },
  );
  it("rejects malformed and mismatched authored assets safely", () => {
    const valid = { partId: "54200", positions: [0, 0, 0, 1, 0, 0, 0, 1, 0], indices: [0, 1, 2] };
    expect(validGeometryAsset(valid, "54200")).toBe(true);
    expect(validGeometryAsset(valid, "3039")).toBe(false);
    expect(validGeometryAsset({ ...valid, positions: null }, "54200")).toBe(false);
    expect(validGeometryAsset({ ...valid, positions: [NaN, 0, 0] }, "54200")).toBe(false);
    expect(validGeometryAsset({ ...valid, indices: [0, 1, 3] }, "54200")).toBe(false);
  });
  it.each([
    [0, [-1, 0, 0]], [90, [0, 0, 1]], [180, [1, 0, 0]], [270, [0, 0, -1]],
  ] as const)("preserves the expected reflected triangle winding at %i degrees", (orientationDegrees, expected) => {
    // The first 54200 source triangle has a +X cross product in canonical space.
    // (x,y,z) -> (x,z,y) has determinant -1; quarter turns preserve handedness.
    const placement: LegoModel["placements"][number] = {
      brickType: "54200", partId: "54200", geometryAsset: "54200",
      dimensions: { lengthStuds: 1, widthStuds: 1, heightPlates: 2 },
      position: { x: 4, y: 3, z: 2 }, orientationDegrees, color: "red",
    };
    const geometry = sharedPartRenderGeometry(placement)!;
    const position = geometry.getAttribute("position");
    const indices = geometry.getIndex()!;
    const point = (i: number) => new Vector3().fromBufferAttribute(position, indices.getX(i));
    const a = point(0);
    const normal = point(1).sub(a).cross(point(2).sub(a)).normalize();
    expected.forEach((value, index) => expect(normal.getComponent(index)).toBeCloseTo(value));
    const vertexNormal = new Vector3().fromBufferAttribute(geometry.getAttribute("normal"), indices.getX(0));
    expect(vertexNormal.dot(normal)).toBeCloseTo(1);
  });
  it.each([
    ["54200", 1, 1, 2, [0.8, 0.8, 0], 1.95],
    ["3039", 2, 2, 3, [1.5, 0.8, 3.5], 3.5],
    ["3298", 3, 2, 3, [2, 1.3, 2], 3.5],
  ] as const)("places %s at all quarter turns with bounded geometry", (partId, length, width, height, first, top) => {
    const plateModel = { ...model, dimensions: { ...model.dimensions, heightBricks: undefined, heightPlates: 10 } };
    const expectedFirst = [
      [first[0], first[1]], [first[1], length - first[0]],
      [length - first[0], width - first[1]], [width - first[1], first[0]],
    ];
    ([0, 90, 180, 270] as const).forEach((orientationDegrees, index) => {
      const placement: LegoModel["placements"][number] = {
        brickType: partId, partId, geometryAsset: partId,
        dimensions: { lengthStuds: length, widthStuds: width, heightPlates: height },
        position: { x: 3, y: 2, z: 2 }, orientationDegrees, color: "red",
      };
      const geometry = generatedPartRenderGeometry(placement, plateModel)!;
      expect(geometry.vertices[0]).toBeCloseTo(expectedFirst[index]![0]! - 1);
      expect(geometry.vertices[1]).toBeCloseTo((first[2] + 2 - 5) * 0.4);
      expect(geometry.vertices[2]).toBeCloseTo(expectedFirst[index]![1]! - 1);
      const xs = Array.from(geometry.vertices).filter((_, i) => i % 3 === 0);
      const ys = Array.from(geometry.vertices).filter((_, i) => i % 3 === 1);
      const zs = Array.from(geometry.vertices).filter((_, i) => i % 3 === 2);
      expect(Math.min(...xs)).toBeCloseTo(-1);
      expect(Math.max(...xs)).toBeCloseTo(-1 + (index % 2 ? width : length));
      expect(Math.min(...zs)).toBeCloseTo(-1);
      expect(Math.max(...zs)).toBeCloseTo(-1 + (index % 2 ? length : width));
      expect(Math.min(...ys)).toBeCloseTo(-1.2);
      expect(Math.max(...ys)).toBeCloseTo((top - 3) * 0.4);
    });
  });

  it("shares immutable geometry across position and colour, but separates orientations", () => {
    const placement: LegoModel["placements"][number] = {
      brickType: "54200", partId: "54200", geometryAsset: "54200",
      dimensions: { lengthStuds: 1, widthStuds: 1, heightPlates: 2 },
      position: { x: 0, y: 0, z: 0 }, orientationDegrees: 0, color: "red",
    };
    const geometry = sharedPartRenderGeometry(placement)!;
    expect(sharedPartRenderGeometry({ ...placement, color: "blue", position: { x: 7, y: 3, z: 2 } })).toBe(geometry);
    expect(sharedPartRenderGeometry({ ...placement, orientationDegrees: 90 })).not.toBe(geometry);
    expect(sharedPartRenderGeometry({ ...placement, dimensions: { ...placement.dimensions, lengthStuds: 5 } })).toBeNull();
    expect(geometry.getAttribute("normal")).toBeDefined();
  });
  it("keeps shared geometry intact when consumer elements are created again", () => {
    const placement: LegoModel["placements"][number] = {
      brickType: "54200", partId: "54200", geometryAsset: "54200",
      dimensions: { lengthStuds: 1, widthStuds: 1, heightPlates: 2 },
      position: { x: 0, y: 0, z: 0 }, orientationDegrees: 0, color: "red",
    };
    const geometry = sharedPartRenderGeometry(placement)!;
    const vertices = Array.from(geometry.getAttribute("position").array);
    const dispose = vi.spyOn(geometry, "dispose");
    const first = LegoPartMesh({ model, placement });
    const second = LegoPartMesh({ model, placement: { ...placement, color: "blue", position: { x: 1, y: 2, z: 3 } } });
    for (const mesh of [first, second, LegoPartMesh({ model, placement })]) {
      const primitive = mesh.props.children[0];
      expect(primitive.props.object).toBe(geometry);
      expect(primitive.props.dispose).toBeNull();
      expect(mesh.props.children[1].props.color).toBeDefined();
    }
    expect(Array.from(geometry.getAttribute("position").array)).toEqual(vertices);
    expect(dispose).not.toHaveBeenCalled();
    dispose.mockRestore();
  });
  it.each([
    [0, [-0.2, -1.8, -0.2]],
    [90, [-0.2, -1.8, -0.8]],
    [180, [-0.8, -1.8, -0.8]],
    [270, [-0.8, -1.8, -0.2]],
  ] as const)("maps an asymmetric cheese slope vertex at %i degrees", (orientationDegrees, expected) => {
    const placement: LegoModel["placements"][number] = {
      brickType: "54200", partId: "54200", geometryAsset: "54200",
      dimensions: { lengthStuds: 1, widthStuds: 1, heightPlates: 2 },
      position: { x: 3, y: 2, z: 0 }, orientationDegrees, color: "red",
    };
    const geometry = generatedPartRenderGeometry(placement, model);
    expect(geometry).not.toBeNull();
    expected.forEach((coordinate, index) => expect(geometry!.vertices[index]).toBeCloseTo(coordinate));
  });

  it.each([["3039", 2, 2], ["3298", 3, 2]] as const)(
    "renders reviewed slope %s using its own authored asset", (partId, lengthStuds, widthStuds) => {
      const placement: LegoModel["placements"][number] = {
        brickType: partId, partId, geometryAsset: partId,
        dimensions: { lengthStuds, widthStuds, heightPlates: 3 },
        position: { x: 0, y: 0, z: 0 }, orientationDegrees: 0, color: "red",
      };
      expect(generatedPartRenderGeometry(placement, model)?.vertices.length).toBeGreaterThan(0);
      expect(generatedPartRenderGeometry({ ...placement, geometryAsset: "54200" }, model)).toBeNull();
    },
  );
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
