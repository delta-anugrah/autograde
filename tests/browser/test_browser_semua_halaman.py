"""Checks that hold on every tab. The `halaman` guard already fails a script error or a
request beyond this machine, so opening each tab as support is itself the test."""

from __future__ import annotations

import re

import pytest
from langkah import SUPPORT, buka_setelan, buka_sistem, buka_tab, buka_timbangan, masuk
from playwright.sync_api import expect

TABS = ("grading", "timbangan", "rekap", "sistem", "setelan")

# The five screens that were the Line tab until 2026-12-12: (item, tab) in Setelan, and their panel.
SETELAN_DARI_LINE = (("deteksi", "model", "model-deteksi"), ("kamera", "sumber", "sumber-kamera"),
                     ("kamera", "setelan-kamera", "setelan-kamera"), ("dev", "plc", "plc"), ("dev", "rekam", "rekam"))

# A KAMUS key looks like code (`err_bukan_plat`, `sukScan`); a sentence never does.
_KUNCI_TERLIHAT = """() => {
  const teks = document.body.innerText;
  return Object.keys(KAMUS[bahasa])
    .filter((k) => /_|[a-z][A-Z]/.test(k))
    .filter((k) => new RegExp(`(^|\\\\W)${k}(\\\\W|$)`).test(teks));
}"""


_MUAT_TAB = "(tab) => MUAT_TAB[tab] ? MUAT_TAB[tab]() : null"


def _plc_tanpa_plc(halaman) -> None:
    """The fake lines have no PLC, so their answer is a 502 the page guard would flag; the PLC tab
    is opened here for its layout, not for the PLC."""
    halaman.route(re.compile(r".*/api/console/dev/plc/line-[0-9]+$"),
                  lambda route: route.fulfill(json={"enabled": False}))


def test_every_tab_opens_for_support(halaman):
    masuk(halaman, SUPPORT)
    for tab in TABS:
        buka_tab(halaman, tab)
    for sub in ("truk", "tiket"):
        buka_timbangan(halaman, sub)


@pytest.mark.parametrize("bahasa", ["id", "en"])
def test_no_raw_key_on_any_tab(halaman, bahasa):
    masuk(halaman, SUPPORT)
    if bahasa == "en":
        halaman.click("#bahasa")
        expect(halaman.locator("#bahasa")).to_have_text("ID")
    for tab in TABS:
        buka_tab(halaman, tab)
        assert halaman.evaluate(_KUNCI_TERLIHAT) == [], f"raw KAMUS key on tab {tab} ({bahasa})"
    buka_timbangan(halaman, "truk")
    assert halaman.evaluate(_KUNCI_TERLIHAT) == [], f"raw KAMUS key on Timbangan/truk ({bahasa})"
    buka_setelan(halaman, "akun")
    assert halaman.evaluate(_KUNCI_TERLIHAT) == [], f"raw KAMUS key on Setelan/akun ({bahasa})"


@pytest.mark.parametrize("bahasa", ["id", "en"])
def test_former_line_screens_open_in_setelan_without_raw_keys(halaman, bahasa):
    _plc_tanpa_plc(halaman)
    masuk(halaman, SUPPORT)
    if bahasa == "en":
        halaman.click("#bahasa")
        expect(halaman.locator("#bahasa")).to_have_text("ID")
    for item, tab, panel in SETELAN_DARI_LINE:
        buka_setelan(halaman, item, tab)
        expect(halaman.locator(f"#sub-{panel}")).to_be_visible()
        assert halaman.evaluate(_KUNCI_TERLIHAT) == [], f"raw KAMUS key on {item}/{tab} ({bahasa})"


def test_a_narrow_screen_never_scrolls_sideways(halaman):
    halaman.set_viewport_size({"width": 1024, "height": 768})
    _plc_tanpa_plc(halaman)
    masuk(halaman, SUPPORT)
    for tab in TABS:
        buka_tab(halaman, tab)
        # Measure the tab with its data: a tab's table is drawn after its fetch returns, and a
        # measurement taken before that passed on a fast laptop and failed on the CI runner.
        # Awaiting the screen's own loader (`MUAT_TAB`) is the one wait that fits every tab.
        halaman.evaluate(_MUAT_TAB, tab)
        lebar = halaman.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]")
        assert lebar[0] <= lebar[1], f"tab {tab} is {lebar[0]} px wide on a {lebar[1]} px screen"
    for item, tab, _panel in (*SETELAN_DARI_LINE, ("akun", None, None)):
        buka_setelan(halaman, item, tab)
        lebar = halaman.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]")
        assert lebar[0] <= lebar[1], f"Setelan {item}/{tab} is {lebar[0]} px wide on a {lebar[1]} px screen"
    buka_timbangan(halaman, "truk")
    lebar = halaman.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]")
    assert lebar[0] <= lebar[1], f"Timbangan truk is {lebar[0]} px wide on a {lebar[1]} px screen"
    # Sistem shows one section at a time (since 2026-10-05 as Status): each of them is measured too.
    buka_tab(halaman, "sistem")
    halaman.evaluate(_MUAT_TAB, "sistem")
    for sub in ("log", "antrean", "diagnostik", "versi"):
        buka_sistem(halaman, sub)
        lebar = halaman.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]")
        assert lebar[0] <= lebar[1], f"Sistem {sub} is {lebar[0]} px wide on a {lebar[1]} px screen"
