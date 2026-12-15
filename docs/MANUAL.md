---
judul: Panduan AutoGrade
subjudul: Satu panduan untuk operator, admin/support, dan teknisi. Cara pakai layar, mengurus setelan, dan memasang serta merawat PC pabrik.
label: Internal · Tim Engineering
versi: "3.1"
tanggal: 15 Desember 2026
klasifikasi: Internal, tidak untuk dibagikan ke pihak luar
pemilik: Tim Engineering AutoGrade
sorotan: Bagian 1 = Pengguna (operator); Bagian 2 = Admin dan support; Bagian 3 = Teknis (pasang, rawat, masalah)
---

# Panduan AutoGrade

Panduan ini menggantikan tiga dokumen lama (panduan admin, panduan pengguna, referensi internal).
Ringkas dengan sengaja: rincian ada di berkas yang ditunjuk, bukan disalin ke sini.

> **Untuk AI agent**: peta aturan ada di `CLAUDE.md` (= `AGENTS.md`), ringkasan cepat di skill
> `.claude/skills/panduan-autograde/`.

## 1. Pengguna (Operator)

### 1.1 AutoGrade itu apa

- Kamera dan AI menilai tiap tandan sawit (**janjang**) di tiga conveyor (**line**): diterima
  (**ACC**) atau ditolak (**REJ**). REJ boleh memicu piston PLC untuk membuang buah.
- Model mengenali 4 kelas: **Ripe** (ACC), **Unripe** dan **JK** janjang kosong (REJ), **TP**
  tangkai panjang (cuma penanda).
- Layar operator (**konsol**) jalan **tanpa internet**. Data menunggu di PC dan terkirim sendiri
  begitu tersambung lagi. Listrik padam atau internet putus cuma membuat data terlambat, tidak hilang.
- Yang dikirim ke AutoERP cuma **rekap per kunjungan truk**. Foto tiap janjang tetap di PC pabrik
  (dan di Cloudflare R2 kalau disetel) sebagai bukti.
- Harga, potongan, faktur, dan pembayaran bukan urusan AutoGrade, semuanya di AutoERP.

### 1.2 Masuk dan keluar

1. Buka `http://localhost:8100/console` (di PC pabrik layar ini terbuka sendiri sebagai kiosk).
2. Isi **email + sandi**. Tombol akun di form cuma mengisi email; sandi tetap wajib.
   Tombol **ID / EN** mengganti bahasa.
3. Sesi habis **12 jam sesudah layar terakhir disentuh**. 15 menit sebelumnya muncul pita kuning
   **Sesi berakhir dalam N menit**: sentuh layar atau tekan **Perpanjang**.
4. Keluar: nama operator di bawah menu kiri, lalu **Keluar**.

Login tetap jalan tanpa internet. Lupa sandi: minta support (§2.1).

### 1.3 Layar dan tab

Menu ada di kiri: **Grading**, **Timbangan**, **Rekap**, dan **Kartu NFC** kalau dipakai. Tombol panel
di kiri atas menyembunyikannya. Di kepala layar: nama perusahaan, versi dan masa lisensi, pil
**AutoERP** dan **Cloud Photo**, jam, tombol **Segarkan data**, bahasa, dan tema terang/gelap.

Tiap tab dibuka dengan kepala halaman: judul, satu kalimat penjelas, dan tombol aksi tab itu di
kanan. Petunjuk panjang ada di balik tombol **Info** (Rekap dan Kartu NFC); ketuk lagi untuk menutup.

| Tab | Isi | Yang dilakukan operator |
|---|---|---|
| **Grading** | kartu Janjang hari ini, **Timbangan sekarang**, kartu **Di line sekarang** (satu kolom per line, warnanya sama dengan bingkai kartu line) dengan **Antrean bongkar** di bawahnya, tiga kartu line (video langsung, 4 foto terakhir, hitungan per kelas), tabel hasil grading hari ini | **Reject Manual** (atau tahan `Spasi` + `1`/`2`/`3`), piston manual (`P` + nomor), menu **⋯** kartu line: **Pilih Truk**, **Tugaskan**, **Lepas** |
| **Timbangan**, bagian **Tiket** (selalu dibuka di sini) | **Neto hari ini**, **Tiket hari ini**, papan truk empat kolom (Datang, Bongkar, Timbang kosong, Selesai), tabel semua tiket | **Catat datang**, **Timbang isi**, **Timbang kosong**, **Keluar**, **Batal datang** |
| **Timbangan**, bagian **Truk** | daftar truk dan supplier, asal data (AutoERP / manual) | **Daftar truk manual**, **Cetak QR truk** |
| **Kartu NFC** | hanya kalau pembaca kartu hidup: grading per trip hari ini, berkas harian untuk RSP, keadaan FTP | tap kartu (§1.6) |
| **Rekap** | grading per hari, per truk, per janjang (maks 31 hari) | ganti tanggal, **Unduh CSV** (kepala tab, kanan atas), **Cetak** slip (kalau dinyalakan support) |

Tab **Timbangan** (beserta bagian Truk) tidak tampil kalau support memilih alur **Kartu NFC** (§2.4).

**Rekap** dibuka di **Hari ini, Per truk**: ini yang diserahkan ke supplier. Tampilan lain: **Per hari**
dan **Per janjang** (dengan foto). Baris **Tanpa truk** = janjang yang digrading sebelum ada truk di
line. **Unduh CSV** mengunduh semua baris dengan saringan yang aktif; Excel berbahasa Indonesia yang
menaruh semua di satu kolom: buka lewat **Data → From Text/CSV**, pemisah koma.

### 1.4 Arti warna dan status

