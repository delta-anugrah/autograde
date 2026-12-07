"""Demo manual (DEMO_MODE only, 2026-12-03, rule 42).

Locked: a factory console never builds the stand-in line client, and the stand-in refuses to
work outside DEMO_MODE; on the demo it takes SPB trucks only, so tap 1 and tap 2 run without
line containers; "Kirim 10 janjang" sends ten mixed bunches through the console's own ingest,
one send per line, cancellable; Reset demo removes only what Demo manual made; the daily reset
fires on a new working day only; the guard lets a signed-in visitor through and nobody else;
the routes are 404 off the demo and support only.
"""
from __future__ import annotations

import asyncio
import uuid
from dataclasses import replace
from zoneinfo import ZoneInfo

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from palmgrade.core.config import LineEndpoint, Settings
from palmgrade.core.config_kartu import SetelanKartu
from palmgrade.domain import demo_manual as d
from palmgrade.domain.grade_class import JK, RIPE, UNRIPE
from palmgrade.domain.operator_error import (
    BUKAN_SUPPORT,
    CODES,
    DEMO_BATAS_TERCAPAI,
    DEMO_JANJANG_BERJALAN,
    DEMO_RESET_BERJALAN,
    DEMO_TRIP_BERJALAN,
    LINE_TIDAK_MENJAWAB,
    MODE_DEMO,
    InvalidInput,
)
from palmgrade.integrations.kartu.kartu_dummy import KARTU_DEMO_MAKS, KartuDummy, rakit_kartu_dummy
from palmgrade.integrations.notifications.line_client import LineClient, LineUnavailable
from palmgrade.integrations.notifications.line_client_demo import LineClientDemo, rakit_line_client
from palmgrade.repositories.console_repository import ConsoleStore
from palmgrade.routes import console_deps
from palmgrade.routes.console_demo_manual import router
from palmgrade.services.console_service import ConsoleService
from palmgrade.services.demo_manual import DemoManual
from palmgrade.services.ekspor_grading import EksporGrading
from palmgrade.services.grading_kartu import GradingKartu
from palmgrade.workers.demo_reset_worker import DemoResetWorker

ZONA = ZoneInfo("Asia/Jakarta")
LINE = LineEndpoint("line-1", "Line 1", 8001, "m1")


class _Req:
    def __init__(self, method: str, path: str) -> None:
        self.method = method
        self.url = type("U", (), {"path": path})()


# ---------------------------------------------------------------- domain


def test_ten_mixed_bunches_built_like_a_line_builds_them():
    p = [d.payload_janjang(machine_id="m1", assignment_id="a1", truck_id="SPB-X", kunci="k", urut=i,
                           timestamp="2026-12-03T10:00:00+07:00") for i in range(d.JUMLAH_JANJANG)]
    assert len({x["event_id"] for x in p}) == 10
    kelas = [x["grade_class"] for x in p]
    assert {RIPE, UNRIPE, JK} <= set(kelas)
    assert sum(1 for x in p if x["tp_status"] == "PASS" and x["tp_confidence"] > 0.8) == 2
    assert all(x["capture_type"] == d.CAPTURE_DEMO and x["truck_id"] == "SPB-X" for x in p)
    # Another send gets other ids; the same bunch of the same send keeps its id (uuid5).
    lain = d.payload_janjang(machine_id="m1", assignment_id="a1", truck_id="SPB-X", kunci="k2", urut=0, timestamp="t")
    sama = d.payload_janjang(machine_id="m1", assignment_id="a1", truck_id="SPB-X", kunci="k", urut=0, timestamp="t")
    assert lain["event_id"] != p[0]["event_id"] == sama["event_id"]


def test_the_new_code_is_known_to_the_screen():
    assert {DEMO_JANJANG_BERJALAN, DEMO_RESET_BERJALAN, DEMO_BATAS_TERCAPAI, DEMO_TRIP_BERJALAN} <= set(CODES)


# ------------------------------------------------------- stand-in line


def test_a_factory_console_never_builds_the_stand_in(monkeypatch):
    monkeypatch.delenv("DEMO_MODE", raising=False)
    klien = rakit_line_client(Settings())
    assert type(klien) is LineClient
    monkeypatch.setenv("DEMO_MODE", "1")
    assert isinstance(rakit_line_client(Settings()), LineClientDemo)


def test_the_stand_in_refuses_to_work_outside_demo_mode(monkeypatch):
    monkeypatch.delenv("DEMO_MODE", raising=False)
    line = LINE
    with pytest.raises(RuntimeError):
        asyncio.run(LineClientDemo(Settings()).assign_truck(
            line, assignment_id="a", truck_id="SPB-1", assigned_at="t"))


