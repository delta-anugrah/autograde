"""The Developer hub on Setelan > Mode Developer (2026-12-03, rule 42).

One row of sections since 2026-12-07 (user: no third level): Mode dev (with Timbangan dummy),
Kartu NFC, FTP, Alur truk and Demo (only while /state says `demo_mode`), saved by the one Simpan
of the main form. Locked as text: the sections exist in that order, every label is in KAMUS twice,
the password is never written into the page, the Save runs inside `denganSibuk`, and the Demo
manual switch is a choice of this browser only.
"""
from __future__ import annotations

import re

from konsol_js import HTML, fungsi, jalankan


def _bagian() -> str:
    return HTML.split('<section id="sec-setelan"', 1)[1].split("</section>", 1)[0]


def _dev() -> str:
    return _bagian().split('data-setelan-grup="dev">', 1)[1].split('data-setelan-grup="nfc">', 1)[0]


def _nfc() -> str:
    return _bagian().split('data-setelan-grup="nfc">', 1)[1].split('id="set-simpan-bar"', 1)[0]


def test_mode_developer_is_one_row_of_sections_in_the_main_form():
    assert 'dev: ["setform-utama"]' in HTML
    for lama in ("setform-demo", "setform-kartu", "setform-alur", "hubProduksi", "data-hub", "hubDev"):
        assert lama not in HTML, lama
    dev = _dev()
    bar = dev.split('<div class="sub-tab bagian-sub" id="dev-sub" data-bagian-sub="dev" role="group">', 1)[1].split("</div>", 1)[0]
    assert re.findall(r'data-bagian="(\w+)"', bar) == ["mode", "plc", "rekam", "demo"]
    assert '<button type="button" data-bagian="demo" data-t="hubDemo" hidden>' in bar
    # Mode dev and the dummy scale share one section.
    mode = dev.split('data-bagian="mode">', 1)[1].split('data-bagian="demo">', 1)[0]
    assert 'id="set-dev"' in mode and 'id="set-dummy"' in mode


def test_the_demo_section_follows_demo_mode_and_hides_the_save():
    assert "tandaiKotor();" in fungsi("terapkanSubSetelan")
    assert 'bilah.hidden = !kotor.length || (subSetelan === "dev" && bagianAktif("dev") === "demo");' in fungsi("tandaiKotor")
    refresh = fungsi("refresh")
    assert "modeDemo = s.demo_mode === true;" in refresh
    assert "terapkanSubSetelan();" in refresh


def test_every_field_has_its_source_line():
    form = _nfc().split('data-bagian="nfc">', 1)[1]
    for nama in ("reader", "device_code", "grading_no_format", "grading_photo", "ftp_enabled", "ftp_user", "ftp_password", "ftp_port"):
        assert f'data-sumber="{nama}"' in form, nama
    assert "tandaSumber(el, dariKonsol)" in fungsi("tulisSetelanNfc")


def test_the_password_is_never_written_into_the_page():
    js = fungsi("tulisSetelanNfc")
    assert '$("set-ftp-sandi").value = "";' in js
    assert "r.ftp_password_set" in js
    assert "r.ftp_password)" not in js and "r.ftp_password ?" not in js
    assert 'id="set-ftp-sandi" type="password" autocomplete="new-password"' in HTML


def test_the_one_save_posts_nfc_only_when_changed_and_refreshes_the_kartu_tab():
    simpan = HTML.split('$("set-simpan").addEventListener("click"', 1)[1].split("\n});", 1)[0]
    assert "await denganSibuk(tombol, async () => {" in simpan
    nfc = simpan.split("if (ubah.nfc) {", 1)[1].split("\n      }", 1)[0]
    assert '"/api/console/dev/nfc-settings", { method: "POST"' in nfc
    assert 'if (r.applied === false) peringatan.push(t("nfcBelumBerlaku"));' in nfc and "await muatKartu();" in nfc
    assert 'nfc: ["set-nfc-pembaca", "set-nfc-alat", "set-nfc-format", "set-nfc-foto"' in HTML.split("const BAGIAN_SETELAN = {", 1)[1]
    assert 'catatBagian("nfc");' in fungsi("tulisSetelanNfc")
    assert "await muatSetelanNfc();" in fungsi("muatSetelan")


