"""Keeps the daily grading files fresh (client trial 2026-12-02).

Tap 2 already rewrites its day's file; this catches the bunches that reach the console
after their truck was released (a line's outbox catching up), and the day before, for a
grading that finished around the day cutoff. It also removes the file of any day whose
gradings were wiped (Danger Zone, reset), so RSP never pulls them.
"""
from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from datetime import date, timedelta

from ..services.ekspor_grading import EksporGrading

logger = logging.getLogger(__name__)

_INTERVAL_S = 300


class EksporGradingWorker:
    def __init__(
        self,
        ekspor: EksporGrading,
        hari_ini: Callable[[], str],
        *,
        interval_s: int = _INTERVAL_S,
        aktif: Callable[[], bool] = lambda: True,
    ) -> None:
        self._ekspor = ekspor
        self._hari_ini = hari_ini
        self._interval_s = interval_s
        #: Started at every boot since the reader can be switched on from the Developer hub
        #: (2026-12-03); does nothing while it is off.
        self._aktif = aktif

    async def run_loop(self) -> None:
        logger.info("EksporGradingWorker started, rewriting the grading files every %ss", self._interval_s)
        while True:
            try:
                await self.run_once()
            except Exception:
                logger.exception("Grading file for RSP not rewritten; retrying next tick")
            await asyncio.sleep(self._interval_s)

    async def run_once(self) -> None:
        if not self._aktif():
            return
        hari = self._hari_ini()
        kemarin = (date.fromisoformat(hari) - timedelta(days=1)).isoformat()
        for work_date in (kemarin, hari):
            await asyncio.to_thread(self._ekspor.tulis, work_date)
        if dibuang := await asyncio.to_thread(self._ekspor.buang_yatim):
            logger.warning("Grading files of wiped days removed from the FTP folder: %s", ", ".join(dibuang))
