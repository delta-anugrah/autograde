"""Aturan Danger Zone (layar Setelan, support saja) — murni, tanpa I/O.

Yang diputuskan di sini: kapan menghapus data pabrik DITOLAK (hambatan), apa
yang cukup diperingatkan, dan tabel mana yang dihapus per mode. Layar memakai
hasil yang sama untuk menjelaskan, server untuk menolak — dua tempat, satu
aturan, jadi keduanya tidak bisa berbeda diam-diam.

Aturannya: CLAUDE.md aturan 25 (Danger Zone).
"""
from __future__ import annotations

from dataclasses import dataclass

from .operator_error import HAPUS_BERJALAN, OperatorError

#: Kata yang harus diketik untuk aksi hapus. Diketik, bukan diklik: layar sentuh
#: bisa mendaftarkan sentuhan tak sengaja sebagai klik, tapi tidak ada yang
#: mengetik satu kata tertentu tanpa maksud. Sama dengan `autograde reset-data-fresh`.
KONFIRMASI_HAPUS = "HAPUS"

MODE_TRANSAKSI = "transaksi"
MODE_SEMUA = "semua"
MODE_HAPUS = (MODE_TRANSAKSI, MODE_SEMUA)

#: Semua kode yang bisa dikeluarkan fungsi di modul ini. Layar menerjemahkan
#: tiap kode lewat `hambatan_<kode>` / `peringatan_<kode>` di KAMUS kedua bahasa,
#: dan `test_console_html_bahaya` memeriksanya — kode baru tanpa terjemahan
#: akan tampil mentah ke support.
KODE_HAMBATAN = (
    "tanpa_line", "line_mati", "truk_terpasang", "outbox_lama", "antrean_line", "antrean_erp",
    "tiket_terbuka", "tanpa_sumber_akun",
)
KODE_PERINGATAN = (
    "foto_belum_r2", "kiriman_gagal", "erp_mati", "semua_keluar",
    "line_mati", "truk_terpasang", "line_merekam", "antrean_line_gagal",
    "tiket_lama_terbuka",
)

# Golongan tabel console.db.
_TRANSAKSI = "transaksi"  # dihapus di kedua mode
_SEMUA = "semua"  # dihapus di mode semua saja
_SEBAGIAN = "sebagian"  # tidak pernah dikosongkan utuh; dipilah per kunci
_DISIMPAN = "disimpan"  # tidak pernah dikosongkan sama sekali

#: Tiap tabel `console.db` dan golongannya. `test_semua_tabel_konsol_digolongkan`
#: membandingkannya dengan `sqlite_master`: tabel baru membuat test merah sampai
#: ada yang memutuskan golongannya dengan sadar.
GOLONGAN_TABEL_KONSOL: dict[str, str] = {
    "inspections": _TRANSAKSI,
    "assignments": _TRANSAKSI,
    "auto_releases": _TRANSAKSI,
    "weighings": _TRANSAKSI,
    # Tautan kunjungan ke penugasan line (2026-10-01): milik tiket yang ikut terhapus.
    "visit_assignments": _TRANSAKSI,
    # Scan 1 (2026-09-30): jam datang truk, milik kunjungan yang ikut terhapus.
    "arrivals": _TRANSAKSI,
    # Catatan impor CSV: janjangnya ikut terhapus bersama `inspections`.
    "grading_imports": _TRANSAKSI,
    # Grading by NFC card (2026-12-02): an SPB's grading and its line links, like a visit.
    "nfc_gradings": _TRANSAKSI,
    "nfc_assignments": _TRANSAKSI,
    # The last grading number per day: kept in both modes, because cards in the field still
    # carry the numbers drawn before the wipe and must never meet a second truck's.
    "nfc_urut": _DISIMPAN,
    "nfc_nomor_terbit": _DISIMPAN,
    "trucks": _SEMUA,
    "suppliers": _SEMUA,
    "operators": _SEMUA,
    "sesi": _SEMUA,
    # Setelan grading & rekam hidup di sini, bersama kursor tarik AutoERP.
    "sync_state": _SEBAGIAN,
}

#: Kunci `sync_state` yang tidak pernah dihapus: setelan grading, garis capture,
#: dan rekam. Kembali ke nilai `.env` diam-diam = angka yang dibayar berubah
#: tanpa ada yang sadar.
_AWALAN_SETELAN = "setelan_"
#: Kursor tarik AutoERP. Ikut dihapus hanya kalau datanya (truk, supplier,
#: akun) juga dihapus — itu yang membuat tarikan berikutnya mengambil semuanya.
_AWALAN_KURSOR_ERP = "erp_cursor_"
#: Jam Last Sync (`services/status_sinkron.py`). Sama dengan kursor: jam sambungan
#: bukan data transaksi, tapi PC yang dikosongkan total mulai dari "belum pernah".
_AWALAN_SINKRON = "sinkron_"


