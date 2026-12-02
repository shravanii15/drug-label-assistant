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


def lab(drug, n, combo=False):
    subs = [drug.upper(), "OTHER"] if combo else [drug.upper()]
    return {"set_id": f"s{n}", "openfda": {"generic_name": [drug.upper()], "substance_name": subs}}


class ResultsSession:
    """Totals come from `total`; the label window comes from `labels`."""

    def __init__(self, total, labels):
        self.total, self.labels = total, labels

    def get(self, url, params, timeout):
        resp = FakeResponse(total=self.total)
        if params["limit"] > 1:
            resp.json = lambda: {"meta": {"results": {"total": self.total}}, "results": self.labels}
        return resp


def test_ok_when_five_or_more_single_ingredient_labels():
    session = ResultsSession(8, [lab("ibuprofen", i) for i in range(6)])
    row = check_drug(FdaClient(None, session), "ibuprofen", "2026-12-01")
    assert row["single_ingredient_in_window"] == 6 and row["status"] == "ok"
    assert row["sample_record_bytes"] > 0


def test_thin_when_between_one_and_four_usable_labels():
    session = ResultsSession(9, [lab("hydrocodone", 1)] + [lab("hydrocodone", i, combo=True) for i in range(2, 9)])
    row = check_drug(FdaClient(None, session), "hydrocodone", "2026-12-01")
    assert row["single_ingredient_in_window"] == 1 and row["status"] == "thin"


def test_none_when_every_match_is_a_combination_product():
    # The aspirin case: 18 matching labels, all combinations.
    session = ResultsSession(18, [lab("aspirin", i, combo=True) for i in range(18)])
    row = check_drug(FdaClient(None, session), "aspirin", "2026-12-01")
    assert row["rx_with_all_four"] == 18
    assert row["single_ingredient_in_window"] == 0 and row["status"] == "none"


def test_none_when_the_drug_has_no_labels_at_all():
    row = check_drug(FdaClient(None, FakeSession([])), "ghostdrug", "2026-12-01")
    assert row["rx_labels"] == 0 and row["status"] == "none"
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
