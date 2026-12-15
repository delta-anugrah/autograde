"""Kartu NFC and FTP settings from the Developer hub (2026-12-03).

Locked: each refused value has its own code; values saved on screen beat `.env` while an old
`.env` keeps working; the FTP password is never returned or logged; every change is a WARNING
with who, old and new; a device code change while a trip is open is refused; FTP follows a
save without a restart; and the routes are support only.
"""
from __future__ import annotations

import asyncio
import logging
import socket
import sqlite3
import threading
from contextlib import closing
from dataclasses import replace
from zoneinfo import ZoneInfo

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from palmgrade.core.config import Settings
from palmgrade.core.config_kartu import PEMBACA_SAH, SetelanKartu
from palmgrade.domain import setelan_kartu as d
from palmgrade.domain.kartu_nfc import SELESAI
from palmgrade.domain.operator_error import (
    ALAT_TIDAK_SAH,
    BUKAN_SUPPORT,
    CODES,
    FORMAT_TANPA_URUT,
    FORMAT_TERLALU_PANJANG,
    FTP_PORT_TIDAK_SAH,
    FTP_SANDI_TIDAK_SAH,
    FTP_USER_TIDAK_SAH,
    INPUT_TIDAK_SAH,
    NFC_TRIP_TERBUKA,
    NOMOR_GRADING_HABIS,
    PEMBACA_TIDAK_SAH,
    InvalidInput,
)
from palmgrade.integrations.kartu.kartu_dummy import KartuDummy
from palmgrade.repositories import console_kartu_repository as repo
from palmgrade.repositories.console_repository import ConsoleStore
from palmgrade.routes import console_deps
from palmgrade.routes.console_kartu import router
from palmgrade.services.console_service import ConsoleService
from palmgrade.services.ekspor_grading import EksporGrading
from palmgrade.services.grading_kartu import GradingKartu
from palmgrade.services.setelan_kartu_konsol import KUNCI_SETELAN_KARTU, SetelanKartuKonsol
from palmgrade.workers.ftp_ekspor import FtpEkspor

SANDI = "rahasia-rsp-1"


def _env(**kw) -> SetelanKartu:
    nilai = {"pembaca_mentah": "off", "awalan_grading": "AG01", "ftp_aktif": False, "ftp_port": 2121,
             "ftp_user": "rsp", "ftp_password": ""}
    return SetelanKartu(**{**nilai, **kw})


# ---------------------------------------------------------------- domain


def test_the_screen_offers_the_readers_the_console_knows():
    assert d.PEMBACA_SAH == PEMBACA_SAH


def test_fields_left_out_and_an_empty_password_change_nothing():
    assert d.bersihkan_setelan_kartu({"reader": None, "ftp_password": ""}) == {}


def test_values_are_cleaned_and_named_like_the_dataclass():
    hasil = d.bersihkan_setelan_kartu({
        "reader": " Dummy ", "device_code": "ag02", "ftp_enabled": True, "ftp_user": "rsp2",
        "ftp_password": SANDI, "ftp_port": "2122",
    })
    assert hasil == {"pembaca_mentah": "dummy", "awalan_grading": "AG02", "ftp_aktif": True,
                     "ftp_user": "rsp2", "ftp_password": SANDI, "ftp_port": 2122}


@pytest.mark.parametrize(("field", "nilai", "kode"), [
    ("reader", "pcsc", PEMBACA_TIDAK_SAH),
    ("device_code", "AG-01", ALAT_TIDAK_SAH),
    ("device_code", "ABCDEFGHI", ALAT_TIDAK_SAH),
    ("device_code", "", ALAT_TIDAK_SAH),
    ("ftp_user", "r s p", FTP_USER_TIDAK_SAH),
    ("ftp_password", "pendek", FTP_SANDI_TIDAK_SAH),
    ("ftp_password", "baris\nbaru-panjang", FTP_SANDI_TIDAK_SAH),
    ("ftp_port", 21, FTP_PORT_TIDAK_SAH),
    ("ftp_port", "abc", FTP_PORT_TIDAK_SAH),
    ("ftp_port", 70000, FTP_PORT_TIDAK_SAH),
])
def test_a_refused_value_carries_its_own_code(field, nilai, kode):
    with pytest.raises(InvalidInput) as e:
        d.bersihkan_setelan_kartu({field: nilai})
    assert e.value.code == kode
    assert kode in CODES


