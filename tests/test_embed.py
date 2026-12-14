import datetime as dt

import duckdb
import pytest

from rag import embed


def make_con(n=5):
    con = duckdb.connect()
    con.execute("create schema rag")
    con.execute("create table rag.chunk (chunk_id varchar, embed_text varchar)")
    con.executemany("insert into rag.chunk values (?,?)", [(f"c{i}", f"text {i}") for i in range(n)])
    return con


def fake(texts):
    return [[float(len(t)), 1.0, 0.5] for t in texts]


def test_embeds_every_chunk_in_batches():
    con = make_con(5)
    calls = []
    result = embed.run(con, embedder=lambda t: calls.append(len(t)) or fake(t), batch=2)
    assert calls == [2, 2, 1]
    assert result["total"] == 5 and result["dimensions"] == 3


def test_rerun_only_does_missing_chunks():
    con = make_con(4)
    embed.run(con, embedder=fake, batch=2)
    con.execute("insert into rag.chunk values ('c9', 'new text')")
    calls = []
    result = embed.run(con, embedder=lambda t: calls.append(t) or fake(t), batch=2)
    assert calls == [["new text"]] and result["embedded_now"] == 1 and result["total"] == 5


def test_crash_keeps_finished_batches():
    con = make_con(4)
    state = {"n": 0}

    def flaky(texts):
        state["n"] += 1
        if state["n"] == 2:
            raise RuntimeError("model stopped")
        return fake(texts)

    with pytest.raises(RuntimeError):
        embed.run(con, embedder=flaky, batch=2)
    assert con.execute("select count(*) from rag.chunk_embedding").fetchone()[0] == 2
    embed.run(con, embedder=fake, batch=2)
    assert con.execute("select count(*) from rag.chunk_embedding").fetchone()[0] == 4


def test_embeddings_of_removed_chunks_are_dropped():
    con = make_con(3)
    embed.run(con, embedder=fake)
    con.execute("delete from rag.chunk where chunk_id = 'c0'")
    embed.run(con, embedder=fake)
    assert con.execute("select count(*) from rag.chunk_embedding").fetchone()[0] == 2


def test_wrong_vector_count_is_an_error(monkeypatch):
    class R:
        def raise_for_status(self): pass
        def json(self): return {"embeddings": [[1.0]]}
    monkeypatch.setattr(embed.requests, "post", lambda *a, **k: R())
    with pytest.raises(RuntimeError):
        embed.ollama_embed(["a", "b"])


def test_limit_does_only_part_and_reports_what_is_left():
    con = make_con(5)
    first = embed.run(con, embedder=fake, batch=2, limit=3)
    assert first["embedded_now"] == 3 and first["left"] == 2 and first["total"] == 3
    second = embed.run(con, embedder=fake, batch=2, limit=3)
    assert second["embedded_now"] == 2 and second["left"] == 0 and second["total"] == 5
