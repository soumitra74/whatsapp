"""Serialize and load processed message JSONL artifacts."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from whatsapp_llm.common.config import RoomInfo, resolve_room
from whatsapp_llm.common.types import Message


def _base_row(msg: Message) -> dict[str, Any]:
    row: dict[str, Any] = {
        "chat_id": msg.chat_id,
        "export_id": msg.export_id,
        "timestamp": msg.timestamp.isoformat(),
        "speaker": msg.speaker,
        "text": msg.text,
        "media_path": msg.media_path,
    }
    return row


def message_to_history_row(msg: Message) -> dict[str, Any]:
    return _base_row(msg)


def message_to_rag_row(msg: Message, room: RoomInfo) -> dict[str, Any]:
    row = _base_row(msg)
    row["room_id"] = room.export_id
    row["parent_label"] = room.parent_label
    row["room_label"] = room.room_label
    if room.subgroup_id:
        row["subgroup_id"] = room.subgroup_id
    return row


def message_to_train_row(msg: Message, room: RoomInfo) -> dict[str, Any]:
    row = message_to_rag_row(msg, room)
    if room.style_hint:
        row["style_hint"] = room.style_hint
    return row


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def load_messages(path: Path | str) -> list[Message]:
    messages: list[Message] = []
    with Path(path).open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            messages.append(_row_to_message(row))
    return messages


def load_train_messages(path: Path | str) -> list[tuple[Message, RoomInfo]]:
    """Load train JSONL rows as messages with resolved room metadata."""
    items: list[tuple[Message, RoomInfo]] = []
    with Path(path).open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            msg = _row_to_message(row)
            export_id = msg.export_id or "(direct)"
            room = RoomInfo(
                chat_id=msg.chat_id,
                export_id=export_id,
                parent_label=str(row.get("parent_label") or msg.chat_id),
                room_label=str(row.get("room_label") or export_id),
                subgroup_id=row.get("subgroup_id"),
                style_hint=row.get("style_hint"),
            )
            items.append((msg, room))
    return items


def _row_to_message(row: dict[str, Any]) -> Message:
    return Message(
        chat_id=str(row["chat_id"]),
        timestamp=datetime.fromisoformat(str(row["timestamp"])),
        speaker=str(row.get("speaker") or ""),
        text=str(row.get("text") or ""),
        media_path=row.get("media_path"),
        export_id=row.get("export_id"),
    )


def build_corpus_files(
    messages: list[Message],
    *,
    chats_config: dict[str, Any] | None,
    history_ids: set[str],
    rag_ids: set[str],
    train_ids: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Partition parsed messages into history / RAG / train JSONL row lists."""
    history_rows: list[dict[str, Any]] = []
    rag_rows: list[dict[str, Any]] = []
    train_rows: list[dict[str, Any]] = []

    for msg in messages:
        chat_id = msg.chat_id
        room = resolve_room(chat_id, msg.export_id, chats_config)
        if chat_id in history_ids:
            history_rows.append(message_to_history_row(msg))
        if chat_id in rag_ids:
            rag_rows.append(message_to_rag_row(msg, room))
        if chat_id in train_ids:
            train_rows.append(message_to_train_row(msg, room))

    history_rows.sort(
        key=lambda r: (
            r["timestamp"],
            r["chat_id"],
            r.get("export_id") or "",
            r["speaker"],
        )
    )
    room_sort = lambda r: (
        r["chat_id"],
        r.get("export_id") or "",
        r["timestamp"],
        r["speaker"],
    )
    rag_rows.sort(key=room_sort)
    train_rows.sort(key=room_sort)
    return history_rows, rag_rows, train_rows
