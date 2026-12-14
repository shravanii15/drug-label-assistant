import datetime as dt

import duckdb

from rag import build_chunks
from rag.chunking import (MAX_WORDS, OVERLAP_WORDS, TARGET_WORDS, chunk_id,
                          chunk_text, embed_text, split_sentences)


def sentence(i, words=12):
    return f"Sentence {i} " + " ".join(f"w{i}x{j}" for j in range(words - 2)) + "."


def make_text(n, words=12):
    return " ".join(sentence(i, words) for i in range(n))


def test_split_keeps_sentence_boundaries_and_paragraph_breaks():
    text = "Take with food. Do not crush.\n\nStop if rash appears. See a doctor."
    assert split_sentences(text) == ["Take with food.", "Do not crush.",
                                     "Stop if rash appears.", "See a doctor."]


def test_decimals_and_units_are_not_split():
    assert split_sentences("Give 2.5 mg daily. Max 10 mg.") == ["Give 2.5 mg daily.", "Max 10 mg."]


def test_short_text_is_one_chunk():
    assert chunk_text("One short sentence.") == ["One short sentence."]


def test_empty_text_gives_no_chunks():
    assert chunk_text("   \n\n  ") == []


def test_chunks_respect_size_limits():
    chunks = chunk_text(make_text(200))
    assert len(chunks) > 1
    for c in chunks:
        assert len(c.split()) <= max(TARGET_WORDS, MAX_WORDS) + OVERLAP_WORDS


def test_consecutive_chunks_overlap_by_whole_sentences():
    chunks = chunk_text(make_text(120))
    for first, second in zip(chunks, chunks[1:]):
        last_sentence = split_sentences(first)[-1]
        assert last_sentence in second


def test_every_sentence_appears_in_some_chunk():
    text = make_text(150)
    joined = " ".join(chunk_text(text))
    for s in split_sentences(text):
        assert s in joined


def test_one_huge_sentence_is_split_by_words():
    huge = "word " * 700
    chunks = chunk_text(huge.strip() + ".")
    assert len(chunks) >= 3
    assert all(len(c.split()) <= MAX_WORDS + OVERLAP_WORDS for c in chunks)


def test_chunking_is_deterministic():
    text = make_text(90)
    assert chunk_text(text) == chunk_text(text)
    assert chunk_id("k", "dosage", 2) == chunk_id("k", "dosage", 2)
    assert chunk_id("k", "dosage", 2) != chunk_id("k", "dosage", 3)


def test_embed_text_carries_drug_and_section():
    assert embed_text("warfarin", "drug_interactions", "Avoid aspirin.") == \
        "Drug: warfarin. Section: drug interactions. Avoid aspirin."


def test_build_only_chunks_canonical_labels():
    con = duckdb.connect(":memory:")
    con.execute("create schema marts")
    con.execute("""create table marts.label_section (label_key varchar, snapshot_date date, drug varchar,
        set_id varchar, section_name varchar, section_text varchar)""")
    con.execute("create table marts.canonical_label (label_key varchar)")
    d = dt.date(2026, 12, 1)
    con.executemany("insert into marts.label_section values (?,?,?,?,?,?)", [
        ("a|1", d, "aspirinlike", "1", "contraindications", "Do not use if allergic."),
        ("a|2", d, "aspirinlike", "2", "contraindications", "An older, non canonical label."),
        ("w|1", d, "warfarinlike", "3", "drug_interactions", make_text(80)),
    ])
    con.execute("insert into marts.canonical_label values ('a|1'), ('w|1')")
    result = build_chunks.build(con)
    assert result["sections"] == 2 and result["drugs"] == 2
    texts = [r[0] for r in con.execute("select text from rag.chunk").fetchall()]
    assert not any("older, non canonical" in t for t in texts)
    ids = [r[0] for r in con.execute("select chunk_id from rag.chunk").fetchall()]
    assert len(ids) == len(set(ids))
    build_chunks.build(con)  # rebuilding replaces, it does not duplicate
    assert con.execute("select count(*) from rag.chunk").fetchone()[0] == len(ids)
