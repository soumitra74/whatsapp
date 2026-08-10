# Blank Project Scaffold Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create a minimal, installable Python monorepo scaffold for WhatsApp-based style fine-tuning and chat RAG (stubs only).

**Architecture:** Pipeline-oriented package `whatsapp_llm` under `src/` with stages ingest → prepare → train / rag → infer; YAML config placeholders; abstract RAG protocols; thin script entrypoints; smoke tests only.

**Tech Stack:** Python 3.10+, PyYAML, stdlib dataclasses, pytest (dev), setuptools via `pyproject.toml`.

**Spec:** `docs/superpowers/specs/2026-08-10-whatsapp-llm-design.md`

---

## File map

| Path | Responsibility |
|------|----------------|
| `pyproject.toml` | Package metadata, deps, extras, pytest config |
| `.gitignore` | Ignore data contents, venv, caches, models |
| `README.md` | Goals, layout, drop exports, install |
| `configs/default.yaml` | Model / train / rag placeholders |
| `configs/speakers.yaml` | Map WhatsApp names → me / others |
| `data/raw/.gitkeep` | Preserve raw export dir |
| `data/processed/.gitkeep` | Preserve processed root |
| `data/processed/sft/.gitkeep` | SFT output dir |
| `data/processed/chunks/.gitkeep` | Chunk output dir |
| `src/whatsapp_llm/__init__.py` | Package version export |
| `src/whatsapp_llm/common/types.py` | `Message`, SFT/chunk dataclasses |
| `src/whatsapp_llm/common/errors.py` | `WhatsAppLLMError` hierarchy |
| `src/whatsapp_llm/common/paths.py` | `Paths` helpers rooted at project |
| `src/whatsapp_llm/common/config.py` | `load_config`, `load_speakers` |
| `src/whatsapp_llm/ingest/parser.py` | `parse_export` stub |
| `src/whatsapp_llm/prepare/sft.py` | `to_sft_examples` stub |
| `src/whatsapp_llm/prepare/chunks.py` | `to_chunks` stub |
| `src/whatsapp_llm/train/trainer.py` | `train` stub |
| `src/whatsapp_llm/rag/protocols.py` | `Embedder`, `VectorStore` protocols |
| `src/whatsapp_llm/infer/generate.py` | `generate` stub |
| `scripts/*.py` | Thin CLI stubs |
| `tests/test_smoke.py` | Import, config, protocol smoke tests |

---

### Task 1: Repo root + configs + data markers

**Files:**
- Create: `pyproject.toml`, `.gitignore`, `README.md`
- Create: `configs/default.yaml`, `configs/speakers.yaml`
- Create: `data/raw/.gitkeep`, `data/processed/.gitkeep`, `data/processed/sft/.gitkeep`, `data/processed/chunks/.gitkeep`

- [ ] **Step 1: Create `pyproject.toml`**

```toml
[build-system]
requires = ["setuptools>=68", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "whatsapp-llm"
version = "0.1.0"
description = "Fine-tune an LLM on WhatsApp style and RAG over past chats (local, text-first)."
readme = "README.md"
requires-python = ">=3.11"
dependencies = [
    "PyYAML>=6.0",
]

[project.optional-dependencies]
train = []
rag = []
dev = [
    "pytest>=8.0",
]

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]
```

- [ ] **Step 2: Create `.gitignore`**

Ignore: `.venv/`, `__pycache__/`, `*.py[cod]`, `.pytest_cache/`, `.mypy_cache/`, `dist/`, `*.egg-info/`, `.env`, model/checkpoint dirs, and:

```gitignore
data/raw/**
!data/raw/.gitkeep
data/processed/**
!data/processed/.gitkeep
!data/processed/sft/
!data/processed/sft/.gitkeep
!data/processed/chunks/
!data/processed/chunks/.gitkeep
```

- [ ] **Step 3: Create configs**

`configs/default.yaml` with sections `project`, `paths`, `model` (id/name TBD), `train` (LoRA placeholders), `rag` (embedder/store TBD).  
`configs/speakers.yaml` with `me: []` and `aliases: {}` plus comments.

- [ ] **Step 4: Create data `.gitkeep` files and README** summarizing goals, tree, install (`pip install -e ".[dev]"`), and where to drop WhatsApp exports.

- [ ] **Step 5: Commit** `chore: add project root, configs, and data layout`

---

### Task 2: Common package (types, errors, paths, config)

**Files:**
- Create: `src/whatsapp_llm/__init__.py`
- Create: `src/whatsapp_llm/common/__init__.py`
- Create: `src/whatsapp_llm/common/types.py`
- Create: `src/whatsapp_llm/common/errors.py`
- Create: `src/whatsapp_llm/common/paths.py`
- Create: `src/whatsapp_llm/common/config.py`
- Test: `tests/test_smoke.py` (partial)

- [ ] **Step 1: Write failing smoke test for config load**

```python
from pathlib import Path
from whatsapp_llm.common.config import load_config

def test_load_config_reads_default_yaml():
    root = Path(__file__).resolve().parents[1]
    cfg = load_config(root / "configs" / "default.yaml")
    assert "model" in cfg
    assert cfg["model"].get("base_model_id") in (None, "TBD", "")
```

- [ ] **Step 2: Implement types, errors, paths, config**

- `Message`: chat_id, timestamp (datetime), speaker, text, media_path: str | None = None
- `SFTExample`: messages or prompt/completion fields as dataclass
- `Chunk`: id, text, metadata dict
- Errors: `WhatsAppLLMError`, `ConfigError`, `NotImplementedStageError`
- `Paths.from_root(root)` → raw, processed, sft, chunks, configs
- `load_config(path) -> dict`, `load_speakers(path) -> dict` via yaml.safe_load

- [ ] **Step 3: Run pytest for config test — expect PASS**

- [ ] **Step 4: Commit** `feat: add common types, errors, paths, and config loading`

---

### Task 3: Stage stubs + RAG protocols + scripts

**Files:**
- Create ingest/prepare/train/rag/infer modules + `__init__.py` files
- Create `scripts/ingest.py`, `prepare_sft.py`, `prepare_rag.py`, `train.py`, `search.py`
- Extend `tests/test_smoke.py`

- [ ] **Step 1: Add smoke tests**

Assert `parse_export`, `to_sft_examples`, `to_chunks`, `train`, `generate` raise `NotImplementedError`; assert `Embedder` and `VectorStore` are runtime-checkable Protocols with expected methods.

- [ ] **Step 2: Implement stubs and protocols**

- [ ] **Step 3: Scripts print stage name and call stub (or exit with message that stage is not implemented)**

- [ ] **Step 4: `pip install -e ".[dev]" && pytest -v` — all PASS

- [ ] **Step 5: Commit** `feat: add pipeline stubs, RAG protocols, and smoke tests`

---

## Spec coverage check

| Spec item | Task |
|-----------|------|
| Folder tree | 1 |
| pyproject / gitignore / README | 1 |
| YAML placeholders | 1 |
| Message + stubs + protocols | 2–3 |
| Smoke tests | 2–3 |
| Data gitignore | 1 |
| No concrete model/store | 1, 3 |
