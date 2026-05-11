import os
from google.adk.agents import LlmAgent
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools.mcp_tool.mcp_toolset import MCPToolset, SseConnectionParams

from src.agent.config import settings
from src.agent.orchestrator.prompts import SYSTEM_PROMPT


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
    """
    # ollama_chat/ provider uses the native Ollama API — no OPENAI_* vars needed.
    os.environ["OLLAMA_API_BASE"] = settings.ollama_base_url

    return LlmAgent(
        name="teaching_agent",
        model=LiteLlm(
            model=settings.litellm_model,
            api_base=settings.ollama_base_url,
            # Disable Qwen3 chain-of-thought thinking mode via native Ollama option.
            # This is confirmed to work: curl /api/chat with options.think=false
            # returns direct answers without reasoning text.
            extra_body={"options": {"think": False}},
        ),
        instruction=SYSTEM_PROMPT,
        tools=[
            _mcp_toolset(settings.mcp_lecture_retriever_port),
            _mcp_toolset(settings.mcp_concept_linker_port),
            _mcp_toolset(settings.mcp_paper_retriever_port),
            _mcp_toolset(settings.mcp_web_search_port),
            _mcp_toolset(settings.mcp_figure_generator_port),
        ],
    )
