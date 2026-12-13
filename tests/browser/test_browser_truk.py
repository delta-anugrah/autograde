"""Truk sub-tab of Timbangan (2026-12-13): a plate typed by the operator becomes a truck in the list."""

from __future__ import annotations

from langkah import OPERATOR, buka_tab, buka_timbangan, kamus, masuk, plat
from playwright.sync_api import expect


def test_a_manual_truck_appears_in_the_list(halaman, browser_name):
    nomor = plat(browser_name, 1001)
    masuk(halaman, OPERATOR)
    buka_tab(halaman, "truk")
    expect(halaman.locator("#daftar")).to_be_disabled()
    halaman.fill("#plat", nomor)
    halaman.click("#daftar")
    expect(halaman.locator("#toasts")).to_contain_text(kamus(halaman, "sukDaftar"))
    expect(halaman.locator("#trucks")).to_contain_text(nomor)


def test_truk_is_a_timbangan_sub_tab_with_a_count_and_a_memory(halaman, browser_name):
    nomor = plat(browser_name, 1002)
    masuk(halaman, OPERATOR)
    expect(halaman.locator('#tabs [data-tab="truk"]')).to_have_count(0)
    buka_tab(halaman, "truk")
    halaman.fill("#plat", nomor)
    halaman.click("#daftar")
    expect(halaman.locator("#trucks")).to_contain_text(nomor)
    # The total shows on the sub-tab, and the scan field of Tiket is not on this part.
    expect(halaman.locator("#truk-jumlah")).to_be_visible()
    assert int(halaman.locator("#truk-jumlah").text_content()) >= 1
    expect(halaman.locator("#scan-otomatis-grup")).to_be_hidden()
    # The browser remembers the part: away and back, still on Truk; a reload too.
    buka_tab(halaman, "grading")
    halaman.click('#tabs [data-tab="timbangan"]')
    expect(halaman.locator('#sec-timbangan [data-timbang-sub="truk"]')).to_be_visible()
    halaman.reload()
    expect(halaman.locator('#sec-timbangan [data-timbang-sub="truk"]')).to_be_visible()
    buka_timbangan(halaman, "tiket")
    expect(halaman.locator('#sec-timbangan [data-timbang-sub="truk"]')).to_be_hidden()
    expect(halaman.locator("#papan-timbang")).to_be_visible()


def test_an_old_truk_tab_in_the_browser_opens_timbangan_truk(halaman):
    masuk(halaman, OPERATOR)
    halaman.evaluate("() => { localStorage.setItem('tab', 'truk'); localStorage.removeItem('subTimbangan'); }")
    halaman.reload()
    expect(halaman.locator('#tabs [data-tab="timbangan"]')).to_have_class("aktif")
    expect(halaman.locator('#sec-timbangan [data-timbang-sub="truk"]')).to_be_visible()
