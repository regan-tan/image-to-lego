import { useMutation } from "@tanstack/react-query";
import { useEffect, useId, useRef, useState, type FormEvent } from "react";
import { z } from "zod";

import type { ProjectImportProps } from "../components/projectImportContext";
import { uploadCompletionSchema, uploadInitiationSchema } from "../schemas/uploads";
import { BLOB_ORIGIN, GATEWAY_ORIGIN } from "./endpoints";

const MAX_GLB_BYTES = 16 * 1024 * 1024;
const IMPORT_PATH = "/api/v1/local/glb-imports";
const IMPORT_ERRORS = {
  invalid_glb: "The GLB is invalid. Choose a static GLB v2 file with embedded PNG or JPEG textures.",
  unsupported_extensions: "The GLB uses an extension this importer does not support.",
  external_resources: "The GLB references a resource by URI. Embed all buffers and textures in the GLB.",
  resource_limit: "The GLB exceeds the import limits for file size, metadata, geometry or textures.",
  integrity_failure: "The uploaded GLB did not match the selected file. Try importing it again.",
};
const importErrorSchema = z.object({
  detail: z.object({ code: z.enum(Object.keys(IMPORT_ERRORS) as (keyof typeof IMPORT_ERRORS)[]) }),
});

async function requestImport(path: string, accessToken: string, init: RequestInit) {
  const headers = new Headers(init.headers);
  headers.set("Accept", "application/json");
  headers.set("Authorization", `Bearer ${accessToken}`);
  const response = await fetch(`${GATEWAY_ORIGIN}${path}`, { ...init, headers, redirect: "error" });
  if (response.ok) return response;

  if (response.status === 413 || response.status === 422) {
    const error = importErrorSchema.safeParse(await response.json().catch(() => null));
    if (error.success) throw new Error(IMPORT_ERRORS[error.data.detail.code]);
  }
  throw new Error("Could not complete the GLB import. Please try again.");
}

export function GlbImportForm({ accessToken, projectId, onImported }: ProjectImportProps) {
  const inputId = useId();
  const [file, setFile] = useState<File | null>(null);
  const controller = useRef<AbortController | null>(null);

  useEffect(() => () => controller.current?.abort(), []);

  const mutation = useMutation({
    mutationFn: async ({ source, signal }: { source: File; signal: AbortSignal }) => {
      if (!source.name.toLowerCase().endsWith(".glb") || !source.size || source.size > MAX_GLB_BYTES) {
        throw new Error("Choose a non-empty .glb file of up to 16 MiB.");
      }
      const digest = await crypto.subtle.digest("SHA-256", await source.arrayBuffer());
      const sha256 = Array.from(new Uint8Array(digest), (byte) => byte.toString(16).padStart(2, "0")).join("");
      signal.throwIfAborted();
      const response = await requestImport(IMPORT_PATH, accessToken, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ projectId, sizeBytes: source.size, sha256 }),
        signal,
      });
      const pending = uploadInitiationSchema.parse(await response.json());
      const uploadUrl = new URL(pending.uploadUrl);
      if (pending.projectId !== projectId || uploadUrl.origin !== BLOB_ORIGIN
        || uploadUrl.username || uploadUrl.password) {
        throw new Error("Local file storage returned an unexpected upload destination.");
      }
      const uploaded = await fetch(uploadUrl, {
        method: "PUT", body: source, headers: pending.requiredHeaders,
        signal, redirect: "error",
      });
      if (!uploaded.ok) throw new Error("Could not upload the GLB. Try importing it again.");
      const complete = await requestImport(
        `${IMPORT_PATH}/${encodeURIComponent(pending.uploadId)}/complete`, accessToken,
        { method: "POST", signal },
      );
      const result = uploadCompletionSchema.parse(await complete.json());
      if (result.projectId !== projectId || result.uploadId !== pending.uploadId) {
        throw new Error("The completed GLB import did not match this project.");
      }
    },
    onSuccess: onImported,
    onSettled: () => { controller.current = null; },
  });

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file || controller.current) return;
    controller.current = new AbortController();
    mutation.mutate({ source: file, signal: controller.current.signal });
  }

  const error = mutation.error?.message;

  return (
    <form className="stack" onSubmit={submit}>
      <label htmlFor={inputId}>Source GLB</label>
      <input
        id={inputId}
        type="file"
        accept=".glb,model/gltf-binary"
        onChange={(event) => {
          mutation.reset();
          setFile(event.target.files?.[0] ?? null);
        }}
        disabled={mutation.isPending}
      />
      <button className="button" type="submit" disabled={!file || mutation.isPending}>
        {mutation.isPending ? "Importing GLB..." : "Import GLB"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
