from __future__ import annotations

import os
import pickle
from typing import Any, Sequence

import numpy as np

try:
    import faiss
except Exception:  # pragma: no cover - optional dependency
    faiss = None  # type: ignore

from whatsapp_llm.common.types import Chunk


class FaissVectorStore:
    """Simple FAISS-backed vector store with on-disk persistence."""

    def __init__(self, persist_dir: str | None = None):
        self.persist_dir = persist_dir or os.path.join("data", "processed", "vector_store", "faiss")
        os.makedirs(self.persist_dir, exist_ok=True)
        self._meta_path = os.path.join(self.persist_dir, "meta.pkl")
        self._vec_path = os.path.join(self.persist_dir, "vectors.npy")

        self._ids: list[str] = []
        self._metadatas: list[dict[str, Any]] = []
        self._vectors: np.ndarray | None = None
        self._index = None

        self._load()

    def _load(self) -> None:
        if os.path.exists(self._meta_path):
            with open(self._meta_path, "rb") as fh:
                meta = pickle.load(fh)
                self._ids = meta.get("ids", [])
                self._metadatas = meta.get("metadatas", [])
        if os.path.exists(self._vec_path):
            self._vectors = np.load(self._vec_path)
            self._build_index()

    def _build_index(self) -> None:
        if self._vectors is None:
            self._index = None
            return
        d = self._vectors.shape[1]
        if faiss is None:
            # fallback to brute-force numpy search (no faiss index)
            self._index = None
            return
        idx = faiss.IndexFlatIP(d)
        # normalize vectors for cosine similarity via inner product
        faiss.normalize_L2(self._vectors)
        idx.add(self._vectors)
        self._index = idx

    def _persist(self) -> None:
        with open(self._meta_path, "wb") as fh:
            pickle.dump({"ids": self._ids, "metadatas": self._metadatas}, fh)
        if self._vectors is not None:
            np.save(self._vec_path, self._vectors)

    def clear(self) -> None:
        """Remove all vectors and on-disk index files."""
        self._ids = []
        self._metadatas = []
        self._vectors = None
        self._index = None
        for path in (self._meta_path, self._vec_path):
            if os.path.exists(path):
                os.remove(path)

    def upsert(self, chunks: Sequence[Chunk], embeddings: Sequence[Sequence[float]]) -> None:
        embs = np.array(embeddings, dtype=np.float32)
        # normalize
        norms = np.linalg.norm(embs, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        embs = embs / norms

        if self._vectors is None:
            self._vectors = embs
        else:
            self._vectors = np.vstack([self._vectors, embs])

        for c in chunks:
            self._ids.append(c.id)
            self._metadatas.append(c.metadata)

        self._build_index()
        self._persist()

    def search(self, query_embedding: Sequence[float], *, k: int = 5, filters: dict[str, Any] | None = None) -> list[Chunk]:
        q = np.array(query_embedding, dtype=np.float32)
        norm = np.linalg.norm(q)
        if norm == 0:
            norm = 1.0
        q = q / norm

        if self._index is not None:
            D, I = self._index.search(q.reshape(1, -1), k)
            idxs = I[0].tolist()
        else:
            # brute-force
            if self._vectors is None:
                return []
            sims = self._vectors.dot(q)
            idxs = list(np.argsort(-sims)[:k])

        results: list[Chunk] = []
        for i in idxs:
            if i >= len(self._ids):
                continue
            meta = self._metadatas[i]
            # apply simple filters (equality) if provided
            if filters:
                ok = True
                for fk, fv in filters.items():
                    if meta.get(fk) != fv:
                        ok = False
                        break
                if not ok:
                    continue
            cid = self._ids[i]
            text = None
            # FAISS store does not persist full text; include id and metadata only.
            results.append(Chunk(id=cid, text="", metadata=meta))
        return results

