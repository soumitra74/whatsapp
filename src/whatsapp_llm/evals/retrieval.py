"""Retrieval evaluation against Embedder + VectorStore protocols."""

from __future__ import annotations

from collections.abc import Sequence

from whatsapp_llm.evals.metrics import mean_reciprocal_rank, precision_at_k, recall_at_k
from whatsapp_llm.evals.types import CaseResult, EvalReport, RetrievalCase
from whatsapp_llm.rag.protocols import Embedder, VectorStore


def run_retrieval_eval(
    cases: Sequence[RetrievalCase],
    *,
    embedder: Embedder,
    store: VectorStore,
) -> EvalReport:
    results: list[CaseResult] = []
    recalls: list[float] = []
    precisions: list[float] = []
    mrrs: list[float] = []

    for case in cases:
        emb = embedder.embed([case.query])[0]
        filters = {"chat_id": case.chat_id} if case.chat_id else None
        hits = store.search(emb, k=case.k, filters=filters)
        retrieved_ids = [h.id for h in hits]
        relevant = set(case.relevant_chunk_ids)

        r = recall_at_k(retrieved_ids, relevant, k=case.k)
        p = precision_at_k(retrieved_ids, relevant, k=case.k)
        m = mean_reciprocal_rank(retrieved_ids, relevant)
        recalls.append(r)
        precisions.append(p)
        mrrs.append(m)

        results.append(
            CaseResult(
                case_id=case.id,
                passed=r > 0,
                scores={"recall_at_k": r, "precision_at_k": p, "mrr": m},
                detail={"retrieved_ids": retrieved_ids},
            )
        )

    n = len(cases)
    metrics = {
        "recall_at_k": sum(recalls) / n if n else 0.0,
        "precision_at_k": sum(precisions) / n if n else 0.0,
        "mrr": sum(mrrs) / n if n else 0.0,
        "hit_rate": sum(1 for r in results if r.passed) / n if n else 0.0,
    }
    return EvalReport(
        suite="retrieval",
        n_cases=n,
        metrics=metrics,
        results=results,
    )