def test_the_stand_in_takes_spb_trucks_and_releases_only(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "1")
    klien, line = LineClientDemo(Settings()), LINE
    asyncio.run(klien.assign_truck(line, assignment_id="a", truck_id="SPB-1", assigned_at="t"))
    asyncio.run(klien.assign_truck(line, assignment_id="", truck_id="", assigned_at="t"))
    with pytest.raises(LineUnavailable) as e:
        asyncio.run(klien.assign_truck(line, assignment_id="a", truck_id="TRK-1", assigned_at="t"))
    assert e.value.code == LINE_TIDAK_MENJAWAB


@pytest.fixture
def demo(tmp_path, monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "1")
    setelan = SetelanKartu(pembaca_mentah="dummy", awalan_grading="AG01", ftp_aktif=False, ftp_port=2121,
                           ftp_user="rsp", ftp_password="")
    settings = replace(Settings(), factory_tz="Asia/Jakarta", kartu=setelan)
    console = ConsoleService(settings, ConsoleStore(tmp_path / "console.db"), LineClientDemo(settings))
    ekspor = EksporGrading(console.store, tmp_path / "ekspor", awalan="AG01", zona=ZONA)
    jam = [1_800_000_000.0]
    gk = GradingKartu(console, setelan, KartuDummy(tmp_path / "kartu.json"), ekspor, jam=lambda: jam[0])
    dm = DemoManual(console, gk, jeda_s=0)
    dm.jam = jam
    return dm


def _kirim_semua(dm: DemoManual, line_code: str) -> None:
    async def jalan():
        dm.kirim_janjang(line_code)
        await dm._jalan[line_code]
    asyncio.run(jalan())


def test_tap_1_send_bunches_tap_2_without_any_line_container(demo):
    gk = demo.grading
    assert asyncio.run(gk.tap("SPB-9"))["lines"] == ["line-1", "line-2", "line-3"]
    _kirim_semua(demo, "line-1")
    demo.jam[0] += 60
    selesai = asyncio.run(gk.tap("SPB-9"))
    assert selesai["grading_no"].startswith("AG01-") and selesai["kartu_ditulis"]
    baris = gk.ringkasan()["rows"][0]
    assert (baris["total"], baris["tp"]) == (10, 2)


def test_weighbridge_1_is_refused_while_that_spb_trip_still_runs(demo):
    """Order guard (user 2026-12-07): the client's weighbridge 1 of the next trip cannot come
    before tap 2 of this one; another SPB, and the same SPB once closed, are free."""
    gk = demo.grading
    asyncio.run(gk.tap("SPB-DEMO-1"))
    with pytest.raises(InvalidInput) as e:
        asyncio.run(gk.kartu_baru("spb-demo-1", tolak_trip_berjalan=True))
    assert (e.value.code, e.value.params) == (DEMO_TRIP_BERJALAN, {"spb": "SPB-DEMO-1"})
    # The Kartu NFC tab's own "Trip baru" keeps its behaviour.
    assert asyncio.run(gk.kartu_baru("SPB-DEMO-1")) == {"spb_no": "SPB-DEMO-1"}
    assert asyncio.run(gk.kartu_baru("SPB-LAIN", tolak_trip_berjalan=True)) == {"spb_no": "SPB-LAIN"}
    demo.jam[0] += 60
    asyncio.run(gk.tap("SPB-DEMO-1"))
    assert asyncio.run(gk.kartu_baru("SPB-DEMO-1", tolak_trip_berjalan=True)) == {"spb_no": "SPB-DEMO-1"}


def test_a_second_send_on_the_same_line_is_refused_and_cancel_stops_it(demo):
    demo._jeda_s = 30

    async def jalan():
        demo.kirim_janjang("line-2")
        with pytest.raises(InvalidInput) as e:
            demo.kirim_janjang("line-2")
        assert e.value.code == DEMO_JANJANG_BERJALAN
        # Another line is free to send at the same time.
        demo.kirim_janjang("line-3")
        await asyncio.sleep(0.05)
        assert demo.berjalan() == ["line-2", "line-3"]
        assert demo.batal("line-2") and demo.batal("line-3")
        await asyncio.sleep(0)
        assert demo.berjalan() == []

    asyncio.run(jalan())
    # One bunch each went in before the 30 s pause; the cancel stopped the rest.
    assert demo.console.store._db.execute("SELECT COUNT(*) FROM inspections").fetchone()[0] == 2


