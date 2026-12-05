"""Demo manual (DEMO_MODE only, 2026-12-03): real server data on the demo console.

With the Demo manual switch on, a signed-in visitor stops the browser simulation and drives
the server instead: "Kirim 10 janjang" feeds a line ten bunches through the console's own
ingest, and the card buttons run the real NFC flow on the dummy card. The demo has no camera
lines, so the line assignment is answered by `LineClientDemo`.

Every visitor shares this state: two people using Demo manual at once see each other's trucks.
Reset demo (and the automatic one each new working day) removes only what Demo manual made:
NFC trips, demo bunches and SPB bunches, SPB trucks on the lines, the dummy cards. The seeded
history and every setting and account stay, so the demo keeps its year of data.
"""
from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import datetime
from typing import Any

from ..core.config import demo_mode_dari_env
from ..domain.demo_manual import JEDA_JANJANG_DETIK, JUMLAH_JANJANG, payload_janjang
from ..domain.operator_error import DEMO_BATAS_TERCAPAI, DEMO_JANJANG_BERJALAN, DEMO_RESET_BERJALAN, InvalidInput
from .console_service import ConsoleService
from .grading_kartu import GradingKartu

logger = logging.getLogger(__name__)

#: The demo faces the internet: sends (10 bunches each) allowed between two resets.
KIRIMAN_DEMO_MAKS = 100


class DemoManual:
    def __init__(self, console: ConsoleService, grading: GradingKartu, *, jeda_s: float = JEDA_JANJANG_DETIK) -> None:
        self.console = console
        #: The card flow: its dummy card file and daily files are what Reset demo clears.
        self.grading = grading
        self._jeda_s = jeda_s
        #: One send per line at a time; a second press while one runs is refused.
        self._jalan: dict[str, asyncio.Task[None]] = {}
        self._reset_jalan = False
        #: Sends since the last reset. shortcut: in memory, so a restart lets another
        #: `KIRIMAN_DEMO_MAKS` in; the daily reset bounds it anyway. Count rows if that matters.
        self._kiriman = 0

    def berjalan(self) -> list[str]:
        return sorted(kode for kode, task in self._jalan.items() if not task.done())

    def kirim_janjang(self, line_code: str) -> dict[str, Any]:
        """Start ten bunches on one line, about 1.5 s apart, and answer at once: the request
        never waits for them (rule 30). `line_tidak_dikenal` for an unknown line; refused while
        Reset demo runs and after `KIRIMAN_DEMO_MAKS` sends since the last reset."""
        line = self.console._require_line(line_code)
        if self._reset_jalan:
            raise InvalidInput(DEMO_RESET_BERJALAN, "reset demo sedang berjalan")
        if line_code in self.berjalan():
            raise InvalidInput(DEMO_JANJANG_BERJALAN, "line ini masih mengirim janjang", line=line_code)
        if self._kiriman >= KIRIMAN_DEMO_MAKS:
            raise InvalidInput(DEMO_BATAS_TERCAPAI, "batas kiriman demo tercapai; tekan Reset demo")
        self._kiriman += 1
        self._jalan[line_code] = asyncio.create_task(self._kirim(line_code, line.machine_id))
        return {"line_code": line_code, "jumlah": JUMLAH_JANJANG}

    def batal(self, line_code: str) -> bool:
        task = self._jalan.pop(line_code, None)
        if task is None or task.done():
            return False
        task.cancel()
        return True

    async def batal_semua(self) -> None:
        """Cancel every send and wait until each has stopped (Reset demo, console shutdown)."""
        tasks = [task for task in self._jalan.values() if not task.done()]
        self._jalan.clear()
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    async def _kirim(self, line_code: str, machine_id: str) -> None:
        kunci = uuid.uuid4().hex
        try:
            for urut in range(JUMLAH_JANJANG):
                # Read per bunch: a tap 2 halfway through releases the truck, as on a real line.
                pegangan = (await asyncio.to_thread(self.console.store.assignments)).get(line_code) or {}
                payload = payload_janjang(
                    machine_id=machine_id,
                    assignment_id=pegangan.get("assignment_id") or None,
                    truck_id=pegangan.get("truck_id") or None,
                    kunci=kunci,
                    urut=urut,
                    timestamp=datetime.now(self.console.tz).isoformat(),
                )
                ingest = asyncio.ensure_future(asyncio.to_thread(self.console.ingest, payload))
                try:
                    await asyncio.shield(ingest)
                except asyncio.CancelledError:
                    # A cancel cannot stop the thread: wait for it, so whoever cancelled (Reset
                    # demo, shutdown) knows this bunch is in before it goes on.
                    await asyncio.wait({ingest})
                    raise
                if urut < JUMLAH_JANJANG - 1:
                    await asyncio.sleep(self._jeda_s)
        except asyncio.CancelledError:
            logger.info("Demo: kirim janjang di %s dibatalkan", line_code)
            raise
        except Exception:
            logger.exception("Demo: kirim janjang di %s berhenti", line_code)

    async def reset(self, *, oleh: str) -> dict[str, int]:
        """Remove what Demo manual made (see the module docstring); keep everything else. Under
        the card lock and then the assignment lock, the order tap 1 takes them, so a reset never
        runs halfway through a tap."""
        if not demo_mode_dari_env():
            raise RuntimeError("Reset demo dipanggil di luar DEMO_MODE")
        # No new send from here on (`demo_reset_berjalan`), and every running one awaited down to
        # its ingest thread, so no bunch lands after the delete.
        self._reset_jalan = True
        try:
            await self.batal_semua()
            async with self.grading._kunci, self.console._kunci_penugasan:
                hasil = await asyncio.to_thread(self.console.store.hapus_transaksi_demo)
                if (kartu := self.grading.kartu) is not None:
                    await asyncio.to_thread(kartu.kosongkan_semua)
                await asyncio.to_thread(self.grading.ekspor.buang_yatim)
            self._kiriman = 0
        finally:
            self._reset_jalan = False
        logger.warning("Reset demo oleh %s: %s", oleh, ", ".join(f"{k} {v}" for k, v in sorted(hasil.items())))
        return hasil
