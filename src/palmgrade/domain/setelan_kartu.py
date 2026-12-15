"""Kartu NFC and FTP settings changed from the Developer hub (2026-12-03): the pure rules.

Support changes them on Setelan > Mode Developer instead of editing `.env` over AnyDesk. A value
saved from the screen beats `.env` (`services/setelan_kartu_konsol.py`); an old `.env` keeps
working because nothing is stored until support saves (C1). Unlike `SetelanKartu.dari_env`,
which quietly falls back to a default, a value typed on the screen is refused with its own code:
support is looking at the field and can fix it.
"""
from __future__ import annotations

import re
from typing import Any

from .operator_error import (
    ALAT_TIDAK_SAH,
    FTP_PORT_TIDAK_SAH,
    FTP_SANDI_TIDAK_SAH,
    FTP_USER_TIDAK_SAH,
    PEMBACA_TIDAK_SAH,
    InvalidInput,
)

#: The readers the screen offers: `core/config_kartu.PEMBACA_SAH` (a test keeps them equal; the
#: domain imports no config).
PEMBACA_SAH = ("off", "dummy")
#: The device code (`{ALAT}` and the export file name): what `GRADING_NO_PREFIX` keeps.
_ALAT = re.compile(r"[A-Z0-9]{1,8}")
_FTP_USER = re.compile(r"[A-Za-z0-9_.\-]{1,32}")
FTP_SANDI_MIN = 8
FTP_SANDI_MAKS = 128
#: Below 1024 needs root, which the console never has: the bind would fail after the save.
FTP_PORT_MIN = 1024
FTP_PORT_MAKS = 65535

#: Screen field name -> `SetelanKartu` attribute. The screen speaks English (B2), the
#: dataclass keeps the names the env reader already uses.
FIELD_LAYAR = {
    "reader": "pembaca_mentah",
    "device_code": "awalan_grading",
    "ftp_enabled": "ftp_aktif",
    "ftp_user": "ftp_user",
    "ftp_password": "ftp_password",
    "ftp_port": "ftp_port",
    "grading_no_format": "format_grading",
    "grading_photo": "foto_aktif",
}


def _pembaca(nilai: Any) -> str:
    teks = str(nilai).strip().lower()
    if teks not in PEMBACA_SAH:
        raise InvalidInput(PEMBACA_TIDAK_SAH, f"pembaca kartu {nilai!r} tidak dikenal")
    return teks


def baca_alat(nilai: Any) -> str:
    """The device code, upper case: one to eight letters or digits."""
    teks = str(nilai).strip().upper()
    if not _ALAT.fullmatch(teks):
        raise InvalidInput(ALAT_TIDAK_SAH, "kode alat 1 sampai 8 huruf atau angka")
    return teks


def _ftp_user(nilai: Any) -> str:
    teks = str(nilai).strip()
    if not _FTP_USER.fullmatch(teks):
        raise InvalidInput(FTP_USER_TIDAK_SAH, "user FTP 1 sampai 32 huruf, angka, titik, garis")
    return teks


def _ftp_sandi(nilai: Any) -> str:
    teks = str(nilai)
    if not (FTP_SANDI_MIN <= len(teks) <= FTP_SANDI_MAKS) or not teks.isprintable():
        raise InvalidInput(FTP_SANDI_TIDAK_SAH, "sandi FTP 8 sampai 128 karakter")
    return teks


def _ftp_port(nilai: Any) -> int:
    try:
        port = int(str(nilai).strip())
    except ValueError:
        port = 0
    if not (FTP_PORT_MIN <= port <= FTP_PORT_MAKS):
        raise InvalidInput(FTP_PORT_TIDAK_SAH, "port FTP 1024 sampai 65535")
    return port


_PEMBACA_FIELD = {
    "reader": _pembaca,
    "device_code": baca_alat,
    "ftp_enabled": bool,
    "ftp_user": _ftp_user,
    "ftp_password": _ftp_sandi,
    "ftp_port": _ftp_port,
    # Checked whole by `format_grading.baca_format` in the service, together with the device
    # code in force: a longer code can push a format past 32 characters.
    "grading_no_format": lambda nilai: str(nilai).strip(),
    "grading_photo": bool,
}


def bersihkan_setelan_kartu(payload: dict[str, Any]) -> dict[str, Any]:
    """The fields support sent, checked, keyed by `SetelanKartu` attribute.

    A field left out (None) is not changed. An empty password is "keep the stored one": the
    screen never receives the password, so its box is always empty until support types one.
    """
    hasil: dict[str, Any] = {}
    for nama, baca in _PEMBACA_FIELD.items():
        nilai = payload.get(nama)
        if nilai is None or (nama == "ftp_password" and nilai == ""):
            continue
        hasil[FIELD_LAYAR[nama]] = baca(nilai)
    return hasil