def test_saved_but_not_applied_is_a_warning_not_a_success():
    berita = fungsi("beritaSetelanNfc")
    assert 'if (r.applied === false) toastPeringatan(t("nfcBelumBerlaku"));' in berita
    assert "else toastSukses(t(kunci));" in berita


def test_a_screen_value_offers_use_env_and_it_is_one_busy_post():
    js = fungsi("tandaSumber")
    # Only next to a value saved from the screen; a reset is a `bahaya` button (F11).
    assert 'class="bahaya"' in js and "dariKonsol\n    ?" in js
    assert 'data-pakai-env="${esc(el.dataset.sumber)}"' in js
    blok = HTML.split("$(\"setform-utama\").addEventListener(\"click\", (ev) => {\n  const tombol = ev.target.closest(\"button[data-pakai-env]\");", 1)[1].split("\n});", 1)[0]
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
    assert "if (urut !== urutPratinjau) return;" in js
    # A refused value is red and marks the field it blames; a failed request blames no field.
    assert 't("nfcFormatDitolak") + " " + alasan(e)' in js
    assert 'el.classList.toggle("salah", kolomSalah !== null);' in js
    assert 'e.kode === "alat_tidak_sah" ? "set-nfc-alat" : "set-nfc-format"' in js
    assert 'alasan(e, "gagalSetelanMuat")' in js
    # The sentence follows the counter's period from the server: "today" is wrong for a yearly one.
    assert 'jawab.periode === "tahun" ? "nfcContohTahun" : "nfcContoh"' in js
    for k in ("nfcContoh", "nfcContohTahun"):
        assert HTML.count(f"{k}:") == 2, k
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
    # Timbangan 1 goes through the demo route that guards the trip order (2026-12-07).
    for tombol, rute in (("demo-timbang-1", '"/api/console/dev/demo/weighbridge-1"'),
                         ("demo-tap", '"/api/console/nfc/tap"'),
                         ("demo-timbang-2", '"/api/console/nfc/gradings"')):
        blok = HTML.split(f'$("{tombol}").addEventListener("click"', 1)[1].split("}));", 1)[0]
        assert "denganSibuk(ev.currentTarget" in blok and rute in blok, tombol
    reset = HTML.split('$("demo-reset").addEventListener("click"', 1)[1].split("\n});", 1)[0]
    assert reset.index("tanyaKonfirmasi(") < reset.index('"/api/console/dev/demo/reset"')
    assert "bahaya: true" in reset and "denganSibuk(tombol" in reset
    assert 'id="demo-reset" class="bahaya"' in HTML
    assert HTML.count("err_demo_janjang_berjalan:") == 2
    assert HTML.count("err_demo_trip_berjalan:") == 2


def test_every_new_label_is_in_both_languages():
    kunci = set(re.findall(r'data-t="(\w+)"', _dev()))
    kunci |= {"ftpSandiTerisi", "ftpSandiKosong", "setelanTersimpanLokal", "nfcContoh",
              "btnDemoJanjang", "sukDemoJanjang", "sukDemoReset", "gagalDemo", "demoTimbang1",
              "demoTapMulai", "demoTapSelesai", "demoTimbang2", "demoTimbang2Kosong",
              "lineKosongAutoerp", "lineKosongNfc", "tiraiMuat"}
    for k in sorted(kunci):
        assert HTML.count(f" {k}:") + HTML.count(f"\n    {k}:") >= 2, k


