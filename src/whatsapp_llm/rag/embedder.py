from __future__ import annotations

from typing import Sequence

from sentence_transformers import SentenceTransformer


class SentenceTransformEmbedder:
    """Embedder wrapper around sentence-transformers."""

    def __init__(self, model_id: str = "all-MiniLM-L6-v2"):
        self.model_id = model_id
        self._model = SentenceTransformer(model_id)

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        arr = self._model.encode(list(texts), show_progress_bar=False)
        # convert to nested lists for JSON-serializable common shape
        return [list(map(float, v)) for v in arr]

