"""Fixtures for the browser suite: one isolated console, two fake lines, guarded pages.

Nothing here imports Playwright at module level: where it is missing, the test modules skip
themselves through `langkah.py` (or fail in CI), and these fixtures are never reached. The
Playwright names below are for type hints only.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import TYPE_CHECKING, Any
from urllib.parse import urlsplit

import httpx
import pytest
from harness import KonsolUji, port_bebas
from line_palsu import LinePalsu

if TYPE_CHECKING:
    from playwright.sync_api import ConsoleMessage, Page, Response, Route

_LOKAL = {"127.0.0.1", "localhost"}
# What Chromium logs for the offline line's camera feed and for a deliberate 4xx answer.
# Anything else on the console, and every uncaught exception, fails the test. A 4xx passes
# this filter on purpose: the screen answers 401 before sign-in and words refusals from
# their codes. Two kinds are read from the response status instead, below.
_BUKAN_GALAT = "Failed to load resource"
# Firefox logs nothing for a failed response and Chromium words a 500 like the refused feed
# above, so a server error from the console is read from the response status.
_GALAT_SERVER = 500
# The same for a 404 on the console's own API whose body is not a worded refusal: the screen
# asking for a path the server does not have (a renamed route, FastAPI's "Not Found"). The
# console's deliberate 404 (unknown line or truck) carries a code the screen words.
_TIDAK_ADA = 404
_API_KONSOL = "/api/"
# An existing console path called with the wrong method: as broken, and as quiet in Firefox.
_METODE_SALAH = 405


@pytest.fixture(scope="session")
def lines() -> Iterator[dict[str, Any]]:
    """line-1 and line-2 answer; line-3 is a port nobody listens on, an offline line.

    The port is picked and released, not held: a socket bound without listening is refused
    at once on Linux but left to time out on macOS, which is not how a stopped line behaves.
    """
    hidup = {"line-1": LinePalsu.mulai("line-1"), "line-2": LinePalsu.mulai("line-2")}
    try:
        yield {**hidup, "port-line-3": port_bebas()}
    finally:
        for line in hidup.values():
            line.berhenti()


@pytest.fixture(scope="session")
def konsol(tmp_path_factory: pytest.TempPathFactory, lines: dict[str, Any]) -> Iterator[KonsolUji]:
    k = KonsolUji(
        tmp_path_factory.mktemp("konsol"),
        port_line=(lines["line-1"].port, lines["line-2"].port, lines["port-line-3"]),
    )
    k.seed(hari=10)
    k.mulai()
    try:
        _penugasan_manual(k)
        yield k
    finally:
        k.berhenti()


# Lines a cleanup may release: line-3 is the offline one, and releasing it answers 502.
_LINE_HIDUP = ("line-1", "line-2")
_SEMUA_LINE = ("line-1", "line-2", "line-3")
_BERES_MAKS_S = 10.0


def _penugasan_manual(konsol: KonsolUji) -> None:
    """The session console assigns trucks by hand, as every browser test was written for. A
    console that never saved the switch starts ON since 2026-10-05; saved OFF here once."""
    from langkah import SUPPORT  # here, not at the top: langkah decides the Playwright skip

    with httpx.Client(base_url=konsol.url, timeout=_BERES_MAKS_S) as c:
        c.post("/api/console/login", json={"email": SUPPORT[0], "sandi": SUPPORT[1]}).raise_for_status()
        c.post("/api/console/dev/auto-assign", json={"aktif": False, "lines": list(_SEMUA_LINE)}).raise_for_status()


@pytest.fixture
def scanner_nyala(konsol: KonsolUji) -> Iterator[None]:
    """The scan field shown through the switch, the way the mill turns it on; OFF again
    after, the shipped state. Un-hiding it by JS no longer works: the 2 s poll hides it
    again while the switch is off."""
    from langkah import setel_scanner  # here, not at the top: langkah decides the Playwright skip

    setel_scanner(konsol.url, True)
    yield
    setel_scanner(konsol.url, False)


@pytest.fixture
def scanner_mati(konsol: KonsolUji) -> Iterator[None]:
    """The switch OFF before and after the test (the shipped state)."""
    from langkah import setel_scanner

    setel_scanner(konsol.url, False)
    yield
    setel_scanner(konsol.url, False)


@pytest.fixture
def penugasan_bersih(konsol: KonsolUji) -> Iterator[None]:
    """Automatic assignment OFF on all three lines, lines 1-2 free, unloading queue empty,
    before AND after the test.

    The console and the fake lines live for the whole session: a switch left ON or a truck
    left on line-1 would change test_browser_timbangan, tugaskan and semua_halaman, and a
    truck another test left weighed in would be the first one put on the lines.
    """
    from langkah import SUPPORT  # here, not at the top: langkah decides the Playwright skip

    def bereskan() -> None:
        with httpx.Client(base_url=konsol.url, timeout=_BERES_MAKS_S) as c:
            c.post("/api/console/login", json={"email": SUPPORT[0], "sandi": SUPPORT[1]}).raise_for_status()
            c.post("/api/console/dev/auto-assign", json={"aktif": False, "lines": list(_SEMUA_LINE)}).raise_for_status()
            for kode in _LINE_HIDUP:
                c.post(f"/api/console/lines/{kode}/release-truck").raise_for_status()
            for antre in c.get("/api/console/state").json().get("antrean_bongkar", []):
                c.post(f"/api/console/unloading-queue/{antre['weighing_id']}/skip").raise_for_status()

    bereskan()
    yield
    bereskan()


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args: dict[str, Any]) -> dict[str, Any]:
    return {
        **browser_context_args,
        "locale": "id-ID",
        "timezone_id": "Asia/Jakarta",
        "viewport": {"width": 1920, "height": 1080},
        "accept_downloads": True,
    }


class _Penjaga:
    """What a page did that it must not: reach beyond this machine, crash a script, get a
    server error from the console, or ask the console for an API path it does not have."""

    def __init__(self, asal_konsol: str) -> None:
        self.asal_konsol = asal_konsol
        self.keluar: list[str] = []
        self.galat: list[str] = []
        # Judged in `temuan`, after the test: a body is not read inside the event callback. A
        # test that navigates away would lose these bodies in Chromium and fail as "no code";
        # none does today.
        self._hilang: list[Response] = []

    def jaga(self, route: Route) -> None:
        if urlsplit(route.request.url).hostname in _LOKAL:
            route.continue_()
        else:
            self.keluar.append(route.request.url)
            route.abort()

    def catat_console(self, pesan: ConsoleMessage) -> None:
        if pesan.type == "error" and _BUKAN_GALAT not in pesan.text:
            self.galat.append(pesan.text)

    def catat_galat_skrip(self, galat: Exception) -> None:
        self.galat.append(str(galat))

    def catat_jawaban(self, jawaban: Response) -> None:
        if not jawaban.url.startswith(self.asal_konsol):
            return
        if jawaban.status >= _GALAT_SERVER or jawaban.status == _METODE_SALAH:
            self.galat.append(f"{jawaban.status} from {jawaban.url}")
        elif jawaban.status == _TIDAK_ADA and urlsplit(jawaban.url).path.startswith(_API_KONSOL):
            self._hilang.append(jawaban)

    def _rute_hilang(self) -> list[str]:
        from playwright.sync_api import Error as GalatPlaywright

        hilang = []
        for jawaban in self._hilang:
            try:
                detail = jawaban.json().get("detail")
            except (GalatPlaywright, ValueError):
                detail = None  # no JSON body: not the console's worded refusal either
            if not (isinstance(detail, dict) and "code" in detail):
                hilang.append(f"{jawaban.status} from {jawaban.url} (no such route, or a refusal without a code)")
        return hilang

    def temuan(self) -> list[str]:
        return self.galat + self._rute_hilang()

    def bersihkan(self) -> None:
        self.galat.clear()
        self._hilang.clear()

    def periksa(self) -> None:
        assert not self.keluar, f"the page reached beyond this machine: {self.keluar}"
        temuan = self.temuan()
        assert not temuan, f"script or server errors on the page: {temuan}"


_PENJAGA = pytest.StashKey[_Penjaga]()


@pytest.fixture
def halaman(request: pytest.FixtureRequest, page: Page, konsol: KonsolUji) -> Iterator[Page]:
    """`page` on the console, guarded: nothing leaves this machine, no script crashes."""
    penjaga = _Penjaga(konsol.url)
    request.node.stash[_PENJAGA] = penjaga
    # Read back only by the harness self-tests.
    page.context.galat_uji = penjaga.galat
    page.context.penjaga_uji = penjaga
    page.route("**/*", penjaga.jaga)
    page.on("pageerror", penjaga.catat_galat_skrip)
    page.on("console", penjaga.catat_console)
    page.on("response", penjaga.catat_jawaban)
    # The suite plays an existing Indonesian console: a brand-new browser would open in English
    # (2026-10-08), which `test_browser_login.py` checks on a context of its own.
    page.add_init_script("try { if (!localStorage.getItem('bahasa')) localStorage.setItem('bahasa', 'id'); } catch (e) {}")
    page.goto(konsol.url + "/console")
    yield page
    # Firefox flake T7 (sawit TODO §1.4): "Browser.new_context: Response has been disposed" on
    # the NEXT test. Playwright disposes a closed context's requests, responses and routes only
    # when a new context is made, so a route handler still running on a poll in flight, or a
    # Response still held here, outlives this context. Let go of both before it closes.
    page.unroute_all(behavior="ignoreErrors")
    penjaga.bersihkan()


@pytest.hookimpl(wrapper=True)
def pytest_runtest_call(item: pytest.Item) -> Iterator[None]:
    """The guard fails the test itself, not its teardown: pytest-playwright keeps the trace
    and the screenshot only for a test whose call failed."""
    hasil = yield
    penjaga = item.stash.get(_PENJAGA, None)
    if penjaga is not None:
        penjaga.periksa()
    return hasil
