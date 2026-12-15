"""Grading by NFC card (client trial 2026-12-02): what one tap does.

Rules: `domain/kartu_nfc.py`. Each tap reads the grading number the card holds, and that
decides the trip (K13). Tap 1 puts `SPB-<number>` on the chosen lines through the
same path as automatic assignment (the line accepts first, Update now is respected); tap 2
releases them like a Lepas, draws the grading number of its own working day (K14), writes it
to the card and rewrites that day's file for RSP. Nothing here reaches AutoERP.

Taps are serialized: two reads of one card must not both start (or both finish) a grading.
"""
from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Callable
from dataclasses import replace
from typing import Any

from ..core.config_kartu import PEMBACA_DUMMY, SetelanKartu
from ..domain.bahaya import HapusBerjalan
from ..domain.format_grading import baca_format, contoh, jenis_periode
from ..domain.kartu_gradis import JENIS_TIKET, IsiKartu, baca_isi_kartu
from ..domain.kartu_nfc import (
    MULAI,
    SELESAI,
    SUDAH_SELESAI,
    TULIS_ULANG,
    putuskan_tap,
    terlalu_cepat,
    trip_terbuka,
    truk_spb,
)
from ..domain.operator_error import (
    DEMO_TRIP_BERJALAN,
    FTP_PORT_TIDAK_SAH,
    INPUT_TIDAK_SAH,
    LINE_MASIH_DIPEGANG,
    LINE_TIDAK_MENJAWAB,
    NFC_MATI,
    NFC_TRIP_TERBUKA,
    TAP_TERLALU_CEPAT,
    InvalidInput,
)
from ..domain.pembaruan import PembaruanBerjalan
from ..domain.setelan_kartu import FIELD_LAYAR, baca_alat, bersihkan_setelan_kartu
from ..integrations.kartu.kartu_dummy import KartuDummy, KartuGagalDitulis
from ..workers.ftp_ekspor import FtpEkspor, rakit_ftp_ekspor
from .console_service import ConsoleService
from .ekspor_grading import EksporGrading, jam_iso, nama_berkas
from .setelan_kartu_konsol import SetelanKartuKonsol

logger = logging.getLogger(__name__)

#: Dummy cards sent to the tab, newest first.
KARTU_DITAMPILKAN = 50

#: The FTP status the Kartu NFC tab shows (`ringkasan()["ftp"]`).
FTP_MATI = "off"
FTP_TANPA_SANDI = "no_password"
FTP_JALAN = "up"
FTP_BERHENTI = "down"


