from src.agent.models.output_contract import LectureChunk, LectureChunkResult

# ---------------------------------------------------------------------------
# STUB — replace body with real Qdrant calls once the vector store is populated.
#
# Real implementation will:
#   client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key)
#   results = client.search(
#       collection_name=settings.qdrant_lecture_collection,
#       query_vector=embed(query),
#       query_filter=build_filter(depth_level, week_number, topic),
#       limit=top_k,
#       with_payload=True,
#   )
# ---------------------------------------------------------------------------

_MOCK_CHUNK = LectureChunk(
    chunk_id="mock-chunk-001",
    course_name="AI Agents Bootcamp",
    youtube_link="https://youtu.be/0CsfUgSDd2A",
    week_number=5,
    video_number=1,
    date="042526",
    day="Monday",
    video_type="Main Lecture",
    speaker="Asif Qamar",
    transcribed_text=(
        "Contrastive learning teaches the model to pull similar examples together "
        "and push dissimilar examples apart in embedding space. The key loss function "
        "is the InfoNCE loss, which treats one positive pair against many negatives."
    ),
    start_time="12:34",
    end_time="17:02",
    section="Representation Learning",
    key_concepts=["contrastive learning", "InfoNCE loss", "embedding space"],
    topics=["representation learning", "self-supervised learning"],
    prerequisite_concepts=["dot product similarity", "softmax"],
    depth_level="intermediate",
    associated_equations=["L = -log(exp(sim(z_i, z_j)/τ) / Σ exp(sim(z_i, z_k)/τ))"],
    related_topics=["metric learning", "SimCLR", "MoCo"],
    research_papers=["chen2020simclr", "he2020moco"],
    book_names=[],
    references_to_code=["week5/notebooks/contrastive_loss.ipynb"],
)


def retrieve(
    query: str,
    depth_level: str | None = None,
    week_number: int | None = None,
    topic: str | None = None,
    top_k: int = 5,
) -> list[LectureChunkResult]:
    return [LectureChunkResult(chunk=_MOCK_CHUNK, similarity_score=0.91)]
