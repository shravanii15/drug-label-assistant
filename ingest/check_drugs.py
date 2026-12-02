"""Check every drug in drugs.csv against the openFDA drug label API.

For each drug it records how many human prescription labels exist and how many
have each section the assistant needs. Results go to drug_check.csv, one row
per drug, written as it goes so a crash loses nothing. Run it again and it
skips drugs that are already done.

Run from the project root:  python -m ingest.check_drugs
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import time
from pathlib import Path

import requests

from ingest.label_rules import (FETCH_WINDOW, LABELS_PER_DRUG, RX, SECTIONS,
                                build_query, select_labels)

API_URL = "https://api.fda.gov/drug/label.json"
ROOT = Path(__file__).resolve().parents[1]
DRUGS_CSV = ROOT / "ingest" / "drugs.csv"
OUT_CSV = ROOT / "ingest" / "drug_check.csv"

FIELDS = [
    "generic_name", "rx_labels", "rx_exact_name_labels", *SECTIONS,
    "rx_with_all_four", "single_ingredient_in_window", "sample_record_bytes",
    "checked_on", "status",
]
PAUSE_SECONDS = 0.3  # polite pacing, well under the per-minute limit


class FdaClient:
    """Small wrapper that retries and never leaks the API key in errors."""

    def __init__(self, api_key: str | None, session: requests.Session | None = None):
        self.api_key = api_key
        self.session = session or requests.Session()

    def get(self, search: str, limit: int = 1, sort: str | None = None) -> tuple[dict, int]:
        """Return (json, response_bytes). A 404 means zero matches."""
        params = {"search": search, "limit": limit}
        if sort:
            params["sort"] = sort
        if self.api_key:
            params["api_key"] = self.api_key
        for attempt in range(5):
            try:
                resp = self.session.get(API_URL, params=params, timeout=30)
            except requests.RequestException as exc:
                if attempt == 4:
                    raise RuntimeError(self._scrub(f"request failed: {type(exc).__name__}")) from None
                time.sleep(2**attempt)
                continue
            if resp.status_code == 404:
                return {"meta": {"results": {"total": 0}}, "results": []}, len(resp.content)
            if resp.status_code in (429, 500, 502, 503, 504):
                time.sleep(2**attempt)
                continue
            resp.raise_for_status()
            return resp.json(), len(resp.content)
        raise RuntimeError(f"gave up after retries (last status {resp.status_code})")

    def _scrub(self, text: str) -> str:
        return text.replace(self.api_key, "***") if self.api_key else text

    def total(self, search: str) -> int:
        data, _ = self.get(search, limit=1)
        return int(data["meta"]["results"]["total"])


def name_query(name: str) -> str:
    return f'openfda.generic_name:"{name}"'


def check_drug(client: FdaClient, name: str, today: str) -> dict:
    base = f"{name_query(name)} AND {RX}"
    row = {"generic_name": name, "checked_on": today}
    row["rx_labels"] = client.total(base)
    row["rx_exact_name_labels"] = client.total(
        f'openfda.generic_name.exact:"{name.upper()}" AND {RX}'
    )
    for column, field in SECTIONS.items():
        row[column] = client.total(f"{base} AND _exists_:{field}")
        time.sleep(PAUSE_SECONDS)
    all_four = " AND ".join(f"_exists_:{f}" for f in SECTIONS.values())
    row["rx_with_all_four"] = client.total(f"{base} AND {all_four}")
    # The real test: how many usable single-ingredient labels exist among the
    # newest complete ones. Counting matches alone let combination products
    # (for example aspirin, pseudoephedrine) look available when they were not.
    chosen = []
    if row["rx_with_all_four"] > 0:
        data, _ = client.get(build_query(name), limit=FETCH_WINDOW, sort="effective_time:desc")
        chosen = select_labels(data.get("results", []), name, keep=FETCH_WINDOW)
    row["single_ingredient_in_window"] = len(chosen)
    row["sample_record_bytes"] = (
        sum(len(json.dumps(label)) for label in chosen) // len(chosen) if chosen else 0
    )
    if len(chosen) >= LABELS_PER_DRUG:
        row["status"] = "ok"
    elif chosen:
        row["status"] = "thin"  # usable, but fewer than the target number of labels
    else:
        row["status"] = "none"
    return row


def load_api_key(env_path: Path = ROOT / ".env") -> str | None:
    if os.environ.get("OPENFDA_API_KEY"):
        return os.environ["OPENFDA_API_KEY"]
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            if line.startswith("OPENFDA_API_KEY="):
                return line.split("=", 1)[1].strip() or None
    return None


def done_names(out_csv: Path) -> set[str]:
    if not out_csv.exists():
        return set()
    with open(out_csv, newline="", encoding="utf-8") as handle:
        return {row["generic_name"] for row in csv.DictReader(handle)}


def run(client: FdaClient, drugs_csv: Path, out_csv: Path, today: str) -> int:
    with open(drugs_csv, newline="", encoding="utf-8") as handle:
        names = [row["generic_name"] for row in csv.DictReader(handle)]
    finished = done_names(out_csv)
    is_new = not out_csv.exists()
    written = 0
    with open(out_csv, "a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        if is_new:
            writer.writeheader()
        for name in names:
            if name in finished:
                continue
            writer.writerow(check_drug(client, name, today))
            handle.flush()  # saved after every drug
            written += 1
            if written % 20 == 0:
                print(f"checked {written + len(finished)} / {len(names)}", flush=True)
    return written


if __name__ == "__main__":
    api_key = load_api_key()
    print("API key found" if api_key else "No API key: running with the lower limit")
    count = run(FdaClient(api_key), DRUGS_CSV, OUT_CSV, dt.date.today().isoformat())
    print(f"done, wrote {count} new rows to {OUT_CSV.name}")