# ---------------------------------------------------------------- service


def test_dot_env_until_support_saves_then_the_screen_wins(tmp_path, caplog):
    store = ConsoleStore(tmp_path / "console.db")
    konsol = SetelanKartuKonsol(store, _env(ftp_password="dari-env-123"), demo_mode=lambda: False)
    awal = konsol.tampil()
    assert awal["source"] == dict.fromkeys(d.FIELD_LAYAR, "env")
    assert awal["ftp_password_set"] is True
    assert "ftp_password" not in awal and "dari-env-123" not in str(awal)

    with caplog.at_level(logging.WARNING):
        berubah = konsol.simpan({"ftp_port": 2200, "ftp_password": SANDI, "ftp_user": "rsp"}, oleh="sup@x")
    # `ftp_user` was already rsp: not stored, so it stays "from .env".
    assert berubah == ["ftp_password", "ftp_port"]
    tampil = konsol.tampil()
    assert tampil["ftp_port"] == 2200
    assert tampil["source"]["ftp_port"] == "konsol"
    assert tampil["source"]["ftp_user"] == "env"
    assert konsol.efektif().ftp_password == SANDI
    teks = caplog.text
    assert "sup@x" in teks and "ftp_port 2121 -> 2200" in teks and "ftp_password diubah" in teks
    assert SANDI not in teks and "dari-env-123" not in teks
    # A new instance (a console restart) reads the same values back.
    assert SetelanKartuKonsol(store, _env(), demo_mode=lambda: False).efektif().ftp_port == 2200


def test_a_key_from_a_newer_build_or_a_broken_row_falls_back_to_dot_env(tmp_path):
    store = ConsoleStore(tmp_path / "console.db")
    store.set_state(KUNCI_SETELAN_KARTU, '{"ftp_port": 2300, "kolom_baru": 1}')
    assert SetelanKartuKonsol(store, _env(), demo_mode=lambda: False).efektif().ftp_port == 2300
    store.set_state(KUNCI_SETELAN_KARTU, "{rusak")
    assert SetelanKartuKonsol(store, _env(), demo_mode=lambda: False).efektif().ftp_port == 2121


def test_the_key_survives_every_danger_zone_mode():
    from palmgrade.domain.bahaya import MODE_HAPUS, kunci_state_dihapus

    assert not any(kunci_state_dihapus(KUNCI_SETELAN_KARTU, mode) for mode in MODE_HAPUS)


def test_the_demo_always_reads_the_dummy_card(tmp_path):
    store = ConsoleStore(tmp_path / "console.db")
    assert SetelanKartuKonsol(store, _env(), demo_mode=lambda: True).efektif().pembaca == "dummy"
    assert SetelanKartuKonsol(store, _env(), demo_mode=lambda: False).efektif().pembaca == "off"


# ---------------------------------------------------------- GradingKartu


class _Line:
    async def assign_truck(self, line, **kw):
        await asyncio.sleep(0)


class _Ftp:
    def __init__(self) -> None:
        self.mulai_n = 0
        self.berhenti_n = 0
        self.hidup = False

    def mulai(self) -> bool:
        self.mulai_n += 1
        self.hidup = True
        return True

    def berhenti(self) -> None:
        self.berhenti_n += 1
        self.hidup = False


