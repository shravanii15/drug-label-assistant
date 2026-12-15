"""Export the label passages to small per-drug JSON files for the Ask page.

The page loads one drug's file when you pick that drug (about 15 KB each), so it
stays fast and needs no server or model. Every passage is exact label text from
the warehouse; nothing is typed in by hand.

Run from the project root:  python -m app.export_passages
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
WAREHOUSE = ROOT / "data" / "warehouse.duckdb"
OUT_DIR = ROOT / "app" / "site" / "data"
DAILYMED = "https://dailymed.nlm.nih.gov/dailymed/lookup.cfm?setid="


def slug(drug: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", drug.lower()).strip("-")


def export(con: duckdb.DuckDBPyConnection) -> tuple[dict, dict[str, dict]]:
    drugs = con.execute(
        """select d.generic_name, d.therapeutic_area, c.effective_date, c.manufacturer_name, c.set_id
           from marts.dim_drug d join marts.canonical_label c on c.drug = d.generic_name
           order by d.generic_name""").fetchall()
    index = {"drugs": [], "snapshot_date": None}
    files: dict[str, dict] = {}
    for name, area, date, maker, set_id in drugs:
        rows = con.execute(
            "select section_name, text from rag.chunk where drug = ? order by section_name, chunk_index",
            [name]).fetchall()
        file = slug(name)
        index["drugs"].append({"drug": name, "area": area, "file": file, "passages": len(rows)})
        files[file] = {
            "drug": name, "label_date": date.isoformat() if date else None, "manufacturer": maker,
            "label_url": DAILYMED + set_id,
            "passages": [{"s": s, "t": t} for s, t in rows],
        }
    index["snapshot_date"] = con.execute("select max(snapshot_date) from rag.chunk").fetchall()[0][0].isoformat()
    return index, files


def write(index: dict, files: dict[str, dict], out_dir: Path = OUT_DIR) -> int:
    folder = out_dir / "passages"
    folder.mkdir(parents=True, exist_ok=True)
    for stale in folder.glob("*.json"):
        stale.unlink()
    dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    (out_dir / "drugs.json").write_text(dump(index), encoding="utf-8")
    total = 0
    for file, body in files.items():
        text = dump(body)
        (folder / f"{file}.json").write_text(text, encoding="utf-8")
        total += len(text.encode("utf-8"))
    return total


if __name__ == "__main__":
    con = duckdb.connect(str(WAREHOUSE), read_only=True)
    index, files = export(con)
    size = write(index, files)
    biggest = max((len(json.dumps(b, ensure_ascii=False).encode()) for b in files.values()))
    print(f"wrote {len(files)} drug files, {size / 1e6:.2f} MB total, largest {biggest / 1000:.0f} KB")
