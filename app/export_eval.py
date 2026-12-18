"""Write the evaluation numbers for the Results page: accuracy of a labeled sample and the detector comparison.

Reads eval/claude_labels.jsonl and eval/results_detectors.json (run `python -m eval.run_detectors` first).
Writes app/site/data/evaluation.json. Nothing is typed by hand.
"""
from __future__ import annotations

import json
from pathlib import Path

from eval.score_labels import read, score

OUT = Path("app/site/data/evaluation.json")
DETECTORS = Path("eval/results_detectors.json")
LABELS = Path("eval/claude_labels.jsonl")
FRESH = Path("eval/results_fresh.json")


def build() -> dict:
    det = json.loads(DETECTORS.read_text(encoding="utf-8"))
    acc = score(read(LABELS))
    out = {"labeled_by": acc["labeled_by"], "accuracy": acc, "detectors": det}
    if FRESH.exists():
        out["fresh"] = json.loads(FRESH.read_text(encoding="utf-8"))
    return out


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(build(), indent=1), encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