@dataclass(frozen=True)
class KeadaanLine:
    """Apa yang konsol tahu tentang satu line saat panel dibuka / tombol ditekan.

    `outbox_pending=None` pada line yang menjawab berarti TIDAK DIKETAHUI, bukan
    nol — dan diperlakukan sebagai belum kosong.
    """

    line_code: str
    terjangkau: bool
    truk_terpasang: bool = False
    outbox_pending: int | None = None
    #: Janjang yang DITOLAK konsol sesudah percobaan maksimum (`outbox_failed`).
    outbox_gagal: int | None = None
    #: Sisa `artifacts/outbox.db` yang gagal diserap ke `state/` (batch 1.2):
    #: janjangnya belum terkirim dan tidak terhitung di `outbox_pending`.
    outbox_lama_tertinggal: bool = False
    merekam: bool = False
    rekaman_berkas: int = 0
    rekaman_bytes: int = 0


@dataclass(frozen=True)
class KeadaanKonsol:
    erp_aktif: bool
    erp_pending: int = 0
    erp_gagal: int = 0
    #: Akun SUPPORT bawaan (`CONSOLE_SUPPORT_HASH` yang terbaca) bisa dibuat ulang
    #: sesudah mode semua menghapus seluruh akun. Akun operator saja tidak cukup:
    #: tanpa akun support, Danger Zone dan seluruh lane developer terkunci.
    akun_support_bawaan: bool = True
    #: Tiket timbang terbuka (bruto ada, tara belum) di hari kerja BERJALAN —
    #: truk yang sedang di tengah kunjungan.
    tiket_terbuka: int = 0
    #: Tiket terbuka dari hari kerja yang sudah lewat — hampir pasti sisa uji coba.
    tiket_lama_terbuka: int = 0


class HapusBerjalan(OperatorError):
    """Penugasan truk ditolak selama Danger Zone sedang menghapus data.

    Truk yang dipasang di tengah penghapusan digrading ke penugasan yang barisnya
    ikut terhapus — `lepas` sesudahnya tidak menemukan apa pun dan janjangnya
    tidak pernah tertaut ke tiket.
    """

    def __init__(self) -> None:
        super().__init__(HAPUS_BERJALAN, "Danger Zone sedang menghapus data. Tunggu sebentar")


def konfirmasi_sah(teks: str | None) -> bool:
    """Persis `HAPUS`; spasi di tepi dibuang, huruf besar-kecil dibedakan."""
    return (teks or "").strip() == KONFIRMASI_HAPUS


def hambatan_hapus_data(lines: list[KeadaanLine], konsol: KeadaanKonsol) -> list[dict]:
    """Alasan menghapus data DITOLAK. Kosong = boleh.

    Satu sebab per line, yang paling mendasar dulu: line mati sudah cukup
    alasannya, menyebut antreannya juga cuma menambah baris merah.
    """
    if not lines:
        # Konsol tanpa line tidak bisa menyuruh siapa pun menghapus foto;
        # mengosongkan index-nya saja meninggalkan foto yatim di disk.
        return [{"kode": "tanpa_line"}]
    hambatan: list[dict] = []
    for line in lines:
        if not line.terjangkau:
            hambatan.append({"kode": "line_mati", "line": line.line_code})
        elif line.truk_terpasang:
            hambatan.append({"kode": "truk_terpasang", "line": line.line_code})
        elif line.outbox_lama_tertinggal:
            # Sebelum `antrean_line`: antrean ini tidak habis dengan ditunggu.
            hambatan.append({"kode": "outbox_lama", "line": line.line_code})
        elif line.outbox_pending is None or line.outbox_pending > 0:
            item = {"kode": "antrean_line", "line": line.line_code}
            if line.outbox_pending is not None:
                item["jumlah"] = line.outbox_pending
            hambatan.append(item)
    # Kunjungan yang belum sampai ke AutoERP akan hilang dari buku. Tanpa
    # ERP_URL antrean itu memang tidak akan pernah terkirim — menghambat berarti
    # tombolnya tidak bisa dipakai selamanya, jadi cukup diperingatkan.
    if konsol.erp_aktif and konsol.erp_pending > 0:
        hambatan.append({"kode": "antrean_erp", "jumlah": konsol.erp_pending})
    # Truk di tengah kunjungan hari ini: bruto-nya sudah ditimbang dan itu yang
    # dibayar. Menghapusnya membuat neto truk itu tidak pernah bisa dihitung,
    # dan scan di gerbang keluar tidak menemukan tiketnya.
    if konsol.tiket_terbuka > 0:
        hambatan.append({"kode": "tiket_terbuka", "jumlah": konsol.tiket_terbuka})
    return hambatan


