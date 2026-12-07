"""Demo manual (DEMO_MODE only, 2026-12-03): the server side of the Demo section.

404 on a factory console (`require_demo`), 403 `mode_demo` without a session
(`tolak_tulis_saat_demo`), 403 `bukan_support` for an operator: the buttons sit on the
Developer hub. The card buttons sit on the Grading view's demo strip (2026-12-07): Timbangan 1
has its own route here (it guards the trip order); Tempel kartu and Timbangan 2 use the NFC routes.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends

from ..domain.operator_error import LINE_TIDAK_DIKENAL, SPB_TIDAK_SAH, InvalidInput
from ..schemas.console_schema import NfcTapBody
from .console_deps import DemoManualDep, Kartu, Support, _operator_error, require_demo, tolak_tulis_saat_demo

router = APIRouter(
    tags=["console"], dependencies=[Depends(require_demo), Depends(tolak_tulis_saat_demo)]
)


@router.get("/api/console/dev/demo/status")
def demo_status(demo: DemoManualDep, operator: Support) -> dict:
    """The lines still sending bunches, so the screen can show their buttons as busy."""
    return {"sending": demo.berjalan()}


@router.post("/api/console/dev/demo/lines/{line_code}/send-bunches")
async def demo_kirim_janjang(line_code: str, demo: DemoManualDep, operator: Support) -> dict:
    """Ten bunches on this line, about 1.5 s apart, through the console's own ingest. Answers
    at once; 409 `demo_janjang_berjalan` while this line still sends, `demo_reset_berjalan` while
    Reset demo runs, `demo_batas_tercapai` past the sends allowed since the last reset; 404 for an
    unknown line."""
    try:
        return demo.kirim_janjang(line_code)
    except InvalidInput as exc:
        raise _operator_error(404 if exc.code == LINE_TIDAK_DIKENAL else 409, exc) from exc


@router.post("/api/console/dev/demo/lines/{line_code}/cancel")
async def demo_batal(line_code: str, demo: DemoManualDep, operator: Support) -> dict:
    return {"line_code": line_code, "cancelled": demo.batal(line_code)}


@router.post("/api/console/dev/demo/weighbridge-1")
async def demo_timbang_1(kartu: Kartu, operator: Support, payload: NfcTapBody) -> dict:
    """The client's weighbridge 1 on the dummy card: empties its grading number (a new trip).
    409 `demo_trip_berjalan` while this SPB's trip still runs (tap 1 done, no tap 2)."""
    try:
        return await kartu.kartu_baru(payload.spb or "", tolak_trip_berjalan=True)
    except InvalidInput as exc:
        raise _operator_error(400 if exc.code == SPB_TIDAK_SAH else 409, exc) from exc


@router.post("/api/console/dev/demo/reset")
async def demo_reset(demo: DemoManualDep, operator: Support) -> dict:
    """Remove what Demo manual made; the seeded history, settings and accounts stay."""
    return {"removed": await demo.reset(oleh=operator["email"])}
