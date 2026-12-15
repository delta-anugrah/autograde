"""Daily backup of console.db + erp_outbox.db on the same PC (sawit TODO N23)."""
from __future__ import annotations

import asyncio
import sqlite3
from contextlib import closing
from pathlib import Path

from palmgrade.repositories.backup_harian import buang_lama, salin_set
from palmgrade.workers.backup_harian_worker import BackupHarianWorker


def _db(path: Path, isi: str) -> None:
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("CREATE TABLE t (v TEXT)")
        db.execute("INSERT INTO t VALUES (?)", (isi,))


def _baca(path: Path) -> str:
    with closing(sqlite3.connect(path)) as db:
        return db.execute("SELECT v FROM t").fetchone()[0]


def test_set_berisi_kedua_berkas_dan_bisa_dibaca(tmp_path: Path) -> None:
    _db(tmp_path / "console.db", "grading")
    _db(tmp_path / "erp_outbox.db", "antrean")
    tujuan = tmp_path / "backup-harian" / "20261215"
    salin_set([tmp_path / "console.db", tmp_path / "erp_outbox.db"], tujuan)
    assert _baca(tujuan / "console.db") == "grading"
    assert _baca(tujuan / "erp_outbox.db") == "antrean"
    assert not (tujuan.parent / "20261215.tmp").exists()


def test_berkas_yang_belum_ada_dilewati(tmp_path: Path) -> None:
    _db(tmp_path / "console.db", "grading")
    tujuan = tmp_path / "b" / "20261215"
    salin_set([tmp_path / "console.db", tmp_path / "erp_outbox.db"], tujuan)
    assert sorted(p.name for p in tujuan.iterdir()) == ["console.db"]


def test_gagal_di_tengah_tidak_meninggalkan_set(tmp_path: Path) -> None:
    _db(tmp_path / "console.db", "grading")
    (tmp_path / "erp_outbox.db").write_bytes(b"bukan sqlite sama sekali" * 100)
    tujuan = tmp_path / "b" / "20261215"
    try:
        salin_set([tmp_path / "console.db", tmp_path / "erp_outbox.db"], tujuan)
    except sqlite3.DatabaseError:
        pass
    else:
        raise AssertionError("a broken source must raise")
    assert not tujuan.exists()
    assert not (tujuan.parent / "20261215.tmp").exists()


def test_buang_lama_menyisakan_yang_terbaru(tmp_path: Path) -> None:
    for nama in ("20261210", "20261211", "20261212", "20261213.tmp"):
        (tmp_path / nama).mkdir()
    (tmp_path / "catatan.txt").write_text("bukan set")
    assert buang_lama(tmp_path, 2) == ["20261210"]
    assert sorted(p.name for p in tmp_path.iterdir()) == ["20261211", "20261212", "catatan.txt"]


def test_worker_sekali_sehari(tmp_path: Path) -> None:
    _db(tmp_path / "console.db", "grading")
    folder = tmp_path / "backup-harian"
    hari = ["2026-12-15"]
    worker = BackupHarianWorker([tmp_path / "console.db"], folder, lambda: hari[0], simpan=2)
    asyncio.run(worker.run_once())
    pertama = (folder / "20261215" / "console.db").stat().st_mtime_ns
    asyncio.run(worker.run_once())
    assert (folder / "20261215" / "console.db").stat().st_mtime_ns == pertama
    for h in ("2026-12-16", "2026-12-17"):
        hari[0] = h
        asyncio.run(worker.run_once())
    assert sorted(p.name for p in folder.iterdir()) == ["20261216", "20261217"]
