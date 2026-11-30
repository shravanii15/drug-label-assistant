import pytest

from tools import preflight
from tools.preflight import Headroom, NotEnoughHeadroom, check


def test_ok_when_both_above_minimum():
    assert check(Headroom(available_ram_gb=4.0, free_disk_gb=50.0)) == []


def test_low_ram_is_reported():
    problems = check(Headroom(available_ram_gb=1.0, free_disk_gb=50.0))
    assert len(problems) == 1 and "RAM" in problems[0]


def test_low_disk_is_reported():
    problems = check(Headroom(available_ram_gb=4.0, free_disk_gb=1.0))
    assert len(problems) == 1 and "disk" in problems[0]


def test_both_low_reports_both():
    assert len(check(Headroom(0.5, 0.5))) == 2


def test_exactly_at_minimum_passes():
    assert check(Headroom(2.5, 5.0)) == []


def test_require_headroom_raises_when_tight(monkeypatch):
    monkeypatch.setattr(preflight, "read_headroom", lambda path=".": Headroom(0.5, 100.0))
    with pytest.raises(NotEnoughHeadroom):
        preflight.require_headroom()


def test_read_headroom_returns_real_positive_numbers():
    headroom = preflight.read_headroom(".")
    assert headroom.available_ram_gb > 0
    assert headroom.free_disk_gb > 0
