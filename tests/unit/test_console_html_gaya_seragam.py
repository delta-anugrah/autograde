"""PR 5 (one page style): one card base, one chip for filters, one empty state."""
from __future__ import annotations

import re

from konsol_js import HTML


def _css_aturan() -> list[tuple[str, str]]:
    css = HTML.split("<style>", 1)[1].split("</style>", 1)[0]
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return re.findall(r"([^{}@]+)\{([^{}]*)\}", css)


def test_cards_share_one_base():
    """The card look (radius, border, shadow) is `.card` alone: the papan, NFC result and Antrean
    cards add a class to it instead of drawing their own box. Panels, tables and forms are
    other components and stay as they are."""
    for pemilih, isi in _css_aturan():
        if re.search(r"kartu", pemilih) and "border-radius" in isi:
            assert re.fullmatch(r"\s*\.card\s*", pemilih), pemilih
    assert "border-radius:var(--r-kartu)" in next(i for p, i in _css_aturan() if p.strip() == ".card")
    for kelas in ("papan-kartu", "kartu-hasil"):
        aturan = next(isi for p, isi in _css_aturan() if re.fullmatch(rf"\s*\.{kelas}\s*", p))
        assert "border-radius" not in aturan and "border:" not in aturan, kelas
    # `.card` is declared after `.papan-kartu`: only a two-class rule keeps the papan tint.
    assert re.search(r"\.card\.papan-kartu\s*\{[^}]*background:var\(--panel2\)", HTML)
    assert 'class="card papan-kartu"' in HTML
    assert 'class="card kartu-hasil"' in HTML and '"card kartu-hasil "' in HTML


def test_filters_use_one_chip():
    for pemilih in (".riwayat-cepat button.aktif", ".log-level button", "#log-level button"):
        assert pemilih not in HTML, pemilih
    assert HTML.count('class="chip saring"') >= 8  # 5 ranges + 3 log levels
    for sumber in ('b.setAttribute("aria-pressed", String(b.dataset.cepat === aktif))',
                   'x.setAttribute("aria-pressed", String(x === b))'):
        assert sumber in HTML, sumber
    assert 'classList.toggle("aktif", b.dataset.cepat' not in HTML
    assert "data-ikon" not in re.search(r'<span class="log-level".*?</span>', HTML, re.S).group(0)


def test_empty_rows_use_barisKosong():
    """Every `colspan=` row template lives in barisKosong, except the model refusal row (a refusal,
    not an empty list) and the rows that carry data or a form."""
    ada = {m.group(0)[:60] for m in re.finditer(r"<td[^>]*colspan=[^>]*class=\"kosong[^>]*>", HTML)}
    assert ada == {'<td colspan="${lebar}" class="kosong">',
                   '<td colspan="5" class="kosong bungkus">'}, ada
    assert 'class="papan-kosong"' not in HTML and "antrean-kosong" not in HTML.split("</style>", 1)[1]
    assert "td.kosong, p.kosong" in HTML
    for kunci in ("gagalDiagnostik", "gagalPlc"):  # a load error must not look like "no data" (F4)
        assert f'<p class="muted">${{esc(t("{kunci}"))}}' in HTML, kunci
    for kunci in ("antreanBongkarKosong", "papanKosong"):
        assert re.search(rf'<p class="kosong">\$\{{esc\(t\("{kunci}"\)\)\}}', HTML), kunci
