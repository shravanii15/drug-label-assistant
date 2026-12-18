import json
from pathlib import Path

SITE = Path("app/site/data")


def test_every_plain_name_is_a_real_drug_with_short_text():
    drugs = {d["drug"] for d in json.loads((SITE / "drugs.json").read_text(encoding="utf-8"))["drugs"]}
    plain = json.loads((SITE / "plain.json").read_text(encoding="utf-8"))
    assert plain and set(plain) <= drugs
    assert all(0 < len(v) <= 40 for v in plain.values())
