"""Load eval datasets from JSONL."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from whatsapp_llm.common.errors import ConfigError
from whatsapp_llm.evals.types import RetrievalCase, StyleCase


def load_jsonl(path: Path | str) -> list[dict[str, Any]]:
    p = Path(path)
    if not p.is_file():
        raise ConfigError(f"eval dataset not found: {p}")
    rows: list[dict[str, Any]] = []
    with p.open(encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ConfigError(f"invalid JSONL at {p}:{line_no}") from exc
            if not isinstance(row, dict):
                raise ConfigError(f"eval row must be object at {p}:{line_no}")
            rows.append(row)
    return rows


def load_retrieval_cases(path: Path | str) -> list[RetrievalCase]:
    cases: list[RetrievalCase] = []
    for row in load_jsonl(path):
        cases.append(
            RetrievalCase(
                id=str(row["id"]),
                query=str(row["query"]),
                relevant_chunk_ids=[str(x) for x in row.get("relevant_chunk_ids", [])],
                chat_id=row.get("chat_id"),
                k=int(row.get("k", 5)),
                metadata=dict(row.get("metadata") or {}),
            )
        )
    return cases


def load_style_cases(path: Path | str) -> list[StyleCase]:
    cases: list[StyleCase] = []
    for row in load_jsonl(path):
        cases.append(
            StyleCase(
                id=str(row["id"]),
                chat_id=str(row["chat_id"]),
                prompt=str(row["prompt"]),
                reference_completion=row.get("reference_completion"),
                max_chars=int(row.get("max_chars", 500)),
                max_lines=int(row.get("max_lines", 6)),
                require_english=bool(row.get("require_english", True)),
                metadata=dict(row.get("metadata") or {}),
            )
        )
    return cases