@pytest.fixture
def gk(tmp_path, monkeypatch):
    env = _env(pembaca_mentah="dummy", ftp_aktif=True, ftp_password=SANDI)
    settings = replace(Settings(), factory_tz="Asia/Jakarta", kartu=env)
    console = ConsoleService(settings, ConsoleStore(tmp_path / "console.db"), _Line())
    ekspor = EksporGrading(console.store, tmp_path / "ekspor", awalan="AG01", zona=ZoneInfo("Asia/Jakarta"))
    konsol = SetelanKartuKonsol(console.store, env, demo_mode=lambda: False)
    dibuat: list[_Ftp] = []

    def rakit(setelan, folder):
        if not (setelan.ftp_aktif and setelan.ftp_password):
            return None
        dibuat.append(_Ftp())
        return dibuat[-1]

    monkeypatch.setattr("palmgrade.services.grading_kartu.rakit_ftp_ekspor", rakit)
    g = GradingKartu(console, konsol, KartuDummy(tmp_path / "kartu.json"), ekspor)
    g.dibuat = dibuat
    return g


def test_an_ftp_change_restarts_the_server_without_a_console_restart(gk):
    asyncio.run(gk.terapkan_ftp())
    pertama = gk.dibuat[0]
    assert gk.ftp is pertama and pertama.hidup
    asyncio.run(gk.simpan_setelan({"ftp_port": 2400}, oleh="sup@x"))
    assert pertama.berhenti_n == 1
    assert gk.ftp is gk.dibuat[1] and gk.ftp.hidup
    asyncio.run(gk.simpan_setelan({"ftp_enabled": False}, oleh="sup@x"))
    assert gk.ftp is None and gk.dibuat[1].berhenti_n == 1
    # Nothing FTP changed: the server is left alone.
    asyncio.run(gk.simpan_setelan({"ftp_enabled": True}, oleh="sup@x"))
    jumlah = len(gk.dibuat)
    asyncio.run(gk.simpan_setelan({"reader": "dummy"}, oleh="sup@x"))
    assert len(gk.dibuat) == jumlah


def test_the_reader_switched_off_from_the_screen_hides_the_tab_and_stops_ftp(gk):
    asyncio.run(gk.terapkan_ftp())
    asyncio.run(gk.simpan_setelan({"reader": "off"}, oleh="sup@x"))
    assert gk.ringkasan() == {"aktif": False}
    assert gk.ftp is None
    assert gk.kartu is None


def _isi_berkas(berkas) -> list[tuple]:
    with closing(sqlite3.connect(berkas)) as db:
        # Each file holds one device code (its name); the rows carry the grading number only.
        return [r[0] for r in db.execute("SELECT nogradis FROM tbtrm ORDER BY nogradis")]


def test_a_device_code_change_waits_for_open_trips_and_applies_to_new_trips_only(gk):
    asyncio.run(gk.tap("SPB-1"))
    with pytest.raises(InvalidInput) as e:
        asyncio.run(gk.simpan_setelan({"device_code": "AG02"}, oleh="sup@x"))
    assert e.value.code == NFC_TRIP_TERBUKA
    gk._jam = lambda: 9_999_999_999.0  # past the 5 s floor
    hasil = asyncio.run(gk.tap("SPB-1"))
    assert hasil["grading_no"].startswith("AG01-")
    lama = gk.ekspor.berkas(gk.console.today())
    isi_lama = _isi_berkas(lama)
    asyncio.run(gk.simpan_setelan({"device_code": "AG02"}, oleh="sup@x"))
    # RSP may already have pulled the old file: it keeps its name, its rows and their code.
    assert lama.exists() and _isi_berkas(lama) == isi_lama == [hasil["grading_no"]]
    gk._jam = lambda: 9_999_999_000.0
    asyncio.run(gk.tap("SPB-2"))
    gk._jam = lambda: 9_999_999_999.0
    baru = asyncio.run(gk.tap("SPB-2"))["grading_no"]
    asyncio.run(asyncio.to_thread(gk.ekspor.tulis, gk.console.today()))
    berkas_baru = gk.ekspor.berkas(gk.console.today())
    assert berkas_baru.name.startswith("grading_AG02_")
    assert _isi_berkas(berkas_baru) == [baru]
    assert _isi_berkas(lama) == isi_lama


def test_the_orphan_sweep_removes_files_of_an_older_device_code_too(gk):
    hari = gk.console.today().replace("-", "")
    gk.ekspor.folder.mkdir(parents=True, exist_ok=True)
    yatim = gk.ekspor.folder / f"grading_LAMA_{hari}.sqlite"
    yatim.write_bytes(b"")
    assert yatim.name in gk.ekspor.buang_yatim()
    assert not yatim.exists()


