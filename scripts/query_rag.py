#!/usr/bin/env python3
"""Query the RAG index and print top-k chunks.

Usage:
  python scripts/query_rag.py [--backend faiss|chroma] [--k 5] [--chat_id CHAT] "your query here"
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List

from whatsapp_llm.common.paths import Paths


def _load_chunks_map(path: Path) -> Dict[str, dict]:
    mapping: Dict[str, dict] = {}
    if not path.exists():
        return mapping
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            try:
                obj = json.loads(line)
            except Exception:
                continue
            if "id" in obj:
                mapping[obj["id"]] = obj
    return mapping


def main() -> int:
    p = Paths.discover()
    parser = argparse.ArgumentParser()
    parser.add_argument("--backend", choices=["faiss", "chroma"], default="faiss")
    parser.add_argument("--persist-dir", type=str, default=None)
    parser.add_argument("--model-id", type=str, default="all-MiniLM-L6-v2")
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--chat-id", type=str, default=None)
    parser.add_argument("query", nargs="+")
    args = parser.parse_args()

    query_text = " ".join(args.query).strip()
    if not query_text:
        print("empty query",)
        return 2

    # lazy imports
    from whatsapp_llm.rag.embedder import SentenceTransformEmbedder

    embedder = SentenceTransformEmbedder(model_id=args.model_id)
    q_emb = embedder.embed([query_text])[0]

    if args.backend == "chroma":
        from whatsapp_llm.rag.chroma_store import ChromaVectorStore

        store = ChromaVectorStore(persist_dir=args.persist_dir)
    else:
        from whatsapp_llm.rag.faiss_store import FaissVectorStore

        store = FaissVectorStore(persist_dir=args.persist_dir)

    filters = {"chat_id": args.chat_id} if args.chat_id else None
    hits = store.search(q_emb, k=args.k, filters=filters)

    # If store returns empty text (FAISS store may not persist full text), try loading chunks.jsonl
    chunks_map = _load_chunks_map(p.chunks / "chunks.jsonl")

    for i, h in enumerate(hits, start=1):
        text = h.text or (chunks_map.get(h.id) or {}).get("text") or ""
        meta = h.metadata or {}
        chat = meta.get("chat_id") or meta.get("chat") or "unknown"
        start_ts = meta.get("start_ts")
        end_ts = meta.get("end_ts")
        snippet = text.replace("\n", " ")[:400]
        print(f"{i}. id={h.id} chat={chat} start={start_ts} end={end_ts}")
        print(f"   {snippet}")
        print()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

