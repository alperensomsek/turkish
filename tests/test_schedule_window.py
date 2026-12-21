from datetime import datetime, timezone

import pytest

import schedule_window as sw


def utc(h, m=0, day=22):
    return datetime(2026, 12, day, h, m, tzinfo=timezone.utc)


@pytest.fixture
def warsaw(monkeypatch):
    for k, v in {"BOT_TZ": "Europe/Warsaw", "BOT_UTC_OFFSET": "1", "SEND_BY": "08:45", "DAY_END_HOUR": "15",
                 "LATE_BUDGET_MIN": "90", "MIN_BUDGET_MIN": "30", "QUIET_HOURS": "23-7",
                 "SLOT_START_HOUR": "15", "SLOTS_PER_DAY": "1"}.items():
        monkeypatch.setenv(k, v)


@pytest.fixture
def istanbul(monkeypatch, warsaw):
    monkeypatch.setenv("BOT_TZ", "Europe/Istanbul")
    monkeypatch.setenv("BOT_UTC_OFFSET", "3")
    monkeypatch.setenv("SLOT_START_HOUR", "3")
    monkeypatch.setenv("SLOTS_PER_DAY", "2")


def test_on_time_night_start_keeps_full_budget(warsaw):
    assert sw.budget(240, utc(1, 17)) == 240          # 02:17 Varşova → 08:45'e 6.5 saat var


def test_delayed_start_is_cut_to_send_by(warsaw):
    assert sw.budget(240, utc(5, 0)) == pytest.approx(155)  # 06:00 Varşova → 08:35'e kadar


def test_morning_missed_uses_short_late_budget(warsaw):
    assert sw.budget(240, utc(11, 0)) == 90           # 12:00 Varşova: sabah kaçtı, 90 dk


def test_evening_run_scans_until_next_morning(warsaw):
    assert sw.budget(240, utc(20, 0)) == 240


def test_never_below_floor(warsaw):
    assert sw.budget(240, utc(7, 30)) == 30           # 08:30 → floor


def test_quiet_hours(warsaw):
    assert sw.quiet_now(utc(1)) and sw.quiet_now(utc(22, 30)) and not sw.quiet_now(utc(8))


def test_poland_one_slot_per_day(warsaw):
    assert sw.slot_key(utc(1, 17)) == sw.slot_key(utc(3, 47)) == sw.slot_key(utc(12)) == "2026-12-21-0"
    assert sw.slot_key(utc(15)) == "2026-12-22-0"     # 16:00 Varşova → yeni pencere


def test_turkey_night_and_morning_slots(istanbul):
    night = sw.slot_key(utc(19, 17, day=21))          # 22:17 TR
    assert night == sw.slot_key(utc(23, 0, day=21)) == "2026-12-21-1"
    morning = sw.slot_key(utc(0, 17))                 # 03:17 TR
    assert morning == sw.slot_key(utc(3, 17)) == "2026-12-22-0" != night
    assert sw.budget(300, utc(19, 17, day=21)) == 300
    assert sw.budget(300, utc(4, 0)) == pytest.approx(95)    # 07:00 TR → 08:35
