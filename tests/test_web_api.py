from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from web.app import app

client = TestClient(app)


def test_meta_returns_styles_and_moods(tmp_path: Path, monkeypatch):
    chats = tmp_path / "chats.yaml"
    chats.write_text(
        "chats:\n  buddies:\n    label: Buddies\n    train: true\n",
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
    assert "playground" in r.text.lower()
    assert 'href="/history"' in r.text


def test_history_pages_ok():
    assert client.get("/history").status_code == 200
    assert client.get("/history/2020-01-01").status_code == 200


def test_nav_has_search_form():
    for path in ("/", "/history", "/history/2020-01-01", "/search"):
        r = client.get(path)
        assert r.status_code == 200, path
        assert 'action="/search"' in r.text
        assert 'name="q"' in r.text
        assert 'aria-label="Clear search"' in r.text
        assert "/static/nav_search.js" in r.text


def test_search_page_prefills_query():
    r = client.get("/search", params={"q": "bengal milk"})
    assert r.status_code == 200
    assert 'value="bengal milk"' in r.text


def test_history_day_exposes_highlight_query():
    r = client.get("/history/2020-01-01", params={"q": "Koramangala"})
    assert r.status_code == 200
    assert "__HIGHLIGHT_QUERY__" in r.text
    assert "Koramangala" in r.text


def test_history_calendar_and_day_api(tmp_path: Path, monkeypatch):
    from web.history_store import reset_history_store

    messages = tmp_path / "messages.jsonl"
    messages.write_text(
        "\n".join(
            [
                '{"chat_id":"buddies","timestamp":"2020-01-01T10:00:00","speaker":"Me","text":"hi"}',
                '{"chat_id":"buddies","timestamp":"2020-01-01T11:00:00","speaker":"Other","text":"hey"}',
                '{"chat_id":"buddies","timestamp":"2020-01-02T09:00:00","speaker":"Me","text":"later"}',
            ]
        ),
        encoding="utf-8",
    )
    speakers = tmp_path / "speakers.yaml"
    speakers.write_text("me:\n  - Me\n", encoding="utf-8")
    chats = tmp_path / "chats.yaml"
    chats.write_text(
        "chats:\n  buddies:\n    label: Buddies\n    history: true\n",
        encoding="utf-8",
    )

    monkeypatch.setenv("MESSAGES_HISTORY_JSONL_PATH", str(messages))
    monkeypatch.setenv("SPEAKERS_CONFIG_PATH", str(speakers))
    monkeypatch.setenv("CHATS_CONFIG_PATH", str(chats))
    monkeypatch.setenv("HISTORY_CONTEXT_N", "1")
    reset_history_store()

    cal = client.get("/api/history/calendar")
    assert cal.status_code == 200
    body = cal.json()
    assert body["days"]["2020-01-01"]["count"] == 1
    assert body["context_n"] == 1

    day = client.get("/api/history/day/2020-01-01")
    assert day.status_code == 200
    payload = day.json()
    assert payload["next_date"] == "2020-01-02"
    texts = [m["text"] for h in payload["hours"] for m in h["messages"]]
    assert "hi" in texts
    assert "hey" in texts

    missing = client.get("/api/history/day/1999-01-01")
    assert missing.status_code == 404

    search = client.get("/api/history/search", params={"q": "hey"})
    assert search.status_code == 200
    payload = search.json()
    assert payload["total"] == 1
    assert payload["messages"][0]["text"] == "hey"
    assert payload["messages"][0]["speaker"] == "Other"

    empty = client.get("/api/history/search", params={"q": "  "})
    assert empty.status_code == 200
    assert empty.json()["total"] == 0
    reset_history_store()
