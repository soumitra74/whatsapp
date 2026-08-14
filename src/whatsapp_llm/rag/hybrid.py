from __future__ import annotations

from collections.abc import Sequence

from whatsapp_llm.common.types import Chunk


def reciprocal_rank_fusion(
    result_lists: Sequence[Sequence[Chunk]],
    *,
    k: int = 5,
    rrf_k: int = 60,
) -> list[Chunk]:
    """Merge ranked chunk lists with reciprocal rank fusion."""
    scores: dict[str, float] = {}
    best: dict[str, Chunk] = {}

    for results in result_lists:
        for rank, chunk in enumerate(results):
            scores[chunk.id] = scores.get(chunk.id, 0.0) + 1.0 / (rrf_k + rank + 1)
            prev = best.get(chunk.id)
            if prev is None or (not prev.text and chunk.text):
                best[chunk.id] = chunk

    ranked_ids = sorted(scores.keys(), key=lambda cid: scores[cid], reverse=True)
    return [best[cid] for cid in ranked_ids[:k]]
