import json

import duckdb

from rag import make_cards as M


def make_con():
    c = duckdb.connect()
    c.execute("create schema rag; create schema marts;")
    c.execute("create table marts.dim_drug (generic_name varchar, review_status varchar)")
    c.execute("create table rag.chunk (chunk_id varchar, drug varchar, section_name varchar, text varchar, set_id varchar)")
    c.execute("create table rag.chunk_embedding (chunk_id varchar, model varchar, embedding float[])")
    c.executemany("insert into marts.dim_drug values (?,?)",
                  [("warfarin", "human_verified"), ("zzz-rule", "rule_checked"), ("aspirin", "human_verified")])
    rows = [
        ("w1", "warfarin", "dosage_and_administration", "The usual starting dose is 5 mg daily.", "s1", [1.0, 0.0]),
        ("w2", "warfarin", "contraindications", "Do not use in pregnancy.", "s1", [0.0, 1.0]),
        ("w3", "warfarin", "indications_and_usage", "Warfarin prevents blood clots.", "s1", [1.0, 1.0]),
        ("a1", "aspirin", "indications_and_usage", "Aspirin reduces pain.", "s2", [1.0, 1.0]),
    ]
    for cid, d, sec, text, sid, vec in rows:
        c.execute("insert into rag.chunk values (?,?,?,?,?)", [cid, d, sec, text, sid])
        c.execute("insert into rag.chunk_embedding values (?,?,?)", [cid, M.EMBED_MODEL, vec])
    return c


VECTORS = {q: [1.0, 1.0] for q in M.QUESTIONS}


def test_only_human_verified_drugs_are_planned_and_in_order(tmp_path):
    todo = M.pending(make_con(), tmp_path / "a.jsonl")
    assert [d for d, _ in todo][:4] == ["aspirin"] * 4
    assert "zzz-rule" not in {d for d, _ in todo}
    assert len(todo) == 8


def test_retrieval_stays_inside_the_right_section_and_drug():
    got = M.passages_for(make_con(), [1.0, 1.0], "warfarin", ("dosage_and_administration",))
    assert [p.chunk_id for p in got] == ["w1"]


def test_run_writes_one_line_per_answer_and_resumes(tmp_path):
    path = tmp_path / "a.jsonl"
    con = make_con()
    calls = []

    def gen(prompt):
        calls.append(prompt)
        return "The usual start is 5 mg a day [1]."

    first = M.run(con, gen, VECTORS, path, limit=3)
    assert first["written_now"] == 3 and first["left"] == 5
    second = M.run(con, gen, VECTORS, path)
    assert second["written_now"] == 5 and second["left"] == 0
    lines = [json.loads(x) for x in path.read_text().splitlines()]
    assert len(lines) == 8 and len({(r["drug"], r["qid"]) for r in lines}) == 8
    assert len(calls) < 8                     # drugs with no passage in a section are refused without a model call


def test_missing_section_is_refused_without_calling_the_model(tmp_path):
    path = tmp_path / "a.jsonl"
    M.run(make_con(), lambda p: (_ for _ in ()).throw(AssertionError("no call expected")), VECTORS, path,
          limit=0)
    rows = {}
    M.run(make_con(), lambda p: "Reduces pain [1].", VECTORS, path)
    for line in path.read_text().splitlines():
        r = json.loads(line); rows[(r["drug"], r["qid"])] = r
    assert rows[("aspirin", "dose")]["status"] == "refused" and rows[("aspirin", "dose")]["reason"] == "no_passages"
    assert rows[("aspirin", "use")]["status"] == "answered"


def test_number_not_in_the_cited_text_is_flagged(tmp_path):
    path = tmp_path / "a.jsonl"
    M.run(make_con(), lambda p: "Take 10 mg a day [1].", VECTORS, path)
    r = [json.loads(x) for x in path.read_text().splitlines()]
    dose = [x for x in r if x["drug"] == "warfarin" and x["qid"] == "dose"][0]
    assert dose["status"] == "answered" and dose["numbers_ok"] is False


