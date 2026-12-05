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


def test_mode_developer_holds_the_demo_and_produksi_forms():
    assert 'dev: ["setform-demo", "setform-utama", "setform-kartu", "setform-alur"]' in HTML
    bagian = _bagian()
    assert (bagian.index('id="setform-demo"') < bagian.index('id="setform-utama"')
            < bagian.index('id="setform-kartu"') < bagian.index('id="setform-alur"'))
    assert '<div class="setelan-form" id="setform-demo" hidden>' in bagian


def test_produksi_and_demo_are_tabs_of_the_one_sub_tab_component():
    # User 2026-12-05: two tabs, not two stacked headings over one long Save.
    bagian = _bagian()
    assert "hub-judul" not in HTML
    bar = bagian.split('<div class="line-sub-bar" id="dev-sub-bar" hidden>', 1)[1].split("</div>\n  </div>", 1)[0]
    assert '<div class="sub-tab" id="dev-sub" role="group">' in bar
    assert bar.index('data-hub="produksi" data-t="hubProduksi"') < bar.index('data-hub="demo" data-t="hubDemo"')
    assert bagian.index('id="dev-sub-bar"') < bagian.index('id="setform-demo"')
    assert "#dev-sub-bar[hidden] { display:none; }" in HTML


def test_the_demo_tab_follows_demo_mode_and_hides_the_produksi_save():
    hub = fungsi("hubDev")
    # A factory console has only Produksi; the demo console opens on Demo; the pick is remembered.
    assert 'if (!modeDemo) return "produksi";' in hub
    assert 'baca("hubDev", "demo")' in hub
    js = fungsi("terapkanSubSetelan")
    assert 'bar.hidden = subSetelan !== "dev" || !modeDemo;' in js
    # On the Demo tab only the Demo form: `set-simpan` lives in `setform-utama`, which is hidden.
    assert '(subSetelan === "dev" && (id === "setform-demo") !== (hub === "demo"))' in js
    klik = HTML.split('$("dev-sub").addEventListener("click"', 1)[1].split("});", 1)[0]
    assert 'simpan("hubDev", b.dataset.hub);' in klik and "terapkanSubSetelan();" in klik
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
    assert 'beritaSetelanNfc(r, "nfcTersimpan");' in simpan and "await muatKartu();" in simpan
    assert "await muatSetelanNfc();" in fungsi("muatSetelan")


def test_saved_but_not_applied_is_a_warning_not_a_success():
    berita = fungsi("beritaSetelanNfc")
    assert 'if (r.applied === false) toastPeringatan(t("nfcBelumBerlaku"));' in berita
    assert "else toastSukses(t(kunci));" in berita


def test_a_screen_value_offers_use_env_and_it_is_one_busy_post():
    js = fungsi("tulisSetelanNfc")
    # Only next to a value saved from the screen; a reset is a `bahaya` button (F11).
    assert "(dariKonsol\n      ? ` <button type=\"button\" class=\"bahaya\"" in js
    assert 'data-pakai-env="${esc(el.dataset.sumber)}"' in js
    blok = HTML.split('$("setform-kartu").addEventListener("click"', 1)[1].split("\n});", 1)[0]
    assert "denganSibuk(tombol" in blok
    assert '"/api/console/dev/nfc-settings/use-env"' in blok
    assert 'beritaSetelanNfc(r, "nfcPakaiEnv");' in blok
    for k in ("btnPakaiEnv", "nfcPakaiEnv", "nfcBelumBerlaku", "err_nomor_grading_habis"):
        assert HTML.count(f"{k}:") == 2, k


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


def test_demo_manual_switch_reloads_and_stops_the_simulation():
    pendengar = HTML.split('$("set-demo-manual").addEventListener("change"', 1)[1].split("});", 1)[0]
    assert "location.reload();" in pendengar
    assert "aktifkanDemo(s.demo_mode === true, demoManual());" in fungsi("refresh")


def test_send_bunches_button_only_on_a_demo_manual_screen_and_busy():
    assert 'modeDemo && demoManual() ? `<button data-aksi="demo-janjang"' in fungsi("kartuLine")
    blok = HTML.split('if (tombol.dataset.aksi === "demo-janjang") {', 1)[1].split("    return;\n  }", 1)[0]
    assert "denganSibuk(tombol" in blok
    assert "/send-bunches`, { method: \"POST\" }" in blok
    assert 'toastGagal(alasan(e, "gagalDemo"))' in blok


def test_demo_card_buttons_use_the_real_nfc_routes_and_reset_asks_first():
    for tombol, rute in (("demo-timbang-1", '"/api/console/nfc/dummy-cards/clear"'),
                         ("demo-tap", '"/api/console/nfc/tap"'),
                         ("demo-timbang-2", '"/api/console/nfc/gradings"')):
        blok = HTML.split(f'$("{tombol}").addEventListener("click"', 1)[1].split("}));", 1)[0]
        assert "denganSibuk(ev.currentTarget" in blok and rute in blok, tombol
    reset = HTML.split('$("demo-reset").addEventListener("click"', 1)[1].split("\n});", 1)[0]
    assert reset.index("tanyaKonfirmasi(") < reset.index('"/api/console/dev/demo/reset"')
    assert "bahaya: true" in reset and "denganSibuk(tombol" in reset
    assert 'id="demo-reset" class="bahaya"' in HTML
    assert HTML.count("err_demo_janjang_berjalan:") == 2


def test_every_new_label_is_in_both_languages():
    kunci = set(re.findall(r'data-t="(\w+)"', _bagian().split('id="setform-demo"', 1)[1].split('id="setform-utama"', 1)[0]))
    kunci |= set(re.findall(r'data-t="(\w+)"', _bagian().split('id="setform-kartu"', 1)[1]))
    kunci |= {"hubProduksi", "ftpSandiTerisi", "ftpSandiKosong", "nfcTersimpan", "nfcContoh",
              "btnDemoJanjang", "sukDemoJanjang", "sukDemoReset", "gagalDemo", "demoTimbang1",
              "demoTapMulai", "demoTapSelesai", "demoTimbang2", "demoTimbang2Kosong"}
    for k in sorted(kunci):
        assert HTML.count(f" {k}:") + HTML.count(f"\n    {k}:") >= 2, k
