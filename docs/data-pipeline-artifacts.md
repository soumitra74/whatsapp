# Data pipeline artifacts (chronicle)

Artifact catalog for the WhatsApp → model / history data path. Assembled across several Cursor agent sessions. This is a map of **what exists and who produces/consumes it**, not an operator runbook (see the [README](../README.md), [Colab guide](colab-training.md), and [evals](evals.md) for how-to).

Chat text under `data/` is gitignored; only paths and process are documented here.

## Session index

| Session | Transcript id | Role in the data path |
|---------|---------------|------------------------|
| Scaffold + ingest + SFT + Colab / Ollama | `10b77be3-4dc8-4b67-93f2-f9aca7597cf4` | Raw layout, parser/filters, `messages.jsonl`, `style.jsonl`, Colab notebooks, Ollama/GGUF path |
| Style playground | `3c941ecf-fe93-49b7-a5e1-8a5a91e6bbad` | Local web UI; styles from `train: true` chats; Ollama model as runtime |
| History calendar + corpus flags | `03da67c5-baf2-4c15-9ebd-ad8e79ec3e08` | `HistoryStore` over `messages.jsonl`; subgroups; `train` / `history` flags; expanded buddies/friends registry |
| PowerShell export helpers | `92843c16-37d4-416a-87da-4f38fa22af44` | Zip extract + duplicate finder encoding fixes |

Forked/duplicate scaffold transcripts exist (`59664802…`, `f58afc51…`); this chronicle cites the primary sessions above. In Cursor, open a prior chat via its transcript id under agent-transcripts.

## Master artifact table

| Artifact | Path | Producer | Consumer(s) | Introduced / changed in |
|----------|------|----------|-------------|-------------------------|
| WhatsApp export zips | `D:\soumitra\Downloads\WhatsApp Chat*.zip` | WhatsApp app export | `whatsapp_extractor.ps1` | Pre-repo / PS1 fixes (`92843c16…`) |
| Batch extractor | `D:\soumitra\Downloads\whatsapp_extractor.ps1` | Manual / PS1 fixes | Writes under `data/raw/` | PS1 fixes (`92843c16…`) |
| Duplicate finder | `D:\soumitra\Downloads\find_duplicate_chats.ps1` | Manual / PS1 fixes | Operator (reports only) | PS1 fixes (`92843c16…`) |
| Raw chat export | `data/raw/<chat_id>/[_chat.txt \| <export_id>/_chat.txt]` | Extractor + manual folder layout | `scripts/ingest.py` | Scaffold (`10b77be3…`); expanded in History calendar (`03da67c5…`) |
| Chat registry | `configs/chats.yaml` | Agent + user edits | Ingest (`--history`), SFT (`train`), playground styles, history subgroups | Scaffold; flags/subgroups in History calendar (`03da67c5…`) |
| Speaker map | `configs/speakers.yaml` | Agent + user edits | SFT “me” turns; history heatmap/day “me” | Scaffold; `Soumitra` alias in History calendar (`03da67c5…`) |
| Defaults | `configs/default.yaml` | Scaffold | Model id, preprocess/style defaults | Scaffold (`10b77be3…`) |
| Env overrides | `.env` / `.env.example` | Scaffold + later UI work | Preprocess limits, `SFT_CONTEXT_TURNS`, Ollama, `HISTORY_CONTEXT_N` | Scaffold; playground/history sessions |
| Normalized messages | `data/processed/messages.jsonl` | `scripts/ingest.py` | `prepare_sft.py`, `web/history_store.py` | Scaffold (`10b77be3…`); multi-chat `--history` in History calendar (`03da67c5…`) |
| Style SFT pairs | `data/processed/sft/style.jsonl` | `scripts/prepare_sft.py` | Colab train notebook; `eval.py corpus` | Scaffold (`10b77be3…`) |
| Corpus eval report | `data/processed/evals/corpus_sft.json` | `scripts/eval.py corpus` | Operator review | Scaffold (`10b77be3…`) evals module |
| LoRA adapters | `outputs/style-lora/` | Colab train notebook | Ollama Modelfile / local infer | Scaffold (`10b77be3…`); see [colab-training.md](colab-training.md) |
| Ollama model | `whatsapp-buddies` (local Ollama) | `ollama create … -f Modelfile` | Playground `POST /api/chat` | Scaffold (`10b77be3…`) + Style playground (`3c941ecf…`) |
| History index | in-memory via `web/history_store.py` | Loads `messages.jsonl` at app start | `/history`, `/api/history/*` | History calendar (`03da67c5…`) |
| RAG chunks | `data/processed/chunks/` (planned) | `scripts/prepare_rag.py` (stub) | RAG search (not wired) | Scaffold stub only |

