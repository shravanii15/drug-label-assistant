from eval.detectors import grounding, overstated, stray_text, word_count, strip_markers
from eval.run_detectors import metrics, f1


def test_grounding_full_and_empty():
    q = ["Take 5 mg once daily with food."]
    assert grounding("Take once daily with food [1]", q, "drugx") == 1.0
    assert grounding("Causes dizziness and nausea sometimes", q, "drugx") < 0.3


def test_stray_text_and_overstated():
    assert stray_text("It helps. (Note: I've kept it short)") and not stray_text("It lowers blood pressure.")
    assert overstated("Do not take it with cimetidine.", ["Levels were not altered by cimetidine."])
    assert not overstated("Do not take it with MAOIs.", ["Contraindicated with MAOIs. Monitor closely."])


def test_markers_and_word_count():
    assert strip_markers("Use daily [1] and [2, 3].") == "Use daily and."
    assert word_count("one two three [1]") == 3


def test_metrics_and_f1():
    rows = [{"x": True, "pos": True}, {"x": True, "pos": False}, {"x": False, "pos": True}]
    m = metrics(rows, lambda r: r["x"], "pos")
    assert (m["flagged"], m["caught"], m["positives"]) == (2, 1, 2)
    assert round(f1(m), 2) == 0.5
