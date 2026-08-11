# Style Playground Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship a local FastAPI + HTMX playground that calls Ollama via `POST /api/chat`, with style/mood controls, copy, and 30‑minute browser-only history.

**Architecture:** Stateless FastAPI serves a two-column page and JSON APIs. Prompt conditioning extends `format_conditioned_prompt` with mood + optional extra context. Ollama is called over HTTP; `localStorage` holds history and never sends it to the model.

**Tech Stack:** FastAPI, Jinja2, HTMX, vanilla JS, httpx, Ollama HTTP API, pytest.

**Spec:** `docs/superpowers/specs/2026-08-11-style-playground-design.md`

---

## File map

| File | Responsibility |
|------|----------------|
| `src/whatsapp_llm/prepare/prompting.py` | Prompt template with mood + clean empty context |
| `src/whatsapp_llm/infer/ollama.py` | HTTP client for Ollama `/api/generate` |
| `src/whatsapp_llm/infer/generate.py` | Public `generate()` using Ollama + prompting |
| `web/app.py` | FastAPI routes: `/`, `/api/meta`, `/api/chat` |
| `web/templates/index.html` | Two-column shell |
| `web/static/app.js` | Meta load, chat POST, history TTL, copy |
| `web/static/styles.css` | Two-column layout |
| `tests/test_prompting.py` | Prompt unit tests |
| `tests/test_web_api.py` | API tests with mocked Ollama |
| `pyproject.toml` | `[web]` optional deps |
| `.env.example` | `OLLAMA_*` vars |
| `.gitignore` | `.superpowers/` |

---

### Task 1: Prompt conditioning (mood + extra context)

**Files:**
- Modify: `src/whatsapp_llm/prepare/prompting.py`
- Modify: `configs/default.yaml` (template)
- Create: `tests/test_prompting.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_prompting.py
from whatsapp_llm.prepare.prompting import format_conditioned_prompt

CHATS = {"chats": {"buddies": {"label": "Buddies"}}}


def test_includes_chat_label_and_mood():
    prompt = format_conditioned_prompt(
        chat_id="buddies",
        user_message="hey",
        mood="funny",
        chats_config=CHATS,
    )
    assert "Chat: Buddies" in prompt
    assert "Mood: funny" in prompt
    assert prompt.strip().endswith("hey")


def test_empty_extra_context_omits_noise():
    prompt = format_conditioned_prompt(
        chat_id="buddies",
        user_message="hey",
        mood="neutral",
        context="   ",
        chats_config=CHATS,
    )
    assert "\n\n\n" not in prompt
    assert "hey" in prompt
```

- [ ] **Step 2: Run tests — expect FAIL**

Run: `pytest tests/test_prompting.py -v`

- [ ] **Step 3: Implement**

Update `DEFAULT_PROMPT_TEMPLATE` and `format_conditioned_prompt` to accept `mood: str = "neutral"` and format `{mood}`. Keep `{context}` only when non-empty (build body sections dynamically or use a template that collapses blanks). Update `configs/default.yaml` `style.prompt_template` to match.

Backward compatible: existing callers without `mood` get `"neutral"`.

- [ ] **Step 4: Run tests — expect PASS**

Run: `pytest tests/test_prompting.py tests/test_smoke.py -v`

---

### Task 2: Ollama client + generate()

**Files:**
- Create: `src/whatsapp_llm/infer/ollama.py`
- Modify: `src/whatsapp_llm/infer/generate.py`
- Modify: `src/whatsapp_llm/infer/__init__.py` if needed
- Create: `tests/test_ollama_generate.py`

- [ ] **Step 1: Failing tests with httpx mock**

```python
# tests/test_ollama_generate.py
from unittest.mock import MagicMock, patch

from whatsapp_llm.infer.generate import generate
from whatsapp_llm.infer.ollama import OllamaError, chat_completion


def test_chat_completion_posts_to_ollama():
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"response": "lol ok"}
    mock_resp.raise_for_status = MagicMock()
    with patch("whatsapp_llm.infer.ollama.httpx.Client") as client_cls:
        client = client_cls.return_value.__enter__.return_value
        client.post.return_value = mock_resp
        text = chat_completion(
            prompt="Chat: Buddies\nMood: funny\n\nhey",
            base_url="http://localhost:11434",
            model="style-lora",
        )
    assert text == "lol ok"
    client.post.assert_called_once()
    args, kwargs = client.post.call_args
    assert args[0] == "http://localhost:11434/api/generate"
    assert kwargs["json"]["model"] == "style-lora"
    assert kwargs["json"]["stream"] is False


def test_generate_builds_prompt_and_calls_ollama():
    with patch("whatsapp_llm.infer.generate.chat_completion", return_value="reply") as mock_cc:
        out = generate(
            "paste here",
            chat_id="buddies",
            mood="grumpy",
            extra_context="",
            chats_config={"chats": {"buddies": {"label": "Buddies"}}},
            ollama_base_url="http://localhost:11434",
            ollama_model="style-lora",
        )
    assert out == "reply"
    prompt = mock_cc.call_args.kwargs.get("prompt") or mock_cc.call_args[0][0]
    assert "Mood: grumpy" in prompt
    assert "paste here" in prompt
```

