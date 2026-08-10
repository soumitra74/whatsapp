"""Evaluation types for retrieval, style, and corpus audits."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class RetrievalCase:
    """Gold retrieval case: query → relevant chunk ids."""

    id: str
    query: str
    relevant_chunk_ids: list[str]
    chat_id: str | None = None
    k: int = 5
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class StyleCase:
    """Style generation case with optional reference completion."""

    id: str
    chat_id: str
    prompt: str
    reference_completion: str | None = None
    max_chars: int = 500
    max_lines: int = 6
    require_english: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class CaseResult:
    case_id: str
    passed: bool
    scores: dict[str, float] = field(default_factory=dict)
    detail: dict[str, Any] = field(default_factory=dict)


@dataclass
class EvalReport:
    suite: str
    n_cases: int
    metrics: dict[str, float]
    results: list[CaseResult] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "suite": self.suite,
            "n_cases": self.n_cases,
            "metrics": self.metrics,
            "notes": self.notes,
            "results": [
                {
                    "case_id": r.case_id,
                    "passed": r.passed,
                    "scores": r.scores,
                    "detail": r.detail,
                }
                for r in self.results
            ],
        }
