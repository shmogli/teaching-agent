from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class _CamelModel(BaseModel):
    """Base model that serializes to camelCase JSON to match the frontend types.ts."""
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


# ---------------------------------------------------------------------------
# Citations
# ---------------------------------------------------------------------------

CitationKind = Literal["lecture", "paper", "web", "general_knowledge"]


class Citation(_CamelModel):
    id: str
    title: str
    kind: CitationKind
    url: str
    locator: str | None = None  # e.g. "12:34" for a lecture timestamp


# ---------------------------------------------------------------------------
# Response sections
# ---------------------------------------------------------------------------

class ResponseSection(_CamelModel):
    id: str
    heading: str
    content: str


# ---------------------------------------------------------------------------
# Visualizations — mirrors ConceptMap / BlockDiagram in types.ts
# ---------------------------------------------------------------------------

class DiagramNode(_CamelModel):
    id: str
    label: str


class DiagramEdge(_CamelModel):
    # Manual aliases keep the JSON keys as "from"/"to" to match types.ts,
    # overriding the camelCase generator for these two fields.
    from_node: str = Field(alias="from")
    to_node: str = Field(alias="to")
    label: str | None = None


class ConceptMap(_CamelModel):
    kind: Literal["concept_map"] = "concept_map"
    title: str
    nodes: list[DiagramNode]
    edges: list[DiagramEdge]


class BlockDiagramBlock(_CamelModel):
    id: str
    title: str
    bullets: list[str] | None = None


class BlockDiagram(_CamelModel):
    kind: Literal["block_diagram"] = "block_diagram"
    title: str
    blocks: list[BlockDiagramBlock]
    connections: list[dict]  # {from, to, label?}


class ReactVisualization(_CamelModel):
    kind: Literal["react"] = "react"
    title: str
    react_code: str


Visualization = ConceptMap | BlockDiagram | ReactVisualization


# ---------------------------------------------------------------------------
# 7-part output contract
# ---------------------------------------------------------------------------

class AgentOutput(_CamelModel):
    """
    Every Teaching Agent response follows this structure (non-negotiable).

    1. keywords        — 3-5 key concepts addressed
    2. visualization   — concept map or block diagram from figure_generator
    3. sections        — detailed answer with clear headers
    4. citations       — grounded lecture + paper citations with timestamps
    5. general_knowledge_flag — explicit flag when drawing outside course material
    6. follow_up_questions — exactly 3 suggested next questions
    7. go_deeper       — advanced papers / proofs / implementation links
    """

    contract_version: Literal["1.0"] = "1.0"
    keywords: list[str] = Field(default_factory=list, max_length=5)
    summary: str | None = None
    visualizations: list[Visualization] | None = None
    sections: list[ResponseSection] = Field(default_factory=list)
    citations: list[Citation] | None = None
    general_knowledge_flag: str | bool | None = None  # populated when answer draws outside course
    follow_up_questions: list[str] | None = None
    go_deeper: list[str] | None = None  # links to papers, proofs, notebooks


# ---------------------------------------------------------------------------
# Lecture chunk — mirrors the Qdrant payload for lecture_retriever
# ---------------------------------------------------------------------------

VideoType = Literal["Main Lecture", "Lab", "Weekly Summary"]
DepthLevel = Literal["intro", "intermediate", "advanced"]


class LectureChunk(_CamelModel):
    chunk_id: str
    course_name: str
    youtube_link: str
    week_number: int
    video_number: int
    date: str                        # MMDDYY
    day: str
    video_type: VideoType
    speaker: str
    transcribed_text: str
    start_time: str                  # e.g. "12:34"
    end_time: str
    section: str
    key_concepts: list[str]
    topics: list[str]
    prerequisite_concepts: list[str]
    depth_level: DepthLevel
    associated_equations: list[str]
    related_topics: list[str]
    research_papers: list[str]       # cross-refs to paper corpus
    book_names: list[str]
    references_to_code: list[str]


class LectureChunkResult(_CamelModel):
    chunk: LectureChunk
    similarity_score: float


# ---------------------------------------------------------------------------
# Chat turn (mirrors types.ts ChatTurn)
# ---------------------------------------------------------------------------

class ChatTurn(_CamelModel):
    id: str
    created_at: int
    user_query: str
    agent_output: AgentOutput