def test_reset_removes_only_what_demo_manual_made(demo):
    store = demo.console.store
    hari = demo.console.today()
    store.add_inspection({
        "event_id": str(uuid.uuid4()), "machine_id": "m", "line_code": "line-1", "work_date": hari,
        "timestamp": "2026-12-03T08:00:00+07:00", "ripeness_status": "ACC", "ripeness_confidence": 0.9,
        "capture_type": "auto", "image_path": None, "truck_id": "TRK-SEED", "assignment_id": "seed",
        "prediction": "Acc", "grade_class": "Ripe", "tp_status": None, "tp_confidence": None,
    })
    asyncio.run(demo.grading.tap("SPB-7"))
    _kirim_semua(demo, "line-1")
    demo.jam[0] += 60
    asyncio.run(demo.grading.tap("SPB-7"))
    asyncio.run(demo.grading.tap("SPB-8"))  # left open on the lines
    urut_sebelum = store._db.execute("SELECT urut FROM nfc_urut").fetchall()

    hasil = asyncio.run(demo.reset(oleh="sup@x"))

    assert hasil["janjang"] == 10 and hasil["trip"] == 2 and hasil["line"] == 3
    sisa = store._db.execute("SELECT truck_id FROM inspections").fetchall()
    assert [r[0] for r in sisa] == ["TRK-SEED"]
    assert not any(r["truck_id"] for r in store.assignments().values())
    assert demo.grading.kartu.isi() == []
    assert not demo.grading.ekspor.berkas(hari).exists()
    # Numbers already written to cards are never drawn again.
    assert store._db.execute("SELECT urut FROM nfc_urut").fetchall() == urut_sebelum


@pytest.mark.parametrize("kunci", ["kartu", "penugasan"])
def test_reset_waits_for_a_tap_in_progress(demo, kunci):
    """Review 2026-12-04: Reset demo must never interleave with tap 1 (card lock, then the
    assignment lock tap 1 takes while it asks the lines)."""
    lock = demo.grading._kunci if kunci == "kartu" else demo.console._kunci_penugasan

    async def jalan():
        await lock.acquire()
        task = asyncio.create_task(demo.reset(oleh="sup@x"))
        await asyncio.sleep(0.05)
        assert not task.done()
        lock.release()
        await asyncio.wait_for(task, 5)

    asyncio.run(jalan())


def test_batal_semua_cancels_and_awaits_every_send(demo):
    demo._jeda_s = 30

    async def jalan():
        demo.kirim_janjang("line-1")
        demo.kirim_janjang("line-2")
        await asyncio.sleep(0.05)
        tasks = list(demo._jalan.values())
        await demo.batal_semua()
        assert all(t.done() for t in tasks) and demo.berjalan() == []

    asyncio.run(jalan())


def test_a_cancel_waits_for_the_bunch_already_in_its_ingest_thread(demo, monkeypatch):
    """Review 2026-12-04: cancelling the task left `to_thread(ingest)` running, so a bunch could
    land after Reset demo's delete."""
    import time

    selesai = []

    def ingest_lambat(payload):
        time.sleep(0.3)
        selesai.append(payload["event_id"])

    monkeypatch.setattr(demo.console, "ingest", ingest_lambat)

    async def jalan():
        demo.kirim_janjang("line-1")
        await asyncio.sleep(0.05)
        await demo.batal_semua()
        assert len(selesai) == 1

    asyncio.run(jalan())


def test_a_send_is_refused_while_a_reset_runs(demo):
    async def jalan():
        await demo.grading._kunci.acquire()
        task = asyncio.create_task(demo.reset(oleh="sup@x"))
        await asyncio.sleep(0.05)
        with pytest.raises(InvalidInput) as e:
            demo.kirim_janjang("line-1")
        assert e.value.code == DEMO_RESET_BERJALAN
        demo.grading._kunci.release()
        await asyncio.wait_for(task, 5)
        demo.kirim_janjang("line-1")
        await demo.batal_semua()

    asyncio.run(jalan())


def test_sends_are_capped_until_the_next_reset(demo, monkeypatch):
    monkeypatch.setattr("palmgrade.services.demo_manual.KIRIMAN_DEMO_MAKS", 2)
    monkeypatch.setattr(demo.console, "ingest", lambda payload: None)
    _kirim_semua(demo, "line-1")
    _kirim_semua(demo, "line-2")
    with pytest.raises(InvalidInput) as e:
        demo.kirim_janjang("line-3")
    assert e.value.code == DEMO_BATAS_TERCAPAI
    asyncio.run(demo.reset(oleh="sup@x"))
    _kirim_semua(demo, "line-3")