- [ ] **Step 2: Implement `ollama.py`**

`chat_completion(prompt, *, base_url, model, timeout=120.0) -> str` using `httpx.Client`, POST `/api/generate` with `{"model", "prompt", "stream": false}`. Raise `OllamaError` on transport/HTTP/JSON failures.

- [ ] **Step 3: Implement `generate.py`**

Replace stub: build prompt via `format_conditioned_prompt` (`user_message=prompt`, `context=extra_context`, `mood=mood`), call `chat_completion`. Drop unused `Chunk` context path for v1 (keep optional kwargs if smoke imports expect signature — align with tests).

- [ ] **Step 4: pytest tests/test_ollama_generate.py -v — PASS**

---

### Task 3: FastAPI app

**Files:**
- Create: `web/app.py`
- Create: `web/__init__.py` (empty)
- Create: `tests/test_web_api.py`
- Modify: `pyproject.toml` — add `[project.optional-dependencies] web`

- [ ] **Step 1: Add web deps to pyproject**

```toml
web = [
  "fastapi>=0.110",
  "uvicorn[standard]>=0.27",
  "httpx>=0.27",
  "jinja2>=3.1",
]
```

Also add `httpx` to `dev` or rely on web install for tests: put `httpx`, `fastapi` in `dev` so CI/tests work without `[web]` only, OR document `pip install -e ".[dev,web]"`. Prefer adding fastapi/httpx/jinja2 to `dev` as well for testability.

- [ ] **Step 2: Failing API tests**

```python
# tests/test_web_api.py
from unittest.mock import patch

from fastapi.testclient import TestClient

from web.app import app

client = TestClient(app)


def test_meta_returns_styles_and_moods(tmp_path, monkeypatch):
    chats = tmp_path / "chats.yaml"
    chats.write_text("chats:\n  buddies:\n    label: Buddies\n", encoding="utf-8")
    monkeypatch.setenv("CHATS_CONFIG_PATH", str(chats))
    # app should reload path from env or accept dependency — implement accordingly
    r = client.get("/api/meta")
    assert r.status_code == 200
    data = r.json()
    assert any(s["id"] == "buddies" for s in data["styles"])
    assert "funny" in data["moods"]


def test_chat_calls_generate():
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


def test_chat_rejects_empty_text():
    r = client.post(
        "/api/chat",
        json={"chat_text": "  ", "style_id": "buddies", "mood": "neutral", "extra_context": ""},
    )
    assert r.status_code == 422
```

- [ ] **Step 3: Implement `web/app.py`**

- Resolve project root; load chats from `configs/chats.yaml` (override via `CHATS_CONFIG_PATH`).
- `MOODS = ["neutral", "funny", "risque", "critique", "satire", "grumpy"]`
- `GET /` → TemplateResponse index
- `GET /api/meta` → styles + moods
- `POST /api/chat` → validate; call `generate`; on `OllamaError` return 502 `{error}`; validate mood in list and style_id in chats
- StaticFiles mounted at `/static`
- Read `OLLAMA_BASE_URL`, `OLLAMA_MODEL` from env

- [ ] **Step 4: pytest tests/test_web_api.py -v — PASS**

---

### Task 4: Frontend (two-column + history + copy)

**Files:**
- Create: `web/templates/index.html`
- Create: `web/static/app.js`
- Create: `web/static/styles.css`

- [ ] **Step 1: HTML shell** — two columns; form fields with ids; HTMX optional — use `fetch` in `app.js` for JSON (spec: thin HTMX shell; may use HTMX for progressive enhancement or fetch-only). Include HTMX from CDN; wire Generate button via JS `fetch` to keep JSON API simple.

- [ ] **Step 2: CSS** — two-column desktop; stack on narrow screens; readable monospace-ish reply area; copy button next to reply heading.

- [ ] **Step 3: JS**
  - `HISTORY_KEY`, `TTL_MS = 30 * 60 * 1000`
  - `loadMeta()`, `pruneHistory()`, `renderHistory()`, `generate()`, `copyReply()`
  - Never send history in POST body

- [ ] **Step 4: Manual smoke** — `uvicorn web.app:app --reload` (document in README snippet)

---

### Task 5: Env, gitignore, README

**Files:**
- Modify: `.env.example`
- Modify: `.gitignore` — add `.superpowers/`
- Modify: `README.md` — short “Style playground” section

- [ ] **Step 1:** Add `OLLAMA_BASE_URL`, `OLLAMA_MODEL`
- [ ] **Step 2:** Ignore `.superpowers/`
- [ ] **Step 3:** Document `pip install -e ".[dev,web]"`, create Ollama model from Modelfile, run uvicorn
- [ ] **Step 4:** Full test suite `pytest -v`

---

## Spec coverage checklist

| Spec requirement | Task |
|------------------|------|
| Paste chat → reply | 3, 4 |
| Style dropdown (buddies) | 3, 4 |
| Extra context optional | 1, 3, 4 |
| Mood dropdown | 1, 3, 4 |
| Copy icon | 4 |
| 30 min history, not sent to LLM | 4 |
| POST `/api/chat` | 3 |
| Ollama backend | 2 |
| Two-column layout | 4 |
