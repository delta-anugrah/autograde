"""Scanner QR switch on the screen (2026-10-05): the scan field (one since 2026-10-06)
ships `hidden`, the 2 s poll shows it when support turned the switch on."""
from __future__ import annotations

import re
from pathlib import Path

HTML = (Path(__file__).resolve().parents[2] / "src/palmgrade/static/console.html").read_text(
    encoding="utf-8"
)


def _fungsi(nama: str) -> str:
    mulai = re.search(rf"(async )?function {nama}\(", HTML).start()
    return HTML[mulai : HTML.index("\n}\n", mulai)]


def test_saklar_memunculkan_grup_kolom_scan():
    assert '$("scan-otomatis-grup")' in _fungsi("tampilkanKolomScan")
    assert "KOLOM_SCAN" not in HTML


def test_polling_menampilkan_kolom_dan_server_lama_berarti_mati():
    # `=== true`: a server older than the screen has no field, and that must read as off.
    # Off as well while the truck flow is the NFC card (rule 43).
    assert 'tampilkanKolomScan(s.scanner_qr === true && alurTruk !== "nfc")' in _fungsi("refresh")


def test_hidden_cuma_ditulis_kalau_berubah():
    # F9: writing the same value every 2 s is noise, and a re-hide mid-scan loses the input.
    assert "if (grup.hidden === !aktif) return;" in _fungsi("tampilkanKolomScan")


def test_setelan_punya_saklar_disimpan_bilah_simpan():
    assert '<input id="set-scanner" type="checkbox">' in HTML
    assert "set-scanner-simpan" not in HTML, "saved by the one save bar since 2026-12-11"
    assert '"/api/console/dev/scanner-qr"' in _fungsi("muatScanner")
    assert "await muatScanner();" in HTML
    # Its own form, shown with Penugasan line under the Truk & antrean item.
    assert 'truk: ["setform-penugasan", "setform-scanner"]' in HTML


def test_simpan_scanner_lewat_denganSibuk_dan_refresh():
    mulai = HTML.index('$("set-simpan").addEventListener("click"')
    blok = HTML[mulai : HTML.index("\n});", mulai)]
    scanner = blok.split("if (ubah.scanner) {", 1)[1].split("\n      }", 1)[0]
    assert '"/api/console/dev/scanner-qr"' in scanner and blok.index("denganSibuk(") < blok.index("if (ubah.scanner) {")
    # Through the refresh queue like the sibling switches: a poll that read /state before the
    # POST committed must not land after it and flip the fields back for 2 s.
    assert "ubah.scanner || ubah.slip || ubah.cutoff) await refresh();" in blok
    assert "tampilkanKolomScan(" not in blok


def test_kata_layar_ada_di_dua_bahasa():
    for kunci in ("grupScanner", "labelScanner", "bantuScanner"):
        assert len(re.findall(rf"\b{kunci}:", HTML)) == 2, kunci
