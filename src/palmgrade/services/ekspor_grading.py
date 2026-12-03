"""The daily grading file the client's RSP service pulls over FTP (client trial 2026-12-02).

One SQLite file per working day, holding every grading finished (tap 2) on that day, even one
started before the cutoff (K14): a file RSP already pulled never gains a row. Rewritten
whole after every tap 2 and every few minutes by `workers/ekspor_grading_worker.py`, which
picks up bunches that reached the console after their truck was released. Built under a
temporary name outside the FTP folder and renamed into it, so a download in progress gets
the old file or the new one, never half of one.

shortcut: table `grading` and its columns are ours; the client sends its predefined Gradis
format later (sawit PERTANYAAN-TERBUKA K5). Swap `_KOLOM` and `_baris` once it arrives.
"""
from __future__ import annotations

import os
import sqlite3
import threading
from contextlib import closing
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from ..repositories.console_repository import ConsoleStore

NAMA_TABEL = "grading"
#: Days whose last-written rows are kept in memory: today, yesterday, and a spare.
_HARI_DIINGAT = 3
_KOLOM = (
    ("grading_no", "TEXT PRIMARY KEY"),
    ("spb_no", "TEXT NOT NULL"),
    ("work_date", "TEXT NOT NULL"),
    ("started_at", "TEXT"),
    ("finished_at", "TEXT"),
    ("card_written_at", "TEXT"),
    ("lines", "TEXT"),
    ("total", "INTEGER"),
    ("ripe", "INTEGER"),
    ("unripe", "INTEGER"),
    ("jk", "INTEGER"),
    ("tp", "INTEGER"),
    ("device", "TEXT"),
)


def nama_berkas(awalan: str, work_date: str) -> str:
    return f"grading_{awalan}_{work_date.replace('-', '')}.sqlite"


def jam_iso(epoch: float | None, zona: ZoneInfo) -> str | None:
    return datetime.fromtimestamp(epoch, zona).isoformat(timespec="seconds") if epoch else None


class EksporGrading:
    def __init__(self, store: ConsoleStore, folder: Path, *, awalan: str, zona: ZoneInfo) -> None:
        self.store = store
        #: What the FTP server serves, and nothing else.
        self.folder = folder
        self._sementara = folder.parent / f"{folder.name}_tmp"
        self.awalan = awalan
        self.zona = zona
        self._kunci = threading.Lock()
        #: The rows last written per day (two days at most are rewritten, today and yesterday).
        self._terakhir: dict[str, list[tuple[Any, ...]]] = {}
        #: Days whose last write failed; cleared by the next good write of that day.
        self.gagal: set[str] = set()

    def berkas(self, work_date: str) -> Path:
        return self.folder / nama_berkas(self.awalan, work_date)

    def _baris(self, r: dict[str, Any]) -> tuple[Any, ...]:
        return (
            r["grading_no"], r["spb_no"], r["work_date"],
            jam_iso(r["started_at"], self.zona), jam_iso(r["finished_at"], self.zona),
            jam_iso(r["card_written_at"], self.zona), r["lines"],
            r["total"], r["ripe"], r["unripe"], r["jk"], r["tp"], self.awalan,
        )

    def tulis(self, work_date: str) -> Path | None:
        """`_tulis`, remembering a day whose file could not be written (disk full, permission):
        the tab says so in the warning colour instead of showing a stale file as current (L7)."""
        try:
            hasil = self._tulis(work_date)
        except Exception:
            self.gagal.add(work_date)
            raise
        self.gagal.discard(work_date)
        return hasil

    def ganti_awalan(self, awalan: str, hari: tuple[str, ...]) -> None:
        """A new device code from the Developer hub: the files of `hari` (today and yesterday,
        the two the worker rewrites) lose their old name, then are written under the new one.
        Left under both names, RSP would pull every grading of those days twice."""
        with self._kunci:
            for satu in hari:
                self.berkas(satu).unlink(missing_ok=True)
                self._terakhir.pop(satu, None)
            self.awalan = awalan
        for satu in hari:
            self.tulis(satu)

    def buang_yatim(self) -> list[str]:
        """Remove the file of every day with no finished grading left: a Danger Zone wipe of
        any age (or a reset) must not leave wiped gradings for RSP to pull. One query, and the
        folder holds one small file per day."""
        with self._kunci:
            ada = self.store.nfc_hari_selesai()
            dibuang = []
            for berkas in sorted(self.folder.glob(f"grading_{self.awalan}_*.sqlite")):
                hari = berkas.stem.rsplit("_", 1)[-1]
                if f"{hari[:4]}-{hari[4:6]}-{hari[6:]}" not in ada:
                    berkas.unlink(missing_ok=True)
                    dibuang.append(berkas.name)
            return dibuang

    def _tulis(self, work_date: str) -> Path | None:
        """Write the day's file; None for a day with nothing finished, whose file is removed
        (a Danger Zone wipe must not leave the wiped gradings for RSP to pull).

        One writer at a time: tap 2 and the worker run this on different threads, and two
        builds of one temporary file would publish an empty one. Rows that have not changed
        since the last write leave the file (and its modified time) alone, so an RSP that
        syncs on the time does not download it again every few minutes.
        """
        with self._kunci:
            rows = [self._baris(r) for r in self.store.nfc_hari(work_date) if r["grading_no"]]
            akhir = self.berkas(work_date)
            if not rows:
                akhir.unlink(missing_ok=True)
                self._terakhir.pop(work_date, None)
                return None
            if self._terakhir.get(work_date) == rows and akhir.exists():
                return akhir
            self.folder.mkdir(parents=True, exist_ok=True)
            self._sementara.mkdir(parents=True, exist_ok=True)
            sementara = self._sementara / akhir.name
            sementara.unlink(missing_ok=True)
            kolom = ", ".join(f"{nama} {jenis}" for nama, jenis in _KOLOM)
            tanya = ", ".join("?" for _ in _KOLOM)
            with closing(sqlite3.connect(sementara)) as db, db:
                db.execute(f"CREATE TABLE {NAMA_TABEL} ({kolom})")
                db.executemany(f"INSERT INTO {NAMA_TABEL} VALUES ({tanya})", rows)
            os.replace(sementara, akhir)
            self._terakhir[work_date] = rows
            for lama in sorted(self._terakhir)[:-_HARI_DIINGAT]:
                del self._terakhir[lama]
            return akhir
