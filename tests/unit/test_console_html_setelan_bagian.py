"""Settings sections as sub-tabs (user 2026-12-07; stacked accordions from 2026-10-08 until then):
a tab with several categories shows a second row of sub-tabs (`.bagian-sub`) and one section at a
time, e.g. Kamera & Conveyor = Conveyor & tampilan, Garis capture, Kotak area deteksi. A tab with
one category shows it with no second row. No `<details>` is left in Setelan; the section picked
in each tab is remembered in this browser."""
from __future__ import annotations

import json
import re

import pytest
from konsol_js import HTML, NODE, fungsi, jalankan

SETELAN = HTML.split('<section id="sec-setelan"', 1)[1].split('<section id="sec-sistem"', 1)[0]
HARAPAN = {
    "deteksi": ["ambang", "garis", "model"],
    "kamera": ["sumber", "setelan-kamera", "tampilan"],
    "dev": ["mode", "plc", "rekam", "demo"],
    "nfc": ["nfc", "ftp"],
    "alur": ["alur"],
    "truk": ["otomatis"],
    "harian": ["slip"],
}


def _grup(nama: str) -> str:
    awal = SETELAN.index(f'data-setelan-grup="{nama}">')
    ujung = SETELAN.find('data-setelan-grup="', awal + 1)
    # (`tools lepas` also sits inside three moved Line screens, so the bar is the end mark.)
    for batas in ('<div id="set-simpan-bar"', '<div id="setform-bahaya">'):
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


def test_truk_and_harian_are_two_forms_each_with_no_sub_tab_row():
    for grup, form in (("truk", "setform-scanner"), ("harian", "setform-harikerja")):
        isi = SETELAN.split(f'id="{form}"', 1)[1].split('<div class="tools lepas">', 1)[0]
        assert f'data-setelan-grup="{grup}"' in isi and "bagian-sub" not in isi, form


def test_no_accordion_left_in_settings():
    # The one allowed disclosure is the "Lihat token" list of the number format (not a section accordion).
    sisa = SETELAN.replace('<details class="token"><summary data-t="lihatToken">', "")
    # ... and the recording size box of Rekam Video, moved intact from the old Line tab (2026-12-12).
    sisa = re.sub(r'<details class="setelan-grup" data-rekam-grup="setelan">\s*<summary data-t="rekamSetelanJudul">', "", sisa)
    assert "<details" not in sisa and "<summary" not in sisa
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
    assert "if (ditolak[0]) tampilkanBagian(ditolak[0]);" in simpan
    js = fungsi("tampilkanBagian")
    assert 'el.closest("[data-setelan-grup]")' in js and 'el.closest(".setelan-bagian[data-bagian]")' in js
    assert "terapkanSubSetelan();" in js


# ── Side menu replaces the `#setelan-sub` bar (2026-12-11) ────────────────────

SUB_MENU = ["deteksi", "kamera", "truk", "harian", "akun", "dev", "nfc", "alur", "bahaya"]


def _menu() -> str:
    return re.search(r'<nav id="setelan-menu" class="setelan-menu"[^>]*>(.*?)</nav>', SETELAN, re.S).group(1)


def test_side_menu_lists_items_in_order():
    menu = _menu()
    tombol = re.findall(r'<button type="button"([^>]*)>', menu)
    assert [re.search(r'data-sub="(\w+)"', t).group(1) for t in tombol] == SUB_MENU
    assert re.findall(r"<h4[^>]*>", menu).__len__() == 2
    assert 'class="bahaya"' in tombol[-1] and all("bahaya" not in t for t in tombol[:-1])
    assert menu.index('class="pisah"') < menu.index('data-sub="bahaya"')
    assert re.findall(r'SUB_SETELAN = \[(.*?)\];', HTML)[0].replace('"', "").replace(" ", "").split(",") == SUB_MENU
    assert 'id="setelan-sub"' not in HTML


def test_old_setelan_names_map_forward():
    if NODE is None:
        pytest.skip("node tidak ada")
    tambahan = "\n".join(re.search(rf"^const {n} = .*?;$", HTML, re.S | re.M).group(0)
                         for n in ("SUB_SETELAN", "SUB_SETELAN_LAMA"))
    nama = ["scanner", "grading", "slip", "penugasan", "harikerja", "kamera", "dev", "ngawur"]
    kode = "(" + json.dumps(nama) + ").map(subDariSimpanan)"
    assert jalankan(["subDariSimpanan"], kode, tambahan=tambahan) == [
        "truk", "deteksi", "harian", "truk", "harian", "kamera", "dev", "deteksi"]


def test_old_section_choices_map_forward():
    if NODE is None:
        pytest.skip("node tidak ada")
    kode = ('[{kamera:"kotak"}, {kamera:"sumber", dev:"ftp"}, {dev:"plc"}, {kamera:"garis", dev:"alur"}]'
            ".map(bagianDariSimpanan)")
    assert jalankan(["bagianDariSimpanan"], kode) == [
        {"deteksi": "garis"}, {"kamera": "sumber"}, {"dev": "plc"}, {"deteksi": "garis"}]


def test_nfc_flow_hides_truk_item():
    aturan = HTML[HTML.index('body[data-alur="nfc"] :is('):]
    aturan = aturan[: aturan.index("}")]
    assert '#setelan-menu button[data-sub="truk"]' in aturan and "display:none !important" in aturan
    assert 'SUB_ALUR_AUTOERP = ["truk"]' in HTML


def test_remembered_kamera_garis_or_kotak_opens_deteksi():
    if NODE is None:
        pytest.skip("node tidak ada")
    kode = ('[["kamera", {kamera:"garis"}], ["kamera", {kamera:"kotak"}], ["kamera", {kamera:"conveyor"}],'
            ' ["kamera", {}], ["truk", {kamera:"garis"}]].map(([s, p]) => subDariSimpananLama(s, p))')
    assert jalankan(["subDariSimpananLama"], kode) == ["deteksi", "deteksi", "kamera", "kamera", "truk"]
    assert "subSetelan = subDariSimpananLama(subSetelan, simpanan);" in HTML
