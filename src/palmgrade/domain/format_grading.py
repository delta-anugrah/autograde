"""The grading number format (Developer hub, 2026-12-03, rule 41): a template, pure.

`{ALAT}-{YYMMDD}-{NNN}` gives `AG01-261202-007`. Tokens: `{ALAT}` (device code), `{YYYY}`,
`{YY}`, `{MM}`, `{DD}`, `{YYMMDD}`, `{YYYYMMDD}` and `{N...}` (the counter, as wide as the number
of N, never cut when it grows past that). Between tokens only upper-case letters, digits, `-`, `_`
and `/`: the number goes onto a card and into the client's SQLite file, so a mill code or a tablet
number is written as literal digits (`22{YY}02{NNNNNN}` gives `222602000001`, the Gradis shape).

The date part decides the counter's period (`periode_urut`): with the full date (day, month and
year) the counter (`nfc_urut`) restarts every working day; with the year but not the full date it
runs on through the year (2026-12-10, the client's handheld numbers). A format without the year,
or without the counter, draws the same number twice and is refused.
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
#: The counter width the length check assumes at least, per period: 9,999 trips a day, 999,999
#: a year (about 33 a day is 12,000 a year, already past 9,999), skipped numbers included.
URUT_TERLEBAR_MIN = 4
URUT_TERLEBAR_MIN_TAHUN = 6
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
_TAHUN = {"YYYY", "YY", "YYMMDD", "YYYYMMDD"}

#: The counter's period, as `jenis_periode` names it (the hub preview words its sentence from it).
PERIODE_HARI = "hari"
PERIODE_TAHUN = "tahun"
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


def _token(format_: str) -> set[str]:
    return set(_TOKEN.findall(format_))


def _ada_tanggal_lengkap(token: set[str]) -> bool:
    if token & {"YYMMDD", "YYYYMMDD"}:
        return True
    return bool(token & {"YYYY", "YY"}) and "MM" in token and "DD" in token


def jenis_periode(format_: str) -> str:
    """`PERIODE_HARI` when the format carries the full date, else `PERIODE_TAHUN`."""
    return PERIODE_HARI if _ada_tanggal_lengkap(_token(format_)) else PERIODE_TAHUN


def periode_urut(format_: str, work_date: str) -> str:
    """The period the counter runs in for `work_date` (`YYYY-MM-DD`): the working day itself
    for a daily counter, else its year (`YYYY`). The key of `nfc_urut`."""
    return work_date if jenis_periode(format_) == PERIODE_HARI else work_date[0:4]


def baca_format(format_: str | None) -> str:
    """The template as stored (spaces around dropped), or `InvalidInput` with its own code."""
    teks = (format_ or "").strip()
    if len(teks) > PANJANG_FORMAT_MAKS:
        raise InvalidInput(FORMAT_TERLALU_PANJANG, "format terlalu panjang")
    bagian = _bagian(teks)
    token = {t for jenis, t in bagian if jenis == "tok"}
    if not token & _TAHUN:
        raise InvalidInput(FORMAT_TANPA_TANGGAL, "format harus memuat tahun")
    lebar = [len(t) for t in token if _URUT.fullmatch(t)]
    if not lebar:
        raise InvalidInput(FORMAT_TANPA_URUT, "format harus memuat nomor urut {N}")
    # The counter is never cut, so a narrow {N} still grows: checked at the widest it can reach
    # in its period.
    paling_sedikit = URUT_TERLEBAR_MIN if _ada_tanggal_lengkap(token) else URUT_TERLEBAR_MIN_TAHUN
    if len(nomor(teks, _ALAT_TERPANJANG, _TANGGAL_TERPANJANG, 10 ** max(max(lebar), paling_sedikit) - 1)) > PANJANG_NOMOR_MAKS:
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
    """The first number of a period (day or year), for the live preview on the screen."""
    return nomor(format_, alat, work_date, 1)
