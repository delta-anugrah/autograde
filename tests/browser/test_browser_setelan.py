"""Setelan tab: a saved threshold is kept by the console and sent to every line that answers;
the one that does not is named in a warning toast (its value is still saved)."""

from __future__ import annotations

import re

from langkah import SUPPORT, buka_setelan, kamus, masuk, pilih_bagian
from playwright.sync_api import expect

_HIDUP = ("line-1", "line-2")


def test_a_saved_threshold_reaches_the_lines_that_answer(halaman, lines):
    # The fake lines live for the whole session: start from nothing, so a local two-browser
    # run cannot pass on the other browser's save.
    for kode in _HIDUP:
        lines[kode].diterima.clear()
    masuk(halaman, SUPPORT)
    buka_setelan(halaman, "grading")
    expect(halaman.locator("#set-conf")).not_to_have_value("")
    halaman.fill("#set-conf", "0.6")
    halaman.click("#set-simpan")
    # One warning toast that says it is saved and names the line that did not answer
    # (user 2026-10-02: the yellow box under the button read like a failure).
    sebagian = kamus(halaman, "setelanTersimpanSebagian").replace("{lines}", "line-3")
    expect(halaman.locator("#toasts .toast.peringatan", has_text=sebagian)).to_have_count(1)
    expect(halaman.locator("#set-pesan")).to_have_text("")
    for kode in _HIDUP:
        terkirim = [isi for jalur, isi in lines[kode].diterima if jalur == "/internal/setelan"]
        assert terkirim and terkirim[-1]["conf_threshold"] == 0.6, (kode, terkirim)


def test_the_detection_box_and_the_two_show_switches_reach_the_lines(halaman, lines):
    """Camera & Conveyor (2026-10-04): the box goes out as four numbers, the two switches as
    booleans; four empty inputs go out as null, which leaves each line its own box."""
    for kode in _HIDUP:
        lines[kode].diterima.clear()
    masuk(halaman, SUPPORT)
    buka_setelan(halaman, "kamera", "garis")
    expect(halaman.locator("#set-garis")).not_to_have_value("")
    halaman.uncheck("#set-tampil-garis")
    # One section at a time (2026-12-07): the other one hides, its values stay in the one Save.
    pilih_bagian(halaman, "kamera", "kotak")
    expect(halaman.locator("#set-garis")).to_be_hidden()
    for sisi, nilai in (("x1", "100"), ("y1", "50"), ("x2", "1180"), ("y2", "620")):
        halaman.fill(f"#set-roi-{sisi}", nilai)
    halaman.click("#set-simpan")
    # By its text: earlier tests leave automatic-release warnings that signing in announces,
    # and a pointer resting on the stack pauses their countdown.
    sebagian = kamus(halaman, "setelanTersimpanSebagian").replace("{lines}", "line-3")
    expect(halaman.locator("#toasts .toast.peringatan", has_text=sebagian)).to_have_count(1)
    for kode in _HIDUP:
        isi = [isi for jalur, isi in lines[kode].diterima if jalur == "/internal/setelan"][-1]
        assert (isi["roi_x1"], isi["roi_y1"], isi["roi_x2"], isi["roi_y2"]) == (100, 50, 1180, 620), isi
        assert (isi["tampil_garis"], isi["tampil_roi"]) == (False, True), isi

    # A box with no width is refused, its input is marked, nothing is sent.
    for kode in _HIDUP:
        lines[kode].diterima.clear()
    halaman.fill("#set-roi-x2", "100")
    halaman.click("#set-simpan")
    expect(halaman.locator("#set-roi-x2")).to_have_attribute("aria-invalid", "true")
    assert not any(jalur == "/internal/setelan" for kode in _HIDUP for jalur, _ in lines[kode].diterima)

    # Back to "not set here": all four empty, and the switch on again for the next test.
    for sisi in ("x1", "y1", "x2", "y2"):
        halaman.fill(f"#set-roi-{sisi}", "")
    pilih_bagian(halaman, "kamera", "garis")
    halaman.check("#set-tampil-garis")
    halaman.click("#set-simpan")
    # Not a toast count: the first toast closes by itself and may be gone on a slow runner.
    # The button is busy for the whole save, so its release means the lines were told.
    expect(halaman.locator("#set-simpan")).not_to_have_class(re.compile(r"\bsibuk\b"))
    halaman.wait_for_function("() => document.querySelector('#set-pesan').textContent === ''")
    terkirim = [isi for jalur, isi in lines["line-1"].diterima if jalur == "/internal/setelan"]
    assert terkirim, "the save never reached line-1"
    assert terkirim[-1]["roi_x1"] is None and terkirim[-1]["tampil_garis"] is True, terkirim[-1]


