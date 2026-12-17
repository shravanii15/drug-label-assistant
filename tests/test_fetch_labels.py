import json

from ingest import fetch_labels
from ingest.check_drugs import FdaClient
from ingest.fetch_labels import (build_query, is_single_ingredient, run,
                                 select_labels, sha256_of)


def label(name, set_id, when="20261101", substances=None):
    subs = substances if substances is not None else [name]
    return {"set_id": set_id, "effective_time": when,
            "openfda": {"generic_name": [name], "substance_name": subs}}


class FakeResponse:
    status_code = 200

    def __init__(self, results):
        self._results = results
        self.content = b"x" * 10

    def json(self):
        return {"meta": {"last_updated": "2026-11-30", "results": {"total": len(self._results)}},
                "results": self._results}

    def raise_for_status(self):
        pass


class FakeSession:
    def __init__(self, results):
        self.results = results
        self.calls = []

    def get(self, url, params, timeout):
        self.calls.append(params)
        return FakeResponse(self.results)


def test_salt_and_hydrate_forms_count_as_single_ingredient():
    assert is_single_ingredient(label("AMLODIPINE BESYLATE", "a"), "amlodipine")
    both = label("NITROFURANTOIN", "n", substances=["NITROFURANTOIN", "NITROFURANTOIN MONOHYDRATE"])
    assert is_single_ingredient(both, "nitrofurantoin")


def test_combination_products_are_rejected_in_every_format():
    slash = label("OLMESARTAN / AMLODIPINE", "b", substances=["OLMESARTAN", "AMLODIPINE BESYLATE"])
    comma = label("EMPAGLIFLOZIN, LINAGLIPTIN", "c", substances=["EMPAGLIFLOZIN", "LINAGLIPTIN"])
    hyphen = label("GLYBURIDE-METFORMIN HYDROCHLORIDE", "d", substances=["GLYBURIDE", "METFORMIN HYDROCHLORIDE"])
    assert not is_single_ingredient(slash, "amlodipine")
    assert not is_single_ingredient(comma, "linagliptin")
    assert not is_single_ingredient(hyphen, "glyburide")


def test_label_without_substance_list_is_excluded():
    assert not is_single_ingredient({"openfda": {"generic_name": ["ASPIRIN"]}}, "aspirin")
    assert not is_single_ingredient({"openfda": {}}, "aspirin")


def test_select_keeps_newest_first_order_and_caps_at_five():
    results = [label("DRUG", f"id{i}") for i in range(10)]
    results.insert(1, label("A / B", "combo", substances=["DRUG", "OTHER"]))
    chosen = select_labels(results, "drug")
    assert [c["set_id"] for c in chosen] == ["id0", "id1", "id2", "id3", "id4"]


def test_query_requires_all_four_sections_and_prescription():
    q = build_query("ibuprofen")
    assert 'generic_name:"ibuprofen"' in q and "HUMAN PRESCRIPTION DRUG" in q
    for field in ("indications_and_usage", "dosage_and_administration",
                  "contraindications", "drug_interactions"):
        assert f"_exists_:{field}" in q


def test_run_writes_files_and_manifest_with_matching_hashes(tmp_path):
    session = FakeSession([label("ASPIRIN", "s1"), label("ASPIRIN", "s2")])
    count = run(FdaClient(None, session), ["aspirin"], "2026-11-30", tmp_path)
    assert count == 1
    snap = tmp_path / "2026-11-30"
    manifest = json.loads((snap / "manifest.json").read_text(encoding="utf-8"))
    entry = manifest["drugs"]["aspirin"]
    assert entry["labels_kept"] == 2 and entry["set_ids"] == ["s1", "s2"]
    assert entry["sha256"] == sha256_of(snap / entry["file"])
    assert json.loads((snap / "aspirin.json").read_text(encoding="utf-8"))["snapshot_date"] == "2026-11-30"


def test_run_resumes_without_refetching_intact_files(tmp_path):
    session = FakeSession([label("ASPIRIN", "s1")])
    run(FdaClient(None, session), ["aspirin", "warfarin"], "2026-11-30", tmp_path)
    first = len(session.calls)
    assert run(FdaClient(None, session), ["aspirin", "warfarin"], "2026-11-30", tmp_path) == 0
    assert len(session.calls) == first


def test_run_refetches_a_file_that_was_corrupted(tmp_path):
    session = FakeSession([label("ASPIRIN", "s1")])
    run(FdaClient(None, session), ["aspirin"], "2026-11-30", tmp_path)
    (tmp_path / "2026-11-30" / "aspirin.json").write_text("{broken", encoding="utf-8")
    assert run(FdaClient(None, session), ["aspirin"], "2026-11-30", tmp_path) == 1


def test_main_path_uses_the_verification_gate():
    assert fetch_labels.load_verified.__module__ == "ingest.drug_list"


def test_only_new_skips_drugs_in_earlier_snapshots(tmp_path):
    import json
    from ingest.fetch_labels import names_in_earlier_snapshots
    for date, drugs in (("2026-12-01", ["a", "b"]), ("2026-12-17", ["c"])):
        d = tmp_path / date
        d.mkdir()
        (d / "manifest.json").write_text(json.dumps({"drugs": {n: {} for n in drugs}}))
    assert names_in_earlier_snapshots("2026-12-17", tmp_path) == {"a", "b"}
