from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from web.app import app

client = TestClient(app)


def test_meta_returns_styles_and_moods(tmp_path: Path, monkeypatch):
    chats = tmp_path / "chats.yaml"
    chats.write_text(
        "chats:\n  buddies:\n    label: Buddies\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("CHATS_CONFIG_PATH", str(chats))
    r = client.get("/api/meta")
    assert r.status_code == 200
    data = r.json()
    assert any(s["id"] == "buddies" for s in data["styles"])
    assert "funny" in data["moods"]


def test_chat_calls_generate(monkeypatch):
    monkeypatch.setenv("OLLAMA_MODEL", "style-lora")
    with patch("web.app.generate", return_value="yo") as mock_gen:
        r = client.post(
            "/api/chat",
            json={
                "chat_text": "hello",
                "style_id": "buddies",
                "mood": "neutral",
                "extra_context": "",
            },
        )
    assert r.status_code == 200
    assert r.json()["reply"] == "yo"
    mock_gen.assert_called_once()


def test_chat_rejects_empty_text(monkeypatch):
    monkeypatch.setenv("OLLAMA_MODEL", "style-lora")
    r = client.post(
        "/api/chat",
        json={
            "chat_text": "  ",
            "style_id": "buddies",
            "mood": "neutral",
            "extra_context": "",
        },
    )
    assert r.status_code == 422


def test_index_ok():
    r = client.get("/")
    assert r.status_code == 200
    assert "Style playground" in r.text
