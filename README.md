# WhatsApp LLM

Local project to (1) fine-tune an open LLM on your WhatsApp writing style and (2) RAG-search past chats. Text-only first; multimodal later.

## Status

Ingest + SFT prepare work locally. **LoRA training needs a cloud NVIDIA GPU** (see [Colab guide](docs/colab-training.md)). Local UHD 630 / GT 730 are not usable for Gemma 3 4B QLoRA.

## Layout

```text
configs/           # default.yaml, speakers.yaml, chats.yaml
data/raw/          # drop WhatsApp exports here (gitignored)
data/processed/    # parsed / SFT / chunks (gitignored)
src/whatsapp_llm/  # package: ingest → prepare → train | rag → infer
scripts/           # thin CLI entrypoints
evals/datasets/    # gold eval cases (smoke)
tests/             # unit + smoke tests
docs/              # guides (Colab, evals, data-pipeline-artifacts)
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
4. Register each **chat_id** in `configs/chats.yaml` with:
   - `train: true` — LLM / style SFT + playground (currently **buddies** only)
   - `history: true` — chat history calendar (buddies, friends; **honey** / **gaowallon** omitted)

## Data pipeline history

Chat data moves through zip extract → `data/raw/` → ingest → `messages.jsonl` →
SFT / history UI / Colab. That path was assembled across several Cursor agent
sessions. For an artifact-by-artifact map (including the Downloads `.ps1`
helpers), see [docs/data-pipeline-artifacts.md](docs/data-pipeline-artifacts.md).

## Group-aware style

One LoRA, **prompt-conditioned** on chat. Training and inference prompts include `Chat: {label}` so the model can switch register per group. RAG chunks should carry `chat_id` in metadata so search can filter to the active group.

## Pipeline (planned)

| Stage | Module | Purpose |
|-------|--------|---------|
| Ingest | `whatsapp_llm.ingest` | Parse export → messages |
| Prepare | `whatsapp_llm.prepare` | SFT pairs + RAG chunks |
| Train | `whatsapp_llm.train` | QLoRA on Colab (Gemma 3 4B) — see `docs/colab-training.md` |
| RAG | `whatsapp_llm.rag` | Embed + vector store (interface only) |
| Infer | `whatsapp_llm.infer` | Generate in your style |

Base model: `unsloth/gemma-3-4b-it` in `configs/default.yaml`.

## Colab training

1. Read **[docs/colab-training.md](docs/colab-training.md)**
2. Train: upload **[notebooks/colab_train_gemma3_lora.ipynb](notebooks/colab_train_gemma3_lora.ipynb)** (T4 GPU) + `style.jsonl`
3. Download adapters into `outputs/style-lora/`
4. Infer: upload **[notebooks/colab_infer_style_lora.ipynb](notebooks/colab_infer_style_lora.ipynb)** + zip of `outputs/style-lora/`

## Style playground (local UI)

Test the finetuned model through Ollama in a two-column web UI (paste chat, style, mood, optional context, copy, 30‑minute browser history).

```bash
pip install -e ".[dev,web]"
# Create the Ollama model from outputs/style-lora (Modelfile + GGUF), then:
#   cd outputs/style-lora && ollama create whatsapp-buddies -f Modelfile
# Set OLLAMA_MODEL=whatsapp-buddies in .env (see .env.example)
uvicorn web.app:app --reload --app-dir .
```

Open http://127.0.0.1:8000 — playground at `/`, chat history calendar at `/history`.

APIs: `GET /api/meta`, `POST /api/chat`, `GET /api/history/calendar`, `GET /api/history/day/{YYYY-MM-DD}`.

History uses `data/processed/messages.jsonl` and `configs/speakers.yaml` (`me`). Tune surrounding context with `HISTORY_CONTEXT_N` in `.env` (default 5; `0` = all chats that day). The heatmap still counts only your messages.

Rebuild the history corpus (all `history: true` chats):

```bash
python scripts/ingest.py --history
```

Then restart uvicorn so the in-memory history index reloads.

## Evals

```bash
python scripts/eval.py corpus          # audit style.jsonl (works now)
python scripts/eval.py style           # needs infer.generate wired to LoRA
python scripts/eval.py retrieval       # needs RAG backend
```

See [docs/evals.md](docs/evals.md).

## Design

See `docs/superpowers/specs/2026-08-10-whatsapp-llm-design.md`.
