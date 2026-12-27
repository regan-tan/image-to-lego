import { createContext } from "react";
import type { ReactNode } from "react";

export interface ProjectImportProps {
  accessToken: string;
  projectId: string;
  onImported: () => Promise<void>;
}

export type ProjectImportRenderer = (props: ProjectImportProps) => ReactNode;

export interface ProjectWorkspaceOptions {
  renderImport: ProjectImportRenderer;
  newProjectDescription: string;
  emptyProjectAction: string;
}

export const ProjectImportContext = createContext<ProjectWorkspaceOptions | null>(null);
