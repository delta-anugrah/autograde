"""Invarian HTML layar Setelan dan Versi — dijaga sebagai teks, seperti tetangganya.

Konsol tidak punya test runner JS, jadi yang bisa dijaga di CI adalah bahwa
elemen, kelas, dan kunci i18n yang dipakai skrip benar-benar ada di berkas yang
sama. Lihat `test_console_html_sumber.py` untuk alasan lengkapnya.
"""
from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
HTML = (REPO_ROOT / "src" / "palmgrade" / "static" / "console.html").read_text(encoding="utf-8")


# ── Setelan: sub-tabs (user 2026-10-05, replacing the accordion) ───────────

SUB = ("deteksi", "kamera", "truk", "harian", "dev", "nfc", "alur", "bahaya")


def _bagian() -> str:
    return HTML.split('<section id="sec-setelan"', 1)[1].split("</section>", 1)[0]


def test_delapan_item_menu_samping_berlabel_dua_bahasa():
    """The side menu (2026-12-11, was eight sub-tabs): one button per item, each worded through KAMUS."""
    menu = re.search(r'<nav id="setelan-menu" class="setelan-menu"[^>]*>(.*?)</nav>', _bagian(), re.S)
    assert menu, "the Settings side menu is missing"
    tombol = re.findall(r'<button type="button"[^>]*data-sub="(\w+)" data-t="(\w+)">', menu.group(1))
    assert [sub for sub, _ in tombol] == list(SUB)
    for _, kunci in tombol:
        assert HTML.count(f"{kunci}:") == 2, f"{kunci} must exist in id and en"
    assert 'data-t-lb="menuSetelanAria"' in menu.group(0)


def test_menu_samping_dua_kolom_di_layar_lebar_dan_satu_di_layar_sempit():
    assert re.search(r"#sec-setelan \.setelan-isi \{[^}]*grid-template-columns:15rem minmax\(0, 1fr\)", HTML)
    sempit = HTML.split("/* Narrow screen: the menu is a wrapping row above the content. */", 1)[1].split("\n  }", 1)[0]
    assert "#sec-setelan .setelan-isi { grid-template-columns:minmax(0, 1fr); }" in sempit
    assert ".setelan-menu { display:flex; flex-wrap:wrap; }" in sempit


def test_tiap_bagian_punya_panelnya():
    bagian = _bagian()
    for kunci in SUB[:-1]:
        assert f'<div class="setelan-grup" data-setelan-grup="{kunci}">' in bagian, kunci
    assert 'id="setform-penugasan"' in bagian and 'id="setform-scanner"' in bagian
    assert '<div id="setform-bahaya">' in bagian and '<div id="bahaya" class="bahaya">' in bagian


def test_lima_item_satu_bilah_simpan_sesudah_formnya():
    """Deteksi, Kamera, Mode dev, Kartu NFC & FTP and Alur truk share one form; the save bar sits
    after it, outside every item (since 2026-12-11 it saves the other forms too)."""
    utama = _bagian().split('id="setform-utama"', 1)[1].split('id="setform-penugasan"', 1)[0]
    for kunci in ("deteksi", "kamera", "dev", "nfc", "alur"):
        assert f'data-setelan-grup="{kunci}"' in utama, kunci
    assert utama.index('id="set-simpan"') > utama.index('data-setelan-grup="alur"')
    assert utama.index('id="set-simpan-bar"') < utama.index('id="set-simpan"')


def test_pindah_sub_tab_menyembunyikan_yang_lain_dan_diingat():
    js = HTML.split("function terapkanSubSetelan()", 1)[1].split("\n}", 1)[0]
    assert "g.hidden = g.dataset.setelanGrup !== subSetelan" in js
    assert "const tampil = new Set(FORM_SETELAN[subSetelan]);" in js
    # Mode Developer is one form since 2026-12-07; its sections are sub-tabs, not forms.
    assert "if (form) form.hidden = !tampil.has(id);" in js
    assert "tandaiKotor();" in js
    assert 'simpan("subSetelan", subSetelan)' in HTML
    assert 'subDariSimpanan(baca("subSetelan", "deteksi"))' in HTML


