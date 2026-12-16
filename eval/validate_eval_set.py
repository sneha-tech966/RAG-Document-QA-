"""Schema validator for eval/eval_set.json."""

import argparse
import json
import sys
from pathlib import Path

REQUIRED_FIELDS = {
    "id",
    "question",
    "ground_truth_answer",
    "source_doc",
    "source_passage",
    "question_type",
    "split",
}
UNANSWERABLE_TYPES = {"unanswerable", "adversarial", "false_premise"}
VALID_SPLITS = {"dev", "test"}


def validate_eval_set(path: str | Path = "eval/eval_set.json") -> list[str]:
    """Validate eval_set.json schema and return a list of error messages."""
    file_path = Path(path)
    if not file_path.exists():
        return [f"File not found: {file_path}"]

    try:
        data = json.loads(file_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"Invalid JSON: {exc}"]

    if not isinstance(data, list):
        return ["eval_set.json must be a JSON list of objects."]

    errors: list[str] = []
    seen_ids: set[str] = set()

    for idx, item in enumerate(data):
        if not isinstance(item, dict):
            errors.append(f"Entry {idx} is not a JSON object.")
            continue

        missing = REQUIRED_FIELDS - set(item.keys())
        if missing:
            errors.append(f"Entry {idx} ({item.get('id', '?')}) missing fields: {sorted(missing)}")

        entry_id = item.get("id")
        if entry_id in seen_ids:
            errors.append(f"Duplicate id: {entry_id}")
        elif entry_id:
            seen_ids.add(entry_id)

        q_type = item.get("question_type")
        if not isinstance(q_type, str) or not q_type.strip():
            errors.append(f"Entry {entry_id}: missing question_type")

        split = item.get("split")
        if split not in VALID_SPLITS:
            errors.append(f"Entry {entry_id}: invalid split '{split}'")

        if q_type not in UNANSWERABLE_TYPES and not item.get("source_doc"):
            errors.append(f"Entry {entry_id}: answerable question must have source_doc")

    return errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Validate eval_set.json schema.")
    parser.add_argument("--path", default="eval/eval_set.json", help="Path to eval_set.json")
    args = parser.parse_args()

    errs = validate_eval_set(args.path)
    if errs:
        print("Validation FAILED:")
        for e in errs:
            print(f"  - {e}")
        sys.exit(1)

    data = json.loads(Path(args.path).read_text(encoding="utf-8"))
    print(f"Validation PASSED: {len(data)} entries in {args.path}.")
