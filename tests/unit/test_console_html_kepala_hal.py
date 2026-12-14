"""PR 5 (one page style): every main tab opens with the same `.kepala-hal` header, and long help
text hides behind an Info toggle."""

from __future__ import annotations

import json
import re

import pytest
from konsol_js import HTML, NODE, jalankan

butuh_node = pytest.mark.skipif(NODE is None, reason="node tidak ada (image CI)")

TAB = ["grading", "timbangan", "kartu", "rekap", "setelan", "sistem"]


def _panel(nama: str) -> str:
    awal = HTML.index(f'<section id="sec-{nama}"')
    return HTML[awal : HTML.index("</section>", awal)]


@pytest.mark.parametrize("nama", TAB)
def test_every_tab_opens_with_kepala_hal(nama):
    panel = _panel(nama)
    assert panel.count('class="kepala-hal"') == 1, nama
    kepala = panel.split('class="kepala-hal"', 1)[1].split("</header>", 1)[0]
    assert len(re.findall(r"<h2\b", kepala)) == 1, nama
    # The header is the first element of the section (above any sub-tab bar), comments aside.
    sisa = re.sub(r"<!--.*?-->", "", panel.split(">", 1)[1], flags=re.S).lstrip()
    assert sisa.startswith('<header class="kepala-hal"'), (nama, sisa[:80])


def test_kepala_panel_lama_hilang():
    assert "kepala-panel" not in HTML


@pytest.mark.parametrize("kunci", ["kepalaKartuKet", "kepalaRekapKet", "kepalaSistemKet", "kepalaSetelanKet", "infoTombol"])
def test_kunci_baru_ada_di_dua_bahasa(kunci):
    assert len(re.findall(rf"\b{kunci}:", HTML)) == 2, kunci


def test_header_setelan_mengikuti_item_menu():
    assert 'id="kepala-setelan-judul"' in HTML
    isi = HTML.split("function terapkanSubSetelan() {", 1)[1].split("\n}\n", 1)[0]
    assert "kepala-setelan-judul" in isi


def test_header_sistem_punya_lencana_versi_dan_lisensi():
    kepala = _panel("sistem").split("</header>", 1)[0]
    assert 'id="kepala-versi"' in kepala and 'id="kepala-lisensi"' in kepala
    assert "kepala-versi" in HTML.split("function gambarInfoSistem(", 1)[1].split("\n}\n", 1)[0]


def test_tombol_info_tanpa_ikon_dan_tertaut():
    tombol = re.findall(r'<button\b[^>]*class="info"[^>]*>', HTML)
    assert len(tombol) >= 3
    for tag in tombol:
        assert "data-ikon" not in tag and 'aria-expanded="false"' in tag, tag
        sasaran = re.search(r'aria-controls="([^"]+)"', tag).group(1)
        assert re.search(rf'<div class="info-isi" id="{sasaran}" hidden>', HTML), sasaran


def test_teks_panjang_pindah_ke_info():
    assert 'id="info-kartu"' in HTML
    kartu = _panel("kartu").split('id="info-kartu"', 1)[1].split("</div>", 1)[0]
    assert 'data-t="kartuPetunjuk"' in kartu
    assert 'data-t="akunCatatanSandi"' in HTML.split('id="info-akun"', 1)[1].split("</div>", 1)[0]
    assert 'data-t="riwayatMaks"' in HTML.split('id="info-rekap"', 1)[1].split("</div>", 1)[0]


@butuh_node
def test_aturInfo_membalik_aria_expanded_dan_hidden():
    stub = """
const sasaran = {hidden: true};
const tombol = {attrs: {"aria-controls": "x"}, getAttribute(k) { return this.attrs[k]; },
  setAttribute(k, v) { this.attrs[k] = v; }};
const document = {getElementById: () => sasaran};
const langkah = () => [tombol.attrs["aria-expanded"], sasaran.hidden];
"""
    hasil = jalankan(["aturInfo"], "[(aturInfo(tombol, true), langkah()), (aturInfo(tombol, false), langkah())]", tambahan=stub)
    assert hasil == [["true", False], ["false", True]]


@butuh_node
def test_lencana_sistem_memakai_peringatan_untuk_lisensi_hampir_habis():
    stub = """
const bikin = () => ({textContent: "", hidden: true, kelas: {},
  classList: {toggle(k, a) { this.dipakai[k] = a; }, dipakai: {}}});
const el = {versi: bikin(), lisensi: bikin(), info: {textContent: "", hidden: true, dataset: {}, removeAttribute() {}},
  modal: {open: false}};
const $ = (id) => ({"kepala-versi": el.versi, "kepala-lisensi": el.lisensi, "info-sistem": el.info,
  "info-sistem-modal": el.modal})[id];
let infoVersi, infoLisensi;
const tulisKalauBeda = () => {};
"""
    lisensi = {"aktif": True, "token_terpasang": True, "severity": "warning", "aktif_sampai": 1822000000}
    hasil = jalankan(
        ["tanggalPendek", "teksInfoSistem", "gambarInfoSistem"],
        f"(gambarInfoSistem('v1.0.0', {json.dumps(lisensi)}), [el.versi.hidden, el.versi.textContent, el.lisensi.hidden, el.lisensi.classList.dipakai])",
        tambahan=stub,
    )
    assert hasil[:3] == [False, "v1.0.0", False]
    assert hasil[3]["peringatan"] is True and hasil[3]["no"] is False and hasil[3]["ok"] is False


def test_lencana_sistem_mulai_tersembunyi_dan_judul_setelan_punya_kunci():
    assert '<span class="tag" id="kepala-versi" hidden>' in HTML
    assert '<span class="tag" id="kepala-lisensi" hidden>' in HTML
    assert '<h2 id="kepala-setelan-judul" data-t="menuDeteksi">' in HTML


def test_tombol_kepala_satu_tinggi():
    assert ".kepala-aksi :is(button[data-ikon], button.info) { min-height:var(--tinggi-tombol); }" in HTML
