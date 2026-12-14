"""Setelan tab: a saved threshold is kept by the console and sent to every line that answers;
the one that does not is named in a warning toast (its value is still saved)."""

from __future__ import annotations

import re

from langkah import SUPPORT, buka_setelan, buka_tab, isi_beda, kamus, keluar, masuk, pilih_bagian
from playwright.sync_api import expect

_HIDUP = ("line-1", "line-2")


def test_a_saved_threshold_reaches_the_lines_that_answer(halaman, lines):
    # The fake lines live for the whole session: start from nothing, so a local two-browser
    # run cannot pass on the other browser's save.
    for kode in _HIDUP:
        lines[kode].diterima.clear()
    masuk(halaman, SUPPORT)
    buka_setelan(halaman, "deteksi", "ambang")
    expect(halaman.locator("#set-conf")).not_to_have_value("")
    nilai = isi_beda(halaman, "#set-conf", "0.6", "0.65")
    halaman.click("#set-simpan")
    # One warning toast that says it is saved and names the line that did not answer
    # (user 2026-10-02: the yellow box under the button read like a failure).
    sebagian = kamus(halaman, "setelanTersimpanSebagian").replace("{lines}", "line-3")
    expect(halaman.locator("#toasts .toast.peringatan", has_text=sebagian)).to_have_count(1)
    expect(halaman.locator("#set-pesan")).to_have_text("")
    for kode in _HIDUP:
        terkirim = [isi for jalur, isi in lines[kode].diterima if jalur == "/internal/setelan"]
        assert terkirim and terkirim[-1]["conf_threshold"] == float(nilai), (kode, terkirim)


def test_the_detection_box_and_the_two_show_switches_reach_the_lines(halaman, lines):
    """Camera & Conveyor (2026-10-04): the box goes out as four numbers, the two switches as
    booleans; four empty inputs go out as null, which leaves each line its own box."""
    for kode in _HIDUP:
        lines[kode].diterima.clear()
    masuk(halaman, SUPPORT)
    buka_setelan(halaman, "deteksi", "garis")
    expect(halaman.locator("#set-garis")).not_to_have_value("")
    halaman.uncheck("#set-tampil-garis")
    # Garis capture and the box are one tab since 2026-12-11; the other tab's fields hide.
    expect(halaman.locator("#set-roi-x1")).to_be_visible()
    expect(halaman.locator("#set-conf")).to_be_hidden()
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
    buka_setelan(halaman, "kamera", "tampilan")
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
    buka_setelan(halaman, "deteksi", "garis")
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
    # The box was not set here before either: back to what was saved, so nothing to save.
    expect(halaman.locator("#set-simpan-bar")).to_be_hidden()


def test_roi_reset_after_a_saved_box_shows_the_bar_and_saves_null(halaman, lines):
    """Task 5 review: Back to default empties the inputs from code, with no event; the save
    bar must still show the four changes, and Save sends the box as null."""
    masuk(halaman, SUPPORT)
    buka_setelan(halaman, "deteksi", "garis")
    expect(halaman.locator("#set-roi-x1")).to_be_visible()
    for sisi, nilai in (("x1", "100"), ("y1", "50"), ("x2", "1180"), ("y2", "620")):
        halaman.fill(f"#set-roi-{sisi}", nilai)
    halaman.click("#set-simpan")
    expect(halaman.locator("#set-simpan-bar")).to_be_hidden()

    for kode in _HIDUP:
        lines[kode].diterima.clear()
    halaman.click("#set-roi-reset")
    expect(halaman.locator("#set-simpan-bar")).to_be_visible()
    jumlah = kamus(halaman, "setelanDiubahJumlah").replace("{n}", "4")
    expect(halaman.locator("#set-ubah-jumlah")).to_have_text(jumlah)

    halaman.click("#set-simpan")
    expect(halaman.locator("#set-simpan-bar")).to_be_hidden()
    for kode in _HIDUP:
        isi = [isi for jalur, isi in lines[kode].diterima if jalur == "/internal/setelan"][-1]
        assert (isi["roi_x1"], isi["roi_y1"], isi["roi_x2"], isi["roi_y2"]) == (None,) * 4, isi


