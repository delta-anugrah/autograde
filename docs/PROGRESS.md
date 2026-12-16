# Progress log

Newest first. One entry per working session or batch. This is what `git log` cannot tell you:
how far something was validated, decisions and why, events outside the repo (factory PC,
Lampung), what is blocked. Every Claude session prepends its final report here (`CLAUDE.md`
§8). Entries older than 3 months move to `docs/runbooks/progress-archive-<year>.md`.

Entry format:

```
## YYYY-MM-DD · <area> · <title> (PR #n or tag)
Changed:        ...
Validated:      command → result
Not validated:  ...
Decisions:      ... (only when a decision was made)
Next:           ...
```

---

## 2026-12-16 · tests · Firefox flake "Response has been disposed" (sawit TODO T7)
Changed:        `tests/browser/conftest.py` fixture `halaman` now yields and, after the test, calls
                `page.unroute_all(behavior="ignoreErrors")` and drops the Response objects its guard held.
                Cause (inferred, Playwright disposes a closed context's requests, responses and routes only
                when the next context is made): the catch-all `page.route("**/*")` handler and the stored
                404 responses outlived the context, and Firefox failed the next `Browser.new_context`.
                Seen 5 times 2026-12-14..16 (#294, #296, #297, #302 twice, tag run v1.38.0), each green on rerun.
Validated:      see PR.
Not validated:  Firefox locally (Playwright Firefox does not run on this Mac); the flake is random, so only
                several green CI runs show it is gone.
Next:           if it comes back, retry only that exact error instead of guessing further.

## 2026-12-15 · docs · Panduan AutoGrade: one short guide replaces the long manual (sawit N9)
Changed:        `docs/MANUAL.md` rewritten as "Panduan AutoGrade" v3.1 in three parts: §1 Pengguna, §2 Admin dan Support,
                §3 Teknis (started 2026-12-05 as v3.0, then checked against the console through v1.37.0: menu Grading,
                Timbangan with Tiket and Truk, Rekap, Kartu NFC; support tabs Sistem and Setelan with the side menu and
                one Simpan bar; page headers; Kartu NFC & FTP with Gradis tables and Foto per grading; daily backup).
                `docs/MANUAL.pdf` 44 → 20 pages. Pointers to the old section numbers fixed: KAMUS
                `antreanLineDitolak` (id/en) and a comment in `console.html`, `docs/rules.md`, `docs/overview.md`,
                README, SETUP, skills `panduan-autograde` and `compose-host-pabrik`.
Validated:      `ruff check src/ tests/` → All checks passed; `pytest tests/unit tests/e2e tests/integration` → exit 0,
                6734 passed, 48 skipped; `scripts/md_to_pdf.py docs/MANUAL.md` → 20 halaman.
Not validated:  browser suite (only KAMUS text changed, CI runs it); PDF not read page by page by a person;
                restore steps for the daily backup were not run.
Next:           user reads the PDF.

## 2026-12-15 · nfc · read the client's real card: SPB or ticket, plate, supplier (sawit N18, N19)
Changed:        `domain/kartu_gradis.py` (new, pure): a tap takes a bare SPB as before or the client's whole card
                text (JSON shortened with `^`, `~`, `"&"`; decoded from four dumped cards, format written
                up in the sawit workspace, klien-gradis grading-db format note §6). `sup` present = weighbridge ticket; plate `vid`
                and supplier code `sup` are kept on the trip (`nfc_gradings.doc_type`/`plate`/`supplier_code`,
                schema 8, added columns). The export writes the number to `vbwticket` or `spbno` and fills `vno`
                and `kodesupplier`. A 13-digit receipt SPB loses its EAN-13 style check digit, so card and receipt
                are one trip. Kartu NFC tap field takes up to 4096 characters. Reading only: writing `gno` waits
                for the card's `hsh` rule from the client.
Validated:      see PR.
Not validated:  a real reader (none yet, ACR1252U); the estate's supplier code and supplier name need the
                client's master tables (K23/K25).
Next:           ask the client for the `hsh` rule before any write to a real card.

## 2026-12-15 · nfc + console · grading photo for RSP and a daily database backup (sawit N21, N23, PR #299)
Changed:        N21: Kartu NFC switch **Foto per grading** (`grading_photo`, default on, screen only); with it on, the daily export writes `gradingphoto/<number>.jpg` (first bunch's annotated photo, WebP to JPEG with Pillow, pinned `pillow==12.3.0` in both requirements files) before the `tbtrm.photo` row naming it; `buang_yatim` removes photos of wiped gradings. N23: `workers/backup_harian_worker.py` + `repositories/backup_harian.py` copy `console.db` + `erp_outbox.db` once per calendar day to `state/backup-harian/YYYYMMDD/` (SQLite `backup()` + `quick_check`, `.tmp` then rename, as the launcher does at a version change), 7 sets kept.
Validated:      `pytest tests/unit tests/e2e tests/integration` → exit 0, 6734 passed; `ruff check src/ tests/` → All checks passed; `make test-browser` Chromium only (`pytest tests/browser --browser chromium`) → exit 0, 256 passed.
Not validated:  Firefox browser suite (Playwright Firefox does not run on this Mac; CI runs it); RSP actually pulling `gradingphoto/` (no RSP here); the backup on the factory PC (not deployed); Pillow version inside the current image (pinned to what ultralytics resolves to today).
Decisions:      Backup lives in the console, not the launcher: it ships with a normal release and needs no cron on the PC; its own folder so the launcher's prune never removes it; Danger Zone leaves it (recovery after a wrong click). Photo = the first bunch, so a late bunch never changes a file RSP may have pulled; switch default on because the handheld always sends one (K27).
Next:           sawit TODO N24 (backup off the PC) if wanted; N5b after K23.

---

## 2026-12-14 · nfc · daily grading file in the Gradis tables tbtrm + tbtrc (PR #297)
Changed:        `services/ekspor_grading.py` writes `tbtrm` + `tbtrc` (the client's DDL byte for byte, pinned by `tests/fixtures/gradis_skema.sql`) instead of our placeholder table `grading`; the pure mapping is `domain/gradis.py` (rule 41 lists it). File name, one file per day and device code, and the write cycle are unchanged.
Validated:      `pytest tests/unit tests/e2e tests/integration` → 6721 passed, 48 skipped; `ruff check src/ tests/` → All checks passed; our DDL against the client's `.schema` with `cmp` → identical.
Not validated:  RSP reading the file (no RSP here); the browser suite (no screen change).
Decisions:      Read from the client's sample: `tbtrc.id` is its own row counter as text (`'1'`), not the serial, so we write the row's place in the file, oldest first; `kategori` and `nilai` NULL; unseen counts 0; `mill` = the grading number like the handheld. Date and time are of tap 2. Everything tied to K22 to K27 stays empty (supplier, plate, photo, grader, SPB vs ticket).
Next:           sawit TODO N5b (single `grading.db` and its cycle) after K23.

---

## 2026-12-14 · tests · console JS tests read the script from stdin (PR #296)
Changed:        44 `subprocess.run([NODE, "-e", skrip])` calls in 33 test files now pass the script on stdin (`[NODE, "-"], input=skrip`); coding standard T3b says why. `tests/cek_skrip_konsol.py` keeps `-e` (its script is small, the console file is an argument path).
Validated:      `ruff check src/ tests/` → All checks passed; `pytest tests/unit tests/e2e tests/integration` → 6713 passed, 48 skipped.
Not validated:  Linux behaviour is proven by CI on this PR, not locally.
Decisions:      One mechanical rewrite of every call, not only the ones that carry the full KAMUS today: the next KAMUS growth would break the rest one by one (PR #294 hit it on 2 integration tests).
Next:           nothing.

---

## 2026-12-14 · console · one page style (PR #294)
Changed:        Every main tab opens with one `.kepala-hal` header (title, one line, `.kepala-aksi`); long help sits behind
                `button.info` in `.info-isi` (open state in localStorage `infoTerbuka`); one `.card` base; filter
                chips are `.chip[aria-pressed]` (Rekap ranges, Log level); empty states are `barisKosong` / `p.kosong`.
                Rekap Unduh and Impor CSV moved to the tab header. No backend change. Docs: skill `konsol-autograde`,
                `docs/coding-standard.md` (F11 line, new F13), `docs/MANUAL.md` v2.43 and `docs/MANUAL.pdf`.
                Review fixes: neutral Setelan subtitle, Sistem header badges not uppercase, unused `.card > header/.isi`
                removed; `tests/integration/test_antrean_line_layar_integrasi.py` feeds node through stdin (the full
                KAMUS is ~126 KB and Linux caps one argument at 128 KB, which failed CI run 1).
Validated:      `.venv/bin/pytest tests/unit tests/e2e tests/integration -q` → exit 0, no FAILED/ERROR lines;
                `pytest tests/browser --browser chromium` (full suite) → exit 0, all passed; `ruff check src/ tests/` → clean;
                `tests/cek_skrip_konsol.py` → OK. Task reviews + opus whole-branch review + rule-reviewer: ready after fixes, fixed.
Not validated:  Firefox browser run on this Mac (cannot launch; CI covers it); factory PC (PC Sawit is in Kalimantan);
                eyeball at 1024/1280/1920 in both themes.
Decisions:      Main menu stays a top tab bar, no left rail (owner 2026-12-14). Kartu NFC tap hint sits behind Info like
                the other long help (approved mockup). View tabs keep `.aktif`; only filters are chips.
Next:           Eyeball at 1024/1280/1920 both themes; release with the next tag.

---

## 2026-12-14 · logging · Discord digest and line-log messages name Sistem → Log (PR #292)
Changed:        Text a person reads outside the screen now points at Sistem → Log instead of the gone "tab Log":
                the Discord digest footer (`domain/digest_galat.py`), the line-log pull warnings
                (`workers/tarik_log_line_worker.py`), the Discord queue and line-log store complaints
                (`services/lapor_discord.py`, `services/antrean_log_line.py`). Comments and docstrings left as they were.
Validated:      `pytest tests/unit tests/e2e tests/integration` → 6689 passed, 48 skipped, 1 failed (an integration test
                quoting the old text, fixed; rerun 13 passed); `ruff check src/ tests/` → All checks passed.
Not validated:  A real Discord post (no webhook on this Mac).
Next:           Merge after PR #291.

---

## 2026-12-14 · console · Owner answers on the stacked console PRs (PR #290, PR #291)
Changed:        Sistem > Antrean: the line queue card spans the row (`.antrean-lebar`), the other three stay two
                columns (PR 3). Timbangan always opens on Tiket, on a reload and on every click of the main tab;
                the part is no longer remembered (`subTimbangan` gone; an old remembered `truk` tab still opens
                Truk once). The truck count chip on the Truk sub-tab is removed: a total of registered trucks
                (hundreds once AutoERP trucks sync) asks nothing of the operator (PR 4). MANUAL, rules (Antrean),
                konsol-autograde skill updated; MANUAL.pdf rebuilt (47 pages).
Validated:      PR 4 head: `pytest tests/unit` → 6066 passed, 28 skipped; `pytest tests/browser --browser chromium`
                → 251 passed; `ruff check src/ tests/` → All checks passed. PR 3 head: `pytest tests/unit` →
                6065 passed after the card regex fix; `tests/browser/test_browser_status.py` chromium → 13 passed.
Not validated:  Firefox (does not launch on this Mac; CI runs it once each PR targets staging).
Decisions:      Owner 2026-12-14: line queue card full width; Timbangan opens on Tiket; chip removed on my
                recommendation (owner asked for it).
Next:           Merge chain #287, #288, #289, #290, #291 in order.

---

## 2026-12-13 · console · Truk becomes a tab of Timbangan (PR #291)
Changed:        The Truk main tab is gone (six main tabs: Grading, Timbangan, Kartu NFC when its reader is on,
                Rekap, Sistem, Setelan). Timbangan has sub-tabs Tiket | Truk (`#timbangan-sub`, remembered as
                `subTimbangan`) with a count chip of registered trucks on Truk. Truk stays an operator screen; every
                id inside is kept; the two step forms (Datang, Timbang isi), the tara bar and the scan field are
                unchanged. A QR scan still works from any tab (document-level listener) and refreshes the truck list.
                A remembered `truk` tab opens Timbangan > Truk; under the nfc truck flow it lands on Grading (rule 43:
                hiding Timbangan hides Truk). Screen text that pointed at "tab Truk" now says Timbangan, Truk. Print
                rules for the QR cards reworked for the nested panel. No endpoint or backend file changed. Docs:
                rules 21 and 43, CLAUDE.md rule 43, README, MANUAL v2.42 (PDF rebuilt, 47 pages), konsol-autograde,
                panduan-autograde and scanner-qr skills.
Validated:      `pytest tests/unit -q -o addopts=""` → 6066 passed, 28 skipped; `ruff check src/ tests/` → All checks
                passed; `pytest tests/e2e tests/integration -o addopts=""` → 624 passed, 20 skipped; `pytest
                tests/browser --browser chromium -o addopts=""` → 251 passed (before and after the fix wave). Timbangan
                looked at by eye in Chromium, light and dark, 1400 and 520 px. Reviews: opus, docs-sweep,
                rule-reviewer, scoped re-review of the fix wave.
Not validated:  Firefox (cannot launch on this Mac; CI after the PR targets staging); the factory PC with a real
                scanner on the Truk part.
Decisions:      Kept the two Timbangan step forms (plan default; merging them needs operator sign-off). Timbangan
                remembers its open part like Sistem; the chip counts every registered truck. Both are open to the owner.
Next:           Owner decisions above; then PR 5 (one page style), re-planned against the file after PR 4 merges.

## 2026-12-13 · console · Log and Status become one Sistem tab (PR #290)
Changed:        The Log and Status main tabs are one support tab Sistem (seven main tabs left) with sub-tabs Log,
                Antrean, Diagnostik, Versi (`SUB_SISTEM`, `#sec-sistem`, `#sistem-sub`). Antrean shows Antrean line,
                Antrean ERP, Manifest R2 and Foto training as four cards in a 2 x 2 grid (one column under 900 px);
                long text in those cards wraps so the per-line Kirim Ulang stays in view. Diagnostik and Antrean
                line poll every 5 s only while Sistem is open; `hentikanPollTab()` stops every tab poll on a tab
                switch and at the sign-in gate (it also covers PR 2's PLC and rekam polls). Old remembered names
                (`log`, `status`, `diagnostik`, `antrean`, `versi`, `subStatus`) open the matching Sistem sub-tab;
                an operator lands on Grading. On-screen "tab Log" sentences now say "Sistem, Log"; en tab label
                "System". No endpoint or backend file changed. Docs: rules 21, 34, 40 and F6 pointers, CLAUDE.md
                index lines 34 and 40, MANUAL v2.41 (PDF rebuilt, 47 pages), demo runbook, konsol-autograde and
                panduan-autograde skills.
Validated:      `pytest tests/unit -q -o addopts=""` → 6065 passed, 28 skipped; `ruff check src/ tests/` → All checks
                passed; `pytest tests/e2e tests/integration` → 624 passed, 20 skipped; `pytest tests/browser --browser
                chromium` → 249 passed. Sistem > Antrean looked at by eye in Chromium, light and dark, 1400 and 820 px.
                Reviews: opus (task + whole branch), docs-sweep, rule-reviewer, scoped re-review of the fix wave.
Not validated:  Firefox (cannot launch on this Mac; CI after the PR targets staging); a node test of the top-level
                init for `tab=status` + `subStatus=manifest` (the init is not an extractable function; the mapping
                itself is tested).
Decisions:      Backend strings that still say "tab Log" (Discord digest `domain/digest_galat.py`, line-log worker
                messages) stay for a follow-up PR: this plan keeps routes, services and domain unchanged. The
                Manifest card keeps its "R2 belum disetel" sentence instead of hiding.
Next:           Owner: whether the Antrean line card should span the full width (long error text makes tall rows in
                the 2 x 2 grid); then PR 4 (Truk as a tab of Timbangan).

## 2026-12-13 · console · Akun and Line live in the Setelan menu (PR #289)
Changed:        The Line and Akun main tabs are gone (eight main tabs left). Line's screens are Setelan tabs:
                Deteksi > Model; Kamera & line > Sumber Kamera, Setelan Kamera, Tampilan (opens on Sumber);
                Mode dev & alat uji > Mode dev, Uji PLC, Rekam Video (Demo under `DEMO_MODE`). Akun is a Setelan
                item after Hari kerja & slip. Menu labels renamed to the approved mockup: "Kamera & line",
                "Mode dev & alat uji". The moved screens and the account table keep their own buttons and
                confirmations, outside the one Simpan bar (rule 42). `MUAT_BAGIAN` / `muatBagianSetelan` load a
                screen when its tab opens; the PLC 1 s and rekam 3 s polls run only while their tab is in sight and
                stop on any switch, a refused save that jumps items, and the sign-in gate (`hentikanPollSetelan`).
                A remembered `line` (+ `subLine`) or `akun` tab opens its Setelan home (`TAB_LAMA`,
                `LINE_KE_SETELAN`); an operator lands on Grading. A language flip redraws an open Akun table.
                Two scoped CSS fixes (source radios no longer stretched, Setelan sections never wider than the
                card at 520 px). No endpoint changed. Docs: rules 21 and 42, CLAUDE.md rule 42 line, MANUAL v2.40
                (PDF rebuilt, 46 pages), overview, backend-overview, commands, SETUP, README, konsol-autograde,
                panduan-autograde and model-swap-eval skills.
Validated:      `pytest tests/unit -q` → 6062 passed, 28 skipped; `ruff check src/ tests/` → All checks passed;
                `pytest tests/unit tests/e2e tests/integration -q` → exit 0; `pytest tests/browser --browser chromium`
                → 247 tests, no failure in the final run (`test_timer_ticks_never_stack_a_second_request_on_a_slow_console`
                failed once under full-suite load, passed alone and in the rerun). Screens looked at by eye in
                Chromium, light and dark, 1400 and 520 px. Reviews: per task, whole branch (opus), docs-sweep,
                rule-reviewer.
Not validated:  Firefox (Playwright cannot launch on this Mac; CI `browser (firefox)` must pass); the remembered-tab
                browser test and the two Akun unit tests were never seen failing (behaviour already worked, or
                written after the move); the factory PC.
Next:           Merge PR #288, retarget this PR to `staging`, merge staging in (merge, never rebase), then PR 3 (Sistem).

## 2026-12-11 · console · Setelan side menu with one save bar (PR #288)
Changed:        Setelan is a side menu (Operasional: Deteksi, Kamera & tampilan, Truk & antrean, Hari kerja
                & slip; Developer: Mode dev, Kartu NFC & FTP, Alur truk; Danger Zone last, red) with one tab
                per group inside an item. One row per setting, "Diubah" badge instead of the "Sumber" line,
                "Lihat token" chips for the grading number format, one save bar for all of Setelan (only on a
                change, Batal, yellow and red dots) replacing the Simpan of Penugasan, Scanner QR, Slip and
                Hari kerja, "Kirim ulang ke line" as its own button. Rule 43 now hides the Truk & antrean
                item. No endpoint, body or backend rule changed. Docs: rules 42 and 43, CLAUDE.md lines 42
                and 43, skill `konsol-autograde`, MANUAL 2.39 (+ PDF).
                Sign-out drops unsaved Setelan edits.
Validated:      `pytest tests/unit tests/e2e tests/integration -q` → exit 0, no failures;
                `pytest tests/browser --browser chromium` → exit 0, 0 failed; `ruff check src/ tests/` → All checks passed.
Not validated:  Firefox browser suite (Playwright Firefox cannot start on the dev Mac; CI covers it).
Decisions:      old `subSetelan` / `bagianSetelan` values map forward, so no browser needs a reset.
                Declining the cutoff or NFC confirmation cancels the whole save; a reload drops unsaved edits.
Next:           PR 2: Akun and Line move into Setelan.

---

## 2026-12-11 · console · Refused grading number format shows in red (PR #287)
Changed:        console.html `pratinjauFormat`: a refused format or device code in the Kartu NFC preview reads
                "Tidak bisa disimpan:" (`nfcFormatDitolak`) plus the worded code, red and bold (`#set-nfc-contoh.salah`,
                `--danger-fg`, warning sign), and only the blamed field gets `aria-invalid` (red border); a failed request
                stays plain and blames no field. Owner's request after trying v1.33.0 on the demo. rules.md 41, MANUAL 2.39
                (PDF rebuilt), konsol-autograde skill.
Validated:      pytest tests/unit → 6025 passed, 28 skipped; ruff check src/ tests/ → All checks passed;
                browser hub developer + kartu NFC (chromium) → 4 passed.
Not validated:  Firefox locally (launch crashes on this Mac; CI runs it).
Risks:          screen only; no data or API change.
Next:           release as v1.33.1 once merged.

## 2026-12-10 · nfc · Gradis-shaped grading number, yearly counter (PR #285)
Changed:        `domain/format_grading.py`: a format needs the year (no longer day and month); new
                `periode_urut` = the working day with the full date, else the year; the length check
                assumes 6 counter digits for a yearly counter. `_nomor_bebas` keys `nfc_urut` by that
                period (same table, no schema change). Hub help and `format_tanpa_tanggal` text (id/en),
                rule 41, MANUAL 2.38, overview. `22{YY}02{NNNNNN}` now draws `222602000001`, `...002`.
Validated:      ruff clean; unit 6025 passed, 28 skipped; e2e 428 passed, 20 skipped; integration 196
                passed; browser: see the PR.
Not validated:  card writing and the export file untouched (wait for K22/K23).
Decisions:      no schema 8: day keys and year keys never meet in `nfc_urut`; rolling back below this
                build with a year-only format saved needs the format set back first (rule 41).
                Browser test review: the hub preview said "first number today" for a yearly
                counter; the preview now answers `{contoh, periode}` and words it "this year"
                (`nfcContohTahun`); new browser test `TestNomorBentukGradis` (hub format, two trips).
Next:           Gradis `grading.db` tables (`tbtrm` + `tbtrc`) as a pure mapping, sawit TODO N5.

## 2026-12-07 · console · Demo on one screen, trip order guard, Panduan demo, line columns (PR #283)
Changed:        Grading view: a demo strip above the line cards (SPB field, Simulasi timbangan 1 klien, Tempel
                kartu, Simulasi timbangan 2 klien, Panduan demo), shown on a demo console with Demo manual on
                and the `nfc` flow; Setelan > Mode Developer > Demo keeps only Demo manual, Reset demo and a
                pointer. New `POST /api/console/dev/demo/weighbridge-1` (Support) refuses `demo_trip_berjalan`
                409 while that SPB's trip runs (`GradingKartu.kartu_baru(tolak_trip_berjalan=True)`,
                `domain/kartu_nfc.trip_terbuka`); the Kartu NFC tab's Trip baru is unchanged. "Panduan demo"
                modal: five steps, each naming its demo button by the button's own KAMUS key. "Di line
                sekarang" is one column per line (green truck with Lepas, yellow with icon and flow hint, red
                exactly when the line card is red), the unloading queue moved under the columns. Docs: rules 42
                and 43, CLAUDE.md index, backend-overview, MANUAL 2.37 + PDF, skill konsol-autograde, demo runbook,
                commands.
Validated:      unit + e2e + integration 6634 passed, 48 skipped, 3 errors (`tests/e2e/test_manual_pdf.py`: local
                Chrome exits 2 on teardown, environment); ruff clean; Chromium: demo_manual 2, alur_truk +
                konsol_rapi 7, alur_truk + demo_hidup + penugasan 18 passed; screenshots at 1366 x 768 checked by eye.
Not validated:  Firefox locally (CI runs it). PDF built with Chrome's exit code ignored (Chrome on this Mac
                crashes on teardown after writing the PDF; 45 pages, cover text checked).
Decisions:      the strip also needs Demo manual (without it the browser simulation hides the server's lines,
                so a tap would not show); red column = the card's own red state, not `plc.reachable` (the demo
                has no line container, so every column would be red); short per-flow hints in the columns
                ("Tempelkan kartu NFC (tap 1)") instead of the card's full sentence; the new route is Support,
                like every other demo route.
Next:           try the strip on demo-autograde.smagri.id after the next tag.

## 2026-12-07 · tests · Demo hidup counter test read its baseline before the clock move took effect (PR #282)
Changed:        `tests/browser/test_browser_demo_hidup.py::_saat_truk_bongkar` runs one `refresh()` after
                `clock.set_system_time`, so every read comes from a draw at the moved time.
Validated:      before: `TZ=UTC pytest tests/browser/test_browser_demo_hidup.py --browser chromium` 1 failed
                (03:39 UTC, clock moved back to 03:06); after: 4 passed, and with the header clock file 6 passed.
                Probe: main's first draw after sign-in was unsimulated (302), staging's simulated (11812, since
                #280 awaits `aktifkanDemo`), later counts at the moved time about 11163.
Not validated:  Firefox locally (CI runs it).
Decisions:      test-only fix: the console is right to count fewer bunches at an earlier time of day.
Next:           none.

## 2026-12-07 · console · Settings sub-tabs, one save, loading veil, empty line hint (PR #280)
Changed:        Setelan has no accordion left: a tab with several sections shows a second row of sub-tabs
                (`.bagian-sub`), one section at a time, the pick per tab kept in `localStorage` `bagianSetelan`.
                Mode Developer = one row Mode dev (dev + dummy scale) | Kartu NFC | FTP | Alur truk | Demo
                (demo only; the old Produksi / Demo row is gone). One Simpan for Grading, Kamera and Mode
                Developer: `bagianBerubah()` sends only the parts that changed to the existing endpoints, resends
                the line settings when nothing changed, never sends a part whose load failed; one toast; a
                refused value opens its section; NFC flow still asks first. Danger Zone always open. Loading veil
                `#tirai-muat` while Demo manual reloads and while a dummy/reader/flow save is applied (15 s
                ceiling). Yellow line card says why under the camera, per flow (`pitaLineKosong`). Demo buttons
                renamed for the 4 taps. `nfc` also hides `#sinkron-erp`, `#pita-dummy` and the Penugasan line and
                Scanner QR setting tabs, falling back to Grading. Rules 42 and 43, CLAUDE.md index, skills
                konsol-autograde + panduan-autograde, MANUAL 2.36 + PDF (44 pages), demo runbook, backend-overview.
Validated:      ruff clean; unit + e2e + integration 6620 passed, 48 skipped, then the 2 script-block failures
                fixed (veil check moved into the one `<script>`) and rerun 38 passed; browser Chromium 229 passed,
                5 failed: 4 from the new tests (reopening the tab reloads the form; `pilih_bagian` added), rerun
                12 passed; the 100 ms timer test failed under load as in PR #278 and passes alone.
Not validated:  Firefox locally (CI runs it); looks on a real kiosk at 1366 px; the demo droplet after deploy.
Decisions:      one Simpan for the whole Setelan tab, not per section (the brief's "per top tab" read as the
                shared form Grading + Kamera + Mode Developer, which already shared one button); Penugasan
                merged into one section; the veil is a full-screen cover, not a per-card skeleton.
Next:           check the Demo manual veil on the demo droplet after the release.

## 2026-12-05 · console · Demo photos, line state colours, truck flow switch (PR #278)
Changed:        Rule 43 (new): "Alur truk" switch `autoerp` | `nfc` (`domain/alur_truk.py`, `services/alur_truk.py`,
                sync_state `setelan_alur_truk`, `GET/POST /api/console/dev/truck-flow` + `/use-default`, Support,
                WARNING per change, `alur_truk` in `/state`); default `nfc` when the reader in force (without the
                demo's forced dummy) is on. `nfc` hides through `body[data-alur]` CSS only: Truk + Timbangan tabs,
                Timbangan sekarang card, unloading queue, QR field (scan listening off too), truck picker +
                Tugaskan in the line card menu; open Truk/Timbangan tab falls back to Grading. Line card border:
                green truck, yellow none, red OFFLINE / AI dead / frames stopped (theme vars `--tepi-*`,
                `data-truk` patched every poll, `frame-berhenti` now toggled live). Demo manual keeps the demo
                frames in the camera boxes (`aktifkanDemo(on, manual)`, `gilirFrameDemo`) and its bunch rows get
                `/demo/frame-N.webp` from the server (`_with_foto`, DEMO_MODE only, frame of the bunch's class).
                MANUAL 2.35 + PDFs rebuilt (MANUAL.pdf 52 to 44 pages, plc-mc-handoff.pdf 13 to 9).
                Follow-up: Mode Developer split into Produksi / Demo tabs (`#dev-sub`, demo console only,
                pick kept in `hubDev`); header clock no longer jiggles (`font:` had reset `tabular-nums`).
Validated:      ruff clean; unit 5992 tests 0 failed (28 skipped); e2e + integration 644 tests 0 failed
                (20 skipped); browser Chromium 232 tests, 1 race in the new photo assert fixed, the 100 ms timer
                test failed under load and passes alone, rerun 7 passed.
Not validated:  browser Firefox locally (Playwright Firefox stopped launching after a macOS update, CI
                runs it); looks on a real kiosk at 1366 px; the demo droplet after deploy.
Decisions:      demo default stays `autoerp` (its screen simulates trucks; writes there are 403 anyway);
                with `nfc` the top row keeps two cards that share the width (auto-fit grid, no gap).
Next:           try `nfc` on the client trial PC once the reader is set.

## 2026-12-03 · console · Developer hub, grading number format, Demo manual (branch feat/developer-hub-demo-manual, no PR yet)
Changed:        Rule 42 (new) and rule 41 extended. Setelan > Mode Developer is one hub: Produksi (Mode dev,
                Timbangan dummy, Kartu NFC + FTP from the screen, value source shown per field, FTP password
                write-only, every save logged) and Demo (DEMO_MODE only, 404 elsewhere). Grading number
                format template (`domain/format_grading.py`, tokens {ALAT} {YYYY} {YY} {MM} {DD} {YYMMDD}
                {YYYYMMDD} {N...}, full date + counter required, max 32 chars, live preview; default keeps
                AG01-YYMMDD-NNN; refused while an open trip's truck is still on a line). Demo manual: per-browser switch stops the
                simulation; stand-in line client (demo only, SPB trucks only); Kirim 10 janjang per line
                through the real ingest; Timbangan 1 / Tap kartu / Timbangan 2; scoped Reset demo plus a
                daily automatic reset (`workers/demo_reset_worker.py`). Signed-in accounts only; anonymous
                writes stay 403 `mode_demo`. Review fixes (2026-12-04): every issued grading number kept in
                `nfc_nomor_terbit` (schema 7, never wiped) and skipped at tap 2, so two formats can never
                issue the same number and an IntegrityError never becomes a 500 (`nomor_grading_habis` 409);
                length checked with a counter of at least 4 digits; a new device code applies to new trips
                only (`nfc_gradings.device`, one file per code and day, old files never renamed); orphan
                sweep covers every code; a failed FTP start after a save answers `applied: false`; per-field
                Pakai bawaan PC (`/dev/nfc-settings/use-env`). Two screen races fixed: the format preview
                timer after sign-out, and a login reloading a tab the user opened meanwhile (it overwrote
                typed Setelan values; it made existing browser tests flaky). Second review (2026-12-04): a
                trip left open on no line after `nomor_grading_habis` no longer blocks the format change that
                unsticks its card; pre-schema-7 closed trips get the code in force at start; Reset demo
                awaits the sends and runs under the card + assignment locks, raises off DEMO_MODE (also
                `hapus_transaksi_demo`); shutdown awaits the sends; the daily reset day is kept in
                `sync_state`; store reads and `ganti_awalan` moved off the event loop. Branch review
                (2026-12-04): an FTP port another program holds answers `applied: false`; the reader cannot be
                switched off while a trip is on a line; the format length is checked with an 8-character
                device code; format literals upper case only; a form field equal to the value in force is not
                checked (a bad `.env` FTP_USER/FTP_PORT no longer blocks every save); an FTP port inside the
                passive range is refused; `nomor_grading_habis` still runs `isi_line_otomatis`; a demo send
                cancel awaits its ingest thread, sends are refused during a reset and capped at 100 between
                resets; demo dummy cards capped at 200. Docs audit (2026-12-05): the manual PDF contents
                test normalises pypdf's "9 . Peta" before searching (pre-existing on staging too).
                Docs: rules, CLAUDE.md, overview (schema 7, `nfc_nomor_terbit`, DemoResetWorker),
                backend-overview (DEMO_MODE exception, env rows: screen beats `.env`, new 400/409 codes),
                commands, README, `.env.example`, MANUAL 2.34 + PDF, skills konsol-autograde and
                panduan-autograde, runbook konsol-demo-droplet, deploy/demo/docker-compose.yml comment.
Validated:      ruff check src/ tests/ scripts/smoke_image.py → All checks passed; unit/e2e/integration
                6542 passed, 48 skipped (one timing test flaky under load, passes alone); browser chromium +
                firefox 434 passed, 11 failed, all 11 in test_browser_gerbang/batal_datang during a run that
                crossed midnight (gate code untouched here); those two files rerun: 54 passed.
Not validated:  the droplet demo console (not deployed); two visitors in Demo manual at once (documented as
                shared state).
Decisions:      Reset demo is scoped (demo bunches, SPB trucks, NFC trips, dummy cards) instead of the
                Danger Zone wipe: a full wipe would erase the seeded history nightly and refuses with no line
                answering. FTP passive ports, bind and masquerade stay `.env` only. The number format has no
                env var. FTP password is stored in plain text in console.db (as `.env` already is).
Next:           open the PR to staging with the NFC branch, then deploy the demo and try Demo manual there.

## 2026-12-02 · console · Grading by NFC card + daily SQLite file over FTP, client trial (branch feat/nfc-spb-grading, no PR yet)
Changed:        Rule 41, all off by default (`NFC_READER=off`). Tap 1 of a truck's card reads the SPB and
                puts `SPB-<number>` on the lines through the auto-assignment step; tap 2 (not within 5 s)
                releases them, draws `AG01-YYMMDD-NNN` and writes it to the card (dummy file for now).
                Counts live from `nfc_assignments` + `_KOLOM_REKAP`. One SQLite file per working day in
                `state/ekspor_grading/` (placeholder table `grading`), served read-only by pyftpdlib
                (`FTP_*`). Operator tab Kartu NFC. Schema 6. New dependency pyftpdlib==2.2.0.
                FTP status on the tab (`up`/`off`/`no_password`/`down`, L7); a taken FTP port is logged
                and no longer stops the console from starting. Independent review fixes: one export
                writer at a time (two threads published an empty file), unchanged rows not rewritten,
                a wiped day's file removed, grading sequence in `nfc_urut` (kept by the Danger Zone, so
                a number on a card is never drawn twice), tap 1 under `_kunci_penugasan` with a per-line
                recheck and the accepted assignment id, SPB truck = busy for automatic assignment, tap 2
                relinks before release, open SPBs from an earlier day stay on the tab, SPB shown as the
                plate, `FTP_BIND` (new env var, 9 compose lines), pyftpdlib INFO silenced, stale tab dimmed.
                K13 + K14 (user 2026-12-02): one `nfc_gradings` row per trip (`id`, at most one open per
                SPB); the grading number the card holds decides the trip, so a returning SPB is graded
                again once the first weighbridge empties the card (a failed card write is re-written on
                the next blank tap within 2 h, `JENDELA_TULIS_ULANG_DETIK`); a closed grading belongs to the working
                day of tap 2 (number and file). Dummy "Trip baru" button stands for that weighbridge
                (`POST /api/console/nfc/dummy-cards/clear`). Final independent review (2026-12-03, no
                data-loss or security finding) fixed: SPB shown as the plate in Rekap, the bunch list
                and History too; a clock stepped back no longer blocks tap 2; tap 2 refills the lines
                from the unloading queue; tab query reads two indexes instead of scanning; a failed
                daily file shows on the tab (`berkas_gagal`); files of wiped days removed by the worker;
                dummy card list capped at 50; Update now mid tap 1 and a wipe mid tap 2 handled; the
                History plate filter finds an SPB truck by its SPB number.
                Docs: rules 25, 36, 41, CLAUDE.md index 40 + 41, backend-overview, overview, commands,
                MANUAL 2.32 (+ PDF), README, .env.example, skills konsol-autograde, compose-host-pabrik,
                panduan-autograde.
Validated:      pytest tests/unit → 5809 passed, 28 skipped (after the final review fixes); ruff → All checks passed; e2e + integration →
                1 failed (test_manual_pdf contents page, "9. Peta Repositori dan Dokumen"; fails the same
                on a clean origin/staging checkout, skipped in CI). MANUAL.pdf rebuilt (51 pages);
                browser chromium + firefox full run → 225 passed (an earlier run had 1 order-flaky
                failure, timbangan dummy, that passes alone). Local run without hardware (real console on
                :8130, fresh state, line calls stubbed in process, bunches through the real ingest lane,
                FTP pull): 18 checks passed, incl. the same SPB returning for a second trip
                (AG01-261202-003); the downloaded SQLite has 3 rows equal to the screen.
Not validated:  a real NFC reader and card (spec unknown, K1); the client's SQLite format (K5) and grading
                number format (K4); FTP from RSP over the mill LAN; the Docker image build with pyftpdlib.
Decisions:      user 2026-12-02: follow every client request as their Gradis flow works; build with dummies
                before asking the client; AutoGrade is the FTP server (client); Timbangan tab and AutoERP
                sending stay as they are; one row per trip, card decides (K13); tap 2's day (K14).
Not stored:     the card's chip UID: nothing reads it until the real reader; a nullable column later.
Trap:           schema 6 changed shape before any release (`nfc_gradings.id`, `nfc_assignments.grading_id`);
                a dev `console.db` made by this branch before K13 keeps the old tables (`CREATE ... IF NOT
                EXISTS`) and its NFC queries fail. Use a fresh state folder; no released DB has them.
Next:           PR to staging; client answers K1-K14 (`sawit/docs/PERTANYAAN-TERBUKA.md` §4); then the
                pcsc reader and the real table format.

## 2026-10-15 · licence · Record which key signs AutoGrade licences (docs)
Changed:        README "Which signing key": active key is license_ed25519_v2 (fingerprint f0910dda56b359bc), the
                pair of LICENSE_PUBLIC_KEY_BAKED; v1 (86d78969238a5cad) unused by AutoERP; kid label "v1" is cosmetic.
                Stale comment in core/config.py fixed (private key is in AutoERP, not "the cloud API"). No behaviour change.
Validated:      ruff check src/palmgrade/core/config.py → All checks passed; fingerprints from the user's server check
Not validated:  test suite not run (comment-only code change)
Decisions:      kid label stays "v1"; manager.py only checks header kid == payload kid
Next:           autoerp PR #81 holds the copies of the private key and the fingerprint commands

## 2026-10-15 · factory · v1.28.0 installed on PC Sawit, training photos ON in priority mode (release PR #272)
Changed:        Docs only. v1.28.0 (released 2026-10-14) installed on the factory PC ("PC Sawit", older docs say
                "Lampung") with `autograde use v1.28.0`. Training photos ON: `.env` has `TRAINING_INBOX_BUCKET=autograde-training`,
                keys of token `autograde-pc-sawit` (Object Read & Write on that bucket),
                `TRAINING_INBOX_ENDPOINT=https://<account>.r2.cloudflarestorage.com`, `TRAINING_INBOX_SEND=priority`
                (first week, then `all`). The six `TRAINING_INBOX_*` lines were added by hand to the console `environment:`
                block of the host `/opt/palmgrade/autograde/docker-compose.prod.yml` (backup `.bak-2026-10-14`).
                The factory console container is `autograde-console-1`, not `palmgrade_console`;
                `compose-host-pabrik` skill commands fixed to match.
Validated:      Status > Training photos shows "0 pending, 0 failed" on PC Sawit (reported by the user). No package
                queued yet: every bunch since enabling was Ripe/Unripe at about 0.92 confidence, which `priority`
                does not send (it sends manual rejects, confidence < 0.60, JK, TP).
Not validated:  a real priority photo reaching R2; the video outage test (cable pulled during an upload).
Next:           Wait for the first priority photo, then switch `TRAINING_INBOX_SEND=all` after a week.

## 2026-10-14 · console + line · Support HEAD requests for uptime monitoring (PR #270)
Changed:        New `core/head_request.py` (`HeadAsGetMiddleware`) installed in `console_main.py`
                and `main.py`: HEAD is served through the GET route, same status and headers, no
                body; a streaming answer is stopped after its headers. GET, POST and auth unchanged.
                Cause: UptimeRobot free checks `demo-autograde.smagri.id` with HEAD and got 405.
                Tests `tests/unit/test_head_request.py` (8). Doc: `docs/backend-overview.md`.
Validated:      pytest unit+e2e+integration → 6186 passed, 48 skipped; ruff → All checks passed;
                local console on :8177: `curl -I /health` 200, `curl -I /console` 200,
                `curl -I /` 307 to /console (same as GET), POST /health 405.
Not validated:  the line app over real HTTP (needs torch); covered by the stream unit test.
Next:           release, then point UptimeRobot at `/health` or keep `/` (it follows the 307).

## 2026-10-13 · training · Clean grading photos to the nexio inbox (PR pending, branch feat/training-inbox)
Changed:        The console queues each bunch's `clean/` photo plus a JSON manifest
                (`autograde-training-sample/v1`, `domain/training_sample.py`, fixtures shared with nexio)
                in its own `state/training_outbox.db` at ingest (first arrival only), and
                `TrainingUploadWorker` PUTs photo then manifest to R2 bucket `autograde-training`
                (`v1/<machine_id>/<UTC day>/<event_id>.webp|.json`). Lines now send `tp_bounding_box`
                and `model_file` on the event. Six `TRAINING_INBOX_*` settings (both compose console
                blocks, demo kit blank, `.env.example`); off unless bucket, endpoint and both keys are set.
                New support sub-tab Status → Foto training; Danger Zone empties the queue. Rule 40 added,
                rules 7 and 25 amended; MANUAL 2.31 + PDF (49 pages); README, overview, backend-overview,
                skills compose-host-pabrik, konsol-autograde, panduan-autograde, spek-pc-pabrik.
Validated:      ruff check src/ tests/ → All checks passed!
                pytest tests/unit → 5681 passed, 28 skipped
                pytest tests/e2e → 428 passed, 20 skipped (AutoERP services and docker images not set)
                pytest tests/integration → 196 passed (4 new: real WebP from CaptureRepository → ingest →
                outbox → worker → in-memory bucket, and → local S3 on 127.0.0.1 through the real
                `_build_training` wiring; 403 → kunci_ditolak, closed port → tak_terjangkau)
                browser chromium → 1 failed, 220 passed; the failure passed alone on --lf (flaky, name lost
                in truncated output); browser firefox (two halves) → 125 passed + 96 passed
Not validated:  Never run against a live container, the real `autograde-training` bucket or a real R2 token; no
                factory PC. The nexio import side is its own PR.
Risks:          Never run against a live container, the real bucket or a real R2 token. The token is Object
                Read & Write scoped to `autograde-training` only (R2 has no write-only object token). Rows that already
                failed keep their backoff (up to 1 hour) even after `autograde restart`. The sawit PR
                (feat/video-to-nexio-inbox) must merge first or together: docs here name its runbook.
Decisions:      Own outbox file (a dead inbox never holds AutoERP or visit manifests). pending = pending
                rows only. Unknown machine id not queued. Bucket set without keys = off + one WARNING.
                `APP_VERSION=unknown` sends null. Up to one picked batch (20) may still upload after a
                Danger Zone wipe (rule 25).
Next:           Factory PC: add the six `TRAINING_INBOX_*` lines to the host compose `console:` block and
                the values to `.env`, `autograde restart`, then watch Status → Foto training.

## 2026-10-13 · console · Demo: simulated trucks, weighbridge and Rekap; demo is read-only (PR #268)
Changed:        In DEMO_MODE the screen now simulates truck visits computed from the clock (pure
                functions kunjunganDemo/keadaanDemo, no storage): a truck every 10 to 20 minutes from
                the seeded trucks arrives, weighs in, queues, unloads on every line (automatic
                assignment), weighs out and leaves. The truck card and the unloading queue, the
                Weighbridge board and table (gambarTimbangan split out of muatTimbangan), today's
                tally, Rekap per truck for today, and the line counters all come from that one model,
                so they agree; the camera tick runs only while a truck unloads. The server is
                read-only in DEMO_MODE: a router-wide dependency (tolak_tulis_saat_demo) answers 403
                `mode_demo` to every /api/console write except login, logout and session renew, and the
                screen words it; the four routers console_main mounts beside it carry the same guard.
                Odometer digits fade at the edges only while they roll (an animation with no fill,
                so the factory scale tile at rest is unchanged) and the scale rolls in 0.45 s.
                Final review fixes: Rekap summary equal in every view (Per hari's today row includes
                the trucks), the demo day starts at factory midnight (zonaPabrik), trucks in plate
                order (a pulled truck does not reshuffle them), Lepas stops at the first mode_demo
                refusal (one toast), unit tests on a fixed date.
Validated:      pytest tests/unit tests/e2e tests/integration → exit 0, 6213 passed, 48 skipped.
                Browser: Chromium 221/221; Firefox 218/221 in the full run, the 3 failures in
                test_browser_scan_otomatis.py passed alone (3/3) and the whole file passed (20/20).
                ruff check src/ tests/ → All checks passed. Screenshots by eye (Grading, Weighbridge,
                Rekap) on a harness console with DEMO_MODE=1.
Not validated:  Not on the droplet yet: needs a release.
Next:           Release, then check demo-autograde.smagri.id.

## 2026-10-10 · docs · README rewritten in English (PR #267)
Changed:        README.md rewritten in English for an engineer opening the repo: what it is, system
                context, line and console flow, grading rules, quick start (Mac and Linux),
                configuration, make targets, operator console, demo data, camera sources, HTTP API,
                evidence and upload, per-truck R2 detail, licence guard, testing, release and
                deployment, contributing, documentation map. 843 mixed-language lines became 624.
                Stale facts fixed: licence tokens are issued in AutoERP (not "the cloud API"),
                captures.smagri.id is behind a password gate (not "public"), the hard-coded
                /home/nexio video mount is gone (sources come from media.env), camera selection
                names CAMERA_SERIAL and MEDIA_FILE. Long rationale stays in docs/ and is linked.
Validated:      test_doc_links.py, test_dokumen_tanpa_em_dash.py → pass; every path and test file the
                README names exists; make targets checked against the Makefile; package pins
                against requirements-ci.txt; PLC coil map against docs/plc-mc-handoff.md.
Not validated:  Rendering on GitHub (badges, alert blocks) not seen.
Next:           None.

## 2026-10-10 · ci · deploy-demo passes the secrets on (PR #266)
Changed:        deploy.yml job deploy-demo gets `secrets: inherit`. On the v1.27.0 tag the called job ran
                in environment `demo` and still read all four DEMO_SSH_* as empty (ssh printed its usage,
                exit 255): a reusable workflow only sees the secrets its caller hands over, environment
                secrets included. This reverses the "no secrets: inherit" decision of PR #264. The
                images were not affected; the demo was upgraded with Run workflow on demo-deploy.yml
                from main (run 37980888231: "OK: the demo runs v1.27.0.").
Validated:      pytest test_demo_image_workflow.py test_ci_gerbang_rilis.py test_rilis_lewat_smoke.py
                tests/integration/test_alur_rilis_integrasi.py → all pass (the new assertion failed first).
                demo-autograde.smagri.id/health → v1.27.0; /demo/frames.json → 200 (DEMO_MODE on).
Not validated:  The automatic path is proven only on the next tag.
Next:           Watch deploy-demo on the next tag.

## 2026-10-09 · ci · The demo console upgrades itself after every release (PR #264)
Changed:        New workflow demo-deploy.yml (workflow_call + Run workflow for rollback), called by
                deploy.yml as job deploy-demo once BOTH the factory promote and the demo image are
                done (final review: a version whose factory image failed never reaches the demo). It SSHes to the droplet as `deploy`
                with a key whose authorized_keys line forces deploy/demo/demo-autograde-ci.sh: only
                `status` or `upgrade vX.Y.Z` (anything else exit 2), one deploy at a time (flock,
                exit 75), lock in /opt/autograde-demo opened for append (background security review
                flagged a /tmp path). Secrets in the GitHub environment `demo` (tags v* and main);
                host key pinned, never StrictHostKeyChecking=no; never `latest`.
                Docs: droplet runbook (Upgrade otomatis + one-time setup), rules.md, README,
                CLAUDE.md, .env.example.
Validated:      bash deploy/demo/demo-autograde-ci.test.sh → passed 15, failed 0 (flock case skipped on
                macOS, runs on CI Ubuntu). pytest unit+e2e+integration → 6178 passed, 48 skipped.
Not validated:  The workflow has never run: needs the one-time setup (key, authorized_keys, environment
                `demo`) and a tag. actionlint not installed.
Decisions:      No `secrets: inherit`: environment secrets reach the called job through
                `environment: demo`.
Next:           One-time setup on the droplet and in GitHub, then the next tag.

## 2026-10-09 · console · Live demo console: DEMO_MODE simulates lines and the scale (PR #263)
Changed:        New setting DEMO_MODE (default off), forwarded only by deploy/demo/docker-compose.yml.
                The console refuses to boot with it while PLC_ENABLED, PLC_HOST, SCALE_PLC_HOST or
                SCALE_PLC_REGISTER is set. /api/console/state carries demo_mode; console.html then
                runs a browser-only simulation on top of the seeded data: camera boxes cycle five
                bundled photos (src/palmgrade/static/demo/, boxes drawn by draw_boxes at the Lampung
                style, rebuilt with scripts/buat-frame-demo.py), counters tick, simulated rows lead
                page 1 of Grading (no filter only), the card photo strip follows, and the scale tile
                rises, settles at 21,640 kg and falls (16 s lap). Nothing is written or sent; a
                reload starts over. GET /demo/<name> serves the photos, 404 when demo mode is off.
                Docs: droplet runbook (Mode demo hidup), README, backend-overview, overview, CLAUDE.md,
                skills konsol-autograde and compose-host-pabrik.
Validated:      pytest tests/unit tests/e2e tests/integration → exit 0, 6171 passed, 48 skipped.
                ruff check src/ tests/ → All checks passed. tests/cek_skrip_konsol.py → OK.
                tests/browser/test_browser_demo_hidup.py → 2 passed in Chromium and Firefox (and
                fails with DEMO_MODE=0). Screenshots at 1440 and 1920, light and dark, by eye.
Not validated:  Not on the droplet yet: needs a release, the kit compose copied again (the droplet copy
                does not forward DEMO_MODE), then DEMO_MODE=1 in /opt/autograde-demo/.env.
Decisions:      /demo/<name> is public (stock photos, 404 on any factory console). DEMO_MODE is read
                per request through console_deps.get_demo_mode, uncached, so tests cannot leak it.
                A frames.json refusal leaves the demo off (final review).
Next:           PR 2 of the plan: auto-deploy the demo after every tag.

## 2026-10-08 · vision · Detection boxes and FPS drawn like the console design (PR #261)
Changed:        Owner report on v1.26.1 at Lampung: the boxes and the FPS on the line video did not look
                like the console mockup. Cause: both are burned into the picture by the line (OpenCV),
                not drawn by console.html, and the new-console spec left them alone ("The FPS text stays
                where it is"). Now draw_boxes draws rounded boxes (jari_kotak) in the mockup palette
                (COLOR_PASS #71d99c, COLOR_FAIL #ed747f, COLOR_TP #f6c763; colour still follows the
                verdict) with the class name as a filled pill in the box colour and near-black text
                (pil_label, text at 0.75 of FONT_SCALE so the label keeps about its old height).
                The FPS is pipeline.draw_fps: a 55% black pill top-right with light "15 fps" text
                (pil_fps); posisi_fps is gone. The saved evidence photo gets the same boxes and labels
                (same draw_boxes), no FPS. Manual v2.30, konsol-autograde skill.
Validated:      ruff check src/ tests/ scripts/smoke_image.py → All checks passed.
                pytest tests/unit tests/e2e tests/integration → exit 0, 6135 passed, 48 skipped.
                Rendered a Lampung photo at BORDER_THICKNESS 8 / FONT_SCALE 2.5 / FONT_THICKNESS 5 on the
                861x720 stream and the 1224x1024 photo: rounded boxes, filled pills, fps pill top-right.
Not validated:  Not seen on the Lampung PC yet (needs a release). Browser suite not run locally: no
                console.html change, CI runs it.
Next:           Release, then check the line video and a photo popup at Lampung.

## 2026-10-08 · console · Lampung v1.26.0 polish: scan popup, header, Rekap, button icons (PR #259)
Changed:        Owner feedback after testing v1.26.0 at Lampung. Scan popup #scan-popup: solid background
                (the see-through one vanished over the camera video), colour and step number from
                data-langkah, the same as the Timbangan board columns (datang grey, timbang isi yellow,
                timbang kosong blue, keluar green, failure red), plate drawn as a plate; teksPopupScan
                returns langkah. Header: no date under the title (#hari-kerja gone), the line is company
                then version and licence in the same type (no longer monospace); pills, clock chip, layout
                picker and round buttons share --tinggi-kepala 48 px. Rekap filter: two rows
                (.riwayat-baris: period with the 31-day note; Line, Plat, Hasil with Tampilkan / Unduh CSV /
                Impor CSV on the right). Every action button carries data-ikon, an icon drawn as a CSS mask
                (list written by scripts/ikon_tombol.py, survives the language switch, spinner takes its
                place while busy); one size --tinggi-tombol 44 px and --lebar-tombol 9.5rem minimum (table
                cells, queue and truck card free; queue icons hidden below 1600 px; in-field Lihat buttons
                without icon). Reject and Piston keep one width and one line at 1680 px (tighter padding,
                hint, Reject .9rem). More menu: picker on its own row, Tugaskan / Lepas share the next.
                Log: level as a coloured chip (.log-tingkat, ERROR red, WARNING yellow). Auto-release toasts
                remember what they announced per tab (sessionStorage), so the reload after Update now no
                longer pushes the "installed" toast out of TOAST_MAKS (also failing on clean staging in
                test_browser_pembaruan after test_browser_penugasan, Firefox).
Validated:      .venv/bin/ruff check . → All checks passed; pytest tests/unit tests/e2e tests/integration →
                6128 passed, 48 skipped; pytest tests/browser --browser chromium --browser firefox → 424 passed.
                New tests: tests/unit/test_console_html_ikon_tombol.py, tests/browser/test_browser_tampilan_lampung.py.
                By eye on the local demo (scripts/demo-konsol) at 1366, 1680, 1920 and 390 px, light and
                dark: every view, popup per step, more menu, modal, Danger Zone, Line and Setelan sub-tabs.
Not validated:  Not yet on the Lampung PC (Firefox kiosk at 1680 px); needs a release tag.
Next:           Release, then check the popup over live video and the Rekap row on the Lampung kiosk.

## 2026-10-08 · console · New look: split sign-in, Timbangan and the other views (PR #257)
Changed:        Sign-in (#gerbang, spec §5.4): split screen, dark hero with a Lampung camera still (JPEG 54 KB as
                a CSS data URI, scripts/tanam_foto_masuk.py, assets/masuk/masuk.jpg), one detection box, three
                facts; form with account chips (initials, name, email, aria-pressed via tandaiOperator, two to a
                row, own scroll), labels, note, ID / EN buttons reusing #bahasa; hero gone below 900 px. Timbangan
                (§5.3): title row with two tiles (#tot-neto, #tot-tiket), step arrows in a 24 px gap, forms as
                cards. Other views (§5.5): brand-blue selection (sub-tabs, Rekap quick ranges), inner boxes with a
                hairline, plates in tables as plate chips (chipPlat), Rekap summary JK violet; undefined tokens
                --r, --aksen, --kartu fixed (Setelan fields were square). Review #256 minors: hidden rail out of
                the Tab order, truck card and queue buttons 44 px and wrapping at 1366 px, Esc closes the more
                menu, no row flash on a filter change, grading filter tests no longer fail after the penugasan
                tests. Bug from #256 found by CI: the load/error listeners on #lines took the photo strip
                too (a square thumbnail replaced the camera shape; a strip error could read as a cut
                camera); now only `.feed` images. Owner feedback 2026-10-08: sign-in headline and photo centred;
                Penugasan line checkboxes centred on their word; Timbangan board (four columns, Datang /
                Bongkar / Timbang kosong / Selesai, card buttons reuse the table flows) above the table,
                which stays (owner chose to keep it; reverses spec §9 Q3); step strip dropped; sign-in English
                for a new browser, email-only chips, photo turning Ripe/Unripe; one Save on Developer Mode;
                Settings as stacked collapsible sections; the line writes its FPS text top-right (the card's
                name chip covers top-left). No endpoint, payload or rule change.
Validated:      ruff check . → All checks passed. pytest tests/unit → 5454 passed, 28 skipped; tests/e2e + tests/integration →
                618 passed, 20 skipped. Browser chromium →
                204 passed; firefox → 204 passed. Final review (fable): 0 critical, 2 important fixed with tests
                (photo squashed at 960x1080, many accounts pushed Masuk below 768 px). Screenshots light/dark at
                1366, 1440, 1920 from the local demo (sawit/scripts/demo-konsol).
Not validated:  Lampung kiosk Firefox; real cameras and a real PLC scale (demo used video lines and a simulated
                scale); a mill with many synced AutoERP accounts at the gate (tested with 9 fake accounts).
Decisions:      No logo and no live numbers on the sign-in (owner removed the logo 2026-10-07; a still is not
                data). Akun buttons keep their equal width (operator request 2026-09-29). Table plates reuse
                the .plat chip component.
Next:           Owner looks at the screenshots and the demo, then merge to staging. Deferred minors: focus after
                Esc, nowrap assertion for table plates, KAMUS key for the gate's language label, token radii on
                the gate.

## 2026-10-07 · console · New look: fonts, tokens, left rail, Grading in one screen (PR 2+3)
Changed:        console.html restyle and re-layout (spec sawit/docs/superpowers/specs/2026-10-07-autograde-konsol-baru-design.md
                §4, §5.1, §5.2). Embedded fonts (scripts/tanam_font.py, assets/fonts, OFL); tokens --merek, class colours
                (JK violet), contrast 6:1 tested; left rail #tabs with hide button (#menu-samping, kept per browser); header
                with view title, work date, company, AutoERP / Cloud Photo pills, clock; ribbons under it; #tally = day card,
                live scale card (rolling digits tulisBerat, 24-reading trace, hint per server state), truck card (per-truck
                Lepas, queue inside); line cards with photo strip (4 per line), counts + class bar, more menu (truck picker,
                Tugaskan, Lepas, order); camera box sized to fit one screen; results table title. Neto of the day moved to
                Timbangan. No endpoint or payload change. Stacked on #254 (merged into the branch); also fixes #254's
                tests/e2e/test_display_overlay_render.py (expected 1280x720, skipped in CI without torch).
Validated:      ruff check . → All checks passed. pytest tests --ignore=tests/browser → 5959 passed, 48 skipped.
                make test-browser (chromium + firefox) → 344 passed on the final branch (owner feedback included:
                AutoGrade title, one-row header, account at the rail foot, summary cards aligned with the lines).
                Screenshots light/dark at 1366x768, 1440x900, 1920x1080 and 390 px (no sideways scroll) from a local demo.
Not validated:  Lampung kiosk Firefox (version unknown; no new container query or color-mix was added). Real cameras and a
                real PLC scale (demo used a video line and a simulated scale reading).
Risks:          Operators lose the tabs under the cameras: views now hide the cameras off Grading. PLC pill from the spec
                not built: the line status has no PLC connection field (review finding). Three extra small /history
                requests every 2 s while Grading is open. grading_saring truck-filter test is order sensitive (warning
                toasts from penugasan tests cover the list when run right after them).
Next:           owner looks at the demo, then PR to staging after #254 merges; PR 4 (Masuk screen).

## 2026-10-07 · vision + console · Camera picture keeps its own ratio, never cropped or stretched (PR #254)
Changed:        DisplayWorker fits each frame inside STREAM_WIDTH x STREAM_HEIGHT with its own
                ratio (domain/skala_tampilan.ukuran_muat: 1224x1024 → 861x720, 640x480 → 960x720,
                16:9 unchanged) instead of forcing 1280x720 (the Lampung picture was ~1.49x too
                wide). ROI and capture line stay stored in settings space and are mapped per axis
                when drawn (draw_roi skala_setelan, garis_berskala); detection untouched. Console
                .feed takes the ratio of the first frame (rasioFeed), object-fit contain,
                max-height 72vh. Setelan hints and MANUAL 2.25: ROI and line numbers are a 1280 x
                720 scale over the whole picture, not video pixels. First PR of the new console
                (spec sawit/docs/superpowers/specs/2026-10-07-autograde-konsol-baru-design.md §6).
Validated:      pytest tests/unit → 5267 passed, 28 skipped; ruff → All checks passed; e2e
                test_garis_pemicu_render (cv2 + torch, local) → 16 passed, new tests fail without
                the mapping; browser chromium + firefox → 330 passed, 2 flaky in the full run
                (both green 3/3 isolated reruns); new feed browser tests fail on the old console.
                Final review (opus): no critical; hints and tiny-line rounding fixed with tests.
Not validated:  real Hikrobot cameras; capture line and ROI position at Lampung after upgrade.
Decisions:      Owner 2026-10-07: camera and media never cropped or stretched; JK violet; new
                browsers stay light; Timbangan board not built.
Next:           Merge #254, then PR 2 of the new console (tokens, embedded fonts, components).
                At Lampung: screenshot capture line/ROI before upgrading, compare after.
## 2026-10-07 · console · Final review fixes for Update now and the scan popup (PR #255)
Changed:        Update now refuses with 409 `pembaruan_lepas_gagal` before releasing anything when a
                line holding a truck is already unreadable in the last status poll, names the lines
                released before a mid-way failure (`params.dilepas`, screen key
                `pembaruanSudahDilepas`), and maps any unexpected release error to the same 409.
                Weight popup: Space+N / P+N are the shortcuts there too and never type a digit; a tap
                on the popup keeps its box focused. Key catcher: a late scanner Enter after 3+ keys in
                1.5 s is held back with "Scan tidak terbaca", and a fast run starting under 1 s after a
                stray key is a failed read (no partial plate). Curtain timeout toast names the version
                shown; `#pita-dummy` radius `--r-sm`. Docs: rules 38 and 39, MANUAL (+ PDF),
                backend-overview, skills scanner-qr and konsol-autograde.
Validated:      pytest tests/unit → 5320 passed, 28 skipped; tests/e2e → 424 passed, 20 skipped;
                tests/integration → 192 passed; make test-browser chromium → 184 passed; firefox →
                184 passed (first run each); ruff → All checks passed.
Not validated:  the new scan timing rules with the real Cashcow scanner; Update now pre-check on the
                factory PC.
Next:           PR to staging.

## 2026-10-07 · console · Update now releases trucks, dummy scale, scan from any tab (PR #255)
Changed:        Dummy scale: support switch in Settings > Mode Developer (`/api/console/dev/timbangan-dummy`,
                `sync_state` key `setelan_timbangan_dummy`); scans save 30,000 kg (isi) / 10,000 kg
                (kosong) with `dummy: true`, still sent to AutoERP, orange band `#pita-dummy` on every
                tab (5e00a96f, b8bf4915). Update now: install route moved to
                `routes/console_pembaruan.py`, releases every assigned truck first, 409
                `pembaruan_lepas_gagal` when a line does not answer; screen confirms with trucks and
                lines, full-screen curtain `#tirai-pembaruan` until the reload, success toast only on the
                watcher's ok verdict, 25 min marker (4f47838e, e8458bfc, a36c0f50, d5ffd132). Scan:
                key catcher `tangkapScan` on every tab, popup `#scan-popup` (4 s / 8 s), weight popup
                with a field when the scale is not ready (2348723b, 530613a7, 1893509d, ade49a4c,
                d56880cd: a fast hand-typed weight is never taken for a scan). Docs: rules 20, 21, 38,
                39, CLAUDE.md index, coding-standard F12, backend-overview, MANUAL 2.25 (+ PDF),
                skills scanner-qr and konsol-autograde; dead KAMUS keys `scanKetikBruto` and
                `scanKetikTara` removed.
Validated:      pytest tests/unit → 5305 passed, 28 skipped; tests/e2e → 424 passed, 20 skipped;
                tests/integration → 192 passed; make test-browser chromium → 182 passed; firefox →
                182 passed on the 4th full run (3 earlier runs each had 1 failure under heavy
                machine load, a different test or the same one that passes alone: test_browser_timbangan
                twice, test_browser_sesi_geser once); ruff → All checks passed; MANUAL.pdf rebuilt
                (47 pages).
Not validated:  with the real scanner and at Lampung; the docs-sweep agent (the controller runs it).
Risks:          the scan key catcher is tuned to 100 ms / 500 ms; a slower scanner shows "Scan tidak
                terbaca" and needs a look at the scanner's inter-character delay.
Next:           Final review, push, PR to staging, release, then one visit at Lampung with the scanner
                from a non-Timbangan tab and with Update now while a truck is on a line.

## 2026-10-06 · console · Answer the "Catat?" question by scanning again (PR #252)
Changed:        While the repeat-scan question is open, a capture keydown listener takes the
                scanner's keys: the same QR again answers Catat, from 2 s after the question
                opened (a double read must not answer its own question); another QR answers
                Batal; Esc still cancels. Text of the question says so. MANUAL 2.24, rule 20,
                skills konsol-autograde and scanner-qr.
Validated:      browser konfirmasi + scan_otomatis + scanner_qr + gerbang + tengah_malam, chromium
                + firefox → 86 passed; tests/unit/test_console_html.py → passed; ruff → All
                checks passed; MANUAL.pdf rebuilt (47 pages).
Not validated:  with the real scanner (only typed by Playwright).
Next:           Release with #251; test one visit at Lampung with the scanner only.

## 2026-10-06 · console · One scan field that records the truck's next step (PR #251)
Changed:        The four QR fields on the Timbangan tab became one field `#scan-otomatis` that
                keeps the focus. POST /api/console/scan/auto decides the step from the truck's
                state (domain/gerbang.putuskan_langkah): open ticket = weigh-out (two = refused),
                tared and weighed out < 2 h ago = leave, waiting arrival = weigh-in, else arrival.
                Weight from the live scale when fit (stable, or the same kg for 2 s between reads,
                >= 1,000 kg), else the bruto box or tara bar opens. A scan < 3 min after the
                truck's previous step asks first; the screen drops the same QR within 2 s. Toast
                names step, plate, kg and supplier. Line card picker follows auto-assignment.
                Rules 20, 37, 39, MANUAL 2.23 (PDF 47 pages), backend-overview, skills.
Validated:      pytest tests/unit tests/e2e tests/integration → exit 0; ruff → All checks passed;
                browser suite chromium + firefox → 2 failed of the full run, both outside this
                change: slip (passed alone) and data_segar timer test, which also fails 2 of 3 on
                origin/staging on this laptop (a 100 ms timing bound); the scan tests 70/70 in
                both browsers.
Not validated:  a real stable reading from the PLC (register still unknown, X1); the scanner on
                the Linux factory PC; a real truck at Lampung.
Decisions:      final review fixes: a late scan (> 2 h after weigh-out) is a new visit, not a
                made-up Keluar on the old ticket (rule 37); the 2 s hold is measured between
                reads, so one read and a stalled link is not "held"; English path `scan/auto` (B2).
                Old routes /api/console/scan and /scan/keluar stay but the screen no longer uses them.
Next:           Release, install at Lampung, scan one full visit; fill SCALE_PLC_* when Pak Ocit answers.

## 2026-10-06 · docs · Skill for the truck QR scanner (PR #250)
Changed:        New skill `scanner-qr` (mirrored in `.agents/skills/`) from the user's notes on the
                CASHCOW HC-4208DB: USB ids, connection modes, lights and beeps, manual-barcode
                settings, how the console receives a scan. Row in CLAUDE.md §6 and MANUAL §10.
Validated:      test_doc_links + test_dokumen_tanpa_em_dash → 0 failed; MANUAL.pdf rebuilt (46 pages).
Not validated:  Whether the scanner sends Enter after a scan (the console needs it); the 2.4G
                dongle on the Linux factory PC. The dongle types nothing on macOS (user test).
Next:           Scan into a text editor and check the cursor moves to a new line.

## 2026-10-06 · console · Live weighbridge weight from the PLC, rule 39 (PR #248)
Changed:        Data timbangan tile = live weight read by the console from a PLC word register
                (MC Protocol, own port 1028), state word Stabil/Bergerak/putus/error/Belum
                tersambung; today's net moved to the small line. SCALE_PLC_* env vars, route
                GET /api/console/scale/live, McProtocolPlcClient.read_words/read_bits. Display
                only, never fills a ticket.
Validated:      pytest tests/unit → 5201 passed, 28 skipped; ruff → All checks passed;
                browser suite (chromium + firefox) → 319 passed, 1 failed (grading_saring photo
                click timeout, firefox), passed when rerun alone; test_browser_timbangan_live 4/4.
Not validated:  no real PLC (register unknown); not tried in a container.
Decisions:      every open question to Pak Ocit (sawit PERTANYAAN-TERBUKA X1) is an .env value,
                so the factory turns it on without a release; 32 bit = low word first (DINT).
Risks:          host compose console block needs 9 lines by hand to turn it on; word order to
                confirm against GX Works2.
Next:           fill SCALE_PLC_* when Pak Ocit answers; decide whether the live weight may fill
                a ticket.

## 2026-10-06 · console · Scanner QR switch (PR #249)
Changed:        Support turns on the four QR scan fields of the Timbangan tab with a new Settings
                sub-tab Scanner QR (default off, so a PC without a scanner looks as before; plate
                picker and row buttons stay). Key `setelan_scanner_qr` in sync_state (survives
                Danger Zone), `GET/POST /api/console/dev/scanner-qr` (support, plain def, WARNING
                with who), `/api/console/state` carries `scanner_qr`; `tampilkanKolomScan` in
                `refresh()` writes `hidden` only on a change, `=== true` so an older server reads
                off; Save goes through `refresh()` so a stale poll cannot flip it back. Old scan
                browser tests now turn the switch on (`scanner_nyala`, `setel_scanner`) instead of
                un-hiding by JS, which the poll now undoes. Bought for it: Cashcow HC-4208DB (USB
                2.4G receiver, types the plate plus Enter).
                Settings sub-tab grid 7 -> 8 columns so Danger Zone stays on the same row (user
                2026-10-06), pinned by a unit test and a browser test at 1280/1600/1920 px.
Validated:      unit + e2e + integration 5752 passed / 48 skipped / 0 failed, ruff clean;
                make test-browser 322 passed (Chromium + Firefox). First full browser run had 2
                unrelated-looking failures, one of them caused by this branch (poll re-hid a field
                an old test un-hid by JS, fixed); rerun 322/322. After the review fix: the scanner,
                Setelan and gerbang browser files 68 passed. Final review (fresh reviewer): no
                Critical; PROGRESS entry and the save flicker fixed.
Not validated:  The real scanner on the Lampung PC (needs a release, the scanner arrives later).
                Linux keyboard layout for the scanner (must be US English).
Decisions:      User 2026-10-05: a switch in Settings, support only, default off. Own sub-tab
                because Settings has sub-tabs since 2026-10-05. Deferred: a half-typed scan stays
                in a field the switch hides; layout with the switch on is not pinned by a test
                (passes today; at 1280 px the Timbang isi button wraps to a second row); rule 21
                still says "Ketujuh /api/console/dev/*".
Next:           Merge to staging, release, install on the Lampung PC, plug in the scanner, turn
                the switch on, scan a printed card and a phone screen.
## 2026-10-06 · console · Setelan Kamera: Refresh button, spacing, reason text inset (PR #247)
Changed:        The Setelan Kamera button reads **Segarkan** / **Refresh** (was Baca ulang / Read again), and
                the "camera not answering" sentence names the same verb. 16 px under the button, and the
                reason on an unreadable line's card gets the card's own inset instead of touching its border
                (user screenshot 2026-10-06). `docs/MANUAL.md` follows the label.
Validated:      ruff → All checks passed!; unit → 5134 passed, 28 skipped; browser
                `test_browser_setelan_kamera.py` Chromium + Firefox → 2 passed; screenshot of the panel checked by eye.
Not validated:  Factory PC (needs a release).
Next:           Release with #244.

## 2026-10-05 · console · Working day cutoff set by support (batch 5.11) (PR #246)
Changed:        Support sets when the working day starts (Settings, new sub-tab Hari kerja, any hour
                in the factory zone shown next to the field, default 00:00 = old behaviour; after
                12:00 the Save asks first with a short example, user 2026-10-05). `work_date` = date of `timestamp - cutoff`,
                computed only in `services/hari_kerja.py` (ingest, weighing, gate scans, "Hari
                ini"); stored rows never move (rule 10). `GET/POST /api/console/dev/shift`,
                `/api/console/state` carries `cutoff_shift`, the Rekap tab says "Hari kerja dipotong
                jam HH:MM" when not midnight. State route moved to `routes/console_keadaan.py`
                (console.py 999 -> 972 lines). Review fixes: Impor CSV reads its own export under a
                cutoff, gate windows keep a day of slack, a cutoff raised at night keeps the truck on
                the Timbangan table, every change logged with old, new and who. From the user's test: the
                Rekap title names one working day once ("Hari kerja Sen, 5 Okt 2026") with "(dipotong
                jam 05:00 Asia/Jakarta)"; the operator's 2 s poll broke on the zone label (Settings is
                not in the page for an operator) and was fixed before merge.
Validated:      unit 5072 passed / 28 skipped, e2e 412 passed / 20 skipped, integration 191 passed,
                ruff clean, cek_skrip_konsol OK (all on 582e3644). make test-browser 312 passed,
                2 failed in Firefox (test_browser_gerbang, test_browser_setelan, unrelated); both
                files rerun twice in Chromium and Firefox: 62 passed each time.
Not validated:  On the factory PC (needs a release). Not tried with a real night shift.
Decisions:      User 2026-10-05: option A, support only, new rows only, no end-of-shift summary.
                Accepted: AutoERP dates tickets from the local date of `time_in`, so for trucks
                weighed between 00:00 and the cutoff the console day and the AutoERP date differ;
                totals do not change.
Next:           Release with the next tag; support sets the real cutoff at Lampung.

## 2026-10-05 · vision + console · Camera settings phase 1, read only (PR #245)
Changed:        Tab Line gets a fifth choice **Setelan Kamera** (support): one card per line with the values
                the Hikrobot camera uses now (exposure, gain, black level, white balance, frame rate, exposure
                auto, gain auto), each with the camera's own range; a refused node reads "tidak didukung kamera
                ini". Line route `GET /internal/camera/settings` queues the read on `state.perintah_kamera`
                (`workers/perintah_kamera.py`), which the capture thread runs between two grabs under
                `state.lock` (rule 3); the route waits up to 2 s, a command it gave up on is skipped. 409
                `kamera_tanpa_setelan` for video/photo/webcam, 503 `kamera_tidak_menjawab` for a disconnected
                camera or one that refuses every node. Console `GET /api/console/dev/camera-settings` gathers
                the three lines. New env var `CAMERA_SETELAN_DIR` (empty = off): at each connect
                `<dir>/<line_code>.mfs` wins over `CAMERA_FEATURE_FILE`, the baseline (spec §3.1).
Validated:      ruff → All checks passed!; unit + e2e + integration → 5646 passed, 48 skipped (after the
                review fix); browser Chromium + Firefox → 300 passed in 566 s, no flaky (before the fix,
                which touches only the line route the browser suite fakes).
Not validated:  Against a real camera (needs Lampung; the fake camera answers with the phase 0 values).
                CI on the PR. Five Line buttons between 600 and 800 px not checked by eye.
Decisions:      Line choice bar split into five equal columns (`repeat(5)`), not left at four as the plan
                said: four columns would wrap 4 + 1. Final review (one Important fixed): every node refused
                = camera not answering (503), not "supports nothing".
Next:           Phase 2 (apply, Simpan, Kembalikan ke baku, compose mount + `CAMERA_SETELAN_DIR`). Carry the
                deferred review minors: old-line wording on this card, catch-all to 503, float/int fallback
                per node, "Sumber setelan" from the file loaded at connect, log a late command's exception.
## 2026-10-05 · console · Outlined Log filters, tooltip component, step cards, Record Video width (PR #243)
Changed:        Log filters are outlined only (All `--fg`, WARNING `--warn`, ERROR `--rej`), the
                chosen one at full opacity with a doubled outline, no tick. New tooltip component:
                `data-t-tip="<KAMUS key>"`, text set by `terapkanBahasa` into `data-tip`, drawn by
                `[data-tip]:is(:hover, :focus-visible)::after` only while shown; on the four top-bar
                buttons (`tipSegarkan`, `tipBahasa`, `tipTema`, `tipKeluar`), replacing the native
                title on Refresh. Weighbridge step cards: tinted in their stage colour, icon tile
                from 1280 px, round arrow chip between cards. Panel content lost its second
                `var(--pad)` indent (Record Video note/table/footer, Accounts, Log Discord line,
                Manifest note, PLC confirm); the Record Video settings card sits 16 px below the
                table with a styled heading (its summary style had gone with the accordion CSS).
Validated:      `pytest tests --ignore=tests/browser --deselect tests/unit/test_doc_links.py` → 5647
                passed, 0 failed; ruff clean; full browser suite (both browsers) found the hidden
                tooltip widening a 390 px page (`test_the_four_steps_never_scroll_sideways`), fixed
                by drawing it only on hover; then `test_browser_gerbang.py`, `test_browser_status.py`,
                `test_browser_semua_halaman.py` in Chromium + Firefox → all passed. Screenshots of Log,
                tooltips, Weighbridge (1600 and 1100 px), Record Video, Accounts, Manifest checked in
                id/en and light/dark. `docs/MANUAL.pdf` rebuilt.
Not validated:  The full browser suite after the tooltip fix (left to CI). Factory PC.
Next:           Release v1.25.0 (#244).

## 2026-10-05 · console · Status in sub-tabs, flat Settings card, tab-style sub-tabs, Log colours (PR #243)
Changed:        Status is five sub-tabs (Versi & pembaruan, Diagnostik, Antrean line ke konsol, Antrean
                ERP, Manifest R2), the Settings pattern (`SUB_STATUS`, `terapkanSubStatus`, remembered
                as `subStatus`); all five still load when the tab opens. Every sub-tab bar (Settings,
                Line, Status, Recap views) is one `.sub-tab` component: as wide as the main tab bar
                (`.line-sub-bar` lost its second `var(--pad)`), drawn as tabs with an accent underline.
                Settings: the open part is one card; groups and named blocks draw no box (a block is a
                heading on a rule). Log filters keep their colour when chosen: All white, WARNING
                yellow, ERROR red; the chosen one gets a dark ring and a tick.
Validated:      `pytest tests --ignore=tests/browser --deselect tests/unit/test_doc_links.py` → 5648
                passed, 25 skipped; `ruff check src/ tests/` → clean; browser suite Chromium + Firefox
                → all passed except one Firefox slip in `test_browser_grading_saring` (an "auto-released"
                toast from an earlier test covered the photo), which passed on its own run in both
                browsers; new tests: Status sub-tabs + remembered on reload, every sub-tab bar as wide
                as `#tabs`, Log filter colours, Status sections on a 1024 px screen. Screenshots of
                Settings, Line, Status (all five), Log, Recap in Indonesian and English, plus dark theme,
                looked at. `docs/MANUAL.pdf` rebuilt (45 pages).
Not validated:  On the factory PC (needs a release).
Next:           Same as below: release v1.25.0 (#244).

## 2026-10-05 · console · Settings in sub-tabs, automatic assignment on by default (PR #243)
Changed:        Settings is six sub-tabs (the Line tab's component): Grading, Kamera & Conveyor, Mode
                Developer, Penugasan line, Slip grading, Danger Zone; one part at a time, the last one
                remembered. The three parts saved by one Simpan share `#setform-utama`. The label text
                size moved into Kamera & Conveyor, block "Conveyor & tampilan" (user: no own sub-tab).
                "Line yang dipakai" is one block with its checkboxes in a row (its heading used to sit
                in the middle column, the checkboxes in the right one). Automatic line assignment is ON
                on every line for a console that never saved it (rule 36; it was off, decision D13);
                a stored row that cannot be read reads as off.
Validated:      unit, e2e, integration, ruff; browser suite in Chromium 155 passed; screenshots of
                Grading, Kamera & Conveyor and Penugasan line looked at.
Not validated:  On the factory PC (needs a release).
Decisions:      Tabs rather than the accordion (user, "coba pake tab dulu"). Assignment tests that
                start from "off" now save off explicitly; the browser session console saves off once.
Next:           Release v1.25.0 (#244). At Lampung, check the switch after the install: if it was never
                saved there, trucks go on the lines at weigh-in from that moment.

## 2026-10-05 · console · Detection box: the PC's default is shown, one button goes back to it (PR #243)
Changed:        Settings, Camera & Conveyor, detection area box: the box each line uses while the
                console sets none (`ROI_*` in the lines' `.env`) is now shown, as the placeholder of the
                four inputs and in one sentence ("Bawaan PC ini: Kiri 100, ..."). New button **Kembalikan
                ke bawaan** (`button.bahaya`) empties the four inputs; Save then sends `null`, so every
                line goes back to its own box. The console asks the lines (`GET /api/console/dev/roi-bawaan`,
                `services/roi_bawaan.py`, all three side by side, first answer wins); a line's
                `GET /internal/setelan` now carries `roi_env`. New router module (`routes/console.py` is
                at its size limit).
Validated:      unit, integration (real `LineClient` against three line apps: one down, one refusing the
                key, one answering), browser `test_browser_setelan.py` in Chromium and Firefox (8 passed),
                full suites and ruff (see PR).
Not validated:  On the factory PC (needs a release). A line on an image before this change answers
                without `roi_env`, so the sentence says the default is not known until the lines update.
Decisions:      "Default" = the box the lines already use when nothing is set, read from the lines, not a
                new constant: Lampung keeps 100/100/1180/620 from its `.env`, and nothing changes on a
                PC until someone saves. Reset only empties the inputs; Save applies it, like every field.
Next:           Release with the label size (#242).

## 2026-10-05 · console + vision · Label text size on the line video, set from Settings (PR #242)
Changed:        New Settings group **Tampilan video** with `#set-ukuran-label`: the size of the class label
                (Ripe, Unripe, JK, TP) above each box on the line video, in percent, 25 to 400, default
                100. Saved with the grading settings (`ukuran_label` in `domain/setelan_grading`), sent to
                every line (`LineClient.kirim_setelan`), pulled again at line start, applied on the next
                frame (`RuntimeState.ukuran_label_override` -> `DisplayWorker` -> `draw_boxes(ukuran_label=)`,
                `domain/skala_tampilan.gaya_label`: text, its stroke and gap only, not the box). Display
                only: saved photos and detection ignore it. The line's `/internal/setelan` now answers 400
                (not 500) for a refused value.
Validated:      unit, e2e and integration suites, ruff, browser `test_browser_setelan.py` in Chromium and
                Firefox (6 passed); real pixels: 200 % draws the label about twice as tall, box unmoved.
Not validated:  On the factory PC (needs a release).
Decisions:      Percent of the current drawing, not pixels: 100 keeps every PC as it is today, and one
                value works for every camera size. Video only, so evidence photos stay comparable.
Next:           User picks the size at Lampung after the next release.

## 2026-10-05 · docs · The camera frame at Lampung is 1224x1024, not 2448x2048 (PR #241)
Changed:        Rule 1b, the save queue sizing, the capture line trap (`CLAUDE.md`, `docs/overview.md`,
                `docs/rules.md`), `docs/MANUAL.md`, `docs/backend-overview.md` and code comments now
                say what reaches a line: 1224x1024 (binning 2x2 in `config/camera/hikrobot.mfs`), with
                2448x2048 only for the sensor or when binning is off. Benchmarks default to 1224x1024
                (`bench_display.py` also keeps 2448x2048 and 1280x720; `bench_simpan_foto.py --ukuran`).
Validated:      newest capture on the Lampung PC read with cv2: `(1024, 1224, 3)`. unit 4822 passed, ruff clean.
                No behaviour change: every scale already reads the frame's own size.
Not validated:  `docs/MANUAL.pdf` not rebuilt (it already lags `MANUAL.md`).
Next:           None.

## 2026-10-05 · console · Printable grading slip per truck behind a support switch (batch 5.9) (PR #239)
Changed:        Server: `domain/slip_grading.py` (`susun_slip`, `rasio_ripe_persen`),
                `services/slip_grading.py` (`SlipGrading`: switch in `sync_state` `setelan_slip_cetak` (kept by the Danger Zone wipes), off by
                default; slip refused 403 `slip_mati` while off, 404 `slip_tidak_ada`), new
                `routes/console_slip.py` (`GET /api/console/slip`, `GET/POST /api/console/dev/slip`),
                `/api/console/state` carries `slip_cetak`, two new error codes. Screen: Print button
                on Rekap truck rows while on, `htmlSlip` into `#slip-cetak`, `@media print` mode
                `body[data-cetak="slip"]` beside the existing QR card print, switch in Settings.
Validated:      see the PR (unit, e2e, integration, browser in both browsers, ruff, script check).
                7 mutations, each turned its test red. Screenshot of the slip in print mode.
                Docs sweep for the whole batch: `docs/MANUAL.pdf` rebuilt from MANUAL 2.15 (45
                pages, `tests/e2e/test_manual_pdf.py` passed); README and the `panduan-autograde` and
                `konsol-autograde` skills no longer say "sesi 12 jam" or "20 grading terakhir".
Not validated:  A real printer and paper size. Nothing on the factory PC.
Decisions:      The server refuses the slip while the switch is off (rule 21: hiding the button is
                tidiness). The rate is the verdict share like the Rekap tab and the piston. The
                slip prints from the Rekap tab (any day in its range), not from the Grading tab.
Next:           5.11 shift cutoff: design only, draft PR.

## 2026-10-05 · console · Grading filter by line and truck, small photos in tables (batch 5.10, 5.12) (PR #234)
Changed:        Server: every grading and history row carries `thumb_url` (the 400 px copy in
                `thumb/` that the line already writes and uploads), from `_with_foto` in the new
                `services/tampilan_baris.py`. The row-view helpers moved there from
                `console_service.py`, which had reached 1,010 lines. Screen: `#grading-line` and
                `#grading-truk` above the Grading table (dropdown component with search), sent as
                `line_code` / `truck_id`, page one on every change, kept by the 2 s poll. The Grading
                and History tables draw `selFoto`: small copy in the table, full size only in the
                dialog, one fallback to the full photo when the small one fails to load.
Validated:      see the PR (unit, e2e, integration, browser in both browsers, ruff, script check).
                7 mutations, each turned its test red.
Not validated:  Thumbnails on the factory PC or from R2 (the browser test answers `/history` itself).
Decisions:      A photo older than the bbox/clean/thumb layout has no small copy: the table shows the
                full one (rare, old days only) rather than no picture. The filter is not remembered
                across reloads, like the page number.
Next:           PR 5, printable grading slip (5.9).

## 2026-10-05 · console · Sliding session with a warning 15 minutes before the end (batch 5.7) (PR #233)
Changed:        Server: `AuthService.renew` + `ConsoleStore.extend_session` slide a live session to
                12 h from now (never an ended one, never for a switched-off operator); new route
                `POST /api/console/session/renew` (`routes/console_sesi.py`) answers `{sisa_detik}`
                and sends the cookie again; login and `/me` carry `sisa_detik`. Screen: a touch or
                a key marks activity (`tandaiAktif`), a 1 s watch (`pantauSesi`) renews at most every
                5 minutes, and at once inside the last 15 minutes, when the yellow ribbon
                (`#pita-sesi`, Perpanjang button) shows. At zero the screen asks `/me` before the gate
                comes down. Rule 19 rewritten (`docs/rules.md`, `CLAUDE.md` index line).
Validated:      see the PR (unit, e2e, integration, browser in both browsers, ruff, script check).
                10 mutations, each turned its test red.
Not validated:  A real 12-hour idle on the factory PC; the end was moved on the page and on a test
                clock. A touch screen (pointerdown covers touch in both browsers, not tried on
                the kiosk).
Decisions:      Polls never renew (otherwise a kiosk left alone never signs out). No absolute cap:
                a screen in use stays signed in for as long as it is used; the plan asked for a
                sliding session and named no cap. Seconds left, not a clock time, so a browser
                clock that is off does not move the end.
Next:           PR 4, Grading filter and thumbnails (5.10, 5.12).

## 2026-10-05 · console · One dropdown everywhere: type to filter, trucks on site first (batch 5.6) (PR #232)
Changed:        `static/console.html`: a list with 8 rows or more gets a search field while it is
                open (`pasangCari`, `saringPilih`, `cocokCari`, `hasilSaring`); arrows walk only the
                rows left, Enter in the field takes the first, a letter typed on a row goes to the
                field. Rows can be shown but not pickable (`mati`, `judul`). The three pickers that
                were replaced whole (`outerHTML`: plat-datang, plat-timbang, riwayat-line) are
                refilled in place (`isiUlangPilih`). The eight native `<select>` (Role, Arah conveyor,
                Berkas x3, Model x3) are the same component; read through `dataset.nilai`, set
                through `aturPilih`, event `pilih`. The card truck list puts trucks on site first
                in their own section. Server: `GET /api/console/trucks` carries `di_lokasi`.
Validated:      see the PR (unit, e2e, integration, browser in both browsers, ruff, script check).
                14 mutations, each turned its test red.
Not validated:  Sumber Kamera and Model Deteksi with real media and model files (the browser
                harness has none; the option building is covered by unit tests only). A touch
                screen. Nothing on the factory PC.
Decisions:      "On site" = weighed in and not yet weighed out (open ticket inside the 12 h visit
                window), decided by the server, the same rule as the unloading queue. Not applied
                to the scan 1 picker: a truck already on site is not arriving. An open list is
                left alone until it closes (kept from PR #229) rather than updated under the finger.
                Search only from 8 rows: Rows per page and Layout stay as they were.
Next:           PR 3, sliding session (5.7).

## 2026-10-04 · console · Fresh data without a manual refresh, taps never lost (batch 5.3, 5.4, 5.8, 6.4) (PR #229)
Changed:        `static/console.html`: the 2 s poll takes a turn (`kunciAntre`), a timer tick that
                lands while a pull is in flight is dropped (`detakRefresh`, `sekaliJalan` for the
                truck and weighbridge polls), every request has a time limit
                (`AbortSignal.timeout`, 10 s reads, 60 s writes). A line card is updated through
                `perbaruiKartu`, each part only when its markup changed (`tulisKalauBeda`): truck
                line, Lepas, piston button and ribbon; the Grading table and its page numbers too.
                The Tugaskan list of a card that is already on screen takes new trucks
                (`isiUlangPilih`), never while it is open. Cards are drawn again when the set of
                lines changes. The page reloads itself when the console version changes, not under
                an open dialog, a busy button or a typed field. Header: "Diperbarui HH:MM:SS";
                after 3 failed polls it turns red and numbers, cards and tables go grey. One Refresh
                button. A language flip reloads the open tab (Akun, Log, Status kept the old words).
                Server: `/api/console/state` no longer carries `recent` (20 rows queried every 2 s
                and never drawn), `/console` is sent with `Cache-Control: no-cache`.
Validated:      see the PR (unit, e2e, integration, browser in both browsers, ruff, script check).
                14 mutations, each turned its test red.
Not validated:  A real `autograde pull` on a kiosk (the reload was tested by changing `versi` in the
                poll answer). Nothing on the factory PC.
Decisions:      The stale state greys numbers and tables, not the camera picture: the picture comes
                from the line and is still live when the console is down. Setelan and Line are not
                reloaded on a language flip: they are forms, and a reload would throw away what
                support is typing. "Rekap is not redrawn on a language flip" in the audit was
                already fixed (`gambarUlangRiwayat`); the tabs that still had it were Akun, Log, Status.
Next:           PR 2, the dropdown component (5.6).

## 2026-10-05 · release · Images carry their own fingerprint list (PR #240)
Changed:        `scripts/tulis_sidik_image.py` writes `/app/.sidik-image.json` (sha256 of every file in
                `/app/src`, `/app/config`, `/app/scripts`, `/entrypoint.sh`) as the last Dockerfile step.
                The release smoke (`scripts/smoke_image.py`) gains a `sidik` check: an image whose files
                do not match its list gets no release tag. Pairs with the factory launcher check
                (`periksa_image`, sawit workspace), which reads the list before installing.
Validated:      unit tests for the script, the Dockerfile order and the smoke check; real image: a
                copy of `v1.24.0-cpu` built with the script passes the launcher checker ("kode aplikasi
                233 berkas, 0 beda") and `scripts/smoke_image.py` (`ok sidik`).
Not validated:  The factory image (GPU) was not built locally; the first release after merge builds it.
Next:           Install the launcher with the integrity check at Lampung, then release.

## 2026-10-05 · vision · Camera health without a temperature sensor (PR #238)
Changed:        Lampung cameras (MV-CS050-10GC, firmware V4.0.43) report `DeviceTemperature` as
                not implemented (access mode NI, checked on the camera with
                `sawit/scripts/cek-suhu-kamera.sh`). The Diagnostics card now grades what the
                camera does instead: rate held below 90 % of the camera's own target for 2 min
                (clears after 1 min normal), frames lost on the wire in the last 10 min
                (`MV_MATCH_TYPE_NET_DETECT`, yellow any, red from 5 %), disconnects in the last 24 h
                (yellow 1-2, red 3+). Rules in `domain/kesehatan_kamera.py`; the capture thread asks
                every `PANTAU_KAMERA_JEDA_DETIK` (10 s, renamed from `SUHU_JEDA_DETIK`) under the
                camera lock; `/health/detail` gains `suhu_kamera_didukung`, `fps_kamera_target`,
                `fps_kamera_turun`, `frame_hilang`, `putus_kamera`, `kamera_tingkat`. The card colours
                the rows, writes "perlu dicek" on the closed group header, and says "tidak didukung
                kamera" instead of a dash; a camera answering NI is asked once per connect. Low rate
                and lost frames log one WARNING at start and one at the end (rule 33). Rule 35,
                `backend-overview.md`, `MANUAL.md`, `camera-spec.md` §6.4 updated.
Validated:      unit 4814 passed, e2e 397, integration 176, ruff clean; browser status tests 6/6
                (chromium + firefox).
Not validated:  stream counters never read from a real camera (SDK call per the vendored wrapper,
                tested with ctypes fakes); thresholds are first guesses; `MANUAL.pdf` not rebuilt.
Next:           release, then read the card on the Lampung PC for a day and tune the thresholds.

## 2026-10-05 · console · The console page is always fetched fresh after an update (PR #236)

```
Changed:        GET /console now answers with `Cache-Control: no-cache` (routes/console.py). Before, the
                page had no cache header, so Firefox kept it on a guessed lifetime from Last-Modified.
                New test tests/unit/test_console_halaman_tanpa_cache.py; docs/backend-overview.md rows updated.
Validated:      new test red on staging ee1f442 ("assert 'no-cache' in ''"), green with the fix.
                pytest tests/unit/ → 4787 tests, 0 failures, 28 skipped.
                pytest tests/e2e/ tests/integration/ → 592 tests, 0 failures, 20 skipped.
                ruff check src/ tests/ → All checks passed!
Not validated:  Not seen in the Lampung kiosk yet; needs the next release installed there.
                Browser suite left to CI.
Decisions:      `no-cache`, not `no-store`: the browser may keep the 525 KB file but must ask the console first.
Next:           Release with the next tag, then check the Lampung kiosk shows the new page without Ctrl+Shift+R.
```

Found in Lampung on 2026-10-05: after v1.22.0 and then v1.23.0 were installed, the kiosk kept the
previous version's page. The version number was right (it comes from the API) but the Update
section and the new features were missing until Ctrl+Shift+R. The operator who presses
Pasang sekarang would not know to do that.

## 2026-10-05 · console · Shift cutoff for the working day: design only (batch 5.11) (draft PR #237)
Changed:        `docs/runbooks/2026-10-05-shift-cutoff-design.md`: the problem, every reader of
                `work_date`, three options (shift the stored date, a second column, screen only),
                the AutoERP dating risk, six open questions, the work list for option A. No code.
Validated:      `pytest tests/unit/test_doc_links.py tests/unit/test_dokumen_tanpa_em_dash.py`
                (see the PR).
Not validated:  Nothing to run: design only.
Decisions:      None yet. Parked for the user: AutoERP dates a ticket from the local date of
                `time_in`, so a console cutoff after midnight makes the console's working day and
                AutoERP's ticket date differ for trucks weighed between midnight and the cutoff.
Next:           User answers §6 of the design, then build (or not).

## 2026-10-05 · vision · Batch 6.3: display shrinks first and rests with no viewer (PR #231)
Changed:        `DisplayWorker` shrinks the frame to stream size first and draws the boxes on the
                small frame (`draw_boxes(skala=...)`, geometry in `domain/skala_tampilan.py`); the
                sensor frame is never copied or drawn on. `StreamingService` counts MJPEG viewers in
                and out; with none, nothing is rendered and `latest_frame` is set back to `None`.
                `cv2` is an argument of the worker, so it runs in the unit suite. New
                `scripts/bench_display.py`.
Validated:      unit 4650 passed, e2e 396, integration 169, ruff clean; mutations fail the tests;
                rule 4 pinned. Real pixels: every box border centre within 1 px of the old render,
                capture line and ROI box unmoved, evidence photo drawing byte-identical to staging.
                Benchmark on the MacBook (M2), ms per render of a 2448x2048 frame: 5.05 to 4.70 with
                no box, 5.38 to 4.78 with 2, 6.08 to 5.01 with 6; 0.001 with nobody watching.
Not validated:  The factory PC was not measured. The stream was not watched in a browser on a line.
Decisions:      One scale factor for the label on both axes (geometric mean): the label is a little
                taller and no longer squashed. The saving from shrinking first is small on this Mac
                (7 to 18 %); the saving that counts is the render that no longer happens for nobody.
Next:           The user looks at one line card on a real line and confirms the label reads well.

## 2026-10-05 · vision · Batch 6.2: clean photo written beside the evidence photo (PR #230)
Changed:        `CaptureWriter.write_pair` writes the `clean/` copy on a helper thread while the
                `bbox/` copy is written on the calling thread. When the `bbox/` copy fails, the
                `clean/` copy beside it is removed again and the `OSError` goes up as before (rule
                8). Format, names, folders and quality unchanged. New `scripts/bench_simpan_foto.py`.
Validated:      unit 4631 passed, e2e 390, integration 169, ruff clean; overlap test red on the old
                code, mutations fail the rule 8 tests; rule 8 checked on a real disk with the cv2
                storage. Benchmark on the MacBook (M2, cv2 5.0.0), frame 2448x2048, one bunch:
                wall 1,163 ms to 609 ms, CPU 1,173 ms to 1,176 ms (same work, two cores).
Not validated:  The factory PC was not measured, in particular a burst on three lines next to three
                detection loops. No line started.
Decisions:      Clean copy as JPEG is parked for the user: same wall time as this change, half the
                CPU (641 ms), but 55 % more disk at q65 (637 KB against 410 KB) and a new file
                extension for retention, R2 and the training upload to follow.
Next:           Run `scripts/bench_simpan_foto.py` inside a line container in Lampung.

## 2026-10-04 · vision · Batch 6.1: a frame's boxes are read once (PR #227)
Changed:        `pipelines/kotak_deteksi.baca_kotak` moves a frame's boxes to the CPU once
                (`boxes.cpu().numpy()`); the three scans and the DEBUG line of
                `FrameProcessingWorker` read that list. Before, every value was a `.item()` or
                `.tolist()` on the device (43 reads for a frame of 4 boxes). No decision changed.
                New `scripts/bench_baca_kotak.py`.
Validated:      Golden file written by the worker before the change (48 seeded conveyors, 410
                bunches, 72 stalks paired, 31 late stalks) matches after it; old reading swapped
                back in gives the same trace; mutations fail the tests. unit 4707 passed, e2e 390,
                integration 166, ruff clean. Benchmark on the MacBook (M2), microseconds per frame,
                6 boxes: CPU 312.3 to 11.6, MPS 8,631.9 to 213.4.
Not validated:  The factory PC (RTX 3060, CUDA) was not measured. No real model, no TensorRT engine,
                no line started.
Decisions:      `draw_boxes` still reads per value (once per saved bunch and per display frame); left
                for a follow-up so this PR stays on the detection loop.
Next:           Run `scripts/bench_baca_kotak.py` inside a line container in Lampung for the CUDA number.

## 2026-10-04 · console · Batch 6.5: lines read side by side, one kept HTTP client (PR #228)
Changed:        `LineStatusWorker` asks the three lines at the same time (`asyncio.gather`, one loop
                per line in `run_loop`); an answer is recorded when it arrives. An unreadable answer
                marks only that line (it used to end the status loop for good). `LineClient` and
                `ErpClient` keep one `httpx.AsyncClient` (`integrations/klien_http.KlienBersama`):
                per-call timeouts unchanged, cookies never stored, a client from another event loop
                replaced. New `scripts/bench_status_line.py`.
Validated:      unit 4639 passed, e2e 391, integration 169, ruff clean; new tests red on the old code,
                mutations fail them. Benchmark on the MacBook (M2), loopback stubs: healthy lines
                recorded 1,526.9 ms after the round started with one hanging line, now 3.2 ms; a
                round of three healthy lines 22.7 ms to 2.4 ms; building a client 6.14 ms (3 per
                second before); 50 messages to an AutoERP stub 8.07 to 1.11 ms each.
Not validated:  The factory PC and the real AutoERP (TLS) were not measured. Browser suite left to CI.
                No console or line started.
Decisions:      Each line keeps its own pace in `run_loop`, so a dead line is read every 2.5 s and
                the others every second. Cookies are not stored on the kept client, to behave as a
                client per message did.
Next:           Watch the Log tab on the factory PC after the release for any new "tidak terbaca" row.

## 2026-10-04 · console + vision · Detection area box from the console, collapsible Diagnostics (PR #225)
Changed:        The ROI box is set from Settings, Camera & Conveyor (four stream-space pixels,
                `roi_x1..roi_y2`) through the grading settings path: `domain/setelan_grading`
                (`_kotak`, `kotak_dari`), `RuntimeState.roi_override`, read by
                `FrameProcessingWorker._roi_box_for` (filter) and `draw_roi` (drawing). Camera &
                Conveyor is three named blocks (Conveyor, Capture line, Detection area box).
                Diagnostics groups are `<details>`, closed by default; an opened group is remembered in
                the browser and opened again after every 5 s redraw, and a group heading turns red
                while a row inside it carries a red mark. A box that covers none of the stream
                picture is refused at save (console) and ignored by a line (keeps `.env`).
Validated:      see PR #225 (unit, e2e, integration, browser in both browsers, ruff). Screenshots of
                Settings and Status.
Not validated:  The box on a live video stream and on real bunches. Nothing on the factory PC.
Decisions:      `null` = never set from the console = each line keeps `ROI_*` from `.env`. An older
                console or an older saved row therefore never resets a calibrated box. All zeros is a
                real value (full frame). A box with no area is refused at save (it would filter every
                bunch out with no error). One box for all lines, like `ROI_*` in `.env`.
Next:           User tests on the laptop, then release v1.23.0.

## 2026-10-04 · console + capture · Card button row, Diagnostics groups, show/hide overlays, runaway capture loop (PR #224)
Changed:        Console (`static/console.html`): the `.assign` row on a line card is a grid of four
                equal columns (truck picker two, as wide as Manual Reject below; Assign and Release /
                Force release one each), so "Force release" wraps inside its button instead of
                widening the row. Diagnostics cards are grouped (Camera and image, Machine, Data,
                Workers with the `n/m` count) with a hairline per row, and long values wrap instead of
                `…`. R2 manifest has its own heading and no longer sits against the ERP queue table.
                Two display-only switches in Settings, Camera & Conveyor: `tampil_garis` and
                `tampil_roi` (default on) ride the existing grading settings (`domain/setelan_grading`,
                `/internal/setelan`, `RuntimeState`, `DisplayWorker`, `draw_roi`); they hide the
                DRAWING of the capture line and the ROI box on all lines, detection never reads them.
                Capture: a source that never waits in `grab_frame` (`CameraSource.menunggu_frame`
                False: photo, video file) is paced at `LAJU_TANPA_SUMBER_FPS` (20) when neither the
                source nor `CAMERA_FPS` gives a rate.
Validated:      `pytest tests/unit` → 4633 passed, 1 failed (`test_doc_links`, local only: it reads the
                git-excluded `docs/superpowers/` plans on this Mac); `tests/e2e` → 390 passed, 20
                skipped; `tests/integration` → 166 passed; `make test-browser` → 221 passed, 1 failed
                once at a tab switch (`langkah.py:58`), full rerun → 222 passed; `ruff check src/ tests/`
                → All checks passed; `tests/cek_skrip_konsol.py` → OK. Playwright screenshots of the
                card row (1920 and 1366 px, id and en), the Status tab and Settings.
Not validated:  The two switches against a real video stream (no line was restarted: the user's own
                line and console were running). The pacing fix on the running Mac line (same reason).
                Nothing on the factory PC.
Decisions:      The "Camera FPS 5,624.8" on Diagnostics was not a wrong calculation. The Mac `.env` has
                `CAMERA_FPS=0` and Line 2 was a photo source, which reports no rate, so the capture
                loop ran with no pause at all (line process at 245 % CPU, detection down to 1.2 fps).
                The number was honest; the loop was the bug. Lampung is not affected (Hikrobot waits
                for each frame, `CAMERA_FPS` is 20).
                The switches are one setting for all lines, not per line: they reuse the settings
                path that already survives a line restart, and a per-card button would crowd the card.
                ROI question from the user: bunches whose centre is outside the ROI box are already
                not counted or captured (`FrameProcessingWorker`, TP excepted); their boxes are still
                drawn. The box only exists when `ROI_X1..Y2` are set.
Next:           Release v1.23.0 (staging to main, release-gate, tag), then Lampung install.

## 2026-10-04 · console · Lepas paksa for a line that does not answer (PR #223)
Changed:        On a card that holds a truck while its line's status cannot be read at all, Lepas
                becomes **Lepas paksa** (`bahaya pekat`, with a confirmation). The server decides
                (`POST /api/console/lines/{line_code}/force-release`, `services/lepas_paksa.py`,
                `domain/lepas_paksa.py`): the normal release first (3 s); a line that answers is
                released normally, a line that answers with a refusal is never forced (502), and
                only a silent line is released on the console alone, with the same bookkeeping as
                Lepas (grading link, one AutoERP message, rule 18) and one WARNING naming the account.
                A line that was only cut off hears the release again: forced releases are kept in
                `sync_state` `lepas_paksa_tertunda`, and `LineStatusWorker` hands every answered
                status to `cocokkan_lepas_paksa`; `assign_truck` holds a per-line lock so that
                re-send never overwrites a newer truck. Rule 13 (+ 36, 38), CLAUDE.md index line,
                backend-overview, MANUAL, skill konsol-autograde.
Validated:      unit 4599 passed, 28 skipped; e2e 390 passed, 20 skipped; integration 166 passed;
                browser 220 passed (chromium + firefox); ruff clean; console script parses.
Not validated:  A real dead or cut-off line at Lampung.
Decisions:      Remaining risk (rules.md 13): bunches a cut-off line grades BEFORE it answers again
                still carry the forced-off truck; the re-send closes it within about a second of the
                line answering.
Next:           Merge after PR #222, then release v1.23.0.

## 2026-10-04 · console · Reconnect button moves under "Kamera tidak tersambung" (PR #222)
Changed:        User 2026-10-04: in the card header the button was too big. It now sits in the
                camera box under "Kamera tidak tersambung" (`.feed-putus`, replacing the bare
                `.feed span`), so it shows only when there is no picture: the card is `putus`, or
                the line reports FRAME_BERHENTI (`frameBerhenti(l)` adds `.frame-berhenti`; the
                last frame stays on screen there and the browser never marks the card). The
                header container query and icon-only layout are gone. The browser fake line can
                stop sending its picture (`atur_feed(False)`).
Validated:      unit 4541, e2e 387, integration 162, browser 218, ruff clean; screenshot at 1920 px.
Next:           Merge, then release v1.23.0.

## 2026-10-04 · console · Reconnect camera button on each line card (PR #221)
Changed:        A **Sambung ulang** button (circular arrow + word, 44 px; icon only when the card
                header is narrower than 460 px) in every line card header next to ONLINE/OFFLINE,
                for every account. It asks first (`tanyaKonfirmasi`: grading on that line pauses a
                few seconds), then `POST /api/console/lines/{line}/reconnect-camera` inside
                `denganSibuk`, toast on success, refusals worded from their code
                (`kamera_tanpa_sambung_ulang` for a video or photo line, `line_tidak_menjawab`,
                `line_menolak`). The busy mark also lives in `sambungUlangBerjalan`, so a card
                redrawn mid-request stays locked. Console: `routes/console_kamera.py` +
                `services/sambung_ulang_kamera.py` (own modules: console.py and console_service.py
                sit at the 1,000-line guard), WARNING naming the account before the call. Line:
                `POST /internal/camera/reconnect` (`routes/internal_kamera.py`, no torch) only
                raises a flag on `RuntimeState` and answers 202; `FrameCaptureWorker` reconnects on
                its next turn under `state.lock`, no backoff wait, INFO on request and outcome
                (WARNING if the connect fails). The automatic reconnect now also holds `state.lock`
                and sleeps its backoff in 0.25 s slices, so a press during a 30 s backoff is served
                at once and not followed by a second reconnect. `PhotoCamera.supports_reconnect` is
                False (409 like a video). Docs: backend-overview, MANUAL v2.9, skill
                konsol-autograde, coding-standard known gaps (the silent except in the capture
                worker is gone).
Validated:      unit 4516 passed, 28 skipped; e2e 387 passed, 20 skipped; integration 162 passed;
                browser 214 passed (chromium + firefox); ruff clean; `cek_skrip_konsol.py` OK. The
                new tests also pass with torch, cv2 and ultralytics blocked (103 passed). Cards
                checked by eye in both themes, both browsers, at 1920 and 1280 px.
Not validated:  A real Hikrobot camera: no SDK on the Mac or in CI. MANUAL.pdf not regenerated.
Decisions:      Allowed while a truck is assigned (the button exists for the moment grading is
                stuck); the dialog says grading pauses. The account is logged as a WARNING on the
                console, not INFO on the line: the Log tab keeps only WARNING and ERROR.
Next:           Release, then at Lampung press Sambung ulang on one line: the card stays ONLINE or
                comes back within seconds, and `autograde logs` shows the INFO pair on that line.

## 2026-10-03 · console · One modal component; Versi & lisensi box tidied (PR #220)
Changed:        The four text dialogs (model swap, confirmation, CSV import, Versi & lisensi) share
                one component: `dialog.modal`, `.modal-isi`, `.modal-tombol` (equal-width buttons,
                48 px). Per-dialog copies of the box, backdrop and `.tools` rows are gone. In the
                Versi & lisensi box, Pasang sekarang moved from under the text into the button row
                (`tombolPasang`, green `utama`), next to Tutup (red `bahaya`, first, keeps the focus).
                The Pembaruan heading reads like a section label. Impor CSV's Tutup is red too.
                Round 2 (user 2026-10-04): the header badge "Versi X siap dipasang" became a
                full-width banner above the line cards (`#pita-pembaruan`, `pitaPembaruan()`): tap
                opens the box, × hides it for that version only (`localStorage` key
                `pembaruanDitutup`), a newer version shows it again. Impor CSV: file box 3/4,
                Periksa 1/4, full row.
                Round 3 (user 2026-10-04): language, theme and sign-out buttons carry an icon
                (`.tombol-ikon`, text in a span so a switch keeps the icon); the brand dot is a
                circle centred on AUTOGRADE; "release every truck first" under Update now is
                warn-coloured (`.pembaruan-syarat`). A camera reconnect button comes in its own PR.
                Coding standard F12 names the component.
Validated:      See the PR body for the suite counts; screenshots light, dark, 390 px, banner, import row.
Next:           Merge, then release with the camera temperature.

## 2026-10-03 · camera · Camera temperature on the Diagnostics card (PR #218)
Changed:        Each Hikrobot line reads `DeviceTemperature` every 10 s on the capture thread under
                `state.lock` (`FrameCaptureWorker._baca_suhu_kalau_waktunya`), `/health/detail`
                reports it as `suhu_kamera_c` and drops it to null once older than 60 s, and the
                support Diagnostics card shows one row "Suhu kamera" (`47,3 °C`, dash when unknown,
                no colour yet). A failed read logs one WARNING with the SDK code, then DEBUG; a raise
                never stops capture. The frame-rate WARNING now names the SDK code per node too, so
                the next Lampung log says why the cameras do not report their frame rate. The
                browser fake line answers `/health/detail`, and `tests/browser/test_browser_status.py`
                pins the row on a real console.
Validated:      unit 4470 passed, e2e 379, integration 160, browser 206 (chromium + firefox), ruff clean.
Not validated:  A real Hikrobot camera: CI and the Mac have no SDK. Lampung decides it.
Decisions:      No thresholds or colours until the datasheet and a few days of Lampung readings
                (stage 1 of the camera monitoring design, 2026-10-02).
Next:           Release, `autograde use vX.Y.Z` at Lampung, open tab Status: a number in °C on all
                three cards, or dashes plus the `DeviceTemperature` and frame-rate WARNINGs with
                their SDK codes in `autograde logs`.

## 2026-10-03 · console · Automatic assignment takes the Update now lock (PR #217)
Changed:        Manual Tugaskan went through `PembaruanService.menugaskan(line)` (rule 38), but the
                automatic paths from #214 (after a weigh-in, after Lepas, Tugaskan sekarang) did not:
                a truck weighed in during an install could be put on a line about to restart. Now
                `PenugasanOtomatis` holds an optional guard (`pakai_penjaga_pembaruan`, wired in
                `console_deps.get_console_service` with the same singleton the install route uses):
                while an install runs the truck stays queued and Tugaskan sekarang answers 409
                `pembaruan_berjalan`; otherwise every automatic assign registers per line, so an
                install that starts meanwhile sees it in flight. Found while preparing the release
                after #214 (the v1.22.0 release PR had flagged it). Rules 38 text, backend-overview.
Validated:      `pytest tests/unit tests/e2e tests/integration` → 4994 passed, 48 skipped;
                `ruff check src tests scripts` → All checks passed.
Not validated:  No browser change; browser suite runs in CI.
Risks:          A queued truck waits after the restart until the next weigh-in, Lepas or Tugaskan
                sekarang; it is not put on the lines at start-up.
Next:           Release staging to main.

## 2026-10-03 · console · Merge staging (PR #215 Update now) into the gate scan branch (PR #214)
Changed:        PR #208 merged first; PR #212 is merged through this PR (it is fully inside it), so its
                conflicts with #215 were resolved once. Rule numbers: 36 automatic assignment, 37
                gate times, 38 Update now (was 36 in #215; `CLAUDE.md`, `rules.md`, backend-overview
                and skill compose-host-pabrik follow). Two `namaLineDari` functions had landed in
                console.html (the second silently replaced the first and would have broken the
                automatic assignment toasts): ours is now `namaKartuLine`, and
                `tests/unit/test_console_html_fungsi_unik.py` fails on any duplicate top-level
                function. File caps: gate and unloading-queue routes moved to
                `routes/console_gerbang.py`, included at their old spots so the route map keeps its
                order; `assignments()` moved to the `PenugasanOtomatis` mixin. MANUAL v2.8 (+ PDF).
Validated:      See the PR body for the suite counts after this merge.
Next:           Squash-merge PR #214, close PR #212 as merged through it.

## 2026-10-03 · console · Timbangan round 4: dialog, toasts, odometer, cancel history (PR #214)
Changed:        Status badges share one width (`data-ukur` + `::after`, both languages). No native
                browser dialog anywhere: `tanyaKonfirmasi()` on one `<dialog>` (Lewati, Buka
                piston), Batal red and first-focused; coding standard F12 pinned by a unit test.
                Toasts rebuilt in the Sonner style by hand (offline, no React): stacked, expand and
                pause on hover, icons, swipe to dismiss; same API and DOM hooks. Tally numbers roll
                like an odometer on change only (`tulisAngka`, transform only, instant under reduced
                motion). A cancelled arrival is now kept (`arrivals.cancelled_at`, `cancelled_by`,
                `VERSI_SKEMA` 5) and listed in `dibatalkan` on GET weighings and in a collapsible
                "Kedatangan dibatalkan" panel; every waiting-arrival reader skips it. Follow-ups:
                the odometer rolls forward past 9 when a number rises and back when it falls; the
                panel's Oleh shows the operator's name stored at cancel time (email kept, same
                schema step 5, still unshipped); the demo seeder adds two cancelled arrivals for
                today. Docs audit fixes: rule 37 says cancelled not deleted, rule 20 names the tare
                bar, rule 11 and overview list the fourth store file, old "timbang masuk/keluar"
                words gone from README, commands and skills. `MANUAL.md` v2.7 (+ PDF), rule 37,
                backend-overview, skill, `CLAUDE.md` rule 37 line.
Validated:      See the PR body for the suite counts; both branches reviewed, no Critical or
                Important findings.
Not validated:  Not seen on the Lampung kiosk Firefox; swipe tested with a mouse, not a touch screen.
Risks:          Rolling back below schema 5 shows cancelled arrivals as waiting again (gate
                statistics only). A byte-identical retry of a cancelled arrival answers "tercatat"
                without a waiting row. Toast heights are measured once per show.
Next:           Merge #208, retarget #212 and #214 to staging in order.

## 2026-10-03 · console · Timbangan round 3: stepper layout, Batal datang, tanpa scan 4 (PR #214)
Changed:        After a third manual test. The step area is a stepper strip of four equal segments
                (stage pill + one line saying where the step happens, "Menunggu n" badge on
                segment 1 instead of the old two-line waiting list) above two equal forms (Catat
                datang; Timbang isi) with one control height; the tare form is a full-width bar
                under them. Columns read "Jam timbang isi" / "Jam timbang kosong" and show the date
                small above the time, cells are tighter and headers may wrap, so all twelve columns
                fit next to the pinned row button from 1440 px (Neto, the paid figure, used to hide
                under it). Lewati and Matikan are red (`button.bahaya`). New route
                `POST /api/console/arrivals/{id}/cancel` (Operator): deletes a waiting arrival only,
                one log line, red two-step "Batal datang" on DATANG rows; `waiting` items carry `id`.
                A weighed-out ticket that never gets Keluar is carried for 24 h
                (`JENDELA_TANPA_KELUAR_DETIK`) and then, or as soon as the same truck arrives or
                weighs in again, is computed `selesai` with `tanpa_scan_4` (yellow tag, Total to
                the weigh-out); no `left_at` is ever written for it. Untared tickets keep 12 h.
                Schema unchanged (4). `MANUAL.md` v2.6 (+ PDF), rule 37, backend-overview, skill.
Validated:      `pytest tests/unit tests/e2e tests/integration` and browser: see the PR body;
                `ruff check src tests` → All checks passed. Both branches reviewed: no Critical or
                Important findings.
Not validated:  Not seen on the Lampung kiosk. Not run between 00:00 and 01:21 WIB.
Risks:          The 15 s poll can reset a pending "Yakin? Klik lagi". A cancelled arrival leaves
                only a log line. "Truck came back" compares clocks, so a wrong PC clock shifts it;
                the 24 h rule still ends the visit. At 1440 px the table fits with little to spare.
Next:           Merge #208, retarget #212 and #214 to staging in order.

## 2026-10-02 · console · Timbangan polish round 2 and a visit across midnight (PR #214)
Changed:        After a second manual test by the user. Every successful action answers with a
                toast (Setelan Simpan, which used to write a yellow box plus red "Belum sampai ke"
                text, now gives one success or one warning toast; Uji PLC, AutoERP Kirim Ulang,
                recording start/stop and piston gained one). Toast text is centred against its
                close button. One button language: `button.utama` (Catat datang joined it),
                `button.bahaya` for every cancel/delete/reset/release/sign-out button and
                `button.bahaya.pekat` for the final irreversible run; the old one-off red rules
                are gone and the Danger Zone container rule is scoped to `details.bahaya`
                (coding standard F11, pinned by `tests/unit/test_console_tombol_bahaya.py`). The
                four Timbangan steps are equal-height cards with aligned controls; the tare form
                is plate in the card header plus Tara, Simpan, Batal on one row, and the step 3
                hint hides while it is open. Midnight: a truck weighed in at 23:50 and weighed
                out at 00:10 was lost (scan 3 answered "no open ticket", and the row with its
                Timbang kosong / Keluar buttons left today's table at 00:00). Open tickets are
                now found within the 12 h visit window on the real instant
                (`open_weighings_for_truck(truck_id, sejak)`), today's table carries unfinished
                visits from an earlier work date (`kunjungan_terbawa`, `weighings_terbawa`), and
                the Danger Zone open-ticket block counts them. A ticket keeps its own work date:
                totals, Rekap, Riwayat, CSV, the daily resend and the AutoERP message unchanged.
                The two browser tests that failed between 00:00 and 01:21 WIB are clock
                independent now. `MANUAL.md` v2.5 (+ PDF), `rules.md` rule 37, backend-overview,
                skill `konsol-autograde`.
Validated:      `pytest tests/unit tests/e2e tests/integration` → 4785 passed, 48 skipped;
                `ruff check src tests` → All checks passed; browser: see the PR body.
                Each branch was reviewed separately: no Critical or Important findings.
Not validated:  Not run with the real clock between 00:00 and 01:21 WIB (midnight is faked by
                seeding yesterday's work date with a 20 minute old weigh-in). Not seen on the
                factory PC's Firefox kiosk fonts.
Risks:          At 1331 px step 2 has about 5 px to spare in Chromium. A ticket with a tare but no
                Keluar stays on today's table up to 12 h after its weigh-in. The summary strip
                counts today's work date only, so a carried "waiting for tare" row is not in it.
                `console_service.py` is at 999 of 1000 lines.
Next:           User decisions: "Batal datang" button, the "Jam kosong" wording.

## 2026-10-02 · console · Four gate scans (PR #214)
Changed:        Part 3 of the scan work. The Timbangan tab has four labelled steps: 1 Datang
                (truck dropdown + Catat datang, or QR when the scanner exists), 2 Timbang isi,
                3 Timbang kosong, 4 Keluar (per-row button, or QR). Scans 1 and 4 live only in
                AutoGrade (`arrivals` table, `weighings.left_at`; together they raise `VERSI_SKEMA`
                from 3 to 4, the #213 rule), written only by `services/gate_service.py`, never sent
                to AutoERP (rule 37). Weigh-in claims the
                truck's newest waiting arrival (same truck, within 12 h). New routes
                `POST /api/console/arrivals` and `POST /api/console/departures` (Operator);
                `GET /api/console/weighings` adds `waiting` and per-ticket `arrived_at`, `left_at`,
                `antre_menit`, `total_menit`, `tanpa_scan_1`. Table columns Antre and Total; no scan
                1 reads "tanpa scan 1", never "0 mnt"; null minutes show a dash. Keluar before the
                weigh-out is refused and writes nothing. Bad times answer 400 `input_tidak_sah`.
                The four QR inputs stay hidden until a scanner is bought. The demo seeder seeds gate
                times (about 10% without scan 1). Row button column pinned on the right. Docs: rule
                20 rewritten and rule 37 added (`docs/rules.md`, `CLAUDE.md` §3),
                `docs/backend-overview.md`, `docs/MANUAL.md` v2.3 (+ PDF), `docs/overview.md`, skill
                `konsol-autograde`. Step words "Timbang masuk/keluar" became "Timbang isi/kosong"
                on the step labels and buttons; the final review fix wave (Q1 to Q7) changed the
                remaining toasts, Danger Zone messages, field labels, manual and overview text.
                Fix wave: the waiting list uses the 12 h claim window, not the work date (a truck
                arriving 23:50 still waits at 00:10); a registered truck with an odd plate can
                arrive and leave by QR; both gate windows come from `JENDELA_KUNJUNGAN_DETIK`;
                the waiting text no longer moves steps 2 to 4 (fixed two-line box, full list also in `title`);
                the AutoERP gate-time test pins exact key sets.
                Polish (user's manual test): the Penugasan line save answers with a toast; step 2's
                plate picker lists waiting trucks first ("Menunggu timbang", oldest first, with
                minutes; "Truk lain" below), kept across the 15 s poll; the table, the truck's
                newest ticket and the unloading queue order by the real instant (`julianday`), so
                `Z` and `+07:00` tickets no longer interleave; "tanpa scan 1" in the warning colour;
                a first Status column with a stage badge (`tahap` from `domain/gerbang.tahap_tiket`),
                waiting arrivals as top rows, step headers in the badge colours, the four steps on
                one row from 1331 px and the decimal hint under Bruto. No schema change.
                Polish review fixes: plate, Bruto and Timbang isi stay on one line from 1331 px
                (grid 1 / 2.2 / 1 / .7); a truck's open tickets (where the tare lands) use the same
                real-instant order; the picker redraws only when its options change and keeps the
                keyboard focus; only registered trucks are offered (an unregistered arrival stays a
                "Datang" row); the PLC dialog's Escape handler no longer throws for an operator.
Validated:      `pytest tests/unit tests/e2e tests/integration` → 4593 passed, 45 skipped, 0 failed.
                `WAJIB_BROWSER=1 pytest tests/browser/ --browser chromium --browser firefox` →
                110 passed. Doc guards (em dash, manual, skill mirror) → 53 passed.
                `scripts/md_to_pdf.py docs/MANUAL.md` → 38 pages, "1. Datang" present. ("Timbang
                masuk" gone was wrong at first: §3.3, §3.4, §7 and the glossary still had it;
                fixed in the fix wave, see its report for the PDF search.)
                Polish run (after its review fixes): Python suite → 4752 passed, 48 skipped;
                `uvx ruff@0.16.9 check src/ tests/ scripts/smoke_image.py` → All checks passed;
                browser suite → 122 passed (56 chromium, 56 firefox, 10 harness);
                `scripts/md_to_pdf.py docs/MANUAL.md` → 38 pages (v2.4).
Not validated:  No manual browser check at 1920/1440/1280/1024 px and no hand-started console
                (the browser suite covers the four widths in both engines). Not pushed, no PR yet.
Risks:          Naive timestamps are read as UTC: the future scale/PLC lane must send offset-aware
                times. The live "waiting N min" compares the server clock with the browser's
                arrival time, so a wrong PC clock shows there. A ticket first written tare-only
                never claims its arrival. The scanner is not bought yet, so the QR inputs are hidden
                and only the dropdown and row buttons are exercised in the field. A truck that
                arrived and was turned away cannot be cancelled: it stays in Menunggu timbang for
                up to 12 h (product follow-up: a "Batal datang" button or a shorter stale cut-off).
                The diagram SVG in the manual still reads "timbang masuk/keluar" (left as is).
                SQLite `julianday()` returns NULL for offsets like `+0700`, `+07` or compact ISO
                that Python accepts; such a ticket sorts by `received_at` (the table, the truck's
                newest ticket, its open tickets and the unloading queue still agree). The scale/PLC
                lane must send standard ISO with `+HH:MM` or `Z`.
Next:           Push `feat/gate-scans`, open the PR 3 to `staging`, then the sawit-repo docs
                (`ALUR-TIMBANGAN-AUTOGRADE-AUTOERP.md`, `PERTANYAAN-TERBUKA.md` S6).

## 2026-10-02 · console · Automatic line assignment (PR #212)
Changed:        Part 2 of the scan work. With the support-only switch on, a truck that weighs in goes
                onto the chosen lines by itself (`isi_line_otomatis`, `services/penugasan_otomatis.py`,
                rules in `domain/penugasan_line.py`). While a chosen line still holds a truck that is
                not weighed out (or whose weigh-out is still releasing lines) the next truck waits in
                the unloading queue, oldest first, and only a truck's newest open ticket is offered.
                A weigh-out, or a manual Lepas of the last line, puts the next truck on. Manual ways:
                the per-line Tugaskan/Lepas dropdown, strip buttons "Tugaskan sekarang" and "Lewati"
                (with confirm), and the switch with the line choice in Setelan (support). Off by
                default: nothing on the screen changes until support turns it on (the strip shows
                only while the switch is on). "Tugaskan sekarang" uses only the FREE chosen lines
                (never takes a line from another truck) and skips the one-truck-at-a-time check; it
                is refused with `line_semua_terpakai` when no chosen line is free or while another
                truck's weigh-out is still releasing lines, and with `penugasan_tanpa_line` when
                support saved no line. Routes
                `POST /api/console/unloading-queue/{weighing_id}/assign|skip` (Operator) and
                `GET/POST /api/console/dev/auto-assign` (Support); the weighing and release-truck
                answers carry `dipasang`; `/api/console/state` carries `antrean_bongkar` and
                `penugasan_otomatis`. Setting key `setelan_penugasan_line` survives a Danger Zone wipe.
                Store: `unloading_queue`, `trucks_with_open_ticket`, `skip_unloading_queue`, column
                `weighings.unloading_queue_skipped_at` (with `idx_weighings_terbuka`, it raises
                `VERSI_SKEMA` from 2 to 3, the #213 rule). Docs: rule 36 (`docs/rules.md`, `CLAUDE.md` §3),
                `docs/backend-overview.md`, `docs/MANUAL.md` v2.2 plus regenerated `docs/MANUAL.pdf`
                (37 pages), skill `konsol-autograde`. The new queue is "Antrean bongkar", not "Antrean
                line" (that name already belongs to the line-to-console outbox on the Status tab).
                Final review fixes: a chosen line still holding a truck that already weighed out
                (its release failed; its newest ticket has a tare) is reported in `dipasang` as
                `tertahan` with `plate_lama`, and
                the screen names both plates (`tugaskanTertahan`); with the switch on, the releases
                of one weigh-out are one toast without "assign again" (`pelepasanOtomatisGabung`);
                the ticket is read again before each line and Lewati is refused while the truck is
                going on; saving the switch on puts a waiting truck on at once (`POST
                /api/console/dev/auto-assign` is now `async def` and answers `dipasang`); browser
                test that drives the strip as OPERATOR.
Validated:      `pytest tests/unit tests/e2e tests/integration` → 4463 passed, 45 skipped, 0 failed
                (`tests/unit/test_dokumen_tanpa_em_dash.py`, `test_coding_standard.py`,
                `test_manual_doc.py`, `test_skill_mirror.py` included).
                `WAJIB_BROWSER=1 pytest tests/browser/ --browser chromium --browser firefox` →
                90 passed (the unloading queue strip, the switch and the OPERATOR test, both engines).
                `scripts/md_to_pdf.py docs/MANUAL.md` → 37 pages, new text present in the PDF.
Not validated:  Not on the factory PC and not against real lines: the Playwright suite uses fake
                lines. No manual browser pass (the suite is the check). No PR yet.
Risks:          Off by default, so nothing changes at a mill until support turns it on. While it is
                on, a weigh-in waits up to 10 s per hung line (assignment calls each line in turn
                with a 10 s limit), so a camera line that hangs slows the weigh-in itself, though
                the ticket is saved first. A truck whose weigh-out cannot release a dead line stays
                on that line and the next truck goes on the free lines only; the screen names the
                line and both plates. Lepas on a dead line answers 502, so once the line answers
                again, Lepas it on its card and assign the waiting truck there. A truck weighed in
                out of order at the gate needs "Tugaskan sekarang" by the operator. A ticket typed
                after its truck was already sorted and released has no link, so with the switch on
                it goes back onto the lines (Part 1 logs the lost grading); operators should weigh
                in before assigning. A line is reported as held only when its truck's newest
                ticket in the 12 hour window carries a tare (it really weighed out) and a plate is
                known; a truck put on by hand without a ticket (or with an open ticket older than
                the window) is left out silently, so that line is simply not free and the next
                truck goes on the other lines without a warning naming it.
Next:           Open the PR for this branch against staging (assignee `marcoabelz`, reviewer
                `supportusahaai`), then turn the switch on at one mill and watch a full shift.

## 2026-10-03 · console · Update now button with a host watcher (PR #215)
Changed:        Batch 4.6, console half. `domain/pembaruan.py`, `services/pembaruan_service.py`,
                `GET /api/console/update`, `POST /api/console/update/install`, `pembaruan` in
                `/state`, assign-truck 409 `pembaruan_berjalan`; console-only compose mount
                `./update:/app/update` + `UPDATE_DIR` (demo kit: env without mount); screen badge,
                Pasang sekarang button, result sentence; request and each outcome in the Log tab
                once. Rule 36 (renumbered 38 when merged after PR #214), backend-overview, MANUAL 2.2 (now 2.8) + PDF, skill compose-host-pabrik.
Validated:      `pytest tests/unit tests/integration` → 4135 passed, 28 skipped;
                `pytest tests/e2e` → 335 passed, 20 skipped (image/service gated);
                `pytest tests/browser --browser chromium --browser firefox` → 74 passed;
                `ruff check src tests` → All checks passed.
Not validated:  factory PC (needs sawit #74 watcher installed first); a real image swap from the
                button (first release after v1.22.0); eye check on a dev server (browser test
                screenshots instead).
Decisions:      user 2026-10-02: rolled_back hidden until newer staged; old-day trucks refuse;
                refusal names the card's line; outcome on screen + Log tab only. Ruling: failed =
                never tried, offered again, worded "try again". Review: assign registers under the
                lock and calls the line without it (a dead line no longer queues other assigns).
Next:           AnyDesk: install the sawit watcher + host compose mount BEFORE tag v1.22.0.


## 2026-10-01 · console · A visit's grading is summed over every line that unloaded it (PR #208)
Changed:        A truck unloaded on three lines has three line assignments, but `weighings.assignment_id`
                holds one, so AutoERP, the detail page and the Log tab counted only the line released
                last. New table `visit_assignments` (one row per assignment, written when a line lets
                the truck go, back-filled at start-up; the old column is still written so an older
                image works after a rollback). `ConsoleStore.grading_counts_for_visit` and
                `bunches_for_visit` sum every linked assignment; `ErpQueue`, `VisitManifestWorker` and
                the Log tab context (`erp_link._konteks`) read them. Every assignment now finds its
                ticket, so a late bunch on the first released line re-queues the visit. Cross-midnight
                fix: `_queue_grading` finds the ticket by a 12 hour window on the console clock
                (`JENDELA_KUNJUNGAN_DETIK`, `latest_weighing_for_truck_since`), not by work date, so a
                truck weighed in at 23:30 and released at 00:30 is no longer linked to nothing. Demo
                seeder: `wipe()` also deletes the link rows of the visits it deleted, and the seed
                writes the line code. Rule 18 and `docs/overview.md` name the new link.
                Final review fixes: the weigh-out stores the tare and then releases the truck's lines
                one by one, and each release queued the visit, so an outbox drain between two
                releases would have sent the tare with only some lines and AutoERP finalises at once.
                `release_truck(line_code, *, kirim=True)` and `_queue_grading(..., kirim=True)` take a
                `kirim` keyword: the weigh-out releases with `kirim=False`, then queues the detail
                page and the visit once after the last line (the operator's single Lepas keeps
                `kirim=True`). A release with graded bunches that finds no ticket in the window now
                logs a WARNING (plate, line, assignment) instead of dropping the bunches silently.
                The dead `ConsoleStore.bunches_for_assignment` is gone (its tests moved to
                `bunches_for_visit`); `grading_counts` stays, the warning uses it. Residual of the
                single send: a late bunch of a released line or an operator Lepas during the
                weigh-out loop still queued the visit (tare plus the lines linked so far), so the
                console keeps a locked count of trucks being weighed out and `_kirim_kunjungan`
                skips their tickets; the queue after the loop rebuilds from the store and counts
                the late bunch. After the loop the visits are queued first and the detail pages
                last, and a page that cannot be queued is logged, never raised.
Validated:      RED first: `test_kunjungan_banyak_line_kirim.py` 7 failed before the change (total 2 of
                5, link rows without a line code, nothing linked across midnight); the new integration
                test failed against the previous commit with 4 of 9 bunches sent. For the final review
                fixes: against f1eb217 the weigh-out test failed with "kunjungan dengan tara sudah di
                antrean saat line ke-2 dilepas", the detail page was queued 3 times instead of once,
                and the no-ticket warning test found no log record. Against 2d77bf5 the late-bunch
                and operator-Lepas tests failed with "kunjungan dengan tara sudah di antrean pada
                pelepasan ke-2" and "ke-3", and a page that raises escaped `record_weighing`. After:
                `pytest tests/unit tests/e2e tests/integration` → 4324 passed, 45 skipped;
                `WAJIB_BROWSER=1 pytest tests/browser/ --browser chromium --browser firefox` →
                58 passed; `ruff check` on every touched file clean. New tests:
                `tests/unit/test_kunjungan_banyak_line_kirim.py` (send, detail page, Log line, window,
                weigh-out queues once, no-ticket warning), `tests/unit/test_kunjungan_banyak_line.py`
                (an unlinked assignment never leaks into a visit's recap, window query),
                `tests/unit/test_demo_wipe.py` (link rows),
                `tests/integration/test_kunjungan_banyak_line_integrasi.py` (three lines, real
                `LineClient`, real queues and workers).
Not validated:  A real factory PC and a real AutoERP; the fake AutoERP is `tests/autoerp_palsu.py`.
Risks:          A release before the ticket is typed can attach the grading to the truck's previous
                ticket, up to 12 hours back and across midnight, because the link takes the truck's
                newest ticket in the window. A visit longer than 12 hours from weigh-in to release
                loses its grading link (the bunches stay in the console, never reach that visit);
                this is now logged as a WARNING in the Log tab, not fixed. A line that does not
                answer at weigh-out keeps the truck: the visit is queued with the lines that did
                release; a later manual Lepas re-sends it whole and AutoERP marks it revised
                (Cek AutoERP).
Decisions:      The key AutoERP stores (`autograde_assignment_id`, unique) is the FIRST assignment
                linked, so it stays the same across resends. `line_code` in the message now names every
                line ("line-1, line-2"); AutoERP does not read it. The window query filters on
                `truck_id` and `received_at`, so it gets its own index (`idx_weighings_truck`, added
                at start-up like the others, nothing dropped) instead of scanning `weighings`.
                The new table and index raise `VERSI_SKEMA` from 1 to 2 (the #213 rule: one step
                per schema change).
Next:           Part 2 of the plan, automatic line assignment (stacked on this PR).

## 2026-10-02 · console · Stamp console.db with a schema number (PR #213)
Changed:        `repositories/console_skema.py`: `VERSI_SKEMA = 1`; `siapkan_skema()` ends with
                `_tandai_versi()`, which raises `PRAGMA user_version` to that number and never lowers
                it. Migrations stay `PRAGMA table_info` based (B5); the number is a marker for the
                factory launcher and a technician. New `tests/unit/test_console_skema_versi.py`.
                Known gap row in `docs/coding-standard.md` now lists only the two outboxes.
Validated:      pytest unit 3935 passed / 28 skipped; integration 127 passed; e2e 334 passed /
                20 skipped; `ruff check src tests` clean.
Not validated:  an older image opening a stamped file on the factory PC (Tahap 2 rollback step).
Decisions:      the number is never lowered, so a rollback to an older image keeps it.
Next:           sawit launcher PR #73 (batch 4.5 health gate + console.db backup), installed over
                AnyDesk before tag `v1.22.0`.

## 2026-10-02 · docs · The manual smoke run needs the workflow on main (PR #211)
Changed:        `docs/rules.md` (batch 4.2 bullet) and the `image-smoke.yml` header say the Run
                workflow button exists only once `image-smoke.yml` is on `main`: GitHub offers
                manual runs for workflows on the default branch, and this repository's default
                branch on GitHub is `main` (checked: `gh workflow view image-smoke.yml` answers 404
                "not found on the default branch" after #210 merged to `staging`).
Validated:      doc tests (links, em dash) pass.
Not validated:  nothing else; no behaviour change.
Next:           trial run at the batch 4 release PR, before the `v1.22.0` tag.

## 2026-10-02 · ci · Smoke-test the image before it gets its release tag (PR #210)
Changed:        Batch 4.2. The factory and demo builds push only `candidate-vX.Y.Z[-cpu]`. New
                `image-smoke.yml` pulls that digest on a fresh runner: `scripts/smoke_image.py`
                (version label, line and console imports, console boot with `/health` version),
                offline tracker test, demo kit test for the CPU image. Job `promote` then copies
                the digest to `vX.Y.Z` + `latest` (demo `vX.Y.Z-cpu`) without a rebuild. The
                workflow also runs by hand on any existing image (trial mode, read-only).
Validated:      unit 3865 passed; e2e 289 passed; integration 126 passed; actionlint clean. Script
                against a real CPU image from this repo: healthy image passes in 16 s; removed
                module, console that refuses to boot, empty label and wrong version all FAIL; image
                without `lap` fails the tracker test. `test_smoke_image_docker.py` 3 passed.
Not validated:  the workflow on GitHub (dispatch works only after merge; the first full run is
                the next tag) and the factory CUDA image (not built locally).
Next:           after merge, trial mode on `v1.21.0-cpu` (Tahap 2 in the sawit plan).

## 2026-10-02 · ci · Lint the whole code base, pin CI packages to the runtime versions (PR #209)
Changed:        Batch 4.4. Ruff checks `src/ tests/` (was an allow-list of about 80 modules that
                skipped `main.py` and the detection workers); the separate F821 step for `main.py`
                is gone. `requirements-ci.txt` pins every package `==` at the `requirements.txt`
                version and adds `pymcprotocol` + `pymodbus`, so the 18 MC Protocol wire tests run
                in CI. Dockerfile sets `YOLO_AUTOINSTALL=false`. Six safe ruff autofixes in `src/`.
                Guard: `tests/unit/test_requirements_ci_terkunci.py`.
Validated:      fresh Python 3.11 venv from the new file: ruff clean; unit 3865 passed, 40 skipped;
                e2e 289 passed, 26 skipped (MC lane 18 passed); integration 124 passed, 1 skipped.
                Torch tests that import `main.py`, local venv: 61 passed. Each guard fails when its
                rule is broken (6 mutations, each reverted).
Not validated:  the factory image with `YOLO_AUTOINSTALL=false`; it is first built at the next tag,
                and batch 4.2 runs `test_image_tracker_deps.py` against it before it is published.
Decisions:      CI pins equal runtime pins; raising a version edits both files in one PR.
Next:           batch 4.2, smoke test the image before the release tags are written.

## 2026-10-01 · docs · Stale text found by the markdown audit (PR #207)
Changed:        Audit of all 31 tracked .md files: none to remove (the repo was cleaned in #180 and
                #186). Fixed in place: the 2026-09-23 PLC commissioning runbook says the `UJI`
                confirmation is gone and that `autograde restart` now recreates the containers
                (`--force-recreate`), so its "stop then start, not restart" advice is no longer
                needed; agent docs-sync no longer skips the untracked `docs/superpowers/`; a test
                docstring no longer lists autoerp's `autograde-integration.md` as an autograde doc;
                skill model-swap-eval names the support account and the Line tab plainly.
Validated:      unit suite and test_doc_links / em dash / skill mirror tests pass (output in the PR).
Not validated:  Nothing else.
Next:           None.

## 2026-10-01 · console, tests · Follow-ups from the browser suite (PR #206)
Changed:        Console: the Setelan line that did not receive a change is a KAMUS sentence
                (`setelanBelumSampai`, id + en), guarded by `test_kalimat_layar_hanya_dari_kamus`;
                the weigh-out hint names the row button "Timbang keluar" (it said "Keluar").
                Browser tests: exit scan (tare box, no ticket, two tickets refused), unregistered
                plate names the plate and leaves the form empty; the guard also fails a console
                /api/ 404 without a code and a 405; `jalankan_terbatas` stops a hung seeder or probe
                with its process group and keeps its output; fixtures typed. MANUAL 2.1 + PDF
                (hidden scan fields, plate picker, Timbang keluar), rule 20, skills konsol-autograde
                (how to write browser tests) and panduan-autograde (manual version).
Validated:      on 4b72c97: unit 3823 passed / 37 skipped; e2e 271 passed / 27 skipped;
                integration 124 passed / 1 skipped; `make test-browser` 72 passed (Chromium +
                Firefox); CI ruff scope + F821 clean; cek_skrip_konsol OK; test_manual_pdf 3 passed.
                New tests each made to fail once on purpose; the copy guard fails on the old HTML.
Not validated:  None beyond CI on the PR.
Decisions:      Holding the offline line-3 port was dropped: a bound, non-listening socket is
                refused on Linux but times out on macOS, unlike a stopped line.
Next:           None from #203's list.

## 2026-10-01 · ci · CI checks required by a repo ruleset (PR #205)
Changed:        Repo ruleset `ci-wajib-lolos` (id 24315701, active) on `refs/heads/staging` and
                `refs/heads/main` requires `lint-and-test`, `browser (chromium)` and
                `browser (firefox)`; branches need not be up to date. Before it, the org ruleset
                `protected-branch` required one approval and no check, so a red PR could merge.
                CLAUDE.md §3 Git names it. `tests/unit/test_ci_gerbang_rilis.py` pins the job name
                and matrix the ruleset matches on.
Validated:      `gh api repos/delta-anugrah/autograde/rulesets/24315701` → enforcement active,
                include staging + main, the three checks, strict false.
Not validated:  See this PR's merge state below once its checks run.
Next:           None.

## 2026-10-01 · console, tests · Browser tests with Playwright (PR #203)
Changed:        `tests/browser/`: Playwright drives the real console (copy of `src/palmgrade` in a
                temp folder, free ports, two fake lines and a dead one, 10 seeded days) through
                sign-in, line cards, manual truck, gate scan, weigh-in and weigh-out, assignment,
                Rekap + CSV, every tab in id and en and at 1024 px, roles, settings, accounts.
                A page guard fails the test call on a script error, a console 5xx or a request
                beyond 127.0.0.1. CI job `browser` (chromium, firefox), `requirements-browser.txt`,
                `make browser-siap` / `make test-browser`, qa-runner step 5, T3, CLAUDE.md §2.
                Console fix found by the suite: `kirimScan` reloads the truck list when the scanned
                plate is not an option yet, never toasts "scanned" over an empty plate field
                (`scanDaftarBelumMuat`), and names a deactivated truck (`scanTrukNonaktif`); rule 20.
                Second fix, found in CI: `.tabel` is `position:relative`, so the `.sr-only` header
                label no longer widens the Rekap page past a 1024 px screen (Linux Chromium 1079 px).
Validated:      on 149f3c0: unit 3817 passed / 37 skipped; e2e 271 passed / 27 skipped; integration
                124 passed / 1 skipped; CI ruff scope + F821 clean; cek_skrip_konsol OK. On cd54aed:
                `make test-browser` 58 passed in 135.97s (Chromium + Firefox). Each browser test
                was made to fail once on purpose. On c192970: unit 3818 passed / 37 skipped,
                `make test-browser` 58 passed; GitHub CI: lint-and-test pass, browser (chromium)
                33 passed, browser (firefox) 33 passed.
Not validated:  The ruleset (separate step).
Decisions:      The QR fields ship hidden, so scan tests un-hide `#scan-plat` and the weighing test
                uses the plate picker and the row's Keluar button (today's operator path). The
                ruleset that makes the three checks required is a separate step after merge, with
                the user's go-ahead (needs repo admin).
Next:           Merge by the user; then the ruleset `ci-wajib-lolos`. Open: `Belum sampai ke:` in
                Setelan is a literal, not KAMUS; no browser test for the weigh-out scan.

## 2026-10-01 · release · v1.21.0 released and installed in Lampung, PLC docs follow (PR #204)
Changed:        Release PR #202 (staging to main, merge commit 1adadec, tag v1.21.0) shipped #196,
                #197, the coding standard, the Codex skill mirror guard, #199, #201 and #200
                (Batch 3 logging plus the 4.1 and 4.3 gates). This PR: the "after #200, not yet
                installed in Lampung" wording becomes v1.21.0, installed 2026-10-01, in
                docs/plc-mc-handoff.md 1.9 (summary, table 4.2, field test paragraph and table,
                PDF reprinted) and skill plc-mc-protocol (address map note, Coil ERROR heading and
                summary, waiting list item 0).
Validated:      Deploy run 36821091663: ci / lint-and-test 3m44s first (the 4.1 gate holds), then
                the factory image 8m06s and the demo -cpu image 1m00s, all success; its log pushes
                v1.21.0, latest and v1.21.0-cpu. GitHub Release v1.21.0 = Latest. Lampung, by the
                user: `autograde use v1.21.0`, everything checked as expected. Check before the
                install (12:40 WIB): 3 lines healthy, cameras 20 fps, 201 GB free; the E-STOP
                ribbon was on (a PLC reading, not a blocker). This PR: unit 3824 passed /
                28 skipped; doc guard tests 62 passed; md_to_pdf → 12 pages, pages 3, 7 and 9
                checked by eye; rule-reviewer → 0 blocking, 4 warnings, all fixed.
Not validated:  The ERROR coil on a real panel, for AI dead and for frames stopped alike. Last Sync
                Cloud Photo in Lampung still read 25 Sep 14:00 before the install (normal if
                nothing was graded since; the user checks it).
Decisions:      The handoff stays at version 1.9: only the install status changed, and the PLC
                team has not received 1.9 yet.
Next:           Hand the 1.9 PDF to the PLC team once this is merged. Demo console to
                v1.21.0-cpu (the user runs it). Batch 4: 4.4, 4.2, 4.5, 4.6.

## 2026-10-01 · console, logging · Fixes from the manual browser test (PR #200)
Changed:        Unreachable-line sentence ends at "mati atau sedang restart." (no technician tail).
                Disk strip: as wide as the cards (`--pad`, also `#pita-alarm`), one line with an
                inline SVG warning icon, title, divider, time + lines + free GB only (diskSaran*
                keys removed, steps stay in MANUAL and the line log), slow pulse on the warning,
                × on the warning hides it for 24 h per browser (`pitaDiskDitutupPada`), critical
                cannot be dismissed. uvicorn's "timeout graceful shutdown exceeded" (every line
                restart while the console holds the video feed) is INFO, not an ERROR in the Log
                tab and Discord (`core/log_akses.TurunkanTenggangTutup`). MANUAL + rules + PDF.
                After #201 was merged: staging merged in, and the PLC skill + `plc-mc-handoff.md`
                1.9 (+ PDF) name frame berhenti as a third ERROR-coil state (the four-places rule).
Validated:      unit 3824 passed / 28 skipped; integration + e2e 459 passed / 17 skipped; CI ruff
                scope and F821 main.py clean; cek_skrip_konsol OK (detached worktree at 354ec4e).
                Browser by the user: Diagnostik sentence, Versi width, disk strip (width, pulse,
                one line, icon, ×, 24 h), Log tab WARNING line-1/line-3, recording stop 132 frames
                written = 132 readable, 0 dropped.
Not validated:  The uvicorn downgrade in a live restart (no feed was open on the restart after the
                fix); covered by a unit test that replays uvicorn 0.34's exact call.
Next:           Review, merge to staging by the user.

## 2026-10-01 · console · Plain-language screen text outside the Log tab (PR #200)
Changed:        User decision after the manual test of PR #200: no screen except the Log tab
                shows system error text. KAMUS id/en rewritten (no HTTP codes, env or file
                names, error codes; ribbons keep line, since-time, action); alasan() returns
                a generic sentence for an unknown code and its own sentence when the console
                does not answer, never e.message; the backend classifies an unreadable line
                (domain/line_tak_terbaca.py, sebab_kode) and a waiting AutoERP/R2 message
                (erp_outbox.error_kind, added in place), the screen words both; the raw
                reason goes to the Log tab (LineStatusWorker: one WARNING per episode after
                three failed polls, one on a cause change, one on recovery; uncoded operator
                refusals logged). Setelan errors go through alasan(); rekam refusal codes got
                their err_ keys; the Versi box lines up with the other Status sections; 60
                em dashes in log messages became commas (guarded). Docs: rules 21, F6, skill
                konsol-autograde, backend-overview, MANUAL ribbon lines.
Validated:      unit, integration, e2e, ruff CI scope, F821 on main.py, cek_skrip_konsol
                (counts in .superpowers/sdd/batch3-induk/teks-ramah-report.md).
                Fix wave after review: one episode rule for all three console readers of a
                line (first cause only, duration from the first failed poll, 120 s start-up
                grace), model reasons as codes, 4xx refusals worded as refused values, R2 and
                odd AutoERP failures classified precisely, unknown PLC alarm worded, no paths
                or commands in error sentences (guarded), MANUAL PDF regenerated.
Not validated:  real browser pass (the user's manual test).
Next:           user re-tests the Status tab and a line restart in the browser.

## 2026-09-30 · logging, health, CI · Batch 3 on fix/logging-batch-3 (PR #200)
Changed:        Integration branch from 849c30d: streams D, A, C merged, origin/staging (#196/#197)
                merged in, then stream B merged.
                D (batch 4.1, 4.3): deploy.yml calls ci.yml, release and demo images build only
                after CI passes on the tagged commit; CI parses every console.html script block;
                unit step uses -rs. Two flaky tests fixed: outbox sender stopped before its store
                closes in the shutdown test; Rekam Video Stop now writes the frames already queued
                (real bug: recordings lost their tail).
                A (batch 3.1, 3.3, 3.4, rule 33): one configure_logging for lines and console
                (console now reaches docker logs and uvicorn 500s reach tab Log), zone-marked
                lines with line code, LOG_LEVEL, httpx/httpcore capped at WARNING, successful
                polling silenced in the access log, tab Log merge key normalises volatile ids,
                PLC/camera/master data faults logged once at start and once at recovery.
                B (batch 3.2, 3.5, rule 34): each line keeps its WARNING/ERROR in a capped
                log_line.db written from a queue (detection never waits); the console pulls it
                every 10 s with a (generasi, seq) cursor into tab Log (line tag, first seen,
                traceback); ERRORs go to Discord as a digest queued on disk (off while
                DISCORD_WEBHOOK_URL is empty); a restarted line drains its log before os._exit,
                so the exit budget is 1 + 8 + 1 = 10 s (Danger Zone still waits 12 s).
                C (batch 3.6, 3.7, rule 35): connected camera that stops sending frames =
                FRAME_BERHENTI (ERROR coil, /health 503), finished test video = sumber_selesai,
                disk monitor on every line (15 GB / 5 GB, with or without R2, deletes nothing),
                honest Diagnostik card; console mirrors of line facts log at INFO only.
                Integration: CI step `ruff check --select F821 src/palmgrade/main.py`; rules 33,
                34, 35 full text plus the A/B/C/D edits to rules 21, 23, 25, 27, 29, 31, 32 and
                Git Workflow / Pointers moved into docs/rules.md, HTTP rows into
                docs/backend-overview.md, the Tooling line into docs/overview.md; CLAUDE.md index
                lines 33 to 35. Cross-stream tests: tests/e2e/test_transisi_line_sekali_di_tab_log_lane.py
                (one line transition = one line-tagged Log row) and
                tests/integration/test_discord_tanpa_alamat_di_log.py (webhook address never in
                stderr, tab Log or the Discord queue). The create_app route test no longer leaves
                the line log writer on root writing into the repo's state/. MANUAL 2.0 + PDF.
                Final fix wave (both final reviews + queued items): the last traceback line joins
                the merge key in tab Log, line log and digest (two different 500s stay two rows,
                Discord shows the exception class only); a line answering 5xx or a malformed log
                page gets one WARNING; a failing absorption no longer re-forwards the same ERROR
                counts to Discord; the start of a PLC outage and a coil write failure are ERROR
                (reach Discord); frame stop judged from any reconnect success since the last
                frame (no flapping, grace stamped once per episode, no false ERROR at the end of
                an outage, boot connect recorded); Discord 400 sets the message aside after three
                refusals, one WARNING per failure kind, unusable https URLs are url_salah; the
                line log writer backs off on a refusing disk; the state-not-mounted error reaches
                tab Log; Rekam Video stop runs in the threadpool; reconnect cycles are quiet;
                drifted /health and comment text fixed; the test suites no longer write into the
                checkout's state/ and artifacts/.
                Fix waves 2 to 5 (each re-reviewed): an undecodable webhook host is url_salah instead
                of stopping the console boot; only content refusals count before a Discord message
                is set aside; the merge key is the exception class plus our own last frame (never the
                message text), class shown only when the traceback was not cut, frame taken from the
                whole detail, one linear pass, truncated details still keyed. origin/staging #198
                (coding standard) and #199 (Pydantic bodies) merged in; nine batch-touched files
                joined the ruff list (standard S5).
Validated:      after the #199 merge: tests/unit 3677 passed, 28 skipped; tests/integration 125
                passed; tests/e2e 331 passed, 17 skipped (torch venv). After fix wave 1: tests/unit
                3633 passed, 28 skipped; tests/integration 124 passed; tests/e2e 331 passed, 17 skipped; ruff on the ci.yml scope
                and the F821 step clean; tests/cek_skrip_konsol.py OK; scripts/hooks/test_guard.py
                69/69 (venv and /usr/bin/python3); state/ and artifacts/ empty after all three
                suites. Earlier: the two cross-stream tests turn red when the console mirror goes
                back to WARNING or the httpx cap is removed (mutations reverted). Every line the
                branches added to the old CLAUDE.md (A/C/D 109, B 48) found verbatim in the new
                layout.
Not validated:  full CI (runs on the PR); nothing on the Lampung PC yet; Discord against the real
                webhook.
Decisions:      rule numbers A = 33, B = 34, C = 35; the line is the single WARNING/ERROR source
                for facts it owns, console mirrors are INFO. Fix wave: PLC outage start is ERROR
                (Discord), recovery WARNING; one full disk stays one row per line (rule 35).
Next:           PR to staging (PR body: reusable ci.yml call only provable on the first tag).
                Lampung: optional DISCORD_WEBHOOK_URL in the host compose console block and .env;
                tell the PLC team the ERROR coil also rises for a camera that stops sending
                frames.

## 2026-10-01 · docs · PLC skill and the PLC team document brought up to v1.20.0 (PR #201)
Changed:        plc-mc-protocol: ERROR = camera lost or AI dead (pointers to rules.md rule 32 and
                plc-integration § Coil ERROR), a licence that stops grading turns M1009 off, all
                three lines hold M1009 and what one crashed line leaves behind, the session plus
                INTERNAL_SECRET path for Uji PLC and the piston. docs/plc-mc-handoff.md 1.8 + PDF.
                Stale lines fixed in spek-pc-pabrik (disk table halved: bbox + clean + thumb),
                mvs-camera (15 fps), model-swap-eval, compose-host-pabrik (Lampung status),
                konsol-autograde and panduan-autograde. Outside the repo: v1.20.0 installed on the
                Lampung PC on 2026-10-01 with the sawit #61 launcher (md5 7d3d7f24...); the
                pre-tag checks passed on 2026-09-30.
Validated:      doc guard tests (em dash, doc links, plc-map vs compose, skill mirror, rejected
                bunch commands, camera feature file) → 59 passed; md_to_pdf → 12 pages, page 7
                checked by eye; git merge-tree against origin/fix/logging-batch-3 → clean;
                rule-reviewer → 1 blocking + 9 warnings, all fixed. Lampung `autograde status`
                (pasted by the operator) → 4 containers up, /health v1.20.0, ai.keadaan=sehat.
Not validated:  the ERROR coil on a real panel (item 0 of the PLC skill); the full test suite
                (no code changed, CI runs it).
Decisions:      the skill points to rule 32 and plc-integration instead of copying the ERROR
                table (standard D1); the PLC team document keeps its own table because its
                readers are outside the repo.
Next:           when #200 lands, update rule 32, plc-integration § Coil ERROR, the handoff (1.9 +
                PDF) and the skill paragraph for "frame berhenti"; hand handoff 1.8 to the PLC team.

## 2026-09-30 · console · Pydantic bodies for the operator routes (PR #199)
Changed:        login, manual truck, scan, scan/keluar and manual weighing take models from
                schemas/console_schema.py (shape only; content rules and their codes stay in the
                domain). pasang_penangan_validasi: a body or query shape error on /api/console/ is
                400 input_tidak_sah (new code, KAMUS id and en plus field labels) instead of 422;
                the machine lane keeps 422. Standard B1 updated and its gap row closed.
Validated:      tests/unit + tests/e2e → 3429 passed, 45 skipped, 1 warning in 160.38s;
                tests/integration → 96 passed; ruff over the ci.yml scope → All checks passed.
                rule-reviewer: 1 blocking (this entry) + 9 warnings, all fixed.
Not validated:  a real browser (the only screen change is the text of an error the screen's own
                requests never trigger).
Decisions:      the four support-setting routes keep a dict (their domain parsers already check
                every field, some read "8" as 8); the two ingest routes keep it for the frozen line
                contract. Weighing figures stay text so "14820,5" from the keypad still passes.
Next:           next known gap in docs/coding-standard.md: schema version for console.db (B5, C3).

## 2026-09-30 · docs · Coding standard loaded into every session (PR #198)
Changed:        new docs/coding-standard.md: 45 one-line rules with ids (L logic, S style,
                B backend, F frontend, T tests, C installed factory PCs, D docs), "not used here"
                and 8 known gaps. CLAUDE.md imports it (@docs/coding-standard.md, 176 lines).
                REVIEW-CHECKLIST section E cites the ids; rule-reviewer reads the standard;
                docs/overview.md §1 table fixed (console without controller, SQLite in
                repositories, schemas/integrations/plc/core rows); skill konsol-autograde points
                at F1 to F10. tests/unit/test_coding_standard.py guards the import, the length,
                the ids and every code path the standard names. .agents/skills gained the missing
                symlinks for model-swap-eval, mvs-camera and spek-pc-pabrik (follow-up 3 of #196),
                guarded by tests/unit/test_skill_mirror.py.
Validated:      tests/unit → 3105 passed, 28 skipped, 1 warning in 82.57s. Guard + test_doc_links +
                test_dokumen_tanpa_em_dash → 51 passed (the 4 first guard tests failed before the
                docs existed); test_skill_mirror failed on the three missing links, then 3 passed.
                ruff over the ci.yml scope → All checks passed. rule-reviewer: 4
                blocking + 9 warnings, all fixed (B1, L4/F3 and F9 had described the code wrongly).
                A subagent started in the worktree had the standard in context: the import loads.
Not validated:  tests/e2e and tests/integration (CI runs them).
Decisions:      names: factory concepts may stay Indonesian in Python, columns and new API paths
                English; REST shape for new endpoints only, existing paths never renamed; no URL
                state on the kiosk; five view states (disconnected added); scrypt and pbkdf2 kept;
                known gaps get their own PRs, a PR is not blocked by a gap it did not add.
Next:           first known gap: Pydantic bodies for the eleven dict routes (B1).

## 2026-09-30 · docs · Fix references left stale by the CLAUDE.md tidy (PR #197)
Changed:        rule references in 2 skills, docs/overview.md, docs/backend-overview.md,
                docs/MANUAL.md and README.md now cite docs/rules.md (full text, sub-points,
                § Critical Rules) or docs/backend-overview.md (HTTP Surface); docs/rules.md rule 21
                and the INTERNAL_SECRET note name docs/backend-overview.md; docs-sync gained check 5
                for references into CLAUDE.md. Rule numbers unchanged. Code and test comments untouched.
Validated:      test_doc_links + test_dokumen_tanpa_em_dash: 44 passed with the local plan file under
                docs/superpowers/ moved aside (only that untracked file fails otherwise);
                test_manual_doc, test_perintah_janjang_ditolak, test_console_copy green. The docs-sync
                grep finds 22 lines on staging, 7 on the branch, all 7 citing sections that exist.
Not validated:  full CI (runs on the PR). docs/MANUAL.pdf not regenerated.
Next:           the ~15 code/test comments citing "CLAUDE.md § Tests" / "Critical Rule N" (item (1) below).

## 2026-09-30 · docs · Tidy the AI-facing docs (PR #196)
Changed:        CLAUDE.md 1392 → 172 lines, English, fixed section order, one-line index of rules 0-32
                plus 1b/1c. Old lines 14-1392 moved verbatim: rules/conventions/git/pointers to
                docs/rules.md, the make table to docs/commands.md, HTTP surface and contracts
                appended to docs/backend-overview.md, system role/stack/structure appended to
                docs/overview.md §12. New: .claude/settings.json (deny list + PreToolUse hook),
                scripts/hooks/guard.sh + guard.py + test_guard.py, subagents rule-reviewer,
                qa-runner, docs-sync, docs/REVIEW-CHECKLIST.md, this log. AGENTS.md symlink and
                the 7 skills unchanged.
Validated:      old-vs-new line diff: 0 lines of CLAUDE.md 14-1392 missing from docs/ (reviewer);
                rule index == docs/rules.md headlines (35 entries); 26-phrase keyword check all
                present; test_doc_links, test_dokumen_tanpa_em_dash, test_manual_doc,
                test_plc_docs_match_compose green; tests/unit 3122 passed, 1 skipped;
                scripts/hooks/test_guard.py 69/69 with the hook on Python 3.9.6 and 3.12.14
                (RED 36/36 against an always-allow hook first). Fresh-session recall test 4/4
                (plus 1 sawit question). Pre-PR run: rule-reviewer no blocking violations; ruff
                clean; tests/unit 3121 passed, 1 failed (test_doc_links, caused by the local
                session plan file excluded via .git/info/exclude, not in the PR); tests/e2e
                311 passed, 17 skipped; tests/integration 96 passed; test_guard 69/69.
Not validated:  full CI (runs on the PR).
Decisions:      rule numbering is frozen (cited by tests, docs, skills); new rules append 33, 34, ...
                in both files. AI-facing files in English; MANUAL.md and runbooks stay Indonesian.
                Hook copied from autoerp (separate .py, command-position matching, py3.9-safe).
Next:           follow-up PR, not this one:
                (1) ~15 code/test comments still cite "CLAUDE.md § Tests" or "§ Critical Rule 1"
                (e.g. src/palmgrade/workers/capture_save_worker.py:30).
                (2) CI does not run scripts/hooks/test_guard.py; the hook fails open on a crash.
                (3) .agents/skills has no symlink for mvs-camera, model-swap-eval, spek-pc-pabrik.
                (4) Rule 31: its 5xx wording may not match
                test_baris_racun_500_mundur_sendiri_tanpa_memutus_sambungan and
                GAGAL_BERUNTUN_PUTUS=3; read the test first.
                Also: moved `##` headings could be demoted to `###`. Run docs-sync monthly.