def test_dummy_cards_are_capped_on_the_demo_only(tmp_path, monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "1")
    kartu = rakit_kartu_dummy(tmp_path / "demo.json")
    assert kartu.maks == KARTU_DEMO_MAKS
    kartu.maks = 3
    for i in range(5):
        kartu.tempel(f"SPB-{i}")
    kartu.kosongkan("SPB-9")
    assert {k["spb_no"] for k in kartu.isi()} == {"SPB-3", "SPB-4", "SPB-9"}
    monkeypatch.delenv("DEMO_MODE")
    assert rakit_kartu_dummy(tmp_path / "pabrik.json").maks is None


def test_the_console_teardown_awaits_the_demo_sends():
    from pathlib import Path

    main = Path(__file__).resolve().parents[2] / "src/palmgrade/console_main.py"
    sesudah_yield = main.read_text(encoding="utf-8").split("    yield\n", 1)[1]
    assert "await get_demo_manual().batal_semua()" in sesudah_yield


def test_a_send_reads_the_line_off_the_event_loop(demo, monkeypatch):
    import threading

    store = demo.console.store
    asli = store.assignments
    utas = []

    def assignments():
        utas.append(threading.current_thread())
        return asli()

    monkeypatch.setattr(store, "assignments", assignments)
    _kirim_semua(demo, "line-1")
    assert utas and all(u is not threading.main_thread() for u in utas)


def test_reset_and_its_delete_refuse_to_run_off_the_demo(demo, monkeypatch):
    monkeypatch.delenv("DEMO_MODE", raising=False)
    with pytest.raises(RuntimeError):
        asyncio.run(demo.reset(oleh="sup@x"))
    with pytest.raises(RuntimeError):
        demo.console.store.hapus_transaksi_demo()


def test_a_restart_after_the_day_boundary_still_resets_that_day(demo):
    hari = ["2026-12-03"]
    demo.console.today = lambda: hari[0]
    dipanggil = []

    async def reset(*, oleh):
        dipanggil.append(oleh)
        return {}

    demo.reset = reset
    assert asyncio.run(DemoResetWorker(demo).run_once()) is False  # learns and stores the day
    # The console was down over midnight: the new process still sees a new day.
    hari[0] = "2026-12-04"
    w = DemoResetWorker(demo)
    assert asyncio.run(w.run_once()) is True
    assert asyncio.run(DemoResetWorker(demo).run_once()) is False
    assert len(dipanggil) == 1


def test_the_daily_reset_fires_on_a_new_working_day_only(demo):
    hari = ["2026-12-03"]
    demo.console.today = lambda: hari[0]
    dipanggil = []

    async def reset(*, oleh):
        dipanggil.append(oleh)
        return {}

    demo.reset = reset
    w = DemoResetWorker(demo)
    assert asyncio.run(w.run_once()) is False  # first tick: a restart is not a new day
    assert asyncio.run(w.run_once()) is False
    hari[0] = "2026-12-04"
    assert asyncio.run(w.run_once()) is True
    assert asyncio.run(w.run_once()) is False
    assert len(dipanggil) == 1


def test_the_daily_reset_puts_the_truck_flow_back_to_the_default(demo):
    """A visitor who switched the public demo to the NFC flow does not leave it there for the next
    day's visitors (review 2026-12-05). Only the daily reset: the Reset demo button keeps it."""
    from palmgrade.domain.alur_truk import KUNCI_ALUR_TRUK

    hari = ["2026-12-03"]
    demo.console.today = lambda: hari[0]

    async def reset(*, oleh):
        return {}

    demo.reset = reset
    w = DemoResetWorker(demo)
    asyncio.run(w.run_once())
    demo.console.store.set_state(KUNCI_ALUR_TRUK, "nfc")
    hari[0] = "2026-12-04"
    assert asyncio.run(w.run_once()) is True
    assert not demo.console.store.get_state(KUNCI_ALUR_TRUK)


def test_the_daily_reset_runs_only_on_a_demo_console():
    from pathlib import Path

    main = Path(__file__).resolve().parents[2] / "src/palmgrade/console_main.py"
    teks = main.read_text(encoding="utf-8")
    blok = teks.split("if service.settings.demo_mode:", 1)[1].split("\n\n", 1)[0]
    assert "DemoResetWorker(get_demo_manual())" in blok
    assert teks.count("DemoResetWorker(") == 1


# ---------------------------------------------------------------- guard


