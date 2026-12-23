import { readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { Children, isValidElement, type ComponentProps, type ReactElement, type ReactNode } from "react";
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { DoubleSide, type BufferGeometry } from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import LegoModelViewer from "./components/LegoModelViewer";
import ModelViewer from "./components/ModelViewer";
import { LegoPartMesh } from "./components/LegoPartMesh";
import { deriveLegoBuildSteps } from "./legoBuildInstructions";
import { createLegoPartsList, createPurchaseReadyPartsList } from "./legoPartsList";
import { generatedPartRenderGeometry, sharedPartRenderGeometry } from "./legoRenderGeometry";
import { legoModelSchema, type LegoModel } from "./schemas/legoModels";
import a3037 from "../../backend/app/conversion/part_geometry_assets/3037.json";
import a93273 from "../../backend/app/conversion/part_geometry_assets/93273.json";
import a88930 from "../../backend/app/conversion/part_geometry_assets/88930.json";

const { captureCanvas, useGLTF } = vi.hoisted(() => ({
  captureCanvas: vi.fn<(children: ReactNode) => null>(() => null),
  useGLTF: vi.fn(),
}));
vi.mock("@react-three/fiber", () => ({
  Canvas: ({ children }: { children: ReactNode }) => captureCanvas(children),
}));
vi.mock("@react-three/drei", () => ({
  Bounds: () => null, Center: () => null, OrbitControls: () => null, Edges: () => null, useGLTF,
}));

afterEach(() => {
  cleanup();
  captureCanvas.mockClear();
  useGLTF.mockReset();
});

type Placement = LegoModel["placements"][number];
type SceneElement = ReactElement<{ children?: ReactNode }>;

function elements(nodes: ReactNode): SceneElement[] {
  return Children.toArray(nodes).flatMap((node) => isValidElement<SceneElement["props"]>(node)
    ? [node, ...elements(node.props.children)] : []);
}

const turns = [0, 90, 180, 270] as const;
const profiles = [
  { asset: a3037, width: 2, height: 3, landmarks: [[4, 0, 0.5], [4, 1, 3]] },
  { asset: a93273, width: 1, height: 2, landmarks: [[0.2782, 0, 0.941447], [2, 0, 2.00002], [3.7218, 0, 0.941447], [1, 0, 1], [3, 0, 1]] },
  { asset: a88930, width: 2, height: 2, landmarks: [[0, 0, 0.5], [0, 0.9176, 1.610336], [0, 2, 2]] },
];

function expectedVertex(model: LegoModel, placement: Placement, local: number[]) {
  const [x, y, z] = local as [number, number, number];
  const angle = placement.orientationDegrees * Math.PI / 180;
  const length = placement.dimensions.lengthStuds;
  const width = placement.dimensions.widthStuds;
  const { x: anchorX, y: anchorY, z: anchorZ } = placement.position;
  const rotatedX = x * Math.cos(angle) + y * Math.sin(angle);
  const rotatedY = y * Math.cos(angle) - x * Math.sin(angle);
  const shiftX = Math.max(0, -Math.cos(angle) * length, -Math.sin(angle) * width);
  const shiftY = Math.max(0, Math.sin(angle) * length, -Math.cos(angle) * width);
  // At each exact quarter turn only one term contributes to each shift.
  return [
    anchorX + rotatedX + shiftX - model.dimensions.widthStuds / 2,
    (anchorZ + z - model.dimensions.heightPlates! / 2) * (3.2 / 8),
    anchorY + rotatedY + shiftY - model.dimensions.depthStuds / 2,
  ];
}

describe("M12B authored geometry", () => {
  it.each(profiles)("preserves $asset.partId dimensions, profiles and winding at four turns", ({ asset, width, height, landmarks }) => {
    const grid = { widthStuds: 20, depthStuds: 24, heightPlates: 12 };
    const model = legoModelSchema.parse({
      partCount: 4,
      placements: turns.map((turn) => ({
        brickType: asset.partId, partId: asset.partId, geometryAsset: asset.partId,
        dimensions: { lengthStuds: 4, widthStuds: width, heightPlates: height },
        position: { x: 2, y: 3, z: 4 }, orientationDegrees: turn, color: "black",
      })),
      dimensions: { ...grid, widthMm: 160, depthMm: 192, heightMm: 38.4 },
      metadata: { algorithmVersion: "offline-experimental-pose-adapter-v1", sourceSha256: "a".repeat(64), occupiedCellCount: 0, gridSize: grid, candidateCount: 0, occupancyMode: "not-evaluated", placementRepresentation: "canonical-upright-v1" },
    });
    for (const placement of model.placements) {
      const mesh = generatedPartRenderGeometry(placement, model);
      expect(mesh).not.toBeNull();
      if (!mesh) throw new Error("Expected exact authored geometry");
      expect(Array.from(mesh.indices)).toEqual(asset.indices);
      expect(mesh.vertices.length).toBe(asset.positions.length);
      for (const landmark of landmarks) {
        const index = asset.positions.findIndex((x, i) => i % 3 === 0
          && x === landmark[0] && asset.positions[i + 1] === landmark[1] && asset.positions[i + 2] === landmark[2]);
        expect(index).toBeGreaterThanOrEqual(0);
        expectedVertex(model, placement, landmark).forEach((value, axis) => {
          expect(mesh.vertices[index + axis]).toBeCloseTo(value, 5);
        });
      }
      expect(sharedPartRenderGeometry(placement)).toBeNull();
      expect(sharedPartRenderGeometry(
        { ...placement, dimensions: { ...placement.dimensions, widthStuds: width + 1 } },
        "canonical-upright-v1",
      )).toBeNull();
    }
  });
});

const directory = process.env.M12B3_OUTPUT;
const fixtureNames = [
  "incline-B2", "broad-curve-B2", ...profiles.flatMap(({ asset }) => turns.map((turn) => `${asset.partId}-${turn}`)),
];

describe.skipIf(!directory)("saved M12B.3 checkpoint fixtures", () => {
  it.each(fixtureNames)("reconciles viewer, inventory and instructions for %s", (name) => {
    const folder = resolve(directory!, name);
    const model = legoModelSchema.parse(JSON.parse(readFileSync(resolve(folder, "canonical-artifact.json"), "utf8")));
    const provenance = JSON.parse(readFileSync(resolve(folder, "provenance.json"), "utf8"));
    expect(model.placements.map((p) => ({
      partId: p.partId, position: [p.position.x, p.position.y, p.position.z], rotation: p.orientationDegrees, colour: p.color,
    }))).toEqual(provenance.poses);
    expect(model.metadata.sourceSha256).toBe(provenance.sourceSha256);

    render(<LegoModelViewer model={model} />);
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
    const viewerPieces = elements(captureCanvas.mock.lastCall![0])
      .filter((node) => node.type === LegoPartMesh) as ReactElement<ComponentProps<typeof LegoPartMesh>>[];
    expect(viewerPieces.map((node) => node.props.placement)).toEqual(model.placements);

    const { transforms } = JSON.parse(readFileSync(resolve(folder, "export-readback.json"), "utf8")) as {
      transforms: { placementIndex: number; partId: string; angle: number; probes: { index: number; local: number[] }[] }[];
    };
    for (const { placementIndex, partId, angle, probes } of transforms) {
      const props = viewerPieces[placementIndex]!.props;
      const placement = props.placement;
      expect(placement).toMatchObject({ partId, geometryAsset: partId, orientationDegrees: angle, color: "black", colorId: "ldraw:0", colorHex: "#05131D" });
      const piece = LegoPartMesh(props);
      const authored = elements(piece.props.children as ReactNode);
      expect(authored.some((node) => node.type === "boxGeometry")).toBe(false);
      const primitive = authored.find((node) => node.type === "primitive") as ReactElement<{ object: BufferGeometry }>;
      expect(primitive.props.object).toBe(sharedPartRenderGeometry(placement, "canonical-upright-v1"));
      const material = authored.find((node) => typeof node.type === "function");
      if (!material || typeof material.type !== "function") throw new Error("Missing LEGO material");
      const renderMaterial = material.type as (props: SceneElement["props"]) => ReactElement;
      expect(renderMaterial(material.props).props).toMatchObject({
        color: placement.colorHex, side: DoubleSide, opacity: 1, metalness: 0.05,
      });
      const mesh = generatedPartRenderGeometry(placement, model)!;
      for (const probe of probes) {
        expectedVertex(model, placement, probe.local).forEach((value, axis) => {
          expect(mesh.vertices[probe.index * 3 + axis]).toBeCloseTo(value, 5);
        });
      }
    }

    const inventory = createLegoPartsList(model);
    expect(inventory.valid).toBe(true);
    if (!inventory.valid) throw new Error("Conflicting inventory");
    const expectedInventory = new Map<string, number>();
    for (const placement of model.placements) {
      const identity = `${placement.partId}/${placement.colorId}`;
      expectedInventory.set(identity, (expectedInventory.get(identity) ?? 0) + 1);
    }
    expect(new Map(inventory.parts.map((p) => [`${p.partId}/${p.colorId}`, p.quantity]))).toEqual(expectedInventory);
    const steps = deriveLegoBuildSteps(model);
    expect(steps.flatMap((step) => step.placementIndices).sort((a, b) => a - b)).toEqual(model.placements.map((_, i) => i));
    for (const step of steps) {
      expect(step.placements).toEqual(step.placementIndices.map((i) => model.placements[i]));
      expect(step.placements.every((p) => p.position.z === step.layerZ)).toBe(true);
      expect(step.placementGuidance).toEqual(step.placementIndices.map((placementIndex) => ({
        placementIndex, position: model.placements[placementIndex]!.position,
        orientationDegrees: model.placements[placementIndex]!.orientationDegrees,
      })));
    }
    const purchase = createPurchaseReadyPartsList(inventory.parts, model.metadata.algorithmVersion, model.metadata.partColorVerificationVersion);
    expect(purchase.parts).toHaveLength(0);
    expect(purchase.unresolvedParts.reduce((sum, row) => sum + row.part.quantity, 0)).toBe(model.partCount);
    writeFileSync(resolve(folder, "inventory.json"), JSON.stringify(inventory, null, 2) + "\n");
    writeFileSync(resolve(folder, "instructions.json"), JSON.stringify(steps, null, 2) + "\n");
    writeFileSync(resolve(folder, "frontend-readback.json"), JSON.stringify({
      placements: model.partCount, viewerPieces: viewerPieces.length, authoredTransforms: transforms.length,
      inventory: inventory.totalPartCount, instructionPlacements: steps.flatMap((step) => step.placements).length,
      purchaseReady: purchase.parts.length,
    }, null, 2) + "\n");
  });

  it("passes the actual parsed authored GLB to ModelViewer", async () => {
    const data = Uint8Array.from(readFileSync(resolve(directory!, "93273-90/model.glb")));
    const { scene } = await new GLTFLoader().parseAsync(data.buffer, "");
    expect(scene.getObjectByName("placement_000002")).toBeDefined();
    useGLTF.mockReturnValue({ scene });
    const url = "blob:local-checkpoint-fixture";
    render(<ModelViewer url={url} />);
    const generated = elements(captureCanvas.mock.lastCall![0])
      .find((node) => (node.props as { url?: string }).url === url);
    if (!generated || typeof generated.type !== "function") throw new Error("Missing GLB consumer");
    const loadScene = generated.type as (props: SceneElement["props"]) => ReactElement;
    expect(loadScene(generated.props).props).toMatchObject({ object: scene });
    expect(useGLTF).toHaveBeenCalledWith(url);
  });
});
