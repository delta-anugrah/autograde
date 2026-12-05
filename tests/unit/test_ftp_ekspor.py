"""The read-only FTP server RSP pulls the daily grading file from, over a real socket."""
from __future__ import annotations

import ftplib
import io

import pytest

from palmgrade.core.config_kartu import FTP_PASIF_BAWAAN, SetelanKartu, _rentang_pasif
from palmgrade.workers.ftp_ekspor import FtpEkspor, rakit_ftp_ekspor


def _setelan(**ubah) -> SetelanKartu:
    nilai = {
        "pembaca_mentah": "dummy", "awalan_grading": "AG01", "ftp_aktif": True, "ftp_port": 0,
        "ftp_user": "rsp", "ftp_password": "rahasia-uji", "ftp_pasif": (40100, 40140),
    }
    return SetelanKartu(**{**nilai, **ubah})


@pytest.fixture
def server(tmp_path):
    (tmp_path / "grading_AG01_20261202.sqlite").write_bytes(b"isi berkas")
    ftp = FtpEkspor(tmp_path, _setelan(), host="127.0.0.1")
    ftp.mulai()
    yield ftp
    ftp.berhenti()


def _masuk(port: int, sandi: str = "rahasia-uji") -> ftplib.FTP:
    klien = ftplib.FTP()
    klien.connect("127.0.0.1", port, timeout=5)
    klien.login("rsp", sandi)
    return klien


def test_rsp_bisa_daftar_dan_unduh(server):
    klien = _masuk(server.port)
    assert klien.nlst() == ["grading_AG01_20261202.sqlite"]
    isi = io.BytesIO()
    klien.retrbinary("RETR grading_AG01_20261202.sqlite", isi.write)
    assert isi.getvalue() == b"isi berkas"
    klien.quit()


def test_tidak_bisa_menulis_atau_menghapus(server):
    klien = _masuk(server.port)
    with pytest.raises(ftplib.error_perm):
        klien.storbinary("STOR jahat.sqlite", io.BytesIO(b"x"))
    with pytest.raises(ftplib.error_perm):
        klien.delete("grading_AG01_20261202.sqlite")
    klien.quit()


def test_sandi_salah_dan_anonim_ditolak(server):
    with pytest.raises(ftplib.error_perm):
        _masuk(server.port, sandi="salah")
    klien = ftplib.FTP()
    klien.connect("127.0.0.1", server.port, timeout=5)
    with pytest.raises(ftplib.error_perm):
        klien.login()  # anonymous


def test_hidup_selama_jalan_dan_mati_sesudah_berhenti(server):
    assert server.hidup
    server.berhenti()
    assert not server.hidup


def test_port_dipakai_program_lain_tidak_menjatuhkan_konsol(server, tmp_path):
    """A taken port is answered False (and logged), never raised into the console's start."""
    kedua = FtpEkspor(tmp_path, _setelan(ftp_port=server.port), host="127.0.0.1")
    assert kedua.mulai() is False
    assert not kedua.hidup


def test_alamat_dengar_dari_ftp_bind(tmp_path, monkeypatch):
    monkeypatch.setenv("FTP_BIND", "192.168.10.5")
    assert SetelanKartu.dari_env().ftp_alamat_dengar == "192.168.10.5"
    monkeypatch.delenv("FTP_BIND")
    assert SetelanKartu.dari_env().ftp_alamat_dengar == "0.0.0.0"  # noqa: S104


def test_alamat_dengar_yang_bukan_milik_pc_tidak_menjatuhkan_konsol(tmp_path):
    """A wrong `FTP_BIND` (TEST-NET address, never on this PC) answers False, like a taken port."""
    ftp = FtpEkspor(tmp_path, _setelan(ftp_alamat_dengar="203.0.113.7"))
    assert ftp.mulai() is False
    assert not ftp.hidup


def test_mati_atau_tanpa_sandi_tidak_dirakit(tmp_path):
    assert rakit_ftp_ekspor(_setelan(ftp_aktif=False), tmp_path) is None
    assert rakit_ftp_ekspor(_setelan(ftp_password=""), tmp_path) is None
    assert rakit_ftp_ekspor(_setelan(), tmp_path) is not None


def test_sandi_tidak_tampil_di_repr():
    assert "rahasia-uji" not in repr(_setelan())


@pytest.mark.parametrize(
    ("teks", "rentang"),
    [("30000-30009", (30000, 30009)), (" 40000 - 40010 ", (40000, 40010)), ("", FTP_PASIF_BAWAAN),
     ("10-20", FTP_PASIF_BAWAAN), ("30009-30000", FTP_PASIF_BAWAAN), ("abc", FTP_PASIF_BAWAAN)],
)
def test_rentang_pasif(teks, rentang):
    assert _rentang_pasif(teks) == rentang
