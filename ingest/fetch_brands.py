"""Find the brand names for each listed drug, using tiny openFDA count queries.

Why: the labels we pull are mostly from generic makers, so their brand name field
just repeats the generic name. People know "Lipitor", not "atorvastatin", so the
Ask page needs real brand names. Nothing is downloaded except small counts.

Two steps per drug, both cached in data/brand_cache.json so a stop loses nothing:
  1. Count the brand-name values on the drug's prescription labels.
  2. For each candidate brand, count the active ingredients on labels sold under that
     name. Keep the brand only if every one of them is the listed drug, so a
     combination product (for example Synjardy XR, which also holds empagliflozin)
     is not offered as if it were the single drug.

Output: ingest/brands.csv (drug, brand, labels, checked_on). Run from the project root:
    python -m ingest.fetch_brands
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import re
import time
from pathlib import Path

import requests

from ingest.check_drugs import load_api_key
from ingest.drug_list import read_rows

API_URL = "https://api.fda.gov/drug/label.json"
ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data" / "brand_cache.json"
OUT = Path(__file__).resolve().parent / "brands.csv"
MAX_CANDIDATES = 8      # brand names tried per drug, most common first
MAX_KEPT = 5            # brand names kept per drug


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def candidate_brands(drug: str, counts: list[tuple[str, int]], limit: int = MAX_CANDIDATES) -> list[tuple[str, int]]:
    """Brand-name values worth checking: not the generic name again, no strengths, no typos of it."""
    drug_words = _words(drug)
    roots = {w[:5] for w in drug_words if len(w) >= 4}
    seen: set[str] = set()
    kept: list[tuple[str, int]] = []
    for term, n in counts:
        key = term.lower().strip()
        if key in seen or not key or len(key) > 30 or any(ch.isdigit() for ch in key):
            continue
        words = _words(key)
        if not words or any(w[:5] in roots for w in words if len(w) >= 4):
            continue                     # the generic name (or a salt form or typo of it)
        if any(w in {"tablets", "capsules", "injection", "solution", "usp", "oral", "extended", "release"} for w in words):
            continue
        seen.add(key)
        kept.append((term, n))
    return kept[:limit]


def is_single_ingredient(drug: str, substances: list[str]) -> bool:
    """True when every active ingredient listed under the brand is the listed drug."""
    if not substances:
        return False
    first = _words(drug)[0]
    return all(_words(s) and _words(s)[0] == first for s in substances)


def display_name(term: str) -> str:
    return term.title() if term.isupper() or term.islower() else term


def api_count(key: str, search: str, field: str, limit: int) -> list[dict]:
    params = {"search": search, "count": field, "limit": limit, "api_key": key}
    for attempt in range(4):
        response = requests.get(API_URL, params=params, timeout=30)
        if response.status_code == 404:
            return []
        if response.ok:
            return response.json().get("results", [])
        time.sleep(2 ** attempt)
    response.raise_for_status()
    return []


def run() -> dict:
    key = load_api_key()
    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    today = dt.date.today().isoformat()
    rows = []
    drugs = [r["generic_name"] for r in read_rows()]
    for i, drug in enumerate(drugs, 1):
        entry = cache.get(drug)
        if entry is None:
            search = (f'openfda.generic_name:"{drug}" AND openfda.product_type:"HUMAN PRESCRIPTION DRUG"'
                      ' AND NOT openfda.generic_name:"and"')
            counts = [(r["term"], r["count"]) for r in api_count(key, search, "openfda.brand_name.exact", 60)]
            time.sleep(0.3)
            entry = []
            for term, n in candidate_brands(drug, counts):
                sub = api_count(key, f'openfda.brand_name.exact:"{term}" AND openfda.product_type:"HUMAN PRESCRIPTION DRUG"',
                                "openfda.substance_name.exact", 10)
                time.sleep(0.3)
                if is_single_ingredient(drug, [r["term"] for r in sub]):
                    entry.append([display_name(term), n])
            cache[drug] = entry
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            CACHE.write_text(json.dumps(cache), encoding="utf-8")
        merged: dict[str, int] = {}
        for brand, n in entry:
            merged[brand.lower()] = merged.get(brand.lower(), 0) + n
        shown = {b.lower(): b for b, _ in entry}
        for low, n in sorted(merged.items(), key=lambda kv: -kv[1])[:MAX_KEPT]:
            rows.append({"drug": drug, "brand": shown[low], "labels": n, "checked_on": today})
        if i % 50 == 0:
            print(f"  {i}/{len(drugs)} drugs checked", flush=True)
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["drug", "brand", "labels", "checked_on"])
        w.writeheader()
        w.writerows(rows)
    return {"drugs": len(drugs), "brands": len(rows), "drugs_with_brand": len({r["drug"] for r in rows})}


if __name__ == "__main__":
    print(run())
