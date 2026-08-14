#!/usr/bin/env python3
"""Build a RAG index from processed messages.jsonl.

Usage:
  python scripts/build_rag.py --backend chroma
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime
from pathlib import Path
from typing import List

from whatsapp_llm.common.paths import Paths
from whatsapp_llm.common.types import Message, Chunk
from whatsapp_llm.prepare.chunks import to_chunks


def _load_messages(path: Path) -> List[Message]:
    msgs: List[Message] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            obj = json.loads(line)
            ts = datetime.fromisoformat(obj["timestamp"])
            msgs.append(Message(chat_id=obj["chat_id"], timestamp=ts, speaker=obj.get("speaker", ""), text=obj.get("text", ""), media_path=obj.get("media_path"), export_id=obj.get("export_id")))
    return msgs


def main() -> int:
    p = Paths.discover()
    parser = argparse.ArgumentParser()
    parser.add_argument("--backend", choices=["chroma", "faiss"], default="chroma")
    parser.add_argument("--persist-dir", type=str, default=None)
    parser.add_argument("--model-id", type=str, default="all-MiniLM-L6-v2")
    args = parser.parse_args()

    messages_path = p.processed / "messages.jsonl"
    if not messages_path.exists():
        print(f"messages.jsonl not found at {messages_path}. Run `scripts/ingest.py --history` first.")
        return 2

    messages = _load_messages(messages_path)
    print(f"Loaded {len(messages)} messages")

    chunks = to_chunks(messages, options={"max_chars": 500, "max_lines": 6})
    chunks_dir = p.chunks
    chunks_dir.mkdir(parents=True, exist_ok=True)
    out_path = chunks_dir / "chunks.jsonl"
    with out_path.open("w", encoding="utf-8") as fh:
        for c in chunks:
            fh.write(json.dumps({"id": c.id, "text": c.text, "metadata": c.metadata}, ensure_ascii=False) + "\n")
    print(f"Wrote {len(chunks)} chunks -> {out_path}")

    # Lazy imports to keep startup fast when not used
    from whatsapp_llm.rag.embedder import SentenceTransformEmbedder

    embedder = SentenceTransformEmbedder(model_id=args.model_id)
    texts = [c.text for c in chunks]
    # embed in batches
    batch_size = 256
    embeddings = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        embeddings.extend(embedder.embed(batch))
        print(f"Embedded {i + len(batch)}/{len(texts)}")

    if args.backend == "chroma":
        from whatsapp_llm.rag.chroma_store import ChromaVectorStore

        store = ChromaVectorStore(persist_dir=args.persist_dir)
    else:
        from whatsapp_llm.rag.faiss_store import FaissVectorStore

        store = FaissVectorStore(persist_dir=args.persist_dir)

    store.upsert(chunks, embeddings)
    print(f"Upserted {len(chunks)} chunks into {args.backend} store (persist_dir={args.persist_dir})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

