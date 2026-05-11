"""
Core figure generation logic — shared by the MCP server and the pipeline.

The MCP tool (server.py) exposes this to the LLM as an optional call.
The pipeline (pipeline.py) calls make_figure() automatically after every
query so there is always a visualization in the response.
"""
import json
import logging

import httpx

from src.agent.config import settings

logger = logging.getLogger(__name__)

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


def make_figure(concept: str, diagram_type: str = "concept_map") -> dict:
    """
    Call Ollama to generate a concept map or block diagram for *concept*.

    Returns a valid Visualization dict on success, or a generic stub so the
    caller always gets something renderable even if the LLM call fails.
    """
    prompt = (
        _BLOCK_DIAGRAM_PROMPT if diagram_type == "block_diagram" else _CONCEPT_MAP_PROMPT
    ).format(concept=concept)

    try:
        resp = httpx.post(
            f"{settings.ollama_base_url}/api/generate",
            json={
                "model": settings.qwen_model_id,
                "prompt": prompt,
                "stream": False,
                "options": {"think": False},
            },
            timeout=45.0,
        )
        resp.raise_for_status()
        raw = resp.json().get("response", "")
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
