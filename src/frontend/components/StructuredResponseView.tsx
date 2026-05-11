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

  const [ttsState, setTtsState] = useState<
    "idle" | "loading" | "playing" | "error"
  >("idle");
  const [ttsError, setTtsError] = useState<string | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);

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
      a.onerror = () => {
        setTtsState("error");
        setTtsError("Audio playback failed.");
      };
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
          <Tag tone="accent">Structured</Tag>
          {out.citations?.length ? (
            <button
              type="button"
              onClick={() => document.getElementById("citations-section")?.scrollIntoView({ behavior: "smooth" })}
              className="cursor-pointer"
            >
              <Tag tone="good">Cited ↓</Tag>
            </button>
          ) : null}
          {out.visualizations?.length ? <Tag tone="neutral">Visual</Tag> : null}
        </div>
        <div className="flex items-center gap-2">
          <Button
            type="button"
            onClick={ttsState === "playing" ? onStop : onNarrate}
            className="border-accent/30 bg-accent/5 text-accent hover:bg-accent/10"
          >
            {ttsState === "playing"
              ? "Stop"
              : ttsState === "loading"
                ? "Narrating…"
                : "Narrate"}
          </Button>
        </div>
      </div>

      {ttsError ? (
        <div className="rounded-xl border border-warn/30 bg-warn/5 p-3 text-sm text-warn">
          {ttsError}
          <div className="mt-1 text-xs text-muted">
            Ensure <code>ELEVENLABS_API_KEY</code> is set for the Next.js server.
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
        <div className="space-y-3">
          {out.sections.map((s) => (
            <section
              key={s.id}
              className="rounded-2xl border border-border bg-bg p-4"
            >
              <div className="text-sm font-semibold">{s.heading}</div>
              <div className="prose-tight mt-2 whitespace-pre-wrap text-sm text-text">
                {s.content}
              </div>
            </section>
          ))}
        </div>

        <div className="space-y-3">
          {out.visualizations?.length ? (
            <div className="rounded-2xl border border-border bg-panel p-3">
              <div className="text-sm font-semibold">Visualizations</div>
              <div className="mt-2 space-y-3">
                {out.visualizations.map((v, idx) => (
                  <DiagramPanel viz={v} key={idx} />
                ))}
              </div>
            </div>
          ) : null}

          {out.citations?.length ? (
            <div id="citations-section" className="rounded-2xl border border-border bg-panel p-3">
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

