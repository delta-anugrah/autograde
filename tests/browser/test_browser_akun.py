"""Akun tab: support adds a local operator account, and that account can sign in."""

from __future__ import annotations

import re

import pytest
from langkah import SUPPORT, buka_setelan, kamus, keluar, masuk
from playwright.sync_api import expect

SANDI = "sandiuji123"  # PASSWORD_MIN_LENGTH is 8


def test_a_new_account_can_sign_in(halaman, browser_name):
    email = f"uji-{browser_name}@pks.test"
    masuk(halaman, SUPPORT)
    buka_setelan(halaman, "akun")
    halaman.click("#akun-tambah-buka")
    halaman.fill("#akun-nama", "Uji Browser")
    halaman.fill("#akun-email", email)
    # The role is the console's own dropdown (batch 5.6), not the OS picker: support, then back.
    peran = halaman.locator("#akun-role")
    peran.locator(".pilih-tombol").click()
    peran.locator('[role="option"][data-nilai="support"]').click()
    expect(peran).to_have_attribute("data-nilai", "support")
    peran.locator(".pilih-tombol").click()
    peran.locator('[role="option"][data-nilai="operator"]').click()
    expect(peran).to_have_attribute("data-nilai", "operator")
    halaman.fill("#akun-sandi", SANDI)
    halaman.fill("#akun-sandi-ulang", SANDI)
    halaman.click("#akun-tambah-simpan")
    expect(halaman.locator("#toasts")).to_contain_text(kamus(halaman, "akunDibuat").replace("{email}", email))
    expect(halaman.locator("#akun-baris")).to_contain_text(email)
    # Matikan is the red danger button (user 2026-10-03), the same colours as every Batal.
    matikan = halaman.locator("#akun-baris tr", has_text=email).locator('button[data-akun-aksi="status"]')
    expect(matikan).to_have_text(kamus(halaman, "akunMatikan"))
    expect(matikan).to_have_class(re.compile(r"\bbahaya\b"))
    warna = "(el) => [getComputedStyle(el).color, getComputedStyle(el).backgroundColor]"
    assert matikan.evaluate(warna) == halaman.locator("#keluar").evaluate(warna)

    keluar(halaman)
    masuk(halaman, (email, SANDI))


@pytest.mark.parametrize(
    ("tab", "sub_line", "item", "terlihat"),
    [("line", "plc", "dev", "#sub-plc"), ("akun", None, "akun", "#akun-tambah-buka")],
)
def test_old_remembered_tab_opens_its_setelan_screen(halaman, tab, sub_line, item, terlihat):
    """A browser that last had the old Line or Akun tab open lands on the Setelan screen that holds
    it now (2026-12-12), after the sign-in."""
    halaman.evaluate(
        "([t, s]) => { localStorage.setItem('tab', t); if (s) localStorage.setItem('subLine', s); }",
        [tab, sub_line],
    )
    # The fake lines have no PLC (their 502 would trip the page guard): this is about the layout.
    halaman.route(re.compile(r".*/api/console/dev/plc/line-[0-9]+$"),
                  lambda route: route.fulfill(json={"enabled": False}))
    halaman.reload()
    masuk(halaman, SUPPORT)
    expect(halaman.locator("#sec-setelan")).to_be_visible()
    expect(halaman.locator(f'#setelan-menu button[data-sub="{item}"]')).to_have_attribute("aria-current", "page")
    expect(halaman.locator(terlihat)).to_be_visible()


def test_akun_info_shows_the_password_note_and_hides_it_again(halaman):
    """PR 5: the long password note sits behind Info, and Info exists on the Akun item only.
    (Kartu NFC's Info is not browser-tested: that tab needs a console with NFC_READER, and the
    toggle is the same code; the unit test covers its markup.)"""
    masuk(halaman, SUPPORT)
    buka_setelan(halaman, "deteksi")
    expect(halaman.locator("#info-akun-tombol")).to_be_hidden()
    buka_setelan(halaman, "akun")
    info, isi = halaman.locator("#info-akun-tombol"), halaman.locator("#info-akun")
    expect(isi).to_be_hidden()
    info.click()
    expect(info).to_have_attribute("aria-expanded", "true")
    expect(isi).to_be_visible()
    expect(isi).to_contain_text(kamus(halaman, "akunCatatanSandi"))
    info.click()
    expect(isi).to_be_hidden()
