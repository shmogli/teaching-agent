"use client";

import type { Visualization } from "@/lib/types";
import { BlockDiagramSvg } from "@/components/diagrams/BlockDiagramSvg";
import { ConceptMapSvg } from "@/components/diagrams/ConceptMapSvg";

export function DiagramPanel({ viz }: { viz: Visualization }) {
  return (
    <div className="rounded-2xl border border-border bg-bg p-3">
      <div className="text-xs font-semibold text-muted">{viz.title}</div>
      <div className="mt-2 overflow-auto">
        {viz.kind === "concept_map" ? (
          <ConceptMapSvg map={viz} />
        ) : (
          <BlockDiagramSvg diagram={viz} />
        )}
      </div>
    </div>
  );
}

