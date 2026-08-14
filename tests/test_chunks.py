from __future__ import annotations

from datetime import datetime, timezone

from whatsapp_llm.common.types import Message
from whatsapp_llm.prepare.chunks import to_chunks


def _msg(speaker: str, text: str, *, chat_id: str = "buddies") -> Message:
    return Message(
        chat_id=chat_id,
        timestamp=datetime(2020, 1, 1, 10, 0, tzinfo=timezone.utc),
        speaker=speaker,
        text=text,
    )


def test_to_chunks_prefixes_speaker_names():
    chunks = to_chunks(
        [
            _msg("Alice", "hello"),
            _msg("Bob", "hi there"),
        ],
        options={"max_chars": 500, "max_lines": 6},
    )
    assert len(chunks) == 1
    assert chunks[0].text == "Alice: hello\nBob: hi there"


def test_to_chunks_unique_ids_when_rooms_interleave():
    t1 = datetime(2020, 1, 1, 10, 0, tzinfo=timezone.utc)
    t2 = datetime(2020, 1, 1, 11, 0, tzinfo=timezone.utc)
    chunks = to_chunks(
        [
            Message(chat_id="buddies", timestamp=t1, speaker="A", text="one", export_id="vs92"),
            Message(chat_id="friends", timestamp=t2, speaker="B", text="two", export_id="bira"),
            Message(chat_id="buddies", timestamp=t2, speaker="A", text="three", export_id="vs92"),
        ],
    )
    ids = [c.id for c in chunks]
    assert ids == ["buddies/vs92:0", "friends/bira:0", "buddies/vs92:1"]
    assert len(ids) == len(set(ids))
