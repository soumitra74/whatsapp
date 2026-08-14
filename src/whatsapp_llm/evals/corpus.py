"""Corpus-quality audits for SFT JSONL (no model required)."""

from __future__ import annotations

import json
from pathlib import Path

from whatsapp_llm.ingest.filters import is_english_enough, is_media_placeholder, is_oversized
from whatsapp_llm.evals.types import CaseResult, EvalReport


def audit_sft_file(
    path: Path | str,
    *,
    max_chars: int = 500,
    max_lines: int = 6,
) -> EvalReport:
    """Audit style SFT examples for common data-quality issues."""
    p = Path(path)
    results: list[CaseResult] = []
    n_media = 0
    n_missing_label = 0
    n_non_english = 0
    n_oversized = 0
    n_empty = 0
    n = 0

    with p.open(encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, start=1):
            line = line.strip()
            if not line:
                continue
            n += 1
            row = json.loads(line)
            prompt = str(row.get("prompt") or "")
            completion = str(row.get("completion") or "").strip()
            case_id = str((row.get("metadata") or {}).get("timestamp") or line_no)

            flags: dict[str, float] = {}
            ok = True
            if not completion:
                n_empty += 1
                flags["empty"] = 1.0
                ok = False
            if is_media_placeholder(completion):
                n_media += 1
                flags["media_placeholder"] = 1.0
                ok = False
            if "Group:" not in prompt:
                n_missing_label += 1
                flags["missing_group_label"] = 1.0
                ok = False
            if completion and not is_english_enough(completion):
                n_non_english += 1
                flags["non_english"] = 1.0
                ok = False
            if completion and is_oversized(
                completion, max_chars=max_chars, max_lines=max_lines
            ):
                n_oversized += 1
                flags["oversized"] = 1.0
                ok = False

            results.append(
                CaseResult(
                    case_id=case_id,
                    passed=ok,
                    scores=flags,
                    detail={"line": line_no},
                )
            )

    denom = max(n, 1)
    metrics = {
        "n_examples": float(n),
        "pass_rate": sum(1 for r in results if r.passed) / denom,
        "media_placeholder_rate": n_media / denom,
        "missing_group_label_rate": n_missing_label / denom,
        "non_english_rate": n_non_english / denom,
        "oversized_rate": n_oversized / denom,
        "empty_completion_rate": n_empty / denom,
    }
    return EvalReport(
        suite="corpus_sft",
        n_cases=n,
        metrics=metrics,
        results=results,
        notes=[f"audited {p}"],
    )
