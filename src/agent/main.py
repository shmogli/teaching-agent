import logging
from contextlib import asynccontextmanager

import edge_tts
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel

from src.agent.config import settings
from src.agent.orchestrator.pipeline import run_query
from src.agent.models.output_contract import ChatTurn

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Fail loudly at boot if the embedding model is missing from the HF cache —
    # otherwise lecture retrieval fails silently at query time and the Sources
    # panel just disappears (see verify_embedding_model docstring).
    if settings.lecture_retriever_mode == "qdrant":
        from src.agent.tools.lecture_retriever.qdrant_retriever import verify_embedding_model
        try:
            verify_embedding_model()
            logger.info("✓ Embedding model verified and pre-warmed")
        except RuntimeError:
            logger.critical("✗ STARTUP CHECK FAILED — embedding model missing", exc_info=True)
            raise
    yield


app = FastAPI(title="Teaching Agent API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    query: str
    session_id: str | None = None


@app.post("/chat", response_model=ChatTurn, response_model_by_alias=True)
async def chat(request: ChatRequest) -> ChatTurn:
    """
    Main endpoint consumed by the Next.js frontend.
    Accepts a user query, runs the full ReAct pipeline, and returns a
    structured ChatTurn containing an AgentOutput following the 7-part contract.
    """
    if not request.query.strip():
        raise HTTPException(status_code=422, detail="Query must not be empty.")
    return await run_query(query=request.query, session_id=request.session_id)


class TtsRequest(BaseModel):
    text: str
    voice: str = "en-US-AriaNeural"


@app.post("/tts")
async def text_to_speech(request: TtsRequest) -> Response:
    """
    Convert text to speech using edge-tts (Microsoft neural voices, no API key required).
    Returns audio/mpeg content directly.
    """
    text = request.text.strip()
    if not text:
        raise HTTPException(status_code=422, detail="text must not be empty.")
    communicate = edge_tts.Communicate(text, request.voice)
    chunks: list[bytes] = []
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            chunks.append(chunk["data"])
    if not chunks:
        raise HTTPException(status_code=500, detail="edge-tts returned no audio.")
    return Response(content=b"".join(chunks), media_type="audio/mpeg")


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}
