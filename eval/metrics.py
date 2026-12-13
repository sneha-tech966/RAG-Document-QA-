"""Evaluation metrics: retrieval (recall@k, MRR), LLM-as-judge, and refusal accuracy."""

import json
import re
from typing import Any

from src.generator import REFUSAL_MESSAGE
from src.llm import BaseLLM


def is_retrieval_hit(chunk: dict[str, Any], source_doc: str, source_passage: str) -> bool:
    """Check if a retrieved chunk matches the ground-truth source_doc and overlaps source_passage."""
    if not source_doc:
        return False
    if chunk.get("source_doc") != source_doc:
        return False
    if not source_passage:
        return True
    return source_passage.lower() in chunk.get("text", "").lower()


def compute_recall_at_k(
    retrieved_chunks: list[dict[str, Any]],
    source_doc: str,
    source_passage: str,
    k: int,
) -> float:
    """Return 1.0 if any of the top-k chunks is a hit, else 0.0."""
    for chunk in retrieved_chunks[:k]:
        if is_retrieval_hit(chunk, source_doc, source_passage):
            return 1.0
    return 0.0


def compute_mrr(
    retrieved_chunks: list[dict[str, Any]],
    source_doc: str,
    source_passage: str,
) -> float:
    """Return Mean Reciprocal Rank (1 / rank of first hit, or 0.0)."""
    for rank, chunk in enumerate(retrieved_chunks, start=1):
        if is_retrieval_hit(chunk, source_doc, source_passage):
            return 1.0 / rank
    return 0.0


def is_refusal(answer: str) -> bool:
    """Check whether the model refused to answer."""
    normalized = answer.strip().lower()
    return (
        REFUSAL_MESSAGE.lower() in normalized
        or "i don't have enough information" in normalized
        or "cannot answer" in normalized
    )


def _parse_json_response(text: str) -> dict[str, Any]:
    """Extract JSON object from LLM judge output."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return {}
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return {}


def judge_correctness(
    llm: BaseLLM,
    question: str,
    ground_truth: str,
    answer: str,
) -> tuple[int, str]:
    """Score answer correctness from 1 to 5 against ground truth."""
    prompt = f"""You are an impartial evaluator. Score the predicted answer against the ground truth on a scale of 1 to 5:
1 = Completely wrong or irrelevant
3 = Partially correct or missing key details
5 = Fully correct and matches the ground truth

Question: {question}
Ground Truth: {ground_truth}
Predicted Answer: {answer}

Respond ONLY with valid JSON: {{"score": <int 1-5>, "rationale": "<short 1-sentence reason>"}}"""

    resp = llm.generate(prompt, temperature=0.0, max_tokens=150)
    parsed = _parse_json_response(resp.text)
    score = int(parsed.get("score", 0))
    rationale = str(parsed.get("rationale", "Parse error"))
    return score, rationale


def judge_faithfulness(
    llm: BaseLLM,
    answer: str,
    chunks: list[dict[str, Any]],
) -> tuple[int, str]:
    """Check if the answer is fully supported by retrieved chunks (1 = faithful, 0 = hallucinated)."""
    if is_refusal(answer):
        return 1, "Refusal is faithful when context is insufficient."

    context = "\n\n".join(c.get("text", "") for c in chunks)
    prompt = f"""You are an impartial evaluator. Determine if EVERY claim in the predicted answer is directly supported by the provided context.
Respond with 1 if fully supported, or 0 if it contains unsupported claims/hallucinations.

Context:
{context}

Predicted Answer: {answer}

Respond ONLY with valid JSON: {{"faithful": <0 or 1>, "rationale": "<short 1-sentence reason>"}}"""

    resp = llm.generate(prompt, temperature=0.0, max_tokens=150)
    parsed = _parse_json_response(resp.text)
    faithful = int(parsed.get("faithful", 0))
    rationale = str(parsed.get("rationale", "Parse error"))
    return faithful, rationale
