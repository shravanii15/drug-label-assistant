"""Write the data for the Detector Lab page: 200 labeled answers with the label text they cited and each check's raw signal.

Reads the two labeled samples under eval/. Writes app/site/data/lab.json. Nothing is typed by hand.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from eval.run_detectors import FRESH_LABELS, FRESH_SAMPLE, LABELS, SAMPLE, load

OUT = Path("app/site/data/lab.json")
QUOTE_CHARS = 1000


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"\s*\[[\d,\s]+\]", "", text)).strip()


def build_batch(name: str, sample: Path, labels: Path) -> list[dict]:
    items = {(r := json.loads(l))["id"]: r for l in sample.read_text(encoding="utf-8").splitlines() if l.strip()}
    out = []
    for row in load(sample, labels):
        it = items[row["id"]]
        quotes = [{"section": q["section"], "text": clean(q["quote"])[:QUOTE_CHARS]} for q in it["quotes"][:2]]
        out.append({"id": f"{name}{row['id']}", "batch": name, "drug": it["drug"], "qid": it["qid"], "question": it["question"],
                    "answer": clean(it["answer"]), "quotes": quotes, "label": row["label"],
                    "numbers": row["numbers"], "stray": row["stray"], "over": row["over"], "ground": round(row["ground"], 3), "words": row["words"]})
    return out


def build() -> dict:
    items = build_batch("a", SAMPLE, LABELS) + build_batch("b", FRESH_SAMPLE, FRESH_LABELS)
    return {"labeled_by": "claude", "frozen_overlap_threshold": 0.7, "items": items}


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(build(), separators=(",", ":")), encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
