"""The header clock keeps its width as the seconds tick (user 2026-12-05).

`font:` resets `font-variant-numeric`, so a rule that sets the clock's font with the shorthand
must set the tabular digits again, or the pill and the header row jiggle every second.
"""
from __future__ import annotations

import re

from konsol_js import HTML


def test_the_clock_font_shorthand_keeps_tabular_digits():
    aturan = re.findall(r"^\s*[^{}\n]*#jam\b[^{}\n]*\{[^}]*\}", HTML, re.M)
    assert aturan
    for a in aturan:
        if re.search(r"\bfont:", a):
            assert "font-variant-numeric:tabular-nums" in a, a
