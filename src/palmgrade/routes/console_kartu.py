"""Grading by NFC card (client trial 2026-12-02): the Kartu NFC tab and the tap lane.

Off (`NFC_READER=off`, the default): the list answers `aktif: false` and the screen keeps the
tab hidden; a tap is refused `nfc_mati`. Rules: `domain/kartu_nfc.py`.
"""
from __future__ import annotations

from fastapi import APIRouter

from ..domain.bahaya import HapusBerjalan
from ..domain.operator_error import LINE_TIDAK_MENJAWAB, SPB_TIDAK_SAH, InvalidInput
from ..domain.pembaruan import PembaruanBerjalan
from ..integrations.notifications.line_client import LineUnavailable
from ..schemas.console_schema import NfcTapBody
from .console_deps import Kartu, Operator, _operator_error

router = APIRouter(tags=["console"])


@router.get("/api/console/nfc/gradings")
def nfc_gradings(kartu: Kartu, operator: Operator) -> dict:
    """Today's trips with their counts, the dummy cards, and the day's file for RSP. Plain
    `def` (rule 30): SQLite only, so it runs in the thread pool."""
    return kartu.ringkasan()


@router.post("/api/console/nfc/tap")
async def nfc_tap(kartu: Kartu, operator: Operator, payload: NfcTapBody) -> dict:
    """One tap. 200 with `langkah` (mulai, selesai, tulis_ulang, sudah_selesai); a card the
    grading number could not be written to is still 200, with `kartu_ditulis: false`.
    400 for an unreadable SPB, 409 when the state refuses, 502 when no line answers."""
    try:
        return await kartu.tap(payload.spb or "")
    except InvalidInput as exc:
        status = 400 if exc.code == SPB_TIDAK_SAH else 502 if exc.code == LINE_TIDAK_MENJAWAB else 409
        raise _operator_error(status, exc) from exc
    except (PembaruanBerjalan, HapusBerjalan) as exc:
        raise _operator_error(409, exc) from exc
    except LineUnavailable as exc:
        raise _operator_error(502, exc) from exc


@router.post("/api/console/nfc/dummy-cards/clear")
async def nfc_dummy_card_clear(kartu: Kartu, operator: Operator, payload: NfcTapBody) -> dict:
    """Dummy reader only: a new trip from the client's first weighbridge, which empties the
    card's grading number (K13). The SPB rides in the body: it may hold `/`. 400 for an
    unreadable SPB, 409 `nfc_mati` with any other reader."""
    try:
        return await kartu.kartu_baru(payload.spb or "")
    except InvalidInput as exc:
        raise _operator_error(400 if exc.code == SPB_TIDAK_SAH else 409, exc) from exc
