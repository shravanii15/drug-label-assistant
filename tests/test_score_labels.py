from eval.score_labels import score, rate, bootstrap_ci


def row(label, ok, qid="use"):
    return {"label": label, "numbers_ok": ok, "qid": qid, "labeled_by": "claude"}


def test_rate_and_interval_bracket_the_mean():
    r = rate([1, 1, 0, 0])
    lo, hi = r["ci"]
    assert r["rate"] == 0.5 and lo <= 0.5 <= hi


def test_number_check_counts():
    rows = [row("correct", True), row("wrong", False), row("wrong", True), row("partial", False)]
    s = score(rows)
    assert s["number_check"] == {"flagged": 2, "flagged_not_correct": 2, "wrong_total": 2, "wrong_caught": 1, "imperfect_total": 3, "imperfect_caught": 2}
    assert s["labeled_by"] == ["claude"] and s["correct"]["rate"] == 0.25


def test_interval_is_repeatable():
    assert bootstrap_ci([1, 0, 1, 1]) == bootstrap_ci([1, 0, 1, 1])
