"""Pull a dated raw snapshot of drug labels from the openFDA label API.

For each verified drug it keeps up to LABELS_PER_DRUG single-ingredient,
complete (all four sections) human prescription labels, newest first.
Raw JSON goes to data/raw/<snapshot_date>/<drug>.json and a manifest records
the query, counts and a SHA-256 hash for every file, so a run can be checked
and reproduced. The job saves after every drug and resumes if it is stopped.

Run from the project root:  python -m ingest.fetch_labels
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
from pathlib import Path

from ingest.check_drugs import RX, SECTIONS, FdaClient, load_api_key
from ingest.drug_list import load_verified
from tools.preflight import require_headroom

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
LABELS_PER_DRUG = 5
FETCH_WINDOW = 30  # newest complete labels to look through for single-ingredient ones
SOURCE = "https://api.fda.gov/drug/label.json"


def build_query(name: str) -> str:
    all_four = " AND ".join(f"_exists_:{field}" for field in SECTIONS.values())
    return f'openfda.generic_name:"{name}" AND {RX} AND {all_four}'


def is_single_ingredient(label: dict, drug: str) -> bool:
    """True when the label is for this one drug, not a combination product.

    Every listed active substance must start with the drug's name, so salt and
    hydrate forms count ("AMLODIPINE BESYLATE") but combinations do not
    ("GLYBURIDE, METFORMIN"). A label with no substance list is excluded,
    because we cannot tell what it contains.
    """
    substances = label.get("openfda", {}).get("substance_name") or []
    target = drug.upper()
    return bool(substances) and all(s.upper().startswith(target) for s in substances)


def select_labels(results: list[dict], drug: str, keep: int = LABELS_PER_DRUG) -> list[dict]:
    """First `keep` single-ingredient labels, keeping the API's newest-first order."""
    return [label for label in results if is_single_ingredient(label, drug)][:keep]


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_atomic(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def load_manifest(path: Path, snapshot_date: str) -> dict:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {
        "snapshot_date": snapshot_date,
        "source": SOURCE,
        "labels_per_drug": LABELS_PER_DRUG,
        "fetch_window": FETCH_WINDOW,
        "drugs": {},
    }


def fetch_drug(client: FdaClient, name: str, out_dir: Path, snapshot_date: str) -> dict:
    query = build_query(name)
    data, _ = client.get(query, limit=FETCH_WINDOW, sort="effective_time:desc")
    chosen = select_labels(data.get("results", []), name)
    payload = {
        "drug": name,
        "query": query,
        "snapshot_date": snapshot_date,
        "api_last_updated": data.get("meta", {}).get("last_updated"),
        "matching_labels_total": data.get("meta", {}).get("results", {}).get("total", 0),
        "results": chosen,
    }
    path = out_dir / f"{name.replace(' ', '_')}.json"
    write_atomic(path, json.dumps(payload, ensure_ascii=False))
    return {
        "file": path.name,
        "labels_kept": len(chosen),
        "matching_labels_total": payload["matching_labels_total"],
        "bytes": path.stat().st_size,
        "sha256": sha256_of(path),
        "set_ids": [label.get("set_id") for label in chosen],
        "query": query,
    }


def run(client: FdaClient, names: list[str], snapshot_date: str, raw_dir: Path = RAW_DIR) -> int:
    out_dir = raw_dir / snapshot_date
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = out_dir / "manifest.json"
    manifest = load_manifest(manifest_path, snapshot_date)
    fetched = 0
    for name in names:
        entry = manifest["drugs"].get(name)
        if entry and (out_dir / entry["file"]).exists() and sha256_of(out_dir / entry["file"]) == entry["sha256"]:
            continue  # already done and intact
        manifest["drugs"][name] = fetch_drug(client, name, out_dir, snapshot_date)
        write_atomic(manifest_path, json.dumps(manifest, indent=2))
        fetched += 1
        if fetched % 20 == 0:
            print(f"fetched {fetched} new drugs ({len(manifest['drugs'])} total)", flush=True)
    return fetched


if __name__ == "__main__":
    names = load_verified()  # stops here if any drug is not human-verified
    headroom = require_headroom(ROOT, min_ram_gb=0.3, min_disk_gb=2.0)
    print(f"RAM available {headroom.available_ram_gb:.2f} GB, disk free {headroom.free_disk_gb:.1f} GB")
    today = dt.date.today().isoformat()
    count = run(FdaClient(load_api_key()), names, today)
    print(f"done: {count} drugs fetched into {RAW_DIR / today}")
