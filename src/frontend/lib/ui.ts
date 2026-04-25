export function cn(...parts: Array<string | undefined | null | false>) {
  return parts.filter(Boolean).join(" ");
}

export function formatTime(epochMs: number) {
  try {
    const d = new Date(epochMs);
    return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  } catch {
    return "";
  }
}

export function extractNarrationText({
  userQuery,
  sections
}: {
  userQuery: string;
  sections: Array<{ heading: string; content: string }>;
}) {
  const lines: string[] = [];
  lines.push(`Question: ${userQuery}`);
  for (const s of sections) {
    lines.push(`${s.heading}.`);
    lines.push(s.content);
  }
  return lines.join("\n\n");
}

