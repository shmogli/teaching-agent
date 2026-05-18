from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # LLM backend — OpenAI-compatible endpoint (Ollama local or vLLM Ray cluster)
    # Default port 8080 avoids conflict with the FastAPI backend on 8000.
    vllm_base_url: str = "http://localhost:8080/v1"
    vllm_api_key: str = "no-key"
    vllm_model_id: str = "qwen2.5-7b-instruct"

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
