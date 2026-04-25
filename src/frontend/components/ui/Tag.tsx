import { cn } from "@/lib/ui";

export function Tag({
  children,
  tone = "neutral",
  className
}: {
  children: React.ReactNode;
  tone?: "neutral" | "accent" | "good" | "warn";
  className?: string;
}) {
  const toneClass =
    tone === "accent"
      ? "border-accent/30 bg-accent/5 text-accent"
      : tone === "good"
        ? "border-accent2/30 bg-accent2/5 text-accent2"
        : tone === "warn"
          ? "border-warn/30 bg-warn/5 text-warn"
          : "border-border bg-bg text-muted";

  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full border px-2.5 py-1 text-[11px] font-semibold",
        toneClass,
        className
      )}
    >
      {children}
    </span>
  );
}

