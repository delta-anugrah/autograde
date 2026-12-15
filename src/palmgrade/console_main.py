"""Operator console ASGI app (`APP_MODE=console`, port 8000).

Deliberately a SEPARATE module from `main.py`: that one pulls
`core/dependencies.py` -> pipelines -> ultralytics -> torch, and
`core/constants.py` -> cv2. The console needs none of it. Splitting the module
is what keeps the operator screen alive - and booting in seconds - when a
camera line is down (plan §4).
"""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import datetime

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import RedirectResponse

from .core.head_request import HeadAsGetMiddleware
from .core.log_sink import SqliteLogHandler
from .core.logging import KONTEKS_KONSOL, configure_logging
from .repositories.log_repository import LogStore
from .routes.captures import CapturesBersesi
from .routes.console import router as console_router
from .routes.console_antrean_line import router as antrean_line_router
from .routes.console_demo_manual import router as demo_manual_router
from .routes.console_deps import (
    SESSION_COOKIE,
    get_auth_service,
    get_console_service,
    get_demo_manual,
    get_ekspor_grading,
    get_grading_kartu,
    get_lapor_discord,
    get_timbangan_live,
    hangatkan_singleton,
    pasang_penangan_validasi,
)
from .routes.console_ingest import ingest_router
from .routes.console_kartu import router as kartu_router
from .routes.console_lapor_discord import router as lapor_discord_router
from .routes.console_roi_bawaan import router as roi_bawaan_router
from .routes.console_timbangan_live import router as timbangan_live_router
from .services.akun_bawaan import seed_default_accounts
from .services.lapor_discord import pasang_handler_lapor
from .workers.backup_harian_worker import BackupHarianWorker
from .workers.cek_sinkron_worker import build_cek_sinkron
from .workers.demo_reset_worker import DemoResetWorker
from .workers.ekspor_grading_worker import EksporGradingWorker
from .workers.erp_link import build_erp_workers
from .workers.lapor_discord_worker import LaporDiscordWorker
from .workers.line_status_worker import LineStatusWorker
from .workers.tarik_log_line_worker import TarikLogLineWorker
from .workers.timbangan_live_worker import build_timbangan_live

