"""SQL for grading by NFC card (client trial 2026-12-02, `domain/kartu_nfc.py`).

A mixin of `ConsoleStore`, like `GerbangStore`: the same connection and lock, and its own
file because `console_repository.py` may not pass 1,000 lines. One row per trip (`id`),
never per SPB: an SPB number may come back on a later trip (K13).
"""
from __future__ import annotations

import sqlite3
import threading
import uuid
from typing import Any

from ..core.config import demo_mode_dari_env
from ..domain.format_grading import FORMAT_BAWAAN, periode_urut
from ..domain.kartu_nfc import AWALAN_TRUK, nomor_grading
from ..domain.operator_error import NOMOR_GRADING_HABIS, InvalidInput

#: Tries at tap 2 to find a number never issued before (another format may have drawn the
#: same string on another day). Far above any real collision run; ends with its own code.
NOMOR_COBA_MAKS = 1000


def plat_spb(kolom: str) -> str:
    """SQL for the SPB number of an NFC card's truck in `kolom` (a truck id column), shown
    where its plate would be: such a truck is never in `trucks`. NULL for any other truck.
    The SQL twin of `domain/kartu_nfc.spb_dari_truk`; `kolom` is always a code constant."""
    return (
        f"CASE WHEN substr({kolom}, 1, {len(AWALAN_TRUK)}) = '{AWALAN_TRUK}' "
        f"THEN substr({kolom}, {len(AWALAN_TRUK) + 1}) END"
    )


#: For the queries on `assignments a` and on `inspections i`.
PLAT_SPB = plat_spb("a.truck_id")
PLAT_SPB_I = plat_spb("i.truck_id")

#: Which `nfc_gradings` ids `nfc_hari` reads (code constants, the day is bound as `?`). Two
#: indexed SELECTs joined by UNION, not one `OR`: `work_date = ? OR finished_at IS NULL`
#: scans the whole table on every 3 s poll of the tab, under the store lock line ingest waits on.
_HARI = "SELECT id FROM nfc_gradings WHERE work_date = ?"
_HARI_ATAU_TERBUKA = (
    _HARI + " UNION SELECT id FROM nfc_gradings INDEXED BY idx_nfc_gradings_terbuka WHERE finished_at IS NULL"
)


