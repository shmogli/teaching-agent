import os
from pathlib import Path
from dotenv import dotenv_values
from google.adk.agents import LlmAgent
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools.mcp_tool.mcp_toolset import MCPToolset, SseConnectionParams

from src.agent.config import settings
from src.agent.orchestrator.prompts import SYSTEM_PROMPT

_PROJECT_ROOT = Path(__file__).parents[3]


def _anthropic_api_key() -> str:
    personal = dotenv_values(_PROJECT_ROOT / ".env.personal")
    return personal.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_API_KEY", "")


def _mcp_toolset(port: int) -> MCPToolset:
    return MCPToolset(
        connection_params=SseConnectionParams(url=settings.mcp_url(port))
    )


def build_agent() -> LlmAgent:
    """
    Constructs the root ADK LlmAgent wired to:
      - Qwen-2.5 7B Instruct via LiteLLM (OpenAI-compatible endpoint)
      - All five MCP tool servers via SSE transport

    Each MCPToolset connects to one independently-running FastMCP server.
    To add a new MCP tool in future: start its server, add its port to config,
    and append a new _mcp_toolset(...) call below.

    Auto-detects if Ray cluster is unavailable and falls back to local Ollama.
    """
    # Check LLM endpoint availability and fall back to local Ollama if needed
    settings._ensure_llm_available()

    litellm_kwargs: dict = dict(model=settings.litellm_model)

    if settings.is_local:
        # Native Ollama API requires OLLAMA_API_BASE and think:false to suppress
        # Qwen3 chain-of-thought reasoning text.
        os.environ["OLLAMA_API_BASE"] = settings.llm_api_base
        litellm_kwargs["api_base"] = settings.llm_api_base
        litellm_kwargs["api_key"] = settings.vllm_api_key
        litellm_kwargs["extra_body"] = {"options": {"think": False}}
    elif settings.is_anthropic:
        litellm_kwargs["api_key"] = _anthropic_api_key()
    else:
        litellm_kwargs["api_base"] = settings.llm_api_base
        litellm_kwargs["api_key"] = settings.vllm_api_key

    return LlmAgent(
        name="teaching_agent",
        model=LiteLlm(**litellm_kwargs),
        instruction=SYSTEM_PROMPT,
        tools=[
            _mcp_toolset(settings.mcp_lecture_retriever_port),
            _mcp_toolset(settings.mcp_concept_linker_port),
            _mcp_toolset(settings.mcp_paper_retriever_port),
            _mcp_toolset(settings.mcp_web_search_port),
            _mcp_toolset(settings.mcp_figure_generator_port),
        ],
    )
