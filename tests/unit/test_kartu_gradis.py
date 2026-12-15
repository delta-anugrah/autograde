"""The client's real card text (sawit docs/klien-gradis/GRADIS-GRADING-DB-FORMAT.md §6).

Fixtures copy the shape of the four cards dumped 2026-12-15 (SPB estate, SPB plasma, outside
supplier ticket, graded card), with made-up numbers, plates and names.
"""
import pytest

from palmgrade.domain import kartu_gradis as kg
from palmgrade.domain.operator_error import InvalidInput

SPB_ESTATE = (
    '{"dno^042601000123~vid^LT-X101~did^10000001~drv^SOPIR SATU`~est^ABC~prc^FFBR~prt^PR42~dnt":1,'
    '"ldd^07\\/12\\/2026~sno^123456~gno^~items":[["01041A~235~0"&"03045A~5~0"]],'
    '"hsh^1130244abc"}'
)
TIKET = (
    '{"dno^222641000456~vid^KT1234AB~drv^Sopir~sup^K03~prc^FFBR~prt^PR01~dnt":3,'
    '"ldd^08\\/12\\/2026~sno^123456~gno^~ffb":0,"lf":0,"hsh^83fe84e9"}'
)
SUDAH_DIGRADING = (
    '{"dno^042601000124~vid^DP1111AA~did^~drv^SOPIR~est^ABC~prc^FFBR~prt^PR42~dnt":1,'
    '"ldd^07\\/12\\/2026~sno^123456~gno^222602021651~hsh^ec713f75"}'
)


def test_an_estate_spb_card():
    isi = kg.baca_isi_kartu(SPB_ESTATE)
    assert (isi.nomor, isi.jenis, isi.plat, isi.kode_supplier, isi.estate, isi.gno) == (
        "042601000123", kg.JENIS_SPB, "LT-X101", "", "ABC", None)


def test_an_outside_supplier_card_carries_a_weighbridge_ticket():
    isi = kg.baca_isi_kartu(TIKET)
    assert (isi.nomor, isi.jenis, isi.plat, isi.kode_supplier, isi.estate) == (
        "222641000456", kg.JENIS_TIKET, "KT1234AB", "K03", "")


def test_a_graded_card_answers_its_grading_number():
    assert kg.baca_isi_kartu(SUDAH_DIGRADING).gno == "222602021651"


def test_a_bare_number_is_an_spb_as_before():
    isi = kg.baca_isi_kartu(" spb/afd1/0007 ")
    assert (isi.nomor, isi.jenis, isi.plat, isi.gno) == ("SPB/AFD1/0007", kg.JENIS_SPB, "", None)


@pytest.mark.parametrize("teks, nomor", [
    ("0426010027675", "042601002767"),   # receipt print: EAN-13 check digit 5 dropped
    ("0426010027670", "0426010027670"),  # wrong check digit: not ours to cut, kept
    ("042601002767", "042601002767"),
])
def test_a_printed_13_digit_spb_loses_its_check_digit(teks, nomor):
    assert kg.baca_isi_kartu(teks).nomor == nomor


@pytest.mark.parametrize("teks", [
    "{", '{"vid^X~est^A"}', '{"dno^~est^A"}', "{" + "x" * 5000 + "}", '["dno^1"]', "",
])
def test_an_unreadable_card_is_refused(teks):
    with pytest.raises(InvalidInput) as e:
        kg.baca_isi_kartu(teks)
    assert e.value.code == "spb_tidak_sah"


def test_the_tap_field_takes_a_whole_card_text():
    from pathlib import Path
    html = (Path(__file__).parents[2] / "src/palmgrade/static/console.html").read_text(encoding="utf-8")
    assert f'<input id="kartu-spb" autocomplete="off" maxlength="{kg.PANJANG_ISI_MAKS}"' in html
