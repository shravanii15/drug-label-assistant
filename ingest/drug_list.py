"""Load the drug list, with a gate that blocks the pipeline on unreviewed rows.

Why: the list is AI-drafted and then reviewed by a person. Any row that is not
marked human_verified (with a reviewer and a date) must stop the pipeline, so
nothing unreviewed ends up in the published results.
"""
from __future__ import annotations

import csv
from pathlib import Path

DRUGS_CSV = Path(__file__).resolve().parent / "drugs.csv"


class UnverifiedDrugs(RuntimeError):
    """Raised when the list still has rows nobody has reviewed."""


def read_rows(path: Path = DRUGS_CSV) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def unverified(rows: list[dict]) -> list[str]:
    return [
        r["generic_name"]
        for r in rows
        if r["review_status"] != "human_verified"
        or not r["verified_by"].strip()
        or not r["verified_on"].strip()
    ]


def load_verified(path: Path = DRUGS_CSV) -> list[str]:
    """Return drug names, or raise if any row is not human-verified."""
    rows = read_rows(path)
    pending = unverified(rows)
    if pending:
        raise UnverifiedDrugs(
            f"{len(pending)} drugs need human review before the pipeline runs: "
            + ", ".join(pending)
        )
    return [r["generic_name"] for r in rows]
