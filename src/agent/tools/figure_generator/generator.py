"""
Core figure generation logic — shared by the MCP server and the pipeline.

The MCP tool (server.py) exposes this to the LLM as an optional call.
The pipeline (pipeline.py) calls make_figure() automatically after every
query so there is always a visualization in the response.

React visualizations are generated via the Anthropic Claude API using the key
stored in .env.personal (gitignored — not visible to teammates).
Fallback: Ollama-based JSON concept maps / block diagrams.
"""
import json
import logging
import os
from pathlib import Path

import httpx
from dotenv import dotenv_values

from src.agent.config import settings

logger = logging.getLogger(__name__)

# Load personal API keys from .env.personal (gitignored, not shared with team)
_personal = dotenv_values(Path(__file__).parents[4] / ".env.personal")
_ANTHROPIC_API_KEY = _personal.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_API_KEY", "")

_REACT_VIZ_SYSTEM_PROMPT = """\
You are a senior AI visualization engineer. Generate a production-ready, responsive React component
that visually explains the given AI concept.

Rules:
- Component must be named exactly: App
- Use TailwindCSS classes only for styling — no external CSS, no styled-components
- Mobile-first: default layout is vertical stack, desktop uses grid/flex side-by-side
- Available hooks (pre-injected, no imports needed): useState, useEffect, useRef, useMemo, useCallback
- No import or export statements — just the function definition
- Keep it clear and educational: 1 idea per node, max 8 words per label
- Choose the best representation: flow diagram, node graph, step cards, architecture layers, or split panels
- Return ONLY the React component code — no markdown fences, no explanation
- Keep the component under 120 lines — prioritize clarity over completeness
"""

_CONCEPT_MAP_PROMPT = """\
Generate a concept map for the concept: "{concept}".

Return ONLY a JSON object with this exact structure — no markdown, no explanation:
{{
  "kind": "concept_map",
  "title": "<short descriptive title>",
  "nodes": [
    {{"id": "n1", "label": "<core concept>"}},
    {{"id": "n2", "label": "<related idea>"}},
    {{"id": "n3", "label": "<related idea>"}},
    {{"id": "n4", "label": "<related idea>"}},
    {{"id": "n5", "label": "<related idea>"}}
  ],
  "edges": [
    {{"from": "n1", "to": "n2", "label": "<relationship>"}},
    {{"from": "n1", "to": "n3", "label": "<relationship>"}},
    {{"from": "n2", "to": "n4", "label": "<relationship>"}},
    {{"from": "n3", "to": "n5", "label": "<relationship>"}}
  ]
}}

Make every node label and edge label specific to "{concept}". Use 4-6 nodes.
"""

_BLOCK_DIAGRAM_PROMPT = """\
Generate a block diagram for the concept: "{concept}".

Return ONLY a JSON object with this exact structure — no markdown, no explanation:
{{
  "kind": "block_diagram",
  "title": "<short descriptive title>",
  "blocks": [
    {{"id": "b1", "title": "<step 1>", "bullets": ["<detail>", "<detail>"]}},
    {{"id": "b2", "title": "<step 2>", "bullets": ["<detail>", "<detail>"]}},
    {{"id": "b3", "title": "<step 3>", "bullets": ["<detail>", "<detail>"]}},
    {{"id": "b4", "title": "<step 4>", "bullets": ["<detail>"]}}
  ],
  "connections": [
    {{"from": "b1", "to": "b2"}},
    {{"from": "b2", "to": "b3"}},
    {{"from": "b3", "to": "b4"}}
  ]
}}

Make every title and bullet specific to "{concept}". Use 3-5 blocks showing a clear flow.
"""


