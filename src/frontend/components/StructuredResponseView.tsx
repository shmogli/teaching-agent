"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import type { ChatTurn } from "@/lib/types";
import { DiagramPanel } from "@/components/DiagramPanel";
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

function Kbd({ children }: { children: string }) {
  return (
    <span className="ml-1 rounded border border-current px-1 py-px text-[9px] font-mono opacity-50">
      {children}
    </span>
  );
}

export function StructuredResponseView({ turn }: { turn: ChatTurn }) {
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
  const blobUrlRef = useRef<string | null>(null);

  // Bug fix: ttsError is local state that never resets when the user asks a new
  // question and a new turn loads. Reset both TTS state and any playing audio.
  useEffect(() => {
    setTtsError(null);
    setTtsState("idle");
    if (audioRef.current) {
      audioRef.current.onended = null;
      audioRef.current.onerror = null;
      audioRef.current.pause();
      audioRef.current.src = "";
    }
    if (blobUrlRef.current) {
      URL.revokeObjectURL(blobUrlRef.current);
      blobUrlRef.current = null;
    }
  }, [turn.id]);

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

  // Keyboard shortcuts — stable listener via refs so it never needs re-registering
  const scrollToRef = useRef(scrollTo);
  const ttsRef = useRef({ state: ttsState, narrate: () => {}, stop: () => {} });
  useEffect(() => { scrollToRef.current = scrollTo; });
  useEffect(() => {
    ttsRef.current.state = ttsState;
  }, [ttsState]);

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.metaKey || e.ctrlKey || e.altKey || e.shiftKey) return;
      const tag = (e.target as HTMLElement).tagName.toLowerCase();
      if (["input", "textarea", "select"].includes(tag)) return;
      if ((e.target as HTMLElement).isContentEditable) return;
      const k = e.key.toLowerCase();
      if (k === "s") scrollToRef.current("sections-section");
      else if (k === "v") scrollToRef.current("visualizations-section");
      else if (k === "n") ttsRef.current.state === "playing"
        ? ttsRef.current.stop()
        : ttsRef.current.narrate();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const onNarrate = async () => {
    setTtsError(null);
    try {
      setTtsState("loading");
      const url = await fetchTtsAudio(narrationText);
      // Revoke the previous blob URL before replacing — prevents memory leak.
      if (blobUrlRef.current) URL.revokeObjectURL(blobUrlRef.current);
      blobUrlRef.current = url;
      if (audioRef.current) {
        // Detach handlers BEFORE clearing src — clearing src triggers onerror
        // on the old element which would overwrite the loading state.
        audioRef.current.onended = null;
        audioRef.current.onerror = null;
        audioRef.current.pause();
        audioRef.current.src = "";
      }
      const a = new Audio(url);
      audioRef.current = a;
      setTtsState("playing");
      a.onended = () => setTtsState("idle");
      a.onerror = () => {
        const code = a.error?.code;
        const msg =
          code === 2 ? "Network error while loading audio." :
          code === 3 ? "Browser could not decode the audio." :
          code === 4 ? "Audio format not supported by this browser." :
          "Audio playback failed.";
        setTtsState("error");
        setTtsError(msg);
      };
      await a.play();
    } catch (e) {
      setTtsState("error");
      setTtsError(e instanceof Error ? e.message : "TTS failed.");
    }
  };

  const onStop = () => {
    if (audioRef.current) {
      audioRef.current.onended = null;
      audioRef.current.onerror = null;
      audioRef.current.pause();
    }
    if (blobUrlRef.current) {
      URL.revokeObjectURL(blobUrlRef.current);
      blobUrlRef.current = null;
    }
    setTtsState("idle");
  };

  // Keep ref in sync so the keydown handler can call the latest versions
  ttsRef.current.narrate = onNarrate;
  ttsRef.current.stop = onStop;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <button type="button" onClick={() => scrollTo("sections-section")} className="cursor-pointer" title="Jump to answer [S]">
            <Tag tone="accent">Structured ↓ <Kbd>S</Kbd></Tag>
          </button>
          {out.visualizations?.length ? (
            <button type="button" onClick={() => scrollTo("visualizations-section")} className="cursor-pointer" title="Jump to diagram [V]">
              <Tag tone="neutral">Visual ↓ <Kbd>V</Kbd></Tag>
            </button>
          ) : null}
        </div>
        <div className="flex items-center gap-2">
          <Button
            type="button"
            onClick={ttsState === "playing" ? onStop : onNarrate}
            className="border-accent/30 bg-accent/5 text-accent hover:bg-accent/10"
            title="Narrate answer [N]"
            aria-label={ttsState === "playing" ? "Stop narration" : "Narrate answer"}
          >
            {ttsState === "playing" ? "Stop" : ttsState === "loading" ? "Narrating…" : "Narrate"}
            {ttsState !== "loading" && <Kbd>N</Kbd>}
          </Button>
        </div>
      </div>

      {ttsError ? (
        <div className="rounded-xl border border-warn/30 bg-warn/5 p-3 text-sm text-warn">
          {ttsError}
          {ttsError?.toLowerCase().includes("failed to fetch") || ttsError?.includes("502") || ttsError?.includes("500") ? (
            <div className="mt-1 text-xs text-muted">Ensure the FastAPI backend is running on port 8000.</div>
          ) : null}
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
        </div>
      </div>
    </div>
  );
}
