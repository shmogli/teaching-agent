"use client";

export function FollowUpChips({
  questions,
  onPick
}: {
  questions: string[];
  onPick?: (q: string) => void;
}) {
  return (
    <div className="flex flex-wrap gap-2">
      {questions.map((q) => (
        <button
          key={q}
          type="button"
          className="rounded-full border border-border bg-bg px-3 py-2 text-xs font-semibold text-text hover:border-accent/40 hover:text-accent"
          onClick={() => onPick?.(q)}
        >
          {q}
        </button>
      ))}
    </div>
  );
}

