"""A grading number is never issued twice, whatever the format did since (review 2026-12-03).

`{ALAT}-{YYMMDD}-{NNN}` on 2026-12-27 and `{ALAT}-{DD}{MM}{YY}-{NNN}` on 2027-12-26 render the
same string. Every number ever issued is kept in `nfc_nomor_terbit` (never emptied, like
`nfc_urut`), and tap 2 skips the counter past any number already in it.
"""
from __future__ import annotations

import pytest

from palmgrade.domain.bahaya import MODE_HAPUS, tabel_dihapus
from palmgrade.domain.operator_error import NOMOR_GRADING_HABIS, InvalidInput
from palmgrade.repositories import console_kartu_repository as repo
from palmgrade.repositories.console_repository import ConsoleStore

FORMAT_LAIN = "{ALAT}-{DD}{MM}{YY}-{NNN}"


def _trip(store: ConsoleStore, spb: str, hari: str, format_: str = "{ALAT}-{YYMMDD}-{NNN}") -> str:
    gid = store.nfc_mulai(spb, work_date=hari, started_at=1.0)
    return store.nfc_selesai(gid, finished_at=2.0, work_date=hari, awalan="AG01", format_grading=format_)


def test_a_number_another_format_already_issued_is_skipped(tmp_path):
    store = ConsoleStore(tmp_path / "console.db")
    assert _trip(store, "SPB-1", "2026-12-27") == "AG01-261227-001"
    # Same string from the other format a year later: the counter moves on instead of a 500.
    assert _trip(store, "SPB-2", "2027-12-26", FORMAT_LAIN) == "AG01-261227-002"


def test_a_danger_zone_wipe_never_brings_a_number_back(tmp_path):
    store = ConsoleStore(tmp_path / "console.db")
    assert _trip(store, "SPB-1", "2026-12-27") == "AG01-261227-001"
    with store._lock, store._db:
        store._db.execute("DELETE FROM nfc_gradings")
    assert _trip(store, "SPB-2", "2027-12-26", FORMAT_LAIN) == "AG01-261227-002"


def test_the_issued_table_is_kept_by_every_danger_zone_mode():
    assert not any("nfc_nomor_terbit" in tabel_dihapus(mode) for mode in MODE_HAPUS)


def test_a_bounded_search_ends_with_its_own_code_and_closes_nothing(tmp_path, monkeypatch):
    store = ConsoleStore(tmp_path / "console.db")
    monkeypatch.setattr(repo, "NOMOR_COBA_MAKS", 2)
    with store._lock, store._db:
        store._db.executemany(
            "INSERT INTO nfc_nomor_terbit (grading_no, issued_at) VALUES (?, 0)",
            [("AG01-261227-001",), ("AG01-261227-002",)],
        )
    gid = store.nfc_mulai("SPB-1", work_date="2026-12-27", started_at=1.0)
    with pytest.raises(InvalidInput) as e:
        store.nfc_selesai(gid, finished_at=2.0, work_date="2026-12-27", awalan="AG01")
    assert e.value.code == NOMOR_GRADING_HABIS
    # Nothing half done: the trip is still open, so it can be closed once the cause is fixed.
    assert store.nfc_spb("SPB-1")[0]["finished_at"] is None


def test_numbers_issued_before_the_table_existed_are_copied_in(tmp_path):
    db = tmp_path / "console.db"
    store = ConsoleStore(db)
    assert _trip(store, "SPB-1", "2026-12-27") == "AG01-261227-001"
    with store._lock, store._db:
        store._db.execute("DROP TABLE nfc_nomor_terbit")
    # The next start (an image upgrade) rebuilds it from the closed trips, twice safely.
    ConsoleStore(db)
    store = ConsoleStore(db)
    assert _trip(store, "SPB-2", "2027-12-26", FORMAT_LAIN) == "AG01-261227-002"
