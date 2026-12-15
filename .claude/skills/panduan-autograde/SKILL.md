---
name: panduan-autograde
description: Use when working on or operating AutoGrade (repo autograde) as someone new to it, setting up the console on a laptop, installing or updating the factory PC, answering "how do I use / what does this screen do / which make command", diagnosing a console or camera-line symptom, connecting to AutoERP, or before running anything on a factory PC. Also use when the user asks what AutoGrade is, how a truck visit flows, or where a topic is documented.
---

# Panduan AutoGrade: peta untuk pemegang baru

Sumber utama: **`docs/MANUAL.md`** (Panduan AutoGrade, Bahasa Indonesia, versi 3.1, tiga bagian: §1 Pengguna, §2 Admin dan Support, §3 Teknis; PDF 20 halaman di sampingnya, dibuat ulang dengan `scripts/md_to_pdf.py docs/MANUAL.md` tiap MANUAL berubah).
Baca bagian yang relevan dari situ dulu, bukan menyusun ulang dari kode. Skill ini
cuma peta: ke mana melihat, apa yang tidak boleh, dan jawaban cepat yang paling sering
ditanya.

## Ke mana melihat

| Pertanyaan | Baca |
|---|---|
| Sistem ini apa, layar operator, alur kunjungan truk dan kartu NFC | `docs/MANUAL.md` §1 Pengguna |
| Akun, tab support (Sistem, Setelan), Danger Zone, lisensi, Update now | `docs/MANUAL.md` §2 Admin dan Support |
| Setup laptop (tanpa kamera) / PC pabrik, launcher, `.env` | `docs/MANUAL.md` §3.2 sampai §3.4, rinci di `docs/SETUP.md` |
| Perintah `make`, data dan backup, cek kesehatan | `docs/MANUAL.md` §3.3, §3.5, §3.7, `docs/commands.md` |
| Gejala → sebab → tindakan | `docs/MANUAL.md` §1.7 (operator), §3.7 (teknis), §3.8 Janjang ditolak konsol |
| Aturan yang tidak boleh dilanggar dan alasannya | `docs/rules.md` § Critical Rules (indeks satu baris: `CLAUDE.md` §3), `docs/overview.md` |
| Variabel `.env` | `.env.example` (tiap baris berkomentar) |
| Kontrak ke AutoERP (cocokkan ini dulu sebelum menulis kode integrasi) | `../autoerp/docs/autograde-integration.md` |
| PLC / coil, spek PC Lampung | skill `plc-mc-protocol`, skill `spek-pc-pabrik` |
| Rekonsiliasi truk OPS-2, checklist pasang PC | `../docs/runbooks/` di workspace `sawit` |

## Jawaban cepat

- **Laptop (Mac/Linux, tanpa kamera):** `cp .env.example .env` → venv Python 3.12
  *tanpa* torch (daftar pip di README Quick Start) → `make operator` → `make console`
  → `http://127.0.0.1:8100/console`. Port **8100**, bukan 8000. Kartu kamera OFFLINE
  itu normal. `make up` gagal "MVS SDK not found" di Mac itu normal.
- **PC pabrik (Linux + GPU):** Lampung memakai **image produksi** + launcher `autograde`
  (`autograde pull` / `use vX.Y.Z` / `restart` / `status`), konsol di **8100**, compose di host
  `/opt/palmgrade/autograde` yang **tidak ikut** `pull` (skill `compose-host-pabrik`). Dari
  source, `make up` menjalankan 4 container: line di 8001–8003, konsol di **8000**. Ubah kode → `make restart` (konsol saja: `make restart-console`);
  ubah `.env` → `make start` (satu service saja: `make up-N` / `make up-console`),
  `restart` dan reboot **tidak** membaca ulang `.env`; ubah deps/Dockerfile → `make up`.
  Setelan "tidak berlaku" padahal `.env` benar → env var proses menang atas `.env`
  (`load_dotenv(override=False)`), lihat nilai efektifnya di `/health/detail`.
