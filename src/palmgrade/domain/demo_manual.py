"""Demo manual (DEMO_MODE only, 2026-12-03): the bunches "Kirim 10 janjang" sends, pure.

The events are built exactly as a line builds them (`vision_event.build_event_payload`) and go
through the console's own ingest, so the screen counts them the way it counts real ones.
`capture_type` "demo" marks them for Reset demo.
"""
from __future__ import annotations

import zlib
from typing import Any

from .grade_class import JK, RIPE, TP, UNRIPE, verdict_for_class
from .vision_event import TP_PASS, build_event_payload

CAPTURE_DEMO = "demo"
JUMLAH_JANJANG = 10
JEDA_JANJANG_DETIK = 1.5
#: A mix like a real load: mostly ripe, some unripe and empty bunches, a few with a TP tag.
URUTAN_KELAS = (RIPE, RIPE, UNRIPE, RIPE, TP, JK, RIPE, UNRIPE, TP, RIPE)
assert len(URUTAN_KELAS) == JUMLAH_JANJANG

#: The bundled demo frames (`static/demo/frames.json`, `GET /demo/frame-N.webp`) and the class
#: each one shows; a test keeps this equal to the file (the domain reads no file).
JUMLAH_FRAME_DEMO = 5
FRAME_DEMO_PER_KELAS = {RIPE: (1, 2, 5), UNRIPE: (3, 4)}


def frame_demo(event_id: str, kelas: str | None) -> int:
    """The demo frame (1-based) a Demo manual bunch shows: one of its class when there is one,
    else any; always the same for one bunch (crc32, not `hash`, which changes per process)."""
    pilihan = FRAME_DEMO_PER_KELAS.get(kelas or "", tuple(range(1, JUMLAH_FRAME_DEMO + 1)))
    return pilihan[zlib.crc32(event_id.encode()) % len(pilihan)]


def payload_janjang(
    *, machine_id: str, assignment_id: str | None, truck_id: str | None, kunci: str, urut: int, timestamp: str
) -> dict[str, Any]:
    """Bunch number `urut` (0-based) of one send. `kunci` is unique per send, so the uuid5
    `event_id` never repeats across sends and a resend of the same bunch is still one row."""
    kelas = URUTAN_KELAS[urut % JUMLAH_JANJANG]
    tp = kelas == TP
    # A TP tag rides on a ripe bunch: the verdict and the paid count stay binary (rule 0).
    buah = RIPE if tp else kelas
    return build_event_payload(
        machine_id=machine_id,
        file_ts=f"demo-{kunci}-{urut}",
        timestamp=timestamp,
        ripeness_status=verdict_for_class(buah) or "REJ",
        ripeness_confidence=0.9,
        capture_type=CAPTURE_DEMO,
        image_path="",
        truck_id=truck_id,
        assignment_id=assignment_id,
        tp_status=TP_PASS if tp else None,
        tp_confidence=0.9 if tp else None,
        grade_class=buah,
    )
