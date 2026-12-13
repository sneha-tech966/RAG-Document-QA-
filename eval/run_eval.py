"""CLI to run the evaluation harness and save timestamped results."""

import argparse
import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from eval.metrics import (
    compute_mrr,
    compute_recall_at_k,
    is_refusal,
    judge_correctness,
    judge_faithfulness,
)
from eval.validate_eval_set import validate_eval_set
from src.pipeline import RAGPipeline


def run_eval(
    config_path: str = "config.yaml",
    eval_set_path: str = "eval/eval_set.json",
    split: str = "dev",
    results_dir: str = "eval/results",
) -> None:
    """Run evaluation on the specified split and save JSON + CSV results."""
    errors = validate_eval_set(eval_set_path)
    if errors:
        raise ValueError(f"Eval set validation failed: {errors}")

    all_items = json.loads(Path(eval_set_path).read_text(encoding="utf-8"))
    items = [item for item in all_items if item["split"] == split]
    if not items:
        raise ValueError(f"No items found for split='{split}' in {eval_set_path}")

    pipeline = RAGPipeline(config_path=config_path)
    top_n = pipeline.cfg["reranker"]["top_n"]

    rows: list[dict[str, Any]] = []
    answerable_count = 0
    unanswerable_count = 0
    correct_refusals = 0
    false_refusals = 0

    for item in items:
        result = pipeline.ask(item["question"])
        answer = result["answer"]
        chunks = result["retrieved_chunks"]
        selected_chunks = chunks[:top_n]
        refused = is_refusal(answer)

        if item["question_type"] == "unanswerable":
            unanswerable_count += 1
            if refused:
                correct_refusals += 1
            r1 = r3 = r5 = mrr = None
        else:
            answerable_count += 1
            if refused:
                false_refusals += 1
            r1 = compute_recall_at_k(chunks, item["source_doc"], item["source_passage"], 1)
            r3 = compute_recall_at_k(chunks, item["source_doc"], item["source_passage"], 3)
            r5 = compute_recall_at_k(chunks, item["source_doc"], item["source_passage"], 5)
            mrr = compute_mrr(chunks, item["source_doc"], item["source_passage"])

        corr_score, corr_rationale = judge_correctness(
            pipeline.llm, item["question"], item["ground_truth_answer"], answer
        )
        faithful_score, faithful_rationale = judge_faithfulness(
            pipeline.llm, answer, selected_chunks
        )

        rows.append(
            {
                "id": item["id"],
                "question_type": item["question_type"],
                "question": item["question"],
                "answer": answer,
                "recall@1": r1,
                "recall@3": r3,
                "recall@5": r5,
                "mrr": mrr,
                "correctness": corr_score,
                "correctness_rationale": corr_rationale,
                "faithful": faithful_score,
                "faithful_rationale": faithful_rationale,
                "refused": refused,
                "latency_s": result["latency_s"],
                "input_tokens": result["input_tokens"],
                "output_tokens": result["output_tokens"],
            }
        )

    def _avg(key: str) -> float:
        vals = [r[key] for r in rows if r[key] is not None]
        return round(sum(vals) / len(vals), 4) if vals else 0.0

    summary = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "split": split,
        "num_questions": len(rows),
        "recall@1": _avg("recall@1"),
        "recall@3": _avg("recall@3"),
        "recall@5": _avg("recall@5"),
        "mrr": _avg("mrr"),
        "avg_correctness": _avg("correctness"),
        "faithfulness_rate": _avg("faithful"),
        "refusal_accuracy": round(correct_refusals / unanswerable_count, 4) if unanswerable_count else 0.0,
        "false_refusal_rate": round(false_refusals / answerable_count, 4) if answerable_count else 0.0,
        "avg_latency_s": _avg("latency_s"),
        "avg_input_tokens": _avg("input_tokens"),
        "avg_output_tokens": _avg("output_tokens"),
        "config": pipeline.cfg,
    }

    out_dir = Path(results_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    json_path = out_dir / f"eval_{split}_{ts}.json"
    json_path.write_text(
        json.dumps({"summary": summary, "results": rows}, indent=2),
        encoding="utf-8",
    )

    csv_path = out_dir / f"eval_{split}_{ts}.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print("\n=== Evaluation Summary ===")
    for k, v in summary.items():
        if k != "config":
            print(f"  {k}: {v}")
    print(f"\nSaved JSON: {json_path}")
    print(f"Saved CSV:  {csv_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run RAG evaluation harness.")
    parser.add_argument("--config", default="config.yaml", help="Path to config.yaml")
    parser.add_argument("--eval-set", default="eval/eval_set.json", help="Path to eval_set.json")
    parser.add_argument("--split", default="dev", choices=["dev", "test"], help="Dataset split")
    args = parser.parse_args()
    run_eval(config_path=args.config, eval_set_path=args.eval_set, split=args.split)