def test_an_ftp_server_that_fails_to_start_is_saved_but_reported_not_applied(gk, monkeypatch):
    def rusak(setelan, folder):
        class _F(_Ftp):
            def mulai(self) -> bool:
                raise RuntimeError("thread pyftpdlib mati")
        return _F()

    monkeypatch.setattr("palmgrade.services.grading_kartu.rakit_ftp_ekspor", rusak)
    hasil = asyncio.run(gk.simpan_setelan({"ftp_port": 2400}, oleh="sup@x"))
    assert hasil["ftp_port"] == 2400 and hasil["applied"] is False
    assert gk.ftp is None and gk.ringkasan()["ftp"] == "down"
    # A save that applied says so.
    monkeypatch.setattr("palmgrade.services.grading_kartu.rakit_ftp_ekspor", lambda s, f: _Ftp())
    assert asyncio.run(gk.simpan_setelan({"ftp_port": 2500}, oleh="sup@x"))["applied"] is True


def test_a_field_saved_from_the_screen_can_go_back_to_dot_env(gk, caplog):
    asyncio.run(gk.simpan_setelan({"ftp_port": 2400, "device_code": "AG02"}, oleh="sup@x"))
    assert gk.setelan_tampil()["source"]["ftp_port"] == "konsol"
    with caplog.at_level(logging.WARNING):
        hasil = asyncio.run(gk.pakai_env("ftp_port", oleh="sup@x"))
    assert hasil["ftp_port"] == 2121 and hasil["source"]["ftp_port"] == "env"
    assert hasil["source"]["device_code"] == "konsol"
    assert "sup@x" in caplog.text and "ftp_port" in caplog.text
    # The FTP server follows at once.
    assert gk.dibuat[-1].hidup
    # The device code waits for open trips like a save.
    asyncio.run(gk.tap("SPB-1"))
    with pytest.raises(InvalidInput) as e:
        asyncio.run(gk.pakai_env("device_code", oleh="sup@x"))
    assert e.value.code == NFC_TRIP_TERBUKA
    with pytest.raises(InvalidInput) as e:
        asyncio.run(gk.pakai_env("bukan_field", oleh="sup@x"))
    assert e.value.code == INPUT_TIDAK_SAH


def test_a_new_number_format_applies_from_the_next_tap_2_and_keeps_the_day_counter(gk):
    gk._jam = lambda: 1_000.0
    asyncio.run(gk.tap("SPB-1"))
    # Refused while a trip is open, like the device code.
    with pytest.raises(InvalidInput) as e:
        asyncio.run(gk.simpan_setelan({"grading_no_format": "{ALAT}/{YYYYMMDD}/{NNNN}"}, oleh="sup@x"))
    assert e.value.code == NFC_TRIP_TERBUKA
    gk._jam = lambda: 2_000.0
    pertama = asyncio.run(gk.tap("SPB-1"))["grading_no"]
    assert pertama.endswith("-001")
    asyncio.run(gk.simpan_setelan({"grading_no_format": " {ALAT}/{YYYYMMDD}/{NNNN} "}, oleh="sup@x"))
    assert gk.setelan_tampil()["grading_no_format"] == "{ALAT}/{YYYYMMDD}/{NNNN}"
    assert gk.setelan_tampil()["source"]["grading_no_format"] == "konsol"
    gk._jam = lambda: 3_000.0
    asyncio.run(gk.tap("SPB-2"))
    gk._jam = lambda: 4_000.0
    kedua = asyncio.run(gk.tap("SPB-2"))["grading_no"]
    hari = gk.console.today().replace("-", "")
    # `nfc_urut` was never touched: the day goes on at 2 in the new shape.
    assert kedua == f"AG01/{hari}/0002"
    # The export file keeps the device code, not the format.
    assert gk.ekspor.berkas(gk.console.today()).name.startswith("grading_AG01_")