| Yang terlihat | Artinya | Yang dilakukan |
|---|---|---|
| Bingkai kartu line **hijau** | ada truk di line itu | tidak ada |
| Bingkai kartu line **kuning** | belum ada truk (alasannya tertulis di bawah kamera) | tugaskan truk, atau tempel kartu NFC (tap 1), sebelum buah masuk |
| Bingkai kartu line **merah** | **OFFLINE**, AI mati, atau kamera berhenti (merah menang) | baca pitanya, lihat baris berikut |
| **ONLINE / OFFLINE** di pojok video | line menjawab / tidak menjawab konsol | OFFLINE lama: panggil teknisi |
| Pita **AI berhenti memproses** | kamera jalan tapi tidak ada yang digrading | tahan umpan buah, panggil teknisi |
| Pita **kamera berhenti mengirim gambar** | tidak ada gambar lebih dari 30 detik | tekan **Sambung ulang** di kotak kamera; tidak kembali: panggil teknisi |
| **Line N sedang dinyalakan ulang** (bar berjalan) | support baru menyimpan setelan yang merestart line | tunggu |
| **Line N belum kembali** (merah) | restart lebih dari 60 detik | panggil support |
| Pita **Disk PC hampir penuh** (kuning) / **hampir habis** (merah) | sisa disk di bawah 15 GB / 5 GB | panggil teknisi |
| Pil **AutoERP** / **Cloud Photo** titik hijau | tersambung; jamnya = data terakhir yang sampai | tidak ada |
| Titik kuning, **Terputus sejak 13.40** | internet atau server putus; data menunggu di antrean | tidak ada, terkirim sendiri |
| **Data lama, terakhir diperbarui ...** (layar abu-abu) | konsol tidak menjawab 6 detik | jangan pakai angkanya; tunggu, atau panggil teknisi |
| Timbangan sekarang: **Stabil** / **Bergerak** | angka sudah diam / tunggu dulu | scan saat Stabil |
| **Timbangan putus** / **Timbangan error** / **Belum tersambung** | angka tidak bisa dipakai | ketik berat di popup |
| Pita oranye timbangan dummy | support menyalakan **Timbangan dummy** | jangan dipakai kerja sungguhan |
| Pita kuning **Versi vX.Y.Z siap dipasang** | versi baru sudah diunduh | §2.6 |
| Versi di bawah AutoGrade **kuning** / **merah** | lisensi hampir habis / tenggang atau habis | lapor support |

Warna tombol sama di semua tab: **hijau** = aksi utama, **merah muda** = batal, hapus, lepas,
keluar; **merah pekat** = langkah terakhir yang tidak bisa diurungkan. Pertanyaan "yakin?" selalu
di kotak tengah layar: **Batal** sudah terpilih, jadi Enter yang tidak disengaja membatalkan.

### 1.5 Alur harian: AutoERP (timbangan dan scan QR)

```diagram:kunjungan-truk Perjalanan satu truk, dari gerbang masuk sampai pemasok dibayar
1 datang → 2 timbang isi → buah dituang, kamera menilai → 3 timbang kosong → 4 keluar → AutoERP hitung → bayar
```

| # | Kejadian | Di konsol | Ke AutoERP |
|---|---|---|---|
| 1 | Truk tiba di gerbang | scan QR truk, atau pilih truk lalu **Catat datang** (boleh terlewat) | tidak ada |
| 2 | Timbang isi | scan lagi, atau pilih truk, isi **Bruto**, **Timbang isi** | bruto + jam masuk |
| 3 | Bongkar | truk masuk line sendiri (penugasan otomatis), atau **⋯ → Tugaskan** di kartu line | tidak ada |
| 4 | Selesai bongkar | otomatis saat timbang kosong, atau **Lepas** | total, ACC, REJ |
| 5 | Timbang kosong | scan lagi, atau **Timbang kosong** di baris truk lalu isi **Tara** | tara, neto dihitung AutoERP |
| 6 | Keluar gerbang | scan lagi, atau **Keluar** di baris truk | tidak ada (jam gerbang tetap di PC) |

**Scan QR** (kalau support menyalakan **Scanner QR**):

- Satu scan dari tab mana pun mencatat langkah berikutnya truk itu. Hasilnya popup yang menutup
  sendiri: abu **Datang**, kuning **Timbang isi**, biru **Timbang kosong**, hijau **Keluar**, merah
  untuk peringatan.
- Berat diambil dari timbangan kalau **Stabil** (atau diam 2 detik) dan minimal 1.000 kg. Kalau
  tidak, popup meminta berat: ketik lalu Enter.
- Truk yang sama di-scan lagi kurang dari 3 menit sesudah langkah sebelumnya: konsol bertanya dulu
  (kecuali untuk **Keluar**). Biasanya itu scan ganda, pilih **Batal**. Kalau memang mau dicatat,
  scan sekali lagi atau tekan **Catat**.
- Scan lebih dari 2 jam sesudah timbang kosong tidak dicatat sebagai **Keluar**, tapi sebagai
  **Datang** untuk kunjungan baru.
- Truk belum terdaftar boleh dicatat datang, tapi harus didaftarkan di **Timbangan**, bagian **Truk**,
  sebelum ditimbang.

**Penugasan otomatis** (bawaan nyala): truk yang timbang isi langsung masuk line; truk berikutnya
menunggu di **Antrean bongkar** sampai truk sebelumnya timbang kosong.

- **Tugaskan sekarang**: pasang truk ke line yang bebas tanpa menunggu urutan.
- **Lewati**: truk tidak jadi bongkar, keluar dari antrean.
- Line tidak menjawab saat truk mau dilepas: **⋯ → Lepas paksa** (hanya kalau truknya sudah selesai bongkar).

**Aturan angka:**

- Bruto dan tara di bawah 1.000 kg ditolak. Desimal boleh titik atau koma; `14.820` ditolak karena
  terbaca 14,82 kg.
- Neto selalu dihitung konsol, tidak pernah diketik.
- Truk yang timbang isi sebelum tengah malam tetap bisa ditimbang kosong sampai 12 jam sesudahnya.
- Truk yang tidak pernah **Keluar** selesai sendiri 24 jam sesudah timbang kosong (atau saat datang lagi),
  bertanda **tanpa scan 4**.
- **Batal datang** (klik dua kali dalam 5 detik): untuk truk yang salah pilih atau ditolak di gerbang.
  Tercatat di panel **Kedatangan dibatalkan**.

### 1.6 Alur harian: Kartu NFC (uji coba klien)

Dipakai hanya di PC yang pembaca kartunya hidup. Tidak ada yang dikirim ke AutoERP
(aturan 41 di `docs/rules.md`).

