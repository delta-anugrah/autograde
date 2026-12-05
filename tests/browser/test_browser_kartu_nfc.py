"""Grading by NFC card on the real screen (client trial 2026-12-02, rule 41).

A console of its own with NFC_READER=dummy: the Kartu NFC tab shows, a typed SPB stands for a
card put on the reader, tap 1 starts on the lines that answer (line-3 is offline), a second
tap at once is refused, and tap 2 writes the grading number to the dummy card. The session
console (NFC off, the shipped default) keeps the tab hidden.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from harness import KonsolUji
from langkah import OPERATOR, buka_tab, kamus, masuk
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
        expect(hasil).to_have_class("kartu-hasil peringatan")
        expect(halaman.locator("#kartu-baris tr", has_text=spb)).to_contain_text(kamus(halaman, "kartuSedangBerjalan"))

        _tap(halaman, spb)
        expect(halaman.locator("#toasts")).to_contain_text(kamus(halaman, "err_tap_terlalu_cepat"))

        halaman.wait_for_timeout(JEDA_TAP_MS)
        _tap(halaman, spb)
        expect(hasil).to_have_class("kartu-hasil ok")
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
        expect(hasil).to_have_class("kartu-hasil ok")
        expect(hasil).not_to_contain_text("AG01-" + nomor)
