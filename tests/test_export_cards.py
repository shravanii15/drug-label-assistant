import json

from app import export_cards as E


def rec(drug, qid, status="answered", reason="ok", numbers_ok=True, text="Short answer [1].", seconds=10):
    return {"drug": drug, "qid": qid, "question": f"{qid}?", "status": status, "reason": reason, "text": text,
            "numbers_ok": numbers_ok if status == "answered" else None, "top_score": 0.7,
            "sources": [{"n": 1, "section": "Dosage", "set_id": "s", "quote": "q"}] if status == "answered" else [],
            "retrieved": [], "model": "m", "runtime": "colab", "seconds": seconds, "generated_on": "2026-12-18"}


def test_only_checked_answers_are_shown_as_answers():
    assert E.view(rec("a", "use"))["state"] == "answer"
    bad = E.view(rec("a", "dose", numbers_ok=False, text="Take 99 mg [1]."))
    assert bad["state"] == "unchecked" and bad["text"] == ""          # text is not published
    refused = E.view(rec("a", "avoid", status="refused", reason="not_supported", text="refusal"))
    assert refused["state"] == "not_stated" and refused["sources"] == []


def test_summary_counts_come_from_the_records():
    recs = [rec("a", "use"), rec("a", "dose", numbers_ok=False), rec("b", "use", status="refused", reason="no_passages")]
    s = E.summarize(recs)
    assert s["total_answers"] == 3 and s["drugs"] == 2
    assert s["states"] == {"answer": 1, "unchecked": 1, "not_stated": 1}
    assert s["per_question"]["use"]["total"] == 2 and s["per_question"]["dose"]["unchecked"] == 1
    assert s["reasons"] == {"ok": 2, "no_passages": 1}


def test_export_writes_one_card_per_drug_in_question_order_and_removes_stale(tmp_path):
    (tmp_path / "cards").mkdir()
    (tmp_path / "cards" / "old.json").write_text("{}")
    recs = [rec("warfarin", "interactions"), rec("warfarin", "use"), rec("folic acid", "use")]
    E.export(recs, tmp_path)
    assert sorted(p.name for p in (tmp_path / "cards").glob("*.json")) == ["folic-acid.json", "warfarin.json"]
    card = json.loads((tmp_path / "cards" / "warfarin.json").read_text())
    assert [a["qid"] for a in card["answers"]] == ["use", "interactions"]
    assert json.loads((tmp_path / "cards_index.json").read_text())["drugs"] == ["folic acid", "warfarin"]
    assert json.loads((tmp_path / "results.json").read_text())["total_answers"] == 3


def test_missing_answers_file_gives_no_records(tmp_path):
    assert E.read_answers(tmp_path / "none.jsonl") == []


def test_repeated_citations_are_collapsed_but_different_ones_are_kept():
    assert E.tidy("Used for edema. [1]  [1]") == "Used for edema. [1]"
    assert E.tidy("A [1] and B [2].") == "A [1] and B [2]."
    assert E.tidy("Both [1, 2]  [1, 2]") == "Both [1, 2]"


def test_summary_counts_questions_redone_after_the_gate():
    a = rec("a", "use"); a["first_run_reason"] = "weak_match"
    assert E.summarize([a, rec("b", "use")])["redone_after_gate"] == 1


def test_unfinished_last_sentence_is_dropped_and_marked():
    assert E.complete("First sentence. [1] Second one is cut o") == ("First sentence. [1]", True)
    assert E.complete("A full answer [1].") == ("A full answer [1].", False)
    assert E.complete("no sentence end at all") == ("", True)
    v = E.view(rec("a", "use", text="Used for pain [1]. It also helps with"))
    assert v["state"] == "answer" and v["text"] == "Used for pain [1]." and v["cut"] is True


def test_a_cut_answer_with_nothing_left_is_held_back():
    v = E.view(rec("a", "use", text="Used for pain and"))
    assert v["state"] == "unchecked" and v["text"] == ""


def test_summary_counts_answers_cut_short():
    assert E.summarize([rec("a", "use", text="ok [1]. cut"), rec("b", "use")])["cut_short"] == 1


def test_still_current_hides_whole_drug_when_label_changed():
    from app.export_cards import still_current
    recs = [{"drug": "a", "qid": "use", "sources": [{"set_id": "old"}]},
            {"drug": "a", "qid": "dose", "sources": []},
            {"drug": "b", "qid": "use", "sources": [{"set_id": "s2"}]}]
    kept = still_current(recs, {"a": "new", "b": "s2"})
    assert {r["drug"] for r in kept} == {"b"}
