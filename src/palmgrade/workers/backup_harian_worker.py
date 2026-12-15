"""Makes the day's backup set of the console databases once per calendar day (sawit TODO N23).

Checked every hour, not timed for midnight: a PC switched off at night still gets its set at
the first hour it runs, and a console start makes the day's set straight away. Same PC only;
a copy off the PC (R2) is sawit TODO N24.
"""
from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from pathlib import Path

from ..repositories.backup_harian import buang_lama, salin_set

logger = logging.getLogger(__name__)

_INTERVAL_S = 3600
#: Days of sets kept. A week covers a fault noticed after a weekend.
SIMPAN_HARI = 7


class BackupHarianWorker:
    def __init__(
        self,
        berkas: list[Path],
        folder: Path,
        hari_ini: Callable[[], str],
        *,
        simpan: int = SIMPAN_HARI,
        interval_s: int = _INTERVAL_S,
    ) -> None:
        self._berkas = berkas
        self._folder = folder
        #: Calendar date `YYYY-MM-DD` in the factory time zone.
        self._hari_ini = hari_ini
        self._simpan = simpan
        self._interval_s = interval_s

    async def run_loop(self) -> None:
        logger.info("BackupHarianWorker started, one set a day in %s, %s days kept", self._folder, self._simpan)
        while True:
            try:
                await self.run_once()
            except Exception:
                logger.exception("Daily backup of console.db + erp_outbox.db failed; retrying in an hour")
            await asyncio.sleep(self._interval_s)

    async def run_once(self) -> None:
        tujuan = self._folder / self._hari_ini().replace("-", "")
        if tujuan.exists():
            return
        await asyncio.to_thread(salin_set, self._berkas, tujuan)
        logger.info("Daily backup of console.db + erp_outbox.db written: %s", tujuan)
        if dibuang := await asyncio.to_thread(buang_lama, self._folder, self._simpan):
            logger.info("Old daily backups removed: %s", ", ".join(dibuang))
