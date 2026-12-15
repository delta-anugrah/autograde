"""Settings for grading by NFC card and the daily SQLite export (client trial, 2026-12-02).

A module of its own because `core/config.py` may not pass 1,000 lines
(`tests/unit/test_ukuran_berkas.py`); `Settings.kartu` holds one instance, so every value
still comes from the environment through `Settings` (standard B7). Everything is off by
default: a mill without a card reader sees no change. Rules: `domain/kartu_nfc.py`.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

from ..domain.format_grading import FORMAT_BAWAAN

#: `NFC_READER` values. `off` (default) hides the Kartu NFC tab. `dummy` keeps each card's
#: content in a file on this PC, so the whole flow runs without a reader. A real USB reader
#: (`pcsc`) comes once the client sends the card spec (sawit PERTANYAAN-TERBUKA K1).
PEMBACA_MATI = "off"
PEMBACA_DUMMY = "dummy"
PEMBACA_SAH = (PEMBACA_MATI, PEMBACA_DUMMY)

#: Grading number prefix when `GRADING_NO_PREFIX` is empty or unreadable.
AWALAN_BAWAAN = "AG01"
_AWALAN_MAKS = 8

#: FTP defaults. 2121, not 21: the console does not run as root. With host networking (every
#: compose here) the range is opened on the PC firewall; with mapped ports it must be published too.
FTP_PORT_BAWAAN = 2121
FTP_USER_BAWAAN = "rsp"
FTP_PASIF_BAWAAN = (30000, 30009)
FTP_DENGAR_BAWAAN = "0.0.0.0"  # noqa: S104 - default kept for a PC with one card; FTP_BIND narrows it


def _awalan(teks: str) -> str:
    awalan = re.sub(r"[^A-Z0-9]", "", teks.upper())[:_AWALAN_MAKS]
    return awalan or AWALAN_BAWAAN


def _port(teks: str, bawaan: int) -> int:
    try:
        nilai = int(teks)
    except ValueError:
        return bawaan
    return nilai if 1 <= nilai <= 65535 else bawaan


def _rentang_pasif(teks: str) -> tuple[int, int]:
    """`30000-30009` read as (30000, 30009); anything else falls back to the default."""
    cocok = re.fullmatch(r"\s*(\d+)\s*-\s*(\d+)\s*", teks)
    if not cocok:
        return FTP_PASIF_BAWAAN
    awal, akhir = int(cocok.group(1)), int(cocok.group(2))
    if not (1024 <= awal <= akhir <= 65535):
        return FTP_PASIF_BAWAAN
    return awal, akhir


@dataclass(frozen=True)
class SetelanKartu:
    #: The raw `NFC_READER` text; `pembaca` is what the console uses.
    pembaca_mentah: str
    awalan_grading: str
    ftp_aktif: bool
    ftp_port: int
    ftp_user: str
    ftp_password: str = field(repr=False)
    ftp_pasif: tuple[int, int] = FTP_PASIF_BAWAAN
    #: The address RSP connects to. Required in Docker: without it the passive reply names
    #: the container's own IP, which RSP cannot reach.
    ftp_alamat_luar: str = ""
    #: The address the FTP server listens on (`FTP_BIND`). Default every card; on the client
    #: PC set the mill-LAN IP, so the plain-text password is not offered on the internet card
    #: or ZeroTier too. A wrong address fails the bind and shows as stopped on the tab.
    ftp_alamat_dengar: str = FTP_DENGAR_BAWAAN
    #: The grading number template; only the Developer hub changes it (no env var).
    format_grading: str = FORMAT_BAWAAN
    #: One photo per grading in the FTP folder (`gradingphoto/<number>.jpg`, sawit N21); only the
    #: Developer hub changes it (no env var). On by default: the handheld always sends one (K27).
    foto_aktif: bool = True

    @property
    def pembaca(self) -> str:
        """An unknown value reads as off (the lifespan logs it once): a typo never turns
        on a flow nobody set up."""
        return self.pembaca_mentah if self.pembaca_mentah in PEMBACA_SAH else PEMBACA_MATI

    @property
    def aktif(self) -> bool:
        return self.pembaca != PEMBACA_MATI

    @classmethod
    def dari_env(cls) -> SetelanKartu:
        return cls(
            pembaca_mentah=os.getenv("NFC_READER", PEMBACA_MATI).strip().lower() or PEMBACA_MATI,
            awalan_grading=_awalan(os.getenv("GRADING_NO_PREFIX", "")),
            ftp_aktif=os.getenv("FTP_ENABLED", "").strip().lower() in ("1", "true", "yes"),
            ftp_port=_port(os.getenv("FTP_PORT", ""), FTP_PORT_BAWAAN),
            ftp_user=os.getenv("FTP_USER", "").strip() or FTP_USER_BAWAAN,
            ftp_password=os.getenv("FTP_PASSWORD", ""),
            ftp_pasif=_rentang_pasif(os.getenv("FTP_PASSIVE_PORTS", "")),
            ftp_alamat_luar=os.getenv("FTP_MASQUERADE_ADDRESS", "").strip(),
            ftp_alamat_dengar=os.getenv("FTP_BIND", "").strip() or FTP_DENGAR_BAWAAN,
        )
