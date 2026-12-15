"""Grading by NFC card, end to end on a real console store with fake lines.

Tap 1 puts `SPB-<number>` on the lines, bunches land on its assignments, tap 2 releases the
lines, draws the grading number, writes it to the (dummy) card and rewrites the day's file
for RSP. What is locked: the card that stays on the reader, a line still holding another
truck, a dead line, a card that refuses the write, and counts that stay live.
"""
from __future__ import annotations

import asyncio
import sqlite3
import uuid
from dataclasses import replace
from zoneinfo import ZoneInfo

import pytest

from palmgrade.core.config import Settings
from palmgrade.core.config_kartu import SetelanKartu
from palmgrade.domain import kartu_nfc as k
from palmgrade.domain.operator_error import (
    LINE_MASIH_DIPEGANG,
    LINE_TIDAK_MENJAWAB,
    NFC_MATI,
    TAP_TERLALU_CEPAT,
    InvalidInput,
)
from palmgrade.integrations.kartu.kartu_dummy import KartuDummy, KartuGagalDitulis
from palmgrade.integrations.notifications.line_client import LineUnavailable
from palmgrade.repositories.console_repository import ConsoleStore
from palmgrade.services.console_service import ConsoleService
from palmgrade.services.ekspor_grading import EksporGrading
from palmgrade.services.grading_kartu import GradingKartu

ZONA = ZoneInfo("Asia/Jakarta")


class FakeLine:
    def __init__(self) -> None:
        self.mati: set[str] = set()

    async def assign_truck(self, line, *, assignment_id, truck_id, assigned_at, ffb_source=None, plate=None):
        await asyncio.sleep(0)
        if line.line_code in self.mati:
            raise LineUnavailable(LINE_TIDAK_MENJAWAB, f"{line.line_code} tidak menjawab")


class Jam:
    def __init__(self) -> None:
        self.t = 1_800_000_000.0

    def __call__(self) -> float:
        return self.t


def _setelan(pembaca: str = "dummy") -> SetelanKartu:
    return SetelanKartu(
        pembaca_mentah=pembaca, awalan_grading="AG01", ftp_aktif=False, ftp_port=2121, ftp_user="rsp", ftp_password=""
    )


@pytest.fixture
def rakit(tmp_path):
    def _rakit(pembaca: str = "dummy", kartu=None):
        setelan = _setelan(pembaca)
        settings = replace(Settings(), factory_tz="Asia/Jakarta", kartu=setelan)
        line = FakeLine()
        console = ConsoleService(settings, ConsoleStore(tmp_path / "console.db"), line)
        ekspor = EksporGrading(console.store, tmp_path / "ekspor", awalan="AG01", zona=ZONA)
        jam = Jam()
        kartu = kartu if kartu is not None else KartuDummy(tmp_path / "kartu.json")
        return GradingKartu(console, setelan, kartu, ekspor, jam=jam), line, jam

    return _rakit


def _janjang(gk: GradingKartu, line_code: str, kelas: str, n: int = 1) -> None:
    """Bunches the line would stamp with the assignment it holds now."""
    pegangan = gk.store.assignments()[line_code]
    for _ in range(n):
        gk.store.add_inspection({
            "event_id": str(uuid.uuid4()), "machine_id": line_code, "line_code": line_code,
            "work_date": gk.console.today(), "timestamp": "2026-12-02T10:00:00+07:00",
            "ripeness_status": "ACC" if kelas == "Ripe" else "REJ", "ripeness_confidence": 0.9,
            "capture_type": "auto", "image_path": None, "truck_id": pegangan["truck_id"],
            "assignment_id": pegangan["assignment_id"], "prediction": kelas, "grade_class": kelas,
            "tp_status": None, "tp_confidence": None,
        })


def _tap(gk: GradingKartu, spb: str) -> dict:
    return asyncio.run(gk.tap(spb))


