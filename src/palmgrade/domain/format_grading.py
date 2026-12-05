"""The grading number format (Developer hub, 2026-12-03, rule 41): a template, pure.

`{ALAT}-{YYMMDD}-{NNN}` gives `AG01-261202-007`. Tokens: `{ALAT}` (device code), `{YYYY}`,
`{YY}`, `{MM}`, `{DD}`, `{YYMMDD}`, `{YYYYMMDD}` and `{N...}` (the day's counter, as wide as the
number of N, never cut when it grows past that). Between tokens only upper-case letters, digits,
`-`, `_` and `/`: the number goes onto a card and into the client's SQLite file.

The counter (`nfc_urut`) restarts every working day, so a format must carry the day, the month
and the year, and the counter; anything less draws the same number twice and is refused.
"""
from __future__ import annotations

import re

from .operator_error import (
    FORMAT_KARAKTER_TIDAK_SAH,
    FORMAT_TANPA_TANGGAL,
    FORMAT_TANPA_URUT,
    FORMAT_TERLALU_PANJANG,
    FORMAT_TOKEN_ASING,
    InvalidInput,
)

FORMAT_BAWAAN = "{ALAT}-{YYMMDD}-{NNN}"
PANJANG_NOMOR_MAKS = 32
#: The counter width the length check assumes at least: 9,999 trips a day (and skipped numbers).
URUT_TERLEBAR_MIN = 4
#: Long enough for any sane template; the rendered length is checked on its own.
PANJANG_FORMAT_MAKS = 64
#: Worst case for the length check: the widest date and the counter at its full width.
_TANGGAL_TERPANJANG = "2026-12-31"
#: And the longest device code (`GRADING_NO_PREFIX` or the screen allow 8): a later code
#: change must never push a saved format past 32 characters.
_ALAT_TERPANJANG = "X" * 8

_TOKEN = re.compile(r"\{([^{}]*)\}")
#: Upper case only: `ag-...` and `AG-...` would be two numbers here and one to a case-blind reader.
_LITERAL = re.compile(r"[A-Z0-9_/\-]*")
_TANGGAL = {"YYYY", "YY", "MM", "DD", "YYMMDD", "YYYYMMDD"}
_URUT = re.compile(r"N+")


def _bagian(format_: str) -> list[tuple[str, str]]:
    """The template as (kind, text) pieces: `lit` or `tok`. Refuses a stray brace or a
    character outside the literal set."""
    bagian: list[tuple[str, str]] = []
    posisi = 0
    for m in _TOKEN.finditer(format_):
        bagian.append(("lit", format_[posisi:m.start()]))
        bagian.append(("tok", m.group(1)))
        posisi = m.end()
    bagian.append(("lit", format_[posisi:]))
    for jenis, teks in bagian:
        if jenis == "lit" and not _LITERAL.fullmatch(teks):
            raise InvalidInput(FORMAT_KARAKTER_TIDAK_SAH, "format memuat karakter yang tidak boleh")
        if jenis == "tok" and teks not in _TANGGAL and teks != "ALAT" and not _URUT.fullmatch(teks):
            raise InvalidInput(FORMAT_TOKEN_ASING, "format memuat token yang tidak dikenal")
    return bagian


def _ada_tanggal_lengkap(token: set[str]) -> bool:
    if token & {"YYMMDD", "YYYYMMDD"}:
        return True
    return bool(token & {"YYYY", "YY"}) and "MM" in token and "DD" in token


def baca_format(format_: str | None) -> str:
    """The template as stored (spaces around dropped), or `InvalidInput` with its own code."""
    teks = (format_ or "").strip()
    if len(teks) > PANJANG_FORMAT_MAKS:
        raise InvalidInput(FORMAT_TERLALU_PANJANG, "format terlalu panjang")
    bagian = _bagian(teks)
    token = {t for jenis, t in bagian if jenis == "tok"}
    if not _ada_tanggal_lengkap(token):
        raise InvalidInput(FORMAT_TANPA_TANGGAL, "format harus memuat hari, bulan dan tahun")
    lebar = [len(t) for t in token if _URUT.fullmatch(t)]
    if not lebar:
        raise InvalidInput(FORMAT_TANPA_URUT, "format harus memuat nomor urut {N}")
    # The counter is never cut, so a narrow {N} still grows: checked at `URUT_TERLEBAR_MIN` digits.
    if len(nomor(teks, _ALAT_TERPANJANG, _TANGGAL_TERPANJANG, 10 ** max(max(lebar), URUT_TERLEBAR_MIN) - 1)) > PANJANG_NOMOR_MAKS:
        raise InvalidInput(FORMAT_TERLALU_PANJANG, "nomor grading lebih dari 32 karakter")
    return teks


def nomor(format_: str, alat: str, work_date: str, urut: int) -> str:
    """The grading number of `urut` on `work_date` (`YYYY-MM-DD`). The format was checked by
    `baca_format` when it was saved."""
    nilai = {
        "ALAT": alat,
        "YYYY": work_date[0:4],
        "YY": work_date[2:4],
        "MM": work_date[5:7],
        "DD": work_date[8:10],
    }
    nilai["YYMMDD"] = nilai["YY"] + nilai["MM"] + nilai["DD"]
    nilai["YYYYMMDD"] = nilai["YYYY"] + nilai["MM"] + nilai["DD"]

    def isi(m: re.Match[str]) -> str:
        t = m.group(1)
        return f"{urut:0{len(t)}d}" if _URUT.fullmatch(t) else nilai[t]

    return _TOKEN.sub(isi, format_)


def contoh(format_: str, alat: str, work_date: str) -> str:
    """The first number of a day, for the live preview on the screen."""
    return nomor(format_, alat, work_date, 1)