@pytest.mark.parametrize("path", [
    "/api/console/nfc/tap", "/api/console/nfc/dummy-cards/clear",
    "/api/console/dev/demo/reset", "/api/console/dev/demo/lines/line-1/send-bunches",
    # The Alur truk switch (user 2026-12-05): the demo is where the NFC screen is shown off.
    "/api/console/dev/truck-flow", "/api/console/dev/truck-flow/use-default",
])
def test_demo_manual_writes_pass_with_a_session_and_never_without(path):
    console_deps.tolak_tulis_saat_demo(_Req("POST", path), True, "sesi")
    with pytest.raises(HTTPException) as e:
        console_deps.tolak_tulis_saat_demo(_Req("POST", path), True, None)
    assert (e.value.status_code, e.value.detail["code"]) == (403, MODE_DEMO)


@pytest.mark.parametrize("path", ["/api/console/arrivals", "/api/console/dev/nfc-settings",
                                  "/api/console/dev/bahaya/hapus"])
def test_every_other_write_stays_refused_in_demo_even_signed_in(path):
    with pytest.raises(HTTPException):
        console_deps.tolak_tulis_saat_demo(_Req("POST", path), True, "sesi")


def _klien(demo_manual, role: str = "support") -> TestClient:
    app = FastAPI()
    app.include_router(router)
    console_deps.pasang_penangan_validasi(app)
    app.dependency_overrides[console_deps.get_demo_manual] = lambda: demo_manual
    app.dependency_overrides[console_deps.require_operator] = lambda: {"email": "a@x", "role": role}
    return TestClient(app)


class _DemoPalsu:
    def __init__(self) -> None:
        self.reset_n = 0

    def berjalan(self):
        return []

    def kirim_janjang(self, line_code):
        if line_code == "sibuk":
            raise InvalidInput(DEMO_JANJANG_BERJALAN, "x")
        return {"line_code": line_code, "jumlah": 10}

    async def reset(self, *, oleh):
        self.reset_n += 1
        return {}


def test_the_routes_answer_404_on_a_factory_console(monkeypatch):
    monkeypatch.delenv("DEMO_MODE", raising=False)
    palsu = _DemoPalsu()
    klien = _klien(palsu)
    assert klien.get("/api/console/dev/demo/status").status_code == 404
    assert klien.post("/api/console/dev/demo/reset", cookies={"konsol_sesi": "x"}).status_code == 404
    assert palsu.reset_n == 0


def test_the_routes_are_support_only_and_anonymous_is_refused(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "1")
    palsu = _DemoPalsu()
    r = _klien(palsu).post("/api/console/dev/demo/reset")
    assert (r.status_code, r.json()["detail"]["code"]) == (403, MODE_DEMO)
    r = _klien(palsu, "operator").post("/api/console/dev/demo/reset", cookies={"konsol_sesi": "x"})
    assert (r.status_code, r.json()["detail"]["code"]) == (403, BUKAN_SUPPORT)
    klien = _klien(palsu)
    klien.cookies.set("konsol_sesi", "x")
    assert klien.post("/api/console/dev/demo/reset").status_code == 200
    assert klien.post("/api/console/dev/demo/lines/line-1/send-bunches").json() == {"line_code": "line-1", "jumlah": 10}
    assert klien.post("/api/console/dev/demo/lines/sibuk/send-bunches").status_code == 409
    assert palsu.reset_n == 1


class _KartuPalsu:
    def __init__(self) -> None:
        self.panggil: list[tuple[str, bool]] = []

    async def kartu_baru(self, teks, *, tolak_trip_berjalan=False):
        self.panggil.append((teks, tolak_trip_berjalan))
        if teks == "SPB-JALAN":
            raise InvalidInput(DEMO_TRIP_BERJALAN, "x", spb=teks)
        return {"spb_no": teks}


def test_weighbridge_1_route_guards_the_order_and_answers_409(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "1")
    kartu = _KartuPalsu()
    klien = _klien(_DemoPalsu())
    klien.app.dependency_overrides[console_deps.get_grading_kartu] = lambda: kartu
    klien.cookies.set("konsol_sesi", "x")
    r = klien.post("/api/console/dev/demo/weighbridge-1", json={"spb": "SPB-DEMO-1"})
    assert (r.status_code, r.json()) == (200, {"spb_no": "SPB-DEMO-1"})
    r = klien.post("/api/console/dev/demo/weighbridge-1", json={"spb": "SPB-JALAN"})
    assert (r.status_code, r.json()["detail"]["code"], r.json()["detail"]["params"]) == (
        409, DEMO_TRIP_BERJALAN, {"spb": "SPB-JALAN"})
    assert kartu.panggil == [("SPB-DEMO-1", True), ("SPB-JALAN", True)]
