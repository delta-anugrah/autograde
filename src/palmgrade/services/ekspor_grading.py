"""The daily grading file the client's RSP service pulls over FTP (client trial 2026-12-02).

One SQLite file per working day, holding every grading finished (tap 2) on that day, even one
started before the cutoff (K14): a file RSP already pulled never gains a row. Rewritten
whole after every tap 2 and every few minutes by `workers/ekspor_grading_worker.py`, which
picks up bunches that reached the console after their truck was released. Built under a
temporary name outside the FTP folder and renamed into it, so a download in progress gets
the old file or the new one, never half of one.

Tables `tbtrm` + `tbtrc` in the client's Gradis shape (sawit TODO N5a), created with the
client's DDL word for word; the row mapping is `domain/gradis.py`. With the hub's photo switch
on (sawit N21), each trip also gets `gradingphoto/<number>.jpg` in the same folder, named in
`tbtrm.photo`; a photo whose grading was wiped is removed with the day files.
shortcut: file name and cycle stay ours (one file per working day and device code); the single
`grading.db` RSP pulls, and whether it removes rows, waits for K23 (sawit TODO N5b).
"""
from __future__ import annotations

import logging
import os
import re
import sqlite3
import threading
from collections.abc import Callable
from contextlib import closing
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from PIL import Image

from ..domain.gradis import KOLOM_HITUNG, KOLOM_TBTRC, KOLOM_TBTRM, baris_gradis
from ..domain.training_sample import capture_path
from ..repositories.console_repository import ConsoleStore

logger = logging.getLogger(__name__)

#: The handheld's photo folder inside the FTP folder; `tbtrm.photo` = `gradingphoto/<number>.jpg`.
FOLDER_FOTO = "gradingphoto"
_MUTU_JPEG = 85
#: A grading number used as a file name: anything else (a format with `/`) gets no photo.
_NOMOR_BERKAS = re.compile(r"[A-Za-z0-9_.\-]{1,64}")

#: Days whose last-written rows are kept in memory: today, yesterday, and a spare.
_HARI_DIINGAT = 3
#: The client's DDL, byte for byte (`tbtrm` was written on Windows: CRLF; `tbtrc` LF).
DDL_TBTRM = (
    'CREATE TABLE "tbtrm" (\r\n'
    + ",\r\n".join(f'\t"{k}"\t{t}' for k, t in (
        ("id", "INTEGER"), ("nogradis", "TEXT"), ("tanggal", "TEXT"), ("time", "TEXT"), ("mill", "TEXT"),
        ("supplier", "TEXT"), ("vno", "TEXT"), ("wbno", "TEXT"), ("yop", "TEXT"), ("vbwticket", "TEXT"),
        ("spbno", "TEXT"), ("photo", "TEXT"),
    ))
    + "\r\n, kodesupplier TEXT, totaljjg INTEGER)"
)
DDL_TBTRC = (
    "CREATE TABLE `tbtrc` (\n\t`id`\t,\n\t`nogradis`\t,\n\t`kategori`\t,\n\t`nilai`\t,\n\t`keterangan`\t\n, "
    + ", ".join(f"{k} NUMERIC" for k in KOLOM_HITUNG)
    + ")"
)
_ISI_TBTRM = f"INSERT INTO tbtrm VALUES ({', '.join('?' * len(KOLOM_TBTRM))})"
_ISI_TBTRC = f"INSERT INTO tbtrc VALUES ({', '.join('?' * len(KOLOM_TBTRC))})"


def nama_berkas(awalan: str, work_date: str) -> str:
    return f"grading_{awalan}_{work_date.replace('-', '')}.sqlite"


def jam_iso(epoch: float | None, zona: ZoneInfo) -> str | None:
    return datetime.fromtimestamp(epoch, zona).isoformat(timespec="seconds") if epoch else None


