"""Grading by NFC card (client trial 2026-12-02): the Kartu NFC tab and the tap lane.

Off (`NFC_READER=off`, the default): the list answers `aktif: false` and the screen keeps the
tab hidden; a tap is refused `nfc_mati`. Rules: `domain/kartu_nfc.py`.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from ..domain.bahaya import HapusBerjalan
from ..domain.operator_error import LINE_TIDAK_MENJAWAB, NFC_TRIP_TERBUKA, SPB_TIDAK_SAH, InvalidInput
from ..domain.pembaruan import PembaruanBerjalan
from ..integrations.notifications.line_client import LineUnavailable
from ..schemas.console_schema import AlurTrukBody, NfcTapBody, SetelanKartuBody, SetelanKartuEnvBody
from .console_deps import AlurTrukDep, Kartu, Operator, Support, _operator_error, tolak_tulis_saat_demo

router = APIRouter(tags=["console"], dependencies=[Depends(tolak_tulis_saat_demo)])


@router.get("/api/console/dev/nfc-settings")
def nfc_settings(kartu: Kartu, operator: Support) -> dict:
    """Developer hub: the Kartu NFC and FTP values in force and where each comes from. The FTP
    password never leaves the server: only `ftp_password_set`. Support only (rule 21)."""
    return kartu.setelan_tampil()


@router.get("/api/console/dev/nfc-settings/preview")
def nfc_settings_preview(
    kartu: Kartu, operator: Support, format: str = Query("", max_length=200), device: str = ""
) -> dict:
    """The live preview of a grading number format: `{contoh, periode}`, the first number of the
    counter's period (`hari` or `tahun`), or 400 with the code the save would give. Nothing is stored."""
    try:
        return kartu.contoh_nomor(format, device or None)
    except InvalidInput as exc:
        raise _operator_error(400, exc) from exc


@router.post("/api/console/dev/nfc-settings")
async def nfc_settings_simpan(kartu: Kartu, operator: Support, payload: SetelanKartuBody) -> dict:
    """Save and apply at once (reader, device code, number format, FTP restarted). 400 with the
    field's code for a refused value, 409 `nfc_trip_terbuka` for a device code or format change
    while an open trip's truck is still on a line."""
    try:
        return await kartu.simpan_setelan(payload.model_dump(), oleh=operator["email"])
    except InvalidInput as exc:
        raise _operator_error(409 if exc.code == NFC_TRIP_TERBUKA else 400, exc) from exc


@router.post("/api/console/dev/nfc-settings/use-env")
async def nfc_settings_pakai_env(kartu: Kartu, operator: Support, payload: SetelanKartuEnvBody) -> dict:
    """"Pakai nilai .env" for one field: the screen value is forgotten and `.env` is in force
    again, applied at once and logged. Same refusals as a save."""
    try:
        return await kartu.pakai_env(payload.field, oleh=operator["email"])
    except InvalidInput as exc:
        raise _operator_error(409 if exc.code == NFC_TRIP_TERBUKA else 400, exc) from exc


@router.get("/api/console/dev/truck-flow")
def truck_flow(alur: AlurTrukDep, operator: Support) -> dict:
    """Truck flow switch (rule 43): the flow in force, the PC default, and where it comes from.
    Plain `def` (rule 30): one SQLite read."""
    return alur.tampil()


@router.post("/api/console/dev/truck-flow")
def truck_flow_simpan(alur: AlurTrukDep, operator: Support, payload: AlurTrukBody) -> dict:
    """Support only, logged WARNING with who. The screen only hides; no route changes (F3)."""
    return alur.simpan(payload.flow, oleh=operator["email"])


@router.post("/api/console/dev/truck-flow/use-default")
def truck_flow_bawaan(alur: AlurTrukDep, operator: Support) -> dict:
    """"Pakai bawaan PC": the default from the card reader is in force again."""
    return alur.pakai_bawaan(oleh=operator["email"])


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
