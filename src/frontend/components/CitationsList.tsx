"use client";

import type { Citation } from "@/lib/types";
import { Tag } from "@/components/ui/Tag";

export function CitationsList({ citations }: { citations: Citation[] }) {
  return (
    <div className="space-y-2">
      {citations.map((c) => (
        <a
          key={c.id}
          href={c.url}
          target="_blank"
          rel="noreferrer"
          className="group flex items-start justify-between gap-3 rounded-xl border border-border bg-bg p-3 text-sm hover:border-accent/40"
        >
          <div className="min-w-0">
            <div className="truncate font-medium group-hover:text-accent">
              {c.title}
            </div>
            <div className="mt-1 truncate text-xs text-muted">
              {c.url}
              {c.locator ? ` · ${c.locator}` : ""}
            </div>
          </div>
          <div className="shrink-0">
            <Tag
              tone={c.kind === "lecture" ? "accent" : c.kind === "paper" ? "good" : "neutral"}
            >
              {c.kind}
            </Tag>
          </div>
        </a>
      ))}
    </div>
  );
}

