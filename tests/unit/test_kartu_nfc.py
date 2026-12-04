"""Grading by NFC card: the pure rules (`domain/kartu_nfc.py`)."""
from __future__ import annotations

import pytest

from palmgrade.domain import kartu_nfc as k
from palmgrade.domain.operator_error import SPB_TIDAK_SAH, InvalidInput


@pytest.mark.parametrize(
    ("teks", "spb"),
    [("spb/afd1/2026/0001", "SPB/AFD1/2026/0001"), (" 12 34 ", "1234"), ("A-1.2", "A-1.2")],
)
def test_baca_spb_merapikan(teks, spb):
    assert k.baca_spb(teks) == spb


@pytest.mark.parametrize("teks", [None, "", "   ", "/001", "SPB#1", "x" * 41, "http://a.b"])
def test_baca_spb_menolak(teks):
    with pytest.raises(InvalidInput) as e:
        k.baca_spb(teks)
    assert e.value.code == SPB_TIDAK_SAH


def test_truk_spb_dan_kenali():
    assert k.truk_spb("001") == "SPB-001"
    assert k.adalah_truk_spb("SPB-001")
    assert not k.adalah_truk_spb("8c1e0a1e-uuid")
    assert not k.adalah_truk_spb(None)


SEKARANG = 1_000_000.0
TERBUKA = {"id": "b", "finished_at": None, "grading_no": None, "card_written_at": None}
DITULIS = {"id": "a", "finished_at": SEKARANG - 60, "grading_no": "AG01-261202-001", "card_written_at": SEKARANG - 59}
TAK_DITULIS = {**DITULIS, "card_written_at": None}


def test_putuskan_tap_urutan_kartu():
    assert k.putuskan_tap([], None, SEKARANG) == (k.MULAI, None)
    assert k.putuskan_tap([TERBUKA, DITULIS], None, SEKARANG) == (k.SELESAI, TERBUKA)
    assert k.putuskan_tap([TAK_DITULIS], None, SEKARANG) == (k.TULIS_ULANG, TAK_DITULIS)
    assert k.putuskan_tap([DITULIS], "AG01-261202-001", SEKARANG) == (k.SUDAH_SELESAI, DITULIS)


def test_spb_yang_kembali_dengan_kartu_kosong_adalah_trip_baru():
    """K13: the first weighbridge empties the grading field on every new trip."""
    assert k.putuskan_tap([DITULIS], None, SEKARANG) == (k.MULAI, None)


def test_kartu_berisi_nomor_bukan_milik_kita_adalah_trip_baru():
    """A number we never drew (a Gradis handheld's, an older machine's): a new trip."""
    assert k.putuskan_tap([DITULIS], "HH07-0099", SEKARANG) == (k.MULAI, None)


def test_kartu_memegang_nomor_yang_dikira_belum_tertulis():
    """The card took the number although the write reported a failure: done, not graded again."""
    assert k.putuskan_tap([TAK_DITULIS], "AG01-261202-001", SEKARANG) == (k.SUDAH_SELESAI, TAK_DITULIS)


def test_tulis_ulang_hanya_dalam_jendela():
    lama = {**TAK_DITULIS, "finished_at": SEKARANG - k.JENDELA_TULIS_ULANG_DETIK}
    assert k.putuskan_tap([lama], None, SEKARANG) == (k.MULAI, None)
    baru = {**TAK_DITULIS, "finished_at": SEKARANG - k.JENDELA_TULIS_ULANG_DETIK + 1}
    assert k.putuskan_tap([baru], None, SEKARANG)[0] == k.TULIS_ULANG


def test_terlalu_cepat_menjaga_kartu_yang_tertinggal_di_pembaca():
    assert k.terlalu_cepat(100.0, 100.0 + k.JEDA_MINIMUM_DETIK - 0.1)
    assert not k.terlalu_cepat(100.0, 100.0 + k.JEDA_MINIMUM_DETIK)


def test_nomor_grading():
    assert k.nomor_grading("AG01", "2026-12-02", 7) == "AG01-261202-007"
    assert k.nomor_grading("AG01", "2026-12-02", 1234) == "AG01-261202-1234"


def test_spb_dari_truk():
    assert k.spb_dari_truk("SPB-AFD1/0001") == "AFD1/0001"
    assert k.spb_dari_truk("BE1234XY") is None
    assert k.spb_dari_truk(None) is None


def test_truk_spb_di_line_membuat_line_sibuk():
    """Automatic assignment never puts a queued truck beside an NFC card's truck (rule 36)."""
    from palmgrade.domain.penugasan_line import line_sibuk

    pegangan = {"line-1": {"truck_id": "SPB-001"}, "line-2": {"truck_id": None}}
    assert line_sibuk(("line-1", "line-2"), pegangan, set())
    assert not line_sibuk(("line-2",), pegangan, set())


def test_jam_mundur_tidak_dianggap_terlalu_cepat():
    """NTP or a hand fix steps the clock back after tap 1: tap 2 must still close the trip."""
    assert not k.terlalu_cepat(100.0, 100.0 - 3600)


def test_tulis_ulang_hanya_untuk_trip_terbaru():
    """An older trip never written stays as it is once a newer trip of the SPB closed fine."""
    lama = {**TAK_DITULIS, "id": "lama", "finished_at": SEKARANG - 120}
    baru = {**DITULIS, "id": "baru", "grading_no": "AG01-261202-002"}
    assert k.putuskan_tap([baru, lama], None, SEKARANG) == (k.MULAI, None)
