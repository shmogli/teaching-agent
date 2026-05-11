"use client";

import { StructuredResponseView } from "@/components/StructuredResponseView";
import type { ChatTurn } from "@/lib/types";
import { cn } from "@/lib/ui";
import { ThemeToggle } from "@/components/ui/ThemeToggle";

type Header = { title: string; subtitle?: string };

export function ChatShell({
  header,
  children
}: {
  header: Header;
  children: React.ReactNode;
}) {
  return (
    <div className="min-h-screen">
      <header className="border-b border-border bg-bg">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-4">
          <div>
            <div className="text-base font-semibold">{header.title}</div>
            {header.subtitle ? (
              <div className="mt-0.5 text-sm text-muted">{header.subtitle}</div>
            ) : null}
          </div>
          <div className="flex items-center gap-3">
            <div className="hidden text-xs text-muted sm:block">
              Student-facing · Responsive · Lecture-grounded
            </div>
            <ThemeToggle />
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-4">{children}</main>
      <footer className="mx-auto max-w-6xl px-4 pb-6 pt-2 text-xs text-muted">
        <div className={cn("flex flex-wrap items-center justify-between gap-2")}>
          <div>Built for clarity and traceability.</div>
          <div>
            Narration via ElevenLabs requires{" "}
            <code className="rounded bg-panel px-1 py-0.5">ELEVENLABS_API_KEY</code>
            .
          </div>
        </div>
      </footer>
    </div>
  );
}

ChatShell.StructuredResponse = function StructuredResponse({
  turn,
  onSend
}: {
  turn: ChatTurn;
  onSend?: (q: string) => void;
}) {
  return <StructuredResponseView turn={turn} onSend={onSend} />;
};

