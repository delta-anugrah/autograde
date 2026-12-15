"""The Developer hub on the real screen (2026-12-03, rule 42).

A console of its own (the settings saved here must not leak into the session console): support
opens Setelan > Mode Developer, sees one row of sections with no Demo (not a demo console),
switches the card reader to dummy and changes the FTP port from the screen with the one Save
(2026-12-07). The save applies at once (the Kartu NFC tab appears), each changed field says it
comes from the console, and a refused device code is worded, never saved.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Any

import pytest
from harness import KonsolUji
from langkah import SUPPORT, buka_setelan, buka_tab, kamus, masuk, pilih_bagian
from playwright.sync_api import expect


class TestHubDeveloper:
    @pytest.fixture(scope="class")
    def konsol(self, tmp_path_factory: pytest.TempPathFactory, lines: dict[str, Any]) -> Iterator[KonsolUji]:
        k = KonsolUji(
            tmp_path_factory.mktemp("konsol-hub"),
            port_line=(lines["line-1"].port, lines["line-2"].port, lines["port-line-3"]),
        )
        k.seed(hari=1)
        k.mulai()
        try:
            yield k
        finally:
            k.berhenti()

    def test_support_changes_the_card_reader_and_ftp_from_the_screen(self, halaman, browser_name):
        # One console for both browsers: each saves its own port, so the test runs twice.
        nomor_port = "2299" if browser_name == "chromium" else "2298"
        masuk(halaman, SUPPORT)
        buka_setelan(halaman, "dev")
        # Not a demo console, so no Demo section: the tab row holds Mode dev, Uji PLC and Rekam Video.
        expect(halaman.locator("#dev-sub-bar")).to_be_visible()
        expect(halaman.locator('#dev-sub button[data-bagian="demo"]')).to_be_hidden()
        expect(halaman.locator("#set-dev")).to_be_visible()
        expect(halaman.locator("#set-nfc-alat")).to_be_hidden()
        # Nothing changed yet: the save bar shows only on a change (2026-12-11).
        expect(halaman.locator("#set-simpan-bar")).to_be_hidden()

        buka_setelan(halaman, "nfc", "ftp")
        expect(halaman.locator("#set-dev")).to_be_hidden()
        expect(halaman.locator("#set-ftp-sandi-status")).to_have_text(kamus(halaman, "ftpSandiKosong"))
        port = halaman.locator('#setform-utama [data-sumber="ftp_port"]')

        pilih_bagian(halaman, "nfc", "nfc")
        # Wait for the form to be filled from the server, or the load overwrites what is typed.
        expect(halaman.locator("#set-nfc-format")).to_have_value("{ALAT}-{YYMMDD}-{NNN}")
        # Opening the tab may load the form twice; the second load must not overwrite what is typed.
        halaman.wait_for_load_state("networkidle")
        # A refused value: worded from its code, nothing saved, its section stays in sight.
        halaman.fill("#set-nfc-alat", "AG-01")
        contoh = halaman.locator("#set-nfc-contoh")
        ditolak = kamus(halaman, "nfcFormatDitolak")
        expect(contoh).to_have_text(f'{ditolak} {kamus(halaman, "err_alat_tidak_sah")}')
        # Refused reads as refused: red text and the field it blames marked, not the other one.
        expect(contoh).to_have_class(re.compile(r"\bsalah\b"))
        expect(halaman.locator("#set-nfc-alat")).to_have_attribute("aria-invalid", "true")
        expect(halaman.locator("#set-nfc-format")).not_to_have_attribute("aria-invalid", "true")
        halaman.click("#set-simpan")
        expect(halaman.locator("#set-pesan")).to_have_text(kamus(halaman, "err_alat_tidak_sah"))
        expect(halaman.locator("#set-nfc-alat")).to_be_visible()

        halaman.fill("#set-nfc-alat", "AG02")
        # The number format: a live preview from the server, worded from its code when refused.
        halaman.fill("#set-nfc-format", "{ALAT}-{YYMMDD}")
        expect(contoh).to_have_text(f'{ditolak} {kamus(halaman, "err_format_tanpa_urut")}')
        expect(halaman.locator("#set-nfc-format")).to_have_attribute("aria-invalid", "true")
        expect(halaman.locator("#set-nfc-alat")).not_to_have_attribute("aria-invalid", "true")
        halaman.fill("#set-nfc-format", "{ALAT}/{YYYYMMDD}/{NNNN}")
        expect(halaman.locator("#set-nfc-contoh")).to_contain_text("AG02/")
        # A valid format clears the red at once.
        expect(contoh).not_to_have_class(re.compile(r"\bsalah\b"))
        expect(halaman.locator("#set-nfc-format")).not_to_have_attribute("aria-invalid", "true")
        expect(halaman.locator("#set-nfc-contoh")).to_contain_text("/0001")
        halaman.fill("#set-nfc-format", "{ALAT}-{YYMMDD}-{NNN}")
        halaman.click("#set-nfc-pembaca .pilih-tombol")
        halaman.click('#set-nfc-pembaca [role="option"][data-nilai="dummy"]')
        # Fields of two sections, one Save.
        pilih_bagian(halaman, "nfc", "ftp")
        halaman.fill("#set-ftp-port", nomor_port)
        halaman.click("#set-simpan")
        expect(halaman.locator("#toasts")).to_contain_text(kamus(halaman, "setelanTersimpanLokal"))
        expect(halaman.locator("#set-pesan")).to_have_text("")
        expect(halaman.locator("#tirai-muat")).to_be_hidden()
        # A saved field wears the "Diubah" badge plus the "back to the PC's value" button.
        expect(port.locator(".lencana-ubah")).to_have_text(kamus(halaman, "lencanaDiubah"))
        expect(port.locator("button")).to_be_visible()
        # Never changed: still the PC's installation.
        expect(halaman.locator('#setform-utama [data-sumber="ftp_user"]')).to_have_text("")
        expect(halaman.locator("#set-ftp-port")).to_have_value(nomor_port)
        # Applied at once: the Kartu NFC tab shows without a restart or a new sign-in.
        expect(halaman.locator('#tabs [data-tab="kartu"]')).to_be_visible()

        # A reload reads the saved values back from the server, and the open section is remembered.
        halaman.reload()
        buka_tab(halaman, "setelan")
        expect(halaman.locator('[data-bagian-sub="nfc"] button[data-bagian="ftp"]')).to_have_attribute("aria-pressed", "true")
        buka_setelan(halaman, "nfc", "nfc")
        expect(halaman.locator("#set-nfc-alat")).to_have_value("AG02")
        expect(halaman.locator("#set-nfc-pembaca")).to_have_attribute("data-nilai", "dummy")
        # "Pakai bawaan PC" on a saved field: the badge goes away with its button.
        buka_setelan(halaman, "nfc", "ftp")
        expect(port.locator(".lencana-ubah")).to_be_visible()
        # A click on the row text focuses the input and never presses the reset button.
        pakai_env = []
        halaman.on("request", lambda r: pakai_env.append(r.url) if "use-env" in r.url else None)
        halaman.locator('label[for="set-ftp-port"] .setelan-etiket > span').first.click()
        expect(halaman.locator("#set-ftp-port")).to_be_focused()
        halaman.wait_for_timeout(300)
        assert pakai_env == []
        expect(port.locator(".lencana-ubah")).to_be_visible()
        port.locator("button").click()
        expect(port.locator(".lencana-ubah")).to_have_count(0)

    def test_the_grading_photo_switch_saves_and_reads_back(self, halaman):
        # sawit N21: on by default; both browsers share the console, so each ends switched on.
        masuk(halaman, SUPPORT)
        buka_setelan(halaman, "nfc", "nfc")
        foto = halaman.locator("#set-nfc-foto")
        expect(foto).to_be_checked()
        halaman.wait_for_load_state("networkidle")
        halaman.locator("label.saklar:has(#set-nfc-foto)").click()
        halaman.click("#set-simpan")
        expect(halaman.locator("#toasts")).to_contain_text(kamus(halaman, "setelanTersimpanLokal"))
        expect(halaman.locator('#setform-utama [data-sumber="grading_photo"] .lencana-ubah')).to_be_visible()
        halaman.reload()
        buka_setelan(halaman, "nfc", "nfc")
        expect(foto).not_to_be_checked()
        halaman.wait_for_load_state("networkidle")
        halaman.locator("label.saklar:has(#set-nfc-foto)").click()
        halaman.click("#set-simpan")
        expect(halaman.locator("#set-simpan-bar")).to_be_hidden()
        expect(foto).to_be_checked()

    def test_token_chips_write_at_the_caret_and_keep_focus(self, halaman):
        masuk(halaman, SUPPORT)
        buka_setelan(halaman, "nfc", "nfc")
        formatnya = halaman.locator("#set-nfc-format")
        expect(formatnya).not_to_have_value("")
        halaman.wait_for_load_state("networkidle")
        expect(halaman.locator("#set-simpan-bar")).to_be_hidden()
        # A click on the row text only focuses the input: it never opens the token list or presses a chip.
        halaman.locator('label[for="set-nfc-format"] .setelan-etiket > span').first.click()
        expect(formatnya).to_be_focused()
        expect(halaman.locator("details.token")).not_to_have_attribute("open", "")
        halaman.fill("#set-nfc-format", "{ALAT}-")
        halaman.locator("details.token summary").click()
        halaman.locator('button.chip[data-token="{YYYY}"]').click()
        halaman.locator('button.chip[data-token="{NNN}"]').click()
        expect(formatnya).to_have_value("{ALAT}-{YYYY}{NNN}")
        expect(formatnya).to_be_focused()
        expect(halaman.locator("#set-nfc-contoh")).to_contain_text("-20")
        expect(halaman.locator("#set-simpan-bar")).to_be_visible()