def _tanda(dari_konsol: str, tombol: str = "") -> str:
    arg = f", {tombol}" if tombol else ""
    return jalankan(
        ["tandaSumber"],
        f'(() => {{ const el = {{ innerHTML: "x", dataset: {{ sumber: "ftp_port" }} }}; '
        f"tandaSumber(el, {dari_konsol}{arg}); return el.innerHTML; }})()",
    )


def test_sumber_env_writes_nothing():
    assert _tanda("false") == ""


def test_sumber_konsol_writes_badge_and_reset():
    html = _tanda("true")
    assert 'class="lencana-ubah"' in html and "Diubah" in html
    assert 'data-pakai-env="ftp_port"' in html and 'class="bahaya"' in html and 'data-ikon="reset"' in html
    # Both texts follow a language switch (terapkanBahasa rewrites `data-t`).
    assert 'data-t="lencanaDiubah"' in html and 'data-t="btnPakaiEnv"' in html


def test_no_grading_number_error_points_to_the_nfc_item():
    for baris in re.findall(r"err_nomor_grading_habis:\"([^\"]*)\"", HTML):
        assert "Developer" not in baris and ("Setelan > Kartu NFC & FTP" in baris or "Settings > NFC card & FTP" in baris)


def test_sumber_konsol_can_carry_another_reset_button_attribute():
    assert 'id="set-alur-bawaan"' in _tanda("true", "'id=\"set-alur-bawaan\"'")


def test_the_source_sentences_are_gone_and_the_badge_word_is_in_both_languages():
    assert "setelanDariKonsol" not in HTML and "setelanDariEnv" not in HTML
    assert HTML.count('lencanaDiubah:"') == 2
    assert 'class="setelan-label"' not in HTML


def test_a_label_holding_a_source_badge_points_at_its_input():
    # The badge's reset button is labelable and comes first; without `for` a click on the row text
    # would press "Pakai bawaan PC" and silently revert the saved value.
    for m in re.finditer(r"<label\b([^>]*)>(.*?)</label>", _bagian(), re.S):
        atribut, isi = m.groups()
        if "data-sumber" not in isi or 'class="saklar"' in atribut:
            continue  # a switch has its input first, so the input stays the label's control
        alvo = re.search(r'\bfor="([^"]+)"', atribut)
        assert alvo, atribut
        assert f'id="{alvo.group(1)}"' in _bagian(), alvo.group(1)


def _sisip(nilai: str, awal: int, akhir: int, token: str) -> str:
    return jalankan(
        ["sisipToken"],
        f"""(() => {{
          const el = {{ value: {nilai!r}, selectionStart: {awal}, selectionEnd: {akhir}, kejadian: [],
            focus() {{}}, dispatchEvent(e) {{ this.kejadian.push(e.type + ":" + e.bubbles); }},
            setSelectionRange(a, b) {{ this.selectionStart = a; this.selectionEnd = b; }} }};
          sisipToken(el, {token!r});
          return JSON.stringify([el.value, el.selectionStart, el.kejadian]);
        }})()""",
    )


def test_sisip_token_at_caret():
    assert _sisip("AG-", 3, 3, "{NNN}") == '["AG-{NNN}",8,["input:true"]]'
    assert _sisip("XX-1", 0, 2, "{YY}") == '["{YY}-1",4,["input:true"]]'


def test_token_chips_live_beside_the_input_outside_the_label_text():
    assert 'const TOKEN_FORMAT = ["{ALAT}", "{YYYY}", "{YY}", "{MM}", "{DD}", "{YYMMDD}", "{YYYYMMDD}", "{NNN}"];' in HTML
    assert '<details class="token"><summary data-t="lihatToken">' in _nfc()
    assert 'class="chip" data-token=' in HTML and 'type="button"' in fungsi("isiTokenFormat")
    assert HTML.count("lihatToken:") == 2
    assert "Token:" not in HTML.split("bantuNfcFormat:", 1)[1].split("\n", 1)[0]
