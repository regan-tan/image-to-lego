import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";

import { GlbImportForm } from "./GlbImportForm";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

it.each([
  ["invalid_glb", "The GLB is invalid."],
  ["unsupported_extensions", "uses an extension this importer does not support"],
  ["external_resources", "references a resource by URI"],
  ["resource_limit", "exceeds the import limits"],
  ["integrity_failure", "did not match the selected file"],
  ["unrecognized_code", "Could not complete the GLB import"],
])("renders a controlled message for %s", async (code, message) => {
  const projectId = "eb4d4208-4c79-4bb4-a636-329a37ee5c24";
  const uploadId = "6817a1e8-e37b-4565-a004-038e01fe8d3f";
  const fetchMock = vi.fn()
    .mockResolvedValueOnce(Response.json({
      uploadId,
      projectId,
      status: "pending",
      uploadUrl: "http://127.0.0.1:55423/test.glb",
      uploadUrlExpiresAt: "2026-12-27T00:00:00Z",
      requiredHeaders: {},
    }))
    .mockResolvedValueOnce(new Response(null, { status: 201 }))
    .mockResolvedValueOnce(Response.json({
      detail: { code, message: "private URL or raw parser detail" },
    }, { status: 422 }));
  vi.stubGlobal("fetch", fetchMock);
  vi.stubGlobal("crypto", { subtle: { digest: vi.fn().mockResolvedValue(new ArrayBuffer(32)) } });
  const onImported = vi.fn();
  render(
    <QueryClientProvider client={new QueryClient()}>
      <GlbImportForm accessToken="local-token" projectId={projectId} onImported={onImported} />
    </QueryClientProvider>,
  );

  const file = new File(["glTF"], "test.glb");
  fireEvent.change(screen.getByLabelText("Source GLB"), { target: { files: [file] } });
  fireEvent.click(screen.getByRole("button", { name: "Import GLB" }));

  const alert = await screen.findByRole("alert");
  expect(alert).toHaveTextContent(message);
  expect(alert).not.toHaveTextContent("private URL or raw parser detail");
  expect(onImported).not.toHaveBeenCalled();
});
