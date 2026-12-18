from eval.make_label_sample import pick, item


def rec(drug, qid, status="answered"):
    return {"drug": drug, "qid": qid, "status": status, "question": "q", "text": "a [1]", "numbers_ok": True,
            "sources": [{"section": "S", "quote": "text"}]}


def test_pick_is_balanced_and_repeatable():
    recs = [rec(f"d{i}", q) for i in range(40) for q in ("use", "dose", "avoid", "interactions")]
    a, b = pick(recs, per_question=5), pick(recs, per_question=5)
    assert a == b and len(a) == 20
    assert {q: sum(r["qid"] == q for r in a) for q in ("use", "dose", "avoid", "interactions")} == {"use": 5, "dose": 5, "avoid": 5, "interactions": 5}


def test_pick_skips_refusals():
    recs = [rec("a", "use"), rec("b", "use", status="refused")]
    assert [r["drug"] for r in pick(recs, per_question=5)] == ["a"]


def test_item_keeps_only_what_the_labeler_needs():
    assert set(item(rec("a", "use"), 3)) == {"id", "drug", "qid", "question", "answer", "numbers_ok", "quotes"}
