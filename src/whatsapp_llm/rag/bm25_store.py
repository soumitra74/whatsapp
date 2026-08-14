from __future__ import annotations

import os
import pickle
import re
from typing import Any, Sequence

from whatsapp_llm.common.types import Chunk

try:
    from rank_bm25 import BM25Okapi
except Exception:  # pragma: no cover - optional dependency
    BM25Okapi = None  # type: ignore


def tokenize(text: str) -> list[str]:
    """Simple word tokenizer for BM25 (lowercase alphanumeric tokens)."""
    return re.findall(r"\w+", text.lower())


class Bm25Store:
    """BM25 lexical index with on-disk persistence."""

    def __init__(self, persist_dir: str | None = None):
        if BM25Okapi is None:
            raise RuntimeError("rank_bm25 is not installed. Install with `pip install rank-bm25`")
        self.persist_dir = persist_dir or os.path.join("data", "processed", "vector_store", "bm25")
        os.makedirs(self.persist_dir, exist_ok=True)
        self._meta_path = os.path.join(self.persist_dir, "meta.pkl")

        self._ids: list[str] = []
        self._texts: list[str] = []
        self._metadatas: list[dict[str, Any]] = []
        self._index: BM25Okapi | None = None

        self._load()

    def _load(self) -> None:
        if not os.path.exists(self._meta_path):
            return
        with open(self._meta_path, "rb") as fh:
            meta = pickle.load(fh)
        self._ids = meta.get("ids", [])
        self._texts = meta.get("texts", [])
        self._metadatas = meta.get("metadatas", [])
        if self._texts:
            self._index = BM25Okapi([tokenize(t) for t in self._texts])

    def _persist(self) -> None:
        with open(self._meta_path, "wb") as fh:
            pickle.dump(
                {"ids": self._ids, "texts": self._texts, "metadatas": self._metadatas},
                fh,
            )

    def clear(self) -> None:
        """Remove all documents and on-disk index files."""
        self._ids = []
        self._texts = []
        self._metadatas = []
        self._index = None
        if os.path.exists(self._meta_path):
            os.remove(self._meta_path)

    def upsert(self, chunks: Sequence[Chunk]) -> None:
        for c in chunks:
            self._ids.append(c.id)
            self._texts.append(c.text)
            self._metadatas.append(c.metadata)
        self._index = BM25Okapi([tokenize(t) for t in self._texts])
        self._persist()

    def search(self, query: str, *, k: int = 5, filters: dict[str, Any] | None = None) -> list[Chunk]:
        if self._index is None or not self._ids:
            return []

        scores = self._index.get_scores(tokenize(query))
        ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)

        results: list[Chunk] = []
        for i in ranked:
            if scores[i] <= 0:
                continue
            meta = self._metadatas[i]
            if filters:
                if any(meta.get(fk) != fv for fk, fv in filters.items()):
                    continue
            results.append(Chunk(id=self._ids[i], text=self._texts[i], metadata=meta))
            if len(results) >= k:
                break
        return results
