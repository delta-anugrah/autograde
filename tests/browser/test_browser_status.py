"""Sistem tab (was Status): its sub-tabs (2026-10-05), and the Diagnostics card, where the camera
temperature and camera health a line reports reach the support screen and a line that does not
answer shows no number for them. Also the shared sub-tab width and the Log filter colours."""

from __future__ import annotations

import pytest
from langkah import SUPPORT, buka_sistem, kamus, masuk
from playwright.sync_api import expect


def _baris(halaman, line: str, label: str):
    kartu = halaman.locator(f'#diagnostik-kartu .card[data-line="{line}"]')
    return kartu.locator("dt", has_text=label).locator("xpath=following-sibling::dd[1]")


def test_camera_temperature_on_the_diagnostics_card(halaman):
    masuk(halaman, SUPPORT)
    buka_sistem(halaman, "diagnostik")
    label = kamus(halaman, "thSuhuKamera")
    expect(_baris(halaman, "line-1", label)).to_have_text("47,3 °C")
    # line-3 is offline: its card says unreachable and has no temperature row at all.
    expect(halaman.locator('#diagnostik-kartu .card.tidak-terjangkau[data-line="line-3"]')).to_be_visible()
    expect(halaman.locator('#diagnostik-kartu .card[data-line="line-3"] dt', has_text=label)).to_have_count(0)


def test_diagnostics_groups_start_closed_and_an_opened_one_stays_open(halaman):
    """The cards are redrawn every 5 s; a group the reader opened must not snap shut."""
    masuk(halaman, SUPPORT)
    buka_sistem(halaman, "diagnostik")
    grup = halaman.locator('#diagnostik-kartu .card[data-line="line-1"] details[data-grup="mesin"]')
    expect(grup).not_to_have_attribute("open", "")
    grup.locator("summary").click()
    expect(grup).to_have_attribute("open", "")
    halaman.evaluate("() => muatDiagnostik()")
    expect(grup).to_have_attribute("open", "")
    # Same group on the other card; a group nobody opened stays closed.
    expect(halaman.locator('#diagnostik-kartu .card[data-line="line-2"] details[data-grup="mesin"]')).to_have_attribute("open", "")
    expect(halaman.locator('#diagnostik-kartu .card[data-line="line-1"] details[data-grup="data"]')).not_to_have_attribute("open", "")
    grup.locator("summary").click()
    expect(grup).not_to_have_attribute("open", "")


def test_camera_health_rows_and_the_closed_group_flags_a_problem(halaman):
    """Lost frames are graded on the line; the screen colours the row and flags the group
    header, which stays visible while the group is closed."""
    masuk(halaman, SUPPORT)
    buka_sistem(halaman, "diagnostik")
    grup = halaman.locator('#diagnostik-kartu .card[data-line="line-1"] details[data-grup="kamera"]')
    expect(grup).not_to_have_attribute("open", "")
    expect(grup.locator("summary .tanda-waspada")).to_have_text(kamus(halaman, "diagKameraPerluDicek"))
    grup.locator("summary").click()
    hilang = _baris(halaman, "line-1", kamus(halaman, "thFrameHilang"))
    expect(hilang).to_have_text("12 (0,1%)")
    expect(hilang.locator(".tanda-waspada")).to_have_count(1)
    expect(_baris(halaman, "line-1", kamus(halaman, "thPutusKamera"))).to_have_text("0")


_BAGIAN = ("log", "antrean", "diagnostik", "versi")


def test_sistem_sub_tabs_show_one_section_and_remember_it(halaman):
    """Sub-tabs since 2026-10-05: one section visible at a time, the choice kept on reload."""
    masuk(halaman, SUPPORT)
    for sub in _BAGIAN:
        buka_sistem(halaman, sub)
        for lain in _BAGIAN:
            if lain != sub:
                expect(halaman.locator(f'#sec-sistem [data-sistem-sub="{lain}"]')).to_be_hidden()
    halaman.reload()
    expect(halaman.locator("#keluar")).to_be_visible()
    expect(halaman.locator("#sec-sistem")).to_be_visible()
    terakhir = _BAGIAN[-1]
    expect(halaman.locator(f'#sistem-sub button[data-sub="{terakhir}"]')).to_have_attribute("aria-pressed", "true")
    expect(halaman.locator(f'#sec-sistem [data-sistem-sub="{terakhir}"]')).to_be_visible()
    expect(halaman.locator('#sec-sistem [data-sistem-sub="log"]')).to_be_hidden()