def test_kirim_ulang_sends_without_edit(halaman, lines):
    """Review Focus 1: the bar shows only on a change, so "Kirim ulang" resends the saved line
    settings with no edit; with an unsaved edit there it sends nothing and asks for Simpan or Batal."""
    for kode in _HIDUP:
        lines[kode].diterima.clear()
    masuk(halaman, SUPPORT)
    buka_setelan(halaman, "deteksi", "ambang")
    expect(halaman.locator("#set-conf")).not_to_have_value("")
    tersimpan = halaman.locator("#set-conf").input_value()
    expect(halaman.locator("#set-simpan-bar")).to_be_hidden()
    halaman.click("#set-kirim-ulang")
    sebagian = kamus(halaman, "setelanTersimpanSebagian").replace("{lines}", "line-3")
    expect(halaman.locator("#toasts .toast.peringatan", has_text=sebagian)).to_have_count(1)
    for kode in _HIDUP:
        terkirim = [isi for jalur, isi in lines[kode].diterima if jalur == "/internal/setelan"]
        assert terkirim and terkirim[-1]["conf_threshold"] == float(tersimpan), (kode, terkirim)

    for kode in _HIDUP:
        lines[kode].diterima.clear()
    isi_beda(halaman, "#set-conf", "0.6", "0.65")
    halaman.click("#set-kirim-ulang")
    expect(halaman.locator("#toasts .toast.peringatan", has_text=kamus(halaman, "simpanAtauBatalDulu"))).to_have_count(1)
    assert not any(jalur == "/internal/setelan" for kode in _HIDUP for jalur, _ in lines[kode].diterima)
    halaman.click("#set-batal")
    expect(halaman.locator("#set-conf")).to_have_value(tersimpan)


def test_bar_appears_on_change_and_hides_after_save(halaman, lines):
    masuk(halaman, SUPPORT)
    buka_setelan(halaman, "kamera", "tampilan")
    bilah = halaman.locator("#set-simpan-bar")
    expect(halaman.locator("#set-ukuran-label")).to_have_value("100")
    expect(bilah).to_be_hidden()
    halaman.fill("#set-ukuran-label", "120")
    expect(bilah).to_be_visible()
    expect(halaman.locator("#set-ubah-jumlah")).to_have_text(kamus(halaman, "setelanDiubahSatu").replace("{n}", "1"))
    # Typed back to the saved text: clean again.
    halaman.fill("#set-ukuran-label", "100")
    expect(bilah).to_be_hidden()

    # Batal puts the switch back and sends nothing.
    for kode in _HIDUP:
        lines[kode].diterima.clear()
    halaman.click("#setelan-menu button[data-sub='dev']")
    awal = halaman.locator("#set-dev").is_checked()
    halaman.locator("#set-dev").set_checked(not awal)
    expect(bilah).to_be_visible()
    halaman.click("#set-batal")
    expect(halaman.locator("#set-dev")).to_be_checked(checked=awal)
    expect(bilah).to_be_hidden()
    assert not any(jalur == "/internal/setelan" for kode in _HIDUP for jalur, _ in lines[kode].diterima)

    # Two changes in two items, one Simpan, then the bar is gone.
    halaman.locator("#set-dev").set_checked(not awal)
    halaman.click("#setelan-menu button[data-sub='kamera']")
    pilih_bagian(halaman, "kamera", "tampilan")
    halaman.fill("#set-ukuran-label", "120")
    expect(halaman.locator("#set-ubah-jumlah")).to_have_text(kamus(halaman, "setelanDiubahJumlah").replace("{n}", "2"))
    # The bar never covers the last row: the panel makes room for it.
    tinggi = halaman.evaluate("() => document.querySelector('#set-simpan-bar').offsetHeight")
    pad = halaman.evaluate("() => parseFloat(getComputedStyle(document.querySelector('#sec-setelan')).paddingBottom)")
    assert pad >= tinggi, (pad, tinggi)
    halaman.click("#set-simpan")
    expect(bilah).to_be_hidden()
    for kode in _HIDUP:
        isi = [isi for jalur, isi in lines[kode].diterima if jalur == "/internal/setelan"][-1]
        assert isi["ukuran_label"] == 120 and isi["mode_dev"] is (not awal), isi

    # Back for the next test.
    halaman.fill("#set-ukuran-label", "100")
    halaman.click("#setelan-menu button[data-sub='dev']")
    halaman.locator("#set-dev").set_checked(awal)
    halaman.click("#set-simpan")
    expect(bilah).to_be_hidden()


