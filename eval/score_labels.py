"""Score a labeled sample: how often answers are right, and how well the number check spots the wrong ones.

Labels: correct / partial / wrong, judged against the label text the answer cited.
Input rows carry `labeled_by`; the report repeats it so a model-labeled result is never mistaken for a human one.
Run: python -m eval.score_labels [path]
"""
from __future__ import annotations

import collections
import json
import random
import sys
from pathlib import Path

DEFAULT = Path("eval/claude_labels.jsonl")


def read(path: Path) -> list[dict]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [r for r in rows if r.get("label") in ("correct", "partial", "wrong")]


def bootstrap_ci(values: list[int], n: int = 5000, seed: int = 7) -> tuple[float, float]:
    """95% interval for the mean of 0/1 values, by resampling."""
    rng = random.Random(seed)
    means = sorted(sum(rng.choices(values, k=len(values))) / len(values) for _ in range(n))
    return means[int(0.025 * n)], means[int(0.975 * n)]


def rate(values: list[int]) -> dict:
    if not values:
        return {"n": 0, "rate": None, "ci": None}
    return {"n": len(values), "rate": sum(values) / len(values), "ci": bootstrap_ci(values)}


def score(rows: list[dict]) -> dict:
    by_label = collections.Counter(r["label"] for r in rows)
    out = {"n": len(rows), "labeled_by": sorted({r.get("labeled_by", "unknown") for r in rows}), "labels": dict(by_label),
           "correct": rate([r["label"] == "correct" for r in rows]),
           "not_wrong": rate([r["label"] != "wrong" for r in rows]),
           "by_question": {q: rate([r["label"] == "correct" for r in rows if r["qid"] == q]) for q in ("use", "dose", "avoid", "interactions")}}
    flagged = [r for r in rows if r["numbers_ok"] is False]
    wrong = [r for r in rows if r["label"] == "wrong"]
    imperfect = [r for r in rows if r["label"] != "correct"]
    out["number_check"] = {
        "flagged": len(flagged),
        "flagged_not_correct": sum(r["label"] != "correct" for r in flagged),
        "wrong_total": len(wrong), "wrong_caught": sum(r["numbers_ok"] is False for r in wrong),
        "imperfect_total": len(imperfect), "imperfect_caught": sum(r["numbers_ok"] is False for r in imperfect)}
    return out


def main(path: Path = DEFAULT) -> None:
    print(json.dumps(score(read(path)), indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT)
