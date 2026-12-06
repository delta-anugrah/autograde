"""Demo manual photos (2026-12-05): a "demo" bunch row shows a bundled demo frame, only on the demo."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from palmgrade.domain import demo_manual as d
from palmgrade.domain.grade_class import JK, RIPE, UNRIPE
from palmgrade.services.tampilan_baris import _with_foto

_FRAMES = Path(__file__).resolve().parents[2] / "src" / "palmgrade" / "static" / "demo" / "frames.json"


def _baris(**kw) -> dict:
    return {"event_id": "e-1", "line_code": "L1", "capture_type": "demo", "image_path": "", "grade_class": RIPE, **kw}


def test_frames_per_class_match_frames_json():
    frames = json.loads(_FRAMES.read_text())["frames"]
    assert len(frames) == d.JUMLAH_FRAME_DEMO
    for kelas, nomor in d.FRAME_DEMO_PER_KELAS.items():
        for n in nomor:
            assert kelas in frames[n - 1]["kelas"]


@pytest.mark.parametrize("kelas", [RIPE, UNRIPE])
def test_a_bunch_gets_a_frame_of_its_class_and_the_same_one_every_time(kelas):
    nomor = {d.frame_demo(f"e-{i}", kelas) for i in range(40)}
    assert nomor <= set(d.FRAME_DEMO_PER_KELAS[kelas])
    assert len(nomor) > 1  # spread over the class's frames, not one photo for all
    assert d.frame_demo("e-7", kelas) == d.frame_demo("e-7", kelas)


def test_a_class_without_a_frame_still_gets_a_fixed_one():
    assert 1 <= d.frame_demo("e-9", JK) <= d.JUMLAH_FRAME_DEMO
    assert d.frame_demo("e-9", JK) == d.frame_demo("e-9", JK)
    assert 1 <= d.frame_demo("e-9", None) <= d.JUMLAH_FRAME_DEMO


def test_on_the_demo_a_demo_row_shows_a_demo_frame(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "true")
    row = _with_foto(_baris())
    n = d.frame_demo("e-1", RIPE)
    assert row["image_url"] == row["thumb_url"] == f"/demo/frame-{n}.webp"


def test_a_factory_console_never_maps_a_row_to_demo(monkeypatch):
    # The guard: off the demo, even a row marked "demo" (an old export, a hand edit) gets no
    # stock photo; `/demo/*` answers 404 there anyway.
    monkeypatch.delenv("DEMO_MODE", raising=False)
    row = _with_foto(_baris())
    assert row["image_url"] is None and row["thumb_url"] is None
    real = _with_foto(_baris(capture_type="auto", image_path="clean/2026/a.webp"))
    assert not real["image_url"].startswith("/demo/")


def test_a_real_photo_wins_over_the_demo_frame(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "true")
    row = _with_foto(_baris(image_path="clean/2026/a.webp"))
    assert row["image_url"] == "/captures/L1/clean/2026/a.webp"