def test_hidden_tidak_dikalahkan_display_grid():
    """`.setelan-form` is `display:grid`, which beats the browser's own `[hidden]`."""
    assert ".setelan-form[hidden], .setelan-grup[hidden], #setform-bahaya[hidden] { display:none; }" in HTML


def test_semua_kolom_lama_masih_ada():
    """Merapikan tampilan tidak boleh menghilangkan satu pun kolom."""
    for el in ("set-conf", "set-minsize", "set-sumbu", "set-garis", "set-dev"):
        assert f'id="{el}"' in HTML, el


def test_setelan_form_tidak_dipatok_sempit():
    """`max-width:30rem` membuat layar 1900 px terpakai sepertiga."""
    cocok = re.search(r"\.setelan-form\s*\{[^}]*\}", HTML, re.S)
    assert cocok is not None
    assert "max-width:30rem" not in cocok.group(0).replace(" ", "")


# ── Sistem: sub-tabs (Status since user 2026-10-05, Log joined 2026-12-13), the Settings pattern ──────

SUB_SISTEM = ("log", "antrean", "diagnostik", "versi")


def _sistem() -> str:
    return HTML.split('<section id="sec-sistem"', 1)[1].split("\n</section>", 1)[0]


def test_sistem_empat_sub_tab_berlabel_dua_bahasa():
    bar = re.search(r'<div class="sub-tab" id="sistem-sub" role="group">(.*?)</div>', _sistem(), re.S)
    assert bar, "the Sistem sub-tab bar is missing"
    tombol = re.findall(r'<button type="button" data-sub="([\w-]+)" data-t="(\w+)">', bar.group(1))
    assert [sub for sub, _ in tombol] == list(SUB_SISTEM)
    for _, kunci in tombol:
        assert HTML.count(f"{kunci}:") == 2, f"{kunci} must exist in id and en"


def test_sistem_tiap_bagian_punya_panel_dan_isinya():
    """Every section the two old tabs had is still there, each inside its own sub-tab panel."""
    isi = {"log": ("log-discord", "log-level", "log-cari", "log-baris", "log-prev", "log-next"),
           "antrean": ("antrean-line-baris", "antrean-kirim-ulang", "antrean-baris", "manifest-nonaktif",
                       "manifest-baris", "training-nonaktif", "training-ringkas", "training-baris"),
           "diagnostik": ("diagnostik-kartu",), "versi": ("versi-daftar", "pembaruan-support")}
    potong = re.split(r'<div class="sistem-bagian" data-sistem-sub="([\w-]+)"', _sistem())
    panel = dict(zip(potong[1::2], potong[2::2], strict=True))
    assert list(panel) == list(SUB_SISTEM)
    for sub, ids in isi.items():
        for el in ids:
            assert f'id="{el}"' in panel[sub], (sub, el)
    assert 'data-sistem-sub="log">' in _sistem(), "the first section opens without a stored choice"


def test_sistem_pindah_sub_tab_menyembunyikan_yang_lain_dan_diingat():
    js = HTML.split("function terapkanSubSistem()", 1)[1].split("\n}", 1)[0]
    assert "g.hidden = g.dataset.sistemSub !== subSistem" in js
    assert 'simpan("subSistem", subSistem)' in HTML
    assert 'baca("subSistem", "log")' in HTML
    assert ".sistem-bagian[hidden] { display:none; }" in HTML


# ── Sub-tab bars and the Log filter (user 2026-10-05) ─────────────────────


def test_semua_bar_sub_tab_satu_komponen_selebar_tab_utama():
    for bar in ('id="sistem-sub"',):
        assert f'<div class="sub-tab" {bar} role="group">' in HTML, bar
    assert '<div class="sub-tab riwayat-tampilan" role="group">' in HTML
    # The panel's padding is the main tab bar's: a second `var(--pad)` made the bar narrower.
    bar = re.search(r"\.line-sub-bar\s*\{([^}]*)\}", HTML)
    assert bar and "padding:0 0 16px" in bar.group(1)