1. **Timbangan 1** (milik klien) mengosongkan No Grading di kartu untuk trip baru.
2. **Tap 1**: tempel kartu truk di pembaca. Truk `SPB-<nomor>` masuk line. Kartu line menulis No SPB
   di tempat plat.
3. Buah dituang dan digrading seperti biasa.
4. **Tap 2** sesudah buah habis (tidak boleh dalam 5 detik dari tap 1): line dilepas, **No Grading**
   ditulis ke kartu yang sama.
5. Grading masuk ke berkas SQLite harian yang diambil RSP lewat FTP (bentuk tabel Gradis `tbtrm` +
   `tbtrc`). Kalau saklar **Foto per grading** nyala, satu foto janjang ikut di folder FTP (§2.4).

| Pesan di tab Kartu NFC | Yang dilakukan |
|---|---|
| **SPB ... sudah selesai digrading** | kartu masih berisi No Grading lama; trip baru harus dikosongkan timbangan 1 dulu |
| **No Grading ... BELUM tertulis di kartu** | tempel lagi kartunya dalam 2 jam (buah tidak digrading ulang) |
| **FTP untuk RSP berhenti** / **belum diberi sandi** / berkas **GAGAL diperbarui** | hubungi support |
| Tabel memudar | layar gagal memuat data terbaru, alasannya tertulis di bawah |

Pembaca **dummy** (tanpa alat): ketik No SPB, atau tempel seluruh isi kartu asli, lalu Enter sama dengan menempel kartu; tombol
**Trip baru** menggantikan timbangan 1. Grading yang selesai lewat ganti hari masuk hari tap 2.

### 1.7 Kalau ada yang salah

| Gejala | Yang dilakukan |
|---|---|
| Kartu line merah, pita **AI berhenti memproses** | tahan umpan buah ke line itu, panggil teknisi |
| **Kamera tidak tersambung** atau pita kamera berhenti | **Sambung ulang** di kotak kamera; tidak kembali: panggil teknisi |
| Truk di line salah | **Lepas**, lalu **Tugaskan** truk yang benar; laporkan janjang yang sudah lewat ke support |
| Lupa menugaskan truk | janjang tercatat **Tanpa truk** di Rekap; laporkan ke support |
| Scan tidak terbaca | scan lagi |
| Popup: truk punya dua tiket terbuka | pilih barisnya di tabel Timbangan |
| **Keluar** ditolak | truk belum timbang kosong; timbang kosong dulu |
| Notifikasi **Line N tidak menjawab** saat penugasan | tugaskan truknya manual di kartu line itu sesudah line hidup |
| Tanda **Cek AutoERP** di plat | janjang datang sesudah tiket AutoERP final; lapor ke kantor |
| Layar abu-abu **Data lama** | tunggu; lebih dari beberapa menit: panggil teknisi |
| Pita lisensi kuning atau merah | lapor support |

## 2. Admin dan Support

Tab **Sistem** dan **Setelan** (di bawah garis **Support** di menu kiri) hanya untuk peran `support`.
Backend yang menjaga: operator yang memaksa membuka mendapat 403.

### 2.1 Akun dan peran

| Sumber akun | Dibuat di | Lupa sandi |
|---|---|---|
| AutoERP (DocType `AutoGrade Operator`) | AutoERP, turun ke PC sekitar 5 menit | ganti di AutoERP |
| Lokal (PC ini saja, tidak naik ke AutoERP) | **Setelan → Akun** → **Tambah akun** | **Ganti sandi** di Setelan → Akun |

- Dua akun bawaan tiap PC: `operator@autograde.local` dan `support@autograde.local`, sandinya beda
  tiap PKS (dibuat saat pasang PC, §3.4).
- Peran: **operator** (Grading, Timbangan, Rekap, dan Kartu NFC kalau dipakai) dan **support**
  (semua itu plus Sistem dan Setelan).
- Akun Lokal punya tombol **Ganti sandi**, **Matikan / Aktifkan**, **Jadikan support / operator**;
  tombolnya langsung bekerja, tanpa bilah Simpan. Akun AutoERP diurus di AutoERP. Sandi tidak bisa
  dilihat, yang disimpan cuma hash-nya.
- Akun dari AutoERP hanya diterima untuk peran di `ERP_ALLOWED_ROLES` (bawaan `support`).
- Semua perubahan akun tercatat di **Sistem → Log**.

### 2.2 Tab support

| Tab | Isi |
|---|---|
| **Sistem → Log** | ERROR dan WARNING konsol dan ketiga line, 180 hari, bertahan lewat restart; saring **Semua / WARNING / ERROR**; sandi tertulis `«ditutup»` |
| **Sistem → Antrean** | empat kartu: **Antrean line ke konsol** (selebar layar, di atas), **Antrean ERP**, **Manifest R2**, **Foto training**. Antrean punya tombol **Kirim Ulang** |
| **Sistem → Diagnostik** | per line: kamera, fps, frame hilang, putus-nyambung, GPU, PLC, disk, worker |
| **Sistem → Versi & pembaruan** | versi, lisensi, **Pasang sekarang** (§2.6); versi dan lisensi juga tampil di kepala tab Sistem |
| **Setelan** | menu samping (§2.3) |

Di Diagnostik, **Janjang tak tersimpan** dan **TP telat** harus **0**. Di atas nol: panggil teknisi.

**Impor CSV** (kepala tab Rekap, support saja): memasukkan lagi CSV **Per janjang** hasil **Unduh CSV**,
misalnya untuk pindah PC. Tekan **Periksa** dulu; satu baris salah menolak seluruh berkas. Berkas yang
sudah disimpan ulang dari Excel ditolak. Salah impor: **Batalkan** di daftar Impor sebelumnya.

### 2.3 Setelan

Setelan punya **menu samping**. Item yang berisi beberapa bagian menampilkan satu tab per bagian.
Item dan tab terakhir diingat browser.

