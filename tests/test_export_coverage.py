import datetime as dt

import duckdb
import pytest

from app.export_coverage import export


@pytest.fixture
def con():
    c = duckdb.connect(":memory:")
    c.execute("create schema staging; create schema marts;")
    c.execute("""create table staging.stg_label (snapshot_date date, drug varchar,
        indications_and_usage varchar, dosage_and_administration varchar,
        contraindications varchar, drug_interactions varchar)""")
    d = dt.date(2026, 12, 1)
    c.executemany("insert into staging.stg_label values (?,?,?,?,?,?)", [
        (d, "aspirinlike", "i", "d", "c", "x"),
        (d, "aspirinlike", "i", "d", "c", None),   # one blank section
        (d, "warfarinlike", "i", "d", "c", "x"),
        (dt.date(2026, 11, 1), "aspirinlike", "i", "d", "c", "x"),  # older snapshot of the same drug: ignored
        (dt.date(2026, 11, 1), "notlisted", "i", "d", "c", "x"),    # drug not in the list: ignored
    ])
    c.execute("""create table marts.label_section (snapshot_date date, drug varchar, section_name varchar, char_count integer)""")
    c.executemany("insert into marts.label_section values (?,?,?,?)", [
        (d, "aspirinlike", "indications_and_usage", 100), (d, "aspirinlike", "indications_and_usage", 300),
        (d, "aspirinlike", "dosage_and_administration", 1000),
        (d, "aspirinlike", "contraindications", 50), (d, "aspirinlike", "drug_interactions", 70),
    ])
    c.execute("""create table marts.dim_drug (generic_name varchar, therapeutic_area varchar,
        availability_status varchar)""")
    c.executemany("insert into marts.dim_drug values (?,?,?)",
                  [("aspirinlike", "pain", "ok"), ("warfarinlike", "cardiovascular", "thin")])
    c.execute("""create table marts.canonical_label (drug varchar, effective_date date,
        version integer, manufacturer_name varchar)""")
    c.execute("insert into marts.canonical_label values ('aspirinlike', date '2026-10-01', 4, 'Maker A')")
    return c


def test_counts_use_only_the_latest_snapshot(con):
    data = export(con)
    assert data["snapshot_date"] == "2026-12-01"
    assert data["snapshot_dates"] == ["2026-11-01", "2026-12-01"]
    assert data["label_count"] == 3          # older copies and unlisted drugs are ignored
    assert data["drug_count"] == 2


def test_blank_section_labels_are_counted(con):
    assert export(con)["labels_with_a_blank_section"] == 1


def test_per_drug_section_counts_match_the_data(con):
    drugs = {d["drug"]: d for d in export(con)["drugs"]}
    assert drugs["aspirinlike"]["labels"] == 2
    assert drugs["aspirinlike"]["interactions"] == 1   # one of its two labels is blank
    assert drugs["aspirinlike"]["manufacturer"] == "Maker A"
    assert drugs["warfarinlike"]["label_date"] is None  # no canonical label in this fixture


def test_section_lengths_and_status_counts(con):
    data = export(con)
    ind = next(s for s in data["sections"] if s["name"] == "indications_and_usage")
    assert ind["median_chars"] == 200 and ind["max_chars"] == 300
    assert data["status_counts"] == {"ok": 1, "thin": 1}
    assert data["areas"] == ["cardiovascular", "pain"]


def test_a_drug_only_in_an_older_snapshot_is_still_counted(con):
    con.execute("insert into marts.dim_drug values ('oldonly', 'other', 'ok')")
    con.execute("insert into staging.stg_label values (date '2026-11-01', 'oldonly', 'i','d','c','x')")
    drugs = {d["drug"]: d for d in export(con)["drugs"]}
    assert drugs["oldonly"]["labels"] == 1
    assert export(con)["label_count"] == 4
