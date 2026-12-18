"""Draw a second random sample of answers, none of which were in the first one, for testing frozen detectors.

Run: python -m eval.make_fresh_sample   (writes eval/sample_fresh.jsonl)
"""
from __future__ import annotations

import json
from pathlib import Path

from eval.make_label_sample import item, pick, read

SEED = 20261219
FIRST = Path("eval/sample.jsonl")
OUT = Path("eval/sample_fresh.jsonl")


def used_pairs(path: Path = FIRST) -> set[tuple[str, str]]:
    return {(r["drug"], r["qid"]) for r in (json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip())}


def draw(records: list[dict], used: set[tuple[str, str]], seed: int = SEED) -> list[dict]:
    fresh = [r for r in records if (r["drug"], r["qid"]) not in used]
    return [item(r, i) for i, r in enumerate(pick(fresh, seed=seed))]


def main() -> None:
    sample = draw(read(), used_pairs())
    OUT.write_text("\n".join(json.dumps(s) for s in sample), encoding="utf-8")
    print(f"{len(sample)} fresh answers -> {OUT}")


if __name__ == "__main__":
    main()
