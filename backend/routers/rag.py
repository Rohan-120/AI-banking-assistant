from __future__ import annotations

from fastapi import APIRouter

from backend.schemas.rag import RAGQueryRequest, RAGQueryResponse
from backend.services.rag_service import rag_service


router = APIRouter(tags=["RAG"])


@router.post("/ask", response_model=RAGQueryResponse)
def ask_question(payload: RAGQueryRequest) -> RAGQueryResponse:
    answer, sources = rag_service.ask(payload.question)
    return RAGQueryResponse(question=payload.question, answer=answer, sources=sources)
