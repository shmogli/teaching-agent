"use client";

import { useMemo, useRef, useState } from "react";
import type { ChatTurn } from "@/lib/types";
import { CitationsList } from "@/components/CitationsList";
import { DiagramPanel } from "@/components/DiagramPanel";
import { FollowUpChips } from "@/components/FollowUpChips";
import { Button } from "@/components/ui/Button";
import { Tag } from "@/components/ui/Tag";
import { extractNarrationText } from "@/lib/ui";

async function fetchTtsAudio(text: string) {
  const res = await fetch("/api/tts", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ text })
  });
  if (!res.ok) {
    const msg = await res.text().catch(() => "");
    throw new Error(msg || `TTS failed (${res.status})`);
  }
  const blob = await res.blob();
  return URL.createObjectURL(blob);
}

export function StructuredResponseView({ turn, onSend }: { turn: ChatTurn; onSend?: (q: string) => void }) {
  const out = turn.agentOutput;
  const narrationText = useMemo(
    () =>
      extractNarrationText({
        userQuery: turn.userQuery,
        sections: out.sections
      }),
    [turn.userQuery, out.sections]
  );

  const [ttsState, setTtsState] = useState<"idle" | "loading" | "playing" | "error">("idle");
  const [ttsError, setTtsError] = useState<string | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  // ── Scroll + colour-matched blinking ring ───────────────────────────────────
  const [highlighted, setHighlighted] = useState<string | null>(null);
  const hlTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  function scrollTo(id: string) {
    document.getElementById(id)?.scrollIntoView({ behavior: "smooth" });
    if (hlTimer.current) clearTimeout(hlTimer.current);
    setHighlighted(id);
    hlTimer.current = setTimeout(() => setHighlighted(null), 1500);
  }

  const RING_COLOR: Record<string, string> = {
    "sections-section":       "ring-accent/70",
    "citations-section":      "ring-accent2/70",
    "visualizations-section": "ring-muted",
  };

  // Absolutely-positioned overlay so animate-pulse blinks only the ring,
  // never dims the content underneath.
  function RingOverlay({ id }: { id: string }) {
    if (highlighted !== id) return null;
    return (
      <div className={`pointer-events-none absolute inset-0 animate-pulse rounded-2xl ring-2 ring-offset-2 ${RING_COLOR[id] ?? "ring-accent/70"}`} />
    );
  }

  const onNarrate = async () => {
    setTtsError(null);
    try {
      setTtsState("loading");
      const url = await fetchTtsAudio(narrationText);
      if (audioRef.current) {
        audioRef.current.pause();
        audioRef.current.src = "";
      }
      const a = new Audio(url);
      audioRef.current = a;
      setTtsState("playing");
      a.onended = () => setTtsState("idle");
      a.onerror = () => { setTtsState("error"); setTtsError("Audio playback failed."); };
      await a.play();
    } catch (e) {
      setTtsState("error");
      setTtsError(e instanceof Error ? e.message : "TTS failed.");
    }
  };

  const onStop = () => {
    audioRef.current?.pause();
    setTtsState("idle");
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <button type="button" onClick={() => scrollTo("sections-section")} className="cursor-pointer">
            <Tag tone="accent">Structured ↓</Tag>
          </button>
          {out.citations?.length ? (
            <button type="button" onClick={() => scrollTo("citations-section")} className="cursor-pointer">
              <Tag tone="good">Cited ↓</Tag>
            </button>
          ) : null}
          {out.visualizations?.length ? (
            <button type="button" onClick={() => scrollTo("visualizations-section")} className="cursor-pointer">
              <Tag tone="neutral">Visual ↓</Tag>
            </button>
          ) : null}
        </div>
        <div className="flex items-center gap-2">
          <Button
            type="button"
            onClick={ttsState === "playing" ? onStop : onNarrate}
            className="border-accent/30 bg-accent/5 text-accent hover:bg-accent/10"
          >
            {ttsState === "playing" ? "Stop" : ttsState === "loading" ? "Narrating…" : "Narrate"}
          </Button>
        </div>
      </div>

      {ttsError ? (
        <div className="rounded-xl border border-warn/30 bg-warn/5 p-3 text-sm text-warn">
          {ttsError}
          <div className="mt-1 text-xs text-muted">
            Ensure the FastAPI backend is running on port 8000.
          </div>
        </div>
      ) : null}

      {out.summary ? (
        <div className="rounded-xl border border-border bg-bg p-3 text-sm">
          <div className="text-xs font-semibold text-muted">Summary</div>
          <div className="mt-1">{out.summary}</div>
        </div>
      ) : null}

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-[1fr_420px]">
        <div id="sections-section" className="relative space-y-3 rounded-2xl">
          <RingOverlay id="sections-section" />
          {out.sections.map((s) => (
            <section key={s.id} className="rounded-2xl border border-border bg-bg p-4">
              <div className="text-sm font-semibold">{s.heading}</div>
              <div className="prose-tight mt-2 whitespace-pre-wrap text-sm text-text">
                {s.content}
              </div>
            </section>
          ))}
        </div>

        <div className="space-y-3">
          {out.visualizations?.length ? (
            <div id="visualizations-section" className="relative rounded-2xl border border-border bg-panel p-3">
              <RingOverlay id="visualizations-section" />
              <div className="text-sm font-semibold">Visualizations</div>
              <div className="mt-2 space-y-3">
                {out.visualizations.map((v, idx) => (
                  <DiagramPanel viz={v} key={idx} />
                ))}
              </div>
            </div>
          ) : null}

          {out.citations?.length ? (
            <div id="citations-section" className="relative rounded-2xl border border-border bg-panel p-3">
              <RingOverlay id="citations-section" />
              <div className="text-sm font-semibold">Sources</div>
              <div className="mt-2">
                <CitationsList citations={out.citations} />
              </div>
            </div>
          ) : null}

          {out.followUpQuestions?.length ? (
            <div className="rounded-2xl border border-border bg-panel p-3">
              <div className="text-sm font-semibold">Follow-up questions</div>
              <div className="mt-2">
                <FollowUpChips questions={out.followUpQuestions} onPick={onSend} />
              </div>
            </div>
          ) : null}
        </div>
      </div>
    </div>
  );
}