def make_react_figure(concept: str, diagram_type: str = "concept_map") -> dict | None:
    """
    Call Claude API to generate a React visualization component for *concept*.
    Returns a dict with kind="react" and react_code string, or None if unavailable.
    """
    if not _ANTHROPIC_API_KEY or _ANTHROPIC_API_KEY == "your-key-here":
        logger.info("make_react_figure: no Anthropic API key — skipping React viz")
        return None

    try:
        import anthropic
        client = anthropic.Anthropic(api_key=_ANTHROPIC_API_KEY, timeout=30.0)
        message = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=4096,
            temperature=0,
            system=_REACT_VIZ_SYSTEM_PROMPT,
            messages=[{
                "role": "user",
                "content": f"Generate a responsive React visualization for: {concept}\nPreferred style: {diagram_type}"
            }],
        )
        react_code = message.content[0].text.strip()
        # Strip any accidental markdown fences
        if react_code.startswith("```"):
            react_code = react_code.split("```")[1]
            for lang in ("javascript", "jsx", "tsx", "js"):
                if react_code.startswith(lang):
                    react_code = react_code[len(lang):]
                    break
            react_code = react_code.strip()
        in_tok = message.usage.input_tokens
        out_tok = message.usage.output_tokens
        # claude-haiku-4-5: $0.80/M input, $4.00/M output
        cost_usd = in_tok * 0.0000008 + out_tok * 0.000004
        logger.info(
            "make_react_figure: concept=%r chars=%d input_tokens=%d output_tokens=%d cost=$%.5f",
            concept, len(react_code), in_tok, out_tok, cost_usd,
        )
        return {"kind": "react", "title": concept, "react_code": react_code}
    except Exception as e:
        logger.warning("make_react_figure: Claude API call failed: %s", e)
        return None


def make_figure(concept: str, diagram_type: str = "concept_map") -> dict:
    """
    Generate a visualization for *concept*.

    Tries Claude API first (React component, rich UI).
    Falls back to Ollama-based JSON (concept map / block diagram).
    Always returns something renderable.
    """
    # Try Claude API first for rich React visualizations
    react = make_react_figure(concept, diagram_type)
    if react:
        return react

    prompt = (
        _BLOCK_DIAGRAM_PROMPT if diagram_type == "block_diagram" else _CONCEPT_MAP_PROMPT
    ).format(concept=concept)

    try:
        if settings.is_local:
            resp = httpx.post(
                f"{settings.llm_api_base}/api/generate",
                json={
                    "model": settings.vllm_model_id,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"think": False, "temperature": 0},
                },
                timeout=45.0,
            )
            resp.raise_for_status()
            raw = resp.json().get("response", "")
        else:
            resp = httpx.post(
                f"{settings.llm_api_base}/chat/completions",
                headers={"Authorization": f"Bearer {settings.vllm_api_key}"},
                json={
                    "model": settings.vllm_model_id,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 512,
                },
                timeout=45.0,
            )
            resp.raise_for_status()
            raw = resp.json()["choices"][0]["message"]["content"]
        logger.debug("make_figure raw response (first 500): %s", raw[:500])

        decoder = json.JSONDecoder()
        for i, ch in enumerate(raw):
            if ch == "{":
                try:
                    obj, _ = decoder.raw_decode(raw, i)
                    if obj.get("kind") in ("concept_map", "block_diagram"):
                        logger.info("make_figure: generated %s for %r", obj["kind"], concept)
                        return obj
                except (json.JSONDecodeError, Exception):
                    continue

        logger.warning("make_figure: no valid diagram JSON in LLM response for %r", concept)
    except Exception as e:
        logger.warning("make_figure: LLM call failed for %r: %s", concept, e)

    return _stub(concept, diagram_type)


def _stub(concept: str, diagram_type: str) -> dict:
    if diagram_type == "block_diagram":
        return {
            "kind": "block_diagram",
            "title": f"Block Diagram: {concept}",
            "blocks": [
                {"id": "b1", "title": "Input", "bullets": ["Query", "Context"]},
                {"id": "b2", "title": concept, "bullets": ["Core mechanism"]},
                {"id": "b3", "title": "Output", "bullets": ["Representation", "Score"]},
            ],
            "connections": [{"from": "b1", "to": "b2"}, {"from": "b2", "to": "b3"}],
        }
    return {
        "kind": "concept_map",
        "title": f"Concept Map: {concept}",
        "nodes": [
            {"id": "n1", "label": concept},
            {"id": "n2", "label": "Prerequisites"},
            {"id": "n3", "label": "Related Concepts"},
            {"id": "n4", "label": "Advanced Topics"},
        ],
        "edges": [
            {"from": "n2", "to": "n1", "label": "required for"},
            {"from": "n1", "to": "n3", "label": "connects to"},
            {"from": "n1", "to": "n4", "label": "leads to"},
        ],
    }
