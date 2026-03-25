from __future__ import annotations

from pydantic import BaseModel, Field


class SourceSnippet(BaseModel):
    source: str
    content_preview: str


class RAGQueryRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class RAGQueryResponse(BaseModel):
    question: str
    answer: str
    sources: list[SourceSnippet]