def test_alur_lengkap_dua_tap(rakit):
    gk, _, jam = rakit()
    mulai = _tap(gk, "spb-001")
    assert mulai["langkah"] == k.MULAI
    assert mulai["lines"] == ["line-1", "line-2", "line-3"]
    assert {r["truck_id"] for r in gk.store.assignments().values()} == {"SPB-SPB-001"}

    _janjang(gk, "line-1", "Ripe", 3)
    _janjang(gk, "line-2", "Unripe", 2)
    _janjang(gk, "line-3", "JK")
    jam.t += 60
    selesai = _tap(gk, "SPB-001")
    hari = gk.console.today()
    nomor = k.nomor_grading("AG01", hari, 1)
    assert selesai == {"langkah": k.SELESAI, "spb_no": "SPB-001", "grading_no": nomor, "kartu_ditulis": True}
    assert not any(r["truck_id"] for r in gk.store.assignments().values())
    assert gk.kartu.isi()[0] == {"spb_no": "SPB-001", "grading_no": nomor}

    baris = gk.ringkasan()["rows"][0]
    assert (baris["total"], baris["ripe"], baris["unripe"], baris["jk"]) == (6, 3, 2, 1)
    assert baris["lines"] == "line-1, line-2, line-3"

    with sqlite3.connect(gk.ekspor.berkas(hari)) as db:
        isi = db.execute(
            "SELECT m.nogradis, m.spbno, m.totaljjg, c.Matang, c.Mentah, c.JjgKsng"
            " FROM tbtrm m JOIN tbtrc c USING (nogradis)"
        ).fetchall()
    assert isi == [(nomor, "SPB-001", 6, 3, 2, 1)]

    assert _tap(gk, "SPB-001")["langkah"] == k.SUDAH_SELESAI


def test_kartu_yang_tertinggal_di_pembaca_tidak_menutup_grading(rakit):
    gk, _, jam = rakit()
    _tap(gk, "001")
    jam.t += k.JEDA_MINIMUM_DETIK - 1
    with pytest.raises(InvalidInput) as e:
        _tap(gk, "001")
    assert e.value.code == TAP_TERLALU_CEPAT
    assert gk.store.nfc_spb("001")[0]["finished_at"] is None


def test_line_yang_masih_memegang_truk_lain_menolak_tap_1(rakit):
    gk, _, _ = rakit()
    _tap(gk, "001")
    with pytest.raises(InvalidInput) as e:
        _tap(gk, "002")
    assert e.value.code == LINE_MASIH_DIPEGANG
    assert e.value.params["line"] == "line-1, line-2, line-3"
    assert gk.store.nfc_spb("002") == []


def test_semua_line_mati_tidak_meninggalkan_grading_terbuka(rakit):
    gk, line, _ = rakit()
    line.mati = {"line-1", "line-2", "line-3"}
    with pytest.raises(InvalidInput) as e:
        _tap(gk, "001")
    assert e.value.code == LINE_TIDAK_MENJAWAB
    assert gk.store.nfc_spb("001") == []
    line.mati = set()
    assert _tap(gk, "001")["langkah"] == k.MULAI


def test_satu_line_mati_tetap_mulai_di_line_lain(rakit):
    gk, line, _ = rakit()
    line.mati = {"line-2"}
    hasil = _tap(gk, "001")
    assert hasil["lines"] == ["line-1", "line-3"]
    assert hasil["lines_gagal"] == ["line-2"]


def test_kartu_gagal_ditulis_lalu_tap_ulang_hanya_menulis(rakit, tmp_path):
    class KartuRewel(KartuDummy):
        gagal = True

        def tulis_grading(self, spb_no, grading_no):
            if self.gagal:
                raise KartuGagalDitulis("kartu ditarik")
            super().tulis_grading(spb_no, grading_no)

    kartu = KartuRewel(tmp_path / "kartu.json")
    gk, _, jam = rakit(kartu=kartu)
    _tap(gk, "001")
    jam.t += 60
    pertama = _tap(gk, "001")
    assert pertama["kartu_ditulis"] is False
    kartu.gagal = False
    kedua = _tap(gk, "001")
    assert kedua == {**pertama, "langkah": k.TULIS_ULANG, "kartu_ditulis": True}
    assert _tap(gk, "001")["langkah"] == k.SUDAH_SELESAI


def test_nomor_urut_per_hari_dan_janjang_susulan_ikut_terhitung(rakit):
    gk, _, jam = rakit()
    _tap(gk, "001")
    _janjang(gk, "line-1", "Ripe")
    pegangan = gk.store.assignments()["line-1"]
    jam.t += 60
    _tap(gk, "001")
    # A bunch still in the line's outbox at tap 2 lands afterwards with the old assignment.
    gk.store.add_inspection({
        "event_id": str(uuid.uuid4()), "machine_id": "line-1", "line_code": "line-1",
        "work_date": gk.console.today(), "timestamp": "2026-12-02T10:01:00+07:00",
        "ripeness_status": "ACC", "ripeness_confidence": 0.9, "capture_type": "auto", "image_path": None,
        "truck_id": pegangan["truck_id"], "assignment_id": pegangan["assignment_id"],
        "prediction": "Ripe", "grade_class": "Ripe", "tp_status": None, "tp_confidence": None,
    })
    _tap(gk, "002")
    jam.t += 60
    kedua = _tap(gk, "002")
    assert kedua["grading_no"].endswith("-002")
    rows = {r["spb_no"]: r for r in gk.ringkasan()["rows"]}
    assert rows["001"]["total"] == 2


