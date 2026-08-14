"""Tests for corpus JSONL partitioning."""

from __future__ import annotations

from datetime import datetime

from whatsapp_llm.common.config import history_chat_ids, rag_chat_ids, training_chat_ids
from whatsapp_llm.common.messages_io import build_corpus_files
from whatsapp_llm.common.types import Message


def _msg(chat_id: str, export_id: str, minute: int, text: str = "hi") -> Message:
    return Message(
        chat_id=chat_id,
        export_id=export_id,
        timestamp=datetime(2020, 1, 1, 10, minute),
        speaker="Me",
        text=text,
    )


def test_build_corpus_files_splits_and_sorts():
    chats = {
        "chats": {
            "buddies": {"label": "Buddies", "train": True, "history": True},
            "friends": {"label": "Friends", "train": False, "history": True},
        }
    }
    messages = [
        _msg("friends", "bira", 2, "friends later"),
        _msg("buddies", "vs92", 0, "buddies first"),
        _msg("buddies", "ndp", 1, "buddies second room"),
    ]

    history_rows, rag_rows, train_rows = build_corpus_files(
        messages,
        chats_config=chats,
        history_ids=history_chat_ids(chats),
        rag_ids=rag_chat_ids(chats),
        train_ids=training_chat_ids(chats),
    )

    assert [r["text"] for r in history_rows] == [
        "buddies first",
        "buddies second room",
        "friends later",
    ]
    assert [r["export_id"] for r in rag_rows] == ["ndp", "vs92", "bira"]
    assert len(train_rows) == 2
    assert all(r["parent_label"] == "Buddies" for r in train_rows)
    assert {r["export_id"] for r in train_rows} == {"vs92", "ndp"}
