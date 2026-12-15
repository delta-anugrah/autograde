"""Daily backup of `console.db` + `erp_outbox.db` on the same PC (sawit TODO N23, 2026-12-15).

The same method as the launcher's backup at a version change (sawit
`docs/runbooks/files/autograde.sh`, `PY_DB`): the SQLite backup API gives a consistent copy
while the console keeps writing (`cp` does not), each copy passes `quick_check`, and a set is
built under `<name>.tmp` and renamed, so a half-made set never looks like a valid backup. The
two files are one set: a grading database without its AutoERP queue would send a visit twice
or lose it on a restore. Its own folder, never the launcher's `state/backup/`, so neither
prune removes the other's sets.
"""
from __future__ import annotations

import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

_AKHIRAN_SEMENTARA = ".tmp"


def _salin(asal: Path, tujuan: Path) -> None:
    with closing(sqlite3.connect(asal)) as a, closing(sqlite3.connect(tujuan)) as b:
        a.backup(b)
        hasil = b.execute("PRAGMA quick_check").fetchone()[0]
    if hasil != "ok":
        raise sqlite3.DatabaseError(f"quick_check {tujuan}: {hasil}")


def salin_set(berkas: list[Path], tujuan: Path) -> None:
    """Copy every file of `berkas` that exists into the folder `tujuan`, all or nothing."""
    sementara = tujuan.with_name(tujuan.name + _AKHIRAN_SEMENTARA)
    shutil.rmtree(sementara, ignore_errors=True)
    sementara.mkdir(parents=True)
    try:
        for asal in berkas:
            if asal.exists():
                _salin(asal, sementara / asal.name)
    except Exception:
        shutil.rmtree(sementara, ignore_errors=True)
        raise
    sementara.rename(tujuan)


def buang_lama(folder: Path, simpan: int) -> list[str]:
    """Keep the newest `simpan` sets, drop the rest and any half-made set; answer what went.
    Set names start with the date (YYYYMMDD), so name order is date order."""
    if not folder.is_dir():
        return []
    for sisa in folder.glob(f"*{_AKHIRAN_SEMENTARA}"):
        shutil.rmtree(sisa, ignore_errors=True)
    sets = sorted(p.name for p in folder.iterdir() if p.is_dir() and p.name[:1].isdigit())
    dibuang = sets[: max(len(sets) - simpan, 0)]
    for nama in dibuang:
        shutil.rmtree(folder / nama)
    return dibuang
