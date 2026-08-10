"""Evaluation suites for corpus quality, retrieval, and style generation."""

from whatsapp_llm.evals.corpus import audit_sft_file
from whatsapp_llm.evals.dataset import load_retrieval_cases, load_style_cases
from whatsapp_llm.evals.metrics import (
    answer_grounding_score,
    mean_reciprocal_rank,
    precision_at_k,
    recall_at_k,
)
from whatsapp_llm.evals.report import format_summary, write_report
from whatsapp_llm.evals.retrieval import run_retrieval_eval
from whatsapp_llm.evals.style import run_style_eval
from whatsapp_llm.evals.types import EvalReport, RetrievalCase, StyleCase

__all__ = [
    "EvalReport",
    "RetrievalCase",
    "StyleCase",
    "answer_grounding_score",
    "audit_sft_file",
    "format_summary",
    "load_retrieval_cases",
    "load_style_cases",
    "mean_reciprocal_rank",
    "precision_at_k",
    "recall_at_k",
    "run_retrieval_eval",
    "run_style_eval",
    "write_report",
]
