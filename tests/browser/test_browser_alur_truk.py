"""Truck flow switch (rule 43) and the line card border by state (2026-12-05), on the real screen.

A console of its own (a saved flow or reader must not leak into the session console), automatic
assignment off. line-1 and line-2 answer, line-3 is a port nobody listens on (OFFLINE).
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import httpx
import pytest
from harness import KonsolUji
from langkah import SUPPORT, buka_menu_line, buka_setelan, buka_tab, kamus, masuk, plat
from playwright.sync_api import Page, expect

# The 2 s poll plus a slow CI runner.
POLL_MAKS_MS = 10_000

# Which `--tepi-*` colour the card's border resolves to: "truk", "kosong" or "galat".
_WARNA_TEPI = """(kode) => {
  const kartu = document.querySelector(`#lines .card[data-line="${kode}"]`);
  if (!kartu) return null;
  const uji = document.createElement("div");
  uji.style.borderTopStyle = "solid";
  document.body.append(uji);
  let nama = null;
  for (const n of ["truk", "kosong", "galat"]) {
    uji.style.borderTopColor = `var(--tepi-${n})`;
    if (getComputedStyle(uji).borderTopColor === getComputedStyle(kartu).borderTopColor) nama = n;
  }
  uji.remove();
  return nama;
}"""


def _tunggu_tepi(halaman: Page, kode: str, warna: str) -> None:
    halaman.wait_for_function(
        f"([kode, warna]) => ({_WARNA_TEPI})(kode) === warna", arg=[kode, warna], timeout=POLL_MAKS_MS
    )


@contextmanager
def _klien(konsol: KonsolUji) -> Iterator[httpx.Client]:
    with httpx.Client(base_url=konsol.url, timeout=10) as c:
        c.post("/api/console/login", json={"email": SUPPORT[0], "sandi": SUPPORT[1]}).raise_for_status()
        yield c


class TestAlurTruk:
    @pytest.fixture(scope="class")
    def konsol(self, tmp_path_factory: pytest.TempPathFactory, lines: dict[str, Any]) -> Iterator[KonsolUji]:
        k = KonsolUji(
            tmp_path_factory.mktemp("konsol-alur"),
            port_line=(lines["line-1"].port, lines["line-2"].port, lines["port-line-3"]),
        )
        k.seed(hari=1)
        k.mulai()
        try:
            with _klien(k) as c:
                c.post("/api/console/dev/auto-assign",
                       json={"aktif": False, "lines": ["line-1", "line-2", "line-3"]}).raise_for_status()
            yield k
        finally:
            k.berhenti()

    @pytest.fixture
    def bersih(self, konsol: KonsolUji) -> Iterator[None]:
        """The PC default flow and the reader off, line-1 free, before and after (one console
        serves both browsers)."""

        def bereskan() -> None:
            with _klien(konsol) as c:
                c.post("/api/console/dev/truck-flow/use-default").raise_for_status()
                c.post("/api/console/dev/nfc-settings/use-env", json={"field": "reader"}).raise_for_status()
                c.post("/api/console/lines/line-1/release-truck").raise_for_status()

        bereskan()
        yield
        bereskan()

    def test_border_follows_the_line_state_live(self, halaman, konsol, bersih, browser_name):
        masuk(halaman, SUPPORT)
        # line-3 has no line behind it: OFFLINE in words, red border.
        _tunggu_tepi(halaman, "line-3", "galat")
        expect(halaman.locator('#lines .card[data-line="line-3"] .sinyal .off')).to_be_visible()
        _tunggu_tepi(halaman, "line-1", "kosong")
        _tunggu_tepi(halaman, "line-2", "kosong")
        # The yellow border says why in words (2026-12-07); the red card keeps its own message.
        pita = halaman.locator('#lines .card[data-line="line-1"] .pita-kosong')
        expect(pita).to_be_visible()
        # Both sentences are in the strip; CSS shows the one of the flow in force.
        expect(pita.locator(".alur-autoerp")).to_have_text(kamus(halaman, "lineKosongAutoerp"))
        expect(pita.locator(".alur-autoerp")).to_be_visible()
        expect(pita.locator(".alur-nfc")).to_be_hidden()
        expect(halaman.locator('#lines .card[data-line="line-3"] .pita-kosong')).to_be_hidden()
        # "Di line sekarang" (2026-12-07): one column per line, in the same colours as the cards.
        kolom = halaman.locator("#truk-di-line .truk-kolom")
        expect(kolom).to_have_count(3)
        expect(kolom.nth(0)).to_have_attribute("data-keadaan", "kosong", timeout=POLL_MAKS_MS)
        expect(halaman.locator('#truk-di-line .truk-kolom[data-line="line-3"]')).to_have_attribute(
            "data-keadaan", "galat", timeout=POLL_MAKS_MS)
        expect(kolom.nth(0).locator(".alur-autoerp")).to_have_text(kamus(halaman, "trukDiLineSaranAutoerp"))
        expect(kolom.nth(0).locator(".alur-nfc")).to_be_hidden()

        # A truck put on line-1 elsewhere turns its border green within one poll, no redraw.
        nomor = plat(browser_name, 7301)
        with _klien(konsol) as c:
            truk = c.post("/api/console/trucks", json={"plate_number": nomor})
            truk.raise_for_status()
            c.post("/api/console/lines/line-1/assign-truck", json={"truck_id": truk.json()["id"]}).raise_for_status()
        _tunggu_tepi(halaman, "line-1", "truk")
        _tunggu_tepi(halaman, "line-2", "kosong")
        expect(pita).to_be_hidden()
        satu = halaman.locator('#truk-di-line .truk-kolom[data-line="line-1"]')
        expect(satu).to_have_attribute("data-keadaan", "truk", timeout=POLL_MAKS_MS)
        expect(satu.locator(".plat")).to_have_text(nomor)
        with _klien(konsol) as c:
            c.post("/api/console/lines/line-1/release-truck").raise_for_status()
        _tunggu_tepi(halaman, "line-1", "kosong")
        expect(pita).to_be_visible()
        expect(satu).to_have_attribute("data-keadaan", "kosong", timeout=POLL_MAKS_MS)

    def test_support_switches_to_the_card_flow_and_back(self, halaman, bersih):
        masuk(halaman, SUPPORT)
        truk_tab = halaman.locator('#tabs button[data-tab="truk"]')
        timbang_tab = halaman.locator('#tabs button[data-tab="timbangan"]')
        expect(truk_tab).to_be_visible()
        expect(halaman.locator("#timbang")).to_be_visible()
        # An open Timbangan tab falls back to Grading once the flow is the card.
        buka_tab(halaman, "timbangan")

        setelan_sub = halaman.locator("#setelan-sub")

        buka_setelan(halaman, "dev", "alur")
        expect(setelan_sub.locator('button[data-sub="penugasan"]')).to_be_visible()
        sumber = halaman.locator("#set-alur-sumber")
        expect(sumber).to_have_text(kamus(halaman, "setelanDariEnv"))
        expect(halaman.locator("#set-alur")).to_have_attribute("data-nilai", "autoerp")
        halaman.click("#set-alur .pilih-tombol")
        halaman.click('#set-alur [role="option"][data-nilai="nfc"]')
        # One Save for the tab (2026-12-07).
        halaman.click("#set-simpan")
        # Asked first: Batal changes nothing, Pindah saves.
        expect(halaman.locator("#konfirmasi-judul")).to_have_text(kamus(halaman, "konfirmasiAlurNfcJudul"))
        halaman.click("#konfirmasi-tidak")
        expect(truk_tab).to_be_visible()
        expect(sumber).to_have_text(kamus(halaman, "setelanDariEnv"))
        halaman.click("#set-simpan")
        halaman.click("#konfirmasi-ya")
        expect(halaman.locator("#toasts")).to_contain_text(kamus(halaman, "setelanTersimpanLokal"))
        expect(halaman.locator("#tirai-muat")).to_be_hidden()
        expect(sumber).to_contain_text(kamus(halaman, "setelanDariKonsol"))

        expect(truk_tab).to_be_hidden()
        expect(timbang_tab).to_be_hidden()
        # The AutoERP-only Setelan tabs and status go too (2026-12-07).
        # Still on Setelan, so a hidden button here is the flow's doing, not a hidden tab.
        expect(setelan_sub.locator('button[data-sub="grading"]')).to_be_visible()
        expect(setelan_sub.locator('button[data-sub="penugasan"]')).to_be_hidden()
        expect(setelan_sub.locator('button[data-sub="scanner"]')).to_be_hidden()
        expect(halaman.locator("#sinkron-erp")).to_have_css("display", "none")
        buka_tab(halaman, "grading")
        pita = halaman.locator('#lines .card[data-line="line-1"] .pita-kosong')
        expect(pita.locator(".alur-nfc")).to_have_text(kamus(halaman, "lineKosongNfc"))
        expect(pita.locator(".alur-nfc")).to_be_visible()
        expect(pita.locator(".alur-autoerp")).to_be_hidden()
        expect(halaman.locator("#timbang")).to_be_hidden()
        expect(halaman.locator("#antrean-bongkar")).to_be_hidden()
        expect(halaman.locator("#truk-di-line")).to_be_visible()
        # One column per line (2026-12-07): yellow, with the card flow's hint only.
        kolom = halaman.locator('#truk-di-line .truk-kolom[data-line="line-1"]')
        expect(kolom).to_have_attribute("data-keadaan", "kosong")
        expect(kolom.locator(".alur-nfc")).to_have_text(kamus(halaman, "trukDiLineSaranNfc"))
        expect(kolom.locator(".alur-nfc")).to_be_visible()
        expect(kolom.locator(".alur-autoerp")).to_be_hidden()
        # Not a demo console: no demo strip.
        expect(halaman.locator("#demo-strip")).to_be_hidden()
        kartu = halaman.locator('#lines .card[data-line="line-1"]')
        buka_menu_line(kartu)
        expect(kartu.locator(".assign .pilih")).to_be_hidden()
        expect(kartu.locator('button[data-aksi="tugaskan"]')).to_be_hidden()
        expect(kartu.locator('button[data-aksi="lepas"]')).to_be_visible()
        expect(kartu.locator('.ord button[data-aksi="geser"]').first).to_be_visible()
        # No ugly gap: the two cards left share the top row.
        lebar = halaman.evaluate("""() => {
          const t = document.getElementById("tally").getBoundingClientRect();
          const kartu = [...document.querySelectorAll("#tally > .ringkas")].filter((k) => k.offsetParent);
          const kanan = Math.max(...kartu.map((k) => k.getBoundingClientRect().right));
          return [kartu.length, Math.round(t.right - kanan)];
        }""")
        assert lebar[0] == 2 and lebar[1] <= 2, lebar

        # "Pakai bawaan PC": the reader is off on this PC, so the AutoERP flow comes back.
        buka_setelan(halaman, "dev", "alur")
        halaman.click("#set-alur-bawaan")
        expect(halaman.locator("#toasts")).to_contain_text(kamus(halaman, "alurPakaiBawaan"))
        expect(sumber).to_have_text(kamus(halaman, "setelanDariEnv"))
        expect(truk_tab).to_be_visible()
        expect(timbang_tab).to_be_visible()
        expect(setelan_sub.locator('button[data-sub="penugasan"]')).to_be_visible()

    def test_a_pc_with_a_card_reader_defaults_to_the_card_flow(self, halaman, konsol, bersih):
        masuk(halaman, SUPPORT)
        expect(halaman.locator('#tabs button[data-tab="truk"]')).to_be_visible()
        with _klien(konsol) as c:
            c.post("/api/console/dev/nfc-settings", json={"reader": "dummy"}).raise_for_status()
        # Every open screen follows within one poll, the Kartu NFC tab included.
        expect(halaman.locator('#tabs button[data-tab="truk"]')).to_be_hidden(timeout=POLL_MAKS_MS)
        halaman.reload()
        expect(halaman.locator('#tabs button[data-tab="kartu"]')).to_be_visible(timeout=POLL_MAKS_MS)
        expect(halaman.locator('#tabs button[data-tab="timbangan"]')).to_be_hidden()

    def test_an_operator_cannot_change_the_flow(self, konsol):
        from langkah import OPERATOR

        with httpx.Client(base_url=konsol.url, timeout=10) as c:
            c.post("/api/console/login", json={"email": OPERATOR[0], "sandi": OPERATOR[1]}).raise_for_status()
            r = c.post("/api/console/dev/truck-flow", json={"flow": "nfc"})
        assert (r.status_code, r.json()["detail"]["code"]) == (403, "bukan_support")
