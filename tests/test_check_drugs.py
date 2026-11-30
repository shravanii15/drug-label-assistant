import csv

import pytest
import requests

from ingest import check_drugs
from ingest.check_drugs import FdaClient, check_drug, load_api_key, run


class FakeResponse:
    def __init__(self, status=200, total=0, size=100):
        self.status_code = status
        self.content = b"x" * size
        self._total = total

    def json(self):
        return {"meta": {"results": {"total": self._total}}, "results": []}

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError("bad")


class FakeSession:
    """Answers by looking at the search string, and records every call."""

    def __init__(self, rules):
        self.rules = rules
        self.calls = []

    def get(self, url, params, timeout):
        self.calls.append(params)
        for needle, response in self.rules:
            if needle in params["search"]:
                return response
        return FakeResponse(status=404)


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(check_drugs.time, "sleep", lambda s: None)


def test_404_means_zero_matches():
    client = FdaClient(None, FakeSession([]))
    assert client.total('openfda.generic_name:"nothing"') == 0


def test_check_drug_ok_when_a_complete_label_exists():
    session = FakeSession([("_exists_", FakeResponse(total=3, size=5000)),
                           ("", FakeResponse(total=7))])
    row = check_drug(FdaClient(None, session), "ibuprofen", "2026-12-01")
    assert row["rx_with_all_four"] == 3
    assert row["sample_record_bytes"] == 5000
    assert row["status"] == "ok"


def test_check_drug_flags_drug_with_no_complete_label():
    row = check_drug(FdaClient(None, FakeSession([])), "ghostdrug", "2026-12-01")
    assert row["rx_labels"] == 0 and row["status"] == "no_complete_label"
    assert row["sample_record_bytes"] == 0


def test_retries_on_429_then_succeeds():
    class Flaky:
        def __init__(self):
            self.n = 0

        def get(self, url, params, timeout):
            self.n += 1
            return FakeResponse(status=429) if self.n < 3 else FakeResponse(total=5)

    assert FdaClient(None, Flaky()).total("x") == 5


def test_api_key_is_sent_but_never_leaks_in_errors():
    class Boom:
        def get(self, url, params, timeout):
            raise requests.ConnectionError(f"failed for api_key={params['api_key']}")

    client = FdaClient("SECRET123", Boom())
    with pytest.raises(RuntimeError) as err:
        client.get("x")
    assert "SECRET123" not in str(err.value)


def test_run_resumes_and_skips_finished_drugs(tmp_path):
    drugs = tmp_path / "drugs.csv"
    drugs.write_text("generic_name\naspirin\nwarfarin\n", encoding="utf-8")
    out = tmp_path / "out.csv"
    session = FakeSession([("_exists_", FakeResponse(total=2)), ("", FakeResponse(total=4))])
    assert run(FdaClient(None, session), drugs, out, "2026-12-01") == 2
    calls_first = len(session.calls)
    assert run(FdaClient(None, session), drugs, out, "2026-12-01") == 0
    assert len(session.calls) == calls_first  # nothing re-requested
    with open(out, newline="", encoding="utf-8") as handle:
        assert [r["generic_name"] for r in csv.DictReader(handle)] == ["aspirin", "warfarin"]


def test_load_api_key_reads_env_file(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENFDA_API_KEY", raising=False)
    env = tmp_path / ".env"
    env.write_text("OPENFDA_API_KEY=abc123\n", encoding="utf-8")
    assert load_api_key(env) == "abc123"
    assert load_api_key(tmp_path / "missing.env") is None
