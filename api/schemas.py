"""Pydantic schemas for the FastAPI backend."""

from typing import Any
from pydantic import BaseModel, Field


class DocumentOut(BaseModel):
    doc_id: str
    name: str
    pages: int
    chunks: int
    status: str = "indexed"


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    use_reranker: bool = True


class CitationOut(BaseModel):
    doc_id: str
    doc_name: str
    page: int
    chunk_id: str
    bboxes: list[dict[str, float]] = []
    passage: str


class EvalResultsResponse(BaseModel):
    has_results: bool
    baseline: dict[str, Any] | None = None
    reranked: dict[str, Any] | None = None
    failed_questions: list[dict[str, Any]] = []
