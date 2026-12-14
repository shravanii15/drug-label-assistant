"""Chunk the canonical labels and store the chunks in the warehouse.

Only the one canonical label per drug is chunked, because that is the label the
assistant answers from. Rebuilding replaces the table, so it is safe to repeat.

Run from the project root:  python -m rag.build_chunks
"""
from __future__ import annotations

import duckdb

from ingest.load_duckdb import WAREHOUSE, connect
from rag.chunking import chunk_id, chunk_text, embed_text

SCHEMA = """
create schema if not exists rag;
create or replace table rag.chunk (
    chunk_id varchar primary key,
    snapshot_date date not null,
    label_key varchar not null,
    drug varchar not null,
    set_id varchar not null,
    section_name varchar not null,
    chunk_index integer not null,
    text varchar not null,
    embed_text varchar not null,
    word_count integer not null
);
"""

SOURCE = """
select s.label_key, s.snapshot_date, s.drug, s.set_id, s.section_name, s.section_text
from marts.label_section as s
join marts.canonical_label as c using (label_key)
order by s.drug, s.section_name
"""


def build(con: duckdb.DuckDBPyConnection) -> dict:
    rows = con.execute(SOURCE).fetchall()
    chunks = []
    for label_key, snapshot_date, drug, set_id, section, text in rows:
        for index, piece in enumerate(chunk_text(text)):
            chunks.append((
                chunk_id(label_key, section, index), snapshot_date, label_key, drug, set_id,
                section, index, piece, embed_text(drug, section, piece), len(piece.split()),
            ))
    con.execute(SCHEMA)
    con.executemany("insert into rag.chunk values (?,?,?,?,?,?,?,?,?,?)", chunks)
    stats = con.execute(
        "select count(*), count(distinct drug), min(word_count), cast(median(word_count) as integer), "
        "max(word_count) from rag.chunk").fetchone()
    return {"sections": len(rows), "chunks": stats[0], "drugs": stats[1],
            "min_words": stats[2], "median_words": stats[3], "max_words": stats[4]}


if __name__ == "__main__":
    result = build(connect(WAREHOUSE))
    print(result)
