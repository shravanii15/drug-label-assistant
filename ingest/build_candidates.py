"""Build the list of candidate drugs for the larger drug set, using tiny count queries.

Steps (nothing is downloaded except small counts, a few KB in total):
  1. Ask openFDA for the 1,000 most common prescription generic names.
  2. Drop combination names (comma, slash, AND) and non-drug items (gases, imaging
     agents and similar), and merge salt forms into one base name.
  3. For each exact name, count labels that have all four sections we use.
  4. Keep base names with at least MIN_LABELS such labels, minus drugs already listed.

The output is a candidate list for review. The label pull is a separate step that
needs approval. Run from the project root:  python -m ingest.build_candidates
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
from ingest.label_rules import RX, SECTIONS

API_URL = "https://api.fda.gov/drug/label.json"
OUT = Path(__file__).resolve().parent / "drug_candidates.csv"
MIN_LABELS = 5

# Words that name a salt, hydrate or form, not the drug itself. Removed from the END of a name.
SALT_WORDS = {
    "hydrochloride", "hcl", "dihydrochloride", "sodium", "potassium", "calcium", "magnesium", "sulfate",
    "sulphate", "succinate", "tartrate", "bitartrate", "maleate", "mesylate", "besylate", "acetate",
    "citrate", "phosphate", "fumarate", "hydrobromide", "bromide", "chloride", "nitrate", "anhydrous",
    "monohydrate", "dihydrate", "trihydrate", "hemihydrate", "hydrate", "propionate", "valerate",
    "dipropionate", "hemisulfate", "lactate", "gluconate", "oxide", "carbonate", "hydroxide", "tosylate",
    "xinafoate", "medoxomil", "axetil", "pamoate", "stearate", "decanoate", "enanthate", "cypionate",
    "disodium", "dipotassium", "monosodium", "mononitrate", "dinitrate", "fumarate", "oxalate",
    "saccharate", "aspartate", "bisulfate", "hexahydrate", "pentahydrate", "sesquihydrate",
    "hyclate", "tromethamine", "meglumine", "dimeglumine", "olamine", "epolamine", "proxetil", "cilexetil",
    "etexilate", "methylsulfate", "acetonide", "furoate", "benzoate", "ethylsuccinate", "malate", "dimesylate",
    "mandelate", "macrocrystals", "mofetil",
    # dosage-form words that appear in some openFDA names
    "tablets", "tablet", "er", "oral", "topical", "otic", "ophthalmic", "injection", "capsules", "solution",
}
# A name that is only a salt part is not a drug on its own.
BARE_ION_NAMES = {"potassium", "calcium", "sodium", "magnesium", "iron", "zinc", "lithium", "ammonium", "nitric"}
# Items that are not "a drug people ask about in a label QA app": gases, imaging and test agents, fluids.
EXCLUDE_WORDS = ("oxygen", "nitrogen", "carbon dioxide", "helium", "air", "water", "dextrose", "sodium chloride",
                 "technetium", "tc 99", "99m", " f 18", " f18", "fludeoxyglucose", "gallium", "indium", "iodine i",
                 " i 123", " i 131", " c 11", " n 13", "rubidium", "thallous", "xenon", "krypton", "contrast",
                 "iohexol", "iopamidol", "iodixanol", "gadolinium", "gadobutrol", "lactated ringer", "plasma",
                 "albumin", "immune globulin", "vaccine", "antivenom", "allergenic", "heparin lock")


def base_name(exact_name: str) -> str:
    words = exact_name.lower().split()
    while len(words) > 1 and words[-1] in SALT_WORDS:
        words.pop()
    return " ".join(words)


def is_combination(name: str) -> bool:
    return any(token in name for token in (",", "/", " AND ", "&", "+"))


def is_excluded(name: str) -> bool:
    lowered = f" {name.lower()} "
    return (any(word in lowered for word in EXCLUDE_WORDS) or bool(re.search(r"\d", name))
            or "-" in name or "%" in name or "." in name)


def select(counts: dict[str, int], existing: set[str], minimum: int = MIN_LABELS) -> list[tuple[str, int]]:
    """counts: exact name -> labels with all four sections. Returns (base name, total), biggest first."""
    merged: dict[str, int] = {}
    for exact, n in counts.items():
        if is_combination(exact) or is_excluded(exact):
            continue
        base = base_name(exact)
        if base in BARE_ION_NAMES:
            continue
        merged[base] = merged.get(base, 0) + n
    return sorted(((b, n) for b, n in merged.items() if n >= minimum and b not in existing),
                  key=lambda x: (-x[1], x[0]))


def api_get(key: str, **params) -> dict:
    params["api_key"] = key
    for attempt in range(5):
        response = requests.get(API_URL, params=params, timeout=30)
        if response.status_code == 404:
            return {"meta": {"results": {"total": 0}}, "results": []}
        if response.status_code in (429, 500, 502, 503, 504):
            time.sleep(2 ** attempt)
            continue
        response.raise_for_status()
        return response.json()
    raise RuntimeError("openFDA kept failing; stopped")


CACHE = Path(__file__).resolve().parents[1] / "data" / "candidate_counts.json"


def run() -> dict:
    key = load_api_key()
    if not key:
        raise SystemExit("No API key in .env")
    top = api_get(key, search=RX, count="openfda.generic_name.exact", limit=1000)["results"]
    all_four = " AND ".join(f"_exists_:{f}" for f in SECTIONS.values())
    counts: dict[str, int] = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    for i, row in enumerate(top, 1):
        name = row["term"]
        if name in counts or is_combination(name) or is_excluded(name):
            continue
        q = f'openfda.generic_name.exact:"{name}" AND {RX} AND {all_four}'
        counts[name] = int(api_get(key, search=q, limit=1)["meta"]["results"]["total"])
        time.sleep(0.3)
        CACHE.parent.mkdir(exist_ok=True)
        CACHE.write_text(json.dumps(counts))   # saved as we go, so a stop loses nothing
        if i % 100 == 0:
            print(f"  counted {i}/1000", flush=True)
    existing = {r["generic_name"].lower() for r in read_rows()}
    chosen = select(counts, existing)
    with open(OUT, "w", newline="", encoding="utf-8") as handle:
        w = csv.writer(handle)
        w.writerow(["generic_name", "labels_with_all_four_exact_name", "checked_on"])
        today = dt.date.today().isoformat()
        for name, n in chosen:
            w.writerow([name, n, today])
    return {"top_groups": len(top), "counted": len(counts), "new_candidates": len(chosen), "existing": len(existing)}


if __name__ == "__main__":
    print(run())