| Item menu | Tab di dalamnya | Isi |
|---|---|---|
| **Deteksi** | Ambang & ukuran, Garis & area, Model Deteksi | ambang keyakinan (0 sampai 1), ukuran minimum (piksel), tombol **Kirim ulang ke line**; **garis capture** (kapan janjang difoto, `0` = tanpa garis), **kotak area deteksi** (di mana; kosong = bawaan `.env`, tombol **Kembalikan ke bawaan**); model YOLO per line |
| **Kamera & line** | Sumber Kamera, Setelan Kamera, Tampilan | sumber gambar (kamera, webcam, video, foto); nilai kamera Hikrobot (baca saja, mengubah masih lewat MVS); arah conveyor, tampilkan garis dan kotak, ukuran tulisan label |
| **Truk & antrean** | Penugasan line, Scanner QR | saklar penugasan otomatis dan line yang dipakai; kolom scan QR (nyalakan sesudah scanner dicolok) |
| **Hari kerja & slip** | Slip grading, Hari kerja | tombol **Cetak** slip di tab Rekap; jam mulai hari kerja (bawaan 00:00, berlaku untuk data berikutnya) |
| **Akun** | | daftar akun dan tombolnya (§2.1) |
| **Mode dev & alat uji** | Mode dev, Uji PLC, Rekam Video (Demo di konsol demo) | §2.4; uji coil PLC per line; rekam video per line |
| **Kartu NFC & FTP** | Kartu NFC, FTP untuk RSP | §2.4 |
| **Alur truk** | | §2.4 |
| **Danger Zone** | | §2.5 |

**Satu bilah Simpan** di bawah layar menyimpan semua setelan. Bilah ini cuma muncul kalau ada yang
berubah, menulis jumlahnya, dan punya **Batal** (kembali ke nilai tersimpan) dan **Simpan**. Titik
kuning di menu = ada ubahan belum disimpan; titik merah = nilai ditolak. Yang tidak lewat bilah ini:
Sumber Kamera, Model Deteksi, Uji PLC, Rekam Video, tombol Akun, dan Danger Zone (tombol dan
konfirmasi sendiri).

Setelan deteksi dan kamera langsung dikirim ke tiga line dan menang atas `.env`. Notifikasi kuning
menyebut line yang belum menerima; nilainya dikirim lagi saat line itu hidup, atau tekan **Kirim
ulang ke line**. Menyimpan **Sumber Kamera** atau **Model Deteksi** merestart line itu sekitar 10
detik; jangan saat truk sedang dibongkar. Rekaman video tidak pernah dihapus otomatis.

### 2.4 Developer: Mode dev, Kartu NFC & FTP, Alur truk

Aturan 41, 42, dan 43 di `docs/rules.md`. Nilai yang disimpan dari layar ini menang atas `.env`,
bertanda lencana **Diubah**; tombol **Pakai bawaan PC** di sebelahnya mengembalikannya ke `.env`.
Setiap perubahan tercatat di Sistem → Log.

| Bagian | Isi |
|---|---|
| **Mode dev** | angka keyakinan di kotak janjang; untuk menyetel ambang, bukan untuk operator |
| **Timbangan dummy** (tab Mode dev) | scan menyimpan 30.000 kg isi dan 10.000 kg kosong, tetap dikirim ke AutoERP, pita oranye di semua tab. Matikan sebelum kerja sungguhan |
| **Kartu NFC** | **Pembaca kartu** (Mati / Dummy), **Kode alat** (1 sampai 8 huruf/angka), **Format nomor grading** (contoh nomor tampil langsung, tombol **Lihat token**), saklar **Foto per grading** (bawaan nyala) |
| **FTP untuk RSP** | **FTP nyala**, user, **Sandi FTP baru** (tidak pernah ditampilkan; kosongkan untuk tetap memakai yang lama; tanpa sandi FTP tidak menyala), port. Port pasif dan alamat tetap dari `.env` |
| **Alur truk** | **AutoERP (timbangan dan scan QR)** atau **Kartu NFC**. Kartu NFC menyembunyikan tab Timbangan (beserta Truk), kartu Timbangan sekarang, Antrean bongkar, kolom scan, pilihan truk di kartu line, status AutoERP di atas, dan item Setelan Truk & antrean. Tidak ada data yang dihapus. Pindah ke Kartu NFC minta konfirmasi dulu: truk yang belum timbang kosong tidak bisa diselesaikan dari layar sampai alur dikembalikan. Bawaan: Kartu NFC kalau pembaca hidup |

**Format No Grading**: token `{ALAT}`, `{YYYY}`, `{YY}`, `{MM}`, `{DD}`, `{YYMMDD}`, `{YYYYMMDD}`,
`{NNN}` (jumlah N = jumlah digit urut). Wajib ada tahun dan nomor urut; selain token cuma huruf
besar, angka, `-`, `_`, `/`; maksimal 32 huruf. Bawaan `{ALAT}-{YYMMDD}-{NNN}`.

- Dengan tanggal lengkap, nomor urut mulai dari 1 tiap hari kerja. Dengan tahun saja, nomor urut
  lanjut sepanjang tahun (bentuk Gradis: `22{YY}02{NNNNNN}` menjadi `222602000001`, dan seterusnya).
- Nomor tidak pernah terbit dua kali, walau format diganti. Tidak ada nomor bebas = tap 2 ditolak,
  ganti formatnya. Format yang ditolak ditulis merah dengan awalan **Tidak bisa disimpan:**.
- Kode alat, format, dan mematikan pembaca ditolak selama trip kartu masih di line.
- Kode alat baru berlaku untuk trip berikutnya; hari itu bisa punya dua berkas.
- Sebelum turun ke versi konsol yang lebih lama, kembalikan format tahunan ke format bertanggal lengkap.

**Berkas untuk RSP**: satu berkas SQLite per hari kerja, `grading_<KODE>_<YYYYMMDD>.sqlite`, berisi
tabel Gradis `tbtrm` dan `tbtrc` (satu baris tiap tabel per trip selesai). Kalau tap memakai isi kartu
asli, kartu supplier luar tercatat sebagai tiket timbangan (`vbwticket`, yang lain No SPB di `spbno`),
dan plat serta kode supplier dari kartu ikut terisi. Dengan **Foto per grading**
nyala, tiap trip juga punya `gradingphoto/<No Grading>.jpg` di folder FTP yang sama, dan namanya
tertulis di kolom `photo`. No Grading yang memuat `/` tidak mendapat foto. Matikan saklarnya kalau
RSP tidak mengambil foto.

