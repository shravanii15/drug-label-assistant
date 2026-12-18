from app import export_lab


def test_lab_data_shape():
    d = export_lab.build()
    items = d["items"]
    assert len(items) == 200 and len({i["id"] for i in items}) == 200
    assert {i["label"] for i in items} == {"correct", "partial", "wrong"}
    for i in items:
        assert i["answer"] and i["quotes"] and 0 <= i["ground"] <= 1
        assert "[1]" not in i["answer"]
    assert d["labeled_by"] == "claude"


def test_lab_logic_matches_published_fresh_results():
    import json
    from pathlib import Path
    d = export_lab.build()
    fresh = json.loads(Path("eval/results_fresh.json").read_text(encoding="utf-8"))
    cascade = next(v for k, v in fresh["detectors"].items() if k.startswith("cascade"))["not_correct"]
    rows = [i for i in d["items"] if i["batch"] == "b"]
    flag = lambda i: i["numbers"] or i["stray"] or i["over"] or i["ground"] < d["frozen_overlap_threshold"]
    assert sum(flag(i) for i in rows) == cascade["flagged"]
    assert sum(flag(i) for i in rows if i["label"] != "correct") == cascade["caught"]
