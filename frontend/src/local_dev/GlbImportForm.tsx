import { useMutation } from "@tanstack/react-query";
import { useEffect, useId, useRef, useState, type FormEvent } from "react";

import { ApiError, authenticatedRequest } from "../api/client";
import type { ProjectImportProps } from "../components/projectImportContext";
import { uploadCompletionSchema, uploadInitiationSchema } from "../schemas/uploads";
import { BLOB_ORIGIN } from "./endpoints";

const MAX_GLB_BYTES = 16 * 1024 * 1024;
const IMPORT_PATH = "/api/v1/local/glb-imports";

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
      const response = await authenticatedRequest(IMPORT_PATH, accessToken, {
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
      const complete = await authenticatedRequest(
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

  const error = mutation.error instanceof ApiError
    ? mutation.error.status === 422
      ? "The GLB was rejected. Choose a valid, self-contained GLB v2."
      : "Could not complete the GLB import. Please try again."
    : mutation.error?.message;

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
