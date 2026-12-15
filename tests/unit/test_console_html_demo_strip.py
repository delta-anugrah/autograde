"""The demo on one screen (user 2026-12-07), in console.html: the card buttons sit on a strip
above the line cards of the Grading view, a "Panduan demo" modal walks the four taps, and the
Setelan Demo section keeps only Demo manual and Reset demo.

Server guard: `tests/unit/test_demo_manual.py`. Browser: `tests/browser/test_browser_demo_manual.py`.
"""
from __future__ import annotations

import re

import pytest
from konsol_js import HTML, NODE, fungsi, jalankan, kamus_asli

butuh_node = pytest.mark.skipif(NODE is None, reason="node tidak ada")


def _strip() -> str:
    return HTML.split('<section id="demo-strip"', 1)[1].split("</section>", 1)[0]


def _demo_setelan() -> str:
    return HTML.split('data-bagian="demo">', 1)[1].split('<div class="tools lepas" id="set-simpan-bar">', 1)[0]


def test_the_strip_sits_between_the_summary_and_the_line_cards():
    assert HTML.index('<section id="tally">') < HTML.index('<section id="demo-strip"') < HTML.index('<div id="lines">')
    assert '<section id="demo-strip" class="demo-strip" hidden>' in HTML
    for id_ in ("demo-spb", "demo-timbang-1", "demo-tap", "demo-timbang-2", "demo-panduan", "demo-kartu-hasil"):
        assert f'id="{id_}"' in _strip(), id_
        assert HTML.count(f'id="{id_}"') == 1, id_
    assert 'value="SPB-DEMO-1"' in _strip()


def test_setelan_demo_keeps_only_the_switch_and_reset_and_points_to_grading():
    demo = _demo_setelan()
    assert 'id="set-demo-manual"' in demo and 'id="demo-reset"' in demo
    assert 'data-t="bantuDemoDiGrading"' in demo
    for id_ in ("demo-spb", "demo-timbang-1", "demo-tap", "demo-timbang-2"):
        assert f'id="{id_}"' not in demo, id_


@butuh_node
@pytest.mark.parametrize(("demo", "manual", "alur", "tampil"), [
    (True, True, "nfc", True),
    (True, True, "autoerp", False),
    (True, False, "nfc", False),
    (False, True, "nfc", False),
])
def test_the_strip_shows_on_a_demo_with_demo_manual_and_the_card_flow(demo, manual, alur, tampil):
    stub = f"""
    const strip = {{ hidden: true }};
    const $ = () => strip;
    const modeDemo = {str(demo).lower()};
    const demoManual = () => {str(manual).lower()};
    const alurTruk = "{alur}";
    """
    assert jalankan(["tampilkanStripDemo"], "(tampilkanStripDemo(), !strip.hidden)", tambahan=stub) is tampil


def test_every_state_pull_sets_the_strip_and_other_tabs_hide_it():
    refresh = fungsi("refresh")
    assert refresh.index("aturAlurTruk(s.alur_truk);") < refresh.index("tampilkanStripDemo();")
    assert 'body:not([data-tab="grading"]) :is(#tally, #lines, #demo-strip) { display:none; }' in HTML


def test_the_guide_is_the_one_modal_component_with_close_first():
    modal = HTML.split('<dialog id="demo-panduan-modal"', 1)[1].split("</dialog>", 1)[0]
    assert 'class="modal"' in modal and 'class="modal-isi"' in modal
    tombol = modal.split('<div class="modal-tombol">', 1)[1]
    assert re.findall(r'<button[^>]*id="([\w-]+)"', tombol) == ["demo-panduan-tutup"]
    assert 'id="demo-panduan-tutup" class="bahaya"' in tombol
    # Five numbered steps, each ending in the demo button that plays it, by the button's own key.
    assert modal.count("<li>") == 5
    for kunci in ("btnDemoTimbang1", "btnDemoTap", "btnDemoJanjang", "btnDemoTimbang2"):
        assert f'data-t="{kunci}"' in modal, kunci
    assert '$("demo-panduan").addEventListener("click", () => $("demo-panduan-modal").showModal());' in HTML


def test_the_guide_and_strip_words_are_in_both_languages():
    kamus = kamus_asli()
    kunci = set(re.findall(r'data-t="(\w+)"', _strip()))
    kunci |= set(re.findall(r'data-t="(\w+)"', HTML.split('<dialog id="demo-panduan-modal"', 1)[1].split("</dialog>", 1)[0]))
    kunci |= {"bantuDemoDiGrading", "err_demo_trip_berjalan", "trukDiLineGalat",
              "trukDiLineSaranAutoerp", "trukDiLineSaranNfc"}
    for k in sorted(kunci):
        assert len(re.findall(rf"[\s,{{]{k}:\"", kamus)) == 2, k


def test_the_order_guard_text_names_the_trip_and_tap_2():
    assert 'err_demo_trip_berjalan:"Trip {spb} masih berjalan. Tempel kartu (tap 2) dulu sebelum timbangan 1 trip berikutnya"' in HTML
