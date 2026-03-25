from __future__ import annotations

from pydantic import BaseModel

from backend.schemas.rag import SourceSnippet


class VoiceQueryResponse(BaseModel):
    transcribed_text: str
    answer: str
    sources: list[SourceSnippet]
