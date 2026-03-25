from __future__ import annotations

from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


SUPPORTED_EXTENSIONS = {".txt", ".md", ".pdf"}


def load_banking_documents(
    docs_path: Path,
    chunk_size: int,
    chunk_overlap: int,
) -> list[Document]:
    if not docs_path.exists():
        raise FileNotFoundError(f"RAG document directory not found: {docs_path}")

    raw_documents: list[Document] = []
    for path in sorted(docs_path.rglob("*")):
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue
        if path.suffix.lower() == ".pdf":
            raw_documents.extend(PyPDFLoader(str(path)).load())
        else:
            raw_documents.extend(TextLoader(str(path), encoding="utf-8").load())

    if not raw_documents:
        raise ValueError(f"No supported documents found in {docs_path}.")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    chunks = splitter.split_documents(raw_documents)
    for chunk in chunks:
        source = chunk.metadata.get("source", "unknown")
        chunk.metadata["source"] = Path(source).name
    return chunks
