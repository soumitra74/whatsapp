# Style Playground (Ollama Tester) — Design

**Date:** 2026-08-11  
**Status:** Approved  
**Scope:** Local web UI to test the finetuned WhatsApp-style model via Ollama.

## Goals

1. Paste a chat snippet and get a style-matched reply from the local Ollama model.
2. Select style subtype (chat group, e.g. Buddies) and mood.
3. Optional extra context field (may be empty).
4. Copy icon for the latest LLM reply.
5. Retain local UI history for 30 minutes (display only — not sent to the model).

## Tech stack (locked)

| Layer | Choice |
|-------|--------|
| Backend | FastAPI (stateless JSON API) |
| Frontend | Thin shell: Jinja `index.html` + HTMX + small `app.js` / CSS |
| Model | Ollama HTTP API (`localhost:11434`) |
| Styles source | `configs/chats.yaml` |
| History | Browser `localStorage`, 30‑minute TTL; never included in API requests |

Approach: **FastAPI JSON API + thin HTMX/JS shell** (not Streamlit; not full React SPA; non-streaming v1).

## Architecture

```text
Browser (two-column page)
  ├── Left: style, mood, extra context, chat paste, Generate
  ├── Right: latest reply + copy; history list below
  ├── GET  /api/meta   → populate dropdowns
  ├── POST /api/chat   → { chat_text, style_id, mood, extra_context }
  └── localStorage history (UI only)

FastAPI (stateless)
  ├── GET  /           → index.html
  ├── GET  /api/meta   → styles + moods
  ├── POST /api/chat   → build prompt → Ollama → { reply }
  └── uses prompting helpers + chats.yaml

Ollama
  └── model named by OLLAMA_MODEL env
```

## UI layout

**Two-column (layout B):**

- **Left (compose):** Style dropdown, Mood dropdown, Extra context textarea (optional), Chat paste textarea, Generate button.
- **Right (output):** Latest reply with copy control; history of recent turns underneath (display only).

## API

### `GET /api/meta`

Returns:

```json
{
  "styles": [{ "id": "buddies", "label": "Buddies" }],
  "moods": ["neutral", "funny", "risque", "critique", "satire", "grumpy"]
}
```

Styles come from `configs/chats.yaml`. Moods are a fixed list for v1.

### `POST /api/chat`

Request (no history):

```json
{
  "chat_text": "...",
  "style_id": "buddies",
  "mood": "neutral",
  "extra_context": ""
}
```

Response:

```json
{ "reply": "..." }
```

Error response (4xx/5xx):

```json
{ "error": "human-readable message" }
```

Empty `chat_text` is rejected client-side; server also returns 422 if missing/blank.

## Prompt conditioning

Extend group-aware prompting to include mood and optional extra context:

```text
Chat: {chat_label}
Mood: {mood}
Respond as me in this chat's style.

{extra_context}

{chat_text}
```

- `chat_label` resolved from `style_id` via `configs/chats.yaml` (same as existing `resolve_chat_label` / `format_conditioned_prompt`).
- Empty `extra_context` must not leave noisy blank blocks (trim / omit cleanly).
- History is **not** appended to this prompt in v1.

## Client behavior

- On load: fetch `/api/meta`, fill dropdowns; restore/prune history from `localStorage`.
- Generate: validate non-empty chat paste; `POST /api/chat`; show reply; append turn `{ ts, style_id, mood, chat_text, extra_context, reply }` to history.
- History TTL: drop entries older than 30 minutes (on load and when appending).
- Copy: Clipboard API on latest reply; fallback select/copy if needed.
- Loading: disable Generate while request in flight; show error text in reply panel on failure.

## Server / package layout

```text
web/
  app.py                 # FastAPI app + routes
  static/app.js
  static/styles.css
  templates/index.html
src/whatsapp_llm/
  prepare/prompting.py   # support mood + extra_context
  infer/ollama.py        # Ollama HTTP client
  infer/generate.py      # generate() wired to Ollama
```

Optional dependency group `[web]`: `fastapi`, `uvicorn`, `httpx`, `jinja2`.

## Config / env

| Variable | Default | Purpose |
|----------|---------|---------|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama base URL |
| `OLLAMA_MODEL` | (required for live chat) | Model name created from Modelfile |

Document in `.env.example`.

## Errors

| Case | Behavior |
|------|----------|
| Ollama unreachable / model missing | 502 + `{ "error": "..." }` in reply panel |
| Invalid `style_id` / `mood` | 422 |
| Empty chat paste | Client blocks; server 422 |
| Clipboard denied | Fallback select-all / message |

## Testing

- Unit: prompt builder includes label + mood; empty extra context omitted cleanly.
- API: `/api/meta` shape; `/api/chat` with mocked Ollama client.
- No browser E2E in v1.

## Out of scope (v1)

- Sending history to the model
- Streaming tokens
- Auth / multi-user
- RAG
- Training or model-export UI
