"""Tests for style SFT example preparation."""

from __future__ import annotations

from datetime import datetime, timezone

from whatsapp_llm.common.types import Message
from whatsapp_llm.prepare.sft import to_sft_examples


def _msg(
    speaker: str,
    text: str,
    *,
    chat_id: str = "buddies",
    export_id: str = "vs92",
    minute: int = 0,
) -> Message:
    return Message(
        chat_id=chat_id,
        timestamp=datetime(2020, 1, 1, 12, minute, tzinfo=timezone.utc),
        speaker=speaker,
        text=text,
        export_id=export_id,
    )


def test_to_sft_examples_builds_pairs_for_me_only():
    messages = [
        _msg("Alice", "hey", minute=1),
        _msg("Bob", "what's up", minute=2),
        _msg("Soumitra Ghosh", "all good", minute=3),
        _msg("Alice", "cool", minute=4),
        _msg("Soumitra Ghosh", "ttyl", minute=5),
    ]
    examples = to_sft_examples(
        messages,
        speakers={"me": ["Soumitra Ghosh"]},
        chats_config={"chats": {"buddies": {"label": "Buddies", "train": True}}},
        context_turns=4,
    )
    assert len(examples) == 2
    assert examples[0].completion == "all good"
    assert "Group: Buddies" in examples[0].prompt
    assert "Room: vs92" in examples[0].prompt
    assert "Alice: hey" in examples[0].prompt
    assert "Bob: what's up" in examples[0].prompt
    assert "all good" not in examples[0].prompt  # completion not in prompt
    assert examples[0].metadata["chat_id"] == "buddies"
    assert examples[0].metadata["export_id"] == "vs92"
    assert examples[1].completion == "ttyl"


def test_to_sft_examples_scopes_context_per_export():
    messages = [
        _msg("Alice", "from a", export_id="a", minute=1),
        _msg("Soumitra Ghosh", "reply a", export_id="a", minute=2),
        _msg("Bob", "from b", export_id="b", minute=3),
        _msg("Soumitra Ghosh", "reply b", export_id="b", minute=4),
    ]
    examples = to_sft_examples(
        messages,
        speakers={"me": ["Soumitra Ghosh"]},
        chats_config={"chats": {"buddies": {"label": "Buddies", "train": True}}},
        context_turns=8,
    )
    assert len(examples) == 2
    assert "from a" in examples[0].prompt
    assert "from b" not in examples[0].prompt
    assert "from b" in examples[1].prompt
    assert "from a" not in examples[1].prompt


def test_skips_me_message_without_prior_context():
    messages = [_msg("Soumitra Ghosh", "lonely first")]
    examples = to_sft_examples(
        messages,
        speakers={"me": ["Soumitra Ghosh"]},
        context_turns=4,
    )
    assert examples == []


def test_skips_media_placeholder_completions():
    messages = [
        _msg("Alice", "see this", minute=1),
        _msg("Soumitra Ghosh", "image omitted", minute=2),
        _msg("Alice", "ok", minute=3),
        _msg("Soumitra Ghosh", "real reply", minute=4),
    ]
    examples = to_sft_examples(
        messages,
        speakers={"me": ["Soumitra Ghosh"]},
        context_turns=4,
    )
    assert len(examples) == 1
    assert examples[0].completion == "real reply"


def test_to_sft_examples_only_uses_train_chats():
    messages = [
        _msg("Alice", "buddies hi", chat_id="buddies", minute=1),
        _msg("Soumitra Ghosh", "buddies reply", chat_id="buddies", minute=2),
        _msg("Bob", "friends hi", chat_id="friends", export_id="bira", minute=3),
        _msg("Soumitra Ghosh", "friends reply", chat_id="friends", export_id="bira", minute=4),
    ]
    examples = to_sft_examples(
        messages,
        speakers={"me": ["Soumitra Ghosh"]},
        chats_config={
            "chats": {
                "buddies": {"label": "Buddies", "train": True},
                "friends": {"label": "Friends", "train": False},
            }
        },
        context_turns=4,
    )
    assert len(examples) == 1
    assert examples[0].completion == "buddies reply"
    assert examples[0].metadata["chat_id"] == "buddies"
