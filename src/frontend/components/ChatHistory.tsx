"use client";

import type { ChatTurn } from "@/lib/types";
import { formatTime } from "@/lib/ui";

export function ChatHistory({
  turns,
  activeTurnId
}: {
  turns: ChatTurn[];
  activeTurnId?: string;
}) {
  return (
    <div className="space-y-2">
      {turns
        .slice()
        .reverse()
        .map((t) => {
          const active = t.id === activeTurnId;
          return (
            <div
              key={t.id}
              className={[
                "rounded-xl border px-3 py-2",
                active
                  ? "border-accent bg-bg"
                  : "border-border bg-bg/60"
              ].join(" ")}
            >
              <div className="flex items-center justify-between gap-2">
                <div className="truncate text-sm font-medium">
                  {t.userQuery}
                </div>
                <div className="shrink-0 text-[11px] text-muted">
                  {formatTime(t.createdAt)}
                </div>
              </div>
              <div className="mt-1 max-h-9 overflow-hidden text-xs text-muted">
                {t.agentOutput.sections?.[0]?.content?.slice(0, 90) ?? ""}
              </div>
            </div>
          );
        })}
    </div>
  );
}