# Same bootstrap as main.py, and for the same reason: settings are read when the
# app is built, below. `override=False` keeps a real environment variable ahead
# of the file, so docker-compose and systemd stay authoritative.
load_dotenv(override=False)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    service = get_console_service()  # ZoneInfo(FACTORY_TZ) is validated here
    # Own SQLite file, own logging handler: a fault must survive a restart, and
    # must not touch console.db to get there (see log_db_path).
    log_store = LogStore(service.settings.log_db_path, retention_days=service.settings.log_retention_days)
    # Batch 3.1: keluaran proses (`docker logs`) DAN tab Log, termasuk galat 500 yang
    # dicatat uvicorn. Dilepas lagi di akhir lifespan yang selesai normal. Start yang
    # GAGAL (mis. validate_secrets di bawah) sengaja tidak melepasnya: uvicorn menulis
    # traceback "Application startup failed" sesudah lifespan melempar, dan lewat
    # pemasangan ini traceback itu ikut sampai tab Log (test_konsol_boot_secret_lane).
    pemasangan_log = configure_logging(
        konteks=KONTEKS_KONSOL,
        zona=service.settings.factory_tz,
        level=service.settings.log_level,
        handler_tambahan=(SqliteLogHandler(log_store),),
    )
    # Batch 1.5: secret bawaan atau kosong di produksi = menolak start, sama
    # dengan line. Sesudah log sink, supaya peringatan INTERNAL_SECRET masuk
    # tab Log, tempat support membacanya.
    service.settings.validate_secrets()
    # A demo screen (simulated lines and scale) never runs next to a real PLC or scale.
    service.settings.validate_demo_mode()
    # Before anything else: a mill installed before it ever reached the internet has no
    # AutoERP accounts yet, and a console nobody can sign into is useless on exactly the
    # day it is needed. Existing accounts are never touched (see akun_bawaan).
    seed_default_accounts(
        service.store,
        hash_bawaan=service.settings.console_default_hash,
        hash_support=service.settings.console_support_hash,
    )
    # An empty hash is skipped in silence on purpose (a mill whose accounts all come
    # from AutoERP seeds nothing). But with ERP_URL empty too there is no account
    # source at all, and the first sign of it is an operator who cannot sign in on
    # install day. Said once, at the only moment anybody is watching the log.
    if not (
        service.settings.console_default_hash
        or service.settings.console_support_hash
        or service.settings.erp_url
        or service.store.operators()
    ):
        logger.warning(
            "No account source: CONSOLE_DEFAULT_HASH/CONSOLE_SUPPORT_HASH are empty and "
            "ERP_URL is empty, so nobody can sign into the console. Set a hash in .env "
            "(make one with `make hash-sandi`, write $$ for one literal $), or set ERP_URL."
        )
    # A mill whose .env predates this build, or whose accounts came only from
    # `make operator` before it could set a role, can end up with every account on
    # `operator` — locking out the developer screens with no account able to open
    # them back up. Said once, at the only moment anybody is watching the log.
    if not service.store.has_support_account():
        logger.warning(
            "No account has the support role: this console's developer screens cannot "
            "be opened by anyone. Run `make operator AKSI=role ROLE=support` on this PC "
            "(use `make operator-docker` if the console runs in Docker) to promote an "
            "existing account, or `make operator ROLE=support` for a new one."
        )
    # Sebelum permintaan pertama: rute di thread pool bisa membuat singleton ganda
    # kalau panggilan pertamanya datang bersamaan (lihat hangatkan_singleton).
    hangatkan_singleton()
    # The AutoERP link is optional by design: with ERP_URL empty there are no
    # workers at all, and any of them may die without taking the screen down.
    workers = build_erp_workers(
        service.settings, service.store, service.erp_queue, status=service.status_sinkron
    )
    tasks = [asyncio.create_task(worker.run_loop()) for worker in workers]

    # Last Sync: cek ringan tiap menit ke AutoERP dan R2 yang dipakai, supaya warna
    # statusnya tetap segar saat tidak ada data yang lewat. None kalau keduanya kosong.
    cek_sinkron = build_cek_sinkron(service.settings, service.status_sinkron)
    if cek_sinkron is not None:
        tasks.append(asyncio.create_task(cek_sinkron.run_loop()))

    # Independent of the AutoERP link above: the manifest worker exists whenever
    # R2 is configured (get_console_service), regardless of ERP_URL. Logged once
    # already, in get_console_service, when it is off.
    if service.manifest_queue is not None:
        tasks.append(asyncio.create_task(service.manifest_queue.run_loop()))

    # Training photos to the nexio inbox: the worker exists only when TRAINING_INBOX_* is
    # complete (get_console_service logs once when it is off).
    if service.training_worker is not None:
        tasks.append(asyncio.create_task(service.training_worker.run_loop()))

    # Live weighbridge reading (2026-10-06): its own MC Protocol connection to the PLC.
    # None while SCALE_PLC_REGISTER is empty; the tile then says "not connected".
    timbangan_live = build_timbangan_live(service.settings, get_timbangan_live())
    if timbangan_live is not None:
        tasks.append(asyncio.create_task(timbangan_live.run_loop()))

    # Separate from the ERP workers above: the piston button must survive an
    # empty ERP_URL, so it cannot depend on build_erp_workers().
    # Every answered status also closes a forced release the line has not heard (Lepas paksa).
    status_worker = LineStatusWorker(
        service.lines, service.line_client, sesudah_terbaca=service.cocokkan_lepas_paksa
    )
    service.line_status = status_worker.snapshot
    tasks.append(asyncio.create_task(status_worker.run_loop()))

    # Batch 3.5: ringkasan ERROR ke Discord lewat antrean di disk. Mati total (nol
    # berkas, nol handler, nol worker) kalau DISCORD_WEBHOOK_URL kosong; alasan mati
    # yang lain sudah dicatat saat dirakit (hangatkan_singleton, di atas).
    lapor = get_lapor_discord()
    handler_lapor = None
    if lapor.store is not None:
        handler_lapor = pasang_handler_lapor(lapor.store)
        tasks.append(asyncio.create_task(LaporDiscordWorker.dari_settings(lapor.store, service.settings).run_loop()))
    # Batch 3.2: WARNING/ERROR ketiga line ke tab Log, ke store yang sama dengan sink di atas.
    tarik_log = TarikLogLineWorker(service.lines, service.line_client, log_store, digest=lapor.store)
    tasks.append(asyncio.create_task(tarik_log.run_loop()))

    # Grading by NFC card + the daily file for RSP (client trial 2026-12-02), off by default.
    # The reader and FTP may be switched on later from the Developer hub (2026-12-03), so the
    # export worker always runs (idle while off) and the FTP server follows the values in force.
    env_kartu = service.settings.kartu
    if env_kartu.pembaca_mentah != env_kartu.pembaca:
        logger.warning("NFC_READER=%r is not one of off/dummy: grading by NFC card stays off", env_kartu.pembaca_mentah)
    kartu = get_grading_kartu()
    tasks.append(asyncio.create_task(
        EksporGradingWorker(get_ekspor_grading(), service.today, aktif=lambda: kartu.setelan.aktif).run_loop()
    ))
    # The tab reads `ftp.hidup`, so a failed start shows there, not only in the log (L7).
    await kartu.terapkan_ftp()
    # Daily backup set of the two databases that hold grading and the AutoERP queue (N23).
    settings = service.settings
    tasks.append(asyncio.create_task(BackupHarianWorker(
        [settings.console_db_path, settings.erp_outbox_db_path], settings.state_dir / "backup-harian",
        lambda: datetime.now(service.tz).date().isoformat(),
    ).run_loop()))
    # Demo manual (2026-12-03): what visitors left is cleared every working day, demo only.
    if service.settings.demo_mode:
        tasks.append(asyncio.create_task(DemoResetWorker(get_demo_manual()).run_loop()))

    logger.info("Console ready, working day %s (%s)", service.today(), service.settings.factory_tz)
    yield
    for task in tasks:
        task.cancel()
    # Demo manual's per-line sends are not in `tasks`: stopped here so none ingests mid-shutdown.
    await get_demo_manual().batal_semua()
    await kartu.matikan_ftp()
    # The line client keeps one HTTP client for the life of the console (batch 6.5).
    await service.line_client.aclose()
    if handler_lapor is not None:
        logging.getLogger().removeHandler(handler_lapor)
    pemasangan_log.lepas()


