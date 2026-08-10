"""Abstract embedder and vector-store protocols (backend TBD)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Protocol, runtime_checkable

from whatsapp_llm.common.types import Chunk


@runtime_checkable
class Embedder(Protocol):
    """Embed text into dense vectors."""

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        """Return one embedding vector per input text."""
        ...


@runtime_checkable
class VectorStore(Protocol):
    """Persist and search embedded chunks."""

    def upsert(self, chunks: Sequence[Chunk], embeddings: Sequence[Sequence[float]]) -> None:
        """Insert or update chunks with their embeddings."""
        ...

    def search(
        self,
        query_embedding: Sequence[float],
        *,
        k: int = 5,
        filters: dict[str, Any] | None = None,
    ) -> list[Chunk]:
        """Return top-k chunks nearest to the query embedding."""
        ...
