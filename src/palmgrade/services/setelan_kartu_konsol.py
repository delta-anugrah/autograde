"""Kartu NFC and FTP settings: `.env` plus what support changed on the Developer hub (2026-12-03).

The same pattern as the grading settings (`ConsoleService.setelan_grading`): a value saved from
the screen is kept in `sync_state` and beats `.env`; a field never saved keeps the `.env` value
and says so (`source`). Only the fields support changed are stored, so an old `.env` keeps
working and a later `.env` edit still reaches every field nobody touched (C1). The key starts
with `setelan_`, so no Danger Zone mode removes it (`domain/bahaya.kunci_state_dihapus`).

Every change is a WARNING (who, field, old and new value): the Log tab keeps WARNING for 180
days. The FTP password is never returned and never logged; its change is logged as "diubah".
"""
from __future__ import annotations

import json
import logging
import threading
from collections.abc import Callable
from dataclasses import replace
from typing import Any

from ..core.config import demo_mode_dari_env
from ..core.config_kartu import PEMBACA_DUMMY, SetelanKartu
from ..domain.setelan_kartu import FIELD_LAYAR
from ..repositories.console_repository import ConsoleStore

logger = logging.getLogger(__name__)

KUNCI_SETELAN_KARTU = "setelan_kartu_nfc"
SUMBER_KONSOL = "konsol"
SUMBER_ENV = "env"
#: Never written to the log or sent to the screen.
_RAHASIA = frozenset({"ftp_password"})


class SetelanKartuKonsol:
    def __init__(
        self, store: ConsoleStore, env: SetelanKartu, *, demo_mode: Callable[[], bool] = demo_mode_dari_env
    ) -> None:
        self._store = store
        self._env = env
        self._demo_mode = demo_mode
        self._kunci = threading.Lock()
        self._simpanan: dict[str, Any] | None = None

    def _tersimpan(self) -> dict[str, Any]:
        """Read once, then from memory: this runs on every tap and every 3 s poll of the tab."""
        with self._kunci:
            if self._simpanan is None:
                teks = self._store.get_state(KUNCI_SETELAN_KARTU)
                try:
                    isi = json.loads(teks) if teks else {}
                except ValueError:
                    logger.warning("Setelan Kartu NFC tersimpan tidak terbaca; .env dipakai")
                    isi = {}
                # A key from a newer build is dropped, not passed to the dataclass.
                dikenal = set(FIELD_LAYAR.values())
                self._simpanan = {k: v for k, v in isi.items() if k in dikenal} if isinstance(isi, dict) else {}
            return dict(self._simpanan)

    def efektif(self) -> SetelanKartu:
        return self._dengan(self._tersimpan())

    def efektif_tanpa(self, attr: str) -> SetelanKartu:
        """What would be in force if `attr` followed `.env` again (checked before `lupakan`)."""
        simpanan = self._tersimpan()
        simpanan.pop(attr, None)
        return self._dengan(simpanan)

    def pembaca_pabrik(self) -> str:
        """The reader `.env` plus the hub say, without the demo's forced dummy card: what the
        truck flow's default follows (rule 43), so the demo keeps its truck screen."""
        return replace(self._env, **self._tersimpan()).pembaca

    def _dengan(self, simpanan: dict[str, Any]) -> SetelanKartu:
        setelan = replace(self._env, **simpanan)
        if self._demo_mode():
            # The demo has no reader and no line containers: the dummy card is the only one.
            setelan = replace(setelan, pembaca_mentah=PEMBACA_DUMMY)
        return setelan

    def tampil(self) -> dict[str, Any]:
        """What the hub shows: values, `ftp_password_set` instead of the password, and where
        each value comes from."""
        setelan = self.efektif()
        simpanan = self._tersimpan()
        return {
            "reader": setelan.pembaca,
            "device_code": setelan.awalan_grading,
            "ftp_enabled": setelan.ftp_aktif,
            "ftp_user": setelan.ftp_user,
            "ftp_port": setelan.ftp_port,
            "ftp_password_set": bool(setelan.ftp_password),
            "grading_no_format": setelan.format_grading,
            "grading_photo": setelan.foto_aktif,
            "source": {
                layar: SUMBER_KONSOL if attr in simpanan else SUMBER_ENV for layar, attr in FIELD_LAYAR.items()
            },
            "demo_mode": self._demo_mode(),
        }

    def lupakan(self, attr: str, *, oleh: str) -> list[str]:
        """Drop the screen value of `attr`: `.env` is in force for it again. Answers `[attr]`
        when the value in force changed (what to apply), `[]` otherwise. Logged whenever a
        screen value was dropped; a field never saved changes nothing and logs nothing."""
        lama = self.efektif()
        with self._kunci:
            teks = self._store.get_state(KUNCI_SETELAN_KARTU)
            try:
                isi = json.loads(teks) if teks else {}
            except ValueError:
                isi = {}
            isi = isi if isinstance(isi, dict) else {}
            if attr not in isi:
                return []
            del isi[attr]
            self._store.set_state(KUNCI_SETELAN_KARTU, json.dumps(isi, sort_keys=True))
            self._simpanan = None
        baru = getattr(self.efektif(), attr)
        logger.warning(
            "Setelan Kartu NFC %s kembali ke nilai .env oleh %s%s", attr, oleh,
            "" if attr in _RAHASIA else f": {getattr(lama, attr)!r} -> {baru!r}",
        )
        return [attr] if getattr(lama, attr) != baru else []

    def simpan(self, perubahan: dict[str, Any], *, oleh: str) -> list[str]:
        """Store the fields whose value differs from what is in force now; answer their names."""
        lama = self.efektif()
        beda = {k: v for k, v in perubahan.items() if getattr(lama, k) != v}
        if not beda:
            return []
        with self._kunci:
            teks = self._store.get_state(KUNCI_SETELAN_KARTU)
            try:
                isi = json.loads(teks) if teks else {}
            except ValueError:
                isi = {}
            isi = {**(isi if isinstance(isi, dict) else {}), **beda}
            self._store.set_state(KUNCI_SETELAN_KARTU, json.dumps(isi, sort_keys=True))
            self._simpanan = None
        logger.warning(
            "Setelan Kartu NFC diubah oleh %s: %s", oleh,
            ", ".join(
                f"{k} diubah" if k in _RAHASIA else f"{k} {getattr(lama, k)!r} -> {v!r}"
                for k, v in sorted(beda.items())
            ),
        )
        return sorted(beda)
