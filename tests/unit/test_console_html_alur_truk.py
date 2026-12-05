"""Truck flow switch (rule 43) and the line card border by state (2026-12-05), in console.html.

Browser: `tests/browser/test_browser_alur_truk.py`.
"""
from __future__ import annotations

import re

import pytest
from konsol_js import HTML, NODE, fungsi, jalankan, kamus_asli

butuh_node = pytest.mark.skipif(NODE is None, reason="node tidak ada")


def _aturan_nfc() -> str:
    awal = HTML.index('body[data-alur="nfc"] :is(')
    return HTML[awal : HTML.index("}", awal)]


# ── Alur truk ───────────────────────────────────────────────────────────


@pytest.mark.parametrize("pemilih", [
    '#tabs button[data-tab="truk"]', '#tabs button[data-tab="timbangan"]', "#timbang", "#antrean-bongkar",
    "#scan-otomatis-grup", "#lines .assign > .pilih", '#lines .assign > button[data-aksi="tugaskan"]',
])
def test_nfc_hides_the_weighbridge_and_manual_truck_controls(pemilih):
    aturan = _aturan_nfc()
    assert pemilih in aturan and "display:none !important" in aturan


def test_nfc_keeps_force_release_card_order_and_the_card_tab():
    aturan = _aturan_nfc()
    for tetap in ("slot-lepas", "lepas-paksa", ".ord", 'data-tab="kartu"', "truk-di-line"):
        assert tetap not in aturan


def test_the_truck_card_has_no_empty_half_while_the_queue_is_hidden():
    assert re.search(r'body\[data-alur="nfc"\] \.ringkas-truk:has\(#antrean-bongkar\) \{ grid-template-columns:minmax\(0, 1fr\); \}', HTML)


def test_refresh_applies_the_flow_and_turns_the_qr_scan_off_in_nfc():
    kerja = fungsi("refresh")
    assert "aturAlurTruk(s.alur_truk);" in kerja
    assert 'tampilkanKolomScan(s.scanner_qr === true && alurTruk !== "nfc");' in kerja


@butuh_node
@pytest.mark.parametrize(("alur", "tab_awal", "hasil"), [
    ("nfc", "timbangan", ["nfc", "grading", 1]),
    ("nfc", "truk", ["nfc", "grading", 1]),
    ("nfc", "kartu", ["nfc", "kartu", 0]),
    ("autoerp", "timbangan", ["autoerp", "timbangan", 0]),
    (None, "truk", ["autoerp", "truk", 0]),  # an older server: as it always was
])
def test_flow_writes_the_body_attribute_and_leaves_a_hidden_tab(alur, tab_awal, hasil):
    stub = f"""
    const document = {{ body: {{ dataset: {{}} }} }};
    let tab = "{tab_awal}"; let diterapkan = 0;
    const simpan = () => {{}}; const terapkanTab = () => {{ diterapkan++; }};
    const TAB_ALUR_AUTOERP = ["truk", "timbangan"]; let alurTruk = "autoerp";
    """
    out = jalankan(["aturAlurTruk"], f"(() => {{ aturAlurTruk({'null' if alur is None else repr(alur)});"
                   " return [document.body.dataset.alur, tab, diterapkan]; })()", tambahan=stub)
    assert out == hasil


def test_setting_form_lives_in_the_developer_hub_with_its_own_save():
    assert '"setform-kartu", "setform-alur"]' in HTML
    assert 'id="set-alur"' in HTML and 'data-nilai="nfc"' in HTML
    simpan = HTML.split('$("set-alur-simpan").addEventListener("click"', 1)[1].split("\n});", 1)[0]
    assert "denganSibuk(" in simpan and '"/api/console/dev/truck-flow"' in simpan
    assert "await refresh();" in simpan
    # Switching to the card flow hides weigh-out on every screen: asked first (F12), before the POST.
    assert simpan.index("tanyaKonfirmasi(") < simpan.index('"/api/console/dev/truck-flow"')
    assert 'dataset.nilai === "nfc" && alurTruk !== "nfc"' in simpan
    bawaan = HTML.split('$("setform-alur").addEventListener("click"', 1)[1].split("\n});", 1)[0]
    assert "denganSibuk(tombol" in bawaan and "/api/console/dev/truck-flow/use-default" in bawaan
    assert "await muatAlurSetelan();" in fungsi("muatSetelan")


@butuh_node
@pytest.mark.parametrize(("sumber", "tombol"), [("konsol", True), ("env", False)])
def test_use_default_button_only_for_a_value_saved_here(sumber, tombol):
    stub = """
    const el = { innerHTML: "" }; let dipilih = null;
    const $ = () => el; const aturPilih = (_, v) => { dipilih = v; };
    """
    out = jalankan(["tulisAlurSetelan"], f"(() => {{ tulisAlurSetelan({{flow: 'nfc', source: '{sumber}'}});"
                   " return [dipilih, el.innerHTML]; })()", tambahan=stub)
    assert out[0] == "nfc"
    assert ('id="set-alur-bawaan"' in out[1]) is tombol


def test_every_new_string_has_both_languages():
    kamus = kamus_asli()
    for kunci in ("bagianAlur", "labelAlur", "alurAutoerp", "alurNfc", "bantuAlur", "btnSimpanAlur",
                  "alurTersimpan", "alurPakaiBawaan", "konfirmasiAlurNfcJudul", "konfirmasiAlurNfc",
                  "btnPindahAlurNfc"):
        assert kamus.count(f"{kunci}:") == 2, kunci


# ── line card border ─────────────────────────────────────────────────────


def test_border_colours_are_theme_variables():
    awal = HTML.index(":root { color-scheme:light;")
    gelap = HTML.index(':root[data-theme="dark"]')
    for nama in ("--tepi-truk", "--tepi-kosong", "--tepi-galat"):
        assert f"{nama}:" in HTML[awal:gelap]
        assert f"{nama}:" in HTML[gelap : HTML.index("}", gelap)]


def test_red_wins_and_is_written_after_green():
    hijau = HTML.index('#lines .card[data-truk="1"] { --tepi:var(--tepi-truk); }')
    merah = HTML.index("#lines .card:is(.putus:not(.sedang-restart), .ai-mati, .frame-berhenti) { --tepi:var(--tepi-galat);")
    assert hijau < merah
    assert "#lines .card { --tepi:var(--tepi-kosong);" in HTML


@butuh_node
@pytest.mark.parametrize(("assignment", "truk"), [({"truck_id": "t1"}, "1"), (None, "0")])
def test_the_poll_keeps_the_truck_attribute_live(assignment, truk):
    stub = """
    const kartu = { dataset: {}, querySelector: () => null };
    const tulisKalauBeda = () => {}; const isiTruk = () => ""; const ikutiPenugasan = () => {};
    const tombolLepas = () => ""; const tombolPiston = () => ""; const pitaPiston = () => "";
    const perbaruiAi = () => {};
    """
    import json
    out = jalankan(["perbaruiKartu"], f"(() => {{ perbaruiKartu(kartu, {{assignment: {json.dumps(assignment)}}});"
                   " return kartu.dataset.truk; })()", tambahan=stub)
    assert out == truk


def test_frames_stopped_is_patched_live_too():
    assert 'kartu.classList.toggle("frame-berhenti", frameBerhenti(l));' in fungsi("perbaruiAi")
