from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # LLM backend — Qwen-2.5 7B Instruct via OpenAI-compatible endpoint
    # Default port 8080 avoids conflict with the FastAPI backend on 8000.
    qwen_base_url: str = "http://localhost:8080/v1"
    qwen_api_key: str = "no-key"
    qwen_model_id: str = "qwen2.5-7b-instruct"

    # Qdrant
    qdrant_url: str = "http://10.0.10.58:6333"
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
    def litellm_model(self) -> str:
        return f"openai/{self.qwen_model_id}"

    def mcp_url(self, port: int) -> str:
        return f"http://localhost:{port}/mcp"


settings = Settings()