Tab **Demo** hanya muncul di konsol demo (`DEMO_MODE`), tidak pernah di pabrik. Di sana Mode dev,
Kartu NFC (termasuk Foto per grading), dan FTP cuma bisa dilihat: **setelan NFC tidak bisa disimpan**,
contoh nomor tetap tampil. Satu-satunya yang boleh diubah akun support adalah **Alur truk** (kembali
ke bawaan tiap reset harian). Tab Kartu NFC selalu tampil (pembaca dummy).

- **Demo manual di browser ini**: simulasi berhenti, layar menampilkan data server. Pengunjung lain
  tetap melihat simulasi; dua orang di Demo manual melihat data yang sama.
- Kartu line mendapat tombol **Kirim 10 janjang** (maks 100 kali di antara dua reset).
- Satu trip kartu dimainkan dari strip demo di atas kartu line (Demo manual nyala, Alur truk = Kartu
  NFC): **Simulasi timbangan 1 klien**, **Tempel kartu di AutoGrade (tap 1 / tap 2)** dua kali,
  **Simulasi timbangan 2 klien**, dan **Panduan demo**.
- **Reset demo** menghapus trip kartu, janjang demo, dan kartu dummy; jalan sendiri tiap ganti hari kerja.

Konsol demo di server dan pembaruannya sesudah tiap tag: `docs/runbooks/2026-09-28-konsol-demo-droplet.md`.

### 2.5 Danger Zone

Item merah paling bawah di menu Setelan. Tiap tombol membuka panel: apa yang hilang, **hambatan** merah (tombol
eksekusi tidak muncul), dan peringatan kuning. Hapus wajib mengetik `HAPUS`.

| Aksi | Yang terjadi |
|---|---|
| **Restart semua line** | ketiga line mati sekitar 10 detik |
| **Logout paksa semua akun** | semua sesi berakhir, termasuk akunmu |
| **Hapus rekaman video** | rekaman di `videos/` hilang |
| **Hapus data transaksi** | grading, foto, timbangan, antrean, log hilang; truk, akun, setelan tetap |
| **Hapus semua data** | di atas + akun lokal, truk, supplier; setelan tetap, akun bawaan dibuat ulang |

**Ditolak kalau**: ada line yang tidak menjawab, truk terpasang di line, janjang belum sampai ke
konsol, truk sudah timbang isi tapi belum timbang kosong (12 jam terakhir), atau antrean ERP belum
kosong. Data di AutoERP, foto di R2, setelan, `.env`, lisensi, dan backup harian (§3.5) tidak pernah
tersentuh; backup harian itulah penyelamat salah klik. Line
menghapus fotonya sendiri saat menyala lagi, jadi kartunya bisa OFFLINE beberapa menit.

### 2.6 Lisensi dan Update now

**Lisensi**

- Token diterbitkan di **AutoERP** (DocType `AutoGrade Licence`, Administrator), dipasang teknisi
  dengan `autograde licence <token>` (§3.2).
- Status terlihat di bawah tulisan AutoGrade (semua akun) dan di Sistem → Versi & pembaruan.
- Masa tenggang: grading tetap jalan. Habis: inferensi berhenti dan heartbeat PLC jatuh.
- Status **Mati. Token ada, tapi saklar lisensi di konsol belum menyala**: `LICENSE_ENABLED` tidak
  sampai ke blok konsol di compose host.

**Update now (Pasang sekarang)**

1. Pita kuning **Versi vX.Y.Z siap dipasang** muncul sesudah PC mengunduh dan memeriksa versi baru.
2. Ketuk pita, lalu **Pasang sekarang**. Konsol menyebut truk di line, melepasnya, dan mengirim rekapnya.
3. Layar penuh menutup tombol sekitar 2 menit. Jangan matikan PC.
4. Notifikasi hijau = terpasang. Merah = gagal dan sistem kembali ke versi lama: panggil teknisi.
5. Sesudahnya tugaskan lagi truk yang belum selesai bongkar.

Line yang tidak menjawab menghentikan pemasangan: **Lepas paksa** di line itu, lalu tekan lagi.
Tanpa ditekan, versi baru terpasang sendiri saat **Start** pagi berikutnya. Tombolnya cuma ada di
PC yang punya penunggu pembaruan (`../docs/FACTORY-PC.md` di workspace sawit).

## 3. Teknis

Bagian ini cuma pegangan cepat. Rinciannya:

| Butuh | Lihat |
|---|---|
| Aturan lengkap dan alasannya | `docs/rules.md` (indeks: `CLAUDE.md` §3) |
| Desain, worker, alur data | `docs/overview.md` |
| Endpoint, event, env var | `docs/backend-overview.md` |
| Pasang dari nol (MVS, NVIDIA, firewall) | `docs/SETUP.md` |
| Perintah `make` dan test | `docs/commands.md` |
| Sumber kamera, model per line | `docs/runbooks/2026-09-21-sumber-kamera-per-line.md`, `docs/runbooks/2026-09-24-model-deteksi-per-line.md` |
| PC pabrik: launcher, penunggu update, jebakan | `../docs/FACTORY-PC.md` (workspace sawit), skill `compose-host-pabrik` |
| Scanner QR | skill `scanner-qr` |
| Kontrak AutoERP | `../autoerp/docs/autograde-integration.md` |
| Membuat ulang PDF ini | `scripts/md_to_pdf.py docs/MANUAL.md` |

### 3.1 Arsitektur dan port

```diagram:arsitektur Pembagian peran: AutoGrade di PC pabrik, AutoERP di server
PC pabrik (boleh offline)                 Server
┌──────────────────────────┐   rekap    ┌────────────────────┐
│ 3 line kamera + konsol   │ ─────────▶ │ AutoERP (ERPNext)  │
│ SQLite + foto di disk    │ per truk   │ tiket → stok → bayar│
└──────────────────────────┘            └────────────────────┘
```

Satu image Docker (`ghcr.io/delta-anugrah/autograde`) dijalankan empat kali:

