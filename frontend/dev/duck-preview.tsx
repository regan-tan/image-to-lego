import { useState } from "react";
import { createRoot } from "react-dom/client";
import { z } from "zod";
import LegoModelViewer from "../src/components/LegoModelViewer";
import { PartsListWorkspace } from "../src/components/PartsListWorkspace";
import { BuildGuideWorkspace } from "../src/components/BuildGuideWorkspace";
import { deriveLegoBuildSteps } from "../src/legoBuildInstructions";
import { createLegoPartsList, serializePurchaseReadyPartsCsv } from "../src/legoPartsList";
import { legoModelSchema, type LegoModel } from "../src/schemas/legoModels";
import "../src/styles.css";

const MAX_LOCAL_FILE_BYTES = 20 * 1024 * 1024;
const sourcingSchema = z.object({
  eligibleQuantity: z.number().int().nonnegative(), excludedQuantity: z.number().int().nonnegative(),
  unresolvedParts: z.array(z.object({ part: z.object({ partId: z.string(), colorId: z.string(), quantity: z.number().int().positive() }), reason: z.string() })),
  parts: z.array(z.object({ partId: z.string(), colorId: z.string(), quantity: z.number().int().positive(),
    partName: z.string(), colorName: z.string(), partColorVerified: z.literal(true), partColorVerificationVersion: z.string(),
    externalIds: z.object({ bricklink: z.object({ partId: z.string().nullable(), colorId: z.number().nullable() }) }) })),
});

export function Preview() {
  const [model, setModel] = useState<LegoModel | null>(null);
  const [sourcing, setSourcing] = useState<z.infer<typeof sourcingSchema> | null>(null);
  const [step, setStep] = useState(0);
  const [showGuide, setShowGuide] = useState(false);
  const [error, setError] = useState("");
  async function loadFile(file: File | undefined, kind: "model" | "sourcing") {
    if (!file) return;
    try {
      if (file.size > MAX_LOCAL_FILE_BYTES) throw new Error("File exceeds the local preview size limit.");
      const data: unknown = JSON.parse(await file.text());
      if (kind === "model") { setModel(legoModelSchema.parse(data)); setSourcing(null); setStep(0); }
      else {
        if (!model) throw new Error("Load the artifact first.");
        const report = sourcingSchema.parse(data);
        const inventory = createLegoPartsList(model);
        if (!inventory.valid) throw new Error("Invalid inventory.");
        const expected = new Map(inventory.parts.map((part) => [`${part.partId}|${part.colorId}`, part.quantity]));
        const supplied = [...report.parts, ...report.unresolvedParts.map((entry) => entry.part)];
        const keys = new Set(supplied.map((part) => `${part.partId}|${part.colorId}`));
        if (supplied.length !== expected.size || keys.size !== supplied.length || supplied.some((part) => expected.get(`${part.partId}|${part.colorId}`) !== part.quantity)
          || report.eligibleQuantity + report.excludedQuantity !== inventory.totalPartCount) throw new Error("Sourcing report does not match inventory.");
        setSourcing(report);
      }
      setError("");
    } catch { setError(`Could not read the selected ${kind} file.`); }
  }
  function download() {
    if (!sourcing) return;
    const url = URL.createObjectURL(new Blob([serializePurchaseReadyPartsCsv(sourcing.parts)], { type: "text/csv" }));
    const link = document.createElement("a"); link.href = url; link.download = "offline-sourcing.csv"; link.click(); URL.revokeObjectURL(url);
  }
  const parts = model ? createLegoPartsList(model) : null;
  const steps = model ? deriveLegoBuildSteps(model) : [];
  return <main style={{ margin: "1rem" }}>
    <h1>Offline Duck preview</h1>
    <p>Select local generated evidence. Files stay in this browser. Layer steps are not a verified physical assembly sequence; occupancy and fidelity were not evaluated.</p>
    <label>Canonical artifact <input type="file" accept="application/json,.json" onChange={(event) => void loadFile(event.target.files?.[0], "model")} /></label>{" "}
    <label>Offline sourcing report <input type="file" accept="application/json,.json" onChange={(event) => void loadFile(event.target.files?.[0], "sourcing")} /></label>
    {error && <p role="alert">{error}</p>}
    {sourcing && <p>Loaded report: {sourcing.eligibleQuantity} eligible; {sourcing.excludedQuantity} excluded. The browser does not independently authenticate this report or establish current availability. <button onClick={download}>Download offline sourcing CSV</button></p>}
    {model && parts && <>
      <p>{model.partCount} placements; {steps.length} layer steps.</p>
      <button onClick={() => setShowGuide(!showGuide)}>{showGuide ? "Show full model" : "Show layer guide"}</button>
      {showGuide ? <BuildGuideWorkspace model={model} steps={steps} currentStepIndex={step} onStepChange={setStep} /> : <div style={{ height: "70vh", position: "relative" }}><LegoModelViewer model={model} /></div>}
      <PartsListWorkspace partsList={parts} algorithmVersion={model.metadata.algorithmVersion} partColorVerificationVersion={model.metadata.partColorVerificationVersion} />
    </>}
  </main>;
}

createRoot(document.getElementById("root")!).render(<Preview />);
