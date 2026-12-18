import json

from app import export_eval


def test_build_has_both_parts():
    d = export_eval.build()
    assert d["labeled_by"] == ["claude"]
    assert d["accuracy"]["n"] == 100 and set(d["accuracy"]["labels"]) == {"correct", "partial", "wrong"}
    assert d["detectors"]["heldout_n"] == 50 and len(d["detectors"]["detectors"]) >= 6
    json.dumps(d)


def test_fresh_batch_is_included_when_present():
    d = export_eval.build()
    assert d["fresh"]["n"] == 100 and d["fresh"]["labels"] == {"correct": 54, "partial": 39, "wrong": 7}