class KartuStore:
    """Provided by `ConsoleStore`: the connection and the lock."""

    _db: sqlite3.Connection
    _lock: threading.Lock

    def nfc_spb(self, spb_no: str) -> list[dict[str, Any]]:
        """Every trip of this SPB, newest first: what `putuskan_tap` decides from."""
        with self._lock:
            rows = self._db.execute(
                "SELECT * FROM nfc_gradings WHERE spb_no = ? ORDER BY started_at DESC", (spb_no,)
            ).fetchall()
        return [dict(r) for r in rows]

    def nfc_mulai(
        self, spb_no: str, *, work_date: str, started_at: float,
        doc_type: str | None = None, plate: str | None = None, supplier_code: str | None = None,
    ) -> str:
        """Tap 1, written BEFORE any line is asked: a console that dies between two lines
        still knows this trip is open, and the next tap releases what was assigned. The
        partial unique index refuses a second open trip of one SPB. The last three come
        from the client's card (`domain/kartu_gradis.py`), None for a bare number."""
        grading_id = str(uuid.uuid4())
        with self._lock, self._db:
            self._db.execute(
                """INSERT INTO nfc_gradings (id, spb_no, work_date, started_at, doc_type, plate, supplier_code)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (grading_id, spb_no, work_date, started_at, doc_type, plate, supplier_code),
            )
        return grading_id

    def nfc_tautkan(self, grading_id: str, assignment_id: str, line: str) -> None:
        with self._lock, self._db:
            self._db.execute(
                "INSERT OR IGNORE INTO nfc_assignments (assignment_id, grading_id, line) VALUES (?, ?, ?)",
                (assignment_id, grading_id, line),
            )

    def nfc_batal_mulai(self, grading_id: str) -> None:
        """Tap 1 put the truck on no line at all: forget the trip, so the next tap starts
        again rather than finishing a grading that never ran."""
        with self._lock, self._db:
            self._db.execute(
                """DELETE FROM nfc_gradings WHERE id = ? AND finished_at IS NULL
                   AND NOT EXISTS (SELECT 1 FROM nfc_assignments WHERE grading_id = ?)""",
                (grading_id, grading_id),
            )

    def nfc_selesai(
        self, grading_id: str, *, finished_at: float, work_date: str, awalan: str,
        format_grading: str = FORMAT_BAWAAN,
    ) -> str:
        """Tap 2: close the trip with the next grading number of `work_date`, the working day
        of tap 2 (K14), which it now belongs to; the counter runs per day or per year, as the
        format's date part says (`format_grading.periode_urut`). One transaction, so two closes can never draw
        the same number. A trip already closed keeps its number and its day.

        A number found in `nfc_nomor_terbit` (issued before, maybe under another format) is
        skipped: the counter moves on. No free number within `NOMOR_COBA_MAKS` tries =
        `nomor_grading_habis`, and the whole transaction (counter included) rolls back."""
        try:
            with self._lock, self._db:
                row = self._db.execute(
                    "SELECT grading_no FROM nfc_gradings WHERE id = ?", (grading_id,)
                ).fetchone()
                if row is None:
                    raise LookupError(grading_id)
                if row["grading_no"]:
                    return str(row["grading_no"])
                nomor = self._nomor_bebas(work_date, awalan, format_grading)
                self._db.execute(
                    "INSERT INTO nfc_nomor_terbit (grading_no, issued_at) VALUES (?, ?)", (nomor, finished_at)
                )
                self._db.execute(
                    """UPDATE nfc_gradings SET finished_at = ?, grading_no = ?, work_date = ?, device = ?
                       WHERE id = ?""",
                    (finished_at, nomor, work_date, awalan, grading_id),
                )
        except sqlite3.IntegrityError as exc:
            # Never a bare 500 after the lines were released: the same refusal as a long run.
            raise InvalidInput(NOMOR_GRADING_HABIS, "nomor grading bentrok dengan nomor lama") from exc
        return nomor

    def _nomor_bebas(self, work_date: str, awalan: str, format_grading: str) -> str:
        """Inside the caller's transaction. From `nfc_urut`, never a COUNT of `nfc_gradings`:
        after a Danger Zone wipe the count restarts at 0 while cards still carry old numbers.

        `nfc_urut.work_date` holds the counter's period: a working day (`2026-12-10`) or a
        year (`2026`). Same table, no schema change: the two keys never meet, and an older
        image only ever reads day keys."""
        periode = periode_urut(format_grading, work_date)
        for _ in range(NOMOR_COBA_MAKS):
            self._db.execute(
                """INSERT INTO nfc_urut (work_date, urut) VALUES (?, 1)
                   ON CONFLICT(work_date) DO UPDATE SET urut = urut + 1""",
                (periode,),
            )
            urut = self._db.execute(
                "SELECT urut FROM nfc_urut WHERE work_date = ?", (periode,)
            ).fetchone()[0]
            nomor = nomor_grading(awalan, work_date, urut, format_grading)
            if self._db.execute(
                "SELECT 1 FROM nfc_nomor_terbit WHERE grading_no = ?", (nomor,)
            ).fetchone() is None:
                return nomor
        raise InvalidInput(NOMOR_GRADING_HABIS, "tidak ada nomor grading bebas; ganti format")

    def nfc_kartu_ditulis(self, grading_id: str, ditulis_at: float) -> None:
        with self._lock, self._db:
            self._db.execute(
                "UPDATE nfc_gradings SET card_written_at = ? WHERE id = ? AND card_written_at IS NULL",
                (ditulis_at, grading_id),
            )

    def nfc_terbuka_di_line(self) -> bool:
        """Any open trip whose SPB truck a line still holds. An open trip on no line (tap 2
        released them and then `nomor_grading_habis` rolled the close back) does not count."""
        with self._lock:
            row = self._db.execute(
                f"""SELECT 1 FROM nfc_gradings g INDEXED BY idx_nfc_gradings_terbuka
                    JOIN assignments a ON a.truck_id = '{AWALAN_TRUK}' || g.spb_no
                    WHERE g.finished_at IS NULL LIMIT 1"""
            ).fetchone()
        return row is not None

    def nfc_isi_alat(self, awalan: str) -> int:
        """Console start: a trip closed before `nfc_gradings.device` existed (schema 6) gets the
        device code in force now, before any change can rename its file. Safe to repeat."""
        with self._lock, self._db:
            return self._db.execute(
                "UPDATE nfc_gradings SET device = ? WHERE device IS NULL AND grading_no IS NOT NULL", (awalan,)
            ).rowcount

    def hapus_transaksi_demo(self) -> dict[str, int]:
        """Reset demo (DEMO_MODE only, `services/demo_manual.py`), one transaction: every NFC
        trip, the bunches Demo manual sent or an SPB truck got, and SPB trucks off the lines.
        The seeded history and `nfc_urut` stay (numbers on cards are never drawn twice)."""
        if not demo_mode_dari_env():
            raise RuntimeError("hapus_transaksi_demo dipanggil di luar DEMO_MODE")
        spb = f"substr(truck_id, 1, {len(AWALAN_TRUK)}) = '{AWALAN_TRUK}'"
        with self._lock, self._db:
            return {
                "janjang": self._db.execute(
                    f"DELETE FROM inspections WHERE capture_type = 'demo' OR {spb}"
                ).rowcount,
                "trip": self._db.execute("DELETE FROM nfc_gradings").rowcount,
                "penugasan_trip": self._db.execute("DELETE FROM nfc_assignments").rowcount,
                "line": self._db.execute(
                    f"UPDATE assignments SET assignment_id = '', truck_id = NULL WHERE {spb}"
                ).rowcount,
            }

    def nfc_hari_selesai(self) -> set[str]:
        """The working days that still have a finished grading (their daily file is valid)."""
        with self._lock:
            rows = self._db.execute(
                "SELECT DISTINCT work_date FROM nfc_gradings WHERE grading_no IS NOT NULL"
            ).fetchall()
        return {r[0] for r in rows}

    def nfc_nomor_selesai(self) -> set[str]:
        """Every grading number of a finished trip still stored (its photo may stay)."""
        with self._lock:
            rows = self._db.execute("SELECT grading_no FROM nfc_gradings WHERE grading_no IS NOT NULL").fetchall()
        return {r[0] for r in rows}

    def nfc_foto_hari(self, work_date: str) -> dict[str, tuple[str, str]]:
        """Grading number -> (line, `image_path`) of the first bunch with a photo, per finished
        trip of one working day. The first, not the last: a bunch landing late never changes it."""
        with self._lock:
            rows = self._db.execute(
                """SELECT g.grading_no, i.line_code, i.image_path
                   FROM nfc_gradings g
                   JOIN nfc_assignments na ON na.grading_id = g.id
                   JOIN inspections i ON i.assignment_id = na.assignment_id
                   WHERE g.work_date = ? AND g.grading_no IS NOT NULL AND COALESCE(i.image_path, '') != ''
                   ORDER BY i.timestamp DESC""",
                (work_date,),
            ).fetchall()
        # Newest first, so the oldest bunch of each trip is the one left in the dict.
        return {nomor: (line, path) for nomor, line, path in rows}

    def nfc_hari(self, work_date: str, *, dengan_terbuka: bool = False) -> list[dict[str, Any]]:
        """Every trip of one working day, newest first, with its bunches counted in SQL. A
        closed trip belongs to the day of its tap 2 (K14). `dengan_terbuka` adds the trips
        still open from an earlier day (started before the cutoff): the tab must show what
        holds the lines.

        The counts are read live, never stored at tap 2: a bunch still in a line's outbox
        when the truck was released lands later and is counted then, as for a visit.
        """
        pilih = _HARI_ATAU_TERBUKA if dengan_terbuka else _HARI
        # The one recap definition (TP = ACC with tp_confidence > 0.8); imported here because
        # console_repository imports this module.
        from .console_repository import _KOLOM_REKAP

        with self._lock:
            rows = self._db.execute(
                f"""WITH pilih(id) AS MATERIALIZED ({pilih})
                    SELECT g.id, g.spb_no, g.work_date, g.started_at, g.finished_at, g.grading_no,
                           g.card_written_at, g.device, g.doc_type, g.plate, g.supplier_code,
                           COALESCE(r.total, 0) AS total, COALESCE(r.ripe, 0) AS ripe,
                           COALESCE(r.unripe, 0) AS unripe, COALESCE(r.jk, 0) AS jk,
                           COALESCE(r.tangkai_panjang, 0) AS tp,
                           (SELECT GROUP_CONCAT(line, ', ') FROM
                               (SELECT DISTINCT line FROM nfc_assignments
                                WHERE grading_id = g.id ORDER BY line)) AS lines
                    FROM nfc_gradings g
                    LEFT JOIN (
                        SELECT na.grading_id, {_KOLOM_REKAP}
                        FROM nfc_assignments na
                        JOIN inspections ON inspections.assignment_id = na.assignment_id
                        WHERE na.grading_id IN (SELECT id FROM pilih)
                        GROUP BY na.grading_id
                    ) r ON r.grading_id = g.id
                    WHERE g.id IN (SELECT id FROM pilih)
                    ORDER BY g.started_at DESC""",
                (work_date,),
            ).fetchall()
        return [dict(r) for r in rows]
