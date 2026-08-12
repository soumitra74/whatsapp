"""Unit tests for WhatsApp export parsing (synthetic fixtures only)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest

from whatsapp_llm.ingest.filters import (
    filter_messages,
    is_english_enough,
    is_media_placeholder,
    is_oversized,
    normalize_message_text,
)
from whatsapp_llm.ingest.parser import parse_export


def test_parse_bracket_format_with_multiline(tmp_path: Path):
    chat = tmp_path / "buddies" / "exp1"
    chat.mkdir(parents=True)
    (chat / "_chat.txt").write_text(
        "\n".join(
            [
                "[06/05/20, 10:30:50 AM] Alice: Hello there",
                "[06/05/20, 10:31:00 AM] Bob: Line one",
                "Line two",
                "[06/05/20, 10:32:00 AM] Alice: Short ok",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    messages = parse_export(
        tmp_path / "buddies",
        apply_filters=False,
    )
    assert len(messages) == 3
    assert messages[0].chat_id == "buddies"
    assert messages[0].speaker == "Alice"
    assert messages[0].text == "Hello there"
    assert messages[1].text == "Line one\nLine two"
    assert messages[1].speaker == "Bob"
    assert isinstance(messages[0].timestamp, datetime)


def test_parse_android_colon_format(tmp_path: Path):
    chat = tmp_path / "buddies" / "exp2"
    chat.mkdir(parents=True)
    (chat / "_chat.txt").write_text(
        "11/03/16, 11:22:17 PM: Carol: First message\n"
        "11/03/16, 11:23:00 PM: Dave: Second\n",
        encoding="utf-8",
    )
    messages = parse_export(tmp_path / "buddies", apply_filters=False)
    assert [m.speaker for m in messages] == ["Carol", "Dave"]
    assert messages[0].text == "First message"


def test_filters_drop_non_english_and_large():
    assert is_english_enough("Hello world")
    assert not is_english_enough("আমি বাংলায় কথা বলি")
    assert not is_english_enough("यह हिन्दी है")
    assert is_oversized("x" * 501, max_chars=500, max_lines=6)
    assert is_oversized("a\nb\nc\nd\ne\nf\ng", max_chars=500, max_lines=6)
    assert not is_oversized("short\nmulti", max_chars=500, max_lines=6)


def test_parse_export_applies_filters(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("PREPROCESS_MAX_MESSAGE_CHARS", "50")
    monkeypatch.setenv("PREPROCESS_MAX_MESSAGE_LINES", "3")
    # Force reload of dotenv flag path — overrides come from env in load_config
    import whatsapp_llm.common.config as cfg

    cfg._ENV_LOADED = True

    chat = tmp_path / "buddies" / "exp1"
    chat.mkdir(parents=True)
    (chat / "_chat.txt").write_text(
        "\n".join(
            [
                "[06/05/20, 10:30:50 AM] Alice: Keep me",
                "[06/05/20, 10:31:00 AM] Bob: " + ("word " * 40),
                "[06/05/20, 10:32:00 AM] Carol: আমি বাংলা",
                "[06/05/20, 10:33:00 AM] Dave: also keep",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    messages = parse_export(
        tmp_path / "buddies",
        apply_filters=True,
        preprocess={
            "drop_non_english": True,
            "skip_large_messages": True,
            "max_message_chars": 50,
            "max_message_lines": 3,
        },
    )
    texts = [m.text for m in messages]
    assert "Keep me" in texts
    assert "also keep" in texts
    assert not any("বাংলা" in t for t in texts)
    assert not any(len(t) > 50 for t in texts)


def test_skips_system_encryption_notice(tmp_path: Path):
    chat = tmp_path / "buddies" / "exp1"
    chat.mkdir(parents=True)
    (chat / "_chat.txt").write_text(
        "[06/05/20, 10:30:50 AM] Group: Messages and calls are end-to-end encrypted. "
        "Only people in this chat can read, listen to, or share them.\n"
        "[06/05/20, 10:31:00 AM] Alice: Real message\n",
        encoding="utf-8",
    )
    messages = parse_export(tmp_path / "buddies", apply_filters=False)
    assert len(messages) == 1
    assert messages[0].text == "Real message"


def test_skips_deleted_and_edited_placeholders():
    from datetime import datetime

    from whatsapp_llm.common.types import Message

    base = dict(
        chat_id="buddies",
        timestamp=datetime(2020, 1, 1, 10, 0, 0),
        speaker="Alice",
        media_path=None,
        export_id="vs92",
    )
    messages = [
        Message(text="You deleted this message.", **base),
        Message(text="This message was deleted", **base),
        Message(text="This message was edited", **base),
        Message(text="Keep me <This message was edited>", **base),
        Message(text="Keep me too", **base),
    ]
    kept = filter_messages(
        messages,
        drop_non_english=False,
        skip_large_messages=False,
    )
    texts = [m.text for m in kept]
    assert texts == ["Keep me", "Keep me too"]


def test_normalize_strips_edited_suffix():
    assert (
        normalize_message_text("Hello there <This message was edited>")
        == "Hello there"
    )
    assert is_media_placeholder("You deleted this message.")
    assert is_media_placeholder("This message was deleted.")
    assert is_media_placeholder("This message was edited")
    assert not is_media_placeholder("Hello <This message was edited>")
