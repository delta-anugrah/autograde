"""Tab konsol digabung dari 15 jadi 9 (permintaan 2026-09-28: "tab kebanyakan").

- Rekap + Riwayat -> **Rekap** (semua operator): dibuka di "Hari ini, per truk", persis
  tab Rekap lama; ganti tanggal = Riwayat. Satu hari di Riwayat sudah dijaga sama
  dengan Rekap (`test_satu_hari_di_riwayat_sama_dengan_tab_rekap`).
- Diagnostik + Antrean ERP + Versi -> **Status** (support): satu layar "sistemnya sehat?";
  sejak 2026-12-13 digabung dengan Log jadi **Sistem** (Log, Antrean, Diagnostik, Versi).
- Sumber Kamera + Model Deteksi + Uji PLC + Rekam Video -> **Line** (support); sejak 2026-12-12
  tab Line hilang: kelima layarnya jadi tab di dalam Setelan (`LINE_KE_SETELAN`).

Tab lama yang masih tersimpan di browser dibuka di tempat barunya, bukan jatuh ke Grading.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = (Path(__file__).resolve().parents[2] / "src/palmgrade/static/console.html").read_text()
NODE = shutil.which("node")
butuh_node = pytest.mark.skipif(NODE is None, reason="node tidak ada (image CI)")

# `kartu` (Kartu NFC, rule 41) is an operator tab its console hides while NFC_READER is off.
TAB_BARU = ["grading", "timbangan", "kartu", "rekap", "sistem", "setelan"]
# Layar bekas tab Line: nama lama -> (item Setelan, tab di dalamnya, id panel).
SUB_LINE = ["sumber-kamera", "setelan-kamera", "model-deteksi", "plc", "rekam"]
KE_SETELAN = {"sumber-kamera": ("kamera", "sumber"), "setelan-kamera": ("kamera", "setelan-kamera"),
              "model-deteksi": ("deteksi", "model"), "plc": ("dev", "plc"), "rekam": ("dev", "rekam")}


def _fungsi(nama: str) -> str:
    awal = HTML.index(f"function {nama}(")
    return HTML[awal : HTML.index("\n}", awal) + 2]


def _nav() -> str:
    return HTML.split('<nav id="tabs">', 1)[1].split("</nav>", 1)[0]


def _panel(nama: str) -> str:
    return HTML.split(f'<section id="sec-{nama}"', 1)[1].split("\n</section>", 1)[0]


def _kamus(bahasa: str) -> str:
    kamus = HTML.split("const KAMUS = {", 1)[1].split("\n};", 1)[0]
    bagian = kamus.split("\n  en: {", 1)
    return bagian[0] if bahasa == "id" else bagian[1]


def _node(kode: str):
    hasil = subprocess.run([NODE, "-"], input=kode, capture_output=True, text=True, timeout=30)
    assert hasil.returncode == 0, hasil.stderr[-800:]
    return json.loads(hasil.stdout)


# ── susunan ────────────────────────────────────────────────────────────────


def test_eight_tabs_in_order_and_four_for_operator():
    tombol = re.findall(r"<button[^>]*data-tab=\"([^\"]+)\"[^>]*>", _nav())
    assert tombol == TAB_BARU
    for baris in _nav().splitlines():
        m = re.search(r'data-tab="([^"]+)"', baris)
        if m:
            dev = 'data-dev="1"' in baris
            assert dev == (m.group(1) not in ("grading", "timbangan", "kartu", "rekap")), m.group(1)


def test_panel_lama_tidak_ada_lagi():
    for lama in ("riwayat", "diagnostik", "antrean", "versi", "plc", "sumber-kamera",
                 "model-deteksi", "rekam", "line"):
        assert f'id="sec-{lama}"' not in HTML, lama
        assert f'data-tab="{lama}"' not in HTML, lama


def test_rekap_adalah_riwayat_untuk_semua_operator():
    tag = re.search(r'<section id="sec-rekap"[^>]*>', HTML).group(0)
    assert "data-dev" not in tag
    panel = _panel("rekap")
    for id_ in ("riwayat-dari", "riwayat-sampai", "riwayat-baris"):
        assert f'id="{id_}"' in panel, id_


def test_rekap_lama_dibuang():
    assert "function muatRekap(" not in HTML
    assert "/api/console/recap" not in HTML
    assert "setInterval(muatRekap" not in HTML


def test_sistem_replaces_log_and_status():
    """Log and Status are one support tab, Sistem, with four sub-tabs: Log, Antrean, Diagnostik, Versi."""
    for lama in ("log", "status"):
        assert f'data-tab="{lama}"' not in HTML
        assert f'id="sec-{lama}"' not in HTML
    assert re.search(r'<button data-tab="sistem" data-dev="1">', HTML)
    assert re.search(r'<section id="sec-sistem"[^>]*data-dev="1"', HTML)
    assert 'id="status-sub"' not in HTML and 'id="sistem-sub"' in HTML
    bar = re.search(r'<div class="sub-tab" id="sistem-sub" role="group">(.*?)</div>', HTML, re.S).group(1)
    assert re.findall(r'data-sub="([\w-]+)"', bar) == ["log", "antrean", "diagnostik", "versi"]
    assert re.search(r'const SUB_SISTEM = \["log", "antrean", "diagnostik", "versi"\];', HTML)
    panel = _panel("sistem")
    posisi = [panel.index(f'id="{i}"') for i in ("log-baris", "antrean-baris", "diagnostik-kartu", "versi-daftar")]
    assert posisi == sorted(posisi)
    assert panel.index('id="log-discord"') < panel.index('id="log-baris"')
    assert "log-level" in panel and "log-prev" in panel
    muat = re.search(r"const MUAT_TAB = \{(.*?)\};", HTML).group(1)
    assert "sistem: muatSistem" in muat and "log:" not in muat and "status:" not in muat
    corpus = _fungsi("muatSistem")
    for f in ("muatLog()", "muatStatus()"):
        assert f in corpus, f
    muat_status = _fungsi("muatStatus")
    for f in ("muatVersi()", "muatDiagnostik()", "muatAntreanLine()", "muatAntrean()"):
        assert f in muat_status, f
    for kunci in ("judulSistem", "subSistemAntrean"):
        assert HTML.count(f"{kunci}:") == 2, kunci
    assert 'judulSistem:"System"' in HTML and 'judulSistem:"Sistem"' in HTML


@butuh_node
def test_old_log_and_status_names_map_to_sistem():
    kode = (
        f"const TAB_SAH = {json.dumps(TAB_BARU)};\n"
        + re.search(r"const LINE_KE_SETELAN = \{.*?\n\};", HTML, re.S).group(0) + "\n"
        + re.search(r"const TAB_LAMA = \{.*?\};", HTML).group(0) + "\n"
        + re.search(r"const SUB_SISTEM_LAMA = \{.*?\};", HTML).group(0) + "\n"
        + re.search(r"const SUB_STATUS_LAMA = \{.*?\};", HTML, re.S).group(0) + "\n"
        "let simpanan = 'versi'; const baca = (k, d) => (k === 'subStatus' ? simpanan : d);\n"
        + _fungsi("tabDariSimpanan") + "\n"
        "const hasil = {};\n"
        "for (const n of ['log', 'diagnostik', 'antrean', 'versi', 'sistem', 'grading']) hasil[n] = tabDariSimpanan(n);\n"
        "for (const s of ['versi', 'diagnostik', 'antrean-line', 'antrean-erp', 'manifest', 'training', 'ngawur']) {\n"
        "  simpanan = s; hasil['status/' + s] = tabDariSimpanan('status'); }\n"
        "console.log(JSON.stringify(hasil));"
    )
    hasil = _node(kode)
    assert hasil["log"] == {"tab": "sistem", "sub": "log"}
    assert hasil["diagnostik"] == {"tab": "sistem", "sub": "diagnostik"}
    assert hasil["antrean"] == {"tab": "sistem", "sub": "antrean"}
    assert hasil["versi"] == {"tab": "sistem", "sub": "versi"}
    assert hasil["sistem"] == {"tab": "sistem", "sub": None}
    assert hasil["grading"] == {"tab": "grading", "sub": None}
    for lama, baru in (("versi", "versi"), ("diagnostik", "diagnostik"), ("antrean-line", "antrean"),
                       ("antrean-erp", "antrean"), ("manifest", "antrean"), ("training", "antrean"),
                       ("ngawur", "versi")):
        assert hasil[f"status/{lama}"] == {"tab": "sistem", "sub": baru}, lama


def test_truk_tab_gone():
    """Truk is a sub-tab of Timbangan (`#timbangan-sub` = tiket, truk), not a main tab; the panel moved inside."""
    assert 'data-tab="truk"' not in HTML and 'id="sec-truk"' not in HTML
    assert re.search(r"const SUB_TIMBANGAN = \[\"tiket\", \"truk\"\];", HTML)
    bar = re.search(r'<div class="sub-tab" id="timbangan-sub" role="group">(.*?)</div>', HTML, re.S).group(1)
    assert re.findall(r'data-sub="([\w-]+)"', bar) == ["tiket", "truk"]
    assert 'truk-jumlah' not in HTML  # no count chip (owner 2026-12-14): a register total asks nothing of anyone
    # Timbangan always opens on Tiket: the part is never remembered (owner 2026-12-14).
    assert 'subTimbangan"' not in HTML and "'subTimbangan'" not in HTML
    panel = _panel("timbangan")
    assert 'data-timbang-sub="tiket"' in panel and 'data-timbang-sub="truk"' in panel
    truk = panel.split('data-timbang-sub="truk"', 1)[1]
    for id_ in ("plat", "daftar", "cetak-qr", "trucks", "qr-cetak"):
        assert f'id="{id_}"' in truk, id_
    assert 'data-dev' not in re.search(r'<section id="sec-timbangan"[^>]*>', HTML).group(0)
    assert "#tabs button[data-tab=\"truk\"]" not in HTML
    for kunci in ("subTimbangTiket", "subTimbangTruk"):
        assert HTML.count(f"{kunci}:") == 2, kunci


@butuh_node
def test_old_truk_tab_opens_timbangan_truk():
    kode = (
        f"const TAB_SAH = {json.dumps(TAB_BARU)};\n"
        + re.search(r"const LINE_KE_SETELAN = \{.*?\n\};", HTML, re.S).group(0) + "\n"
        + re.search(r"const TAB_LAMA = \{.*?\};", HTML).group(0) + "\n"
        + re.search(r"const SUB_SISTEM_LAMA = \{.*?\};", HTML).group(0) + "\n"
        + re.search(r"const SUB_STATUS_LAMA = \{.*?\};", HTML, re.S).group(0) + "\n"
        "const baca = (k, d) => d;\n" + _fungsi("tabDariSimpanan") + "\n"
        "console.log(JSON.stringify(['truk', 'timbangan'].map(tabDariSimpanan)));"
    )
    assert _node(kode) == [{"tab": "timbangan", "sub": "truk"}, {"tab": "timbangan", "sub": None}]


@butuh_node
def test_remembered_truk_under_nfc_lands_on_a_visible_tab():
    """Timbangan (with Truk inside) is hidden under `nfc` (rule 43): a remembered `truk` must fall to Grading."""
    kode = (
        f"const TAB_SAH = {json.dumps(TAB_BARU)};\n"
        + re.search(r"const LINE_KE_SETELAN = \{.*?\n\};", HTML, re.S).group(0) + "\n"
        + re.search(r"const TAB_LAMA = \{.*?\};", HTML).group(0) + "\n"
        + re.search(r"const SUB_SISTEM_LAMA = \{.*?\};", HTML).group(0) + "\n"
        + re.search(r"const SUB_STATUS_LAMA = \{.*?\};", HTML, re.S).group(0) + "\n"
        "const baca = (k, d) => d; const simpan = () => {}; const terapkanTab = () => {};\n"
        "let subSetelan = 'deteksi'; const terapkanSubSetelan = () => {}; document = { body: { dataset: {} } };\n"
        + re.search(r"const TAB_ALUR_AUTOERP = .*?;", HTML).group(0) + "\n"
        + re.search(r"const SUB_ALUR_AUTOERP = .*?;", HTML).group(0) + "\nlet alurTruk = 'autoerp';\n"
        + _fungsi("tabDariSimpanan") + _fungsi("aturAlurTruk") + "\n"
        "let tab = tabDariSimpanan('truk').tab; aturAlurTruk('nfc');\n"
        "console.log(JSON.stringify(tab));"
    )
    assert _node(kode) == "grading"


def test_antrean_holds_four_cards():
    """Antrean = the four queues as cards in a 2-column grid (one column under 900 px), the line queue
    spanning the row (owner 2026-12-14), each card keeping its inner ids; the R2 queues still say in
    words when they are not set."""
    panel = _panel("sistem")
    antrean = panel.split('data-sistem-sub="antrean"', 1)[1].split('data-sistem-sub="diagnostik"', 1)[0]
    assert 'class="antrean-grid"' in antrean
    kartu = re.findall(r'<div class="card antrean-kartu[^"]*"[^>]*>', antrean)
    assert len(kartu) == 4
    potong = re.split(r'<div class="card antrean-kartu[^"]*"', antrean)[1:]
    for isi, (judul, ids) in zip(potong, (
            ("judulAntreanLine", ("antrean-line-baris",)), ("judulAntrean", ("antrean-ringkas", "antrean-kirim-ulang", "antrean-baris")),
            ("judulManifest", ("manifest-nonaktif", "manifest-ringkas", "manifest-baris")),
            ("judulTraining", ("training-nonaktif", "training-ringkas", "training-baris"))), strict=True):
        assert f'data-t="{judul}"' in isi.split("</h2>", 1)[0], judul
        for el in ids:
            assert f'id="{el}"' in isi, (judul, el)
    assert re.search(r"\.antrean-grid \{[^}]*grid-template-columns:repeat\(2, minmax\(0, 1fr\)\)", HTML)
    assert re.search(r"@media \(max-width:900px\) \{ \.antrean-grid \{ grid-template-columns:minmax\(0, 1fr\)", HTML)
    assert "antrean-lebar" in kartu[0] and not any("antrean-lebar" in k for k in kartu[1:])
    assert re.search(r"\.antrean-lebar \{ grid-column:1 / -1; \}", HTML)


def test_line_tab_gone():
    assert 'data-tab="line"' not in HTML
    assert 'id="sec-line"' not in HTML
    assert 'id="line-sub"' not in HTML
    assert "MUAT_SUB_LINE" not in HTML and "function muatLine(" not in HTML


def test_line_screens_are_setelan_tabs_in_order():
    """Each old Line screen is a `.setelan-bagian` of its item, support-only (rule 21), with its inner
    ids kept; the Kamera item lists sumber, setelan-kamera, tampilan in that order."""
    isi = {"sumber-kamera": "sumber-kamera-panel", "setelan-kamera": "setelan-kamera-kartu",
           "model-deteksi": "model-baris", "plc": "plc-kartu", "rekam": "rekam-baris"}
    for lama, (item, tab) in KE_SETELAN.items():
        grup = HTML.split(f'<div class="setelan-grup" data-setelan-grup="{item}">', 1)[1]
        tombol = re.search(rf'<button[^>]*data-bagian="{tab}"[^>]*>', grup)
        assert tombol and 'data-dev="1"' in tombol.group(0), (lama, "tombol tab support-only")
        bagian = grup.split(f'<div class="setelan-bagian" data-bagian="{tab}" data-dev="1">', 1)
        assert len(bagian) == 2, (lama, "panel di dalam tab Setelan")
        panel = bagian[1].split(f'<div id="sub-{lama}"', 1)[1]
        assert re.match(r'[^>]*data-dev="1"', panel) and "hidden" not in panel.split(">", 1)[0]
        assert f'id="{isi[lama]}"' in panel, lama
    kamera = HTML.split('data-bagian-sub="kamera"', 1)[1].split("</div>", 1)[0]
    assert re.findall(r'data-bagian="([^"]+)"', kamera) == ["sumber", "setelan-kamera", "tampilan"]


def test_muat_tab_dan_tab_sah_memakai_nama_baru():
    tab_sah = re.search(r"const TAB_SAH = \[(.*?)\];", HTML).group(1)
    assert re.findall(r'"([^"]+)"', tab_sah) == TAB_BARU
    muat = re.search(r"const MUAT_TAB = \{(.*?)\};", HTML).group(1)
    for pasangan in ("rekap: muatRiwayat", "sistem: muatSistem", "setelan: muatSetelan"):
        assert pasangan in muat, pasangan
    assert "line:" not in muat
    bagian = re.search(r"const MUAT_BAGIAN = \{(.*?)\};", HTML, re.S).group(1)
    for kunci, fungsi in (("deteksi/model", "muatModelDeteksi"), ("kamera/sumber", "muatSumberKamera"),
                          ("kamera/setelan-kamera", "muatSetelanKamera"), ("dev/plc", "muatPlc"),
                          ("dev/rekam", "muatRekam"), ("akun", "muatAkun")):
        assert f'"{kunci}": {fungsi}' in bagian, kunci


@butuh_node
def test_old_line_names_map_into_setelan():
    kode = (
        f"const TAB_SAH = {json.dumps(TAB_BARU)};\n"
        + re.search(r"const LINE_KE_SETELAN = \{.*?\n\};", HTML, re.S).group(0) + "\n"
        + re.search(r"const TAB_LAMA = \{.*?\};", HTML, re.S).group(0) + "\n"
        + re.search(r"const SUB_SISTEM_LAMA = \{.*?\};", HTML).group(0) + "\n"
        + re.search(r"const SUB_STATUS_LAMA = \{.*?\};", HTML, re.S).group(0) + "\n"
        "const baca = (k, d) => (k === 'subLine' ? 'plc' : d);\n"
        + _fungsi("tabDariSimpanan")
        + "\nconst lama = ['riwayat','diagnostik','antrean','versi','line','plc','sumber-kamera',"
        "'model-deteksi','rekam','setelan-kamera','akun','grading','ngawur'].map(tabDariSimpanan);\n"
        "console.log(JSON.stringify([lama, LINE_KE_SETELAN]));"
    )
    lama, peta = _node(kode)
    assert lama == [
        {"tab": "rekap", "sub": None}, {"tab": "sistem", "sub": "diagnostik"},
        {"tab": "sistem", "sub": "antrean"}, {"tab": "sistem", "sub": "versi"},
        {"tab": "setelan", "sub": "plc"},  # the old `line` tab remembered `subLine` = plc
        {"tab": "setelan", "sub": "plc"}, {"tab": "setelan", "sub": "sumber-kamera"},
        {"tab": "setelan", "sub": "model-deteksi"}, {"tab": "setelan", "sub": "rekam"},
        {"tab": "setelan", "sub": "setelan-kamera"},
        {"tab": "setelan", "sub": "akun"}, {"tab": "grading", "sub": None}, {"tab": "grading", "sub": None},
    ]
    assert peta == {**{k: list(v) for k, v in KE_SETELAN.items()}, "akun": ["akun", None]}


@butuh_node
def test_plc_timer_runs_only_on_its_tab():
    """The 1 s PLC and 3 s rekam polls run only while their Setelan tab is in sight, and every switch
    (another item, another tab, another main tab) stops them. Others keep their own rules."""
    kode = (
        "const aktif = new Map(); let n = 0;\n"
        "globalThis.setInterval = (f, ms) => { aktif.set(++n, f.name + ':' + ms); return n; };\n"
        "globalThis.clearInterval = (id) => { aktif.delete(id); };\n"
        "let diagnostikTimer, antreanLineTimer, rekamTimer, plcTimer, rekapTimer, kartuTimer;\n"
        "let tab = 'grading', subSetelan = 'deteksi'; const dipilih = {};\n"
        "const bagianAktif = (grup) => dipilih[grup];\n"
        "const MUAT_TAB = { setelan: () => Promise.resolve() };\n"
        "const muatDiagnostik = () => {}, muatAntreanLine = () => {}, segarkanRekap = () => {}, muatKartu = () => {},\n"
        "  muatRekam = () => {}, segarkanPlc = () => {}, muatPlc = () => {}, muatSumberKamera = () => {}, muatAkun = () => {};\n"
        "const muatModelDeteksi = () => {}, muatSetelanKamera = () => {};\n"
        + re.search(r"const MUAT_BAGIAN = \{.*?\n\};", HTML, re.S).group(0) + "\n"
        + _fungsi("kunciBagian") + _fungsi("hentikanPollSetelan") + _fungsi("hentikanPollTab") + _fungsi("muatBagianSetelan")
        + _fungsi("bukaTabDev")
        + "\nconst hasil = [];\n"
        "function langkah(t, item, bagian, lewat) { tab = t; subSetelan = item; dipilih[item] = bagian;\n"
        "  (lewat === 'bagian' ? muatBagianSetelan : () => bukaTabDev(t))(); hasil.push([...aktif.values()]); }\n"
        "langkah('setelan', 'dev', 'plc', 'tab');\n"        # opening Setelan on the PLC tab
        "langkah('setelan', 'dev', 'rekam', 'bagian');\n"    # tab switch: PLC stops, rekam starts
        "langkah('setelan', 'dev', 'mode', 'bagian');\n"     # another tab: both stop
        "langkah('setelan', 'dev', 'plc', 'bagian');\n"
        "langkah('setelan', 'kamera', 'sumber', 'bagian');\n" # another item: stops
        "langkah('setelan', 'dev', 'plc', 'bagian');\n"
        "langkah('grading', 'dev', 'plc', 'tab');\n"          # another main tab: stops
        "console.log(JSON.stringify(hasil));"
    )
    assert _node(kode) == [
        ["segarkanPlc:1000"], ["muatRekam:3000"], [], ["segarkanPlc:1000"], [],
        ["segarkanPlc:1000"], [],
    ]


@butuh_node
def test_gate_stops_every_tab_poll():
    """A session that expires on Uji PLC, Rekam, Sistem, Rekap or Kartu NFC must not leave any tab poll
    running behind the sign-in gate: `bukaGerbang` calls the one helper `bukaTabDev` also uses."""
    assert "hentikanPollTab();" in _fungsi("bukaGerbang").replace("async function", "function")
    assert "hentikanPollTab();" in _fungsi("bukaTabDev")
    kode = (
        "const aktif = new Set(); let n = 0;\n"
        "globalThis.clearInterval = (id) => { aktif.delete(id); };\n"
        "let diagnostikTimer = ++n, antreanLineTimer = ++n, rekamTimer = ++n, plcTimer = ++n,"
        " rekapTimer = ++n, kartuTimer = ++n;\n"
        "for (let i = 1; i <= n; i++) aktif.add(i);\n"
        + _fungsi("hentikanPollSetelan") + _fungsi("hentikanPollTab")
        + "\nhentikanPollTab();\n"
        "console.log(JSON.stringify([aktif.size, diagnostikTimer, antreanLineTimer, rekamTimer, plcTimer, rekapTimer, kartuTimer]));"
    )
    assert _node(kode) == [0, None, None, None, None, None, None]


def test_diagnostik_catch_tolerates_missing_card():
    """After the gate closes the poll, a late answer must not throw on a card that is not there."""
    assert 'if (kartu && e.kode !== "belum_masuk")' in _fungsi("muatDiagnostik")


@butuh_node
def test_timer_ikut_tab_utama():
    """Diagnostik and the line queue in Sistem, Rekap every 15 s, Kartu NFC every 3 s; no other tab runs a timer."""
    kode = (
        "const jalan = []; let n = 0;\n"
        "globalThis.setInterval = (f, ms) => { jalan.push(f.name + ':' + ms); return ++n; };\n"
        "globalThis.clearInterval = () => {};\n"
        "let diagnostikTimer, antreanLineTimer, rekamTimer, plcTimer, rekapTimer, kartuTimer;\n"
        "const MUAT_TAB = {}; const muatDiagnostik = () => {}, muatAntreanLine = () => {},"
        " segarkanRekap = () => {}, muatKartu = () => {}, muatBagianSetelan = () => {};\n"
        + _fungsi("hentikanPollSetelan") + _fungsi("hentikanPollTab") + _fungsi("bukaTabDev")
        + "\nconst hasil = {};\n"
        "for (const t of ['sistem', 'rekap', 'kartu', 'grading']) {\n"
        "  jalan.length = 0; bukaTabDev(t); hasil[t] = [...jalan]; }\n"
        "console.log(JSON.stringify(hasil));"
    )
    assert _node(kode) == {
        "sistem": ["muatDiagnostik:5000", "muatAntreanLine:5000"],
        "rekap": ["segarkanRekap:15000"], "kartu": ["muatKartu:3000"], "grading": [],
    }


def test_setelan_tab_switch_loads_its_screen():
    item = HTML.split('$("setelan-menu").addEventListener("click"', 1)[1].split("\n});", 1)[0]
    assert "muatBagianSetelan()" in item
    bagian = HTML.split('document.querySelectorAll("#sec-setelan [data-bagian-sub]").forEach((bar) => bar.addEventListener("click"', 1)[1]
    assert "muatBagianSetelan()" in bagian.split("\n}));", 1)[0]
    assert 'if (namaTab === "setelan") muatBagianSetelan();' in _fungsi("bukaTabDev")
    # A refused Simpan jumps the view through `tampilkanBagian`: the 1 s and 3 s polls must follow it.
    assert "muatBagianSetelan();" in _fungsi("tampilkanBagian")
    # The old Line timers are gone from `bukaTabDev` itself.
    assert "subLine" not in _fungsi("bukaTabDev")


def test_pantau_model_berhenti_kalau_tab_setelan_pindah():
    assert 'kunciBagian() !== "deteksi/model"' in HTML


# ── Rekap: hari ini, per truk, tetap segar ────────────────────────────────


def test_rekap_dibuka_di_hari_ini_per_truk():
    assert re.search(r'^let riwayatTampilan = "truk";', HTML, re.M)
    assert "hariKerja = s.work_date" in _fungsi("refresh")
    assert "riwayatFilter = { dari: hariKerja, sampai: hariKerja }" in _fungsi("muatRiwayat")
    cepat = re.findall(r'data-cepat="([^"]+)"', HTML)
    assert cepat[0] == "hariini"


@butuh_node
def test_tombol_hari_ini_dan_rentangnya():
    kode = (
        _fungsi("tambahHari") + _fungsi("rentangCepat") + _fungsi("cepatAktif")
        + "\nconsole.log(JSON.stringify([rentangCepat('hariini', '2026-09-28'),"
        " cepatAktif('2026-09-28', '2026-09-28', '2026-09-28', null),"
        " cepatAktif('2026-09-01', '2026-09-01', '2026-09-01', 'bulanini'),"
        " cepatAktif('2026-09-01', '2026-09-01', '2026-09-01', null)]));"
    )
    assert _node(kode) == [["2026-09-28", "2026-09-28"], "hariini", "bulanini", "hariini"]


@butuh_node
def test_rekap_hari_ini_segar_sendiri_tanpa_mengganggu_isian():
    """Tab Rekap lama segar tiap 15 detik. Sekarang hanya kalau rentangnya memuat hari ini,
    tabnya sedang dibuka, dan tanggal di kotak belum diubah (yang sedang diketik tidak
    boleh tertimpa)."""
    kode = (
        "let tab, riwayatFilter, riwayatHariIni; let dipanggil = 0; const nilai = {};\n"
        "const $ = (id) => ({ value: nilai[id] });\n"
        "const muatRiwayat = () => { dipanggil += 1; };\n"
        + _fungsi("segarkanRekap")
        + "\nconst hasil = [];\n"
        "function coba(t, f, h, dari, sampai) { tab = t; riwayatFilter = f; riwayatHariIni = h;"
        " nilai['riwayat-dari'] = dari; nilai['riwayat-sampai'] = sampai; dipanggil = 0;"
        " segarkanRekap(); hasil.push(dipanggil); }\n"
        "const hari = { dari: '2026-09-28', sampai: '2026-09-28' };\n"
        "coba('rekap', hari, '2026-09-28', '2026-09-28', '2026-09-28');\n"
        "coba('grading', hari, '2026-09-28', '2026-09-28', '2026-09-28');\n"
        "coba('rekap', { dari: '2026-09-01', sampai: '2026-09-20' }, '2026-09-28', '2026-09-01', '2026-09-20');\n"
        "coba('rekap', hari, '2026-09-28', '2026-09-20', '2026-09-28');\n"
        "coba('rekap', null, '2026-09-28', '', '');\n"
        "console.log(JSON.stringify(hasil));"
    )
    assert _node(kode) == [1, 0, 0, 0, 0]


def test_kamus_tab_baru_dua_bahasa():
    for bahasa in ("id", "en"):
        isi = _kamus(bahasa)
        for kunci in ("judulSistem", "riwayatHariIni", "tabTampilan"):
            assert f"{kunci}:" in isi, f"KAMUS.{bahasa} belum punya {kunci}"


def test_setelan_form_does_not_stretch_source_radios_or_section_grid():
    """Seen by eye 2026-12-13: `.setelan-form input { width:100% }` stretched the Sumber Kamera radios,
    and an implicit `auto` column let the Rekam table push the section past the card when narrow."""
    assert '.sumber-baris :is(input[type="radio"], input[type="checkbox"])' in HTML
    assert re.search(r"\.setelan-bagian-isi \{ display:grid; grid-template-columns:minmax\(0, 1fr\);", HTML)
    # CI 2026-12-14: the same implicit column one level up let the Akun table widen a 1024 px screen.
    assert re.search(r"#sec-setelan \.setelan-kanan \{ display:grid; grid-template-columns:minmax\(0, 1fr\);", HTML)
