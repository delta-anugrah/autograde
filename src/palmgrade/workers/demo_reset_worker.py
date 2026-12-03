"""Reset demo once at the start of every working day (DEMO_MODE only, 2026-12-03).

Started by the lifespan only on a demo console, so what one visitor left in Demo manual is
gone by the next day. A factory console never runs it.
"""
from __future__ import annotations

import asyncio
import logging

from ..services.demo_manual import DemoManual

logger = logging.getLogger(__name__)

_INTERVAL_S = 60


class DemoResetWorker:
    def __init__(self, demo: DemoManual, *, interval_s: float = _INTERVAL_S) -> None:
        self._demo = demo
        self._interval_s = interval_s
        self._hari: str | None = None

    async def run_loop(self) -> None:
        logger.info("DemoResetWorker started, Demo manual data is cleared every working day")
        while True:
            try:
                await self.run_once()
            except Exception:
                logger.exception("Daily demo reset failed; retrying next tick")
            await asyncio.sleep(self._interval_s)

    async def run_once(self) -> bool:
        hari = self._demo.console.today()
        if self._hari is None:
            # The first tick only learns the day: a console restart is not a new day.
            self._hari = hari
            return False
        if hari == self._hari:
            return False
        self._hari = hari
        await self._demo.reset(oleh="otomatis (hari kerja baru)")
        return True