| Container | Port | Peran | Kalau mati |
|---|---|---|---|
| `ripe_line_1` / `_2` / `_3` | 8001 / 8002 / 8003 | kamera + AI satu line (torch, OpenCV, SDK Hikrobot) | line itu berhenti, line lain jalan |
| konsol (`palmgrade_console`; di PC Sawit `autograde-console-1`) | 8100 (image produksi), 8000 (dari source, `make up`) | layar `/console`, tanpa torch/OpenCV | layar mati; line tetap menilai dan menyimpan |

Jalan satu janjang: kamera → YOLO + ByteTrack (satu janjang dihitung sekali) → foto saat kotaknya
menyentuh garis capture → **disk dulu** (`artifacts/line-N/results/`) dan `outbox.db` → dikirim ke
konsol (`state/console.db`) → rekap per truk ke AutoERP lewat antrean sendiri. Konsol yang
memanggil AutoERP, tidak pernah sebaliknya. Rincian dan alasannya: `docs/overview.md`.

| Port | Untuk |
|---|---|
| 8001, 8002, 8003 | line 1, 2, 3 (video, `/health`, `/health/detail`) |
| 8100 | konsol (8000 kalau dari source) |
| 1025, 1026, 1027 / 1028 | PLC per line / timbangan lewat PLC (MC Protocol) |
| 2121 + pasif 30000 sampai 30009 | FTP untuk RSP (hanya PC kartu NFC; firewall: `docs/SETUP.md`) |

- NIC kamera: IP statis tanpa gateway, centang "Use this connection only for resources on its
  network". Kamera `192.168.100.10` / `.11` / `.12`. Pakai switch gigabit, **bukan splitter**.
- Laju frame Hikrobot diatur berkas `.mfs` (`config/camera/hikrobot.mfs`), bukan `CAMERA_FPS`.
  Kamera: `docs/camera-spec.md`, skill `mvs-camera`.

### 3.2 PC pabrik: launcher `autograde`

PC pabrik tidak punya source code: cuma compose, `.env`, dan data di `/opt/palmgrade/autograde`.
Akses lewat AnyDesk, atau SSH lewat ZeroTier.

| Perintah | Gunanya |
|---|---|
| `autograde` | nyalakan semua, buka layar operator (ikon START) |
| `autograde stop` / `autograde restart` | matikan / nyalakan ulang, data aman |
| `autograde status` | versi, container, kesehatan |
| `autograde logs` | log (Ctrl+C keluar) |
| `autograde kiosk` | buka layar operator saja |
| `autograde pull` | unduh versi terbaru lalu pasang |
| `autograde use vX.Y.Z` | pindah versi (naik atau mundur) |
| `autograde licence <token>` | pasang lisensi lalu buat ulang container |
| `autograde reset-data` | tampilkan apa yang akan hilang, tidak menghapus |
| `autograde reset-data-fresh` | hapus **semua** data, termasuk setelan dan lisensi (ketik `HAPUS`) |

⚠️ Ubah `.env` atau compose: wajib `autograde restart`. Reboot tidak membaca ulang `.env`.
Compose di host **tidak ikut** `autograde pull`; env atau mount baru ditambah tangan (skill
`compose-host-pabrik`). Jangan menyunting `PALMGRADE_AUTOGRADE_IMAGE` dengan tangan, pakai
`autograde use`.

**Ganti versi**: launcher menyalin database ke `state/backup/`, menyalakan versi baru, dan menunggu
sampai 90 detik sampai tiga line dan konsol menjawab. Tidak lulus: balik sendiri ke versi lama.
Riwayat di `/opt/palmgrade/logs/update.log`. Versi baru dicek dan diunduh di latar tiap jam (dan
sesudah Start), lalu dipasang lewat **Pasang sekarang** atau di Start berikutnya. Pasang PC baru dari nol: skill `install-factory-pc` di workspace sawit.

### 3.3 Dari source dan laptop: `make`

Laptop (Mac/Linux, tanpa kamera dan GPU): venv Python tanpa torch, lalu:

```bash
cp .env.example .env
make operator          # akun lokal
make demo              # data contoh, JANGAN PERNAH di PC pabrik; sesudahnya make demo-off
make console           # http://127.0.0.1:8100/console
.venv/bin/pytest tests/unit -q
```

| Perintah | Kapan |
|---|---|
| `make up` | build dan nyalakan 4 container (Linux + GPU); ulangi kalau dependency atau Dockerfile berubah |
| `make up-dev` | sama, versi CPU |
| `make start` / `make down` | nyalakan / matikan tanpa build; `make start` juga sesudah ubah `.env` |
| `make restart` / `make restart-console` | sesudah ubah kode (kode di-bind-mount); tidak membaca ulang `.env` |
| `make ps`, `make logs`, `make logs-1`, `make logs-console` | status dan log |
| `make line N=2` | satu line native dari berkas video (butuh venv penuh) |
| `make operator-docker AKSI=daftar` | akun lokal di container (`tambah`, `matikan`, `role ROLE=support`) |
| `make hash-sandi` | hash dua akun bawaan saat pasang PC |
| `make build-engine` | engine TensorRT, sekali per GPU |
| `make kiosk` | konsol layar penuh |
| `make reset-data` / `make reset-data-fresh` | lihat / hapus data |

Daftar lengkap: `docs/commands.md`. Pasang PC dari source (MVS, NVIDIA, IP kamera, firewall): `docs/SETUP.md`.

### 3.4 Kunci `.env` yang penting

Daftar lengkap dengan bawaannya: `docs/backend-overview.md` dan `.env.example`. Env var proses menang
atas `.env`; nilai yang benar-benar dipakai terlihat di `/health/detail`.

