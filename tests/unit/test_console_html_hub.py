"""The Developer hub on Setelan > Mode Developer (2026-12-03, rule 42).

Two sections: Demo (only while /state says `demo_mode`) and Produksi (Mode dev, Timbangan dummy,
Kartu NFC + FTP). Locked as text: the forms exist and show together, every label is in KAMUS
twice, the password is never written into the page, the Save runs inside `denganSibuk`, and the
Demo manual switch is a choice of this browser only.
"""
from __future__ import annotations

import re

from konsol_js import HTML, fungsi


def _bagian() -> str:
    return HTML.split('<section id="sec-setelan"', 1)[1].split("</section>", 1)[0]


def test_mode_developer_shows_demo_produksi_and_the_card_form_together():
    assert 'dev: ["setform-demo", "setform-utama", "setform-kartu"]' in HTML
    bagian = _bagian()
    assert bagian.index('id="setform-demo"') < bagian.index('id="setform-utama"') < bagian.index('id="setform-kartu"')
    assert '<div class="setelan-form" id="setform-demo" hidden>' in bagian


def test_the_demo_section_follows_demo_mode_from_the_state():
    js = fungsi("terapkanSubSetelan")
    assert '(id === "setform-demo" && !modeDemo)' in js
    refresh = fungsi("refresh")
    assert "modeDemo = s.demo_mode === true;" in refresh
    assert "terapkanSubSetelan();" in refresh


def test_every_field_has_its_source_line():
    form = _bagian().split('id="setform-kartu"', 1)[1]
    for nama in ("reader", "device_code", "grading_no_format", "ftp_enabled", "ftp_user", "ftp_password", "ftp_port"):
        assert f'data-sumber="{nama}"' in form, nama
    js = fungsi("tulisSetelanNfc")
    assert '"setelanDariKonsol" : "setelanDariEnv"' in js


def test_the_password_is_never_written_into_the_page():
    js = fungsi("tulisSetelanNfc")
    assert '$("set-ftp-sandi").value = "";' in js
    assert "r.ftp_password_set" in js
    assert "r.ftp_password)" not in js and "r.ftp_password ?" not in js
    assert 'id="set-ftp-sandi" type="password" autocomplete="new-password"' in HTML


def test_save_is_one_busy_post_and_refreshes_the_kartu_tab():
    simpan = HTML.split('$("set-nfc-simpan").addEventListener', 1)[1].split("}));", 1)[0]
    assert "denganSibuk(ev.currentTarget" in simpan
    assert '"/api/console/dev/nfc-settings", { method: "POST"' in simpan
    assert "toastSukses(" in simpan and "await muatKartu();" in simpan
    assert "await muatSetelanNfc();" in fungsi("muatSetelan")


def test_the_format_preview_asks_the_server_and_drops_late_answers():
    # L4: the rules live in domain/format_grading.py; the screen only shows the server's answer.
    js = fungsi("pratinjauFormat")
    assert '"/api/console/dev/nfc-settings/preview?"' in js
    assert "clearTimeout(jedaPratinjau)" in js
    assert "if (urut === urutPratinjau) el.textContent = teks;" in js
    assert 'alasan(e, "gagalSetelanMuat")' in js
    assert '$("set-nfc-format").addEventListener("input", pratinjauFormat);' in HTML
    assert '$("set-nfc-alat").addEventListener("input", pratinjauFormat);' in HTML
    assert 'grading_no_format: $("set-nfc-format").value.trim(),' in fungsi("isianSetelanNfc")
    for kode in ("tanpa_tanggal", "tanpa_urut", "terlalu_panjang", "karakter_tidak_sah", "token_asing"):
        assert HTML.count(f"err_format_{kode}:") == 2, kode


def test_demo_manual_is_kept_in_this_browser_only():
    assert 'baca("demoManual", "0") === "1"' in fungsi("demoManual")
    pendengar = HTML.split('$("set-demo-manual").addEventListener("change"', 1)[1].split("});", 1)[0]
    assert 'simpan("demoManual"' in pendengar
    assert "api(" not in pendengar


def test_every_new_label_is_in_both_languages():
    kunci = set(re.findall(r'data-t="(\w+)"', _bagian().split('id="setform-demo"', 1)[1].split('id="setform-utama"', 1)[0]))
    kunci |= set(re.findall(r'data-t="(\w+)"', _bagian().split('id="setform-kartu"', 1)[1]))
    kunci |= {"hubProduksi", "ftpSandiTerisi", "ftpSandiKosong", "nfcTersimpan", "nfcContoh"}
    for k in sorted(kunci):
        assert HTML.count(f" {k}:") + HTML.count(f"\n    {k}:") >= 2, k
