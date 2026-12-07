"""Grading by NFC card (client trial, 2026-12-02): the pure rules.

At the loading ramp the truck's card is tapped twice. Tap 1 reads the SPB number (Surat
Pengiriman Buah, written at the client's first weighing) and puts the truck on the lines.
Tap 2 takes it off, makes a grading number and writes it to the same card; the client's
second weighbridge reads that number, so no ticket is printed. AutoGrade stands where the
client's Gradis handheld stood, and must look like one to their systems.

The SPB stands in for a registered truck: the lines stamp `SPB-<number>` as the truck id on
every bunch, so assigning, releasing and counting reuse the existing machinery untouched.
Such a truck is never stored in `trucks` and never reaches AutoERP.

One stored row per trip (a visit), never per SPB: an SPB number may come back (K13). What the
card holds decides which trip a tap belongs to (`putuskan_tap`), so the next tap needs no
memory of the last one. A grading belongs to the working day of its tap 2 (K14): its number
carries that date and it goes into that day's file.
"""
from __future__ import annotations

import re
from typing import Any

from .format_grading import FORMAT_BAWAAN, nomor
from .operator_error import SPB_TIDAK_SAH, InvalidInput

#: Truck id the lines stamp on the bunches of one SPB.
AWALAN_TRUK = "SPB-"
PANJANG_SPB_MAKS = 40
#: Letters and digits plus the separators SPB numbers use ("SPB/AFD1/2026/0001").
_BENTUK_SPB = re.compile(r"[A-Z0-9][A-Z0-9/.\-]*")

#: A card left on the reader is read again at once. Without this floor the second read
#: finishes the grading it just started, with zero bunches, and writes that to the card.
JEDA_MINIMUM_DETIK = 5

#: How long a closed grading whose number never reached the card is written again on the
#: next tap of a blank card. The truck waiting at the ramp taps again within minutes; past
#: this, a blank card with that SPB is a later trip (K13) and starts its own grading, and the
#: old row stays "not written" on the tab.
JENDELA_TULIS_ULANG_DETIK = 2 * 3600

MULAI = "mulai"
SELESAI = "selesai"
TULIS_ULANG = "tulis_ulang"
SUDAH_SELESAI = "sudah_selesai"


def baca_spb(teks: str | None) -> str:
    """The SPB number as stored: spaces dropped, upper case. Refuses anything else, so a
    stray scan or a card with no SPB never starts a grading."""
    spb = re.sub(r"\s+", "", teks or "").upper()
    if not spb or len(spb) > PANJANG_SPB_MAKS or not _BENTUK_SPB.fullmatch(spb):
        raise InvalidInput(SPB_TIDAK_SAH, "nomor SPB di kartu tidak terbaca")
    return spb


def truk_spb(spb: str) -> str:
    return AWALAN_TRUK + spb


def adalah_truk_spb(truck_id: str | None) -> bool:
    return bool(truck_id) and str(truck_id).startswith(AWALAN_TRUK)


def spb_dari_truk(truck_id: str | None) -> str | None:
    """The SPB number to show where a plate would be (line card, capture folders)."""
    return str(truck_id)[len(AWALAN_TRUK):] if adalah_truk_spb(truck_id) else None


def trip_terbuka(baris: list[dict[str, Any]]) -> dict[str, Any] | None:
    """This SPB's trip still running (tap 1 done, no tap 2), if any."""
    return next((b for b in baris if b.get("finished_at") is None), None)


def putuskan_tap(
    baris: list[dict[str, Any]], nomor_di_kartu: str | None, sekarang: float
) -> tuple[str, dict[str, Any] | None]:
    """What a tap of this card does, and which stored grading it acts on.

    `baris` are this SPB's gradings, newest first; `nomor_di_kartu` is the grading number the
    card holds now. The card decides which trip this is (K13, decided 2026-12-02): an SPB
    number may come back on a later trip, and the client's first weighbridge leaves the
    grading field empty on every new trip, as the Gradis handheld expects.

    - A grading of this SPB still open: finish it (tap 2).
    - The card holds one of our numbers for this SPB: that trip is done; nothing is graded.
    - The newest grading closed within `JENDELA_TULIS_ULANG_DETIK` and its number never
      reached a blank card: write it again, never grade again.
    - Anything else (a blank card, or a number that is not ours): a new trip, start (tap 1).
    """
    terbuka = trip_terbuka(baris)
    if terbuka is not None:
        return SELESAI, terbuka
    if nomor_di_kartu:
        cocok = next((b for b in baris if b.get("grading_no") == nomor_di_kartu), None)
        if cocok is not None:
            return SUDAH_SELESAI, cocok
    terakhir = baris[0] if baris else None
    if (
        terakhir is not None
        and not nomor_di_kartu
        and terakhir.get("card_written_at") is None
        and sekarang - float(terakhir["finished_at"]) < JENDELA_TULIS_ULANG_DETIK
    ):
        return TULIS_ULANG, terakhir
    return MULAI, None


def terlalu_cepat(mulai_epoch: float, sekarang_epoch: float) -> bool:
    """A clock stepped back (NTP, a hand fix) gives a negative gap: never "too fast", or
    every tap 2 would be refused until the clock caught up, holding the lines."""
    return 0 <= sekarang_epoch - mulai_epoch < JEDA_MINIMUM_DETIK


def nomor_grading(awalan: str, work_date: str, urut: int, format_: str = FORMAT_BAWAAN) -> str:
    """`AG01-261202-001` with the default format: prefix (this machine), working day of tap 2
    (K14), sequence within that day. Support may set another format on the Developer hub
    (`domain/format_grading.py`) once the client sends theirs (sawit PERTANYAAN-TERBUKA K4).
    """
    return nomor(format_, awalan, work_date, urut)
