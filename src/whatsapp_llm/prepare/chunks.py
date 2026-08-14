"""Build RAG chunks from messages."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from whatsapp_llm.common.errors import NotImplementedStageError
from whatsapp_llm.common.types import Chunk, Message


def to_chunks(
    messages: Sequence[Message],
    *,
    options: dict[str, Any] | None = None,
) -> list[Chunk]:
    """Chunk messages for embedding and vector-store indexing.

    Not implemented in the blank scaffold.
    """
    # Simple greedy chunker:
    # - Group messages by chat_id (preserve order provided)
    # - Accumulate consecutive messages into a chunk until hitting
    #   max_chars or max_lines, then start a new chunk.
    max_chars = int(options.get("max_chars")) if options and options.get("max_chars") else 500
    max_lines = int(options.get("max_lines")) if options and options.get("max_lines") else 6

    chunks: list[Chunk] = []
    if not messages:
        return chunks

    # messages expected to be sorted by timestamp
    current_chat = None
    acc_lines = 0
    acc_chars = 0
    acc_texts: list[str] = []
    acc_start_ts = None
    acc_end_ts = None
    chunk_idx = 0

    def flush(chat_id: str) -> None:
        nonlocal acc_texts, acc_lines, acc_chars, acc_start_ts, acc_end_ts, chunk_idx
        if not acc_texts:
            return
        text = "\n".join(acc_texts).strip()
        if not text:
            acc_texts = []
            acc_lines = acc_chars = 0
            acc_start_ts = acc_end_ts = None
            return
        chunk_id = f"{chat_id}:{chunk_idx}"
        metadata = {"chat_id": chat_id, "start_ts": acc_start_ts, "end_ts": acc_end_ts}
        chunks.append(Chunk(id=chunk_id, text=text, metadata=metadata))
        chunk_idx += 1
        acc_texts = []
        acc_lines = 0
        acc_chars = 0
        acc_start_ts = acc_end_ts = None

    for msg in messages:
        chat_id = msg.chat_id
        if chat_id != current_chat:
            # flush previous chat accumulator
            if current_chat is not None:
                flush(current_chat)
                chunk_idx = 0
            current_chat = chat_id

        # normalize text
        text = (msg.text or "").strip()
        if not text:
            continue
        lines = text.count("\n") + 1
        length = len(text)

        # If single message itself exceeds limits, emit as its own chunk.
        if length > max_chars or lines > max_lines:
            # flush accumulator first
            flush(chat_id)
            metadata = {"chat_id": chat_id, "start_ts": msg.timestamp.isoformat(), "end_ts": msg.timestamp.isoformat()}
            chunks.append(Chunk(id=f"{chat_id}:{chunk_idx}", text=text, metadata=metadata))
            chunk_idx += 1
            continue

        # if adding this message would exceed limits, flush current accumulator
        if acc_texts and (acc_chars + length > max_chars or acc_lines + lines > max_lines):
            flush(chat_id)

        # start/append
        if not acc_texts:
            acc_start_ts = msg.timestamp.isoformat()
        acc_end_ts = msg.timestamp.isoformat()
        acc_texts.append(text)
        acc_lines += lines
        acc_chars += length

    # final flush
    if current_chat is not None:
        flush(current_chat)

    return chunks
