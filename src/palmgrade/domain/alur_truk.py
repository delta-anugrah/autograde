"""Truck flow switch "Alur truk" (rule 43, 2026-12-05): the pure rules.

`autoerp` is the weighbridge flow (QR scan, Timbangan, trucks from AutoERP, unloading queue);
`nfc` is the client trial where the card decides the trip (rule 41). The switch only tidies the
screen: every route and the backend stay as they are (F3).
"""
from __future__ import annotations

ALUR_AUTOERP = "autoerp"
ALUR_NFC = "nfc"
ALUR_SAH = (ALUR_AUTOERP, ALUR_NFC)
#: `setelan_` prefix: no Danger Zone mode removes it (`domain/bahaya.kunci_state_dihapus`).
KUNCI_ALUR_TRUK = "setelan_alur_truk"
#: `core/config_kartu.PEMBACA_MATI` (the domain imports no config).
_PEMBACA_MATI = "off"


def alur_bawaan(pembaca: str) -> str:
    """Never set on this PC: a PC with a card reader runs the card flow."""
    return ALUR_AUTOERP if pembaca == _PEMBACA_MATI else ALUR_NFC


def alur_berlaku(tersimpan: str | None, pembaca: str) -> str:
    """The stored value when it is one we know, otherwise the default."""
    return tersimpan if tersimpan in ALUR_SAH else alur_bawaan(pembaca)
