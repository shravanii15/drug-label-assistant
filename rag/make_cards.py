"""Write the plain-language answers for each drug's page, ahead of time, with the local model.

Four standard questions per drug. For each one the best passages are pulled from the
matching label section, the model writes a short answer that must cite them, and the
result is saved as one line of data/cards/answers.jsonl the moment it is done. A rerun
skips what is already saved, so a stop loses at most one answer.

Every record keeps the passages it used, the status (answered or refused and why), and
a cheap check: every number in the answer must also appear in the cited label text.
An answer that fails the number check is kept in the file (it is a natural failure
for the evaluation) but the page does not show it as an answer.

Heavy: the 3B model needs about 2.5 GB of free RAM. Run in short sessions:
    python -m rag.make_cards --limit 40
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import time
from pathlib import Path
from typing import Callable

import duckdb
import requests

from rag.answer import GENERATE_URL, GENERATOR, MIN_SCORE, Answer, answer, build_prompt
from rag.embed import MODEL as EMBED_MODEL, ollama_embed, unload_model
from rag.retrieve import Passage
from ingest.load_duckdb import WAREHOUSE
from tools.preflight import require_headroom

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "cards" / "answers.jsonl"
K = 3                       # passages given to the model
START_RAM_GB = 2.5          # the 3B model needs room; the project default for heavy jobs
RUN_RAM_GB = 0.5            # in-run floor, checked after the model is already loaded

# id -> (question shown to the model, generic form used to find passages, label sections to search)
QUESTIONS = {
    "use": ("What is {drug} used for?", "What is it used for?", ("indications_and_usage",)),
    "dose": ("What is the usual dose of {drug} and how is it taken?", "What is the usual dose and how is it taken?",
             ("dosage_and_administration", "dosage_and_administration_tables")),
    "avoid": ("Who should not take {drug}?", "Who should not take it?", ("contraindications",)),
    "interactions": ("What should not be taken together with {drug}?", "What other drugs interact with it?",
                     ("drug_interactions", "drug_interactions_tables")),
}

Generator = Callable[[str], str]
Embedder = Callable[[list[str]], list[list[float]]]

NUMBER = re.compile(r"(?<![\w.])\d+(?:[.,]\d+)?(?![\w])")


def numbers_in(text: str) -> set[str]:
    """Numbers in a text, ignoring citation markers such as [1]."""
    return {n.replace(",", "") for n in NUMBER.findall(re.sub(r"\[\d+\]", " ", text))}


def numbers_supported(answer_text: str, quotes: list[str]) -> bool:
    """True when every number in the answer also appears in the passages it cites."""
    allowed = set()
    for q in quotes:
        allowed |= numbers_in(q)
    return numbers_in(answer_text) <= allowed


def query_vectors(embedder: Embedder = ollama_embed) -> dict[str, list[float]]:
    ids = list(QUESTIONS)
    vectors = embedder([QUESTIONS[i][1] for i in ids])
    return dict(zip(ids, vectors))


def passages_in_label_order(con: duckdb.DuckDBPyConnection, drug: str, sections: tuple[str, ...], k: int) -> list[Passage]:
    """The first k passages of the section in the order the label prints them (no embedding model needed).
    Labels open a section with its main statement, so this suits the four fixed questions."""
    marks = ",".join("?" for _ in sections)
    rows = con.execute(
        f"""select chunk_id, drug, section_name, text, set_id from rag.chunk
            where drug = ? and section_name in ({marks})
            order by section_name, chunk_index limit ?""", [drug, *sections, k]).fetchall()
    return [Passage(cid, d, sec, text, sid, 1.0) for cid, d, sec, text, sid in rows]


def passages_for(con: duckdb.DuckDBPyConnection, vector: list[float], drug: str, sections: tuple[str, ...],
                 k: int = K) -> list[Passage]:
    marks = ",".join("?" for _ in sections)
    rows = con.execute(
        f"""select c.chunk_id, c.drug, c.section_name, c.text, c.set_id,
                   list_cosine_similarity(e.embedding, ?::float[]) as score
            from rag.chunk_embedding e join rag.chunk c using (chunk_id)
            where c.drug = ? and e.model = ? and c.section_name in ({marks})
            order by score desc, c.chunk_id limit ?""",
        [vector, drug, EMBED_MODEL, *sections, k]).fetchall()
    return [Passage(cid, d, sec, text, sid, float(score)) for cid, d, sec, text, sid, score in rows]


def drugs_to_do(con: duckdb.DuckDBPyConnection) -> list[str]:
    return [r[0] for r in con.execute(
        "select generic_name from marts.dim_drug where review_status = 'human_verified' order by generic_name").fetchall()]


def done_pairs(path: Path = OUT) -> set[tuple[str, str]]:
    if not path.exists():
        return set()
    out = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            out.add((r["drug"], r["qid"]))
    return out


def pending(con: duckdb.DuckDBPyConnection, path: Path = OUT) -> list[tuple[str, str]]:
    done = done_pairs(path)
    return [(d, q) for d in drugs_to_do(con) for q in QUESTIONS if (d, q) not in done]


def record(drug: str, qid: str, result: Answer, passages: list[Passage], seconds: float, model: str,
           runtime: str = "local laptop (CPU)", min_score: float = MIN_SCORE) -> dict:
    quotes = [s.quote for s in result.sources]
    return {
        "drug": drug, "qid": qid, "question": QUESTIONS[qid][0].format(drug=drug),
        "status": result.status, "reason": result.reason, "text": result.text, "raw_reply": result.raw_reply,
        "numbers_ok": numbers_supported(result.text, quotes) if result.status == "answered" else None,
        "top_score": result.top_score,
        "sources": [{"n": s.number, "section": s.section, "set_id": s.set_id, "quote": s.quote} for s in result.sources],
        "retrieved": [{"chunk_id": p.chunk_id, "section": p.section, "score": round(p.score, 4)} for p in passages],
        "model": model, "runtime": runtime, "min_score": min_score, "seconds": round(seconds, 1),
        "generated_on": dt.date.today().isoformat(),
    }


def run(con: duckdb.DuckDBPyConnection, generate: Generator, vectors: dict[str, list[float]], path: Path = OUT,
        limit: int | None = None, guard: Callable[[], None] | None = None, model: str = GENERATOR) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    todo = pending(con, path)
    total_pending = len(todo)
    if limit is not None:
        todo = todo[:limit]
    started = time.time()
    done = 0
    with path.open("a", encoding="utf-8") as fh:
        for drug, qid in todo:
            if guard:
                guard()
            question, _, sections = QUESTIONS[qid]
            passages = passages_for(con, vectors[qid], drug, sections)
            t = time.time()
            result = answer(question.format(drug=drug), drug, passages, generate)
            fh.write(json.dumps(record(drug, qid, result, passages, time.time() - t, model), ensure_ascii=False) + "\n")
            fh.flush()
            done += 1
            print(f"  {done}/{len(todo)} {drug} / {qid}: {result.status} ({result.reason}) {time.time() - t:.0f}s", flush=True)
    return {"written_now": done, "left": total_pending - done, "seconds": round(time.time() - started, 1)}


def export_inputs(con: duckdb.DuckDBPyConnection, vectors: dict[str, list[float]] | None, path: Path, k: int = K,
                  label_order: bool = False) -> int:
    """Write every (drug, question) with its retrieved passages, so the writing step can run elsewhere."""
    path.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with path.open("w", encoding="utf-8") as fh:
        for drug in drugs_to_do(con):
            for qid, (question, _, sections) in QUESTIONS.items():
                ps = passages_in_label_order(con, drug, sections, k) if label_order else passages_for(con, vectors[qid], drug, sections, k)
                fh.write(json.dumps({"drug": drug, "qid": qid, "passages": [
                    {"chunk_id": p.chunk_id, "section": p.section, "text": p.text, "set_id": p.set_id, "score": p.score}
                    for p in ps]}, ensure_ascii=False) + "\n")
                n += 1
    return n


def run_from_inputs(inputs: Path, generate: Generator, path: Path, limit: int | None = None,
                    guard: Callable[[], None] | None = None, model: str = GENERATOR, runtime: str = "other",
                    min_score: float = MIN_SCORE) -> dict:
    """Same as run(), but the passages come from an inputs file made by export_inputs."""
    done = done_pairs(path)
    todo = []
    for line in inputs.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            if (r["drug"], r["qid"]) not in done:
                todo.append(r)
    total_pending = len(todo)
    if limit is not None:
        todo = todo[:limit]
    path.parent.mkdir(parents=True, exist_ok=True)
    started = time.time()
    count = 0
    with path.open("a", encoding="utf-8") as fh:
        for r in todo:
            if guard:
                guard()
            ps = [Passage(p["chunk_id"], r["drug"], p["section"], p["text"], p["set_id"], p["score"]) for p in r["passages"]]
            t = time.time()
            result = answer(QUESTIONS[r["qid"]][0].format(drug=r["drug"]), r["drug"], ps, generate, min_score)
            fh.write(json.dumps(record(r["drug"], r["qid"], result, ps, time.time() - t, model, runtime, min_score),
                                ensure_ascii=False) + "\n")
            fh.flush()
            count += 1
            print(f"  {count}/{len(todo)} {r['drug']} / {r['qid']}: {result.status} ({result.reason}) {time.time() - t:.0f}s", flush=True)
    return {"written_now": count, "left": total_pending - count, "seconds": round(time.time() - started, 1)}


def weak_match_inputs(first_run: Path, inputs: Path, out: Path) -> int:
    """Inputs file holding only the questions the first run refused before asking the model."""
    redo = {(r["drug"], r["qid"]) for r in map(json.loads, filter(str.strip, first_run.read_text(encoding="utf-8").splitlines()))
            if r["reason"] == "weak_match"}
    n = 0
    with out.open("w", encoding="utf-8") as fh:
        for line in inputs.read_text(encoding="utf-8").splitlines():
            if line.strip() and (json.loads(line)["drug"], json.loads(line)["qid"]) in redo:
                fh.write(line + "\n")
                n += 1
    return n


def merge_runs(first_run: Path, second_run: Path, out: Path) -> dict:
    """The final answers: the second run replaces the first for the questions it redid.
    Replaced records are marked so the first-run refusal stays visible."""
    second = {(r["drug"], r["qid"]): r for r in map(json.loads, filter(str.strip, second_run.read_text(encoding="utf-8").splitlines()))}
    kept = replaced = 0
    with out.open("w", encoding="utf-8") as fh:
        for line in first_run.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            key = (r["drug"], r["qid"])
            if key in second:
                new = dict(second[key]); new["first_run_reason"] = r["reason"]; new["first_run_min_score"] = r.get("min_score", MIN_SCORE)
                fh.write(json.dumps(new, ensure_ascii=False) + "\n"); replaced += 1
            else:
                fh.write(line + "\n"); kept += 1
    return {"kept": kept, "replaced": replaced}


def make_generator(keep_alive: str = "15m", model: str = GENERATOR, num_ctx: int = 2048, num_predict: int = 160) -> Generator:
    def generate(prompt: str) -> str:
        r = requests.post(GENERATE_URL, timeout=900, json={
            "model": model, "prompt": prompt, "stream": False, "keep_alive": keep_alive,
            "options": {"temperature": 0, "num_ctx": num_ctx, "num_predict": num_predict, "num_thread": 4}})
        r.raise_for_status()
        return r.json()["response"]
    return generate


def unload_generator() -> None:
    requests.post(GENERATE_URL, json={"model": GENERATOR, "keep_alive": 0}, timeout=30)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None, help="answers to write this session")
    ap.add_argument("--export-inputs", type=Path, help="write the passages for every question to this file and stop")
    ap.add_argument("--from-inputs", type=Path, help="write answers from an inputs file (no warehouse needed)")
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--runtime", default="local laptop (CPU)", help="where the model ran, recorded in every answer")
    ap.add_argument("--k", type=int, default=K, help="passages per question when exporting inputs")
    ap.add_argument("--label-order", action="store_true", help="export the first k passages in label order (no embedding model)")
    ap.add_argument("--model", default=GENERATOR, help="Ollama model that writes the answers")
    ap.add_argument("--num-ctx", type=int, default=2048)
    ap.add_argument("--num-predict", type=int, default=160)
    ap.add_argument("--min-score", type=float, default=MIN_SCORE, help="refuse without asking the model below this match score")
    ap.add_argument("--no-ram-check", action="store_true", help="for a cloud machine, not the laptop")
    args = ap.parse_args()

    if args.export_inputs:
        con = duckdb.connect(str(WAREHOUSE), read_only=True)
        con.execute("set memory_limit = '1GB'")
        con.execute("set threads = 1")
        if args.label_order:
            vectors = None                        # no model needed
        else:
            require_headroom(min_ram_gb=1.5)      # only the small embedding model runs here
            vectors = query_vectors()
            unload_model()
        print({"inputs_written": export_inputs(con, vectors, args.export_inputs, k=args.k, label_order=args.label_order)})
    elif args.from_inputs:
        guard = None if args.no_ram_check else (lambda: require_headroom(min_ram_gb=RUN_RAM_GB))
        if not args.no_ram_check:
            require_headroom(min_ram_gb=START_RAM_GB)
        try:
            print(run_from_inputs(args.from_inputs, make_generator(model=args.model, num_ctx=args.num_ctx, num_predict=args.num_predict),
                                  args.out, limit=args.limit, guard=guard, runtime=args.runtime, min_score=args.min_score,
                                  model=args.model))
        finally:
            unload_generator()
    else:
        require_headroom(min_ram_gb=START_RAM_GB)
        con = duckdb.connect(str(WAREHOUSE), read_only=True)
        con.execute("set memory_limit = '1GB'")
        con.execute("set threads = 1")
        vectors = query_vectors()
        unload_model()                      # free the small embedding model before the 3B model loads
        try:
            print(run(con, make_generator(), vectors, path=args.out, limit=args.limit,
                      guard=lambda: require_headroom(min_ram_gb=RUN_RAM_GB)))
        finally:
            unload_generator()
