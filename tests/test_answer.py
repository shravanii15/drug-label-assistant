import duckdb

from rag import answer as A
from rag.retrieve import Passage, retrieve


def passage(i, score=0.8, text="Take 500 mg twice daily with meals."):
    return Passage(f"c{i}", "metformin", "dosage_and_administration", text, "set1", score)


def test_cited_answer_is_shown_with_quoted_sources():
    r = A.answer("dose?", "metformin", [passage(1), passage(2)], lambda p: "Take 500 mg twice daily [1].")
    assert r.status == "answered" and r.reason == "ok"
    assert [s.number for s in r.sources] == [1]
    assert r.sources[0].quote.startswith("Take 500 mg")


def test_model_saying_not_supported_becomes_a_refusal():
    r = A.answer("q", "metformin", [passage(1)], lambda p: "NOT_SUPPORTED")
    assert (r.status, r.reason) == ("refused", "not_supported")
    assert r.text == A.REFUSAL_TEXT


def test_uncited_answer_is_never_shown():
    r = A.answer("q", "metformin", [passage(1)], lambda p: "Probably 500 mg.")
    assert (r.status, r.reason) == ("refused", "not_supported")


def test_citation_to_a_passage_that_does_not_exist_is_ignored():
    r = A.answer("q", "metformin", [passage(1)], lambda p: "Take it [7].")
    assert r.status == "refused"


def test_weak_match_refuses_without_calling_the_model():
    called = []
    r = A.answer("q", "metformin", [passage(1, score=0.2)], lambda p: called.append(p) or "x [1]")
    assert (r.status, r.reason) == ("refused", "weak_match") and not called


def test_no_passages_refuses():
    assert A.answer("q", "metformin", [], lambda p: "x [1]").reason == "no_passages"


def test_prompt_contains_rules_numbered_passages_and_question():
    prompt = A.build_prompt("What dose?", "metformin", [passage(1), passage(2, text="Second.")])
    assert "ONLY" in prompt and "[1]" in prompt and "[2] (Dosage and Administration)" in prompt
    assert "Question: What dose?" in prompt and A.NOT_SUPPORTED in prompt


def test_retrieve_searches_only_inside_the_chosen_drug():
    con = duckdb.connect()
    con.execute("create schema rag")
    con.execute("create table rag.chunk (chunk_id varchar, drug varchar, section_name varchar, text varchar, set_id varchar)")
    con.execute("create table rag.chunk_embedding (chunk_id varchar, model varchar, embedding float[])")
    rows = [("a", "metformin", [1.0, 0.0]), ("b", "metformin", [0.0, 1.0]), ("c", "glyburide", [1.0, 0.0])]
    for cid, drug, vec in rows:
        con.execute("insert into rag.chunk values (?,?,?,?,?)", [cid, drug, "indications_and_usage", f"text {cid}", "s"])
        con.execute("insert into rag.chunk_embedding values (?,?,?)", [cid, "nomic-embed-text", vec])
    got = retrieve(con, [1.0, 0.0], "metformin", k=5)
    assert [p.chunk_id for p in got] == ["a", "b"]
    assert got[0].score > got[1].score


def test_an_answer_that_merely_mentions_the_refusal_word_is_not_thrown_away():
    reply = "Take 5 mg daily [1]. (Nothing here says NOT_SUPPORTED.)"
    r = A.answer("q", "metformin", [passage(1)], lambda p: reply)
    assert r.status == "answered" and r.raw_reply == reply


def test_refusal_forms_the_model_may_write_are_recognised():
    for reply in ["NOT_SUPPORTED", "NOT_SUPPORTED.", "  not_supported\n", "`NOT_SUPPORTED`", "NOT_SUPPORTED because nothing relevant"]:
        assert A.is_refusal(reply), reply
    assert not A.is_refusal("The label says take 5 mg [1].")


def test_the_raw_reply_is_kept_for_refusals_too():
    r = A.answer("q", "metformin", [passage(1)], lambda p: "NOT_SUPPORTED")
    assert r.status == "refused" and r.raw_reply == "NOT_SUPPORTED"


def test_prompt_asks_for_partial_answers_before_refusing():
    prompt = A.build_prompt("What dose?", "metformin", [passage(1)])
    assert "even part of the answer" in prompt
