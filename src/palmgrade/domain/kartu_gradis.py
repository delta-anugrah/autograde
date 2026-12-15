"""What a tap reads: the client's real card text, or a bare SPB number (dummy, typed).

The card (MIFARE Classic 4K, one NDEF `text/plain` record, sawit
`docs/klien-gradis/GRADIS-GRADING-DB-FORMAT.md` §6) holds JSON shortened by three
substitutions: `"&"` for `"],["`, `^` for `":"`, `~` for `","`. Undone in that order it
parses as plain JSON. `dno` is the delivery number: an SPB when the card names an estate
(`est`), a weighbridge ticket when it names a supplier (`sup`). Pure, no I/O.

shortcut: reading only. Writing `gno` back needs the card's `hsh` rule from the client
(sawit TODO N4, K22); until then the number lives in the daily file and on the receipt.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

from .kartu_nfc import baca_spb
from .operator_error import SPB_TIDAK_SAH, InvalidInput

JENIS_SPB = "spb"
JENIS_TIKET = "tiket"

#: A 4K card holds 3356 bytes of NDEF; anything longer is not a card.
PANJANG_ISI_MAKS = 4096


@dataclass(frozen=True)
class IsiKartu:
    nomor: str
    jenis: str = JENIS_SPB
    plat: str = ""
    kode_supplier: str = ""
    estate: str = ""
    gno: str | None = None


def baca_isi_kartu(teks: str | None) -> IsiKartu:
    """The card text, or a bare number as before (`baca_spb`). Refuses with `spb_tidak_sah`."""
    teks = (teks or "").strip()
    if not teks.startswith("{"):
        return IsiKartu(nomor=_tanpa_cek_digit(baca_spb(teks)))
    if len(teks) > PANJANG_ISI_MAKS:
        raise InvalidInput(SPB_TIDAK_SAH, "isi kartu terlalu panjang")
    try:
        data = json.loads(teks.replace('"&"', '"],["').replace("^", '":"').replace("~", '","'))
    except ValueError as exc:
        raise InvalidInput(SPB_TIDAK_SAH, "isi kartu tidak terbaca") from exc
    if not isinstance(data, dict):
        raise InvalidInput(SPB_TIDAK_SAH, "isi kartu tidak terbaca")

    def teks_dari(kunci: str) -> str:
        nilai = data.get(kunci)
        return nilai.strip() if isinstance(nilai, str) else ""

    supplier = teks_dari("sup")
    return IsiKartu(
        nomor=_tanpa_cek_digit(baca_spb(teks_dari("dno"))),
        jenis=JENIS_TIKET if supplier else JENIS_SPB,
        plat=teks_dari("vid").upper(),
        kode_supplier=supplier,
        estate=teks_dari("est"),
        gno=teks_dari("gno") or None,
    )


def _tanpa_cek_digit(nomor: str) -> str:
    """The receipt prints the 12-digit number plus an EAN-13 style check digit (weights 1,3
    from the left); the card, the QR and `grading.db` hold 12. Cut only when the digit checks."""
    if len(nomor) != 13 or not nomor.isdigit():
        return nomor
    jumlah = sum(int(c) * (3 if i % 2 else 1) for i, c in enumerate(nomor[:12]))
    return nomor[:12] if (10 - jumlah % 10) % 10 == int(nomor[12]) else nomor