def test_mati_menolak_tap_dan_tab_tersembunyi(rakit):
    gk, _, _ = rakit(pembaca="off")
    assert gk.ringkasan() == {"aktif": False}
    with pytest.raises(InvalidInput) as e:
        _tap(gk, "001")
    assert e.value.code == NFC_MATI


def test_nilai_pembaca_asing_dibaca_mati():
    assert _setelan("pcsc").pembaca == "off"
    assert not _setelan("PCSC").aktif


class FtpPalsu:
    def __init__(self, hidup: bool) -> None:
        self.hidup = hidup


@pytest.mark.parametrize(
    ("aktif", "sandi", "ftp", "status"),
    [
        (False, "", None, "off"),
        (True, "", None, "no_password"),
        (True, "rahasia", None, "down"),  # the lifespan never attached it
        (True, "rahasia", FtpPalsu(hidup=False), "down"),  # port taken, or the thread died
        (True, "rahasia", FtpPalsu(hidup=True), "up"),
    ],
)
def test_status_ftp_di_tab_kartu(rakit, aktif, sandi, ftp, status):
    """A stopped FTP shows on the tab, not only in the log (coding standard L7)."""
    gk, _, _ = rakit()
    gk._tetap = replace(gk.setelan, ftp_aktif=aktif, ftp_password=sandi)
    gk.ftp = ftp
    assert gk.ringkasan()["ftp"] == status


# ---- review 2026-12-02: the findings, each locked by a test --------------------------------


def _satu_selesai(gk: GradingKartu, jam: Jam, spb: str = "001") -> dict:
    _tap(gk, spb)
    _janjang(gk, "line-1", "Ripe")
    jam.t += 60
    return _tap(gk, spb)


def test_dua_penulis_bersamaan_tidak_pernah_menerbitkan_berkas_kosong(rakit):
    """Tap 2 and the worker write on different threads: one writer at a time."""
    import threading

    gk, _, jam = rakit()
    _satu_selesai(gk, jam)
    hari = gk.console.today()
    galat: list[BaseException] = []

    def tulis_berulang():
        for _ in range(15):
            gk.ekspor._terakhir.clear()  # force a real write every time
            try:
                gk.ekspor.tulis(hari)
                with sqlite3.connect(gk.ekspor.berkas(hari)) as db:
                    assert db.execute("SELECT COUNT(*) FROM tbtrm").fetchone()[0] == 1
            except BaseException as exc:  # noqa: BLE001 - collected and asserted below
                galat.append(exc)

    benang = [threading.Thread(target=tulis_berulang) for _ in range(4)]
    for b in benang:
        b.start()
    for b in benang:
        b.join()
    assert galat == []


def test_berkas_tidak_ditulis_ulang_kalau_isinya_sama(rakit):
    gk, _, jam = rakit()
    _satu_selesai(gk, jam)
    berkas = gk.ekspor.berkas(gk.console.today())
    sebelum = berkas.stat().st_mtime_ns
    gk.ekspor.tulis(gk.console.today())
    assert berkas.stat().st_mtime_ns == sebelum


def test_danger_zone_membuang_berkas_lama_dan_nomor_tidak_terulang(rakit):
    from palmgrade.domain.bahaya import MODE_TRANSAKSI

    gk, _, jam = rakit()
    pertama = _satu_selesai(gk, jam, "001")
    hari = gk.console.today()
    gk.store.hapus_data(MODE_TRANSAKSI)
    assert gk.ekspor.tulis(hari) is None
    assert not gk.ekspor.berkas(hari).exists()
    kedua = _satu_selesai(gk, jam, "002")
    assert pertama["grading_no"].endswith("-001")
    assert kedua["grading_no"].endswith("-002")


def test_tap_1_tidak_menggeser_truk_yang_dipasang_di_tengah_jalan(rakit):
    """While tap 1 waits for line-1, a truck goes onto line-2 from the card dropdown."""
    gk, line, _ = rakit()
    asli = line.assign_truck

    async def sambil_tugaskan(ln, **kw):
        if ln.line_code == "line-1":
            gk.store.set_assignment("line-2", "dari-dropdown", "TRUK-T")
        await asli(ln, **kw)

    line.assign_truck = sambil_tugaskan
    hasil = _tap(gk, "001")
    assert hasil["lines"] == ["line-1", "line-3"]
    assert gk.store.assignments()["line-2"]["truck_id"] == "TRUK-T"


