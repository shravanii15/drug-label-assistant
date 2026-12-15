import datetime as dt
import json

import duckdb

from app import export_passages as E


def make_con():
    c = duckdb.connect()
    c.execute("create schema rag; create schema marts;")
    c.execute("create table marts.dim_drug (generic_name varchar, therapeutic_area varchar)")
    c.execute("create table marts.canonical_label (drug varchar, effective_date date, manufacturer_name varchar, set_id varchar)")
    c.execute("create table rag.chunk (drug varchar, section_name varchar, chunk_index integer, text varchar, snapshot_date date)")
    c.executemany("insert into marts.dim_drug values (?,?)", [("folic acid", "other"), ("warfarin", "cardiovascular")])
    c.executemany("insert into marts.canonical_label values (?,?,?,?)",
                  [("folic acid", dt.date(2026, 1, 2), "Maker", "set-a"), ("warfarin", dt.date(2026, 3, 4), "Maker2", "set-b")])
    d = dt.date(2026, 12, 1)
    c.executemany("insert into rag.chunk values (?,?,?,?,?)", [
        ("warfarin", "contraindications", 0, "Do not use in pregnancy.", d),
        ("warfarin", "indications_and_usage", 0, "Prevents clots.", d),
        ("folic acid", "indications_and_usage", 0, "Treats deficiency.", d)])
    return c


def test_one_file_per_drug_with_exact_text_and_label_link():
    index, files = E.export(make_con())
    assert [d["file"] for d in index["drugs"]] == ["folic-acid", "warfarin"]
    w = files["warfarin"]
    assert w["passages"][0] == {"s": "contraindications", "t": "Do not use in pregnancy."}
    assert w["label_url"].endswith("setid=set-b") and w["label_date"] == "2026-03-04"
    assert index["snapshot_date"] == "2026-12-01"


def test_write_creates_files_and_removes_stale_ones(tmp_path):
    (tmp_path / "passages").mkdir()
    (tmp_path / "passages" / "old.json").write_text("{}")
    index, files = E.export(make_con())
    E.write(index, files, tmp_path)
    assert sorted(p.name for p in (tmp_path / "passages").glob("*.json")) == ["folic-acid.json", "warfarin.json"]
    assert json.loads((tmp_path / "drugs.json").read_text())["drugs"][1]["drug"] == "warfarin"
