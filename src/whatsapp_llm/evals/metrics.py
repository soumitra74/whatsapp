"""Offline IR / grounding metrics."""

from __future__ import annotations

import re
from collections.abc import Sequence


_TOKEN = re.compile(r"[a-z0-9]+", re.I)


def recall_at_k(
    retrieved_ids: Sequence[str],
    relevant_ids: set[str],
    *,
    k: int,
) -> float:
    if not relevant_ids:
        return 0.0
    top = set(list(retrieved_ids)[:k])
    return len(top & relevant_ids) / len(relevant_ids)


def precision_at_k(
    retrieved_ids: Sequence[str],
    relevant_ids: set[str],
    *,
    k: int,
) -> float:
    top = list(retrieved_ids)[:k]
    if not top:
        return 0.0
    return sum(1 for i in top if i in relevant_ids) / len(top)


def mean_reciprocal_rank(
    retrieved_ids: Sequence[str],
    relevant_ids: set[str],
) -> float:
    for rank, item in enumerate(retrieved_ids, start=1):
        if item in relevant_ids:
            return 1.0 / rank
    return 0.0


def answer_grounding_score(answer: str, contexts: Sequence[str]) -> float:
    """Token-overlap grounding heuristic in [0, 1]."""
    ans_tokens = set(_TOKEN.findall(answer.lower()))
    if not ans_tokens:
        return 0.0
    ctx_tokens: set[str] = set()
    for ctx in contexts:
        ctx_tokens.update(_TOKEN.findall(ctx.lower()))
    if not ctx_tokens:
        return 0.0
    return len(ans_tokens & ctx_tokens) / len(ans_tokens)
