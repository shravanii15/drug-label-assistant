"""Export the label coverage numbers from the warehouse to a small JSON file.

The coverage page (app/site/coverage.html) reads this file, so the page loads
fast and needs no server. Every number comes from the dbt tables; nothing is
typed in by hand.

Run from the project root:  python -m app.export_coverage
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
WAREHOUSE = ROOT / "data" / "warehouse.duckdb"
OUT = ROOT / "app" / "site" / "data" / "coverage.json"

SECTION_LABELS = {
    "indications_and_usage": "Indications and usage",
    "dosage_and_administration": "Dosage and administration",
    "contraindications": "Contraindications",
    "drug_interactions": "Drug interactions",
}


def export(con: duckdb.DuckDBPyConnection) -> dict:
    snapshot = con.execute("select max(snapshot_date) from staging.stg_label").fetchone()[0]
    label_count = con.execute(
        "select count(*) from staging.stg_label where snapshot_date = ?", [snapshot]
    ).fetchone()[0]
    blank = con.execute(
        """select count(*) from staging.stg_label where snapshot_date = ? and (
               indications_and_usage is null or dosage_and_administration is null
               or contraindications is null or drug_interactions is null)""",
        [snapshot],
    ).fetchone()[0]

    sections = []
    for name, label in SECTION_LABELS.items():
        row = con.execute(
            """select count(*), cast(median(char_count) as integer), max(char_count)
               from marts.label_section where snapshot_date = ? and section_name = ?""",
            [snapshot, name],
        ).fetchone()
        sections.append({"name": name, "label": label, "labels_with_section": row[0],
                         "median_chars": row[1], "max_chars": row[2]})

    rows = con.execute(
        """
        select d.generic_name, d.therapeutic_area, d.availability_status,
               coalesce(l.labels, 0), coalesce(l.ind, 0), coalesce(l.dos, 0),
               coalesce(l.con, 0), coalesce(l.inter, 0),
               c.effective_date, c.version, c.manufacturer_name
        from marts.dim_drug d
        left join (
            select drug, count(*) labels, count(indications_and_usage) ind,
                   count(dosage_and_administration) dos, count(contraindications) con,
                   count(drug_interactions) inter
            from staging.stg_label where snapshot_date = ? group by drug
        ) l on d.generic_name = l.drug
        left join marts.canonical_label c on c.drug = d.generic_name
        order by d.therapeutic_area, d.generic_name
        """,
        [snapshot],
    ).fetchall()
    drugs = [
        {
            "drug": r[0], "area": r[1], "status": r[2], "labels": r[3],
            "indications": r[4], "dosage": r[5], "contraindications": r[6], "interactions": r[7],
            "label_date": r[8].isoformat() if r[8] else None,
            "label_version": r[9], "manufacturer": r[10],
        }
        for r in rows
    ]
    status_counts: dict[str, int] = {}
    for d in drugs:
        status_counts[d["status"]] = status_counts.get(d["status"], 0) + 1

    return {
        "snapshot_date": snapshot.isoformat(),
        "exported_on": dt.date.today().isoformat(),
        "source": {"name": "openFDA drug label API", "url": "https://open.fda.gov/apis/drug/label/"},
        "drug_count": len(drugs),
        "label_count": label_count,
        "labels_with_a_blank_section": blank,
        "status_counts": status_counts,
        "sections": sections,
        "areas": sorted({d["area"] for d in drugs}),
        "drugs": drugs,
    }


if __name__ == "__main__":
    con = duckdb.connect(str(WAREHOUSE), read_only=True)
    data = export(con)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size / 1000:.1f} KB): "
          f"{data['drug_count']} drugs, {data['label_count']} labels, snapshot {data['snapshot_date']}")