| Kunci | Isi di pabrik | Catatan |
|---|---|---|
| `APP_ENV` | `production` | menolak start kalau secret masih bawaan |
| `CAMERA_TYPE`, `LINE_N_CAMERA_SERIAL` | `hikrobot`, serial dari MVS | tanpa serial urutan kamera bisa tertukar |
| `BACKEND_URL` | `http://localhost:8100` | selalu konsol lokal, **jangan pernah** ke cloud |
| `WEBHOOK_SECRET` | `openssl rand -hex 32` | line ke konsol; sama di keempat container |
| `INTERNAL_SECRET` | `openssl rand -hex 32`, beda dari `WEBHOOK_SECRET` | perintah konsol ke line; kosong = memakai `WEBHOOK_SECRET` |
| `CONSOLE_DEFAULT_HASH`, `CONSOLE_SUPPORT_HASH` | keluaran `make hash-sandi` | tulis `$$` untuk tiap `$` |
| `FACTORY_TZ` | `Asia/Jakarta` | batas tanggal kerja |
| `CONF_THRESHOLD`, `MINIMUM_SIZE`, `ROI_*`, `GARIS_CAPTURE` | nilai awal | sehari-hari diatur dari tab Setelan |
| `ERP_URL`, `ERP_API_KEY`, `ERP_API_SECRET`, `ERP_COMPANY` | dari AutoERP | `ERP_COMPANY` = nama Company di AutoERP |
| `R2_*` | dari Cloudflare, atau kosong | kosong = foto tidak diunggah |
| `TRAINING_INBOX_*` | token khusus bucket `autograde-training`, atau kosong | foto training ke nexio |
| `UPLOAD_RETENTION_DAYS`, `UPLOAD_DISK_MIN_FREE_GB` | 180, 20 | umur foto lokal (bawaan kode 7 hari); penjaga disk |
| `DISK_PERINGATAN_GB`, `DISK_KRITIS_GB` | 15, 5 | pita disk di layar |
| `PLC_ENABLED`, `PLC_HOST`, `SCALE_PLC_*` | saat commissioning | §3.6 |
| `LICENSE_ENABLED`, `LICENSE_TOKEN` | lewat `autograde licence` | kunci privat **tidak boleh** di PC |
| `DISCORD_WEBHOOK_URL` | kanal support, atau kosong | galat sebagai ringkasan |
| `NFC_READER`, `GRADING_NO_PREFIX`, `FTP_*` | `off` kecuali PC uji coba klien | layar menang atas `.env`; `FTP_PASSIVE_PORTS`, `FTP_MASQUERADE_ADDRESS`, `FTP_BIND` cuma dari `.env` |
| `UPLOAD_API_URL` | **kosong** | penerima lama sudah pensiun |

### 3.5 Data di mana, backup, R2

| Data | Tempat |
|---|---|
| Grading, akun, truk, timbangan | `state/console/console.db` |
| Antrean ke AutoERP / manifest R2 / foto training | `erp_outbox.db` / `manifest_outbox.db` / `training_outbox.db` di folder state konsol |
| Sistem → Log | `log_kejadian.db` (konsol), `log_line.db` (tiap line) |
| Antrean line ke konsol | `state/line-N/outbox.db` |
| Foto janjang (`bbox/`, `clean/`, `thumb/`) | `artifacts/line-N/results/<tanggal>/` |
| Berkas harian kartu NFC untuk RSP | `state/console/ekspor_grading/grading_<KODE>_<YYYYMMDD>.sqlite`, foto di `ekspor_grading/gradingphoto/` |
| Lisensi | `state/line-N/license.db` |
| Backup harian konsol (7 hari terakhir) | `state/console/backup-harian/<YYYYMMDD>/` |
| Salinan sebelum ganti versi (5 terakhir) | `state/backup/` |

- Foto `bbox/` dan `thumb/` naik ke R2 tiap jam kalau `R2_BUCKET` diisi. `clean/` ke inbox training
  kalau `TRAINING_INBOX_BUCKET` diisi.
- **Backup harian**: konsol menyalin `console.db` dan `erp_outbox.db` sebagai satu set, sekali per
  tanggal (dicek tiap jam, jadi PC yang mati malam hari tetap dapat setnya), dan menyimpan 7 set
  terbaru. Danger Zone tidak menghapusnya; `autograde reset-data-fresh` ikut menghapusnya.
- Memulihkan dari backup harian: hentikan konsol, salin kedua berkas dari folder tanggal yang dipilih
  ke `state/console/`, buang berkas `-wal` dan `-shm` lama keduanya, nyalakan lagi.
- **Tidak ada backup ke luar PC.** Disk rusak: yang selamat cuma data di AutoERP dan foto di R2.
- Retensi menghapus foto lokal sesudah `UPLOAD_RETENTION_DAYS`, atau lebih awal kalau disk di bawah
  `UPLOAD_DISK_MIN_FREE_GB`. Pita disk sendiri tidak menghapus apa pun.
- Jangan pernah `docker compose down -v`.

### 3.6 AutoERP, PLC, dan timbangan

**Sambung ke AutoERP**

1. PC yang punya data truk dari stack lama: jalankan rekonsiliasi OPS-2 **sebelum** `ERP_URL` diisi
   (`make rekonsiliasi-truk-docker`, lalu `TULIS=1`). PC baru tidak perlu.
2. Minta kunci integrasi ke pemegang server. Jangan menjalankan ulang `create_integration_user`
   hanya untuk melihat kunci: itu merotasi secret.
3. Isi `ERP_URL`, `ERP_API_KEY`, `ERP_API_SECRET`, `ERP_COMPANY`, lalu `autograde restart`.
4. Tunggu satu siklus tarikan (5 menit): Timbangan, bagian Truk, terisi; Sistem → Antrean, kartu
   Antrean ERP, kosong.

Kontraknya: `../autoerp/docs/autograde-integration.md`.

**PLC dan timbangan**

- PLC Mitsubishi Q03UDECPU lewat MC Protocol, `PLC_ENABLED=true`, `PLC_HOST` = IP PLC.
- Coil OK/NG per line dan heartbeat dipatok di compose; motor fault dan E-stop (M1111) tampil
  sebagai pita merah. E-stop tidak menghentikan grading.
- Uji dari **Setelan → Mode dev & alat uji → Uji PLC**.
- Timbangan live dibaca dari register PLC (`SCALE_PLC_REGISTER`); selama kosong layar menulis
  **Belum tersambung**.
- Rincian: `docs/plc-mc-handoff.md`, `docs/plc-integration.md`, skill `plc-mc-protocol`.

### 3.7 Cek kesehatan dan masalah teknis

`curl localhost:8001/health/detail`: `camera_connected`, `gpu_available`, `plc.connected`,
`outbox_pending`, dan **`capture_save_dropped` + `tp_telat` harus 0**.