def test_the_label_size_reaches_the_lines(halaman, lines):
    """Camera & Conveyor (2026-10-05): the label size goes out as a whole percent; a size out of
    range is refused at the console, its input marked, nothing sent."""
    for kode in _HIDUP:
        lines[kode].diterima.clear()
    masuk(halaman, SUPPORT)
    buka_setelan(halaman, "kamera", "conveyor")
    expect(halaman.locator("#set-ukuran-label")).to_have_value("100")
    halaman.fill("#set-ukuran-label", "150")
    halaman.click("#set-simpan")
    expect(halaman.locator("#set-simpan")).not_to_have_class(re.compile(r"\bsibuk\b"))
    halaman.wait_for_function("() => document.querySelector('#set-pesan').textContent === ''")
    for kode in _HIDUP:
        isi = [isi for jalur, isi in lines[kode].diterima if jalur == "/internal/setelan"][-1]
        assert isi["ukuran_label"] == 150, isi

    for kode in _HIDUP:
        lines[kode].diterima.clear()
    halaman.fill("#set-ukuran-label", "900")
    halaman.click("#set-simpan")
    expect(halaman.locator("#set-ukuran-label")).to_have_attribute("aria-invalid", "true")
    assert not any(jalur == "/internal/setelan" for kode in _HIDUP for jalur, _ in lines[kode].diterima)

    # Back to the default for the next test.
    halaman.fill("#set-ukuran-label", "100")
    halaman.click("#set-simpan")
    expect(halaman.locator("#set-simpan")).not_to_have_class(re.compile(r"\bsibuk\b"))
    halaman.wait_for_function("() => document.querySelector('#set-pesan').textContent === ''")


def test_the_pc_default_box_is_shown_and_one_button_goes_back_to_it(halaman, lines):
    """Detection area box (2026-10-05): the lines' own box shows as the inputs' placeholder and
    in one sentence; Back to default empties the four inputs, and Save sends them as null."""
    for kode in _HIDUP:
        lines[kode].diterima.clear()
    masuk(halaman, SUPPORT)
    buka_setelan(halaman, "kamera", "kotak")
    expect(halaman.locator("#set-roi-x1")).to_be_visible()
    expect(halaman.locator("#set-roi-bawaan")).to_contain_text("1180")
    expect(halaman.locator("#set-roi-x2")).to_have_attribute("placeholder", "1180")

    halaman.fill("#set-roi-x1", "200")
    halaman.fill("#set-roi-y1", "80")
    halaman.fill("#set-roi-x2", "1000")
    halaman.fill("#set-roi-y2", "600")
    halaman.click("#set-roi-reset")
    for sisi in ("x1", "y1", "x2", "y2"):
        expect(halaman.locator(f"#set-roi-{sisi}")).to_have_value("")
    expect(halaman.locator("#toasts .toast.peringatan", has_text=kamus(halaman, "roiResetSimpan"))).to_have_count(1)

    halaman.click("#set-simpan")
    expect(halaman.locator("#set-simpan")).not_to_have_class(re.compile(r"\bsibuk\b"))
    halaman.wait_for_function("() => document.querySelector('#set-pesan').textContent === ''")
    terkirim = [isi for jalur, isi in lines["line-1"].diterima if jalur == "/internal/setelan"]
    assert terkirim and terkirim[-1]["roi_x1"] is None, terkirim[-1:]
