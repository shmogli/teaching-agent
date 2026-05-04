from pydantic import BaseModel

# ---------------------------------------------------------------------------
# STUB — replace with real Qdrant calls against settings.qdrant_paper_collection.
#
# Metadata per paper chunk: week_number, date, key_concepts, section,
# cross_references (to other papers), abstract snippet, authors, year, url.
# ---------------------------------------------------------------------------


class PaperResult(BaseModel):
    paper_id: str
    title: str
    authors: list[str]
    year: int
    url: str
    abstract_snippet: str
    key_concepts: list[str]
    week_number: int | None       # week it was assigned, if applicable
    cross_references: list[str]   # other paper IDs cited in this paper
    similarity_score: float


_MOCK_PAPER = PaperResult(
    paper_id="chen2020simclr",
    title="A Simple Framework for Contrastive Learning of Visual Representations",
    authors=["Ting Chen", "Simon Kornblith", "Mohammad Norouzi", "Geoffrey Hinton"],
    year=2020,
    url="https://arxiv.org/abs/2002.05709",
    abstract_snippet=(
        "This paper presents SimCLR, a simple framework for contrastive learning. "
        "We show that composition of data augmentations, a learnable nonlinear projection, "
        "and contrastive loss are key to learning good representations."
    ),
    key_concepts=["contrastive learning", "data augmentation", "representation learning"],
    week_number=5,
    cross_references=["he2020moco", "oord2018cpc"],
    similarity_score=0.94,
)


def retrieve_papers(
    query: str,
    week_number: int | None = None,
    top_k: int = 5,
) -> list[PaperResult]:
    return [_MOCK_PAPER]
