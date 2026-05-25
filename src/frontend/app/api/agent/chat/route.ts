import { NextRequest, NextResponse } from "next/server";

const AGENT_URL = process.env.AGENT_URL ?? "http://localhost:8000";

export async function POST(request: NextRequest) {
  const body = await request.text();

  // The pipeline can take 3-5 min on the Ray cluster; use a 10-min abort signal
  // so Node.js/Undici doesn't cut the connection before the backend responds.
  let response: Response;
  try {
    response = await fetch(`${AGENT_URL}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body,
      signal: AbortSignal.timeout(10 * 60 * 1000),
    });
  } catch (err) {
    const message = err instanceof Error ? err.message : String(err);
    return NextResponse.json(
      { detail: `Upstream error: ${message}` },
      { status: 502 }
    );
  }

  const data = await response.text();
  return new NextResponse(data, {
    status: response.status,
    headers: { "Content-Type": "application/json" },
  });
}
