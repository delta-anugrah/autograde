"""The header clock keeps its width as the seconds tick (user 2026-12-05).

The clock's `font:` shorthand reset the page's tabular digits: "11:11:11" was 48 px narrower
than "00:00:00", so the clock pill, and the header row after it, jiggled every second. Checked
in both languages and both themes, and at 1366 px; the Last Sync times are held to the same.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from langkah import OPERATOR, masuk
from playwright.sync_api import expect

WIB = timezone(timedelta(hours=7))  # the suite's browser zone (`timezone_id` in conftest)
# Narrow digits against wide ones; the date changes too, it is in the same box.
SAAT = (datetime(2111, 11, 11, 11, 11, 11, tzinfo=WIB), datetime(2028, 8, 28, 0, 0, 0, tzinfo=WIB))
# A poll writes the "Updated" line every 2 s; generous for a slow CI runner.
POLL_MAKS_MS = 10_000


def _lebar_jam(halaman) -> list[float]:
    lebar = []
    for saat in SAAT:
        halaman.clock.set_fixed_time(saat)
        jam = saat.strftime("%H:%M:%S")
        expect(halaman.locator("#jam")).to_have_text(saat.strftime("%d/%m/%Y ") + jam)
        expect(halaman.locator("#segar")).to_contain_text(jam, timeout=POLL_MAKS_MS)
        lebar.append(halaman.locator(".jam.pil").bounding_box()["width"])
    return lebar


def test_the_clock_pill_keeps_its_width(halaman):
    halaman.set_viewport_size({"width": 1366, "height": 768})
    masuk(halaman, OPERATOR)
    for bahasa, tema in (("id", "terang"), ("en", "gelap")):
        halaman.evaluate("([b, t]) => { localStorage.setItem('bahasa', b); localStorage.setItem('tema', t); }",
                         [bahasa, tema])
        halaman.reload()
        expect(halaman.locator("#jam")).not_to_have_text("-")
        a, b = _lebar_jam(halaman)
        assert abs(a - b) < 0.5, (bahasa, tema, a, b)
        # Still one header row at 1366 px: the clock ends inside the screen.
        kotak = halaman.locator(".jam.pil").bounding_box()
        assert kotak["x"] + kotak["width"] <= 1366, kotak


def test_the_last_sync_times_keep_their_width(halaman):
    masuk(halaman, OPERATOR)
    # One synchronous script: no poll can rewrite the pills between the two readings.
    lebar = halaman.evaluate("""() => ["sinkron-erp", "sinkron-cloud"].map((id) => {
      const el = document.getElementById(id);
      const jam = el.querySelector(".jam");
      el.className = "sinkron-baris pil tersambung";
      return ["11:11", "08:08"].map((teks) => { jam.textContent = teks; return el.getBoundingClientRect().width; });
    })""")
    for a, b in lebar:
        assert abs(a - b) < 0.5, lebar