- **Akun konsol:** email + sandi, sesi geser 12 jam sejak sentuhan terakhir (pita kuning 15 menit sebelum habis). Lokal: **Setelan → Akun** (support) → Tambah akun,
  Ganti sandi, Matikan/Aktifkan, Jadikan support/operator (sejak 2026-09-26), atau `make operator`
  (`AKSI=daftar|matikan|role ROLE=support`). PC pabrik tidak punya Makefile: di sana pakai Setelan → Akun,
  atau `docker exec -it <konsol> python scripts/console-operator.py`. Nama container konsol dicek
  dulu dengan `docker ps` (Lampung `autograde-console-1`, compose repo `palmgrade_console`). Akun lokal
  **tidak naik ke AutoERP**; arah akun cuma AutoERP → PC.
  Akun dari AutoERP direset di AutoERP. Bawaan: `operator@autograde.local`,
  `support@autograde.local`, sandi beda per PKS (`make hash-sandi`, tulis `$$`).
- **Menu kiri** (sejak 2026-10-07; bisa disembunyikan, diingat browser). **Tab operator** (Grading, Timbangan dengan sub-tab Tiket dan Truk sejak 2026-12-13, Rekap; plus Kartu NFC selama pembaca yang berlaku hidup, aturan 41; Timbangan (dengan Truk) disembunyikan selama Alur truk `nfc`, aturan 43). Support mengatur pembaca, kode alat, format No Grading, dan FTP di Setelan > Kartu NFC & FTP (tab Kartu NFC dan FTP untuk RSP) (nilai layar menang atas `.env`, aturan 42). **Rekap** = Rekap + Riwayat sejak
  2026-09-28: dibuka di Hari ini, Per truk (segar tiap 15 dtk), ganti tanggal untuk hari
  sebelumnya (maks 31 hari per tampilan), per hari / per truk / per janjang + CSV. Query-nya
  koneksi SQLite baca-saja sendiri (aturan 26).
- **Last Sync** (pil di kepala layar sejak 2026-10-07, semua operator): **AutoERP** dan **Cloud Photo**.
  Jam = data terakhir yang benar-benar lewat; titik hijau/kuning = sambungan hidup/putus
  SEKARANG (cek tiap 60 detik), bukan umur jam: foto naik tiap jam. Kuning → Sistem → Log
  ("AutoERP terputus: …" / "Cloud Photo line-N terputus: …"); data menunggu di antrean,
  tidak hilang. Line mati atau versi lama tidak membuat Cloud Photo kuning (aturan 27).
- **Tab support** (Sistem, Setelan; sejak 2026-12-13 **Sistem** = Log + Status, empat sub-tab: Log,
  Antrean (kartu Antrean line ke konsol, Antrean ERP, Manifest R2, Foto training sejak 2026-10-13),
  Diagnostik, Versi & pembaruan; layar bekas tab **Line** jadi tab Setelan sejak 2026-12-13:
  Deteksi > Model; Kamera & line > Sumber Kamera, Setelan Kamera, Tampilan; Mode dev & alat uji > Uji PLC, Rekam Video) hanya untuk peran `support`; 403 untuk operator,
  401 kalau belum masuk. **Akun** (item Setelan sesudah Hari kerja & slip) = daftar akun PC ini (asal Lokal/AutoERP, aktif/mati/
  terkunci) + tombol untuk akun lokal (akun AutoERP tanpa tombol; akun sendiri cuma ganti
  sandi): sandi tidak bisa dilihat (cuma hash yang disimpan); lupa sandi: akun AutoERP
  diganti di AutoERP, akun lokal dengan tombol Ganti sandi. **Impor CSV** di tab Rekap juga
  support saja (unduh CSV untuk semua): CSV Per janjang, periksa dulu, hari ini tidak diimpor,
  bisa dibatalkan per impor (aturan 26).
- **Sistem → Log** (batch 3.2 + 3.5): ERROR/WARNING konsol DAN ketiga line, tag `line-1/2/3` atau
  konsol per baris, jam pertama muncul untuk baris yang digabung, traceback bisa dibuka per
  baris. `muatLog` memanggil `muatLaporDiscord`, yang menulis satu kalimat di atas tabel
  tentang keadaan lapor ke Discord (`mati`/`url_salah`/`aktif`/`tertahan`/`ditolak`); alamat
  webhook itu sendiri tidak pernah tampil (aturan 34).
