import { createElement } from "react";

import { APP_ORIGIN, BLOB_ORIGIN, GATEWAY_ORIGIN } from "./endpoints";

if (window.location.origin !== APP_ORIGIN) {
  throw new Error("The local workspace requires its dedicated loopback origin.");
}

window.__IMAGE_TO_LEGO_CONFIG__ = {
  apiBaseUrl: GATEWAY_ORIGIN,
  supabaseUrl: GATEWAY_ORIGIN,
  // GoTrue is behind the dedicated local gateway and authenticates session JWTs.
  supabasePublishableKey: "image-to-lego-local",
  passwordOnly: true,
  artifactOrigin: BLOB_ORIGIN,
};

const [{ mountApp }, { GlbImportForm }] = await Promise.all([
  import("../appRoot"),
  import("./GlbImportForm"),
]);
mountApp({
  renderImport: (props) => createElement(GlbImportForm, props),
  newProjectDescription: "Start with a photo or import a GLB for local conversion.",
  emptyProjectAction: "Create project for GLB import",
});
