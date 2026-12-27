import { QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";

import App from "./App";
import { ProjectImportContext, type ProjectWorkspaceOptions } from "./components/projectImportContext";
import "./landing.css";
import "./styles.css";
import { queryClient } from "./lib/queryClient";

export function mountApp(projectImport: ProjectWorkspaceOptions | null = null) {
  createRoot(document.getElementById("root")!).render(
    <StrictMode>
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <ProjectImportContext.Provider value={projectImport}>
            <App />
          </ProjectImportContext.Provider>
        </BrowserRouter>
      </QueryClientProvider>
    </StrictMode>,
  );
}