- **Rekam video** (v1.13.x): satu tombol per line, jalan sampai ditekan Stop. Yang
  terekam frame **clean tanpa bbox**, disadap di `FrameCaptureWorker`, sebelum
  inference. Berkasnya di `videos/` (jalurnya tertulis di kaki layar), **tidak pernah
  dihapus otomatis** dan berhenti sendiri di bawah `UPLOAD_DISK_MIN_FREE_GB`.
  Stop menulis dulu frame yang sudah antre saat itu (maks sebesar antrean, 30), jadi
  bisa sekitar 1 detik lebih lama; rem disk tetap berhenti seketika.
  ⚠️ **Laju video mengikuti SUMBERNYA**: berkas video memakai laju aslinya, kamera
  yang tidak bisa melapor memakai `CAMERA_FPS`. Kolom FPS dan Bitrate di layar
  dicabut 2026-09-25: keduanya tidak pernah sampai ke berkas; yang bisa disetel
  tinggal lebar × tinggi. Kalau durasi berkas tidak sama
  dengan lama menekan Record, baca `Rekam video MULAI` di log line, ia menyebut laju
  yang benar-benar dipakai encoder.
  ⚠️ **~2 GB/jam per line** pada 20 fps; disk pabrik 232 GB ≈ 4 hari rekam terus.
- **Kartu "Kamera tidak tersambung" padahal container jalan:** itu teks fallback saat
  **browser** gagal memuat `http://<host konsol>:800N/api/video_feed`: port line
  harus terjangkau dari PC yang membuka konsol. Status kamera sesungguhnya ada di
  Sistem → Diagnostik / `:800N/health/detail` (`camera_connected`). Janjang nyasar ke kartu
  lain = `LINE_N_MACHINE_ID` kembar (konsol mencocokkan lewat `machine_id`, bukan port).
- **Layar nol + log line "Konsol tidak bisa dikirimi (alamat_salah): HTTP 404":** `BACKEND_URL`
  line salah port (harus konsol, 8100). Sistem → Antrean, kartu Antrean line, menulis "Alamat konsol
  salah sejak …". Janjang menunggu di antrean line, tidak hilang.
- **Konsol atau line menolak start** dengan `APP_ENV=production`: `WEBHOOK_SECRET` kosong atau masih
  bawaan publik `supersecret123` (line sudah lama begitu; konsol ikut sejak v1.20.0, batch 1). Isi `openssl rand -hex 32` di `.env`,
  nilai yang sama untuk keempat container, lalu `autograde restart`.
- **Janjang difoto di titik mana:** saat kotaknya **menyentuh garis capture**, garis biru
  bertanda `CAPTURE`, diatur dari tab **Setelan** (angka pada skala setelan 1280×720 yang direntangkan ke seluruh gambar, bukan piksel video; `0` = tanpa garis,
  janjang difoto begitu masuk ROI). ROI menjawab *di mana*, garis menjawab *kapan*. Arah
  conveyor (`tegak`/`mendatar`) menentukan garisnya tegak atau melintang. Berlaku tanpa
  restart. "Capture terlalu cepat" → **geser garisnya**, jangan sentuh `CONF_THRESHOLD`.
- **Angka keyakinan hilang dari kotak janjang:** disengaja, dari beberapa meter "54%"
  terbaca seperti "54% matang". Saklar **Mode dev** di tab Setelan mengembalikannya.
  Nilainya tetap tersimpan di sidecar dan tabel Grading.
- **`capture_save_dropped` / `tp_telat` di `/health/detail` harus NOL.** Yang pertama =
  janjang sudah dipulse PLC tapi tidak punya gambar maupun sidecar (disk/CPU kalah cepat);
  yang kedua = tangkai panjang muncul sesudah janjangnya difoto, jadi tidak tercatat.
- **Banner langganan / kamera berhenti tanpa sebab:** cek banner di atas layar konsol.
  Kuning = habis N hari lagi; oranye = sudah lewat tanggal tapi masih masa tenggang
  (grading **tetap jalan**); merah = tenggang habis dan **grading dihentikan**. Tanggal
  lengkapnya di bawah tulisan AUTOGRADE (semua akun, klik untuk detail) dan Sistem → Versi (support). Token baru diterbitkan di **AutoERP** oleh
  Administrator, lalu dipasang `autograde licence <token>` di PC pabrik, token baru
  cuma berlaku setelah container dibuat ulang, **reboot saja tidak cukup**. Data grading
  dan antrean ERP **tidak hilang** selama lisensi mati.
