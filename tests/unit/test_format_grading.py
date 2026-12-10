"""The grading number format (Developer hub, 2026-12-03): parser and formatter, pure.

The counter (`nfc_urut`) restarts every working day when the format carries the full date, and
runs on through the year when it carries the year only (the Gradis shape, 2026-12-10). A format
without the year or without the counter would draw the same number twice: both are refused. The
default format reproduces the number every card in the field already carries.
"""
from __future__ import annotations

import pytest

from palmgrade.domain import format_grading as f
from palmgrade.domain.kartu_nfc import nomor_grading as nomor_lama
from palmgrade.domain.operator_error import (
    CODES,
    FORMAT_KARAKTER_TIDAK_SAH,
    FORMAT_TANPA_TANGGAL,
    FORMAT_TANPA_URUT,
    FORMAT_TERLALU_PANJANG,
    FORMAT_TOKEN_ASING,
    InvalidInput,
)


def test_the_default_format_is_todays_number():
    assert f.FORMAT_BAWAAN == "{ALAT}-{YYMMDD}-{NNN}"
    assert f.nomor(f.FORMAT_BAWAAN, "AG01", "2026-12-02", 7) == "AG01-261202-007"
    assert nomor_lama("AG01", "2026-12-02", 7) == "AG01-261202-007"


@pytest.mark.parametrize(("format_", "hasil"), [
    ("{ALAT}-{YYYYMMDD}-{NNNN}", "AG01-20261202-0007"),
    ("{ALAT}/{YYYY}/{MM}/{DD}/{NN}", "AG01/2026/12/02/07"),
    ("GR_{DD}{MM}{YY}_{N}", "GR_021226_7"),
    ("{YYMMDD}{NNN}", "261202007"),
])
def test_every_token(format_, hasil):
    assert f.nomor(f.baca_format(format_), "AG01", "2026-12-02", 7) == hasil


def test_a_counter_past_its_width_grows_instead_of_wrapping():
    assert f.nomor(f.FORMAT_BAWAAN, "AG01", "2026-12-02", 1234) == "AG01-261202-1234"


def test_spaces_around_are_dropped():
    assert f.baca_format("  {ALAT}-{YYMMDD}-{NNN} ") == "{ALAT}-{YYMMDD}-{NNN}"


@pytest.mark.parametrize(("format_", "kode"), [
    ("{ALAT}-{NNN}", FORMAT_TANPA_TANGGAL),
    ("{ALAT}-{MM}{DD}-{NNN}", FORMAT_TANPA_TANGGAL),  # no year: repeats every year
    ("{ALAT}-{DD}-{NNN}", FORMAT_TANPA_TANGGAL),  # a day without a year: the counter scope is unknown
    ("{ALAT}-{YYMMDD}", FORMAT_TANPA_URUT),
    ("{ALAT}-{YYMMDD}-{XYZ}", FORMAT_TOKEN_ASING),
    ("{ALAT}-{yymmdd}-{NNN}", FORMAT_TOKEN_ASING),
    ("{ALAT} {YYMMDD} {NNN}", FORMAT_KARAKTER_TIDAK_SAH),
    ("{ALAT}.{YYMMDD}.{NNN}", FORMAT_KARAKTER_TIDAK_SAH),
    ("{ALAT}-{YYMMDD-{NNN}", FORMAT_KARAKTER_TIDAK_SAH),
    # Upper case only: `ag-...` and `AG-...` would be two numbers to us and one to a
    # case-blind reader (review 2026-12-04).
    ("ag-{YYMMDD}-{NNN}", FORMAT_KARAKTER_TIDAK_SAH),
    ("", FORMAT_TANPA_TANGGAL),
    ("{ALAT}-{YYYYMMDD}-PANJANG-SEKALI-{NNNNNN}", FORMAT_TERLALU_PANJANG),
])
def test_a_format_that_could_repeat_or_break_is_refused(format_, kode):
    with pytest.raises(InvalidInput) as e:
        f.baca_format(format_)
    assert e.value.code == kode
    assert kode in CODES


def test_the_length_is_checked_with_the_longest_device_code_and_the_widest_counter():
    # Whatever code is in force now: a later GRADING_NO_PREFIX may be 8 characters (review 2026-12-04).
    # 8 + 1 + 8 + 1 + 14 = 32: fits. One more N would pass 32 once the counter is that wide.
    assert f.baca_format("{ALAT}-{YYYYMMDD}-{NNNNNNNNNNNNNN}")
    with pytest.raises(InvalidInput):
        f.baca_format("{ALAT}-{YYYYMMDD}-{NNNNNNNNNNNNNNN}")


def test_a_narrow_counter_is_checked_at_four_digits_because_it_grows():
    # {N} is never cut: the 10th trip of a day draws two digits. Checked at 9999 trips a day.
    # 8 + 1 + 8 + 1 + 10 + 1 = 29, plus 1 digit = 30, plus 4 digits = 33: refused.
    with pytest.raises(InvalidInput) as e:
        f.baca_format("{ALAT}-{YYYYMMDD}-ABCDEFGHIJ-{N}")
    assert e.value.code == FORMAT_TERLALU_PANJANG
    assert f.baca_format("{ALAT}-{YYYYMMDD}-ABCDEFG-{N}")


def test_the_preview_is_the_first_number_of_a_day():
    assert f.contoh(f.FORMAT_BAWAAN, "AG01", "2026-12-03") == "AG01-261203-001"


# ------------------------------------------------- the Gradis shape (sawit K4, K26, 2026-12-10)

GRADIS = "22{YY}02{NNNNNN}"


def test_the_gradis_shape_is_mill_year_tablet_and_a_six_digit_serial():
    assert f.baca_format(GRADIS) == GRADIS
    assert f.nomor(GRADIS, "AG01", "2026-12-10", 8028) == "222602008028"
    assert f.contoh(GRADIS, "AG01", "2026-12-10") == "222602000001"


@pytest.mark.parametrize(("format_", "periode"), [
    (f.FORMAT_BAWAAN, "2026-12-10"),
    ("{ALAT}/{YYYY}/{MM}/{DD}/{NN}", "2026-12-10"),
    (GRADIS, "2026"),
    ("{ALAT}-{YYYY}-{NNNNN}", "2026"),
    # A month without a day is not a full date: the counter runs on through the year, so the
    # number stays unique although it shows the month.
    ("{ALAT}-{YYYY}{MM}-{NNN}", "2026"),
])
def test_the_counter_runs_per_day_with_the_full_date_and_per_year_otherwise(format_, periode):
    assert f.periode_urut(format_, "2026-12-10") == periode
    assert f.jenis_periode(format_) == (f.PERIODE_HARI if len(periode) == 10 else f.PERIODE_TAHUN)


def test_a_yearly_counter_is_checked_at_six_digits_because_it_grows_all_year():
    # About 33 gradings a day is 12,000 a year: past 9,999. 8 + 1 + 4 + 1 + 12 + 6 = 32 fits;
    # one more literal letter passes 32 once the counter reaches six digits.
    assert f.baca_format("{ALAT}-{YYYY}-ABCDEFGHIJKL{N}")
    with pytest.raises(InvalidInput) as e:
        f.baca_format("{ALAT}-{YYYY}-ABCDEFGHIJKLM{N}")
    assert e.value.code == FORMAT_TERLALU_PANJANG
