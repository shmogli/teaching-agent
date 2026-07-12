from functools import lru_cache

import torch
from transformers import AutoTokenizer, AutoModel
from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue

from src.agent.config import settings
from src.agent.models.output_contract import LectureChunk, LectureChunkResult

_EMBEDDING_MODEL = "jinaai/jina-embeddings-v2-base-en"


def _device() -> str:
    if torch.cuda.is_available():
        return "cuda"
    if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


@lru_cache(maxsize=1)
def _tokenizer() -> AutoTokenizer:
    return AutoTokenizer.from_pretrained(_EMBEDDING_MODEL, trust_remote_code=True, local_files_only=True)


@lru_cache(maxsize=1)
def _model() -> AutoModel:
    m = AutoModel.from_pretrained(_EMBEDDING_MODEL, trust_remote_code=True, local_files_only=True)
    m.to(_device())
    m.eval()
    return m


def verify_embedding_model() -> None:
    """
    Fail loudly at startup if the embedding model is not in the local HF cache.

    The model is loaded with local_files_only=True, so a missing cache entry
    (e.g. after a cache cleanup) would otherwise fail silently at query time:
    the pipeline falls back to general knowledge and the Sources panel just
    disappears. Loading here also pre-warms the lru_cached tokenizer/model.
    """
    try:
        _tokenizer()
        _model()
    except OSError as e:
        raise RuntimeError(
            f"Embedding model '{_EMBEDDING_MODEL}' is not available in the local "
            f"HuggingFace cache (~/.cache/huggingface/hub). Lecture retrieval "
            f"cannot work without it. Re-download it with:\n"
            f"  uv run python -c \"from transformers import AutoTokenizer, AutoModel; "
            f"AutoTokenizer.from_pretrained('{_EMBEDDING_MODEL}', trust_remote_code=True); "
            f"AutoModel.from_pretrained('{_EMBEDDING_MODEL}', trust_remote_code=True)\"\n"
            f"then restart with ./restart.sh\n"
            f"Original error: {e}"
        ) from e


def _embed_query(query: str) -> list[float]:
    tok = _tokenizer()
    mdl = _model()
    inputs = tok(query, return_tensors="pt", truncation=True, max_length=512)
    inputs = {k: v.to(_device()) if isinstance(v, torch.Tensor) else v for k, v in inputs.items()}
    with torch.no_grad():
        outputs = mdl(**inputs)
    embedding = outputs.last_hidden_state.mean(dim=1).squeeze(0).cpu().numpy()
    return embedding.tolist()


@lru_cache(maxsize=1)
def _client() -> QdrantClient:
    settings._ensure_qdrant_available()
    return QdrantClient(
        url=settings.qdrant_url,
        api_key=settings.qdrant_api_key or None,
    )


_VALID_DEPTH_LEVELS = {"intro", "intermediate", "advanced"}


def _build_filter(
    depth_level: str | None,
    week_number: int | None,
    topic: str | None,
) -> Filter | None:
    conditions = []
    if depth_level and depth_level in _VALID_DEPTH_LEVELS:
        conditions.append(FieldCondition(key="depth_level", match=MatchValue(value=depth_level)))
    if week_number is not None:
        conditions.append(FieldCondition(key="week_number", match=MatchValue(value=str(week_number))))
    if topic:
        conditions.append(FieldCondition(key="topic", match=MatchValue(value=topic)))
    return Filter(must=conditions) if conditions else None


_VALID_DEPTH_LEVELS = {"intro", "intermediate", "advanced"}


def _payload_to_chunk(payload: dict) -> LectureChunk:
    raw_depth = payload.get("depth_level", "intro")
    depth_level = raw_depth if raw_depth in _VALID_DEPTH_LEVELS else "intro"

    return LectureChunk(
        chunk_id=payload.get("chunk_id", ""),
        course_name=payload.get("course_name", ""),
        youtube_link=payload.get("youtube_video_link", ""),
        week_number=int(payload.get("week_number") or 0),
        video_number=int(payload.get("video_number") or 0),
        date=payload.get("date", ""),
        day=payload.get("day", ""),
        video_type=payload.get("video_type", "Main Lecture"),
        speaker=payload.get("speaker", ""),
        transcribed_text=payload.get("transcribed_text", ""),
        start_time=payload.get("start_time", ""),
        end_time=payload.get("end_time", ""),
        section=payload.get("topic", ""),
        key_concepts=payload.get("key_concepts", []),
        topics=payload.get("related_topics", []),
        prerequisite_concepts=payload.get("prerequisites", []),
        depth_level=depth_level,
        associated_equations=payload.get("associated_equations", []),
        related_topics=payload.get("related_topics", []),
        research_papers=payload.get("research_papers", []),
        book_names=[],
        references_to_code=payload.get("references_to_code", []),
    )


def retrieve(
    query: str,
    depth_level: str | None = None,
    week_number: int | None = None,
    topic: str | None = None,
    top_k: int = 5,
) -> list[LectureChunkResult]:
    import logging
    log = logging.getLogger(__name__)
    log.info("retrieve called: query=%r depth_level=%r week_number=%r topic=%r top_k=%d collection=%s",
             query, depth_level, week_number, topic, top_k, settings.qdrant_lecture_collection)

    query_vector = _embed_query(query)

    results = _client().query_points(
        collection_name=settings.qdrant_lecture_collection,
        query=query_vector,
        query_filter=_build_filter(depth_level, week_number, topic),
        limit=top_k,
        with_payload=True,
    ).points

    log.info("retrieve returned %d results", len(results))

    return [
        LectureChunkResult(
            chunk=_payload_to_chunk(hit.payload),
            similarity_score=round(hit.score, 4),
        )
        for hit in results
        if hit.payload
    ]
