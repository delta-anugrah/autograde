"""One row per setting (2026-12-11): label and help on the left, the control in a column on the
right. Every field of the forms keeps its id; only the markup around it moved."""
from __future__ import annotations

import re
from html.parser import HTMLParser

from konsol_js import HTML

SETELAN = HTML.split('<section id="sec-setelan"', 1)[1].split('<section id="sec-sistem"', 1)[0]
FORMS = ("setform-utama", "setform-penugasan", "setform-scanner", "setform-slip", "setform-harikerja")
VOID = {"input", "br", "hr", "img", "meta", "link"}


class _Pohon(HTMLParser):
    """Collects the controls of the given forms with their open ancestors' classes."""

    def __init__(self) -> None:
        super().__init__()
        self.tumpukan: list[tuple[str, set[str], str]] = []
        self.kontrol: list[tuple[str, str, bool]] = []  # (tag, id, has a .setelan-baris ancestor)
        self.di_form = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        kelas = set((a.get("class") or "").split())
        if a.get("id") in FORMS:
            self.di_form = True
        if self.di_form and (tag == "input" or "pilih" in kelas or "saklar" in kelas):
            # The five screens moved from the Line tab (`#sub-*`) keep their own markup and buttons.
            if not any(i.startswith("sub-") for _, _, i in self.tumpukan):
                ada = any("setelan-baris" in k for _, k, _ in self.tumpukan)
                self.kontrol.append((tag, a.get("id") or "", ada))
        if tag not in VOID:
            self.tumpukan.append((tag, kelas, a.get("id") or ""))

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        while self.tumpukan:
            t, _, i = self.tumpukan.pop()
            if i in FORMS:
                self.di_form = False
            if t == tag:
                break


def test_every_setelan_field_sits_in_a_row():
    p = _Pohon()
    p.feed(SETELAN)
    assert len(p.kontrol) >= 25, len(p.kontrol)
    luar = [(t, i) for t, i, ada in p.kontrol if not ada]
    assert not luar, luar


def test_row_control_column_width():
    assert "minmax(340px, 36%)" in HTML
    css = re.search(r"\.setelan-baris \{([^}]*)\}", HTML)
    assert css and "display:grid" in css.group(1)


def test_one_column_under_700px():
    bagian = re.search(r"@media \(max-width:700px\) \{[^@]*\.setelan-baris[^@]*\}", HTML)
    assert bagian and "grid-template-columns:minmax(0, 1fr)" in bagian.group(0)


def test_line_choice_uses_check_chips():
    penugasan = SETELAN.split('id="setform-penugasan"', 1)[1].split('id="setform-scanner"', 1)[0]
    assert 'id="set-otomatis-lines"' in penugasan
    muat = HTML.split("async function muatPenugasan()", 1)[1].split("\n}", 1)[0]
    assert 'class="chip"' in muat and "aria-pressed" in muat and 'type="checkbox"' not in muat
    simpan = HTML.split("if (ubah.penugasan) {", 1)[1][:400]
    assert '[aria-pressed="true"]' in simpan and ":checked" not in simpan


def test_truk_and_harian_blocks_carry_a_group_heading():
    for form, kunci in (("setform-penugasan", "grupPenugasan"), ("setform-scanner", "grupScanner"),
                        ("setform-slip", "grupSlip"), ("setform-harikerja", "grupHariKerja")):
        isi = SETELAN.split(f'id="{form}"', 1)[1].split('class="setelan-form"', 1)[0]
        assert f'data-t="{kunci}"' in isi, form
    for kunci in ("grupPenugasan", "grupScanner", "grupSlip", "grupHariKerja"):
        assert len(re.findall(rf"\b{kunci}:", HTML)) == 2, kunci  # id + en, reused not duplicated


def test_one_group_items_and_danger_zone_have_no_group_heading():
    assert "setelan-grup-judul" not in SETELAN.split('data-setelan-grup="deteksi"', 1)[1].split("setform-penugasan", 1)[0]
    assert "setelan-grup-judul" not in SETELAN.split('id="setform-bahaya"', 1)[1]


def test_open_danger_item_stays_red():
    assert re.search(r'\.setelan-menu button\.bahaya\[aria-current="page"\] \{[^}]*--danger-fg', HTML)
