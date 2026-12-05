"""Truck flow switch "Alur truk" (rule 43): domain, service and the support routes."""
from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.testclient import TestClient

from palmgrade.core.config_kartu import SetelanKartu
from palmgrade.domain import alur_truk as d
from palmgrade.domain.bahaya import MODE_HAPUS, kunci_state_dihapus
from palmgrade.domain.operator_error import BUKAN_SUPPORT, INPUT_TIDAK_SAH
from palmgrade.repositories.console_repository import ConsoleStore
from palmgrade.routes import console_deps
from palmgrade.routes.console_kartu import router
from palmgrade.services.alur_truk import AlurTruk
from palmgrade.services.setelan_kartu_konsol import KUNCI_SETELAN_KARTU, SetelanKartuKonsol


def _env(pembaca: str = "off") -> SetelanKartu:
    return SetelanKartu(pembaca_mentah=pembaca, awalan_grading="AG01", ftp_aktif=False, ftp_port=2121,
                        ftp_user="rsp", ftp_password="")


def _alur(tmp_path, pembaca: str = "off", demo: bool = False) -> tuple[AlurTruk, ConsoleStore]:
    store = ConsoleStore(tmp_path / "console.db")
    kartu = SetelanKartuKonsol(store, _env(pembaca), demo_mode=lambda: demo)
    return AlurTruk(store, kartu), store


# ---------------------------------------------------------------- domain


def test_default_follows_the_reader():
    assert d.alur_bawaan("off") == d.ALUR_AUTOERP
    assert d.alur_bawaan("dummy") == d.ALUR_NFC


def test_a_stored_value_beats_the_default_and_junk_is_ignored():
    assert d.alur_berlaku(None, "dummy") == d.ALUR_NFC
    assert d.alur_berlaku("autoerp", "dummy") == d.ALUR_AUTOERP
    assert d.alur_berlaku("nfc", "off") == d.ALUR_NFC
    # A row from a newer build or a broken write: the default, never a guess.
    assert d.alur_berlaku("lain", "off") == d.ALUR_AUTOERP
    assert d.alur_berlaku("", "dummy") == d.ALUR_NFC


def test_the_key_survives_every_danger_zone_mode():
    assert not any(kunci_state_dihapus(d.KUNCI_ALUR_TRUK, mode) for mode in MODE_HAPUS)


# ---------------------------------------------------------------- service


def test_default_until_support_saves_then_the_screen_wins(tmp_path, caplog):
    alur, store = _alur(tmp_path, "dummy")
    assert alur.tampil() == {"flow": "nfc", "default": "nfc", "source": "env"}
    assert alur.berlaku() == "nfc"

    with caplog.at_level(logging.WARNING):
        alur.simpan("autoerp", oleh="sup@x")
    assert alur.tampil() == {"flow": "autoerp", "default": "nfc", "source": "konsol"}
    assert "sup@x" in caplog.text and "nfc -> autoerp" in caplog.text
    # A console restart reads it back.
    assert AlurTruk(store, SetelanKartuKonsol(store, _env("dummy"), demo_mode=lambda: False)).berlaku() == "autoerp"


def test_use_default_forgets_the_screen_value_and_logs(tmp_path, caplog):
    alur, _ = _alur(tmp_path, "off")
    alur.simpan("nfc", oleh="sup@x")
    with caplog.at_level(logging.WARNING):
        assert alur.pakai_bawaan(oleh="sup@x") == {"flow": "autoerp", "default": "autoerp", "source": "env"}
    assert "sup@x" in caplog.text
    caplog.clear()
    # Nothing stored: nothing changes and nothing is logged.
    with caplog.at_level(logging.WARNING):
        alur.pakai_bawaan(oleh="sup@x")
    assert caplog.text == ""


def test_the_reader_saved_on_the_hub_moves_the_default(tmp_path):
    alur, store = _alur(tmp_path, "off")
    assert alur.berlaku() == "autoerp"
    store.set_state(KUNCI_SETELAN_KARTU, '{"pembaca_mentah": "dummy"}')
    alur2 = AlurTruk(store, SetelanKartuKonsol(store, _env("off"), demo_mode=lambda: False))
    assert alur2.berlaku() == "nfc"


def test_the_demo_keeps_the_truck_flow_although_its_card_is_always_dummy(tmp_path):
    # The demo forces the dummy card reader; its screen simulates trucks, so the default stays
    # what its own installation says.
    alur, _ = _alur(tmp_path, "off", demo=True)
    assert alur.berlaku() == "autoerp"


# ---------------------------------------------------------------- routes


def _klien(alur, role: str) -> TestClient:
    app = FastAPI()
    app.include_router(router)
    console_deps.pasang_penangan_validasi(app)
    app.dependency_overrides[console_deps.get_alur_truk] = lambda: alur
    app.dependency_overrides[console_deps.require_operator] = lambda: {"email": "a@x", "role": role}
    return TestClient(app)


def test_the_routes_are_support_only(tmp_path):
    alur, _ = _alur(tmp_path)
    klien = _klien(alur, "operator")
    for r in (klien.get("/api/console/dev/truck-flow"),
              klien.post("/api/console/dev/truck-flow", json={"flow": "nfc"}),
              klien.post("/api/console/dev/truck-flow/use-default")):
        assert (r.status_code, r.json()["detail"]["code"]) == (403, BUKAN_SUPPORT)
    assert alur.tampil()["source"] == "env"


def test_support_reads_saves_and_resets(tmp_path):
    alur, _ = _alur(tmp_path)
    klien = _klien(alur, "support")
    assert klien.get("/api/console/dev/truck-flow").json() == {"flow": "autoerp", "default": "autoerp", "source": "env"}
    r = klien.post("/api/console/dev/truck-flow", json={"flow": "nfc"})
    assert r.json() == {"flow": "nfc", "default": "autoerp", "source": "konsol"}
    r = klien.post("/api/console/dev/truck-flow/use-default")
    assert r.json() == {"flow": "autoerp", "default": "autoerp", "source": "env"}


def test_an_unknown_flow_is_refused_400(tmp_path):
    alur, _ = _alur(tmp_path)
    klien = _klien(alur, "support")
    for body in ({"flow": "manual"}, {}, {"flow": 1}):
        r = klien.post("/api/console/dev/truck-flow", json=body)
        assert (r.status_code, r.json()["detail"]["code"]) == (400, INPUT_TIDAK_SAH)
    assert alur.tampil()["source"] == "env"