| Gejala | Sebab biasa | Tindakan |
|---|---|---|
| Layar nol, log line `HTTP 404` | `BACKEND_URL` salah port | betulkan `.env`, `autograde restart` |
| Line OFFLINE, `camera_connected: false` | MVS masih membuka kamera, kabel, IP kamera | tutup MVS, cek LED link dan IP |
| Janjang line 2 masuk kartu line 1 | `LINE_N_MACHINE_ID` kembar | beri nilai berbeda per line |
| `backend=pt` di log, bukan `tensorrt` | engine belum dibuat atau GPU beda | `make build-engine`, restart |
| `gpu_available: false` | NVIDIA Container Toolkit | ulangi `docs/SETUP.md`, tes `nvidia-smi` di container |
| Setelan `.env` tidak berlaku | env var proses menang, atau belum restart | cek `/health/detail`, `autograde restart` |
| Kartu line **Kunci ditolak** | `INTERNAL_SECRET` (atau `WEBHOOK_SECRET`) beda antar container | samakan di keempatnya, `autograde restart` |
| Antrean ERP menumpuk, 4xx | pesan ditolak AutoERP (417 = `ERP_COMPANY` salah) | betulkan, **Kirim Ulang** |
| Antrean ERP menumpuk, jaringan/5xx | AutoERP tidak terjangkau | tunggu, terkirim sendiri |
| Cloud Photo kuning | internet, kunci `R2_*`, atau `UPLOAD_API_URL` lama | kosongkan `UPLOAD_API_URL`, cek kunci |
| Disk hampir penuh | image lama, video, tanpa R2 | `docker image prune`, hapus video lama |
| Kartu merah sesudah update | versi baru gagal pada frame sungguhan | `autograde use <versi sebelumnya>` |
| **Pasang sekarang** gagal, "Pembaruan vX.Y.Z tidak selesai" | penunggu pembaruan mati atau macet | `systemctl status autograde-update.path` (harus `active`), lalu baca `/opt/palmgrade/logs/update.log` |
| Sesudah ganti versi tampilan lama | kiosk memegang halaman lama | klik layar, Ctrl+Shift+R |
| Sistem → Log "Lapor ke Discord DITOLAK" | webhook salah | isi `DISCORD_WEBHOOK_URL` baru, restart |

### 3.8 Janjang ditolak konsol

Line tidak pernah membuang janjang (aturan 31). Janjang yang dijawab konsol dengan 400/422 dicoba
tiap 10 menit tapi tidak akan sampai sendiri. Tandanya: Sistem → Antrean, kartu Antrean line ke
konsol, menulis **"N janjang DITOLAK konsol"**, dan Sistem → Log punya baris `Janjang <event_id> dari line-N (jam …)
DITOLAK konsol: <alasan>`. Selama ada, Danger Zone dan `autograde reset-data` menolak menghapus.

1. Lihat baris yang ditolak di tiap line (baca saja):

```bash
for n in 1 2 3; do docker exec ripe_line_$n python -c 'import os,sqlite3; p=next(x for x in ("/app/state/outbox.db","/app/artifacts/outbox.db") if os.path.exists(x)); print(p); [print(*r, sep=" | ") for r in sqlite3.connect(p).execute("select event_id, json_extract(payload, ?), datetime(ditolak_at, ?), last_error from outbox_events where ditolak_at is not null", ("$.timestamp", "unixepoch"))]'; done
```

2. Penyebab bisa dibetulkan: betulkan, lalu **Kirim Ulang**. Tidak bisa: simpan dulu ke berkas, satu
   per `event_id` (ganti `ripe_line_1` dan `EVENT_ID`). Berkas kosong = jangan lanjut ke langkah 3.

```bash
f=~/janjang-ditolak-EVENT_ID.json; if [ -e "$f" ]; then echo "$f sudah ada, TIDAK ditimpa"; else docker exec ripe_line_1 python -c 'import json,os,sqlite3,sys; p=next(x for x in ("/app/state/outbox.db","/app/artifacts/outbox.db") if os.path.exists(x)); db=sqlite3.connect(p); db.row_factory=sqlite3.Row; r=db.execute("select * from outbox_events where event_id=? and ditolak_at is not null", (sys.argv[1],)).fetchone(); r or sys.exit("tidak ada baris ditolak dengan event_id itu"); print(json.dumps(dict(r)))' EVENT_ID > "$f.baru" && mv "$f.baru" "$f"; rm -f "$f.baru"; fi
cat "$f"
```

3. Hapus barisnya. Hanya baris yang tercatat ditolak yang terhapus. Berkas `~/janjang-ditolak-*.json`
   itu satu-satunya salinan: jangan dihapus.

```bash
docker exec ripe_line_1 python -c 'import os,sqlite3,sys; p=next(x for x in ("/app/state/outbox.db","/app/artifacts/outbox.db") if os.path.exists(x)); db=sqlite3.connect(p); n=db.execute("delete from outbox_events where event_id=? and ditolak_at is not null", (sys.argv[1],)).rowcount; db.commit(); print(n, "baris dihapus")' EVENT_ID
```

## Riwayat Revisi

| Versi | Tanggal | Perubahan |
|---|---|---|
| 3.1 | 15 Desember 2026 | Dicocokkan dengan konsol v1.37.0: menu Grading, Timbangan (Tiket dan Truk), Rekap, Kartu NFC; tab support Sistem dan Setelan; Setelan dengan menu samping dan satu bilah Simpan; kepala halaman dan tombol Info; berkas RSP berbentuk tabel Gradis dan Foto per grading; backup harian konsol |
| 3.0 | 5 Desember 2026 | Ditulis ulang jadi satu **Panduan AutoGrade** dalam tiga bagian (Pengguna, Admin dan Support, Teknis), menggantikan tiga panduan lama; dicocokkan dengan kode |
| 2.35 | 5 Desember 2026 | Warna bingkai kartu line, saklar **Alur truk** (aturan 43), foto di Demo manual |
| 2.34 | 5 Desember 2026 | Pembaca kartu NFC bisa dihidupkan dari `.env` atau Setelan > Mode Developer; batas Demo manual |
| 2.33 | 3 Desember 2026 | Mode Developer jadi hub: Produksi (Mode dev, Timbangan dummy, Kartu NFC + FTP) dan Demo |
