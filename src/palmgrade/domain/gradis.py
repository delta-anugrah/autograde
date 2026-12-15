"""The Gradis handheld's transaction rows (`tbtrm` + `tbtrc`): what the client's RSP reads (rule 41).

Shape taken from the client's own grading.db (sawit `docs/klien-gradis/GRADIS-GRADING-DB-FORMAT.md`):
the export creates the two tables with the client's DDL word for word (`services/ekspor_grading.py`)
and these rows keep its value types (`tbtrm.id` an integer, `tbtrc.id` text, `kategori`/`nilai` NULL). One
finished trip = one `tbtrm` row + one `tbtrc` row, joined on `nogradis`. Pure mapping, no I/O.

SPB or weighbridge ticket, plate (`vno`) and supplier code come from the client's card when it
was tapped as card text (`domain/kartu_gradis.py`, sawit TODO N18, N19).

shortcut: what depends on the client's open answers stays at the handheld's empty value until
they come: the supplier name and the estate's supplier code (need the client's master tables,
K23/K25), the columns the camera cannot see, written 0 (K24), the grader name in `keterangan`
(not recorded at tap 2). The photo path comes from the export (N21).
"""
from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from .kartu_gradis import JENIS_TIKET

#: An SPB or ticket column that holds nothing: 13 X, never NULL or empty (client data).
KOSONG_13X = "X" * 13

#: The 19 count columns in the client's order.
KOLOM_HITUNG = (
    "Mentah", "KrngMtng", "TrluMtng", "JjgKsng", "Matang", "JmlBrd", "Tpanjang", "NonV", "Pcarpi",
    "Busuk", "JjgKcl", "HamaDll", "BrdKotor", "Rest1", "Rest2", "LFValue", "FreshLF", "RottenLF",
    "GarbageLF",
)

KOLOM_TBTRM = (
    "id", "nogradis", "tanggal", "time", "mill", "supplier", "vno", "wbno", "yop", "vbwticket",
    "spbno", "photo", "kodesupplier", "totaljjg",
)
KOLOM_TBTRC = ("id", "nogradis", "kategori", "nilai", "keterangan", *KOLOM_HITUNG)

#: Our camera classes per client column. Map by column, never by letters: our `jk` (janjang
#: kosong) is the client's TBK in `JjgKsng`; the client's JK is janjang kecil (`JjgKcl`).
_DARI_KAMERA = {"Mentah": "unripe", "Matang": "ripe", "JjgKsng": "jk", "Tpanjang": "tp"}
#: The client's total: unripe + under-ripe + over-ripe + empty + ripe; long stalk counts on top.
_KOLOM_TOTAL = ("Mentah", "KrngMtng", "TrluMtng", "JjgKsng", "Matang")


#: The serial is the last 6 digits of a Gradis number (mill 2 + year 2 + tablet 2 + serial 6).
_DIGIT_SERIAL = 6


def tanggal_gradis(saat: datetime) -> str:
    """`M-D-YYYY` with no zero padding (`7-3-2026`), as the handheld writes it."""
    return f"{saat.month}-{saat.day}-{saat.year}"


def jam_gradis(saat: datetime) -> str:
    """`H:M:S` with no zero padding (`9:8:34`)."""
    return f"{saat.hour}:{saat.minute}:{saat.second}"


def serial(nogradis: str) -> int | None:
    """The serial part of a grading number: its trailing digits, at most the Gradis 6
    (`742601006804` gives 6804, our default `AG01-261214-007` gives 7)."""
    cocok = re.search(rf"(\d{{1,{_DIGIT_SERIAL}}})$", nogradis)
    return int(cocok.group(1)) if cocok else None


def baris_gradis(
    r: dict[str, Any], saat: datetime, *, urutan: int, foto: str = ""
) -> tuple[tuple[Any, ...], tuple[Any, ...]]:
    """One finished trip as its `tbtrm` and `tbtrc` rows. `saat` is tap 2 in local time;
    `urutan` is the row's place in the file from 1 (the handheld's `tbtrc.id` is its own
    row counter as text, not the grading serial); `foto` is the photo path RSP pulls, or ""."""
    nomor = r["grading_no"]
    hitung = {k: int(r[_DARI_KAMERA[k]]) if k in _DARI_KAMERA else 0 for k in KOLOM_HITUNG}
    dok = r["spb_no"] or KOSONG_13X
    # The card says which one it carries (`domain/kartu_gradis.py`); a bare number stays an SPB.
    tiket, spb = (dok, KOSONG_13X) if r.get("doc_type") == JENIS_TIKET else (KOSONG_13X, dok)
    trm = (
        serial(nomor), nomor, tanggal_gradis(saat), jam_gradis(saat),
        nomor,  # the handheld puts the grading number in `mill` (inferred, K26)
        "", r.get("plate") or "", "", "",
        tiket, spb, foto,
        r.get("supplier_code") or "", sum(hitung[k] for k in _KOLOM_TOTAL),
    )
    trc = (str(urutan), nomor, None, None, "", *hitung.values())
    return trm, trc

