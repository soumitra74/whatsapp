from __future__ import annotations

import os
from typing import Any, Sequence

from whatsapp_llm.common.types import Chunk

try:
    import chromadb
    from chromadb.config import Settings
except Exception as exc:  # pragma: no cover - optional dependency
    chromadb = None  # type: ignore


class ChromaVectorStore:
    """Chroma-backed VectorStore implementation."""

    def __init__(self, persist_dir: str | None = None, collection_name: str = "whatsapp_chunks"):
        if chromadb is None:
            raise RuntimeError("chromadb is not installed. Install with `pip install chromadb`")
        persist_dir = persist_dir or os.path.join("data", "processed", "vector_store", "chroma")
        self._client = chromadb.Client(Settings(chroma_db_impl="duckdb+parquet", persist_directory=persist_dir))
        self._col = self._client.get_or_create_collection(name=collection_name)

    def upsert(self, chunks: Sequence[Chunk], embeddings: Sequence[Sequence[float]]) -> None:
        ids = [c.id for c in chunks]
        docs = [c.text for c in chunks]
        metadatas = [c.metadata for c in chunks]
        self._col.upsert(ids=ids, documents=docs, metadatas=metadatas, embeddings=list(embeddings))

    def search(self, query_embedding: Sequence[float], *, k: int = 5, filters: dict[str, Any] | None = None) -> list[Chunk]:
        where = filters or {}
        res = self._col.query(query_embeddings=[list(query_embedding)], n_results=k, where=where)
        # res structure: dict with 'ids', 'documents', 'metadatas'
        ids = res.get("ids", [[]])[0]
        docs = res.get("documents", [[]])[0]
        metadatas = res.get("metadatas", [[]])[0]
        chunks: list[Chunk] = []
        for _id, doc, meta in zip(ids, docs, metadatas):
            chunks.append(Chunk(id=_id, text=doc, metadata=meta))
        return chunks