def test_a_format_is_checked_with_the_longest_device_code(gk):
    with pytest.raises(InvalidInput) as e:
        asyncio.run(gk.simpan_setelan({"grading_no_format": "{ALAT}-{YYMMDD}"}, oleh="sup@x"))
    assert e.value.code == FORMAT_TANPA_URUT
    # 4 + 1 + 8 + 1 + 18 = 32 fits with AG01, but a later 8-letter code (screen or .env) would
    # push it past 32: refused now, not at some tap 2 (review 2026-12-04).
    with pytest.raises(InvalidInput) as e:
        asyncio.run(gk.simpan_setelan({"grading_no_format": "{ALAT}-{YYYYMMDD}-{NNNNNNNNNNNNNNNNNN}"}, oleh="sup@x"))
    assert e.value.code == FORMAT_TERLALU_PANJANG
    asyncio.run(gk.simpan_setelan({"grading_no_format": "{ALAT}-{YYYYMMDD}-{NNNNNNNNNNNNNN}"}, oleh="sup@x"))
    asyncio.run(gk.simpan_setelan({"device_code": "ABCDEFGH"}, oleh="sup@x"))
    assert gk.setelan.awalan_grading == "ABCDEFGH"


def test_an_ftp_port_another_program_holds_is_saved_but_not_applied(gk, monkeypatch):
    """Review 2026-12-04: `mulai` answers False on a taken port; the save said applied."""
    pemegang = socket.socket()
    pemegang.bind(("127.0.0.1", 0))
    pemegang.listen()
    port = pemegang.getsockname()[1]
    monkeypatch.setattr("palmgrade.services.grading_kartu.rakit_ftp_ekspor",
                        lambda s, folder: FtpEkspor(folder, s, host="127.0.0.1"))
    try:
        hasil = asyncio.run(gk.simpan_setelan({"ftp_port": port}, oleh="sup@x"))
    finally:
        pemegang.close()
        asyncio.run(gk.matikan_ftp())
    assert hasil["ftp_port"] == port and hasil["applied"] is False


def test_the_reader_cannot_be_switched_off_while_a_trip_is_on_a_line(gk):
    asyncio.run(gk.tap("SPB-1"))
    with pytest.raises(InvalidInput) as e:
        asyncio.run(gk.simpan_setelan({"reader": "off"}, oleh="sup@x"))
    assert e.value.code == NFC_TRIP_TERBUKA
    assert gk.setelan.aktif


def test_a_form_sending_every_field_saves_even_when_dot_env_breaks_the_screen_rules(gk):
    """Review 2026-12-04: the hub sends the whole form, so an `.env` FTP_USER or FTP_PORT the
    screen would refuse blocked every save. A field equal to the value in force is not checked."""
    gk._konsol._env = replace(gk._konsol._env, ftp_user="r s p", ftp_port=21)
    gk._konsol._simpanan = None
    form = {"reader": "dummy", "device_code": "AG02", "ftp_enabled": True, "ftp_user": "r s p",
            "ftp_port": "21", "ftp_password": "", "grading_no_format": "{ALAT}-{YYMMDD}-{NNN}"}
    hasil = asyncio.run(gk.simpan_setelan(form, oleh="sup@x"))
    assert hasil["device_code"] == "AG02"
    assert hasil["source"]["ftp_user"] == "env" and hasil["source"]["ftp_port"] == "env"
    # A changed value is still checked.
    with pytest.raises(InvalidInput) as e:
        asyncio.run(gk.simpan_setelan({**form, "ftp_port": "22"}, oleh="sup@x"))
    assert e.value.code == FTP_PORT_TIDAK_SAH


def test_an_ftp_port_inside_the_passive_range_is_refused(gk):
    awal, akhir = gk.setelan.ftp_pasif
    for port in (awal, akhir):
        with pytest.raises(InvalidInput) as e:
            asyncio.run(gk.simpan_setelan({"ftp_port": port}, oleh="sup@x"))
        assert e.value.code == FTP_PORT_TIDAK_SAH
    assert gk.setelan.ftp_port == 2121


