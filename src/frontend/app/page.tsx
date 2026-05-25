"use client";

import { useMemo, useRef, useState } from "react";
import { ChatShell } from "@/components/ChatShell";
import { MessageComposer } from "@/components/MessageComposer";
import { ChatHistory } from "@/components/ChatHistory";
import { CitationsList } from "@/components/CitationsList";
import { FollowUpChips } from "@/components/FollowUpChips";
import type { ChatTurn } from "@/lib/types";
import { makeDemoAgentOutput } from "@/lib/demo"; // used for initial demo turn only

// crypto.randomUUID() requires HTTPS; fall back for plain HTTP dev access
const uuid = (): string =>
  typeof crypto !== "undefined" && typeof crypto.randomUUID === "function"
    ? crypto.randomUUID()
    : `${Date.now()}-${Math.random().toString(36).slice(2)}`;

export default function HomePage() {
  const [turns, setTurns] = useState<ChatTurn[]>(() => [
    {
      id: uuid(),
      createdAt: Date.now(),
      userQuery: "Explain backpropagation at an intuitive level.",
      agentOutput: makeDemoAgentOutput({
        userQuery: "Explain backpropagation at an intuitive level."
      })
    }
  ]);

  const [isLoading, setIsLoading] = useState(false);
  const [inputValue, setInputValue] = useState("Explain backpropagation at an intuitive level.");
  const sessionId = useRef(uuid());
  const lastTurn = turns[turns.length - 1];

  const onSend = async (query: string) => {
    setInputValue(query);
    setIsLoading(true);
    try {
      const res = await fetch("/api/agent/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query, session_id: sessionId.current }),
      });

      if (!res.ok) throw new Error(`Agent returned ${res.status}`);

      const turn: ChatTurn = await res.json();
      setTurns((prev) => [...prev, turn]);
    } catch (err) {
      const message = err instanceof Error ? err.message : String(err);
      const newTurn: ChatTurn = {
        id: uuid(),
        createdAt: Date.now(),
        userQuery: query,
        agentOutput: {
          contractVersion: "1.0",
          keywords: [],
          sections: [{ id: "err", heading: "[DEV] Backend error", content: message }],
        },
      };
      setTurns((prev) => [...prev, newTurn]);
    } finally {
      setIsLoading(false);
    }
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
        <div className="rounded-2xl border border-border bg-panel shadow-soft lg:sticky lg:top-4 lg:self-start">
          <div className="border-b border-border p-4">
            <div className="text-sm font-semibold">Chat history</div>
            <div className="mt-1 text-xs text-muted">
              The agent can reference previous turns.
            </div>
          </div>
          {/* Single unified scroll area — eliminates nested-scroll confusion where
              inner scroll position resets after page scroll, hiding lower citations. */}
          <div className="thin-scroll overflow-y-auto max-h-[calc(100vh-8rem)]">
            <div className="p-2">
              <ChatHistory turns={turns} activeTurnId={lastTurn?.id} />
            </div>

            {lastTurn?.agentOutput.citations?.length ? (
              <>
                <div className="border-t border-border px-4 py-3">
                  <div className="text-sm font-semibold">Sources</div>
                  <div className="mt-0.5 text-xs text-muted">From the latest answer</div>
                </div>
                <div className="p-2">
                  <CitationsList citations={lastTurn.agentOutput.citations} />
                </div>
              </>
            ) : null}

            {lastTurn?.agentOutput.followUpQuestions?.length ? (
              <>
                <div className="border-t border-border px-4 py-3">
                  <div className="text-sm font-semibold">Follow-up questions</div>
                  <div className="mt-0.5 text-xs text-muted">Click to ask</div>
                </div>
                <div className="p-2 pb-4">
                  <FollowUpChips questions={lastTurn.agentOutput.followUpQuestions} onPick={onSend} />
                </div>
              </>
            ) : null}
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
              <MessageComposer onSend={onSend} isLoading={isLoading} value={inputValue} onChange={setInputValue} />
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

