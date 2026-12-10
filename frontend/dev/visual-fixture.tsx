import { createRoot } from "react-dom/client";
import catalogue from "../../backend/app/conversion/generated_part_catalogue.json";
import LegoModelViewer from "../src/components/LegoModelViewer";
import type { LegoModel } from "../src/schemas/legoModels";
import "../src/styles.css";

const ids = ["3001", "4286", "54200", "3039", "3298", "50950", "3040b", "11477"];
const placements: LegoModel["placements"] = [];
ids.forEach((id, row) => {
  const part = catalogue.find((entry) => entry.partId === id);
  if (!part) throw new Error(`Fixture part ${id} is missing from the catalogue`);
  ([0, 90, 180, 270] as const).forEach((orientationDegrees, column) => {
    placements.push({
      brickType: id, partId: id, partName: part.name, shape: part.shape,
      geometryAsset: part.geometryAsset ?? undefined,
      dimensions: { lengthStuds: part.lengthStuds, widthStuds: part.widthStuds, heightPlates: part.heightPlates },
      position: { x: 2 + column * 6, y: 2 + row * 5, z: 1 }, orientationDegrees, color: "red",
    });
  });
});
placements.push({
  brickType: "slope_unknown", partId: "unknown", shape: "visual_only",
  dimensions: { lengthStuds: 2, widthStuds: 1, heightPlates: 3 },
  position: { x: 2, y: 42, z: 1 }, orientationDegrees: 0, color: "red",
});
const grid = { widthStuds: 28, depthStuds: 48, heightPlates: 6 };
const model: LegoModel = {
  partCount: placements.length,
  dimensions: { ...grid, widthMm: 224, depthMm: 384, heightMm: 19.2 },
  metadata: { algorithmVersion: "visual-fixture-only", sourceSha256: "fixture", occupiedCellCount: 1, gridSize: grid, candidateCount: placements.length, occupancyMode: "visual-only" },
  placements,
};

const newIds = ["4032", "93606", "24299", "24307", "3941"];
const canonicalPlacements: LegoModel["placements"] = [];
newIds.forEach((id, row) => {
  const part = catalogue.find((entry) => entry.partId === id);
  if (!part) throw new Error(`Fixture part ${id} is missing from the catalogue`);
  ([0, 90, 180, 270] as const).forEach((orientationDegrees, column) => {
    canonicalPlacements.push({
      brickType: id, partId: id, partName: part.name, shape: part.shape,
      geometryAsset: part.geometryAsset ?? undefined,
      dimensions: { lengthStuds: part.lengthStuds, widthStuds: part.widthStuds, heightPlates: part.heightPlates },
      position: { x: 2 + column * 6, y: 2 + row * 5, z: 1 }, orientationDegrees,
      color: id === "4032" ? "yellow" : id === "3941" ? "red" : "black",
    });
  });
});
const canonicalGrid = { widthStuds: 28, depthStuds: 27, heightPlates: 6 };
const canonicalModel: LegoModel = {
  partCount: canonicalPlacements.length,
  dimensions: { ...canonicalGrid, widthMm: 224, depthMm: 216, heightMm: 19.2 },
  metadata: { algorithmVersion: "visual-fixture-only", sourceSha256: "fixture", occupiedCellCount: 0, gridSize: canonicalGrid, candidateCount: 0, occupancyMode: "visual-only", placementRepresentation: "canonical-upright-v1" },
  placements: canonicalPlacements,
};

createRoot(document.getElementById("root")!).render(
  <main style={{ fontFamily: "sans-serif", margin: "1rem" }}>
    <h1>Visual-only LEGO fixture</h1>
    <p>Rows: {ids.join(", ")}, then an unknown slope. Columns: 0°, 90°, 180°, 270°. This is not a buildable assembly.</p>
    <div style={{ height: "75vh", position: "relative" }}><LegoModelViewer model={model} /></div>
    <h2>Canonical coordinate demonstration</h2>
    <p>Rows: {newIds.join(", ")}. Columns: 0°, 90°, 180°, 270°. Red 3941 is an illustrative colour, not manufacture-verified. These poses are not an accepted or mechanically validated assembly.</p>
    <div style={{ height: "75vh", position: "relative" }}><LegoModelViewer model={canonicalModel} /></div>
  </main>,
);