def test_habis_then_format_change_accepted_then_tap_closes_the_trip_with_a_fresh_number(gk, monkeypatch):
    """Review 2026-12-04: tap 2 released the lines, then `nomor_grading_habis` rolled the close
    back. The trip stays open but holds no line, so the format may change and the card closes it."""
    hari = gk.console.today()
    gk._jam = lambda: 1_000.0
    asyncio.run(gk.tap("SPB-1"))
    monkeypatch.setattr(repo, "NOMOR_COBA_MAKS", 1)
    with gk.store._lock, gk.store._db:
        gk.store._db.execute("INSERT INTO nfc_nomor_terbit (grading_no, issued_at) VALUES (?, 0)",
                             (f"AG01-{hari[2:4]}{hari[5:7]}{hari[8:10]}-001",))
    gk._jam = lambda: 2_000.0
    isi = []

    async def isi_line_otomatis():
        isi.append(1)

    monkeypatch.setattr(gk.console, "isi_line_otomatis", isi_line_otomatis)
    with pytest.raises(InvalidInput) as e:
        asyncio.run(gk.tap("SPB-1"))
    assert e.value.code == NOMOR_GRADING_HABIS
    assert not any(r["truck_id"] for r in gk.store.assignments().values())
    # The lines are free even though nothing closed: a queued truck goes on, as after a Lepas.
    assert isi == [1]
    asyncio.run(gk.simpan_setelan({"grading_no_format": "{ALAT}/{YYYYMMDD}/{NNNN}"}, oleh="sup@x"))
    gk._jam = lambda: 3_000.0
    hasil = asyncio.run(gk.tap("SPB-1"))
    assert hasil["langkah"] == SELESAI
    assert hasil["grading_no"] == f"AG01/{hari.replace('-', '')}/0001"


def test_a_trip_whose_truck_is_still_on_a_line_keeps_refusing_a_number_change(gk):
    asyncio.run(gk.tap("SPB-1"))
    asyncio.run(gk.console.release_truck("line-1", kirim=False))
    # Released on one line only: the others still hold it, so the number may not change yet.
    with pytest.raises(InvalidInput) as e:
        asyncio.run(gk.simpan_setelan({"device_code": "AG02"}, oleh="sup@x"))
    assert e.value.code == NFC_TRIP_TERBUKA


def test_trips_closed_before_the_device_column_keep_the_code_in_force_at_start(tmp_path):
    """Review 2026-12-04: a NULL `device` read the code in force at write time, so a code change
    renamed their file. The start fills it with the code in force then, once."""
    store = ConsoleStore(tmp_path / "console.db")
    gid = store.nfc_mulai("SPB-1", work_date="2026-12-01", started_at=1.0)
    store.nfc_selesai(gid, finished_at=2.0, work_date="2026-12-01", awalan="AG01")
    with store._lock, store._db:
        store._db.execute("UPDATE nfc_gradings SET device = NULL")
    ekspor = EksporGrading(store, tmp_path / "ekspor", awalan="AG01", zona=ZoneInfo("Asia/Jakarta"))
    # A second start with another code changes nothing already filled.
    EksporGrading(store, tmp_path / "ekspor", awalan="AG09", zona=ZoneInfo("Asia/Jakarta"))
    ekspor.ganti_awalan("AG02")
    ekspor.tulis("2026-12-01")
    assert ekspor.berkas("2026-12-01", "AG01").exists()
    assert not ekspor.berkas("2026-12-01").exists()


def test_a_device_code_change_renames_the_export_off_the_event_loop(gk, monkeypatch):
    utas = []
    monkeypatch.setattr(gk.ekspor, "ganti_awalan", lambda a: utas.append(threading.current_thread()))
    asyncio.run(gk.simpan_setelan({"device_code": "AG02"}, oleh="sup@x"))
    assert utas and utas[0] is not threading.main_thread()


