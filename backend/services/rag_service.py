from __future__ import annotations

import logging
import re
from collections import OrderedDict

from fastapi import HTTPException

from backend.core.config import get_settings
from backend.rag.vector_store import load_or_create_vector_store
from backend.schemas.rag import SourceSnippet


logger = logging.getLogger(__name__)


STOPWORDS = {
    "the",
    "is",
    "a",
    "an",
    "of",
    "what",
    "are",
    "for",
    "to",
    "and",
    "in",
    "on",
    "with",
    "please",
    "about",
    "explain",
    "tell",
    "me",
}


class BankingRAGService:
    """Document-grounded semantic search for banking policies."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.vector_store = None

    def initialize(self, force_rebuild: bool = False) -> None:
        self.vector_store = load_or_create_vector_store(self.settings, force_rebuild=force_rebuild)
        logger.info("RAG vector store initialized successfully.")

    def ask(self, question: str) -> tuple[str, list[SourceSnippet]]:
        if not question.strip():
            raise HTTPException(status_code=400, detail="Question cannot be empty.")

        if self.vector_store is None:
            try:
                self.initialize()
            except Exception as exc:
                logger.exception("RAG initialization failed.")
                raise HTTPException(
                    status_code=503,
                    detail=f"RAG system is unavailable: {exc}",
                ) from exc

        documents = self.vector_store.similarity_search(question, k=self.settings.rag_top_k)
        if not documents:
            return "I could not find relevant information in the stored banking documents.", []

        answer = self._build_grounded_answer(question, documents)
        sources = self._build_sources(documents)
        return answer, sources

    def _build_grounded_answer(self, question: str, documents: list) -> str:
        keywords = set(self._tokenize(question))
        ranked_sentences: list[tuple[int, str]] = []

        for document in documents:
            clean_content = document.page_content.replace("\n", " ").strip()
            sentences = re.split(r"(?<=[.!?])\s+", clean_content)
            for sentence in sentences:
                normalized = sentence.strip()
                if not normalized:
                    continue
                lowered = normalized.lower()
                score = sum(1 for keyword in keywords if keyword in lowered)
                if question.lower() in lowered:
                    score += 3
                if score > 0:
                    ranked_sentences.append((score, normalized))

        ranked_sentences.sort(key=lambda item: item[0], reverse=True)
        selected: list[str] = []
        seen: set[str] = set()
        for _, sentence in ranked_sentences:
            lowered = sentence.lower()
            if lowered in seen:
                continue
            seen.add(lowered)
            selected.append(sentence)
            if len(selected) == 3:
                break

        if not selected:
            selected = [document.page_content.replace("\n", " ").strip()[:260] for document in documents[:2]]

        response = " ".join(selected).strip()
        if len(response) > 900:
            response = f"{response[:897]}..."
        return f"Based on the indexed banking documents: {response}"

    def _build_sources(self, documents: list) -> list[SourceSnippet]:
        unique_sources: OrderedDict[tuple[str, str], SourceSnippet] = OrderedDict()
        for document in documents:
            source = document.metadata.get("source", "Unknown document")
            preview = document.page_content.replace("\n", " ").strip()
            preview = preview[:220] + ("..." if len(preview) > 220 else "")
            key = (source, preview)
            unique_sources[key] = SourceSnippet(source=source, content_preview=preview)
        return list(unique_sources.values())

    def _tokenize(self, text: str) -> list[str]:
        tokens = re.findall(r"[a-zA-Z]+", text.lower())
        return [token for token in tokens if token not in STOPWORDS and len(token) > 2]


rag_service = BankingRAGService()