def test_number_check_accepts_numbers_that_are_in_the_source_and_ignores_citation_marks():
    assert M.numbers_supported("Start at 5 mg daily [1].", ["The usual starting dose is 5 mg daily."])
    assert not M.numbers_supported("Start at 50 mg [1].", ["dose is 5 mg"])
    assert M.numbers_supported("No numbers here [2].", ["anything"])


def test_inputs_file_gives_the_same_answers_as_a_direct_run(tmp_path):
    con = make_con()
    inputs = tmp_path / "in.jsonl"
    assert M.export_inputs(con, VECTORS, inputs) == 8
    gen = lambda p: "Reduces pain [1]."
    a, b = tmp_path / "a.jsonl", tmp_path / "b.jsonl"
    M.run(con, gen, VECTORS, a)
    M.run_from_inputs(inputs, gen, b, runtime="colab")
    load = lambda p: {(r["drug"], r["qid"]): r for r in map(json.loads, p.read_text().splitlines())}
    ra, rb = load(a), load(b)
    assert ra.keys() == rb.keys()
    for k in ra:
        assert ra[k]["status"] == rb[k]["status"] and ra[k]["text"] == rb[k]["text"] and ra[k]["sources"] == rb[k]["sources"]
    assert {r["runtime"] for r in rb.values()} == {"colab"}


def test_from_inputs_resumes(tmp_path):
    con = make_con()
    inputs = tmp_path / "in.jsonl"
    M.export_inputs(con, VECTORS, inputs)
    out = tmp_path / "o.jsonl"
    first = M.run_from_inputs(inputs, lambda p: "x [1]", out, limit=3)
    second = M.run_from_inputs(inputs, lambda p: "x [1]", out)
    assert first["left"] == 5 and second["written_now"] == 5 and second["left"] == 0


def test_redo_inputs_hold_only_weak_match_questions_and_merge_replaces_them(tmp_path):
    con = make_con()
    inputs = tmp_path / "in.jsonl"
    M.export_inputs(con, VECTORS, inputs)
    first = tmp_path / "first.jsonl"
    M.run_from_inputs(inputs, lambda p: "Reduces pain [1].", first, min_score=2.0)      # gate refuses whatever has passages
    reasons = [json.loads(x)["reason"] for x in first.read_text().splitlines()]
    assert sorted(set(reasons)) == ["no_passages", "weak_match"] and reasons.count("weak_match") == 4
    redo = tmp_path / "redo.jsonl"
    assert M.weak_match_inputs(first, inputs, redo) == 4                                 # not the no_passages ones
    second = tmp_path / "second.jsonl"
    M.run_from_inputs(redo, lambda p: "Reduces pain [1].", second, min_score=0.0)
    final = tmp_path / "final.jsonl"
    assert M.merge_runs(first, second, final) == {"kept": 4, "replaced": 4}
    rows = [json.loads(x) for x in final.read_text().splitlines()]
    replaced = [r for r in rows if "first_run_reason" in r]
    assert len(rows) == 8 and len(replaced) == 4 and {r["first_run_reason"] for r in replaced} == {"weak_match"}
    assert {r["status"] for r in replaced} == {"answered"} and {r["min_score"] for r in replaced} == {0.0}


def test_label_order_export_takes_the_first_k_passages_of_each_section_without_a_model(tmp_path):
    con = make_con()
    con.execute("alter table rag.chunk add column chunk_index integer")
    con.execute("update rag.chunk set chunk_index = 0")
    con.execute("insert into rag.chunk values ('w1b','warfarin','dosage_and_administration','Second dosing passage.','s1', 1)")
    out = tmp_path / "in.jsonl"
    assert M.export_inputs(con, None, out, k=1, label_order=True) == 8
    rows = {(r["drug"], r["qid"]): r for r in map(json.loads, out.read_text().splitlines())}
    assert [p["chunk_id"] for p in rows[("warfarin", "dose")]["passages"]] == ["w1"]       # first in label order, k=1
    out2 = tmp_path / "in2.jsonl"
    M.export_inputs(con, None, out2, k=5, label_order=True)
    rows2 = {(r["drug"], r["qid"]): r for r in map(json.loads, out2.read_text().splitlines())}
    assert [p["chunk_id"] for p in rows2[("warfarin", "dose")]["passages"]] == ["w1", "w1b"]
