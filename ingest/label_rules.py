"""Shared rules for choosing openFDA labels, used by the check and the pull.

Keeping them in one place means the availability check and the snapshot can
never disagree about what counts as a usable label.
"""
from __future__ import annotations

RX = 'openfda.product_type:"HUMAN PRESCRIPTION DRUG"'
SECTIONS = {
    "rx_with_indications": "indications_and_usage",
    "rx_with_dosage": "dosage_and_administration",
    "rx_with_contraindications": "contraindications",
    "rx_with_interactions": "drug_interactions",
}
LABELS_PER_DRUG = 5
FETCH_WINDOW = 30  # newest complete labels to look through for single-ingredient ones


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
