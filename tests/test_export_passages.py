import datetime as dt
import json

import duckdb

from app import export_passages as E


def make_con():
    c = duckdb.connect()
    c.execute("create schema rag; create schema marts;")
    c.execute("create table marts.dim_drug (generic_name varchar, therapeutic_area varchar)")
    c.execute("create table marts.canonical_label (drug varchar, effective_date date, manufacturer_name varchar, set_id varchar, route varchar)")
    c.execute("create table rag.chunk (drug varchar, section_name varchar, chunk_index integer, text varchar, snapshot_date date)")
    c.executemany("insert into marts.dim_drug values (?,?)", [("folic acid", "other"), ("warfarin", "cardiovascular")])
    c.executemany("insert into marts.canonical_label values (?,?,?,?,?)",
                  [("folic acid", dt.date(2026, 1, 2), "Maker", "set-a", "ORAL"), ("warfarin", dt.date(2026, 3, 4), "Maker2", "set-b", "INTRAVENOUS")])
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


def test_index_carries_brands_and_a_clean_uses_text(tmp_path):
    csv_path = tmp_path / "brands.csv"
    csv_path.write_text("drug,brand,labels,checked_on\nwarfarin,Jantoven,1,2026-12-17\nwarfarin,Coumadin,5,2026-12-17\n")
    brands = E.read_brands(csv_path)
    assert brands == {"warfarin": ["Coumadin", "Jantoven"]}          # most common first
    con = make_con()
    con.execute("update rag.chunk set text = '1 INDICATIONS AND USAGE Warfarin prevents clots ( 1.1 ) in adults.' "
                "where drug = 'warfarin' and section_name = 'indications_and_usage'")
    index, _ = E.export(con, brands)
    w = [d for d in index["drugs"] if d["drug"] == "warfarin"][0]
    assert w["brands"] == ["Coumadin", "Jantoven"]
    assert w["uses"] == "Warfarin prevents clots in adults."
    assert [d for d in index["drugs"] if d["drug"] == "folic acid"][0]["brands"] == []


def test_missing_brands_file_is_not_an_error(tmp_path):
    assert E.read_brands(tmp_path / "nope.csv") == {}


def test_uses_text_is_cut_at_a_word_boundary():
    out = E.uses_text("word " * 400, limit=50)
    assert len(out) <= 50 and out.endswith("word")


def test_form_word_plain_names():
    from app.export_passages import form_word
    assert form_word("ORAL") == "by mouth"
    assert form_word("INTRAVENOUS") == "injection or infusion"
    assert form_word("ORAL, INTRAVENOUS") == "injection or infusion"
    assert form_word(None) == "not stated"
