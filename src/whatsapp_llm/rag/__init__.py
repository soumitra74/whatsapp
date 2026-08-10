"""RAG interfaces (no concrete vector store in the blank scaffold)."""

from whatsapp_llm.rag.protocols import Embedder, VectorStore

__all__ = ["Embedder", "VectorStore"]
