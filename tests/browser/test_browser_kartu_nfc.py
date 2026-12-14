"""Grading by NFC card on the real screen (client trial 2026-12-02, rule 41).

A console of its own with NFC_READER=dummy: the Kartu NFC tab shows, a typed SPB stands for a
card put on the reader, tap 1 starts on the lines that answer (line-3 is offline), a second
tap at once is refused, and tap 2 writes the grading number to the dummy card. The session
console (NFC off, the shipped default) keeps the tab hidden.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Any

import pytest
from harness import KonsolUji
from langkah import OPERATOR, SUPPORT, buka_setelan, buka_tab, kamus, masuk
from playwright.sync_api import expect

# A card left on the reader is refused for 5 s (`JEDA_MINIMUM_DETIK`); waited on the page clock.
JEDA_TAP_MS = 5_500


def _tap(halaman, spb: str) -> None:
    halaman.fill("#kartu-spb", spb)
    halaman.press("#kartu-spb", "Enter")


def test_tab_tersembunyi_selama_nfc_mati(halaman):
    masuk(halaman, OPERATOR)
    expect(halaman.locator('#tabs [data-tab="kartu"]')).to_be_hidden()


class TestKartuNfc:
    @pytest.fixture(scope="class")
    def konsol(self, tmp_path_factory: pytest.TempPathFactory, lines: dict[str, Any]) -> Iterator[KonsolUji]:
        k = KonsolUji(
            tmp_path_factory.mktemp("konsol-kartu"),
            port_line=(lines["line-1"].port, lines["line-2"].port, lines["port-line-3"]),
            env={"NFC_READER": "dummy"},
        )
        k.seed(hari=1)
        k.mulai()
        try:
            yield k
        finally:
            k.berhenti()

    def test_dua_tap_menulis_nomor_grading_ke_kartu(self, halaman, browser_name):
        spb = f"SPB/UJI/{browser_name.upper()}/0001"
        masuk(halaman, OPERATOR)
        buka_tab(halaman, "kartu")
        expect(halaman.locator("#kartu-pembaca")).to_have_text(kamus(halaman, "kartuPembacaDummy"))

        _tap(halaman, spb)
        hasil = halaman.locator("#kartu-hasil")
        # line-3 is offline: started on the two that answered, and said so.
        expect(hasil).to_contain_text(spb)
        expect(hasil).to_contain_text("line-1, line-2")
        expect(hasil).to_have_class("card kartu-hasil peringatan")
        expect(halaman.locator("#kartu-baris tr", has_text=spb)).to_contain_text(kamus(halaman, "kartuSedangBerjalan"))

        _tap(halaman, spb)
        expect(halaman.locator("#toasts")).to_contain_text(kamus(halaman, "err_tap_terlalu_cepat"))

        halaman.wait_for_timeout(JEDA_TAP_MS)
        _tap(halaman, spb)
        expect(hasil).to_have_class("card kartu-hasil ok")
        expect(hasil).to_contain_text("AG01-")
        nomor = hasil.text_content().split("AG01-", 1)[1].split(" ", 1)[0]
        isi = halaman.locator("#kartu-isi tr", has_text=spb)
        expect(isi).to_contain_text("AG01-" + nomor)
        expect(halaman.locator("#kartu-baris tr", has_text=spb)).to_contain_text(kamus(halaman, "kartuDitulis"))
        expect(halaman.locator("#kartu-berkas")).to_contain_text(".sqlite")

        # K13: the same card on a new trip. "Trip baru" stands for the first weighbridge,
        # which empties the grading number; the next tap grades the SPB again.
        isi.get_by_role("button", name=kamus(halaman, "kartuTripBaru")).click()
        expect(halaman.locator("#toasts")).to_contain_text(spb)
        expect(isi.get_by_role("button")).to_have_count(0)
        _tap(halaman, spb)
        expect(hasil).to_contain_text("line-1, line-2")
        expect(halaman.locator("#kartu-baris tr", has_text=spb)).to_have_count(2)
        # Finished again, so the lines are free for the next browser's run.
        halaman.wait_for_timeout(JEDA_TAP_MS)
        _tap(halaman, spb)
        expect(hasil).to_have_class("card kartu-hasil ok")
        expect(hasil).not_to_contain_text("AG01-" + nomor)


    def test_info_shows_the_card_help_and_hides_it_again(self, halaman):
        masuk(halaman, OPERATOR)
        buka_tab(halaman, "kartu")
        info, isi = halaman.locator("#sec-kartu button.info"), halaman.locator("#info-kartu")
        expect(isi).to_be_hidden()
        info.click()
        expect(info).to_have_attribute("aria-expanded", "true")
        expect(isi).to_be_visible()
        expect(isi).to_contain_text(kamus(halaman, "kartuPetunjuk"))
        info.click()
        expect(isi).to_be_hidden()


class TestNomorBentukGradis:
    """The client's handheld shape (2026-12-10, rule 41): support types `22{YY}02{NNNNNN}` on the
    Developer hub, the preview is the year's first number, and two card trips draw two numbers in
    a row from the yearly counter. A console of its own, so the format never leaks elsewhere."""

    @pytest.fixture(scope="class")
    def konsol(self, tmp_path_factory: pytest.TempPathFactory, lines: dict[str, Any]) -> Iterator[KonsolUji]:
        k = KonsolUji(
            tmp_path_factory.mktemp("konsol-gradis"),
            port_line=(lines["line-1"].port, lines["line-2"].port, lines["port-line-3"]),
            env={"NFC_READER": "dummy"},
        )
        k.seed(hari=1)
        k.mulai()
        try:
            yield k
        finally:
            k.berhenti()

    def _trip(self, halaman, spb: str) -> str:
        _tap(halaman, spb)
        hasil = halaman.locator("#kartu-hasil")
        expect(hasil).to_contain_text("line-1, line-2")
        halaman.wait_for_timeout(JEDA_TAP_MS)
        _tap(halaman, spb)
        expect(hasil).to_have_class("card kartu-hasil ok")
        nomor = re.search(r"22\d{2}02\d{6}", hasil.text_content() or "")
        assert nomor, hasil.text_content()
        return nomor.group(0)

    def test_format_gradis_dan_urut_tahunan(self, halaman, browser_name):
        masuk(halaman, SUPPORT)
        buka_setelan(halaman, "nfc", "nfc")
        expect(halaman.locator("#set-nfc-format")).not_to_have_value("")
        halaman.wait_for_load_state("networkidle")
        halaman.fill("#set-nfc-format", "22{YY}02{NNNNNN}")
        contoh = halaman.locator("#set-nfc-contoh")
        # The year's first number, worded for a yearly counter (never "today").
        expect(contoh).to_contain_text(kamus(halaman, "nfcContohTahun"))
        expect(contoh).to_have_text(re.compile(r"22\d{2}02000001\s*$"))
        # The other browser may have saved this format already: then there is nothing to save
        # (the bar shows only on a change, 2026-12-11).
        if halaman.evaluate("() => bagianBerubah().nfc"):
            halaman.click("#set-simpan")
            expect(halaman.locator("#toasts")).to_contain_text(kamus(halaman, "setelanTersimpanLokal"))

        buka_tab(halaman, "kartu")
        pertama = self._trip(halaman, f"SPB/GRADIS/{browser_name.upper()}/1")
        kedua = self._trip(halaman, f"SPB/GRADIS/{browser_name.upper()}/2")
        # One counter for the year: the next number, never a restart at 000001.
        assert kedua[:6] == pertama[:6]
        assert int(kedua[6:]) == int(pertama[6:]) + 1
