## Teaching Agent Frontend

Student-facing Next.js app that renders a structured agent response with:

- **user query**
- **structured response sections** (Output Contract)
- **visualizations** (concept maps + block diagrams)
- **clickable source citations** (lecture timestamps / paper abstracts)
- **follow-up question suggestions**
- **chat history** (for referencing previous turns)
- **Narrate** button using ElevenLabs TTS

### Run locally

```bash
cd src/frontend
npm install
npm run dev
```

Open `http://localhost:3000`.

### ElevenLabs TTS setup

Set environment variables for the Next.js server:

- `ELEVENLABS_API_KEY` (required)
- `ELEVENLABS_VOICE_ID` (optional; defaults to a common public voice id)
- `ELEVENLABS_MODEL_ID` (optional; default: `eleven_multilingual_v2`)

Example:

```bash
export ELEVENLABS_API_KEY="..."
export ELEVENLABS_VOICE_ID="..."
npm run dev
```

The UI calls `POST /api/tts` which securely forwards to ElevenLabs and returns `audio/mpeg`.

