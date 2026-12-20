"""Export the label passages to small per-drug JSON files for the Ask page.

The page loads one drug's file when you pick that drug (about 15 KB each), so it
stays fast and needs no server or model. Every passage is exact label text from
the warehouse; nothing is typed in by hand.

Run from the project root:  python -m app.export_passages
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

from app.extract import answers_for

import duckdb

ROOT = Path(__file__).resolve().parents[1]
WAREHOUSE = ROOT / "data" / "warehouse.duckdb"
OUT_DIR = ROOT / "app" / "site" / "data"
DAILYMED = "https://dailymed.nlm.nih.gov/dailymed/lookup.cfm?setid="
BRANDS_CSV = ROOT / "ingest" / "brands.csv"
USES_CHARS = 900


def read_brands(path: Path = BRANDS_CSV) -> dict[str, list[str]]:
    """Brand names per drug from ingest/brands.csv (most common first). Empty if the file is missing."""
    if not path.exists():
        return {}
    out: dict[str, list[tuple[int, str]]] = {}
    with path.open(newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            out.setdefault(r["drug"], []).append((-int(r["labels"]), r["brand"]))
    return {drug: [b for _, b in sorted(pairs)] for drug, pairs in out.items()}


def uses_text(indications: str | None, limit: int = USES_CHARS) -> str:
    """The start of the label's indications text, without the heading or cross-reference numbers."""
    if not indications:
        return ""
    t = re.sub(r"^\s*\d+(\.\d+)*\s*INDICATIONS\s*(AND|&)\s*USAGE\s*:?\s*", "", indications, flags=re.I)
    t = re.sub(r"\(\s*\d+(\.\d+)*(\s*,\s*\d+(\.\d+)*)*\s*\)", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    if len(t) <= limit:
        return t
    cut = t.rfind(" ", 0, limit)
    return t[: cut if cut > 0 else limit]


def form_word(route: str | None) -> str:
    """A plain word for how this label's product is taken: by mouth, injection, and so on."""
    r = (route or "").upper()
    if "ORAL" in r and not any(x in r for x in ("INTRAVENOUS", "INTRAMUSCULAR", "SUBCUTANEOUS")):
        return "by mouth"
    for key, word in (("INTRAVENOUS", "injection or infusion"), ("INTRAMUSCULAR", "injection"),
                      ("SUBCUTANEOUS", "injection"), ("INHAL", "inhaled"), ("NASAL", "nasal spray"),
                      ("OPHTHALMIC", "eye drops"), ("TRANSDERMAL", "skin patch"), ("TOPICAL", "on the skin"),
                      ("SUBLINGUAL", "under the tongue"), ("RECTAL", "rectal"), ("ORAL", "by mouth")):
        if key in r:
            return word
    return "not stated"


def _sections(rows) -> dict[str, str]:
    out: dict[str, str] = {}
    for sec, t in rows:
        out[sec] = (out.get(sec, "") + " " + t).strip()
    return out


def slug(drug: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", drug.lower()).strip("-")


def export(con: duckdb.DuckDBPyConnection, brands: dict[str, list[str]] | None = None) -> tuple[dict, dict[str, dict]]:
    brands = brands or {}
    drugs = con.execute(
        """select d.generic_name, d.therapeutic_area, c.effective_date, c.manufacturer_name, c.set_id, c.route
           from marts.dim_drug d join marts.canonical_label c on c.drug = d.generic_name
           order by d.generic_name""").fetchall()
    index = {"drugs": [], "snapshot_date": None}
    files: dict[str, dict] = {}
    for name, area, date, maker, set_id, route in drugs:
        rows = con.execute(
            "select section_name, text from rag.chunk where drug = ? order by section_name, chunk_index",
            [name]).fetchall()
        file = slug(name)
        first_use = next((t for sec, t in rows if sec == "indications_and_usage"), None)
        index["drugs"].append({"drug": name, "area": area, "file": file, "passages": len(rows),
                               "brands": brands.get(name, []), "form": form_word(route), "uses": uses_text(first_use)})
        files[file] = {
            "drug": name, "label_date": date.isoformat() if date else None, "manufacturer": maker,
            "label_url": DAILYMED + set_id, "route": route,
            "passages": [{"s": s, "t": t} for s, t in rows],
            "x": answers_for(_sections(rows)),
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
    index, files = export(con, read_brands())
    size = write(index, files)
    biggest = max((len(json.dumps(b, ensure_ascii=False).encode()) for b in files.values()))
    print(f"wrote {len(files)} drug files, {size / 1e6:.2f} MB total, largest {biggest / 1000:.0f} KB")