def test_dot_marks_item_and_tab(halaman):
    masuk(halaman, SUPPORT)
    buka_setelan(halaman, "deteksi", "garis")
    expect(halaman.locator("#set-garis")).not_to_have_value("")
    item = halaman.locator("#setelan-menu button[data-sub='deteksi']")
    tab = halaman.locator("[data-bagian-sub='deteksi'] button[data-bagian='garis']")
    lain = halaman.locator("[data-bagian-sub='deteksi'] button[data-bagian='ambang']")
    expect(item).not_to_have_attribute("data-kotor", "")
    halaman.locator("#set-tampil-roi").set_checked(not halaman.locator("#set-tampil-roi").is_checked())
    expect(item).to_have_attribute("data-kotor", "")
    expect(tab).to_have_attribute("data-kotor", "")
    expect(lain).not_to_have_attribute("data-kotor", "")
    # The dot is never the only sign: the button says it in words for a screen reader.
    expect(item).to_have_attribute("aria-label", re.compile(re.escape(kamus(halaman, "ariaSetelanDiubah"))))
    halaman.click("#set-batal")
    expect(item).not_to_have_attribute("data-kotor", "")
    expect(tab).not_to_have_attribute("aria-label", re.compile("."))


def test_refused_value_marks_tab_red_and_opens_it(halaman, lines):
    masuk(halaman, SUPPORT)
    buka_setelan(halaman, "deteksi", "garis")
    expect(halaman.locator("#set-garis")).not_to_have_value("")
    halaman.fill("#set-garis", "99999")
    # Moved away before saving: the refusal must bring the field back into sight.
    halaman.click("#setelan-menu button[data-sub='kamera']")
    halaman.click("#set-simpan")
    item = halaman.locator("#setelan-menu button[data-sub='deteksi']")
    tab = halaman.locator("[data-bagian-sub='deteksi'] button[data-bagian='garis']")
    expect(halaman.locator("#set-garis")).to_have_attribute("aria-invalid", "true")
    expect(halaman.locator("#set-garis")).to_be_visible()
    expect(item).to_have_attribute("data-ditolak", "")
    expect(tab).to_have_attribute("data-ditolak", "")
    expect(halaman.locator("#set-pesan")).not_to_have_text("")
    # The next edit of that field clears the red; it is still unsaved, so the dot stays.
    halaman.fill("#set-garis", "99")
    expect(item).not_to_have_attribute("data-ditolak", "")
    expect(tab).not_to_have_attribute("data-ditolak", "")
    halaman.click("#set-batal")
    expect(halaman.locator("#set-simpan-bar")).to_be_hidden()


def test_edits_survive_switching_item_and_main_tab(halaman):
    """Review Focus 2: leaving Setelan or switching item never drops an unsaved edit; the
    language switch keeps it too."""
    masuk(halaman, SUPPORT)
    buka_setelan(halaman, "deteksi", "ambang")
    expect(halaman.locator("#set-conf")).not_to_have_value("")
    nilai = isi_beda(halaman, "#set-conf", "0.42", "0.43")
    pilih_bagian(halaman, "deteksi", "garis")
    halaman.click("#setelan-menu button[data-sub='harian']")
    buka_tab(halaman, "grading")
    buka_tab(halaman, "setelan")
    halaman.click("#bahasa")
    expect(halaman.locator("#set-ubah-jumlah")).to_have_text(kamus(halaman, "setelanDiubahSatu").replace("{n}", "1"))
    halaman.click("#bahasa")
    expect(halaman.locator("#set-simpan-bar")).to_be_visible()
    buka_setelan(halaman, "deteksi", "ambang")
    expect(halaman.locator("#set-conf")).to_have_value(nilai)
    halaman.click("#set-batal")
    expect(halaman.locator("#set-simpan-bar")).to_be_hidden()


def test_unsaved_edit_is_dropped_when_the_next_account_signs_in(halaman):
    """A shared screen: a second support never sees (or saves) the first one's unsaved edit."""
    masuk(halaman, SUPPORT)
    buka_setelan(halaman, "deteksi", "ambang")
    expect(halaman.locator("#set-conf")).not_to_have_value("")
    salah = isi_beda(halaman, "#set-conf", "0.42", "0.43")
    saved = halaman.locator("#set-conf").get_attribute("data-awal")
    expect(halaman.locator("#set-simpan-bar")).to_be_visible()
    keluar(halaman)
    masuk(halaman, SUPPORT)
    buka_setelan(halaman, "deteksi", "ambang")
    expect(halaman.locator("#set-simpan-bar")).to_be_hidden()
    expect(halaman.locator("#set-conf")).to_have_value(saved)
    assert saved != salah
