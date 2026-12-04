"""Stand-in line assignment for the demo console (DEMO_MODE only, Demo manual 2026-12-03).

The droplet runs no camera lines, so tap 1 of a card could never put its truck on a line. This
client answers the assignment call itself, for an SPB truck (grading by NFC card) and for a
release, and nothing else: every other call, and every other truck, goes the normal way and
fails as it does today, so seeded queue trucks never take the lines. A factory console never
builds it (`rakit_line_client`), and it refuses to work outside DEMO_MODE even if one did.
"""
from __future__ import annotations

import logging

from ...core.config import LineEndpoint, Settings, demo_mode_dari_env
from ...domain.kartu_nfc import adalah_truk_spb
from ...domain.operator_error import LINE_TIDAK_MENJAWAB
from .line_client import LineClient, LineUnavailable

logger = logging.getLogger(__name__)


class LineClientDemo(LineClient):
    async def assign_truck(
        self,
        line: LineEndpoint,
        *,
        assignment_id: str,
        truck_id: str,
        assigned_at: str,
        ffb_source: str | None = None,
        plate: str | None = None,
    ) -> None:
        if not demo_mode_dari_env():
            raise RuntimeError("LineClientDemo dipakai di luar DEMO_MODE")
        if truck_id and not adalah_truk_spb(truck_id):
            # Same refusal as a line that is not there: automatic assignment logs it and moves on.
            raise LineUnavailable(LINE_TIDAK_MENJAWAB, f"line {line.line_code} demo hanya menerima truk SPB")
        logger.info("Demo: line %s %s", line.line_code, f"menerima {truck_id}" if truck_id else "dilepas")


def rakit_line_client(settings: Settings) -> LineClient:
    """The real client everywhere except the demo console."""
    return LineClientDemo(settings) if demo_mode_dari_env() else LineClient(settings)
