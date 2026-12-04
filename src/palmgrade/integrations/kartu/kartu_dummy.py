"""Dummy NFC cards (`NFC_READER=dummy`): every card's content in one JSON file on this PC.

Stands in for the USB reader until the client's card spec arrives (sawit
PERTANYAAN-TERBUKA K1). A tap on screen means "a card holding this SPB is on the reader";
the grading number written back lands here, and the Kartu NFC tab shows it the way the
client's second weighbridge would read the card.

shortcut: no real reader yet. A `pcsc` reader implements `tempel` (read the card's grading
number) and `tulis_grading` once the card type, data layout and keys are known.
"""
from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path
from typing import Any

from ...core.config import demo_mode_dari_env


class KartuGagalDitulis(Exception):
    """The card did not take the grading number (pulled away, unreadable, disk full)."""


#: The demo faces the internet: at most this many cards, the oldest dropped (review 2026-12-04).
KARTU_DEMO_MAKS = 200


class KartuDummy:
    def __init__(self, berkas: Path, *, maks: int | None = None) -> None:
        self._berkas = berkas
        self._kunci = threading.Lock()
        #: None = no cap (a factory console keeps every card it saw, as before).
        self.maks = maks

    def _baca(self) -> dict[str, dict[str, Any]]:
        try:
            isi = json.loads(self._berkas.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}
        return isi if isinstance(isi, dict) else {}

    def _simpan(self, isi: dict[str, dict[str, Any]]) -> None:
        if self.maks is not None and len(isi) > self.maks:
            terbaru = sorted(isi, key=lambda spb: _terakhir(isi[spb]), reverse=True)[: self.maks]
            isi = {spb: isi[spb] for spb in terbaru}
        self._berkas.parent.mkdir(parents=True, exist_ok=True)
        sementara = self._berkas.with_suffix(".tmp")
        sementara.write_text(json.dumps(isi, indent=1, sort_keys=True), encoding="utf-8")
        os.replace(sementara, self._berkas)

    def tempel(self, spb_no: str) -> str | None:
        """The card is on the reader: answers the grading number it holds (None = blank). A
        card seen for the first time holds only its SPB, as the client's first weighbridge
        left it."""
        with self._kunci:
            isi = self._baca()
            if spb_no not in isi:
                isi[spb_no] = {"grading_no": None, "ditulis_at": None, "dilihat_at": time.time()}
                self._simpan(isi)
            return isi[spb_no].get("grading_no") or None

    def kosongkan(self, spb_no: str) -> None:
        """What the client's first weighbridge does on a new trip: the card keeps its SPB and
        loses the grading number, so the next tap starts a new grading (K13). Dummy only."""
        with self._kunci:
            isi = self._baca()
            isi[spb_no] = {"grading_no": None, "ditulis_at": None, "dilihat_at": time.time()}
            self._simpan(isi)

    def kosongkan_semua(self) -> None:
        """Reset demo: every dummy card forgotten."""
        with self._kunci:
            self._simpan({})

    def tulis_grading(self, spb_no: str, grading_no: str) -> None:
        with self._kunci:
            try:
                isi = self._baca()
                isi[spb_no] = {**isi.get(spb_no, {}), "grading_no": grading_no, "ditulis_at": time.time()}
                self._simpan(isi)
            except (OSError, ValueError) as exc:
                raise KartuGagalDitulis(str(exc)) from exc

    def isi(self) -> list[dict[str, Any]]:
        """What each card holds now, last seen first."""
        with self._kunci:
            isi = self._baca()
        baris = [{"spb_no": spb, "grading_no": v.get("grading_no")} for spb, v in isi.items()]
        return sorted(baris, key=lambda b: _terakhir(isi[b["spb_no"]]), reverse=True)


def _terakhir(kartu: dict[str, Any]) -> float:
    return max(kartu.get("ditulis_at") or 0, kartu.get("dilihat_at") or 0)


def rakit_kartu_dummy(berkas: Path) -> KartuDummy:
    """Capped on the demo console only (`KARTU_DEMO_MAKS`); a factory console is unchanged."""
    return KartuDummy(berkas, maks=KARTU_DEMO_MAKS if demo_mode_dari_env() else None)