def test_training_queue_not_configured_says_so(halaman):
    """The test console has no TRAINING_INBOX_BUCKET: the sub-tab says so instead of zeros."""
    masuk(halaman, SUPPORT)
    buka_sistem(halaman, "antrean")
    expect(halaman.locator("#training-nonaktif")).to_be_visible()
    expect(halaman.locator("#training-nonaktif")).to_have_text(kamus(halaman, "trainingNonaktif"))
    expect(halaman.locator("#training-baris tr")).to_have_count(0)


def test_training_queue_rows_are_worded_never_raw(halaman):
    """A failed upload reads as a sentence from its kind; the raw R2 error stays in the Log tab."""
    jawaban = {"aktif": True, "pending": 4, "gagal": 1, "terakhir_terkirim": None, "items": [
        {"kind": "line-2", "key": "ev-0001", "error_kind": "tak_terjangkau", "attempts": 3,
         "next_attempt_at": 0, "last_error": "Could not connect to the endpoint URL"}]}
    halaman.route("**/api/console/dev/antrean/training", lambda route: route.fulfill(json=jawaban))
    masuk(halaman, SUPPORT)
    buka_sistem(halaman, "antrean")
    expect(halaman.locator("#training-nonaktif")).to_be_hidden()
    expect(halaman.locator("#training-ringkas")).to_contain_text("4")
    baris = halaman.locator("#training-baris tr")
    expect(baris).to_have_count(1)
    expect(baris).to_contain_text("ev-0001")
    expect(baris).to_contain_text(kamus(halaman, "antreanSebab_tak_terjangkau").replace("{tujuan}", "R2"))
    expect(baris).not_to_contain_text("endpoint")


def test_line_queue_card_keeps_its_button_and_sentence_inside_at_1400(halaman):
    """A 2 x 2 card is about 650 px: the Keadaan sentence wraps (not cut) and the per-line Kirim Ulang
    stays inside the card box instead of sitting past the edge."""
    line = {"terjangkau": True, "aktif": True, "menunggu": 12, "tertua_at": 1700000000, "tersambung": True,
            "ditolak": 3, "ditolak_at": 1700000100, "galat": "x", "galat_at": 1700000200, "lama_tertinggal": False}
    halaman.route("**/api/console/dev/antrean/line",
                  lambda route: route.fulfill(json={"lines": {"line-1": line, "line-2": line, "line-3": line}}))
    halaman.set_viewport_size({"width": 1400, "height": 900})
    masuk(halaman, SUPPORT)
    buka_sistem(halaman, "antrean")
    tombol = halaman.locator("[data-kirim-ulang-line]").first
    expect(tombol).to_be_visible()
    kartu = halaman.locator("#antrean-line-baris").locator("xpath=ancestor::div[contains(@class,'antrean-kartu')]").bounding_box()
    kotak = tombol.bounding_box()
    assert kotak["x"] + kotak["width"] <= kartu["x"] + kartu["width"] + 1, (kotak, kartu)
    grid = halaman.locator("#sec-sistem .antrean-grid").bounding_box()
    assert kartu["width"] >= grid["width"] - 1, (kartu, grid)  # spans the row (owner 2026-12-14)
    sel = halaman.locator("#antrean-line-baris tr").first.locator("td").nth(3)
    assert sel.evaluate("(el) => el.scrollWidth <= el.clientWidth + 1"), "Keadaan sentence is cut"


