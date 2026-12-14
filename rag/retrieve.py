"""Find the label passages that best match a question, for one chosen drug.

Searching inside the chosen drug avoids mixing in other drugs' labels (for
example a metformin question surfacing a glyburide dosing passage).
"""
from __future__ import annotations

from dataclasses import dataclass

import duckdb

SQL = """
select c.chunk_id, c.drug, c.section_name, c.text, c.set_id,
       list_cosine_similarity(e.embedding, ?::float[]) as score
from rag.chunk_embedding e
join rag.chunk c using (chunk_id)
where c.drug = ? and e.model = ?
order by score desc, c.chunk_id
limit ?
"""


@dataclass(frozen=True)
class Passage:
    chunk_id: str
    drug: str
    section: str
    text: str
    set_id: str
    score: float


def drugs(con: duckdb.DuckDBPyConnection) -> list[str]:
    return [r[0] for r in con.execute("select distinct drug from rag.chunk order by 1").fetchall()]


def retrieve(con: duckdb.DuckDBPyConnection, query_vector: list[float], drug: str,
             k: int = 4, model: str = "nomic-embed-text") -> list[Passage]:
    rows = con.execute(SQL, [query_vector, drug, model, k]).fetchall()
    return [Passage(cid, d, sec, text, sid, float(score)) for cid, d, sec, text, sid, score in rows]
