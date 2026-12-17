"""Load the drug list, with a gate that blocks the pipeline on unreviewed rows.

Why: the list is AI-drafted and then reviewed. Every row must carry one of two
honest statuses, each with who or what checked it and when, or the pipeline stops:

  human_verified  a person reviewed the drug (reviewer name and date)
  rule_checked    no person reviewed it; it passed automatic rules (the checker is
                  named in verified_by, with the date). Reports must count the two
                  groups separately and never call rule_checked drugs human-verified.

Anything else, such as ai_drafted or ai_proposed, stops the pipeline, so nothing
unchecked ends up in the published results.
"""
from __future__ import annotations

import csv
from pathlib import Path

DRUGS_CSV = Path(__file__).resolve().parent / "drugs.csv"
PASSING_STATUSES = ("human_verified", "rule_checked")


class UnverifiedDrugs(RuntimeError):
    """Raised when the list still has rows nobody has reviewed."""


def read_rows(path: Path = DRUGS_CSV) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def unverified(rows: list[dict]) -> list[str]:
    return [
        r["generic_name"]
        for r in rows
        if r["review_status"] not in PASSING_STATUSES
        or not r["verified_by"].strip()
        or not r["verified_on"].strip()
    ]


def load_verified(path: Path = DRUGS_CSV) -> list[str]:
    """Return drug names, or raise if any row is neither human_verified nor rule_checked."""
    rows = read_rows(path)
    pending = unverified(rows)
    if pending:
        raise UnverifiedDrugs(
            f"{len(pending)} drugs have no valid review status (human_verified or rule_checked): "
            + ", ".join(pending)
        )
    return [r["generic_name"] for r in rows]
