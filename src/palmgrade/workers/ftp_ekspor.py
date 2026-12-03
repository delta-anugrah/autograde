"""Read-only FTP server for the daily grading files (client trial 2026-12-02).

The client's RSP service pulls the day's SQLite file the way it docks a Gradis handheld:
over FTP, with AutoGrade as the server (client, 2026-12-02). One account, read-only
(list and download), rooted at the export folder; no anonymous login.

Plain FTP sends the password unencrypted: keep it on the mill LAN, and let only RSP's IP
reach the port (PC firewall). FTPS is the upgrade if RSP supports it (PERTANYAAN-TERBUKA K7).
"""
from __future__ import annotations

import logging
import threading
from pathlib import Path

from ..core.config_kartu import SetelanKartu

logger = logging.getLogger(__name__)

#: e = change directory, l = list, r = download. Nothing that writes or deletes.
_IZIN_BACA = "elr"
#: How long one poll waits for a connection: how quickly the console's shutdown is seen.
_POLL_S = 0.5

# pyftpdlib logs every login and download at INFO; RSP polling would bury the Log tab.
# Its warnings and errors still come through.
logging.getLogger("pyftpdlib").setLevel(logging.WARNING)


class FtpEkspor:
    def __init__(self, folder: Path, setelan: SetelanKartu, *, host: str | None = None) -> None:
        self._folder = folder
        self._setelan = setelan
        #: `FTP_BIND` unless a test pins it.
        self._host = host or setelan.ftp_alamat_dengar
        self._server = None
        self._thread: threading.Thread | None = None
        self._berhenti = threading.Event()

    @property
    def port(self) -> int:
        """The port actually bound (0 in a test picks a free one)."""
        return self._server.address[1] if self._server is not None else self._setelan.ftp_port

    @property
    def hidup(self) -> bool:
        """True while the serving thread runs: false after a failed bind or a crash."""
        return self._thread is not None and self._thread.is_alive()

    def mulai(self) -> bool:
        """Start serving. A port another program holds is logged and answered False, so the
        console still starts and the Kartu NFC tab shows the FTP as stopped (L7)."""
        from pyftpdlib.authorizers import DummyAuthorizer
        from pyftpdlib.handlers import FTPHandler
        from pyftpdlib.servers import FTPServer

        self._folder.mkdir(parents=True, exist_ok=True)
        authorizer = DummyAuthorizer()
        authorizer.add_user(self._setelan.ftp_user, self._setelan.ftp_password, str(self._folder), perm=_IZIN_BACA)
        # A subclass, not the library's class: its settings are class attributes.
        handler = type("HandlerEksporGrading", (FTPHandler,), {})
        handler.authorizer = authorizer
        handler.banner = "AutoGrade grading export (read-only)"
        awal, akhir = self._setelan.ftp_pasif
        handler.passive_ports = range(awal, akhir + 1)
        if self._setelan.ftp_alamat_luar:
            handler.masquerade_address = self._setelan.ftp_alamat_luar
        try:
            self._server = FTPServer((self._host, self._setelan.ftp_port), handler)
        except OSError:
            logger.exception(
                "FTP for RSP could not open %s port %s: the daily file cannot be pulled",
                self._host, self._setelan.ftp_port,
            )
            return False
        self._berhenti.clear()
        self._thread = threading.Thread(target=self._jalan, name="ftp-ekspor", daemon=True)
        self._thread.start()
        logger.info(
            "FTP for RSP on %s port %s, user %s, read-only, folder %s",
            self._host, self.port, self._setelan.ftp_user, self._folder,
        )
        return True

    def _jalan(self) -> None:
        """One short poll at a time, so a stop is seen within `_POLL_S` and the sockets are
        closed by the thread that polls them (closing them from another thread mid-poll
        raises EBADF in here)."""
        server = self._server
        try:
            while not self._berhenti.is_set():
                server.serve_forever(timeout=_POLL_S, blocking=False, handle_exit=False)
        except Exception:
            logger.exception("FTP server for RSP stopped: the daily file cannot be pulled until the console restarts")
        finally:
            server.close_all()

    def berhenti(self) -> None:
        self._berhenti.set()
        if self._thread is not None:
            self._thread.join(timeout=_POLL_S * 10)
        self._server = None


def rakit_ftp_ekspor(setelan: SetelanKartu, folder: Path) -> FtpEkspor | None:
    """None while FTP_ENABLED is off, or on with no password (said once, in the log)."""
    if not setelan.ftp_aktif:
        return None
    if not setelan.ftp_password:
        logger.error("FTP_ENABLED is on but FTP_PASSWORD is empty: the FTP server for RSP stays off")
        return None
    return FtpEkspor(folder, setelan)
