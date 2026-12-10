from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class RetrieveRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=512)
    top_k: int = Field(5, ge=1, le=50)
    filters: dict[str, str | list[str]] = Field(default_factory=dict)
    method: Literal["semantic", "keyword", "hybrid"] = "hybrid"
    use_query_rewriting: bool = False
    use_reranking: bool = False


class EvidenceItem(BaseModel):
    rank: int
    chunk_id: str
    document_id: str
    title: str | None
    section: str
    section_path: list[str]
    section_key: str
    page: int | None
    char_start: int
    char_end: int
    text: str
    source_uri: str
    product: str | None
    document_version: str | None
    document_updated_at: str | None
    index_generation: int | None = None
    score: float
    retrieval_method: str
    reranked: bool


class RetrieveResponse(BaseModel):
    request_id: str
    query: str
    results: list[EvidenceItem]
    retrieval: dict
    latency_ms: dict[str, float]


class IngestRequest(BaseModel):
    document_ids: list[str] | None = Field(None, description="Limit to these approved sources; default all")
    full_rebuild: bool = False


class JobAccepted(BaseModel):
    job_id: str
    status: str


class EvaluateRequest(BaseModel):
    config: Literal["semantic", "keyword", "hybrid", "hybrid+rewrite", "hybrid+rerank",
                    "hybrid+rewrite+rerank"] = "hybrid+rerank"
    split: Literal["dev", "test"] = "test"
