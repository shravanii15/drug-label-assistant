"""Compare cheap detectors on the labeled sample. Thresholds are chosen on one half and scored on the other.

Split: even ids are the tuning half, odd ids are held out. Target: answers that are not fully correct (partial or wrong),
and, separately, the wrong ones. Labels come from eval/claude_labels.jsonl (judged by Claude, not a person).
Run: python -m eval.run_detectors
"""
from __future__ import annotations

import json
import random
from pathlib import Path

from eval.detectors import grounding, overstated, stray_text, word_count

SAMPLE = Path("eval/sample.jsonl")
LABELS = Path("eval/claude_labels.jsonl")
OUT = Path("eval/results_detectors.json")
FRESH_SAMPLE = Path("eval/sample_fresh.jsonl")
FRESH_LABELS = Path("eval/claude_labels_fresh.jsonl")
FRESH_OUT = Path("eval/results_fresh.json")


def load(sample: Path = SAMPLE, labels: Path = LABELS) -> list[dict]:
    items = {(r := json.loads(l))["id"]: r for l in sample.read_text(encoding="utf-8").splitlines() if l.strip()}
    rows = []
    for l in labels.read_text(encoding="utf-8").splitlines():
        if not l.strip():
            continue
        lab = json.loads(l)
        it = items[lab["id"]]
        quotes = [q["quote"] for q in it["quotes"]]
        rows.append({"id": lab["id"], "label": lab["label"], "not_correct": lab["label"] != "correct", "wrong": lab["label"] == "wrong",
                     "numbers": it["numbers_ok"] is False, "ground": grounding(it["answer"], quotes, it["drug"]),
                     "stray": stray_text(it["answer"]), "over": overstated(it["answer"], quotes), "words": word_count(it["answer"])})
    return rows


def metrics(rows: list[dict], flag, target: str) -> dict:
    flagged = [r for r in rows if flag(r)]
    pos = [r for r in rows if r[target]]
    tp = sum(r[target] for r in flagged)
    return {"flagged": len(flagged), "caught": tp, "positives": len(pos),
            "recall": tp / len(pos) if pos else None, "precision": tp / len(flagged) if flagged else None}


def f1(m: dict) -> float:
    p, r = m["precision"], m["recall"]
    return 0.0 if not p or not r else 2 * p * r / (p + r)


def best_threshold(rows: list[dict], key: str, grid: list[float], below: bool) -> float:
    def flag_for(t):
        return (lambda r: r[key] < t) if below else (lambda r: r[key] > t)
    return max(grid, key=lambda t: f1(metrics(rows, flag_for(t), "not_correct")))


def recall_interval(rows: list[dict], flag, target: str, n: int = 4000, seed: int = 11) -> tuple[float, float] | None:
    pos = [r for r in rows if r[target]]
    if not pos:
        return None
    rng = random.Random(seed)
    vals = sorted(sum(flag(r) for r in rng.choices(pos, k=len(pos))) / len(pos) for _ in range(n))
    return vals[int(0.025 * n)], vals[int(0.975 * n)]


def detector_set(g_t: float, w_t: float, rand_flags: dict | None = None) -> dict:
    d = {}
    if rand_flags is not None:
        d["random (flags 20%)"] = lambda r: rand_flags[r["id"]]
    d[f"long answer (> {w_t} words)"] = lambda r: r["words"] > w_t
    d["number not in quote"] = lambda r: r["numbers"]
    d["stray model text"] = lambda r: r["stray"]
    d["'should not' but label only says monitor/caution"] = lambda r: r["over"]
    d[f"low word overlap with quote (< {g_t:.2f})"] = lambda r: r["ground"] < g_t
    d["cascade: any of the rule checks above (not random, not length)"] = lambda r: r["numbers"] or r["stray"] or r["over"] or r["ground"] < g_t
    return d


def run_fresh() -> dict:
    """Score the frozen detectors on a second sample. Thresholds come from the first run and are not re-tuned."""
    tuned = json.loads(OUT.read_text(encoding="utf-8"))["tuned"]
    rows = load(FRESH_SAMPLE, FRESH_LABELS)
    rng = random.Random(3)
    rand_flags = {r["id"]: rng.random() < 0.2 for r in rows}
    report = {"labeled_by": "claude", "n": len(rows), "frozen_thresholds": tuned,
              "labels": {k: sum(r["label"] == k for r in rows) for k in ("correct", "partial", "wrong")}, "detectors": {}}
    for name, flag in detector_set(tuned["overlap_threshold"], tuned["length_words"], rand_flags).items():
        entry = {}
        for target in ("not_correct", "wrong"):
            m = metrics(rows, flag, target)
            m["recall_ci"] = recall_interval(rows, flag, target)
            entry[target] = m
        report["detectors"][name] = entry
    FRESH_OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    import sys
    if "--fresh" in sys.argv:
        rep = run_fresh()
        print(rep["labels"], rep["frozen_thresholds"])
        for name, e in rep["detectors"].items():
            a, w = e["not_correct"], e["wrong"]
            fmt = lambda x: "-" if x is None else f"{x:.2f}"
            print(f"{name:66s} flagged {a['flagged']:2d} | not-correct {a['caught']}/{a['positives']} recall {fmt(a['recall'])} ci {[round(x,2) for x in a['recall_ci']]} prec {fmt(a['precision'])} | wrong {w['caught']}/{w['positives']}")
        return
    rows = load()
    tune = [r for r in rows if r["id"] % 2 == 0]
    held = [r for r in rows if r["id"] % 2 == 1]
    g_t = best_threshold(tune, "ground", [x / 20 for x in range(4, 19)], below=True)
    w_t = best_threshold(tune, "words", [30, 40, 50, 60, 70, 80], below=False)
    rate = sum(r["numbers"] for r in tune) / len(tune)
    rng = random.Random(3)
    rand_flags = {r["id"]: rng.random() < 0.2 for r in held}
    detectors = {
        "random (flags 20%)": lambda r: rand_flags[r["id"]],
        f"long answer (> {w_t} words)": lambda r: r["words"] > w_t,
        "number not in quote": lambda r: r["numbers"],
        "stray model text": lambda r: r["stray"],
        "'should not' but label only says monitor/caution": lambda r: r["over"],
        f"low word overlap with quote (< {g_t:.2f})": lambda r: r["ground"] < g_t,
        "cascade: any of the rule checks above (not random, not length)": lambda r: r["numbers"] or r["stray"] or r["over"] or r["ground"] < g_t,
    }
    report = {"labeled_by": "claude", "tuning_n": len(tune), "heldout_n": len(held), "tuned": {"overlap_threshold": g_t, "length_words": w_t},
              "heldout": {"not_correct": sum(r["not_correct"] for r in held), "wrong": sum(r["wrong"] for r in held)}, "detectors": {}}
    for name, flag in detectors.items():
        entry = {}
        for target in ("not_correct", "wrong"):
            m = metrics(held, flag, target)
            m["recall_ci"] = recall_interval(held, flag, target)
            entry[target] = m
        report["detectors"][name] = entry
    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report["tuned"]), "held-out:", report["heldout"])
    for name, e in report["detectors"].items():
        a, w = e["not_correct"], e["wrong"]
        fmt = lambda x: "-" if x is None else f"{x:.2f}"
        print(f"{name:66s} flagged {a['flagged']:2d} | not-correct recall {fmt(a['recall'])} prec {fmt(a['precision'])} | wrong recall {fmt(w['recall'])} ({w['caught']}/{w['positives']})")


if __name__ == "__main__":
    main()
