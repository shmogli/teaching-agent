export type CitationKind = "lecture" | "paper" | "web" | "general_knowledge";

export type Citation = {
  id: string;
  title: string;
  kind: CitationKind;
  url: string;
  /**
   * Optional human-friendly locator, e.g. "12:34" for a lecture.
   * For papers, can be "abstract" / section / page.
   */
  locator?: string;
};

export type ResponseSection = {
  id: string;
  heading: string;
  content: string;
};

export type DiagramNode = {
  id: string;
  label: string;
};

export type DiagramEdge = {
  from: string;
  to: string;
  label?: string;
};

export type ConceptMap = {
  kind: "concept_map";
  title: string;
  nodes: DiagramNode[];
  edges: DiagramEdge[];
};

export type BlockDiagramBlock = {
  id: string;
  title: string;
  bullets?: string[];
};

export type BlockDiagram = {
  kind: "block_diagram";
  title: string;
  blocks: BlockDiagramBlock[];
  connections: Array<{ from: string; to: string; label?: string }>;
};

export type ReactVisualization = {
  kind: "react";
  title: string;
  reactCode: string;
};

export type Visualization = ConceptMap | BlockDiagram | ReactVisualization;

/**
 * Output Contract (frontend-facing):
 * - Designed to be stable and renderable, even when partial.
 * - Mirrors what an agent would return after tool use.
 */
export type AgentOutput = {
  contractVersion: "1.0";
  keywords: string[];
  summary?: string;
  sections: ResponseSection[];
  visualizations?: Visualization[];
  citations?: Citation[];
  generalKnowledgeFlag?: string | boolean;
  followUpQuestions?: string[];
  goDeeper?: string[];
};

export type ChatTurn = {
  id: string;
  createdAt: number;
  userQuery: string;
  agentOutput: AgentOutput;
};

