"""Smoke tests for the blank scaffold."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest

from whatsapp_llm import __version__
from whatsapp_llm.common.config import (
    history_chat_ids,
    load_chats,
    load_config,
    load_speakers,
    training_chat_ids,
)
from whatsapp_llm.common.errors import NotImplementedStageError
from whatsapp_llm.common.paths import Paths
from whatsapp_llm.common.types import Message
from whatsapp_llm.infer import generate
from whatsapp_llm.ingest import discover_chat_exports
from whatsapp_llm.prepare import format_conditioned_prompt, to_chunks
from whatsapp_llm.prepare.prompting import resolve_chat_label
from whatsapp_llm.rag import Embedder, VectorStore
from whatsapp_llm.train import train

ROOT = Path(__file__).resolve().parents[1]


def test_package_version():
    assert __version__ == "0.1.0"


def test_load_config_reads_default_yaml():
    cfg = load_config(ROOT / "configs" / "default.yaml")
    assert "model" in cfg
    assert cfg["model"]["base_model_id"] == "unsloth/gemma-3-4b-it"
    assert cfg["rag"]["vector_store"]["backend"] == "TBD"
    assert cfg["style"]["conditioning"] == "prompt"
    assert "{chat_label}" in cfg["style"]["prompt_template"]
    assert cfg["preprocess"]["drop_non_english"] is True
    assert cfg["preprocess"]["skip_large_messages"] is True
    assert cfg["preprocess"]["max_message_chars"] == 500
    assert cfg["style"]["context_turns"] == 8


def test_load_speakers():
    speakers = load_speakers(ROOT / "configs" / "speakers.yaml")
    assert "me" in speakers
    assert "Soumitra Ghosh" in speakers["me"]


def test_load_chats_registry():
    chats = load_chats(ROOT / "configs" / "chats.yaml")
    assert "chats" in chats
    assert isinstance(chats["chats"], dict)
    assert "honey" not in chats["chats"]
    assert training_chat_ids(chats) == {"buddies"}
    assert history_chat_ids(chats) == {"buddies", "friends"}


def test_paths_from_root():
    paths = Paths.from_root(ROOT)
    assert paths.configs == ROOT / "configs"
    assert paths.raw == ROOT / "data" / "raw"
    assert paths.sft == ROOT / "data" / "processed" / "sft"


def test_resolve_chat_label_uses_registry_or_fallback():
    chats = {"chats": {"work-team": {"label": "Work team"}}}
    assert resolve_chat_label("work-team", chats) == "Work team"
    assert resolve_chat_label("unknown-group", chats) == "unknown-group"


def test_format_conditioned_prompt_includes_group_and_room():
    prompt = format_conditioned_prompt(
        chat_id="work-team",
        user_message="Can we ship Friday?",
        context="Alice: status?\nBob: almost done",
        chats_config={"chats": {"work-team": {"label": "Work team"}}},
        export_id="standup",
    )
    assert "Group: Work team" in prompt
    assert "Room: standup" in prompt
    assert "Can we ship Friday?" in prompt
    assert "Alice: status?" in prompt


def test_discover_chat_exports_finds_nested_chat_files(tmp_path: Path):
    chat_dir = tmp_path / "work-team"
    (chat_dir / "export-a").mkdir(parents=True)
    (chat_dir / "export-b").mkdir(parents=True)
    a = chat_dir / "export-a" / "_chat.txt"
    b = chat_dir / "export-b" / "_chat.txt"
    a.write_text("a", encoding="utf-8")
    b.write_text("b", encoding="utf-8")

    found = discover_chat_exports(chat_dir)
    assert found == sorted([a, b])


def test_discover_chat_exports_accepts_direct_chat_file(tmp_path: Path):
    chat_dir = tmp_path / "solo"
    chat_dir.mkdir()
    direct = chat_dir / "_chat.txt"
    direct.write_text("solo", encoding="utf-8")
    assert discover_chat_exports(chat_dir) == [direct]


def test_stubs_raise_not_implemented():
    assert to_chunks([]) == []
    with pytest.raises(NotImplementedStageError):
        train({"model": {"base_model_id": "TBD"}})


def test_generate_requires_ollama_model(monkeypatch):
    monkeypatch.delenv("OLLAMA_MODEL", raising=False)
    with pytest.raises(ValueError, match="OLLAMA_MODEL"):
        generate("hello", chat_id="work-team")


def test_rag_protocols_are_runtime_checkable():
    class DummyEmbedder:
        def embed(self, texts):
            return [[0.0] for _ in texts]

    class DummyStore:
        def upsert(self, chunks, embeddings):
            return None

        def search(self, query_embedding, *, k=5, filters=None):
            return []

    assert isinstance(DummyEmbedder(), Embedder)
    assert isinstance(DummyStore(), VectorStore)
    assert not isinstance(object(), Embedder)
    assert not isinstance(object(), VectorStore)


def test_message_supports_optional_media_path():
    msg = Message(
        chat_id="c1",
        timestamp=datetime.now(tz=timezone.utc),
        speaker="me",
        text="hi",
    )
    assert msg.media_path is None