"use client";

import type { Citation } from "@/lib/types";
import { Tag } from "@/components/ui/Tag";

function ensureAbsolute(url: string): string {
  if (!url) return "#";
  if (url.startsWith("http://") || url.startsWith("https://")) return url;
  return `https://${url}`;
}

function buildUrl(c: Citation): string {
  const raw = ensureAbsolute(c.url);
  try {
    const u = new URL(raw);
    // Always remove any pre-embedded t= — locator is the authoritative timestamp.
    u.searchParams.delete("t");
    if (c.kind === "lecture" && c.locator) {
      const parts = c.locator.split(":").map(Number);
      // Support H:MM:SS, MM:SS, and bare seconds
      const totalSeconds =
        parts.length === 3
          ? (parts[0] || 0) * 3600 + (parts[1] || 0) * 60 + (parts[2] || 0)
          : parts.length === 2
            ? (parts[0] || 0) * 60 + (parts[1] || 0)
            : parts[0] || 0;
      u.searchParams.set("t", `${totalSeconds}s`);
    }
    return u.toString();
  } catch {
    return raw;
  }
}

export function CitationsList({ citations }: { citations: Citation[] }) {
  return (
    <div className="space-y-2">
      {citations.map((c) => {
        const url = buildUrl(c);
        const hasUrl = url !== "#";
        const Tag_ = hasUrl ? "a" : "div";
        return (
          <Tag_
            key={c.id}
            {...(hasUrl ? { href: url, target: "_blank", rel: "noreferrer" } : {})}
            className={`group flex items-start justify-between gap-3 rounded-xl border border-border bg-bg p-3 text-sm ${hasUrl ? "cursor-pointer hover:border-accent/40" : "opacity-60"}`}
          >
            <div className="min-w-0">
              <div className={`truncate font-medium ${hasUrl ? "group-hover:text-accent" : ""}`}>
                {c.title}
              </div>
              <div className="mt-1 truncate text-xs text-muted">
                {hasUrl ? url : "No link available"}
              </div>
            </div>
            <div className="shrink-0">
              <Tag
                tone={c.kind === "lecture" ? "accent" : c.kind === "paper" ? "good" : c.kind === "web" ? "neutral" : "warn"}
              >
                {c.kind}
              </Tag>
            </div>
          </Tag_>
        );
      })}
    </div>
  );
}

