import { NextResponse } from "next/server";
import fs from "node:fs";
import path from "node:path";

export const runtime = "nodejs";

type TtsRequest = {
  text: string;
  voiceId?: string;
};

function getEnv(name: string) {
  const v = process.env[name];
  return v && v.trim().length ? v.trim() : undefined;
}

function parseEnvFileForKey(filePath: string, name: string) {
  const raw = fs.readFileSync(filePath, "utf8");
  const lines = raw.split(/\r?\n/);
  for (const line of lines) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith("#")) continue;
    const noExport = trimmed.startsWith("export ")
      ? trimmed.slice("export ".length)
      : trimmed;
    const eq = noExport.indexOf("=");
    if (eq <= 0) continue;
    const key = noExport.slice(0, eq).trim();
    if (key !== name) continue;
    let val = noExport.slice(eq + 1).trim();
    if (
      (val.startsWith('"') && val.endsWith('"')) ||
      (val.startsWith("'") && val.endsWith("'"))
    ) {
      val = val.slice(1, -1);
    }
    return val.trim().length ? val.trim() : undefined;
  }
  return undefined;
}

function getFromDotEnvFiles(name: string) {
  // Next.js loads envs only from the app directory, but many repos keep a root `/.env`
  // (often in "export KEY=..." format). We support both patterns at runtime.
  const cwd = process.cwd();
  const candidates = [
    path.resolve(cwd, ".env.local"),
    path.resolve(cwd, ".env"),
    path.resolve(cwd, "../.env.local"),
    path.resolve(cwd, "../.env"),
    path.resolve(cwd, "../../.env.local"),
    path.resolve(cwd, "../../.env")
  ];

  for (const p of candidates) {
    try {
      if (!fs.existsSync(p)) continue;
      const v = parseEnvFileForKey(p, name);
      if (v) return v;
    } catch {
      // ignore per-file read/parse errors
    }
  }
  return undefined;
}

export async function POST(req: Request) {
  const apiKey =
    getEnv("ELEVENLABS_API_KEY") ?? getFromDotEnvFiles("ELEVENLABS_API_KEY");
  const defaultVoiceId =
    getEnv("ELEVENLABS_VOICE_ID") ??
    getFromDotEnvFiles("ELEVENLABS_VOICE_ID") ??
    "21m00Tcm4TlvDq8ikWAM"; // ElevenLabs "Rachel" (common default)
  const modelId =
    getEnv("ELEVENLABS_MODEL_ID") ??
    getFromDotEnvFiles("ELEVENLABS_MODEL_ID") ??
    "eleven_multilingual_v2";

  if (!apiKey) {
    return NextResponse.json(
      {
        error: "Missing ELEVENLABS_API_KEY.",
        hint:
          "Set ELEVENLABS_API_KEY in src/frontend/.env.local (KEY=value, no export) or export it before starting the dev server."
      },
      { status: 500 }
    );
  }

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

  const voiceId = (body.voiceId?.trim() || defaultVoiceId).trim();

  const elevenRes = await fetch(
    `https://api.elevenlabs.io/v1/text-to-speech/${encodeURIComponent(voiceId)}`,
    {
      method: "POST",
      headers: {
        "xi-api-key": apiKey,
        "content-type": "application/json",
        accept: "audio/mpeg"
      },
      body: JSON.stringify({
        text,
        model_id: modelId,
        voice_settings: {
          stability: 0.45,
          similarity_boost: 0.8,
          style: 0.2,
          use_speaker_boost: true
        }
      })
    }
  );

  if (!elevenRes.ok) {
    const errText = await elevenRes.text().catch(() => "");
    return NextResponse.json(
      {
        error: "ElevenLabs request failed.",
        status: elevenRes.status,
        details: errText.slice(0, 500)
      },
      { status: 502 }
    );
  }

  const audio = await elevenRes.arrayBuffer();
  return new NextResponse(audio, {
    headers: {
      "content-type": "audio/mpeg",
      "cache-control": "no-store"
    }
  });
}

