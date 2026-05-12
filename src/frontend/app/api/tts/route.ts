import { NextResponse } from "next/server";

export const runtime = "nodejs";

type TtsRequest = {
  text: string;
  voice?: string;
};

export async function POST(req: Request) {
  let body: TtsRequest;
  try {
    body = (await req.json()) as TtsRequest;
  } catch {
    return NextResponse.json({ error: "Invalid JSON." }, { status: 400 });
  }

  const text = body.text?.trim();
  if (!text) {
    return NextResponse.json({ error: "Missing text." }, { status: 400 });
  }

  const backendRes = await fetch("http://localhost:8000/tts", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ text, voice: body.voice }),
    signal: AbortSignal.timeout(30_000),
  });

  if (!backendRes.ok) {
    const detail = await backendRes.text().catch(() => "");
    return NextResponse.json(
      { error: "TTS request failed.", details: detail.slice(0, 300) },
      { status: 502 }
    );
  }

  const audio = await backendRes.arrayBuffer();
  return new NextResponse(audio, {
    headers: {
      "content-type": "audio/mpeg",
      "cache-control": "no-store",
    },
  });
}
