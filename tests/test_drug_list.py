import csv
from pathlib import Path

DRUGS = Path(__file__).resolve().parents[1] / "ingest" / "drugs.csv"
ALLOWED_STATUS = {"ai_drafted", "ai_proposed", "human_verified"}


def load():
    with open(DRUGS, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def test_has_exactly_200_drugs():
    assert len(load()) == 200


def test_names_are_unique_and_lowercase():
    names = [row["generic_name"] for row in load()]
    assert len(set(names)) == len(names)
    assert all(n == n.strip().lower() and n for n in names)


def test_every_row_has_area_and_valid_review_status():
    for row in load():
        assert row["therapeutic_area"]
        assert row["review_status"] in ALLOWED_STATUS


def test_known_interaction_drugs_are_present():
    names = {row["generic_name"] for row in load()}
    # Used later for interaction question templates, e.g. ibuprofen with lisinopril.
    assert {"ibuprofen", "lisinopril", "warfarin", "metformin", "sertraline"} <= names


def test_human_verified_rows_name_the_reviewer_and_date():
    for row in load():
        if row["review_status"] == "human_verified":
            assert row["verified_by"].strip()
            assert len(row["verified_on"]) == 10 and row["verified_on"][4] == "-"


def test_every_listed_drug_has_a_complete_openfda_label():
    check = Path(DRUGS).with_name("drug_check.csv")
    with open(check, newline="", encoding="utf-8") as handle:
        checked = {r["generic_name"]: r["status"] for r in csv.DictReader(handle)}
    for row in load():
        assert checked.get(row["generic_name"]) in ("ok", "thin"), row["generic_name"]
