"""`/api/console/nfc/*` (grading by NFC card): signed-in only, codes mapped to statuses."""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from palmgrade.domain.operator_error import (
    LINE_MASIH_DIPEGANG,
    LINE_TIDAK_MENJAWAB,
    NFC_MATI,
    SPB_TIDAK_SAH,
    TAP_TERLALU_CEPAT,
    InvalidInput,
)
from palmgrade.routes import console_deps
from palmgrade.routes.console_kartu import router

SRC = Path(__file__).resolve().parents[2] / "src" / "palmgrade"


class _TanpaSesi:
    def current(self, token):
        return None


class FakeKartu:
    def __init__(self, galat: str | None = None) -> None:
        self.galat = galat
        self.diterima: list[str] = []

    def ringkasan(self):
        return {"aktif": False}

    async def tap(self, teks):
        self.diterima.append(teks)
        if self.galat:
            raise InvalidInput(self.galat, "x")
        return {"langkah": "mulai", "spb_no": teks}


def _app(kartu: FakeKartu, masuk: bool = True) -> TestClient:
    app = FastAPI()
    app.include_router(router)
    console_deps.pasang_penangan_validasi(app)
    app.dependency_overrides[console_deps.get_grading_kartu] = lambda: kartu
    if masuk:
        app.dependency_overrides[console_deps.require_operator] = lambda: {"email": "op@x", "role": "operator"}
    else:
        app.dependency_overrides[console_deps.get_auth_service] = lambda: _TanpaSesi()
    return TestClient(app)


def test_tap_diteruskan():
    kartu = FakeKartu()
    r = _app(kartu).post("/api/console/nfc/tap", json={"spb": "001"})
    assert r.status_code == 200
    assert kartu.diterima == ["001"]


@pytest.mark.parametrize(
    ("kode", "status"),
    [(SPB_TIDAK_SAH, 400), (NFC_MATI, 409), (TAP_TERLALU_CEPAT, 409), (LINE_MASIH_DIPEGANG, 409),
     (LINE_TIDAK_MENJAWAB, 502)],
)
def test_kode_jadi_status(kode, status):
    r = _app(FakeKartu(kode)).post("/api/console/nfc/tap", json={"spb": "001"})
    assert r.status_code == status
    assert r.json()["detail"]["code"] == kode


def test_bentuk_salah_ditolak_sebelum_layanan():
    kartu = FakeKartu()
    r = _app(kartu).post("/api/console/nfc/tap", json={"spb": ["001"]})
    assert r.status_code == 400
    assert kartu.diterima == []


def test_belum_masuk_ditolak():
    klien = _app(FakeKartu(), masuk=False)
    assert klien.get("/api/console/nfc/gradings").status_code == 401
    assert klien.post("/api/console/nfc/tap", json={"spb": "001"}).status_code == 401


def test_router_dan_worker_dipasang_di_console_main():
    teks = (SRC / "console_main.py").read_text()
    assert "app.include_router(kartu_router)" in teks
    assert "EksporGradingWorker(get_ekspor_grading(), service.today, aktif=" in teks
    assert "await kartu.terapkan_ftp()" in teks
    assert "await kartu.matikan_ftp()" in teks


class FakeKartuBaru(FakeKartu):
    async def kartu_baru(self, teks):
        self.diterima.append(teks)
        if self.galat:
            raise InvalidInput(self.galat, "x")
        return {"spb_no": teks}


@pytest.mark.parametrize(("kode", "status"), [(None, 200), (SPB_TIDAK_SAH, 400), (NFC_MATI, 409)])
def test_kartu_dummy_dikosongkan(kode, status):
    """The dummy stand-in for the first weighbridge's new trip (K13)."""
    kartu = FakeKartuBaru(kode)
    r = _app(kartu).post("/api/console/nfc/dummy-cards/clear", json={"spb": "SPB/A/1"})
    assert r.status_code == status
    assert kartu.diterima == ["SPB/A/1"]


def test_kartu_dummy_dikosongkan_butuh_masuk():
    r = _app(FakeKartuBaru(), masuk=False).post("/api/console/nfc/dummy-cards/clear", json={"spb": "1"})
    assert r.status_code == 401
