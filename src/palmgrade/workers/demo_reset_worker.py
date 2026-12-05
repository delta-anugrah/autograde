"""Reset demo once at the start of every working day (DEMO_MODE only, 2026-12-03).

Started by the lifespan only on a demo console, so what one visitor left in Demo manual is
gone by the next day. A factory console never runs it.
"""
from __future__ import annotations

import asyncio
import logging

from ..domain.alur_truk import KUNCI_ALUR_TRUK
from ..services.demo_manual import DemoManual

logger = logging.getLogger(__name__)

_INTERVAL_S = 60
#: `sync_state` row holding the working day of the last reset (demo consoles only).
KUNCI_HARI_RESET = "demo_reset_hari"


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
        store = self._demo.console.store
        if self._hari is None:
            # The day of the last reset, on disk: a restart is not a new day, but a console that
            # was down over the day boundary still resets once. No row yet = learn today.
            self._hari = await asyncio.to_thread(store.get_state, KUNCI_HARI_RESET) or hari
            if self._hari == hari:
                await asyncio.to_thread(store.set_state, KUNCI_HARI_RESET, hari)
                return False
        if hari == self._hari:
            return False
        await self._demo.reset(oleh="otomatis (hari kerja baru)")
        # The public demo starts every day on its default truck flow (rule 43): a visitor's switch to
        # the NFC screen is not left for the next day. Empty = never set (the store has no delete).
        await asyncio.to_thread(store.set_state, KUNCI_ALUR_TRUK, "")
        # Only after a reset that ran: a failed one is tried again next tick.
        self._hari = hari
        await asyncio.to_thread(store.set_state, KUNCI_HARI_RESET, hari)
        return True
