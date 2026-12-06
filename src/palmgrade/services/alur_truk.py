"""Truck flow switch "Alur truk" (rule 43): stored in `sync_state`, read by the 2 s poll.

Never set = the default from the card reader (`domain/alur_truk.alur_bawaan`); support may pin
either value on Setelan > Mode Developer and drop it again ("Pakai bawaan PC"). Every change is
a WARNING with who, like the other hub settings (the Log tab keeps WARNING for 180 days).
"""
from __future__ import annotations

import logging
from typing import Any

from ..domain.alur_truk import ALUR_SAH, KUNCI_ALUR_TRUK, alur_bawaan, alur_berlaku
from ..repositories.console_repository import ConsoleStore
from .setelan_kartu_konsol import SUMBER_ENV, SUMBER_KONSOL, SetelanKartuKonsol

logger = logging.getLogger(__name__)


class AlurTruk:
    def __init__(self, store: ConsoleStore, setelan_kartu: SetelanKartuKonsol) -> None:
        self._store = store
        self._kartu = setelan_kartu

    def _tersimpan(self) -> str | None:
        return self._store.get_state(KUNCI_ALUR_TRUK)

    def berlaku(self) -> str:
        """The flow in force: one small read on every 2 s poll."""
        return alur_berlaku(self._tersimpan(), self._kartu.pembaca_pabrik())

    def tampil(self) -> dict[str, Any]:
        tersimpan = self._tersimpan()
        pembaca = self._kartu.pembaca_pabrik()
        return {
            "flow": alur_berlaku(tersimpan, pembaca),
            "default": alur_bawaan(pembaca),
            "source": SUMBER_KONSOL if tersimpan in ALUR_SAH else SUMBER_ENV,
        }

    def simpan(self, alur: str, *, oleh: str) -> dict[str, Any]:
        """Support only (route guard). `alur` was checked by the body schema."""
        lama = self.berlaku()
        self._store.set_state(KUNCI_ALUR_TRUK, alur)
        logger.warning("Alur truk diubah oleh %s: %s -> %s", oleh, lama, alur)
        return self.tampil()

    def pakai_bawaan(self, *, oleh: str) -> dict[str, Any]:
        """Forget the screen value: the default is in force again. Logged only when a value was
        stored; an empty string reads as "never set" (the store has no delete)."""
        if self._tersimpan() in ALUR_SAH:
            lama = self.berlaku()
            self._store.set_state(KUNCI_ALUR_TRUK, "")
            logger.warning("Alur truk kembali ke bawaan PC oleh %s: %s -> %s", oleh, lama, self.berlaku())
        return self.tampil()
