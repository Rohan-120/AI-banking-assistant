from __future__ import annotations

from pathlib import Path

from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings

from backend.core.config import Settings
from backend.rag.loader import load_banking_documents


def _get_embeddings(model_name: str) -> HuggingFaceEmbeddings:
    return HuggingFaceEmbeddings(
        model_name=model_name,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


def load_or_create_vector_store(settings: Settings, force_rebuild: bool = False) -> FAISS:
    index_path: Path = settings.rag_index_path
    index_path.mkdir(parents=True, exist_ok=True)
    embeddings = _get_embeddings(settings.rag_embedding_model)

    index_file = index_path / "index.faiss"
    metadata_file = index_path / "index.pkl"

    if not force_rebuild and index_file.exists() and metadata_file.exists():
        return FAISS.load_local(
            str(index_path),
            embeddings,
            allow_dangerous_deserialization=True,
        )

    documents = load_banking_documents(
        docs_path=settings.rag_docs_path,
        chunk_size=settings.rag_chunk_size,
        chunk_overlap=settings.rag_chunk_overlap,
    )
    vector_store = FAISS.from_documents(documents, embeddings)
    vector_store.save_local(str(index_path))
    return vector_store