class GradingKartu:
    def __init__(
        self,
        console: ConsoleService,
        setelan: SetelanKartu | SetelanKartuKonsol,
        kartu: KartuDummy | None,
        ekspor: EksporGrading,
        *,
        jam: Callable[[], float] = time.time,
    ) -> None:
        self.console = console
        self.store = console.store
        #: `.env` plus the Developer hub; a bare `SetelanKartu` (tests) never changes.
        self._konsol = setelan if isinstance(setelan, SetelanKartuKonsol) else None
        self._tetap = setelan if isinstance(setelan, SetelanKartu) else None
        self._kartu = kartu
        self.ekspor = ekspor
        self._jam = jam
        self._kunci = asyncio.Lock()
        self._kunci_ftp = asyncio.Lock()
        #: Built by `terapkan_ftp` (lifespan and every FTP save); None while FTP is off.
        self.ftp: FtpEkspor | None = None

    @property
    def setelan(self) -> SetelanKartu:
        """Read per use: a save on the Developer hub applies to the next tap, no restart."""
        return self._konsol.efektif() if self._konsol is not None else self._tetap

    @property
    def kartu(self) -> KartuDummy | None:
        """The dummy card file only while the reader in force is `dummy`."""
        return self._kartu if self.setelan.pembaca == PEMBACA_DUMMY else None

    # ------------------------------------------------------- Developer hub

    def setelan_tampil(self) -> dict[str, Any]:
        if self._konsol is None:
            raise RuntimeError("setelan kartu tetap: tidak dirakit dengan SetelanKartuKonsol")
        return self._konsol.tampil()

    def contoh_nomor(self, format_: str, alat: str | None) -> dict[str, str]:
        """The live preview: the first number of the period (today, or this year for a yearly
        counter) and which period it is, or `InvalidInput` with the code the save would give."""
        alat = baca_alat(alat) if alat else self.setelan.awalan_grading
        bersih = baca_format(format_)
        return {"contoh": contoh(bersih, alat, self.console.today()), "periode": jenis_periode(bersih)}

    async def simpan_setelan(self, payload: dict[str, Any], *, oleh: str) -> dict[str, Any]:
        """Save from the Developer hub and apply at once: the reader and the number from the
        next tap, the export file name now, the FTP server restarted when one of its values
        changed. Under the tap lock, so no tap runs half on the old values.

        The hub sends the whole form: a field equal to the value in force is not a change and
        is not checked, so an `.env` value the screen rules refuse never blocks a save."""
        if self._konsol is None:
            raise RuntimeError("setelan kartu tetap: tidak dirakit dengan SetelanKartuKonsol")
        sekarang = self.setelan
        perubahan = bersihkan_setelan_kartu({
            k: v for k, v in payload.items()
            if k == "ftp_password" or k not in FIELD_LAYAR or str(v).strip() != str(getattr(sekarang, FIELD_LAYAR[k]))
        })
        awal, akhir = sekarang.ftp_pasif
        if awal <= perubahan.get("ftp_port", 0) <= akhir:
            # The passive range is `.env` only (FTP_PASSIVE_PORTS); one port cannot serve both.
            raise InvalidInput(FTP_PORT_TIDAK_SAH, f"port FTP di dalam rentang pasif {awal}-{akhir}")
        async with self._kunci:
            await self._periksa_nomor(replace(self.setelan, **perubahan), perubahan)
            berubah = await asyncio.to_thread(self._konsol.simpan, perubahan, oleh=oleh)
        return await self._terapkan(berubah)

    async def pakai_env(self, field: str, *, oleh: str) -> dict[str, Any]:
        """Developer hub "Pakai nilai .env": forget the screen value of one field, so `.env`
        is in force again for it. Same checks and same apply as a save."""
        if self._konsol is None:
            raise RuntimeError("setelan kartu tetap: tidak dirakit dengan SetelanKartuKonsol")
        attr = FIELD_LAYAR.get(field)
        if attr is None:
            raise InvalidInput(INPUT_TIDAK_SAH, f"field {field!r} tidak dikenal")
        async with self._kunci:
            baru = self._konsol.efektif_tanpa(attr)
            await self._periksa_nomor(baru, {attr: getattr(baru, attr)})
            berubah = await asyncio.to_thread(self._konsol.lupakan, attr, oleh=oleh)
        return await self._terapkan(berubah)

    async def _periksa_nomor(self, baru: SetelanKartu, perubahan: dict[str, Any]) -> None:
        """Refuse a device code or format change, or the reader switched off, that cannot apply
        now. Mutates `perubahan`'s format to the cleaned template when it is part of the change."""
        nomor_berubah = {"awalan_grading", "format_grading"} & {
            k for k in perubahan if getattr(self.setelan, k) != getattr(baru, k)
        }
        # Off with a truck still on a line would hold that line with no tap 2 to free it.
        dimatikan = self.setelan.aktif and not baru.aktif
        if not (nomor_berubah or dimatikan):
            return
        if "format_grading" in perubahan:
            perubahan["format_grading"] = baca_format(baru.format_grading)
        # A trip still on a line draws its number at tap 2: changing its shape halfway is refused.
        # A trip on no line any more (released, then `nomor_grading_habis`) is let through, or
        # its card would be stuck: the change is exactly what lets that tap 2 close it.
        if await asyncio.to_thread(self.store.nfc_terbuka_di_line):
            raise InvalidInput(NFC_TRIP_TERBUKA, "masih ada trip kartu yang belum tap 2")

    async def _terapkan(self, berubah: list[str]) -> dict[str, Any]:
        """Apply what a save changed and answer the hub; `applied: false` = stored, but the FTP
        server or the export did not take it (the tab says which, the log says why)."""
        diterapkan = True
        if "awalan_grading" in berubah:
            # Off the loop (rule 30): it waits for a file write in progress.
            await asyncio.to_thread(self.ekspor.ganti_awalan, self.setelan.awalan_grading)
        if {"pembaca_mentah", "ftp_aktif", "ftp_user", "ftp_password", "ftp_port"} & set(berubah):
            diterapkan = await self.terapkan_ftp()
        return {**self._konsol.tampil(), "applied": diterapkan}

    async def terapkan_ftp(self) -> bool:
        """(Re)start the FTP server with the values in force, or stop it: on while the reader is
        on, FTP is on and a password is set. Never raises: a failed start is logged and shows as
        `down` on the tab (L7); answers False then."""
        async with self._kunci_ftp:
            lama, self.ftp = self.ftp, None
            try:
                if lama is not None:
                    await asyncio.to_thread(lama.berhenti)
                setelan = self.setelan
                if not setelan.aktif:
                    return True
                baru = rakit_ftp_ekspor(setelan, self.ekspor.folder)
                if baru is not None:
                    # False = the bind failed (port taken, wrong FTP_BIND): kept so the tab says `down`.
                    ok = await asyncio.to_thread(baru.mulai)
                    self.ftp = baru
                    return ok
            except Exception:
                logger.exception("FTP untuk RSP gagal dinyalakan ulang; tab Kartu NFC menulis berhenti")
                return False
            return True

    async def matikan_ftp(self) -> None:
        async with self._kunci_ftp:
            lama, self.ftp = self.ftp, None
            if lama is not None:
                await asyncio.to_thread(lama.berhenti)

    # ------------------------------------------------------------- screen

    def ringkasan(self) -> dict[str, Any]:
        """The Kartu NFC tab: today's trips (an SPB may show twice) plus the ones still open,
        with their counts, and what each dummy card holds."""
        if not self.setelan.aktif:
            return {"aktif": False}
        hari = self.console.today()
        zona = self.console.tz
        rows = [
            {
                **r,
                "started_at": jam_iso(r["started_at"], zona),
                "finished_at": jam_iso(r["finished_at"], zona),
                "card_written_at": jam_iso(r["card_written_at"], zona),
            }
            for r in self.store.nfc_hari(hari, dengan_terbuka=True)
        ]
        return {
            "aktif": True,
            "pembaca": self.setelan.pembaca,
            "work_date": hari,
            "rows": rows,
            # Newest cards only: the dummy file keeps every SPB ever tapped, and this is polled every 3 s.
            "kartu": self.kartu.isi()[:KARTU_DITAMPILKAN] if self.kartu is not None else [],
            "berkas": nama_berkas(self.setelan.awalan_grading, hari),
            "berkas_ada": self.ekspor.berkas(hari).exists(),
            "berkas_gagal": hari in self.ekspor.gagal,
            "ftp": self._status_ftp(),
            "ftp_port": self.setelan.ftp_port,
        }

    def _status_ftp(self) -> str:
        """`off` (not wanted), `no_password`, `up`, or `down` (wanted but not serving: the
        port was taken or the thread died). Only `down` and `no_password` need support."""
        if not self.setelan.ftp_aktif:
            return FTP_MATI
        if not self.setelan.ftp_password:
            return FTP_TANPA_SANDI
        return FTP_JALAN if self.ftp is not None and self.ftp.hidup else FTP_BERHENTI

    # ---------------------------------------------------------------- tap

    async def tap(self, teks: str) -> dict[str, Any]:
        if not self.setelan.aktif:
            raise InvalidInput(NFC_MATI, "grading kartu NFC tidak dipakai di konsol ini")
        isi = baca_isi_kartu(teks)
        spb = isi.nomor
        async with self._kunci:
            # The dummy file stands in for the card; otherwise the card text carries its own number.
            nomor_di_kartu = await asyncio.to_thread(self.kartu.tempel, spb) if self.kartu is not None else isi.gno
            langkah, baris = putuskan_tap(self.store.nfc_spb(spb), nomor_di_kartu, self._jam())
            if langkah == MULAI or baris is None:  # every other step acts on a stored trip
                return await self._mulai(spb, isi)
            if langkah == SELESAI:
                return await self._selesai(spb, baris)
            if langkah == TULIS_ULANG:
                return await self._tulis(baris["id"], spb, str(baris["grading_no"]), baris["work_date"], TULIS_ULANG)
            # The card holds this trip's number, so it took it, whatever the row says.
            self.store.nfc_kartu_ditulis(baris["id"], self._jam())
            return {"langkah": SUDAH_SELESAI, "spb_no": spb, "grading_no": baris["grading_no"], "kartu_ditulis": True}

    async def kartu_baru(self, teks: str, *, tolak_trip_berjalan: bool = False) -> dict[str, Any]:
        """Dummy only: what the client's first weighbridge does on a new trip, so the flow of
        a returning SPB (K13) can be shown and tested without their weighbridge.

        `tolak_trip_berjalan` (the demo's Grading strip): refuse while this SPB's trip still
        runs, since a truck cannot reach weighbridge 1 of its next trip before tap 2."""
        if self.setelan.pembaca != PEMBACA_DUMMY or not isinstance(self.kartu, KartuDummy):
            raise InvalidInput(NFC_MATI, "kartu dummy tidak dipakai di konsol ini")
        spb = baca_isi_kartu(teks).nomor
        async with self._kunci:
            if tolak_trip_berjalan and trip_terbuka(await asyncio.to_thread(self.store.nfc_spb, spb)):
                raise InvalidInput(DEMO_TRIP_BERJALAN, "trip SPB ini belum tap 2", spb=spb)
            await asyncio.to_thread(self.kartu.kosongkan, spb)
        logger.info("Kartu dummy SPB %s dikosongkan (trip baru dari timbangan 1)", spb)
        return {"spb_no": spb}

    def _lines_dipilih(self) -> list[str]:
        """The lines automatic assignment uses (one truck on them at a time), else all."""
        return list(self.console.penugasan_otomatis()["lines"]) or [ln.line_code for ln in self.console.lines]

    async def _mulai(self, spb: str, isi: IsiKartu) -> dict[str, Any]:
        # The lock every other way onto the lines takes (automatic, Tugaskan sekarang): a
        # truck put on a line while tap 1 waits for another line is never pushed off.
        async with self.console._kunci_penugasan:
            return await self._mulai_terkunci(spb, isi)

    async def _mulai_terkunci(self, spb: str, isi: IsiKartu) -> dict[str, Any]:
        lines = self._lines_dipilih()
        pegangan = self.store.assignments()
        dipegang = [kode for kode in lines if (pegangan.get(kode) or {}).get("truck_id")]
        if dipegang:
            raise InvalidInput(
                LINE_MASIH_DIPEGANG, "line masih memegang truk lain", line=", ".join(dipegang)
            )
        grading_id = self.store.nfc_mulai(
            spb, work_date=self.console.today(), started_at=self._jam(),
            doc_type=JENIS_TIKET if isi.jenis == JENIS_TIKET else None,
            plate=isi.plat or None, supplier_code=isi.kode_supplier or None,
        )
        truck_id = truk_spb(spb)
        dipasang: list[str] = []
        gagal: list[str] = []
        pembaruan = False
        try:
            for kode in lines:
                # Checked again right before its turn, as `_pasang` does: a Tugaskan from the
                # card dropdown does not take the lock, and its truck is never replaced.
                if (self.store.assignments().get(kode) or {}).get("truck_id"):
                    gagal.append(kode)
                    continue
                # The same step automatic assignment takes: Update now guard, line first.
                try:
                    hasil = await self.console._pasang_satu(kode, {"truck_id": truck_id, "plate_number": spb})
                except PembaruanBerjalan:
                    # An install began between two lines: the lines already holding the truck
                    # keep it and the trip stays open on them, reported like a silent line.
                    pembaruan = True
                    gagal.append(kode)
                    continue
                if not hasil["terpasang"]:
                    gagal.append(kode)
                    continue
                self.store.nfc_tautkan(grading_id, str(hasil["assignment_id"]), kode)
                dipasang.append(kode)
        finally:
            if not dipasang:
                self.store.nfc_batal_mulai(grading_id)
        if not dipasang:
            if pembaruan:
                raise PembaruanBerjalan()
            raise InvalidInput(LINE_TIDAK_MENJAWAB, "tidak ada line yang menerima truk", line=", ".join(gagal))
        logger.info("Kartu SPB %s: mulai di %s%s", spb, ", ".join(dipasang),
                    f" (tidak menjawab: {', '.join(gagal)})" if gagal else "")
        return {"langkah": MULAI, "spb_no": spb, "lines": dipasang, "lines_gagal": gagal}

    async def _selesai(self, spb: str, baris: dict[str, Any]) -> dict[str, Any]:
        sekarang = self._jam()
        if terlalu_cepat(float(baris["started_at"]), sekarang):
            raise InvalidInput(TAP_TERLALU_CEPAT, "kartu yang sama baru saja ditempel")
        pegangan_spb = self.store.assignments_for_truck(truk_spb(spb))
        # Linked again before the release: a console that died between a line accepting at
        # tap 1 and `nfc_tautkan` would otherwise close this grading without that line's bunches.
        for pegangan in pegangan_spb:
            self.store.nfc_tautkan(baris["id"], str(pegangan["assignment_id"]), pegangan["line_code"])
        # Every line first, like the weigh-out. A line that does not answer raises here and
        # nothing is closed: the operator uses Lepas paksa on its card and taps again.
        for pegangan in pegangan_spb:
            await self.console.release_truck(pegangan["line_code"], kirim=False)
        # The working day of tap 2 (K14): the number carries it and the grading goes into its
        # file, so a trip that runs past the cutoff never lands in a file RSP already pulled.
        hari = self.console.today()
        try:
            setelan = self.setelan
            nomor = self.store.nfc_selesai(
                baris["id"], finished_at=sekarang, work_date=hari, awalan=setelan.awalan_grading,
                format_grading=setelan.format_grading,
            )
            return await self._tulis(baris["id"], spb, nomor, hari, SELESAI)
        except LookupError as exc:
            # A Danger Zone wipe emptied the trip between the releases and the close.
            raise HapusBerjalan() from exc
        finally:
            # The lines are free, closed or not (`nomor_grading_habis`): a ticket truck waiting in
            # the unloading queue goes on now, as after a weigh-out or a Lepas (rule 36). Never
            # raises; a failure stays in the queue and the log.
            await self.console.isi_line_otomatis()

    async def _tulis(self, grading_id: str, spb: str, nomor: str, work_date: str, langkah: str) -> dict[str, Any]:
        ditulis = False
        if self.kartu is not None:
            try:
                await asyncio.to_thread(self.kartu.tulis_grading, spb, nomor)
            except KartuGagalDitulis as exc:
                # The grading is closed and counted; only the card is missing it. The next tap
                # of this card writes it again (TULIS_ULANG), never grades again.
                logger.warning("Nomor grading %s TIDAK tertulis di kartu SPB %s (%s): tempel ulang kartunya", nomor, spb, exc)
            else:
                self.store.nfc_kartu_ditulis(grading_id, self._jam())
                ditulis = True
        try:
            await asyncio.to_thread(self.ekspor.tulis, work_date)
        except Exception:
            logger.exception("Berkas grading %s untuk RSP tidak ditulis ulang; dicoba lagi oleh worker", work_date)
        logger.info("Kartu SPB %s: selesai, nomor grading %s, kartu %s", spb, nomor, "ditulis" if ditulis else "BELUM ditulis")
        return {"langkah": langkah, "spb_no": spb, "grading_no": nomor, "kartu_ditulis": ditulis}