- **Hapus data / restart / logout massal tanpa terminal:** tab **Setelan → Danger Zone**
  (support). Hapus wajib ketik `HAPUS` dan ditolak kalau ada line mati, truk terpasang,
  truk yang belum timbang kosong (hari ini atau 12 jam terakhir), atau antrean belum terkirim. Line menghapus
  datanya sendiri saat boot (penanda `artifacts/.hapus-data`); setelan grading dan
  `license.db` selamat: beda dengan `autograde reset-data-fresh` yang menghapus
  semuanya. Tidak satu line pun menerima (mis. lisensi line habis) = tidak ada yang
  dihapus; sebagian gagal = tekan lagi sesudah line itu beres. Aturan 25 di `docs/rules.md`.
- **fps:** untuk Hikrobot diatur `config/camera/hikrobot.mfs`, `CAMERA_FPS` diabaikan.
- **Berat:** neto dihitung konsol, bruto/tara < 1.000 kg ditolak, `14.820` terbaca 14,82.

## Jangan: hentikan dan sebutkan alasannya

- **`make demo` di PC pabrik.** Menulis ke database operator; hanya laptop/demo. Skripnya
  menolak DB berisi data sungguhan, tapi `PAKSA=1` melewatinya, penolakan itu jaring, bukan izin.
- **Mengisi `ERP_URL` di PC yang punya data truk lama** sebelum OPS-2
  (`make rekonsiliasi-truk`, lihat dulu tanpa `TULIS=1`; di PC pabrik yang tanpa Makefile:
  `docker exec -it <konsol> python scripts/rekonsiliasi-truk.py`, tambah `--tulis` untuk menulis).
  Tonase terbelah dua tanpa pesan.
- **Menjalankan ulang `create_integration_user` di AutoERP** hanya untuk melihat kunci:
  itu merotasi secret. Kunci yang sedang dipakai ada di `.env` PC pabrik; bench lokal
  punya `make key-show` di repo `autoerp`; server → minta ke pemegangnya.
- **`BACKEND_URL` ke API cloud.** Selalu konsol lokal.
- **Menghidupkan lagi nama image `palmgrade-vision`** (sekarang `ghcr.io/delta-anugrah/autograde`, dijaga test), label selain ACC/REJ, memindai folder
  dari konsol, referensi `https://` di `console.html`, torch/cv2 di unit test.
- **Mengirim data per janjang ke AutoERP.** Hanya rekap per kunjungan.
- **Menyalakan lagi api/frontend lama** di PC Lampung (di-stop sejak 2026-09-20): rebutan kamera dan nama container.
- **Tag `vX.Y.Z` tanpa "ya" eksplisit** dari pemilik. Rilis: PR merge commit `staging` → `main`,
  tag, GitHub Release (skill `tag-release` di workspace `sawit`). Tag menerbitkan `:latest` (sesudah
  image lolos cek `image-smoke.yml`, batch 4.2): sesudah
  Start yang sehat, launcher pabrik mengunduhnya diam-diam dan **memasangnya di Start berikutnya**
  (balik sendiri ke versi lama kalau tidak sehat). `autograde pull` cuma jalur manualnya. Karena itu
  cek baca-saja di PC pabrik (di badan PR rilis) dijalankan **sebelum** tag, bukan sesudahnya.
- **Menyimpan sandi mentah atau `LICENSE_PRIVATE_KEY`** di `.env`/image.

## Mode kerja di PC pabrik

Kamu tidak memegang PC-nya; aksesnya AnyDesk, tanpa SSH. Beri **satu blok perintah**,
minta hasilnya ditempel, baru lanjut. Gerbang keras saat pasang: `docker run --gpus all
… nvidia-smi` harus keluar tabel GPU sebelum langkah lain.

## Alur kode

Branch baru → PR **squash** ke `staging` → PR **merge commit** ke `main`. Judul, isi PR,
**dan pesan commit** bahasa Inggris (repo squash memakai pesan commit), tanpa `Co-Authored-By`,
tanpa em dash. Test dulu
(`.venv/bin/pytest tests/unit`), murni logic tanpa hardware.
