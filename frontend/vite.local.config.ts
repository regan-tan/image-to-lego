import react from "@vitejs/plugin-react";
import { resolve } from "node:path";
import { defineConfig } from "vite";

import { reviewedGeometryRegistry } from "./vite.config.ts";
import { APP_ORIGIN, BLOB_ORIGIN, GATEWAY_ORIGIN } from "./src/local_dev/endpoints.ts";

export default defineConfig(({ command }) => {
  if (command !== "serve" || Object.keys(process.env).some((name) => /^(VITE_|ITL_VITE_)/i.test(name))) {
    throw new Error("Local Vite requires serve mode and rejects frontend environment overrides.");
  }

  const root = import.meta.dirname;
  const appUrl = new URL(APP_ORIGIN);
  return {
    root,
    envDir: false,
    envPrefix: "ITL_VITE_",
    plugins: [
      react(),
      reviewedGeometryRegistry(),
      {
        name: "isolated-local-entry",
        transformIndexHtml(html: string) {
          return html
            .replace(/<link\s+[^>]*https:\/\/fonts\.(?:googleapis|gstatic)\.com[^>]*>/g, "")
            .replace('<script src="/runtime-config.js"></script>', "")
            .replace("/src/main.tsx", "/src/local_dev/main.ts");
        },
      },
    ],
    server: {
      host: appUrl.hostname,
      port: Number(appUrl.port),
      strictPort: true,
      fs: { allow: [root, resolve(root, "../backend/app/conversion")] },
      headers: {
        "Content-Security-Policy": [
          "default-src 'self'",
          "script-src 'self' 'unsafe-inline'",
          "style-src 'self' 'unsafe-inline'",
          "img-src 'self' data: blob: " + BLOB_ORIGIN,
          "connect-src 'self' blob: " + GATEWAY_ORIGIN + " " + BLOB_ORIGIN + " ws://" + appUrl.host,
          "worker-src 'self' blob:",
          "form-action 'self'",
          "object-src 'none'",
          "base-uri 'none'",
          "frame-ancestors 'none'",
        ].join("; "),
        "Referrer-Policy": "no-referrer",
        "X-Image-To-Lego-Local": "1",
      },
    },
  };
});