def hambatan_mode_semua(konsol: KeadaanKonsol) -> list[dict]:
    """Tambahan khusus mode semua, yang menghapus SELURUH akun.

    Sesudahnya yang bisa masuk cuma akun bawaan (dibuat ulang dari hash di
    `.env`) dan akun AutoERP (turun lewat tarikan). Yang dihitung akun SUPPORT
    bawaan, bukan sembarang akun bawaan: tanpa akun support dan tanpa AutoERP,
    Danger Zone dan seluruh lane developer terkunci sampai teknisi datang
    membawa terminal.
    """
    if not konsol.akun_support_bawaan and not konsol.erp_aktif:
        return [{"kode": "tanpa_sumber_akun"}]
    return []


def peringatan_hapus_data(
    lines: list[KeadaanLine], konsol: KeadaanKonsol, mode: str
) -> list[dict]:
    """Yang boleh lanjut, tapi harus dibaca dulu."""
    # Tanpa angka, sengaja: foto baru belum masuk manifest upload sampai tick jam
    # berikutnya, jadi angka dari manifest terbaca "0" padahal belum.
    peringatan: list[dict] = [{"kode": "foto_belum_r2"}]
    for line in lines:
        if line.terjangkau and (line.outbox_gagal or 0) > 0:
            peringatan.append(
                {"kode": "antrean_line_gagal", "line": line.line_code, "jumlah": line.outbox_gagal}
            )
    if konsol.tiket_lama_terbuka > 0:
        peringatan.append({"kode": "tiket_lama_terbuka", "jumlah": konsol.tiket_lama_terbuka})
    if konsol.erp_aktif and konsol.erp_gagal > 0:
        peringatan.append({"kode": "kiriman_gagal", "jumlah": konsol.erp_gagal})
    tertahan = konsol.erp_pending + konsol.erp_gagal
    if not konsol.erp_aktif and tertahan > 0:
        peringatan.append({"kode": "erp_mati", "jumlah": tertahan})
    if mode == MODE_SEMUA:
        peringatan.append({"kode": "semua_keluar"})
    return peringatan


def peringatan_restart(lines: list[KeadaanLine]) -> list[dict]:
    """Restart tidak pernah diblokir (keputusan yang sama dengan Model Deteksi),
    tapi yang akan terganggu disebut."""
    peringatan: list[dict] = []
    for line in lines:
        if not line.terjangkau:
            peringatan.append({"kode": "line_mati", "line": line.line_code})
            continue
        if line.truk_terpasang:
            peringatan.append({"kode": "truk_terpasang", "line": line.line_code})
        if line.merekam:
            peringatan.append({"kode": "line_merekam", "line": line.line_code})
    return peringatan


def peringatan_hapus_rekaman(lines: list[KeadaanLine]) -> list[dict]:
    """Line yang sedang merekam menolak (berkasnya sedang ditulis) dan line yang
    tidak menjawab dilewati — rekaman milik keduanya tetap ada."""
    peringatan: list[dict] = []
    for line in lines:
        if not line.terjangkau:
            peringatan.append({"kode": "line_mati", "line": line.line_code})
        elif line.merekam:
            peringatan.append({"kode": "line_merekam", "line": line.line_code})
    return peringatan


def _mode_sah(mode: str) -> str:
    if mode not in MODE_HAPUS:
        raise ValueError(f"mode hapus tidak dikenal: {mode!r}")
    return mode


def tabel_dihapus(mode: str) -> tuple[str, ...]:
    """Tabel console.db yang dikosongkan UTUH pada mode ini."""
    _mode_sah(mode)
    golongan = {_TRANSAKSI} if mode == MODE_TRANSAKSI else {_TRANSAKSI, _SEMUA}
    return tuple(t for t, g in GOLONGAN_TABEL_KONSOL.items() if g in golongan)


def kunci_state_dihapus(kunci: str, mode: str) -> bool:
    """Apakah satu baris `sync_state` ikut dihapus pada mode ini."""
    _mode_sah(mode)
    if kunci.startswith(_AWALAN_SETELAN):
        return False
    if kunci.startswith((_AWALAN_KURSOR_ERP, _AWALAN_SINKRON)):
        return mode == MODE_SEMUA
    return True