def test_the_preview_uses_the_typed_device_code_and_the_save_rules(gk):
    hari = gk.console.today()
    assert gk.contoh_nomor("{ALAT}-{YYMMDD}-{NNN}", "ag02") == {
        "contoh": f"AG02-{hari[2:4]}{hari[5:7]}{hari[8:10]}-001", "periode": "hari",
    }
    assert gk.contoh_nomor("{ALAT}-{YYMMDD}-{NNN}", None)["contoh"].startswith("AG01-")
    # The Gradis shape: the year's first number, and the screen says the counter runs all year.
    assert gk.contoh_nomor("22{YY}02{NNNNNN}", None) == {"contoh": f"22{hari[2:4]}02000001", "periode": "tahun"}
    with pytest.raises(InvalidInput):
        gk.contoh_nomor("{ALAT}", None)


# ---------------------------------------------------------------- routes


class _KartuPalsu:
    def __init__(self) -> None:
        self.disimpan: list[dict] = []

    def setelan_tampil(self):
        return {"reader": "dummy", "ftp_password_set": True}

    async def simpan_setelan(self, payload, *, oleh):
        self.disimpan.append(payload)
        if payload.get("device_code") == "X-X":
            raise InvalidInput(ALAT_TIDAK_SAH, "x")
        if payload.get("device_code") == "OPEN":
            raise InvalidInput(NFC_TRIP_TERBUKA, "x")
        return self.setelan_tampil()


def _klien(kartu, role: str) -> TestClient:
    app = FastAPI()
    app.include_router(router)
    console_deps.pasang_penangan_validasi(app)
    app.dependency_overrides[console_deps.get_grading_kartu] = lambda: kartu
    app.dependency_overrides[console_deps.require_operator] = lambda: {"email": "a@x", "role": role}
    return TestClient(app)


def test_the_routes_are_support_only():
    kartu = _KartuPalsu()
    klien = _klien(kartu, "operator")
    for r in (klien.get("/api/console/dev/nfc-settings"),
              klien.post("/api/console/dev/nfc-settings", json={"ftp_port": 2200}),
              klien.post("/api/console/dev/nfc-settings/use-env", json={"field": "ftp_port"})):
        assert (r.status_code, r.json()["detail"]["code"]) == (403, BUKAN_SUPPORT)
    assert kartu.disimpan == []


def test_use_env_route_maps_refusals_like_a_save():
    class _K(_KartuPalsu):
        async def pakai_env(self, field, *, oleh):
            if field == "device_code":
                raise InvalidInput(NFC_TRIP_TERBUKA, "x")
            if field == "x":
                raise InvalidInput(INPUT_TIDAK_SAH, "x")
            return {"field": field, "oleh": oleh}

    klien = _klien(_K(), "support")
    url = "/api/console/dev/nfc-settings/use-env"
    assert klien.post(url, json={"field": "ftp_port"}).json() == {"field": "ftp_port", "oleh": "a@x"}
    assert klien.post(url, json={"field": "device_code"}).status_code == 409
    assert klien.post(url, json={"field": "x"}).status_code == 400


@pytest.mark.parametrize(("kode", "status"), [("OK", 200), ("X-X", 400), ("OPEN", 409)])
def test_a_refusal_maps_to_its_status(kode, status):
    r = _klien(_KartuPalsu(), "support").post("/api/console/dev/nfc-settings", json={"device_code": kode})
    assert r.status_code == status


def test_the_preview_route_is_support_only_and_worded_by_code():
    class _K(_KartuPalsu):
        def contoh_nomor(self, format_, alat):
            if format_ == "rusak":
                raise InvalidInput(FORMAT_TANPA_URUT, "x")
            return {"contoh": f"{alat}:{format_}", "periode": "hari"}

    url = "/api/console/dev/nfc-settings/preview"
    assert _klien(_K(), "operator").get(url, params={"format": "f"}).status_code == 403
    klien = _klien(_K(), "support")
    assert klien.get(url, params={"format": "{NNN}", "device": "AG02"}).json() == {"contoh": "AG02:{NNN}", "periode": "hari"}
    r = klien.get(url, params={"format": "rusak"})
    assert (r.status_code, r.json()["detail"]["code"]) == (400, FORMAT_TANPA_URUT)


def test_no_get_ever_carries_the_password():
    r = _klien(_KartuPalsu(), "support").get("/api/console/dev/nfc-settings")
    assert r.status_code == 200
    assert "ftp_password" not in r.json()
