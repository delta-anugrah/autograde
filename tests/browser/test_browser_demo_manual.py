"""Demo manual on a real demo console (DEMO_MODE, 2026-12-03, rule 42).

Support turns the switch on in this browser: the simulation stops and the screen shows the
server. A card runs the whole NFC flow with no line container (the stand-in line assignment),
"Kirim 10 janjang" feeds a line through the real ingest, tap 2 writes the grading number that
Timbangan 2 reads back, and Reset demo clears it. Anonymous writes stay refused.
"""

from __future__ import annotations

import re
from collections.abc import Iterator

import httpx
import pytest
from harness import KonsolUji, port_bebas
from langkah import SUPPORT, buka_setelan, buka_tab, kamus, masuk
from playwright.sync_api import expect

# Ten bunches 1.5 s apart plus a 2 s state poll; generous for a slow CI runner.
JANJANG_MAKS_MS = 40_000
# A server-side switch reaches the screen within one 2 s state poll.
POLL_MAKS_MS = 10_000


class TestDemoManual:
    @pytest.fixture(scope="class")
    def konsol(self, tmp_path_factory: pytest.TempPathFactory) -> Iterator[KonsolUji]:
        """A console of its own with DEMO_MODE on and no line listening, as on the droplet."""
        k = KonsolUji(
            tmp_path_factory.mktemp("konsol-demo-manual"),
            port_line=(port_bebas(), port_bebas(), port_bebas()),
            env={"DEMO_MODE": "1"},
        )
        k.seed(hari=1)
        k.mulai()
        try:
            yield k
        finally:
            k.berhenti()

    def test_anonymous_writes_stay_refused(self, konsol):
        r = httpx.post(konsol.url + "/api/console/nfc/tap", json={"spb": "SPB-1"})
        assert (r.status_code, r.json()["detail"]["code"]) == (403, "mode_demo")
        r = httpx.post(konsol.url + "/api/console/dev/demo/reset")
        assert (r.status_code, r.json()["detail"]["code"]) == (403, "mode_demo")

    def test_a_card_trip_with_ten_bunches_end_to_end(self, halaman, browser_name, konsol):
        spb = "SPB-CHR" if browser_name == "chromium" else "SPB-FFX"
        masuk(halaman, SUPPORT)
        # The simulation runs until Demo manual is on: no demo strip yet.
        buka_tab(halaman, "grading")
        expect(halaman.locator("#demo-strip")).to_be_hidden()
        buka_setelan(halaman, "dev")
        # The demo console opens Mode dev on Demo, without the Save.
        demo_tab = halaman.locator('#dev-sub button[data-bagian="demo"]')
        expect(demo_tab).to_have_attribute("aria-pressed", "true")
        expect(halaman.locator("#set-demo-manual")).to_be_visible()
        expect(halaman.locator("#set-simpan-bar")).to_be_hidden()
        expect(halaman.locator("#set-nfc-alat")).to_be_hidden()
        halaman.click('#setelan-menu button[data-sub="alur"]')
        expect(halaman.locator("#set-demo-manual")).to_be_hidden()
        # Nothing changed: the bar stays hidden here too (it shows only on a change, 2026-12-11).
        expect(halaman.locator("#set-simpan-bar")).to_be_hidden()
        expect(halaman.locator("#set-alur")).to_be_visible()
        # The pick is remembered: a reload opens Alur truk again.
        halaman.reload()
        buka_tab(halaman, "setelan")
        expect(halaman.locator('#setelan-menu button[data-sub="alur"]')).to_have_attribute("aria-current", "page")
        buka_setelan(halaman, "dev")
        demo_tab.click()
        expect(halaman.locator("#set-demo-manual")).to_be_visible()
        with halaman.expect_navigation():
            halaman.check("#set-demo-manual")
        # The switch reloads the page under the loading veil, lifted once /state is drawn: no
        # simulated data flashes before the server's (2026-12-07).
        halaman.wait_for_load_state("networkidle")
        expect(halaman.locator("#tirai-muat")).to_be_hidden()
        expect(halaman.locator('#tabs button[data-tab="setelan"]')).to_be_visible()
        buka_setelan(halaman, "dev", "demo")
        expect(halaman.locator("#set-demo-manual")).to_be_checked()
        # The card buttons moved to Grading (2026-12-07); Setelan says where they went.
        expect(halaman.locator('[data-t="bantuDemoDiGrading"]')).to_be_visible()
        expect(halaman.locator("#demo-timbang-1")).to_be_hidden()

        # The whole trip on one screen: the strip above the line cards, in the card flow only.
        # The demo keeps the truck screen by default (rule 43), so no strip until it switches.
        buka_tab(halaman, "grading")
        strip = halaman.locator("#demo-strip")
        expect(strip).to_be_hidden()
        _alur(konsol, "nfc")
        expect(strip).to_be_visible(timeout=POLL_MAKS_MS)
        assert halaman.evaluate(
            "() => document.getElementById('demo-strip').getBoundingClientRect().bottom"
            " <= document.getElementById('lines').getBoundingClientRect().top")
        expect(halaman.locator("#demo-timbang-1")).to_have_text(kamus(halaman, "btnDemoTimbang1"))
        expect(halaman.locator("#demo-tap")).to_have_text(kamus(halaman, "btnDemoTap"))

        # Panduan demo: the one modal, five numbered steps, closed by Tutup.
        halaman.click("#demo-panduan")
        panduan = halaman.locator("#demo-panduan-modal")
        expect(panduan).to_be_visible()
        expect(panduan.locator("h2")).to_have_text(kamus(halaman, "panduanDemoJudul"))
        expect(panduan.locator("ol > li")).to_have_count(5)
        halaman.click("#demo-panduan-tutup")
        expect(panduan).to_be_hidden()

        hasil = halaman.locator("#demo-kartu-hasil")
        halaman.fill("#demo-spb", spb)
        halaman.click("#demo-timbang-1")
        expect(hasil).to_contain_text(spb)
        halaman.click("#demo-tap")
        expect(hasil).to_contain_text("line-1")
        # Order guard: weighbridge 1 of the next trip is refused before tap 2, in words.
        halaman.click("#demo-timbang-1")
        expect(halaman.locator("#toasts")).to_contain_text(
            kamus(halaman, "err_demo_trip_berjalan").replace("{spb}", spb))
        # "Di line sekarang": one green column per line, with the SPB.
        kolom = halaman.locator('#truk-di-line .truk-kolom[data-line="line-1"]')
        expect(kolom).to_have_attribute("data-keadaan", "truk")
        expect(kolom.locator(".plat")).to_have_text(spb)

        kartu = halaman.locator('#lines .card[data-line="line-1"]')
        total = kartu.locator('b[data-k="total"]')
        expect(total).to_be_visible()
        awal = int((total.text_content() or "0").replace(".", "") or 0)
        kartu.locator('button[data-aksi="demo-janjang"]').click()
        expect(halaman.locator("#toasts")).to_contain_text(kamus(halaman, "sukDemoJanjang").split("{")[0].strip())
        halaman.wait_for_function(
            "([el, n]) => Number(el.textContent.replace(/\\./g, '')) >= n",
            arg=[total.element_handle(), awal + 10], timeout=JANJANG_MAKS_MS,
        )
        # Photos (2026-12-05): the camera box shows a demo frame, not a black "camera cut" box,
        # and every Demo manual row in the Grading table carries a demo frame as its photo.
        frame = re.compile(r"/demo/frame-[1-5]\.webp")
        expect(kartu.locator(".feed img")).to_have_attribute("src", frame)
        expect(kartu).not_to_have_class(re.compile(r"\bputus\b"))
        foto = halaman.locator('#recent button.foto[data-foto^="/demo/frame-"]')
        # The total updates before the table poll redraws its rows, so wait for the rows too.
        halaman.wait_for_function(
            "() => document.querySelectorAll('#recent button.foto[data-foto^=\"/demo/frame-\"]').length >= 10",
            timeout=JANJANG_MAKS_MS,
        )
        foto.first.click()
        expect(halaman.locator("#foto-modal")).to_be_visible()
        expect(halaman.locator("#foto-besar")).to_have_attribute("src", frame)
        halaman.click("#foto-tutup")

        halaman.click("#demo-tap")
        expect(hasil).to_contain_text("AG01-")
        nomor = (hasil.text_content() or "").split("AG01-", 1)[1].split()[0]
        expect(kolom).to_have_attribute("data-keadaan", "kosong")
        halaman.click("#demo-timbang-2")
        expect(hasil).to_contain_text(f"AG01-{nomor}")

        buka_setelan(halaman, "dev", "demo")
        halaman.click("#demo-reset")
        halaman.click("#konfirmasi-ya")
        expect(halaman.locator("#toasts")).to_contain_text(kamus(halaman, "sukDemoReset"))
        buka_tab(halaman, "grading")
        halaman.click("#demo-timbang-2")
        expect(hasil).to_have_text(kamus(halaman, "demoTimbang2Kosong").replace("{spb}", spb))

        # Back to the truck screen: the strip goes, and the next browser starts from the default.
        _alur(konsol, "autoerp")
        expect(strip).to_be_hidden(timeout=POLL_MAKS_MS)


def _alur(konsol: KonsolUji, flow: str) -> None:
    """The Alur truk switch, through its route (open to a signed-in support account on a demo)."""
    with httpx.Client(base_url=konsol.url, timeout=10) as c:
        c.post("/api/console/login", json={"email": SUPPORT[0], "sandi": SUPPORT[1]}).raise_for_status()
        c.post("/api/console/dev/truck-flow", json={"flow": flow}).raise_for_status()
