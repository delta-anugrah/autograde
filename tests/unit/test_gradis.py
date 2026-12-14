"""The Gradis transaction rows (`tbtrm` + `tbtrc`), a pure mapping (sawit TODO N5a).

Synthetic data only: the client's real grading.db holds passwords and phone numbers and never
enters this public repository.
"""
from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from palmgrade.domain import gradis as g
from palmgrade.services import ekspor_grading as e


def _trip(**ubah):
    r = {
        "grading_no": "742601006804", "spb_no": "042603002906",
        "total": 7, "ripe": 3, "unripe": 2, "jk": 1, "tp": 4,
    }
    r.update(ubah)
    return r


def test_date_and_time_carry_no_zero_padding():
    saat = datetime(2026, 7, 3, 9, 8, 4)
    assert g.tanggal_gradis(saat) == "7-3-2026"
    assert g.jam_gradis(saat) == "9:8:4"
    saat = datetime(2026, 11, 17, 14, 5, 45)
    assert (g.tanggal_gradis(saat), g.jam_gradis(saat)) == ("11-17-2026", "14:5:45")


def test_serial_is_the_trailing_digits_of_the_grading_number():
    assert g.serial("742601006804") == 6804
    assert g.serial("AG01-261214-007") == 7
    assert g.serial("AG01") == 1
    assert g.serial("ABC") is None


def test_a_trip_maps_to_one_header_and_one_count_row():
    trm, trc = g.baris_gradis(_trip(), datetime(2026, 11, 17, 14, 5, 45), urutan=1)
    kolom_trm = dict(zip(g.KOLOM_TBTRM, trm, strict=True))
    assert kolom_trm == {
        "id": 6804, "nogradis": "742601006804", "tanggal": "11-17-2026", "time": "14:5:45",
        # The handheld writes the grading number here, not the mill code (inferred, K26).
        "mill": "742601006804",
        "supplier": "", "vno": "", "wbno": "", "yop": "",
        "vbwticket": "XXXXXXXXXXXXX", "spbno": "042603002906", "photo": "",
        "kodesupplier": "", "totaljjg": 6,
    }
    kolom_trc = dict(zip(g.KOLOM_TBTRC, trc, strict=True))
    # Our JK (janjang kosong) is the client's TBK, column JjgKsng; their JK (JjgKcl) stays 0.
    assert (kolom_trc["Mentah"], kolom_trc["Matang"], kolom_trc["JjgKsng"], kolom_trc["Tpanjang"]) == (2, 3, 1, 4)
    assert kolom_trc["JjgKcl"] == 0
    assert (kolom_trc["id"], kolom_trc["nogradis"]) == ("1", "742601006804")
    assert (kolom_trc["kategori"], kolom_trc["nilai"], kolom_trc["keterangan"]) == (None, None, "")
    tidak_terlihat = set(g.KOLOM_HITUNG) - {"Mentah", "Matang", "JjgKsng", "Tpanjang"}
    assert len(tidak_terlihat) == 15 and all(kolom_trc[k] == 0 for k in tidak_terlihat)


def test_total_bunches_follow_the_client_rule_not_our_total():
    _, trc = g.baris_gradis(_trip(total=99), datetime(2026, 1, 1), urutan=1)
    trm, _ = g.baris_gradis(_trip(total=99), datetime(2026, 1, 1), urutan=1)
    k = dict(zip(g.KOLOM_TBTRC, trc, strict=True))
    total = k["Mentah"] + k["KrngMtng"] + k["TrluMtng"] + k["JjgKsng"] + k["Matang"]
    assert trm[g.KOLOM_TBTRM.index("totaljjg")] == total == 6


def test_an_empty_spb_is_thirteen_x():
    trm, _ = g.baris_gradis(_trip(spb_no=""), datetime(2026, 1, 1), urutan=1)
    k = dict(zip(g.KOLOM_TBTRM, trm, strict=True))
    assert k["spbno"] == k["vbwticket"] == "X" * 13


def test_the_tables_keep_the_client_column_order(tmp_path):
    with closing(sqlite3.connect(tmp_path / "g.db")) as db:
        db.execute(e.DDL_TBTRM)
        db.execute(e.DDL_TBTRC)
        assert tuple(r[1] for r in db.execute("PRAGMA table_info(tbtrm)")) == g.KOLOM_TBTRM
        assert tuple(r[1] for r in db.execute("PRAGMA table_info(tbtrc)")) == g.KOLOM_TBTRC


def test_rows_fit_the_client_schema_and_keep_its_value_types(tmp_path):
    berkas = tmp_path / "g.db"
    trm, trc = g.baris_gradis(_trip(), datetime(2026, 11, 17, 14, 5, 45), urutan=1)
    with closing(sqlite3.connect(berkas)) as db, db:
        db.execute(e.DDL_TBTRM)
        db.execute(e.DDL_TBTRC)
        db.execute(e._ISI_TBTRM, trm)
        db.execute(e._ISI_TBTRC, trc)
    with closing(sqlite3.connect(berkas)) as db:
        assert db.execute(
            "SELECT typeof(id), typeof(totaljjg), quote(wbno), quote(vbwticket) FROM tbtrm"
        ).fetchone() == ("integer", "integer", "''", "'XXXXXXXXXXXXX'")
        assert db.execute(
            "SELECT typeof(id), quote(kategori), typeof(Mentah), quote(Rest2) FROM tbtrc"
        ).fetchone() == ("text", "NULL", "integer", "0")
        assert db.execute(
            "SELECT m.totaljjg FROM tbtrm m JOIN tbtrc c USING (nogradis)"
        ).fetchone() == (6,)


def test_the_tables_are_the_client_ddl_byte_for_byte(tmp_path):
    # The fixture is `.schema tbtrm` + `.schema tbtrc` of the client's file: DDL only, no rows.
    harapan = (Path(__file__).parents[1] / "fixtures" / "gradis_skema.sql").read_bytes().decode()
    with closing(sqlite3.connect(tmp_path / "g.db")) as db:
        db.execute(e.DDL_TBTRM)
        db.execute(e.DDL_TBTRC)
        sql = [r[0] for r in db.execute("SELECT sql FROM sqlite_master ORDER BY name DESC")]
    assert "".join(f"{s};\n" for s in sql) == harapan
