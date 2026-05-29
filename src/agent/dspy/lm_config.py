import logging
import dspy

from src.agent.config import settings

logger = logging.getLogger(__name__)


def configure_dspy_lm():
    """Configure DSPy to use the same LLM as the agent (Ollama or Ray cluster)."""
    settings._ensure_llm_available()

    lm = dspy.LM(
        model=settings.litellm_model,
        api_base=settings.llm_api_base,
        api_key=settings.vllm_api_key,
    )
    dspy.configure(lm=lm)
    logger.info("Configured DSPy with model=%s api_base=%s", settings.litellm_model, settings.llm_api_base)
