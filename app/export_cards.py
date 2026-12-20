"""Turn the saved answers (data/cards/answers.jsonl) into page data.

Writes, under app/site/data:
  cards/<drug>.json   the four answers for one drug, each with its label quote
  cards_index.json    which drugs have a card
  results.json        counts for the Results page, computed from the answers file

An answer is SHOWN as an answer only when it is "answered" and every number in it also
appears in the label text it cites. Anything else is shown as "not stated" or "could not
be checked", never as an answer. Every count comes from the file; nothing is typed in.

Run from the project root:  python -m app.export_cards
"""
from __future__ import annotations

import collections
import json
import re
from pathlib import Path

from app.export_passages import slug
from rag.make_cards import QUESTIONS

ROOT = Path(__file__).resolve().parents[1]
ANSWERS = ROOT / "data" / "cards" / "answers.jsonl"
OUT_DIR = ROOT / "app" / "site" / "data"

TITLES = {"use": "What it is used for", "dose": "Usual dose and how it is taken",
          "avoid": "Who should not take it", "interactions": "What not to take with it"}


def read_answers(path: Path = ANSWERS) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def tidy(text: str) -> str:
    """Collapse a citation the model repeated back to back, "[1]  [1]" -> "[1]"."""
    return re.sub(r"(\[\d+(?:,\s*\d+)*\])(?:\s*\1)+", r"\1", text).strip()


CLEAN_END = re.compile(r"[.!?)\]]\s*$")
SENTENCE_END = re.compile(r"[.!?](?:\s*\[\d+(?:,\s*\d+)*\])?")


def complete(text: str) -> tuple[str, bool]:
    """Drop an unfinished last sentence (the model hit its length limit). Returns (text, was_cut)."""
    t = tidy(text)
    if CLEAN_END.search(t):
        return t, False
    ends = [m.end() for m in SENTENCE_END.finditer(t)]
    return (t[: ends[-1]].strip() if ends else ""), True


def view(record: dict) -> dict:
    """What the page needs for one answer, with an explicit display state."""
    answered = record["status"] == "answered"
    text, cut = complete(record["text"]) if answered else ("", False)
    if answered and record.get("numbers_ok") is True and (not cut or re.search(r"\[\d+", text)):
        state = "answer"
    elif answered:
        state = "unchecked"          # a number in the answer is not in the cited text
    else:
        state = "not_stated"
    return {"qid": record["qid"], "title": TITLES[record["qid"]], "question": record["question"], "state": state,
            "reason": record["reason"], "text": text if state == "answer" else "", "cut": cut and state == "answer",
            "sources": record["sources"] if state != "not_stated" else []}


def summarize(records: list[dict]) -> dict:
    total = len(records)
    by_state = collections.Counter(view(r)["state"] for r in records)
    per_q = {}
    for qid in QUESTIONS:
        rs = [r for r in records if r["qid"] == qid]
        c = collections.Counter(view(r)["state"] for r in rs)
        per_q[qid] = {"title": TITLES[qid], "total": len(rs), "answer": c["answer"],
                      "unchecked": c["unchecked"], "not_stated": c["not_stated"]}
    seconds = [r["seconds"] for r in records if r.get("seconds") is not None]
    return {
        "total_answers": total, "drugs": len({r["drug"] for r in records}),
        "cut_short": sum(1 for r in records if r["status"] == "answered" and complete(r["text"])[1]),
        "redone_after_gate": sum(1 for r in records if r.get("first_run_reason") == "weak_match"),
        "states": {k: by_state[k] for k in ("answer", "unchecked", "not_stated")},
        "reasons": dict(collections.Counter(r["reason"] for r in records)),
        "per_question": per_q,
        "models": sorted({r["model"] for r in records}), "runtimes": sorted({r.get("runtime", "unknown") for r in records}),
        "generated_on": sorted({r["generated_on"] for r in records}),
        "median_seconds": sorted(seconds)[len(seconds) // 2] if seconds else None,
    }


def still_current(records: list[dict], current_set_ids: dict[str, str]) -> list[dict]:
    """Keep only answers written from the label the site now shows for that drug.

    If the label chosen for a drug changed after the answers were written (for
    example the tablet label replaced an injection label), the old answer would
    describe a different product, so it is not shown.
    """
    stale = {r["drug"] for r in records
             if any(s.get("set_id") != current_set_ids.get(r["drug"]) for s in r.get("sources", []))}
    return [r for r in records if r["drug"] not in stale]


def export(records: list[dict], out_dir: Path = OUT_DIR, shown: list[dict] | None = None) -> dict:
    cards = out_dir / "cards"
    cards.mkdir(parents=True, exist_ok=True)
    for stale in cards.glob("*.json"):
        stale.unlink()
    dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    by_drug: dict[str, list[dict]] = {}
    for r in (records if shown is None else shown):
        by_drug.setdefault(r["drug"], []).append(r)
    order = list(QUESTIONS)
    for drug, rs in by_drug.items():
        rs.sort(key=lambda r: order.index(r["qid"]))
        (cards / f"{slug(drug)}.json").write_text(dump({"drug": drug, "answers": [view(r) for r in rs]}), encoding="utf-8")
    (out_dir / "cards_index.json").write_text(dump({"drugs": sorted(by_drug)}), encoding="utf-8")
    summary = summarize(records)
    (out_dir / "results.json").write_text(dump(summary), encoding="utf-8")
    return summary


if __name__ == "__main__":
    recs = read_answers()
    if not recs:
        raise SystemExit(f"no answers yet at {ANSWERS}")
    import duckdb
    con = duckdb.connect(str(ROOT / "data" / "warehouse.duckdb"), read_only=True)
    now = dict(con.execute("select drug, set_id from marts.canonical_label").fetchall())
    keep = still_current(recs, now)
    print({"hidden_drugs": len({r["drug"] for r in recs}) - len({r["drug"] for r in keep})})
    print(export(recs, shown=keep))
