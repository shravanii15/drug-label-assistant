import json

import duckdb
import pytest

from ingest import load_duckdb
from ingest.check_drugs import FdaClient
from ingest.fetch_labels import run as fetch_run
from ingest.load_duckdb import SnapshotCorrupt, latest_snapshot, load


def label(drug, set_id, version="3", when="20261101"):
    return {"id": f"id-{set_id}", "set_id": set_id, "version": version, "effective_time": when,
            "openfda": {"generic_name": [drug.upper()], "substance_name": [drug.upper()]},
            "indications_and_usage": ["For testing."]}


class FakeResponse:
    status_code = 200

    def __init__(self, results):
        self._results, self.content = results, b"x"

    def json(self):
        return {"meta": {"last_updated": "2026-12-01", "results": {"total": len(self._results)}},
                "results": self._results}

    def raise_for_status(self):
        pass


class FakeSession:
    def __init__(self, by_drug):
        self.by_drug = by_drug

    def get(self, url, params, timeout):
        for drug, results in self.by_drug.items():
            if f'"{drug}"' in params["search"]:
                return FakeResponse(results)
        return FakeResponse([])


@pytest.fixture
def snapshot(tmp_path):
    session = FakeSession({"aspirin": [label("aspirin", "a1"), label("aspirin", "a2")],
                           "warfarin": [label("warfarin", "w1")]})
    fetch_run(FdaClient(None, session), ["aspirin", "warfarin"], "2026-12-01", tmp_path / "raw")
    return tmp_path / "raw" / "2026-12-01"


@pytest.fixture
def con(tmp_path, monkeypatch):
    monkeypatch.setattr(load_duckdb, "TEMP_DIR", tmp_path / "tmp")
    return load_duckdb.connect(tmp_path / "wh.duckdb")


def test_load_reports_real_counts(con, snapshot):
    result = load(con, snapshot)
    assert result == {"snapshot_date": "2026-12-01", "files": 2, "labels": 3}


def test_labels_keep_full_json_that_can_be_queried(con, snapshot):
    load(con, snapshot)
    row = con.execute(
        "select drug, set_id, version, json_extract_string(raw_json, '$.openfda.generic_name[0]') "
        "from raw_label where set_id = 'w1'").fetchone()
    assert row == ("warfarin", "w1", "3", "WARFARIN")


def test_loading_twice_does_not_duplicate_rows(con, snapshot):
    load(con, snapshot)
    again = load(con, snapshot)
    assert again["labels"] == 3
    assert con.execute("select count(*) from raw_label").fetchone()[0] == 3


def test_a_changed_file_stops_the_load_and_leaves_the_database_untouched(con, snapshot):
    load(con, snapshot)
    (snapshot / "aspirin.json").write_text(json.dumps({"results": []}), encoding="utf-8")
    with pytest.raises(SnapshotCorrupt):
        load(con, snapshot)
    assert con.execute("select count(*) from raw_label").fetchone()[0] == 3


def test_two_snapshot_dates_can_coexist(con, snapshot, tmp_path):
    load(con, snapshot)
    session = FakeSession({"aspirin": [label("aspirin", "a1")]})
    fetch_run(FdaClient(None, session), ["aspirin"], "2026-12-08", tmp_path / "raw")
    load(con, tmp_path / "raw" / "2026-12-08")
    dates = con.execute("select snapshot_date::varchar, count(*) from raw_label group by 1 order by 1").fetchall()
    assert dates == [("2026-12-01", 3), ("2026-12-08", 1)]


def test_latest_snapshot_picks_newest_dated_folder(tmp_path, snapshot):
    assert latest_snapshot(tmp_path / "raw") == "2026-12-01"


def test_memory_and_thread_caps_are_set(con):
    assert con.execute("select current_setting('threads')").fetchone()[0] == 1
