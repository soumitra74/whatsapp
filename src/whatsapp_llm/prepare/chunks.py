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

    # Process one chat room at a time; callers should sort by (chat_id, export_id, timestamp).
    current_room: tuple[str, str] | None = None
    acc_lines = 0
    acc_chars = 0
    acc_texts: list[str] = []
    acc_start_ts = None
    acc_end_ts = None
    chunk_idx_by_room: dict[tuple[str, str], int] = {}

    def next_chunk_id(chat_id: str, export_id: str) -> str:
        room_key = (chat_id, export_id)
        idx = chunk_idx_by_room.get(room_key, 0)
        chunk_idx_by_room[room_key] = idx + 1
        return f"{chat_id}/{export_id}:{idx}"

    def flush(chat_id: str, export_id: str) -> None:
        nonlocal acc_texts, acc_lines, acc_chars, acc_start_ts, acc_end_ts
        if not acc_texts:
            return
        text = "\n".join(acc_texts).strip()
        if not text:
            acc_texts = []
            acc_lines = acc_chars = 0
            acc_start_ts = acc_end_ts = None
            return
        metadata = {
            "chat_id": chat_id,
            "export_id": export_id,
            "start_ts": acc_start_ts,
            "end_ts": acc_end_ts,
        }
        chunks.append(Chunk(id=next_chunk_id(chat_id, export_id), text=text, metadata=metadata))
        acc_texts = []
        acc_lines = 0
        acc_chars = 0
        acc_start_ts = acc_end_ts = None

    for msg in messages:
        chat_id = msg.chat_id
        export_id = msg.export_id or "(direct)"
        room_key = (chat_id, export_id)
        if room_key != current_room:
            if current_room is not None:
                flush(current_room[0], current_room[1])
            current_room = room_key

        # normalize text and prefix with speaker (matches SFT context format)
        text = (msg.text or "").strip()
        if not text:
            continue
        line = f"{msg.speaker}: {text}"
        lines = line.count("\n") + 1
        length = len(line)

        # If single message itself exceeds limits, emit as its own chunk.
        if length > max_chars or lines > max_lines:
            flush(chat_id, export_id)
            metadata = {
                "chat_id": chat_id,
                "export_id": export_id,
                "start_ts": msg.timestamp.isoformat(),
                "end_ts": msg.timestamp.isoformat(),
            }
            chunks.append(Chunk(id=next_chunk_id(chat_id, export_id), text=line, metadata=metadata))
            continue

        if acc_texts and (acc_chars + length > max_chars or acc_lines + lines > max_lines):
            flush(chat_id, export_id)

        # start/append
        if not acc_texts:
            acc_start_ts = msg.timestamp.isoformat()
        acc_end_ts = msg.timestamp.isoformat()
        acc_texts.append(line)
        acc_lines += lines
        acc_chars += length

    # final flush
    if current_room is not None:
        flush(current_room[0], current_room[1])

    return chunks
