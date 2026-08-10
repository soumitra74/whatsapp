# WhatsApp LLM — Style Fine-Tune + Chat RAG (Design)

**Date:** 2026-08-10  
**Status:** Approved for blank scaffold  
**Scope of next implementation:** Minimal project scaffold only (folders, configs, stubs). No runnable ingest, train, or RAG yet.

## Goals

1. **Style fine-tuning** — Train an open LLM (LoRA/QLoRA, local) so it can respond in the user’s WhatsApp writing style.
2. **Chat RAG** — Index past chats for semantic (and later keyword) search and retrieval-augmented replies.
3. **Multimodal later** — Start text-only; keep message types extensible for media paths.

## Constraints & decisions

| Decision | Choice |
|----------|--------|
| Runtime | Local / self-hosted (Python, Hugging Face ecosystem) |
| Base model | Config placeholder — pick later |
| Vector store | Abstract behind interfaces — pick later |
| UI / API | None in v0 — minimal scaffold only |
| Layout | Pipeline-oriented monorepo (Approach 1) |

## Architecture

Single Python package `whatsapp_llm` with staged pipelines and shared types. YAML config holds placeholders for model, training, embeddings, and vector store. Raw exports under `data/raw/` (gitignored); processed artifacts under `data/processed/` (gitignored).

```text
whatsapp/
├── configs/
│   ├── default.yaml          # model, train, rag placeholders
│   └── speakers.yaml         # map WhatsApp names → "me" / others
├── data/
│   ├── raw/.gitkeep          # WhatsApp export drops (contents gitignored)
│   └── processed/            # messages, sft/, chunks/ (+ .gitkeeps; contents gitignored)
├── src/whatsapp_llm/
│   ├── __init__.py
│   ├── ingest/               # parse export → messages
│   ├── prepare/              # style SFT pairs + RAG chunks
│   ├── train/                # LoRA/QLoRA fine-tune stub
│   ├── rag/                  # embed + store + search interfaces
│   ├── infer/                # style reply stub (text-only)
│   └── common/               # types, config, paths
├── scripts/                  # thin CLI entrypoints (stubs)
├── tests/
├── docs/superpowers/specs/
├── pyproject.toml
├── .gitignore
└── README.md
```

### Data flow (text-only v1)

```text
WhatsApp export
    → ingest.parse_export
    → list[Message]
        → prepare.to_sft_examples  → data/processed/sft/*.jsonl  → train
        → prepare.to_chunks        → data/processed/chunks/*.jsonl → rag upsert/search
```

Multimodal later attaches optional `media_path` (and type) on `Message` without restructuring packages.

## Group-aware style (prompt conditioning)

Style can differ by WhatsApp group. The project uses **one LoRA** with **prompt conditioning**:

1. Each group is `data/raw/<chat_id>/`; `Message.chat_id` is that **top-level** folder name.
2. Multiple WhatsApp exports for the same group live in **subfolders** under that chat_id (e.g. `data/raw/work-team/export-a/_chat.txt`). Ingest discovers all nested `_chat.txt` files; per-export identity goes in metadata (`export_id`), not a separate style label.
3. `configs/chats.yaml` maps `chat_id` → human `label` (e.g. `work-team` → `Work team`).
4. SFT prompts and inference prompts are built with `prepare.prompting.format_conditioned_prompt`, injecting `Chat: {chat_label}`.
5. `SFTExample.metadata["chat_id"]` and `Chunk.metadata["chat_id"]` keep group identity for splits, eval, and RAG filters.

At inference, pass the active `chat_id` into `infer.generate` so the same label appears in the prompt; prefer RAG results filtered to that chat.

## Components & interfaces

### Shared: `Message`

- `chat_id`, `timestamp`, `speaker`, `text`
- Optional `media_path` (reserved for multimodal)
- Speaker identity resolved via `configs/speakers.yaml` so “me” is explicit for style training

### Module responsibilities

| Module | Responsibility | Stub surface |
|--------|----------------|--------------|
| `ingest` | Discover nested `_chat.txt` under a chat_id; parse → messages | `discover_chat_exports()`, `parse_export()` (parse still stubbed) |
| `prepare` | Build SFT pairs + RAG chunks | `to_sft_examples()`, `to_chunks()` |
| `train` | Fine-tune with LoRA/QLoRA | `train(config)` — `NotImplementedError` |
| `rag` | Embeddings + vector store | Protocols: `Embedder`, `VectorStore` (upsert/search); no concrete backend |
| `infer` | Generate reply in user’s style | `generate(prompt, context?)` stub |
| `common` | Config load, paths, errors | `load_config()`, `Paths`, error hierarchy |

Scripts (`ingest.py`, `prepare_sft.py`, `prepare_rag.py`, `train.py`, `search.py`) only call into the package — no business logic in scripts.

### Dependencies

- Runtime: `PyYAML` only. Types and config use stdlib `dataclasses` (no Pydantic in the blank scaffold).
- Optional extras groups `train`, `rag`, `dev` are declared empty (or commented) for later fill-in. Include `pytest` under `dev` for smoke tests.

## Data conventions

| Path | Contents |
|------|----------|
| `data/raw/<chat_id>/` | One WhatsApp group (style conditioning key) |
| `data/raw/<chat_id>/<export_id>/_chat.txt` | One export snapshot (multiple allowed per group) |
| `data/raw/<chat_id>/_chat.txt` | Optional single-export shortcut |
| `data/processed/messages.jsonl` | Normalized messages |
| `data/processed/sft/*.jsonl` | Style SFT examples |
| `data/processed/chunks/*.jsonl` | RAG chunks |

Never commit chat content. Ignore everything under `data/raw/` and `data/processed/` except `.gitkeep` files that preserve the directory tree.

## Preprocessing rules (ingest / prepare)

Applied when turning raw exports into training/RAG text:

1. **English only** — Drop messages that are Hindi, Bengali, or otherwise non-English. Do not keep non-English content for style SFT.
2. **Multi-line messages** — WhatsApp exports often continue a message on following lines without a new timestamp/speaker prefix. The parser must merge those continuation lines into a single `Message`. Short multi-line replies may be kept.
3. **Skip large text for training** — Ground rule: drop long/large replies (joke dumps, pasted articles, etc.) from style SFT. Size limits live in `.env` (`PREPROCESS_MAX_MESSAGE_CHARS`, `PREPROCESS_MAX_MESSAGE_LINES`; see `.env.example`). Do not invest heavily in joke classifiers.

## Blank scaffold deliverables (this phase)

- Folder tree as above
- `pyproject.toml`, `.gitignore`, `README.md` (goals, layout, how to drop exports)
- `configs/default.yaml` + `configs/speakers.yaml` with clear placeholders
- Typed stubs (`Protocol` / `NotImplementedError`) — no real parsing, training, or embeddings
- Smoke tests: package importable, config loads, protocols exist

## Out of scope (this phase)

- Working ingest, train, RAG, or inference
- Choosing a concrete base model or vector DB
- Multimodal media handling beyond reserved fields
- CLI apps, FastAPI, notebooks, or UI

## Errors & testing

- Placeholder exception hierarchy rooted at `WhatsAppLLMError`
- Tests cover: imports, config loading, presence of protocol/stub APIs
- No tests that require GPU, model downloads, or real chat exports

## Success criteria for blank project

1. Fresh clone / install in editable mode succeeds with minimal deps.
2. Layout and README make the two goals and pipeline stages obvious.
3. Config clearly marks model and vector-store choices as TBD.
4. Stubs fail loudly (`NotImplementedError`) rather than pretending to work.
5. Chat data paths are gitignored so exports are never committed by mistake.
