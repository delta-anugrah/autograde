"""The grading counter follows the date part of the format (Gradis shape, 2026-12-10).

A format with the full date keeps a counter per working day, as before. A format with the year
only (`22{YY}02{NNNNNN}`, as the client's handheld numbers) keeps one counter for the year: it
must never restart daily, or the next day draws yesterday's numbers again and tap 2 has to skip
past every number already issued (and fails after `NOMOR_COBA_MAKS`, about a month in).
"""
from __future__ import annotations

from palmgrade.repositories.console_repository import ConsoleStore

GRADIS = "22{YY}02{NNNNNN}"
HARIAN = "{ALAT}-{YYMMDD}-{NNN}"


def _trip(store: ConsoleStore, spb: str, hari: str, format_: str = GRADIS) -> str:
    gid = store.nfc_mulai(spb, work_date=hari, started_at=1.0)
    return store.nfc_selesai(gid, finished_at=2.0, work_date=hari, awalan="AG01", format_grading=format_)


def test_a_yearly_format_runs_on_across_days(tmp_path):
    store = ConsoleStore(tmp_path / "console.db")
    assert _trip(store, "SPB-1", "2026-12-10") == "222602000001"
    assert _trip(store, "SPB-2", "2026-12-10") == "222602000002"
    assert _trip(store, "SPB-3", "2026-12-11") == "222602000003"


def test_a_yearly_format_restarts_with_the_working_days_year(tmp_path):
    store = ConsoleStore(tmp_path / "console.db")
    assert _trip(store, "SPB-1", "2026-12-31") == "222602000001"
    assert _trip(store, "SPB-2", "2027-01-01") == "222702000001"


def test_a_daily_format_still_restarts_every_day(tmp_path):
    store = ConsoleStore(tmp_path / "console.db")
    assert _trip(store, "SPB-1", "2026-12-10", HARIAN) == "AG01-261210-001"
    assert _trip(store, "SPB-2", "2026-12-11", HARIAN) == "AG01-261211-001"


def test_the_two_counters_never_disturb_each_other(tmp_path):
    # Support switches the format on the hub in the middle of a day, and back.
    store = ConsoleStore(tmp_path / "console.db")
    assert _trip(store, "SPB-1", "2026-12-10", HARIAN) == "AG01-261210-001"
    assert _trip(store, "SPB-2", "2026-12-10") == "222602000001"
    assert _trip(store, "SPB-3", "2026-12-10", HARIAN) == "AG01-261210-002"
    assert _trip(store, "SPB-4", "2026-12-11") == "222602000002"


def test_a_danger_zone_wipe_keeps_the_yearly_counter(tmp_path):
    store = ConsoleStore(tmp_path / "console.db")
    assert _trip(store, "SPB-1", "2026-12-10") == "222602000001"
    with store._lock, store._db:
        store._db.execute("DELETE FROM nfc_gradings")
    assert _trip(store, "SPB-2", "2026-12-11") == "222602000002"
