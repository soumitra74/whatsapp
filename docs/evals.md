# Evals

Offline and (later) model-backed checks for this project.

## Suites

| Suite | Command | Needs |
|-------|---------|--------|
| **corpus** | `python scripts/eval.py corpus` | `data/processed/sft/style.jsonl` |
| **style** | `python scripts/eval.py style` | Working `infer.generate` (LoRA) + `evals/datasets/style_smoke.jsonl` |
| **retrieval** | `python scripts/eval.py retrieval` | RAG backend + gold chunk ids |

Reports write to `data/processed/evals/`.

## What each suite measures

### corpus
Data-quality audit on SFT rows: empty completions, media placeholders, missing `Chat:` label, non-English script, oversized replies.

### style
Runs generation on gold prompts; heuristic pass/fail (English, size, not media stub) plus soft overlap vs reference. Not a full “sounds like me” judge yet.

### retrieval
Classic IR metrics on gold cases: recall@k, precision@k, MRR, hit rate — once `Embedder` + `VectorStore` exist.

## Adding gold cases

Append JSONL rows under `evals/datasets/`:

```json
{"id": "ret_3", "query": "...", "chat_id": "buddies", "relevant_chunk_ids": ["..."], "k": 5}
```

```json
{"id": "style_3", "chat_id": "buddies", "prompt": "Chat: Buddies\\n...", "reference_completion": "..."}
```

Do not put private WhatsApp text into committed datasets unless you accept that risk; keep personal gold sets local/gitignored if needed.
