"""Support tabs are hidden from an operator, and the backend refuses them anyway (rule 21):
hiding is tidiness, the 403 is the lock."""

from __future__ import annotations

import re

from langkah import OPERATOR, SUPPORT, masuk
from playwright.sync_api import expect


def test_an_operator_sees_no_support_tab_and_is_refused_by_the_server(halaman, konsol):
    masuk(halaman, OPERATOR)
    expect(halaman.locator('#tabs [data-dev="1"]')).to_have_count(0)
    # The rail's Support divider leaves with the support tabs: no empty heading for an operator.
    expect(halaman.locator("#tabs .rel-pisah")).to_have_count(0)
    r = halaman.request.get(konsol.url + "/api/console/dev/log")
    assert r.status == 403
    assert r.json()["detail"]["code"] == "bukan_support"


def test_support_sees_the_support_tabs(halaman):
    masuk(halaman, SUPPORT)
    expect(halaman.locator("#tabs .rel-pisah")).to_have_count(1)
    for tab in ("sistem", "setelan"):
        expect(halaman.locator(f'#tabs [data-tab="{tab}"]')).to_be_visible()


def test_operator_never_sees_sistem(halaman, konsol):
    """Log and Status became Sistem (2026-12-13): the tab and its panel stay out of an operator's
    screen even when the browser remembers the old Status tab, and the server still refuses the log."""
    halaman.add_init_script("localStorage.setItem('tab', 'status')")
    masuk(halaman, OPERATOR)
    expect(halaman.locator('#tabs [data-tab="sistem"]')).to_have_count(0)
    expect(halaman.locator("#sec-sistem")).to_have_count(0)
    assert halaman.request.get(konsol.url + "/api/console/dev/log").status == 403
    # The remembered Status tab does not leave the operator on an empty screen: Grading opens.
    expect(halaman.locator("#sec-grading")).to_be_visible()
    expect(halaman.locator('#tabs [data-tab="grading"]')).to_have_class(re.compile(r"\baktif\b"))
