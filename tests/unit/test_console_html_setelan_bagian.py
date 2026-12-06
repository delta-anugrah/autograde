"""Settings sections as sub-tabs (user 2026-12-07; stacked accordions from 2026-10-08 until then):
a tab with several categories shows a second row of sub-tabs (`.bagian-sub`) and one section at a
time, e.g. Kamera & Conveyor = Conveyor & tampilan, Garis capture, Kotak area deteksi. A tab with
one category shows it with no second row. No `<details>` is left in Setelan; the section picked
in each tab is remembered in this browser."""
from __future__ import annotations

import re

import pytest
from konsol_js import HTML, fungsi

SETELAN = HTML.split('<section id="sec-setelan"', 1)[1].split('<section id="sec-status"', 1)[0]
HARAPAN = {
    "grading": ["grading"],
    "kamera": ["conveyor", "garis", "kotak"],
    "dev": ["mode", "nfc", "ftp", "alur", "demo"],
    "penugasan": ["otomatis"],
    "scanner": ["scanner"],
    "slip": ["slip"],
    "harikerja": ["harikerja"],
}


def _grup(nama: str) -> str:
    awal = SETELAN.index(f'data-setelan-grup="{nama}">')
    ujung = SETELAN.find('data-setelan-grup="', awal + 1)
    for batas in ('<div class="tools lepas"', '<div id="setform-bahaya">'):
        pos = SETELAN.find(batas, awal)
        if pos != -1 and (ujung == -1 or pos < ujung):
            ujung = pos
    return SETELAN[awal:ujung]


@pytest.mark.parametrize(("grup", "bagian"), sorted(HARAPAN.items()))
def test_each_tab_is_a_set_of_named_sections(grup, bagian):
    isi = _grup(grup)
    assert re.findall(r'<div class="setelan-bagian" data-bagian="([\w-]+)"', isi) == bagian


@pytest.mark.parametrize(("grup", "bagian"), sorted(HARAPAN.items()))
def test_several_sections_get_a_sub_tab_row_and_a_lone_one_none(grup, bagian):
    isi = _grup(grup)
    baris = re.search(rf'<div class="sub-tab bagian-sub"[^>]*data-bagian-sub="{grup}"[^>]*>(.*?)</div>', isi, re.S)
    if len(bagian) == 1:
        assert baris is None and "bagian-sub" not in isi
    else:
        assert baris, grup
        assert re.findall(r'<button type="button" data-bagian="([\w-]+)"', baris.group(1)) == bagian


def test_no_accordion_left_in_settings():
    assert "<details" not in SETELAN and "<summary" not in SETELAN
    assert "setelanTerbuka" not in HTML and "setelan-bagian-judul" not in HTML


def test_sections_are_full_width_cards_and_hide():
    aturan = re.search(r"\n  \.setelan-bagian \{([^}]*)\}", HTML).group(1)
    assert "border:1px solid var(--line)" in aturan and "border-radius:var(--r-md)" in aturan
    assert ".setelan-bagian[hidden], #set-simpan-bar[hidden] { display:none; }" in HTML
    assert ".sub-tab button[hidden] { display:none; }" in HTML


def test_one_section_at_a_time_remembered_per_tab():
    js = fungsi("terapkanSubSetelan")
    assert "p.hidden = p.dataset.bagian !== aktif;" in js
    assert 'b.hidden = b.dataset.bagian === "demo" && !modeDemo;' in js
    pilih = fungsi("bagianAktif")
    assert "bagianSetelan[grup]" in pilih and 'grup === "dev" && modeDemo ? "demo"' in pilih
    assert 'baca("bagianSetelan", "{}")' in HTML
    klik = HTML.split('document.querySelectorAll("#sec-setelan [data-bagian-sub]").forEach((bar) => bar.addEventListener("click"', 1)[1]
    klik = klik.split("}));", 1)[0]
    assert 'simpan("bagianSetelan", JSON.stringify(bagianSetelan));' in klik and "terapkanSubSetelan();" in klik


def test_a_refused_value_shows_its_tab_and_section():
    simpan = HTML.split('$("set-simpan").addEventListener("click"', 1)[1].split("\n});", 1)[0]
    assert "tampilkanBagian(tujuan)" in simpan
    js = fungsi("tampilkanBagian")
    assert 'el.closest("[data-setelan-grup]")' in js and 'el.closest(".setelan-bagian[data-bagian]")' in js
    assert "terapkanSubSetelan();" in js
