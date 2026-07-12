import logging
from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict
import httpx

logger = logging.getLogger(__name__)

# Fallback configuration for local Ollama
LOCAL_OLLAMA_URL = "http://localhost:11434/v1"
LOCAL_OLLAMA_API_KEY = "ollama"
LOCAL_OLLAMA_MODEL_ID = "qwen3:latest"
LOCAL_QDRANT_URL = "http://localhost:6333"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # LLM backend — OpenAI-compatible endpoint (Ollama local or vLLM Ray cluster)
    # Default port 8080 avoids conflict with the FastAPI backend on 8000.
    vllm_base_url: str = "http://localhost:8080/v1"
    vllm_api_key: str = "no-key"
    vllm_model_id: str = "qwen2.5-7b-instruct"

    # Track if we've fallen back to local Ollama
    _using_fallback: bool = False
    _using_qdrant_fallback: bool = False

    # Qdrant
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str = ""
    qdrant_lecture_collection: str = "videotranscribe_lectures"
    qdrant_paper_collection: str = "papers"

    # Retriever mode: "qdrant" uses live Qdrant, "mock" uses hardcoded stub
    lecture_retriever_mode: Literal["qdrant", "mock"] = "qdrant"

    # ElevenLabs TTS
    elevenlabs_api_key: str = ""
    elevenlabs_voice_id: str = ""
    elevenlabs_model_id: str = "eleven_multilingual_v2"

    # Web search
    web_search_api_key: str = ""
    web_search_provider: str = "tavily"

    # MCP server ports
    mcp_lecture_retriever_port: int = 8001
    mcp_concept_linker_port: int = 8002
    mcp_paper_retriever_port: int = 8003
    mcp_web_search_port: int = 8004
    mcp_figure_generator_port: int = 8005

    # FastAPI
    agent_host: str = "0.0.0.0"
    agent_port: int = 8000

    def _check_endpoint_reachable(self, url: str, timeout: float = 2.0) -> bool:
        """Check if an LLM endpoint is reachable via health check."""
        try:
            with httpx.Client(timeout=timeout) as client:
                response = client.get(f"{url.rstrip('/v1')}/health", follow_redirects=True)
                return response.status_code < 500
        except Exception as e:
            logger.debug(f"Endpoint {url} not reachable: {e}")
            return False

    def _ensure_llm_available(self) -> None:
        """Check if configured LLM is reachable; fall back to local Ollama if not."""
        if self._using_fallback:
            return  # Already attempted fallback

        # If already set to local Ollama, skip check
        if self.is_local:
            return

        # Try configured endpoint first
        if self._check_endpoint_reachable(self.vllm_base_url):
            logger.info(f"✓ LLM endpoint reachable: {self.vllm_base_url}")
            return

        # Fallback to local Ollama
        logger.warning(
            f"✗ Configured LLM {self.vllm_base_url} unreachable. "
            f"Falling back to local Ollama at {LOCAL_OLLAMA_URL}"
        )
        self.vllm_base_url = LOCAL_OLLAMA_URL
        self.vllm_api_key = LOCAL_OLLAMA_API_KEY
        self.vllm_model_id = LOCAL_OLLAMA_MODEL_ID
        self._using_fallback = True

    def _check_qdrant_reachable(self, url: str, timeout: float = 2.0) -> bool:
        """Check whether a Qdrant endpoint is reachable via health check."""
        try:
            with httpx.Client(timeout=timeout) as client:
                response = client.get(f"{url.rstrip('/')}/healthz", follow_redirects=True)
                return response.status_code < 500
        except Exception as e:
            logger.debug(f"Qdrant endpoint {url} not reachable: {e}")
            return False

    def _ensure_qdrant_available(self) -> None:
        """Use local Qdrant if configured remote Qdrant is unavailable."""
        if self._using_qdrant_fallback:
            return  # Already switched to local fallback

        if self.lecture_retriever_mode != "qdrant":
            return  # No Qdrant required in mock mode

        # If current endpoint works, keep it.
        if self._check_qdrant_reachable(self.qdrant_url):
            return

        # If already pointed to local and it's down, no further fallback possible.
        if "localhost" in self.qdrant_url or "127.0.0.1" in self.qdrant_url:
            logger.warning(f"✗ Local Qdrant {self.qdrant_url} is unreachable")
            return

        # Try local fallback endpoint.
        if self._check_qdrant_reachable(LOCAL_QDRANT_URL):
            logger.warning(
                f"✗ Configured Qdrant {self.qdrant_url} unreachable. "
                f"Falling back to local Qdrant at {LOCAL_QDRANT_URL}"
            )
            self.qdrant_url = LOCAL_QDRANT_URL
            self._using_qdrant_fallback = True
        else:
            logger.warning(
                f"✗ Configured Qdrant {self.qdrant_url} unreachable and "
                f"local fallback {LOCAL_QDRANT_URL} is also unavailable"
            )

    @property
    def is_local(self) -> bool:
        return "localhost" in self.vllm_base_url or "127.0.0.1" in self.vllm_base_url

    @property
    def is_anthropic(self) -> bool:
        return self.vllm_model_id.startswith("claude-")

    @property
    def litellm_model(self) -> str:
        if self.is_local:
            # ollama_chat/ uses the native Ollama API (/api/chat) which supports
            # options like think:false to suppress Qwen3 chain-of-thought.
            return f"ollama_chat/{self.vllm_model_id}"
        if self.is_anthropic:
            return f"anthropic/{self.vllm_model_id}"
        # openai/ uses the vLLM OpenAI-compatible endpoint on the Ray cluster.
        return f"openai/{self.vllm_model_id}"

    @property
    def llm_api_base(self) -> str:
        if self.is_local:
            # Native Ollama API base has no /v1 suffix.
            return self.vllm_base_url.removesuffix("/v1")
        # vLLM OpenAI-compatible endpoint already includes /v1.
        return self.vllm_base_url

    def mcp_url(self, port: int) -> str:
        return f"http://localhost:{port}/sse"


settings = Settings()
