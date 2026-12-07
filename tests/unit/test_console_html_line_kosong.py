"""Line card says why it is yellow, a loading veil instead of a flicker, clearer demo labels
(user 2026-12-07), in console.html.

Browser: `tests/browser/test_browser_alur_truk.py` (strip per flow), `test_browser_demo_manual.py`.
"""
from __future__ import annotations

import re

import pytest
from konsol_js import HTML, NODE, fungsi, jalankan, kamus_asli

butuh_node = pytest.mark.skipif(NODE is None, reason="node tidak ada")


# ── yellow card ──────────────────────────────────────────────────────────


def test_the_strip_sits_in_the_card_under_the_camera():
    kartu = fungsi("kartuLine")
    assert "${pitaLineKosong()}" in kartu
    assert kartu.index("slot-ai") < kartu.index("${pitaLineKosong()}")


def test_the_strip_has_an_icon_and_one_sentence_per_flow():
    pita = fungsi("pitaLineKosong")
    assert 'class="pita-kosong" role="status"' in pita and "${ikonPeringatan()}" in pita
    assert "ikon-pita" in fungsi("ikonPeringatan")
    assert 'class="alur-autoerp">${esc(t("lineKosongAutoerp"))}' in pita
    assert 'class="alur-nfc">${esc(t("lineKosongNfc"))}' in pita


def test_the_strip_goes_with_a_truck_and_gives_way_to_the_red_state():
    assert re.search(
        r'#lines \.card:is\(\[data-truk="1"\], \.putus:not\(\.sedang-restart\), \.ai-mati, \.frame-berhenti\) '
        r"\.pita-kosong,\s*body\[data-alur=\"nfc\"\] \.pita-kosong \.alur-autoerp, "
        r'body:not\(\[data-alur="nfc"\]\) \.pita-kosong \.alur-nfc \{ display:none; \}', HTML)


@pytest.mark.parametrize(("kunci", "id_", "en"), [
    ("lineKosongAutoerp", "Belum ada truk. Tugaskan truk ke line ini dulu.",
     "No truck yet. Assign a truck to this line first."),
    ("lineKosongNfc", "Belum ada truk. Tempelkan kartu NFC (tap 1) sebelum buah dituang.",
     "No truck yet. Tap the NFC card (tap 1) before the fruit is tipped."),
    ("btnDemoTimbang1", "Simulasi timbangan 1 klien", "Simulate client weighbridge 1"),
    ("btnDemoTap", "Tempel kartu di AutoGrade (tap 1 / tap 2)", "Tap card on AutoGrade (tap 1 / tap 2)"),
    ("btnDemoTimbang2", "Simulasi timbangan 2 klien", "Simulate client weighbridge 2"),
])
def test_the_new_words_in_both_languages(kunci, id_, en):
    kamus = kamus_asli()
    assert f'{kunci}:"{id_}"' in kamus and f'{kunci}:"{en}"' in kamus


def test_the_demo_guide_names_four_taps():
    """The Setelan help moved into the Panduan demo modal (2026-12-07): tap 1 to tap 4."""
    for n in range(1, 5):
        assert len(re.findall(rf'panduanDemo\dJudul:"Tap {n},', kamus_asli())) == 2, n


# ── loading veil ────────────────────────────────────────────────────────


def test_the_veil_is_up_before_the_first_paint_after_a_reload():
    tag = HTML.split('<div id="tirai-muat"', 1)[1].split(">", 1)[0]
    assert 'role="status"' in tag and "hidden" in tag
    # Still one <script> block (the CI script check counts it): the veil is its first statement.
    awal = HTML.split("<script>\n", 1)[1].split("\n", 3)[:3]
    assert 'sessionStorage.getItem("tiraiMuat")' in awal[2], awal


def test_demo_manual_raises_the_veil_across_the_reload():
    ubah = HTML.split('$("set-demo-manual").addEventListener("change"', 1)[1].split("\n});", 1)[0]
    assert ubah.index("tampilkanTiraiMuat();") < ubah.index("location.reload();")
    assert "sessionStorage.setItem(TIRAI_MUAT" in ubah


def test_the_veil_lifts_once_state_is_drawn_or_by_itself():
    assert "try { await refresh(); } finally { tutupTiraiMuat(); }" in HTML
    assert "setTimeout(tutupTiraiMuat, TIRAI_MUAT_MAKS_MS)" in fungsi("tampilkanTiraiMuat")
    assert "sessionStorage.removeItem(TIRAI_MUAT)" in fungsi("tutupTiraiMuat")
    assert "finally { tutupTiraiMuat(); }" in fungsi("denganTiraiMuat")


def test_refresh_draws_the_simulation_before_the_data():
    assert "await aktifkanDemo(s.demo_mode === true, demoManual());" in fungsi("refresh")


@butuh_node
@pytest.mark.parametrize(("ubahan", "hasil"), [
    ({}, {"dummy": False, "nfc": False, "alur": False, "utama": True}),  # nothing: resend the lines
    ({"conf": "0.7"}, {"dummy": False, "nfc": False, "alur": False, "utama": True}),
    ({"dummy": True}, {"dummy": True, "nfc": False, "alur": False, "utama": False}),
    ({"alat": "AG09"}, {"dummy": False, "nfc": True, "alur": False, "utama": False}),
    ({"alur": "nfc"}, {"dummy": False, "nfc": False, "alur": True, "utama": False}),
    ({"alur": "nfc", "conf": "0.7"}, {"dummy": False, "nfc": False, "alur": True, "utama": True}),
    # A part whose load failed has no snapshot and is never sent.
    ({"alur": "nfc", "tanpa_cuplikan": True}, {"dummy": False, "nfc": False, "alur": False, "utama": True}),
])
def test_the_one_save_sends_only_what_changed(ubahan, hasil):
    stub = f"""
    const el = {{ "set-dummy": {{ checked: {str(ubahan.get("dummy", False)).lower()} }},
                 "set-alur": {{ dataset: {{ nilai: "{ubahan.get("alur", "autoerp")}" }} }} }};
    const $ = (id) => el[id];
    const isianSetelan = () => ({{ conf_threshold: "{ubahan.get("conf", "0.5")}" }});
    const isianSetelanNfc = () => ({{ device_code: "{ubahan.get("alat", "AG01")}" }});
    let dummyTersimpanNilai = false;
    let setelanTersimpan = JSON.stringify({{ conf_threshold: "0.5" }});
    let nfcTersimpanIsian = {"null" if ubahan.get("tanpa_cuplikan") else "JSON.stringify({ device_code: 'AG01' })"};
    let alurTersimpan = {"null" if ubahan.get("tanpa_cuplikan") else '"autoerp"'};
    """
    assert jalankan(["bagianBerubah"], "bagianBerubah()", tambahan=stub) == hasil


def test_a_save_that_swaps_the_data_waits_behind_the_veil():
    simpan = HTML.split('$("set-simpan").addEventListener("click"', 1)[1].split("\n});", 1)[0]
    assert "const tirai = ubah.dummy || ubah.nfc || ubah.alur;" in simpan
    assert "tampilkanTiraiMuat()" in simpan and "tutupTiraiMuat()" in simpan
