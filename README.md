# WhatsApp LLM

Local project to (1) fine-tune an open LLM on your WhatsApp writing style and (2) RAG-search past chats. Text-only first; multimodal later.

## Status

**Blank scaffold** — folders, configs, and typed stubs. Ingest, train, and RAG are not implemented yet.

## Layout

```text
configs/           # default.yaml, speakers.yaml, chats.yaml
data/raw/          # drop WhatsApp exports here (gitignored)
data/processed/    # parsed / SFT / chunks (gitignored)
src/whatsapp_llm/  # package: ingest → prepare → train | rag → infer
scripts/           # thin CLI entrypoints (stubs)
tests/             # smoke tests
docs/superpowers/  # design + plans
```

## Setup

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
pytest -v
```

Requires Python 3.10+.

```bash
cp .env.example .env   # Windows: copy .env.example .env
```

Tune preprocess limits in `.env` (`PREPROCESS_MAX_MESSAGE_CHARS`, `PREPROCESS_MAX_MESSAGE_LINES`).

## WhatsApp exports

1. In WhatsApp: export chat (without media for text-only).
2. Put each group under `data/raw/<chat_id>/`. Multiple exports for the same group go in **subfolders**:

```text
data/raw/work-team/
  export-2024/_chat.txt
  export-2025/_chat.txt
```

   A single `_chat.txt` directly under `work-team/` is also fine.
3. List your display names under `me` in `configs/speakers.yaml`.
4. Register a human `label` for each **chat_id** (top-level folder) in `configs/chats.yaml`.

## Group-aware style

One LoRA, **prompt-conditioned** on chat. Training and inference prompts include `Chat: {label}` so the model can switch register per group. RAG chunks should carry `chat_id` in metadata so search can filter to the active group.

## Pipeline (planned)

| Stage | Module | Purpose |
|-------|--------|---------|
| Ingest | `whatsapp_llm.ingest` | Parse export → messages |
| Prepare | `whatsapp_llm.prepare` | SFT pairs + RAG chunks |
| Train | `whatsapp_llm.train` | LoRA/QLoRA style fine-tune |
| RAG | `whatsapp_llm.rag` | Embed + vector store (interface only) |
| Infer | `whatsapp_llm.infer` | Generate in your style |

Base model and vector store are config placeholders (`TBD` in `configs/default.yaml`).

## Design

See `docs/superpowers/specs/2026-08-10-whatsapp-llm-design.md`.
