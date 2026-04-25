"use client";

import { useMemo, useState } from "react";
import { ChatShell } from "@/components/ChatShell";
import { MessageComposer } from "@/components/MessageComposer";
import { ChatHistory } from "@/components/ChatHistory";
import type { ChatTurn } from "@/lib/types";
import { makeDemoAgentOutput } from "@/lib/demo";

export default function HomePage() {
  const [turns, setTurns] = useState<ChatTurn[]>(() => [
    {
      id: crypto.randomUUID(),
      createdAt: Date.now(),
      userQuery: "Explain backpropagation at an intuitive level.",
      agentOutput: makeDemoAgentOutput({
        userQuery: "Explain backpropagation at an intuitive level."
      })
    }
  ]);

  const lastTurn = turns[turns.length - 1];

  const onSend = async (query: string) => {
    const newTurn: ChatTurn = {
      id: crypto.randomUUID(),
      createdAt: Date.now(),
      userQuery: query,
      agentOutput: makeDemoAgentOutput({ userQuery: query })
    };
    setTurns((prev) => [...prev, newTurn]);
  };

  const header = useMemo(() => {
    return {
      title: "Mavericks' AI Teaching Assisant",
      subtitle:
        "Clear answers, structured outputs, diagrams, citations, and follow-ups."
    };
  }, []);

  return (
    <ChatShell header={header}>
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-[380px_1fr]">
        <div className="rounded-2xl border border-border bg-panel shadow-soft">
          <div className="border-b border-border p-4">
            <div className="text-sm font-semibold">Chat history</div>
            <div className="mt-1 text-xs text-muted">
              The agent can reference previous turns.
            </div>
          </div>
          <div className="max-h-[62vh] overflow-auto p-2">
            <ChatHistory turns={turns} activeTurnId={lastTurn?.id} />
          </div>
        </div>

        <div className="flex flex-col gap-4">
          <div className="rounded-2xl border border-border bg-panel shadow-soft">
            <div className="border-b border-border p-4">
              <div className="text-sm font-semibold">Ask a question</div>
              <div className="mt-1 text-xs text-muted">
                Tip: be specific about definitions, assumptions, and the level
                of detail.
              </div>
            </div>
            <div className="p-4">
              <MessageComposer onSend={onSend} />
            </div>
          </div>

          <div className="min-h-[40vh] rounded-2xl border border-border bg-panel shadow-soft">
            <div className="border-b border-border p-4">
              <div className="text-sm font-semibold">Latest response</div>
              <div className="mt-1 text-xs text-muted">
                Includes structured output, diagrams, citations, and follow-ups.
              </div>
            </div>
            <div className="p-4">
              {lastTurn ? (
                <div className="space-y-4">
                  <div>
                    <div className="text-xs font-semibold text-muted">
                      Your query
                    </div>
                    <div className="mt-1 rounded-xl border border-border bg-bg p-3 text-sm">
                      {lastTurn.userQuery}
                    </div>
                  </div>
                  <ChatShell.StructuredResponse turn={lastTurn} />
                </div>
              ) : (
                <div className="text-sm text-muted">No messages yet.</div>
              )}
            </div>
          </div>
        </div>
      </div>
    </ChatShell>
  );
}

