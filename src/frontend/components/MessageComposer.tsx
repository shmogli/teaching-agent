"use client";

import { useMemo, useState } from "react";
import { Button } from "@/components/ui/Button";

export function MessageComposer({
  onSend,
  isLoading = false,
  value = "",
  onChange,
}: {
  onSend: (query: string) => Promise<void> | void;
  isLoading?: boolean;
  value?: string;
  onChange?: (v: string) => void;
}) {
  const [localValue, setLocalValue] = useState(value);
  const currentValue = onChange ? value : localValue;
  const setValue = onChange ?? setLocalValue;
  const canSend = currentValue.trim().length > 0 && !isLoading;

  const placeholder = useMemo(
    () =>
      "Ask a question… e.g., “Explain gradient descent and show a diagram with citations.”",
    []
  );

  return (
    <form
      className="flex flex-col gap-3"
      onSubmit={async (e) => {
        e.preventDefault();
        const q = currentValue.trim();
        if (!q) return;
        await onSend(q);
      }}
    >
      <textarea
        value={currentValue}
        onChange={(e) => setValue(e.target.value)}
        rows={4}
        className="w-full resize-none rounded-xl border border-border bg-bg p-3 text-sm outline-none focus:ring-2 focus:ring-accent/20"
        placeholder={placeholder}
      />
      <div className="flex items-center justify-between gap-2">
        <div className="text-xs text-muted">
          Enter to submit · Shift+Enter for newline
        </div>
        <Button type="submit" disabled={!canSend}>
          {isLoading ? "Thinking…" : "Send"}
        </Button>
      </div>
    </form>
  );
}