def test_filter_log_bergaris_tepi_berwarna_tanpa_isi_dan_tanpa_centang():
    """User 2026-10-05: outlined, not filled; All = text colour, WARNING yellow, ERROR red, kept
    when chosen; no tick."""
    dasar = re.search(r"#log-level \.chip\s*\{([^}]*)\}", HTML)
    assert dasar and "background:transparent" in dasar.group(1)
    for nilai, warna in (('""', "var(--fg)"), ('"WARNING"', "var(--warn)"), ('"ERROR"', "var(--rej)")):
        aturan = re.search(rf"#log-level \.chip\[data-nilai={nilai}\]\s*\{{([^}}]*)\}}", HTML)
        assert aturan, nilai
        assert f"color:{warna}" in aturan.group(1) and f"border-color:{warna}" in aturan.group(1), nilai
        assert "background" not in aturan.group(1), nilai
    aktif = re.search(r'#log-level \.chip\[aria-pressed="true"\][^{]*\{([^}]*)\}', HTML)
    assert aktif and "background" not in aktif.group(1), "the chosen filter must stay unfilled"
    assert "#log-level .chip[aria-pressed=\"true\"]::before" not in HTML, "no tick"


def test_tooltip_satu_komponen_di_tombol_bar_atas():
    """User 2026-10-05: hover hints on the top-bar buttons through one reusable component."""
    for tombol, kunci in (("segarkan", "tipSegarkan"), ("bahasa", "tipBahasa"), ("tema", "tipTema"),
                          ("keluar", "tipKeluar")):
        assert re.search(rf'<button id="{tombol}"[^>]*data-t-tip="{kunci}"', HTML), tombol
        assert HTML.count(f"{kunci}:") == 2, f"{kunci} must exist in id and en"
    assert 'document.querySelectorAll("[data-t-tip]").forEach((el) => { el.dataset.tip = t(el.dataset.tTip); });' in HTML
    # Drawn only while shown: a laid-out hidden hint widens the page on a phone.
    assert "[data-tip]:is(:hover, :focus-visible)::after { content:attr(data-tip);" in HTML
    assert "[data-tip]::after" not in HTML
    # The busy spinner owns `::before`; the tooltip must never use it.
    assert "[data-tip]::before" not in HTML
    # The right-most header button opens its hint leftwards, so the page never widens; Keluar
    # (at the foot of the left rail since 2026-10-07) opens it upward.
    assert re.search(r'<button id="tema"[^>]*data-tip-sisi="akhir"', HTML)
    assert re.search(r'<button id="keluar"[^>]*data-tip-sisi="atas"', HTML)


def test_kartu_setelan_tanpa_kotak_dalam_kotak():
    """User 2026-10-05: the open part is one card; the group and its named blocks draw no box."""
    # Since 2026-10-08 each category is its own collapsible card (`.setelan-bagian`) and the
    # form around them draws no box (test_console_html_setelan_bagian.py).
    assert re.search(r"#sec-setelan \.setelan-form \{[^}]*border:0", HTML)
    assert not re.search(r"\.setelan-grup\s*\{[^}]*border", HTML)


# ── Versi ───────────────────────────────────────────────────────────────────


def test_daftar_definisi_tidak_dipatok_480px():
    cocok = re.search(r"\.daftar-definisi\s*\{[^}]*\}", HTML, re.S)
    assert cocok is not None
    assert "max-width:480px" not in cocok.group(0).replace(" ", "")


def test_versi_dev_punya_kunci_i18n_di_dua_bahasa():
    """Dua kamus. Kunci yang cuma ada di satu membuat layar menampilkan nama
    kunci mentah saat bahasa lain dipilih."""
    assert HTML.count("versiDariSource:") == 2


def test_versi_dev_tidak_menulis_unknown_mentah():
    """`unknown` terbaca seperti kerusakan; yang benar 'dev (dari source)'."""
    assert "versiDariSource" in HTML
