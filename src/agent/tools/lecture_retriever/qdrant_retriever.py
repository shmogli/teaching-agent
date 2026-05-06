from functools import lru_cache

from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue
from sentence_transformers import SentenceTransformer

from src.agent.config import settings
from src.agent.models.output_contract import LectureChunk, LectureChunkResult

_EMBEDDING_MODEL = "jinaai/jina-embeddings-v2-base-en"


@lru_cache(maxsize=1)
def _embedder() -> SentenceTransformer:
    return SentenceTransformer(_EMBEDDING_MODEL, trust_remote_code=True)


@lru_cache(maxsize=1)
def _client() -> QdrantClient:
    return QdrantClient(
        url=settings.qdrant_url,
        api_key=settings.qdrant_api_key or None,
    )


def _build_filter(
    depth_level: str | None,
    week_number: int | None,
    topic: str | None,
) -> Filter | None:
    conditions = []
    if depth_level:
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
    query_vector = _embedder().encode(query, normalize_embeddings=True).tolist()

    results = _client().search(
        collection_name=settings.qdrant_lecture_collection,
        query_vector=query_vector,
        query_filter=_build_filter(depth_level, week_number, topic),
        limit=top_k,
        with_payload=True,
    )

    return [
        LectureChunkResult(
            chunk=_payload_to_chunk(hit.payload),
            similarity_score=round(hit.score, 4),
        )
        for hit in results
        if hit.payload
    ]