def test_sub_tab_bars_span_their_panel(halaman):
    """User 2026-10-05: every sub-tab bar spans the full width. Since the tabs moved to a left
    rail (2026-10-07) that width is the open panel's content box."""
    halaman.set_viewport_size({"width": 1600, "height": 1000})
    masuk(halaman, SUPPORT)
    for tab, bar in (("sistem", "#sistem-sub"), ("rekap", ".riwayat-tampilan")):
        halaman.click(f'#tabs [data-tab="{tab}"]')
        expect(halaman.locator(bar)).to_be_visible()
        isi = halaman.locator(f"#sec-{tab}").evaluate(
            "(el) => { const r = el.getBoundingClientRect(), s = getComputedStyle(el);"
            " return [r.left + parseFloat(s.paddingLeft) + parseFloat(s.borderLeftWidth),"
            " r.right - parseFloat(s.paddingRight) - parseFloat(s.borderRightWidth)]; }")
        kotak = halaman.locator(bar).bounding_box()
        assert abs(kotak["x"] - isi[0]) <= 1, (tab, kotak, isi)
        assert abs(kotak["x"] + kotak["width"] - isi[1]) <= 1, (tab, kotak, isi)


@pytest.mark.parametrize("lebar", [1280, 1600, 1920])
def test_settings_side_menu_sits_left_of_the_form_with_all_nine_items(halaman, lebar):
    """2026-12-11: the nine Settings items (Akun since 2026-12-13) are a left column (Danger Zone last), never a row."""
    halaman.set_viewport_size({"width": lebar, "height": 1000})
    masuk(halaman, SUPPORT)
    halaman.click('#tabs [data-tab="setelan"]')
    tombol = halaman.locator("#setelan-menu button[data-sub]")
    expect(tombol).to_have_count(9)
    expect(tombol.last).to_have_class("bahaya")
    kiri = {round(tombol.nth(i).bounding_box()["x"]) for i in range(9)}
    assert len(kiri) == 1, (lebar, kiri)
    menu = halaman.locator("#setelan-menu").bounding_box()
    isi = halaman.locator(".setelan-kanan").bounding_box()
    assert menu["x"] + menu["width"] <= isi["x"], (lebar, menu, isi)


def test_log_filters_are_outlined_in_their_colour_when_chosen(halaman):
    """User 2026-10-05: outlined, never filled, each in its level's colour, no tick."""
    masuk(halaman, SUPPORT)
    buka_sistem(halaman, "log")
    warna = halaman.evaluate("""() => { const s = getComputedStyle(document.documentElement);
      const v = (n) => { const el = document.createElement('i'); el.style.color = s.getPropertyValue(n);
        document.body.append(el); const c = getComputedStyle(el).color; el.remove(); return c; };
      return {"": v('--fg'), WARNING: v('--warn'), ERROR: v('--rej')}; }""")
    for dipilih in ("WARNING", "ERROR", ""):
        halaman.click(f'#log-level button[data-nilai="{dipilih}"]')
        expect(halaman.locator(f'#log-level button[data-nilai="{dipilih}"]')).to_have_attribute("aria-pressed", "true")
        for nilai, rgb in warna.items():
            tombol = halaman.locator(f'#log-level button[data-nilai="{nilai}"]')
            assert tombol.evaluate("(el) => el.getBoundingClientRect().width < 12 * parseFloat(getComputedStyle(document.documentElement).fontSize)")
            expect(tombol).to_have_css("background-color", "rgba(0, 0, 0, 0)")
            expect(tombol).to_have_css("border-top-color", rgb)
            expect(tombol).to_have_css("color", rgb)
            assert tombol.evaluate("(el) => getComputedStyle(el, '::before').content") in ("none", "normal")


def test_top_bar_buttons_show_a_tooltip_on_hover(halaman):
    """One tooltip component (2026-10-05): the sentence follows the language and shows on hover."""
    masuk(halaman, SUPPORT)
    tombol = halaman.locator("#segarkan")
    expect(tombol).to_have_attribute("data-tip", kamus(halaman, "tipSegarkan"))
    isi = "(el) => getComputedStyle(el, '::after').content"
    assert tombol.evaluate(isi) in ("none", "normal"), "nothing drawn before the hover"
    tombol.hover()
    halaman.wait_for_function("() => { const g = getComputedStyle(document.querySelector('#segarkan'), '::after');"
                              " return g.content.includes(document.querySelector('#segarkan').dataset.tip) && g.opacity === '1'; }")
    halaman.click("#bahasa")
    expect(halaman.locator("#keluar")).to_have_attribute("data-tip", kamus(halaman, "tipKeluar"))
