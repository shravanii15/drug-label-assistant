from eval.make_fresh_sample import draw


def rec(drug, qid):
    return {"drug": drug, "qid": qid, "status": "answered", "question": "q", "text": "a", "numbers_ok": True, "sources": [{"section": "S", "quote": "t"}]}


def test_draw_excludes_used_pairs():
    recs = [rec(f"d{i}", q) for i in range(30) for q in ("use", "dose", "avoid", "interactions")]
    used = {("d0", "use"), ("d1", "dose")}
    out = draw(recs, used)
    assert len(out) == 100 or len(out) == 100
    assert not any((o["drug"], o["qid"]) in used for o in out)
