"""One photo per grading for RSP (sawit N21): `gradingphoto/<number>.jpg` beside the day file,
named in `tbtrm.photo`, behind the hub's photo switch."""
from __future__ import annotations

import asyncio
import sqlite3
import uuid
from dataclasses import replace
from pathlib import Path

import pytest
from PIL import Image
from test_grading_kartu import ZONA, FakeLine, Jam

from palmgrade.core.config import Settings
from palmgrade.core.config_kartu import SetelanKartu
from palmgrade.domain.bahaya import MODE_TRANSAKSI
from palmgrade.domain.setelan_kartu import bersihkan_setelan_kartu
from palmgrade.integrations.kartu.kartu_dummy import KartuDummy
from palmgrade.repositories.console_repository import ConsoleStore
from palmgrade.services.console_service import ConsoleService
from palmgrade.services.ekspor_grading import FOLDER_FOTO, EksporGrading
from palmgrade.services.grading_kartu import GradingKartu


@pytest.fixture
def rakit(tmp_path: Path):
    setelan = SetelanKartu(
        pembaca_mentah="dummy", awalan_grading="AG01", ftp_aktif=False, ftp_port=2121, ftp_user="rsp", ftp_password=""
    )
    settings = replace(Settings(), factory_tz="Asia/Jakarta", kartu=setelan)
    console = ConsoleService(settings, ConsoleStore(tmp_path / "console.db"), FakeLine())
    saklar = {"foto": True}
    ekspor = EksporGrading(
        console.store, tmp_path / "ekspor", awalan="AG01", zona=ZONA,
        artifacts_dir=tmp_path / "artifacts", foto_aktif=lambda: saklar["foto"],
    )
    jam = Jam()
    gk = GradingKartu(console, setelan, KartuDummy(tmp_path / "kartu.json"), ekspor, jam=jam)
    return gk, jam, saklar, tmp_path / "artifacts"


def _janjang(gk: GradingKartu, artifacts: Path, jam_ke: int, *, foto: bool = True) -> None:
    pegangan = gk.store.assignments()["line-1"]
    relatif = f"2026-12-02/bbox/{uuid.uuid4().hex}.webp"
    if foto:
        (artifacts / "line-1" / relatif).parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (8, 8), (jam_ke * 20, 0, 0)).save(artifacts / "line-1" / relatif, "WEBP")
    gk.store.add_inspection({
        "event_id": str(uuid.uuid4()), "machine_id": "line-1", "line_code": "line-1",
        "work_date": gk.console.today(), "timestamp": f"2026-12-02T1{jam_ke}:00:00+07:00",
        "ripeness_status": "ACC", "ripeness_confidence": 0.9, "capture_type": "auto",
        "image_path": f"captures/{relatif}", "truck_id": pegangan["truck_id"],
        "assignment_id": pegangan["assignment_id"], "prediction": "Ripe", "grade_class": "Ripe",
        "tp_status": None, "tp_confidence": None,
    })


def _trip(gk: GradingKartu, jam: Jam, artifacts: Path, spb: str, *, foto: bool = True) -> str:
    asyncio.run(gk.tap(spb))
    _janjang(gk, artifacts, 2, foto=foto)
    _janjang(gk, artifacts, 1, foto=foto)
    jam.t += 60
    return asyncio.run(gk.tap(spb))["grading_no"]


def _kolom_foto(gk: GradingKartu) -> dict[str, str]:
    with sqlite3.connect(gk.ekspor.berkas(gk.console.today())) as db:
        return dict(db.execute("SELECT nogradis, photo FROM tbtrm").fetchall())


def test_foto_janjang_pertama_jadi_jpg_dan_tercatat(rakit):
    gk, jam, _, artifacts = rakit
    nomor = _trip(gk, jam, artifacts, "001")
    assert _kolom_foto(gk) == {nomor: f"{FOLDER_FOTO}/{nomor}.jpg"}
    with Image.open(gk.ekspor.folder / FOLDER_FOTO / f"{nomor}.jpg") as foto:
        assert foto.format == "JPEG"
        # The bunch stamped 11:00 (red 20), not the one that landed first at 12:00 (red 40).
        assert abs(foto.getpixel((4, 4))[0] - 20) < 8


def test_saklar_mati_kolom_kosong_tanpa_berkas(rakit):
    gk, jam, saklar, artifacts = rakit
    saklar["foto"] = False
    nomor = _trip(gk, jam, artifacts, "001")
    assert _kolom_foto(gk) == {nomor: ""}
    assert not (gk.ekspor.folder / FOLDER_FOTO).exists()
    saklar["foto"] = True
    gk.ekspor.tulis(gk.console.today())
    assert _kolom_foto(gk) == {nomor: f"{FOLDER_FOTO}/{nomor}.jpg"}


def test_tanpa_foto_di_disk_kolom_kosong(rakit):
    gk, jam, _, artifacts = rakit
    nomor = _trip(gk, jam, artifacts, "001", foto=False)
    assert _kolom_foto(gk) == {nomor: ""}


def test_foto_rusak_tidak_menghentikan_berkas(rakit):
    gk, jam, _, artifacts = rakit
    nomor = _trip(gk, jam, artifacts, "001", foto=False)
    for webp_path in gk.store.nfc_foto_hari(gk.console.today()).values():
        (artifacts / "line-1" / webp_path[1].removeprefix("captures/")).parent.mkdir(parents=True, exist_ok=True)
        (artifacts / "line-1" / webp_path[1].removeprefix("captures/")).write_bytes(b"bukan gambar")
    gk.ekspor.tulis(gk.console.today())
    assert _kolom_foto(gk) == {nomor: ""}


def test_danger_zone_membuang_foto(rakit):
    gk, jam, _, artifacts = rakit
    nomor = _trip(gk, jam, artifacts, "001")
    foto = gk.ekspor.folder / FOLDER_FOTO / f"{nomor}.jpg"
    assert foto.exists()
    gk.store.hapus_data(MODE_TRANSAKSI)
    assert f"{FOLDER_FOTO}/{nomor}.jpg" in gk.ekspor.buang_yatim()
    assert not foto.exists()


def test_saklar_dari_layar():
    assert bersihkan_setelan_kartu({"grading_photo": False}) == {"foto_aktif": False}
