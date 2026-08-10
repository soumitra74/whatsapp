"""Style-generation evaluation harness."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from whatsapp_llm.common.types import Chunk
from whatsapp_llm.evals.metrics import answer_grounding_score
from whatsapp_llm.evals.types import CaseResult, EvalReport, StyleCase
from whatsapp_llm.ingest.filters import is_english_enough, is_media_placeholder, is_oversized

GenerateFn = Callable[..., str]


def run_style_eval(
    cases: Sequence[StyleCase],
    *,
    generate_fn: GenerateFn,
    rag_contexts: dict[str, Sequence[Chunk]] | None = None,
) -> EvalReport:
    """Score generated replies with cheap heuristics (no LLM judge).

    Checks: non-empty, English script, size limits, not media placeholder.
    Optional token-overlap vs reference_completion as a soft similarity signal.
    """
    results: list[CaseResult] = []
    passes = 0
    grounding_scores: list[float] = []
    ref_overlaps: list[float] = []

    for case in cases:
        context = None
        if rag_contexts and case.id in rag_contexts:
            context = rag_contexts[case.id]
        text = generate_fn(case.prompt, chat_id=case.chat_id, context=context)
        text = (text or "").strip()

        scores: dict[str, float] = {}
        ok = True
        if not text:
            ok = False
            scores["empty"] = 1.0
        if is_media_placeholder(text):
            ok = False
            scores["media_placeholder"] = 1.0
        if case.require_english and text and not is_english_enough(text):
            ok = False
            scores["non_english"] = 1.0
        if text and is_oversized(
            text, max_chars=case.max_chars, max_lines=case.max_lines
        ):
            ok = False
            scores["oversized"] = 1.0

        if case.reference_completion:
            overlap = answer_grounding_score(text, [case.reference_completion])
            scores["reference_overlap"] = overlap
            ref_overlaps.append(overlap)

        if context:
            g = answer_grounding_score(text, [c.text for c in context])
            scores["context_grounding"] = g
            grounding_scores.append(g)

        scores["pass"] = 1.0 if ok else 0.0
        if ok:
            passes += 1
        results.append(
            CaseResult(
                case_id=case.id,
                passed=ok,
                scores=scores,
                detail={"output": text[:500]},
            )
        )

    n = len(cases)
    metrics: dict[str, float] = {
        "pass_rate": passes / n if n else 0.0,
    }
    if ref_overlaps:
        metrics["mean_reference_overlap"] = sum(ref_overlaps) / len(ref_overlaps)
    if grounding_scores:
        metrics["mean_context_grounding"] = sum(grounding_scores) / len(grounding_scores)

    return EvalReport(
        suite="style",
        n_cases=n,
        metrics=metrics,
        results=results,
        notes=[
            "Heuristic style checks only; add LLM-as-judge later for true style similarity."
        ],
    )
