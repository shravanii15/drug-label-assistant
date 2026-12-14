"""Embed the chunks with a local Ollama model, in small batches that save progress.

Embeddings go in their own table (rag.chunk_embedding) so rebuilding the chunks
does not lose them. A chunk is embedded once per model; re-running only does the
missing ones, so a crash or a stop loses at most one batch.

Run from the project root:  python -m rag.embed [--limit N]
With --limit, only N chunks are done per run and the model is unloaded from memory
at the end, so a long job can be done in short sessions.
"""
from __future__ import annotations

import argparse
import time
from typing import Callable

import duckdb
import requests

from ingest.load_duckdb import WAREHOUSE, connect
from tools.preflight import require_headroom

MODEL = "nomic-embed-text"
URL = "http://localhost:11434/api/embed"
BATCH = 16
MIN_RAM_GB = 1.5  # lowered from the 2.5 default on the user's approval, for this small model only

SCHEMA = """
create schema if not exists rag;
create table if not exists rag.chunk_embedding (
    chunk_id varchar not null,
    model varchar not null,
    embedding float[] not null,
    primary key (chunk_id, model)
);
"""

Embedder = Callable[[list[str]], list[list[float]]]


def ollama_embed(texts: list[str], model: str = MODEL) -> list[list[float]]:
    # Ollama's default context is 2048 tokens; chunks are at most ~290 words.
    response = requests.post(URL, json={"model": model, "input": texts}, timeout=120)
    response.raise_for_status()
    vectors = response.json()["embeddings"]
    if len(vectors) != len(texts):
        raise RuntimeError(f"asked for {len(texts)} embeddings, got {len(vectors)}")
    return vectors


def unload_model(model: str = MODEL) -> None:
    """Ask Ollama to drop the model from RAM now (it does not stop Ollama itself)."""
    try:
        requests.post(URL, json={"model": model, "input": [], "keep_alive": 0}, timeout=30)
    except requests.RequestException:
        pass


def pending(con: duckdb.DuckDBPyConnection, model: str = MODEL) -> list[tuple[str, str]]:
    return con.execute(
        "select c.chunk_id, c.embed_text from rag.chunk c "
        "where not exists (select 1 from rag.chunk_embedding e "
        "where e.chunk_id = c.chunk_id and e.model = ?) order by c.chunk_id", [model]).fetchall()


def run(con: duckdb.DuckDBPyConnection, embedder: Embedder = ollama_embed, model: str = MODEL,
        batch: int = BATCH, guard: Callable[[], object] | None = None,
        limit: int | None = None) -> dict:
    con.execute(SCHEMA)
    # Drop embeddings for chunks that no longer exist (chunks were rebuilt).
    con.execute("delete from rag.chunk_embedding where chunk_id not in (select chunk_id from rag.chunk)")
    todo = pending(con, model)
    remaining_after = max(len(todo) - limit, 0) if limit else 0
    if limit:
        todo = todo[:limit]
    started = time.time()
    for start in range(0, len(todo), batch):
        if guard:
            guard()
        part = todo[start:start + batch]
        vectors = embedder([text for _, text in part])
        con.executemany("insert into rag.chunk_embedding values (?,?,?)",
                        [(cid, model, vec) for (cid, _), vec in zip(part, vectors)])
        done = min(start + batch, len(todo))
        if (start // batch) % 10 == 0 or done == len(todo):
            print(f"  {done}/{len(todo)} embedded ({time.time() - started:.0f}s)", flush=True)
    total, dims = con.execute(
        "select count(*), max(array_length(embedding)) from rag.chunk_embedding where model = ?",
        [model]).fetchone()
    return {"embedded_now": len(todo), "left": remaining_after, "total": total, "dimensions": dims,
            "seconds": round(time.time() - started, 1)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None, help="embed at most this many chunks")
    args = parser.parse_args()
    require_headroom(min_ram_gb=MIN_RAM_GB)
    con = connect(WAREHOUSE)
    con.execute("set memory_limit = '1GB'")
    con.execute("set threads = 1")
    try:
        print(run(con, guard=lambda: require_headroom(min_ram_gb=1.0), limit=args.limit))
    finally:
        if args.limit:
            unload_model()
