"""Public evaluation results route (serves only sample-document traces)."""

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter

from api.schemas import EvalResultsResponse

router = APIRouter(prefix="/api/eval", tags=["eval"])


@router.get("/results", response_model=EvalResultsResponse)
def get_eval_results() -> EvalResultsResponse:
    results_dir = Path("eval/results")
    if not results_dir.exists():
        return EvalResultsResponse(has_results=False)

    files = sorted(results_dir.glob("eval_*.json"), reverse=True)
    if not files:
        return EvalResultsResponse(has_results=False)

    baseline: dict[str, Any] | None = None
    reranked: dict[str, Any] | None = None
    failed_questions: list[dict[str, Any]] = []

    for f in files:
        data = json.loads(f.read_text(encoding="utf-8"))
        summary = data.get("summary", {})
        is_reranked = summary.get("config", {}).get("reranker", {}).get("enabled", False)
        if is_reranked and reranked is None:
            reranked = summary
            for row in data.get("results", []):
                if row.get("faithful") == 0 or (row.get("correctness") or 5) < 4:
                    failed_questions.append(row)
        elif not is_reranked and baseline is None:
            baseline = summary

    return EvalResultsResponse(
        has_results=bool(baseline or reranked),
        baseline=baseline,
        reranked=reranked,
        failed_questions=failed_questions,
    )
