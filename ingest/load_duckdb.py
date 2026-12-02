"""Load a dated raw label snapshot into the DuckDB warehouse.

The raw tables keep the data exactly as downloaded (full JSON per label) so
the cleaning in dbt is repeatable from them. Before loading, every file is
checked against the SHA-256 in the manifest; a changed or damaged file stops
the load. Loading is safe to repeat: it replaces that snapshot's rows.

Run from the project root:  python -m ingest.load_duckdb [snapshot_date]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import duckdb

from ingest.fetch_labels import RAW_DIR, sha256_of

ROOT = Path(__file__).resolve().parents[1]
WAREHOUSE = ROOT / "data" / "warehouse.duckdb"
TEMP_DIR = ROOT / "data" / "duckdb_tmp"

SCHEMA = """
create table if not exists raw_snapshot_file (
    snapshot_date date not null,
    drug varchar not null,
    file_name varchar not null,
    file_sha256 varchar not null,
    file_bytes bigint not null,
    labels_kept integer not null,
    matching_labels_total integer not null,
    query varchar not null,
    primary key (snapshot_date, drug)
);
create table if not exists raw_label (
    snapshot_date date not null,
    drug varchar not null,
    set_id varchar not null,
    label_id varchar,
    version varchar,
    effective_time varchar,
    raw_json json not null,
    primary key (snapshot_date, drug, set_id)
);
"""


class SnapshotCorrupt(RuntimeError):
    """A file's hash does not match the manifest."""


def connect(path: Path = WAREHOUSE) -> duckdb.DuckDBPyConnection:
    """Open the warehouse with caps so a load cannot swamp the laptop."""
    path.parent.mkdir(parents=True, exist_ok=True)
    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path))
    con.execute("set memory_limit = '2GB'")
    con.execute("set threads = 2")
    con.execute(f"set temp_directory = '{TEMP_DIR.as_posix()}'")
    return con


def latest_snapshot(raw_dir: Path = RAW_DIR) -> str:
    dates = sorted(p.name for p in raw_dir.iterdir() if (p / "manifest.json").exists())
    if not dates:
        raise FileNotFoundError(f"no snapshots with a manifest in {raw_dir}")
    return dates[-1]


def read_snapshot(snapshot_dir: Path) -> tuple[list[tuple], list[tuple]]:
    """Verify hashes, then return (file rows, label rows) ready to insert."""
    manifest = json.loads((snapshot_dir / "manifest.json").read_text(encoding="utf-8"))
    date = manifest["snapshot_date"]
    file_rows, label_rows = [], []
    for drug, entry in manifest["drugs"].items():
        path = snapshot_dir / entry["file"]
        if sha256_of(path) != entry["sha256"]:
            raise SnapshotCorrupt(f"{path.name} does not match its manifest hash")
        payload = json.loads(path.read_text(encoding="utf-8"))
        file_rows.append((date, drug, entry["file"], entry["sha256"], entry["bytes"],
                          entry["labels_kept"], entry["matching_labels_total"], entry["query"]))
        for label in payload["results"]:
            label_rows.append((date, drug, label["set_id"], label.get("id"),
                               label.get("version"), label.get("effective_time"),
                               json.dumps(label, ensure_ascii=False)))
    return file_rows, label_rows


def load(con: duckdb.DuckDBPyConnection, snapshot_dir: Path) -> dict:
    file_rows, label_rows = read_snapshot(snapshot_dir)  # raises before touching the database
    date = file_rows[0][0] if file_rows else snapshot_dir.name
    con.execute(SCHEMA)
    con.execute("begin")
    try:
        con.execute("delete from raw_label where snapshot_date = ?", [date])
        con.execute("delete from raw_snapshot_file where snapshot_date = ?", [date])
        con.executemany("insert into raw_snapshot_file values (?,?,?,?,?,?,?,?)", file_rows)
        con.executemany("insert into raw_label values (?,?,?,?,?,?,?)", label_rows)
        con.execute("commit")
    except Exception:
        con.execute("rollback")
        raise
    return {
        "snapshot_date": date,
        "files": con.execute("select count(*) from raw_snapshot_file where snapshot_date = ?", [date]).fetchone()[0],
        "labels": con.execute("select count(*) from raw_label where snapshot_date = ?", [date]).fetchone()[0],
    }


if __name__ == "__main__":
    date = sys.argv[1] if len(sys.argv) > 1 else latest_snapshot()
    connection = connect()
    result = load(connection, RAW_DIR / date)
    print(f"loaded snapshot {result['snapshot_date']}: {result['files']} files, {result['labels']} labels")
    print("warehouse:", WAREHOUSE)