### Typical flow (lookup order)

```text
WhatsApp Chat*.zip
  → whatsapp_extractor.ps1  (Downloads → data/raw/…; then place under <chat_id>/<export_id>/)
  → find_duplicate_chats.ps1  (optional QA on buddies)
  → register chat_id / subgroups / me names in configs/
  → python scripts/ingest.py --history   → messages.jsonl
       ├─→ python scripts/prepare_sft.py → style.jsonl → Colab → outputs/style-lora → Ollama → playground
       └─→ uvicorn web.app → HistoryStore (calendar / day view)
```

## PowerShell deep-dives

Both scripts live **outside the repo** under `D:\soumitra\Downloads\`. They are not installed by `pip install -e .`.

### `whatsapp_extractor.ps1`

**Purpose:** Batch-extract every `WhatsApp Chat*.zip` in Downloads into folders under the project raw tree.

| Setting | Value |
|---------|--------|
| `$SourceDir` | `D:\soumitra\Downloads` |
| `$TargetBaseDir` | `D:\soumitra\ai\whatsapp\data\raw` |
| `$TempExtractDir` | `D:\soumitra\Downloads\_temp_extract` |
| `$DefaultPrefix` | `ndp` (used if the zip title sanitizes to empty/short) |

**Behavior**
1. Find zips matching `WhatsApp Chat*.zip`.
2. Derive a folder name from the zip title (`WhatsApp Chat - ` stripped, non-alphanumeric removed, lowercased, spaces → `_`, max 50 chars).
3. Expand to a temp dir; locate `*_chat.txt`.
4. SHA256 the chat file; skip with `[DUPLICATE]` if an identical file already exists at the target.
5. Otherwise create `data/raw/<folder>/_chat.txt` (or `<folder>-N` if the name is taken with different content).

**Caveat vs project layout:** the extractor writes **directly** under `data/raw/<folder>/`, not under `data/raw/<chat_id>/<export_id>/`. After extract, move/rename folders into registered chat ids (e.g. `buddies/ndp-…`, `friends/lxo`) and update `configs/chats.yaml` subgroups as needed. Then run ingest.

**Encoding note:** Windows PowerShell 5 mis-parses UTF-8 without BOM when the file contains non-ASCII symbols (e.g. checkmarks). The fix session rewrote markers to ASCII (`[SUCCESS]`, `[OK]`, …) and saved UTF-8 **with BOM**.

### `find_duplicate_chats.ps1`

**Purpose:** Report identical `_chat.txt` files among buddies export subfolders (QA before/after drops).

| Setting | Value |
|---------|--------|
| `$BaseDir` | `D:\soumitra\ai\whatsapp\data\raw\buddies` |

**Behavior**
1. Hash each `buddies/<export>/_chat.txt` (SHA256).
2. Print short hashes while scanning; group folders that share a hash.
3. Summarize unique vs duplicate groups; list folders missing `_chat.txt`.

Does not delete or move anything. Same UTF-8 BOM / ASCII-marker fix as the extractor (PS1 fixes, `92843c16…`).

## Config flags that gate artifacts

From `configs/chats.yaml`:

| Flag | Effect | Current |
|------|--------|---------|
| `train: true` | Included in `prepare_sft.py` and playground style dropdown | **buddies** only |
| `history: true` | Included when running `python scripts/ingest.py --history`; shown in history UI | **buddies**, **friends** |
| Omitted / commented | Not registered — skip ingest/SFT/history | **honey**, **gaowallon**, **knio** |

`configs/speakers.yaml` `me` list (`Soumitra Ghosh`, `Soumitra`) decides which speakers count as “you” for SFT completions and the history heatmap.

Subgroups under a chat map `export_id` → UI label (history day bubbles), introduced in the history session so overlapping timelines stay readable across buddies/friends exports.
