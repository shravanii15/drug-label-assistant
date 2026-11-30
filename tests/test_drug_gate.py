import pytest

from ingest.drug_list import UnverifiedDrugs, load_verified, unverified

GOOD = {"generic_name": "aspirin", "therapeutic_area": "pain",
        "review_status": "human_verified", "verified_by": "A", "verified_on": "2026-11-30"}


def test_verified_row_passes():
    assert unverified([GOOD]) == []


def test_ai_proposed_row_is_flagged():
    bad = {**GOOD, "generic_name": "x", "review_status": "ai_proposed",
           "verified_by": "", "verified_on": ""}
    assert unverified([GOOD, bad]) == ["x"]


def test_verified_status_without_reviewer_is_still_flagged():
    assert unverified([{**GOOD, "verified_by": ""}]) == ["aspirin"]


def test_gate_blocks_the_pipeline_until_everything_is_reviewed(tmp_path):
    path = tmp_path / "d.csv"
    rows = [
        "generic_name,therapeutic_area,review_status,verified_by,verified_on",
        "aspirin,pain,human_verified,A,2026-11-30",
        "newdrug,pain,ai_proposed,,",
    ]
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    with pytest.raises(UnverifiedDrugs, match="newdrug"):
        load_verified(path)