def create_console_app() -> FastAPI:
    service = get_console_service()
    settings = service.settings
    app = FastAPI(title="Palmgrade Operator Console", lifespan=lifespan)
    # HEAD answers like GET with no body: the uptime monitor checks with HEAD.
    app.add_middleware(HeadAsGetMiddleware)

    # Images stay on each line's own disk, mounted read-only here by
    # docker-compose. The URL shape mirrors palmgrade-api. Batch 1.3: only for a
    # signed-in operator (same AuthService as every lane), and never a database
    # or hidden file even then.
    for line in service.lines:
        line_dir = settings.artifacts_dir / line.line_code
        line_dir.mkdir(parents=True, exist_ok=True)
        app.mount(
            f"/captures/{line.line_code}",
            CapturesBersesi(directory=str(line_dir), sesi=get_auth_service, cookie=SESSION_COOKIE),
            name=f"captures-{line.line_code}",
        )

    app.include_router(console_router)
    app.include_router(antrean_line_router)
    app.include_router(roi_bawaan_router)
    app.include_router(lapor_discord_router)
    app.include_router(timbangan_live_router)
    app.include_router(kartu_router)
    app.include_router(demo_manual_router)
    app.include_router(ingest_router, prefix=settings.backend_api_ver)
    pasang_penangan_validasi(app)

    @app.get("/health", include_in_schema=False)
    async def health() -> dict:
        # Deliberately local rather than routes/health.py: that one pulls torch.
        return {"status": "ok", "mode": "console", "version": settings.app_version}

    @app.get("/", include_in_schema=False)
    async def root() -> RedirectResponse:
        return RedirectResponse("/console")

    return app


app = create_console_app()