class EksporGrading:
    def __init__(
        self,
        store: ConsoleStore,
        folder: Path,
        *,
        awalan: str,
        zona: ZoneInfo,
        artifacts_dir: Path | None = None,
        foto_aktif: Callable[[], bool] = lambda: False,
    ) -> None:
        self.store = store
        #: The lines' photos (the console's read-only mount); None = no photo at all.
        self.artifacts_dir = artifacts_dir
        #: The hub's photo switch (sawit N21), read at every write: off = empty `photo` column.
        self._foto_aktif = foto_aktif
        #: Numbers whose photo could not be made, logged once each.
        self._foto_gagal: set[str] = set()
        #: What the FTP server serves, and nothing else.
        self.folder = folder
        self._sementara = folder.parent / f"{folder.name}_tmp"
        self.awalan = awalan
        self.zona = zona
        self._kunci = threading.Lock()
        #: The rows last written per day and device code (today and yesterday are rewritten).
        self._terakhir: dict[str, dict[str, list[tuple[Any, ...]]]] = {}
        #: Days whose last write failed; cleared by the next good write of that day.
        self.gagal: set[str] = set()
        # Built once at console start with the code in force: trips closed before schema 7 take
        # it now, so a later code change never renames their file.
        store.nfc_isi_alat(awalan)

    def berkas(self, work_date: str, awalan: str | None = None) -> Path:
        """The day's file of `awalan` (default: the device code in force now)."""
        return self.folder / nama_berkas(awalan or self.awalan, work_date)

    def _alat(self, r: dict[str, Any]) -> str:
        # NULL only for a trip an older image closed after this start (filled at the next start).
        return r.get("device") or self.awalan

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

    def ganti_awalan(self, awalan: str) -> None:
        """A new device code from the Developer hub, for trips closed from now on. Each trip
        keeps the code of its tap 2 (`nfc_gradings.device`) and each file holds one code, so a
        file RSP already pulled is never renamed or rewritten under the new code."""
        with self._kunci:
            self.awalan = awalan

    def buang_yatim(self) -> list[str]:
        """Remove the file of every day with no finished grading left: a Danger Zone wipe of
        any age (or a reset) must not leave wiped gradings for RSP to pull. Files of every
        device code, not only the one in force. One query, one small file per day and code."""
        with self._kunci:
            ada = self.store.nfc_hari_selesai()
            dibuang = []
            for berkas in sorted(self.folder.glob("grading_*_*.sqlite")):
                hari = berkas.stem.rsplit("_", 1)[-1]
                if f"{hari[:4]}-{hari[4:6]}-{hari[6:]}" not in ada:
                    berkas.unlink(missing_ok=True)
                    dibuang.append(berkas.name)
            fotos = sorted((self.folder / FOLDER_FOTO).glob("*.jpg"))
            if fotos:
                nomor = self.store.nfc_nomor_selesai()
                for foto in fotos:
                    if foto.stem not in nomor:
                        foto.unlink(missing_ok=True)
                        dibuang.append(f"{FOLDER_FOTO}/{foto.name}")
            return dibuang

    def _foto(self, work_date: str) -> dict[str, str]:
        """Grading number -> `photo` column for the day's trips, making each JPEG the first
        time: the first bunch's annotated photo, converted (the lines write WebP, the handheld
        sends `.jpg`). Written before the row that names it, so RSP never finds a dangling path.
        A trip with no photo on disk (retention, demo) keeps an empty column."""
        if self.artifacts_dir is None or not self._foto_aktif():
            return {}
        hasil = {}
        for nomor, (line, image_path) in self.store.nfc_foto_hari(work_date).items():
            akhir = self.folder / FOLDER_FOTO / f"{nomor}.jpg"
            if not akhir.exists():
                asal = capture_path(self.artifacts_dir, line, image_path)
                if not _NOMOR_BERKAS.fullmatch(nomor) or asal is None or not asal.is_file():
                    continue
                try:
                    self._jadi_jpg(asal, akhir)
                except OSError:
                    if nomor not in self._foto_gagal:
                        self._foto_gagal.add(nomor)
                        logger.warning("Grading photo for RSP not made for %s from %s", nomor, asal, exc_info=True)
                    continue
            hasil[nomor] = f"{FOLDER_FOTO}/{nomor}.jpg"
        return hasil

    def _jadi_jpg(self, asal: Path, akhir: Path) -> None:
        self._sementara.mkdir(parents=True, exist_ok=True)
        sementara = self._sementara / akhir.name
        with Image.open(asal) as gambar:
            gambar.convert("RGB").save(sementara, "JPEG", quality=_MUTU_JPEG)
        akhir.parent.mkdir(parents=True, exist_ok=True)
        os.replace(sementara, akhir)

    def _tulis(self, work_date: str) -> Path | None:
        """Write the day's file per device code (the code of each trip's tap 2); answer the
        file of the code in force, None when it has none. A code with nothing finished that day
        loses its file (a Danger Zone wipe must not leave the wiped gradings for RSP to pull).

        One writer at a time: tap 2 and the worker run this on different threads, and two
        builds of one temporary file would publish an empty one. Rows that have not changed
        since the last write leave the file (and its modified time) alone, so an RSP that
        syncs on the time does not download it again every few minutes.
        """
        with self._kunci:
            per_alat: dict[str, list[tuple[Any, ...]]] = {}
            foto = self._foto(work_date)
            # Oldest first, so a row keeps its `tbtrc.id` when later gradings join the file.
            selesai = sorted(
                (r for r in self.store.nfc_hari(work_date) if r["grading_no"]),
                key=lambda r: (r["finished_at"], r["grading_no"]),
            )
            for r in selesai:
                rows = per_alat.setdefault(self._alat(r), [])
                saat = datetime.fromtimestamp(r["finished_at"], self.zona)
                rows.append(baris_gradis(r, saat, urutan=len(rows) + 1, foto=foto.get(r["grading_no"], "")))
            # A code that has no trip on this day any more (a wipe) loses its file.
            for berkas in self.folder.glob(f"grading_*_{work_date.replace('-', '')}.sqlite"):
                if berkas.name not in {nama_berkas(a, work_date) for a in per_alat}:
                    berkas.unlink(missing_ok=True)
            terakhir = self._terakhir.setdefault(work_date, {})
            for alat in [a for a in terakhir if a not in per_alat]:
                del terakhir[alat]
            for alat, rows in per_alat.items():
                self._tulis_satu(self.berkas(work_date, alat), rows, terakhir, alat)
            if not per_alat:
                self._terakhir.pop(work_date, None)
            for lama in sorted(self._terakhir)[:-_HARI_DIINGAT]:
                del self._terakhir[lama]
            return self.berkas(work_date) if self.awalan in per_alat else None

    def _tulis_satu(
        self, akhir: Path, rows: list[tuple[Any, ...]], terakhir: dict[str, list[tuple[Any, ...]]], alat: str
    ) -> None:
        if terakhir.get(alat) == rows and akhir.exists():
            return
        self.folder.mkdir(parents=True, exist_ok=True)
        self._sementara.mkdir(parents=True, exist_ok=True)
        sementara = self._sementara / akhir.name
        sementara.unlink(missing_ok=True)
        with closing(sqlite3.connect(sementara)) as db, db:
            db.execute(DDL_TBTRM)
            db.execute(DDL_TBTRC)
            db.executemany(_ISI_TBTRM, [m for m, _ in rows])
            db.executemany(_ISI_TBTRC, [c for _, c in rows])
        os.replace(sementara, akhir)
        terakhir[alat] = rows