def test_tap_1_menautkan_assignment_yang_diterima_line(rakit):
    gk, _, _ = rakit()
    _tap(gk, "001")
    pegangan = {kode: r["assignment_id"] for kode, r in gk.store.assignments().items()}
    with gk.store._lock:
        tertaut = dict(gk.store._db.execute("SELECT line, assignment_id FROM nfc_assignments").fetchall())
    assert tertaut == pegangan


def test_spb_terbuka_dari_hari_lalu_tetap_tampil(rakit):
    gk, _, _ = rakit()
    gk.store.nfc_mulai("LAMA-1", work_date="2026-01-01", started_at=1.0)
    assert "LAMA-1" in {r["spb_no"] for r in gk.ringkasan()["rows"]}


def test_line_menampilkan_nomor_spb_sebagai_plat(rakit):
    gk, _, _ = rakit()
    _tap(gk, "001")
    assert gk.store.assignments()["line-1"]["plate_number"] == "001"
    assert gk.store.assignments_for_truck("SPB-001")[0]["plate_number"] == "001"
    assert gk.console._plate("SPB-001") == "001"


def test_konsol_mati_sebelum_tautan_janjang_tetap_terhitung(rakit):
    """The console died after a line accepted at tap 1 but before `nfc_tautkan`."""
    gk, _, jam = rakit()
    _tap(gk, "001")
    with gk.store._lock, gk.store._db:
        gk.store._db.execute("DELETE FROM nfc_assignments WHERE line = 'line-2'")
    _janjang(gk, "line-2", "Unripe", 2)
    jam.t += 60
    _tap(gk, "001")
    assert gk.ringkasan()["rows"][0]["total"] == 2


# ---- K13 + K14 (decided 2026-12-02): one row per trip, the day of tap 2 ---------------------


def test_spb_yang_kembali_untuk_trip_baru_digrading_lagi(rakit):
    """K13: the first weighbridge empties the card's grading number; the SPB is graded again."""
    gk, _, jam = rakit()
    pertama = _satu_selesai(gk, jam, "001")
    jam.t += 600
    assert _tap(gk, "001")["langkah"] == k.SUDAH_SELESAI  # same trip, card still holds its number
    gk.kartu.kosongkan("001")
    assert _tap(gk, "001")["langkah"] == k.MULAI
    _janjang(gk, "line-1", "Unripe", 2)
    jam.t += 60
    kedua = _tap(gk, "001")
    assert kedua["langkah"] == k.SELESAI
    assert kedua["grading_no"] != pertama["grading_no"]
    trip = gk.store.nfc_spb("001")
    assert [t["grading_no"] for t in trip] == [kedua["grading_no"], pertama["grading_no"]]
    hitung = {r["grading_no"]: r["total"] for r in gk.ringkasan()["rows"]}
    assert hitung == {pertama["grading_no"]: 1, kedua["grading_no"]: 2}


def test_dua_trip_terbuka_untuk_satu_spb_ditolak_database(rakit):
    gk, _, _ = rakit()
    gk.store.nfc_mulai("001", work_date="2026-12-02", started_at=1.0)
    with pytest.raises(sqlite3.IntegrityError):
        gk.store.nfc_mulai("001", work_date="2026-12-02", started_at=2.0)


def test_grading_lewat_tutup_hari_masuk_hari_tap_2(rakit):
    """K14: started Monday 23:50, finished Tuesday 00:10: Tuesday's number and Tuesday's file."""
    gk, _, jam = rakit()
    gk.console.today = lambda: "2026-12-07"
    _tap(gk, "001")
    _janjang(gk, "line-1", "Ripe")
    gk.console.today = lambda: "2026-12-08"
    jam.t += 1200
    selesai = _tap(gk, "001")
    assert selesai["grading_no"] == k.nomor_grading("AG01", "2026-12-08", 1)
    assert gk.store.nfc_spb("001")[0]["work_date"] == "2026-12-08"
    assert gk.ekspor.berkas("2026-12-08").exists()
    assert not gk.ekspor.berkas("2026-12-07").exists()
    assert gk.ekspor.tulis("2026-12-07") is None


# ---- final review 2026-12-03 -----------------------------------------------------------------


def test_jam_mundur_sesudah_tap_1_tidak_menahan_line(rakit):
    gk, _, jam = rakit()
    _tap(gk, "001")
    jam.t -= 3600
    assert _tap(gk, "001")["langkah"] == k.SELESAI
    assert not any(r["truck_id"] for r in gk.store.assignments().values())


