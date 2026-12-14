import { useState } from "react";
import { createRoot } from "react-dom/client";
import LegoModelViewer from "../src/components/LegoModelViewer";
import { legoModelSchema, type LegoModel } from "../src/schemas/legoModels";
import "../src/styles.css";

export function CheckpointFixture() {
  const [model, setModel] = useState<LegoModel | null>(null);
  const [error, setError] = useState("");
  return <main style={{ margin: "1rem" }}>
    <h1>Local experimental artifact check</h1>
    <p>Select a saved canonical artifact from the local M12A.1C evidence folder. This page is for manual inspection only.</p>
    <input type="file" accept="application/json,.json" aria-label="Canonical artifact" onChange={async (event) => {
      const file = event.target.files?.[0];
      if (!file) return;
      try {
        setModel(legoModelSchema.parse(JSON.parse(await file.text())));
        setError("");
      } catch (cause) {
        setModel(null);
        setError(cause instanceof Error ? cause.message : "Invalid artifact");
      }
    }} />
    {error && <p role="alert">{error}</p>}
    {model && <><p>Placements: {model.placements.length}. Identities: {[...new Set(model.placements.map((p) => p.partId))].join(", ")}</p><div style={{ height: "75vh", position: "relative" }}><LegoModelViewer model={model} /></div></>}
  </main>;
}
createRoot(document.getElementById("root")!).render(<CheckpointFixture />);