def test_rekap_dan_daftar_janjang_menampilkan_spb_sebagai_plat(rakit):
    gk, _, _ = rakit()
    _tap(gk, "001")
    _janjang(gk, "line-1", "Ripe")
    hari = gk.console.today()
    assert gk.store.truck_recap(hari)[0]["plate_number"] == "001"
    assert gk.store.inspections(hari)[0]["plate_number"] == "001"


def test_tap_2_mengisi_line_dari_antrean_bongkar(rakit):
    gk, _, jam = rakit()
    dipanggil = []

    async def isi():
        dipanggil.append(True)
        return []

    gk.console.isi_line_otomatis = isi
    _tap(gk, "001")
    jam.t += 60
    _tap(gk, "001")
    assert dipanggil == [True]


def test_pembaruan_mulai_di_tengah_tap_1(rakit):
    """An install starts between two lines: the lines that took the truck keep it."""
    from palmgrade.domain.pembaruan import PembaruanBerjalan

    gk, _, _ = rakit()
    asli = gk.console._pasang_satu

    async def pasang(kode, antre):
        if kode == "line-2":
            raise PembaruanBerjalan()
        return await asli(kode, antre)

    gk.console._pasang_satu = pasang
    hasil = _tap(gk, "001")
    assert hasil["lines"] == ["line-1", "line-3"]
    assert hasil["lines_gagal"] == ["line-2"]


def test_danger_zone_di_tengah_tap_2_jadi_409_bukan_500(rakit):
    from palmgrade.domain.bahaya import HapusBerjalan

    gk, _, jam = rakit()
    _tap(gk, "001")
    jam.t += 60

    def hilang(*a, **kw):
        raise LookupError("dihapus")

    gk.store.nfc_selesai = hilang
    with pytest.raises(HapusBerjalan):
        _tap(gk, "001")


def test_berkas_gagal_ditulis_tampil_di_tab(rakit):
    gk, _, jam = rakit()

    def rusak(work_date):
        raise OSError("disk penuh")

    asli = gk.ekspor._tulis
    gk.ekspor._tulis = rusak
    _satu_selesai(gk, jam)
    assert gk.ringkasan()["berkas_gagal"] is True
    gk.ekspor._tulis = asli
    gk.ekspor.tulis(gk.console.today())
    assert gk.ringkasan()["berkas_gagal"] is False


def test_berkas_hari_yang_dihapus_dibuang_dari_folder_ftp(rakit):
    gk, _, jam = rakit()
    _satu_selesai(gk, jam)
    hari = gk.console.today()
    yatim = gk.ekspor.berkas("2026-01-05")
    yatim.write_bytes(b"data lama yang sudah dihapus")
    assert gk.ekspor.buang_yatim() == [yatim.name]
    assert not yatim.exists()
    assert gk.ekspor.berkas(hari).exists()


def test_a_real_ticket_card_lands_in_vbwticket_with_its_plate_and_supplier(rakit):
    """The client's card text (`domain/kartu_gradis.py`): `sup` = outside supplier, so `dno` is a
    weighbridge ticket and goes to `vbwticket`; the plate and supplier code ride along (N18, N19)."""
    gk, _, jam = rakit()
    kartu = ('{"dno^222641000456~vid^kt1234ab~drv^Sopir~sup^K03~prc^FFBR~prt^PR01~dnt":3,'
             '"ldd^08\\/12\\/2026~sno^123456~gno^~ffb":0,"lf":0,"hsh^83fe84e9"}')
    assert _tap(gk, kartu)["spb_no"] == "222641000456"
    _janjang(gk, "line-1", "Ripe", 2)
    jam.t += 60
    nomor = _tap(gk, kartu)["grading_no"]
    with sqlite3.connect(gk.ekspor.berkas(gk.console.today())) as db:
        baris = db.execute("SELECT nogradis, vbwticket, spbno, vno, kodesupplier, totaljjg FROM tbtrm").fetchall()
    assert baris == [(nomor, "222641000456", "X" * 13, "KT1234AB", "K03", 2)]


def test_a_receipt_spb_with_its_check_digit_is_the_same_trip(rakit):
    """Tap 1 from the card (12 digits), tap 2 typed from the receipt (13): one trip, not two."""
    gk, _, jam = rakit()
    _tap(gk, '{"dno^042601002767~vid^DP1111AA~est^ABC~gno^"}')
    jam.t += 60
    assert _tap(gk, "0426010027675")["langkah"] == k.SELESAI
