<!--
Naskah Panduan Soalnya (gaya majalah, versi ringkas).
Build: node build-pdf.mjs  ->  Manual-Book-Soalnya.pdf
Bab 1–6 untuk pengguna, Bab 7–8 untuk developer.
Konvensi:
  # Judul            = bab baru (nomor otomatis)
  :::lead ... :::    = kalimat pembuka bab (juga dipakai di Daftar Isi)
  :::split ... :::   = gambar di kiri, teks di kanan
  :::cards ... :::   = daftar fitur dua kolom
  :::legend ... :::  = keterangan nomor pada gambar tepat di atasnya
  :::warn ... :::    = catatan perhatian
  Beberapa gambar dalam satu paragraf = ditampilkan berdampingan.
  Nomor pada gambar diatur di design/markers.json.
  Data cover ada di design/cover.json.
-->

# Kenalan dengan Soalnya

:::lead
Unggah buku pelajaran, ketik "Buatkan 5 soal C3 bab 2", lalu Soalnya menyiapkan soal beserta kunci jawabannya.
:::

## Apa itu Soalnya?

**Soalnya** adalah aplikasi web yang membantu kamu membuat soal dari buku pelajaran berformat PDF. Sebelum menulis soal, Soalnya **mencari bagian buku yang paling relevan** lebih dulu. Dari bagian itulah AI menyusun soal, jadi isinya tetap sejalan dengan buku.

Setelah jadi, setiap soal diperiksa otomatis. Soal yang lolos diberi label **Final**. Soal yang masih punya catatan diberi label **Perlu Tinjauan**, supaya kamu tahu mana yang perlu dibaca ulang.

## Apa saja yang bisa dilakukan di Soalnya?

:::cards
- **Unggah buku PDF.** Soalnya langsung membaca isi buku supaya bisa dicari.
- **Minta soal lewat chat.** Cukup tulis permintaanmu seperti sedang mengobrol.
- **Atur tingkat kesulitan.** Pilih level C1 sampai C4 sesuai kebutuhan.
- **Perbaiki dan tanyakan soal.** Minta soal diubah atau tanyakan alasan jawabannya.
- **Pemeriksaan otomatis.** Soal dicocokkan dengan isi buku, lalu dinilai oleh AI juri.
- **Simpan dan unduh.** Semua soal tersimpan di Bank Soal dan bisa diunduh kapan saja.
:::

## Apa arti level C1–C4?

Level ini berasal dari **Taksonomi Bloom**, cara mengelompokkan soal berdasarkan jenis berpikir yang dibutuhkan untuk menjawabnya. Semakin tinggi levelnya, semakin dalam pemahaman yang diperlukan.

| Level | Artinya | Contoh soal |
|---|---|---|
| **C1 Mengingat** | Menyebutkan kembali fakta dari buku | Sebutkan bunyi sila pertama Pancasila! |
| **C2 Memahami** | Menjelaskan dengan kata-kata sendiri | Jelaskan maksud musyawarah untuk mufakat! |
| **C3 Mengaplikasikan** | Memakai konsep pada situasi nyata | Apa yang kamu lakukan jika temanmu berbeda pendapat saat kerja kelompok? |
| **C4 Menganalisis** | Membandingkan, mencari sebab, atau menarik hubungan | Mengapa keputusan bersama lebih baik daripada keputusan satu orang? |

Kalau kamu tidak menyebutkan level, Soalnya membuat soal dengan level campuran.

## Cara kerja Soalnya dalam enam langkah

![Alur pakai Soalnya](img/diagram-alur-penggunaan.svg)

# Mengenal Tampilan Soalnya

:::lead
Hampir semua halaman Soalnya punya susunan yang sama: menu di sebelah kiri, area kerja di sebelah kanan.
:::

![Tata letak umum Soalnya](img/04-01-layout.png)

:::legend
1. **Logo Soalnya**.
2. **Chat Baru**, untuk mulai membuat soal.
3. Menu utama: **Chat**, **Dokumen**, dan **Bank Soal**.
4. **Riwayat Chat**, berisi percakapan sebelumnya.
5. **Kartu akun**, untuk membuka pengaturan, mengganti tema, dan keluar.
6. **Area kerja**, tempat isi halaman yang sedang kamu buka.
:::

## Arti setiap label

| Label | Artinya |
|---|---|
| **Menunggu** | Buku sudah terunggah dan sedang antre untuk dibaca |
| **Diproses** | Soalnya masih membaca isi buku |
| **Siap** | Buku sudah bisa dipakai untuk membuat soal |
| **Gagal** | Buku tidak bisa dipakai. Alasannya tertulis di kartu buku (lihat Bab 6) |
| **Final** | Soal sudah lolos semua pemeriksaan |
| **Perlu Tinjauan** | Sebaiknya baca ulang soal ini sebelum dipakai |

## Pengaturan akun

![Profil](img/04-19a-settings.png) ![Keamanan](img/04-19b-settings.png)

![Tampilan](img/04-19c-settings.png) ![Akun](img/04-19d-settings.png)

Klik **kartu akun** di pojok kiri bawah, lalu pilih **Pengaturan**. Ada empat tab:

- **Profil**, untuk mengganti nama. Email tidak bisa diubah karena dipakai untuk masuk.
- **Keamanan**, untuk mengganti password.
- **Tampilan**, untuk memilih tema terang, gelap, atau mengikuti pengaturan perangkat.
- **Akun**, untuk menghapus akun. Masukkan password, ketik **HAPUS**, lalu klik **Hapus akun permanen**. Semua buku, percakapan, dan soal milikmu ikut terhapus dan tidak bisa dikembalikan.

Dalam mode tamu, hanya tab **Tampilan** yang tersedia.

## Mode gelap dan tampilan ponsel

![Tampilan gelap](img/04-20-dark-mode.png) ![Percakapan di ponsel](img/04-21-mobile.png) ![Menu di ponsel](img/04-21b-mobile-menu.png)

Untuk mengganti tema, klik **kartu akun** di pojok kiri bawah, lalu pilih tema terang atau gelap. Di halaman **Masuk**, gunakan tombol tema di pojok kanan atas.

Soalnya juga bisa dibuka di ponsel. Menu samping disembunyikan agar layar lebih lega. Ketuk tombol **☰** di pojok kanan atas untuk membukanya, lalu ketuk **✕** untuk menutupnya lagi.

# Membuat Soal Pertama di Soalnya

:::lead
Dari masuk sampai soal siap dipakai, kamu cukup melewati lima langkah.
:::

## Langkah 1 · Masuk ke Soalnya

![Halaman Masuk](img/04-02-login.png) ![Halaman Daftar](img/04-03-register.png)

:::legend
1. Kolom **Email** dan **Password**.
2. **Ingat saya selama 30 hari**, agar tidak perlu masuk lagi.
3. Tombol **Masuk**.
4. **Daftar gratis**, untuk membuat akun baru.
5. **Lanjut tanpa login**, untuk mencoba sebagai tamu.
6. Tombol untuk mengganti tema terang atau gelap.
:::

Sudah punya akun? Isi **Email** dan **Password**, lalu klik **Masuk**. Belum punya? Klik **Daftar gratis**. Kalau hanya ingin mencoba, klik **Lanjut tanpa login**.

## Mencoba sebagai tamu

![Tampilan mode tamu](img/04-04-guest-full.png)

Mode tamu cocok untuk mencoba Soalnya tanpa mendaftar. Bedanya dengan akun biasa:

- Tamu hanya bisa mengunggah **1 buku**, membuat **1 percakapan**, dan meminta soal **1 kali**. Kalau prosesnya gagal karena gangguan sistem, jatah itu dikembalikan.
- Tamu tetap bisa membuka **Dokumen** dan **Bank Soal** seperti akun biasa.
- Data tamu hanya tersimpan di browser yang sedang dipakai, dan terhapus jika tidak dipakai selama 24 jam.
- Klik **Masuk** atau **Daftar** di kartu **Mode tamu** kapan saja. Buku dan soal yang sudah kamu buat otomatis pindah ke akunmu.

## Langkah 2 · Unggah buku

![Halaman Dokumen](img/04-05-documents.png)

:::legend
1. **Unggah Buku**, untuk menambahkan buku PDF.
2. Kolom untuk mencari judul atau mata pelajaran.
3. Filter status: Semua, Siap, Diproses, dan Gagal.
4. Kartu buku, lengkap dengan status dan tanggal unggah.
5. **Buat Soal**, untuk langsung membuka chat dari buku tersebut.
6. Menu buku, untuk melihat detail atau menghapus buku.
:::

:::split
![Dialog Unggah Buku](img/04-06-upload-modal.png)

1. Buka halaman **Dokumen**, lalu klik **Unggah Buku**.
2. Pilih file PDF dengan ukuran paling besar 50 MB.
3. Isi **Mata pelajaran**, lalu klik **Unggah**.
4. Tunggu hingga status buku berubah menjadi **Siap**.
:::

Buku yang bisa dipakai adalah buku pelajaran, modul, atau LKS berbahasa Indonesia dengan minimal 10 halaman. PDF hasil scan tidak bisa dipakai, karena teksnya berupa gambar.

## Melihat isi buku

![Detail buku](img/04-07-document-detail.png)

Klik kartu buku untuk membuka halaman detailnya. Di sini kamu bisa melihat jumlah bab yang dikenali dan potongan-potongan teks hasil bacaan Soalnya. Halaman ini berguna untuk memastikan Soalnya membaca bukumu dengan benar sebelum membuat soal.

## Langkah 3 · Minta soal

Klik **Chat Baru**, pilih buku, lalu klik **Mulai Chat**. Setelah itu, ketik permintaanmu atau klik **Atur parameter** untuk memilih jumlah soal, level, dan bab. Dalam sekali permintaan, kamu bisa membuat 1–20 soal dengan level C1–C4. Kalau jumlahnya tidak disebutkan, Soalnya membuat 5 soal.

![Memilih buku](img/04-08-new-chat.png) ![Panel Atur parameter](img/04-11-params-popover.png)

| Contoh permintaan | Yang kamu dapat |
|---|---|
| `Buatkan 5 soal` | 5 soal dengan level campuran |
| `Buatkan 5 soal C2` | 5 soal level Memahami |
| `Buatkan 3 soal C4 bab 2` | 3 soal level Menganalisis dari Bab 2 |

## Langkah 4 · Tunggu sebentar

![Soal sedang dibuat](img/04-09-chat-progress.png)

:::legend
1. Nama buku yang sedang dipakai.
2. Bilah kemajuan yang menunjukkan tahap pembuatan soal.
3. Kolom untuk mengetik permintaan.
4. **Atur parameter** dan contoh permintaan.
5. Tombol kirim.
6. Panel **Soal di sesi ini**, berisi status setiap soal.
:::

Proses ini biasanya memakan waktu 1–3 menit. Sambil menunggu, kamu bisa melihat tahap yang sedang berjalan di bilah kemajuan dan status setiap soal di panel kanan.

## Langkah 5 · Lihat hasilnya

Setelah selesai, Soalnya menulis ringkasan di chat: berapa soal yang **Lolos Validasi** dan berapa yang **Perlu Tinjauan**, diikuti soal pertama. Klik **Tampilkan semua** untuk membaca seluruh soal di chat. Panel **Soal di sesi ini** di sebelah kanan berisi semua soal, lengkap dengan nomor, level, dan labelnya.

![Ringkasan hasil](img/04-10-chat-result.png)

Klik salah satu soal di panel kanan untuk membuka **Pratinjau Soal**. Di sini terlihat kunci jawaban, penjelasan, dan bagian buku yang menjadi sumbernya. Klik **Buka detail & audit** untuk melihat informasi lengkapnya (lihat Bab 5).

![Pratinjau soal](img/04-12-preview-drawer.png)

Semua percakapan tersimpan di **Riwayat Chat**. Klik salah satu percakapan untuk melanjutkannya kapan saja.

# Merevisi dan Bertanya tentang Soal

:::lead
Soal kurang pas? Minta Soalnya memperbaikinya lewat chat. Bingung dengan jawabannya? Tanyakan saja.
:::

## Sebutkan nomor soalnya

Setiap soal di sesi chat punya nomor, sesuai urutannya di panel **Soal di sesi ini**. Saat ingin mengubah atau menanyakan soal, selalu sebutkan nomornya, misalnya **soal nomor 2**, **soal no. 2**, atau **soal 2**.

## Merevisi soal

Tulis bagian yang ingin diubah. Soalnya akan memperbaiki soal itu tanpa mengganti nomornya.

| Contoh permintaan | Yang terjadi |
|---|---|
| `Soal nomor 3 terlalu mudah` | Soal 3 dibuat lebih menantang |
| `Perjelas kalimat soal nomor 1` | Kalimat soal 1 dibuat lebih jelas |
| `Sederhanakan soal 4` | Soal 4 dibuat lebih sederhana |

## Membuat ulang soal

Kalau soalnya ingin diganti sama sekali, atau levelnya ingin diubah, minta Soalnya membuat ulang.

| Contoh permintaan | Yang terjadi |
|---|---|
| `Buat ulang soal nomor 2` | Soal 2 diganti dengan soal baru |
| `Buat ulang soal nomor 2 jadi C4` | Soal 2 diganti dengan soal baru level Menganalisis |

:::warn
Setiap soal bisa direvisi atau dibuat ulang paling banyak 3 kali, dan perubahan baru bisa diminta setelah proses sebelumnya selesai.
:::

## Bertanya tentang soal

Kamu juga bisa bertanya tentang soal yang sudah jadi, misalnya `Kenapa jawaban soal nomor 1 seperti itu?` atau `Soal nomor 2 diambil dari halaman berapa?`. Soalnya menjawab berdasarkan isi buku yang menjadi sumber soal itu.

# Mengelola Soal di Soalnya

:::lead
Semua soal yang pernah kamu buat tersimpan di Bank Soal. Di sana kamu bisa mencari, memeriksa, dan mengunduhnya.
:::

## Bank Soal

![Bank Soal](img/04-13-question-bank.png)

:::legend
1. Ringkasan jumlah soal, soal Final, dan soal Perlu Tinjauan.
2. Sebaran soal per level.
3. Filter berdasarkan kata kunci, buku, level, tipe, dan status.
4. Kartu soal. Klik untuk melihat detailnya.
5. **Ekspor**, untuk mengunduh soal.
:::

## Melihat detail soal

![Soal & Jawaban](img/04-15-detail-qa.png) ![Sumber dari buku](img/04-16-detail-source.png) ![Hasil validasi](img/04-17-detail-validation.png) ![Jejak prompt](img/04-18-detail-prompt.png)

Klik kartu soal di **Bank Soal** untuk membuka halaman detailnya. Halaman ini terbagi menjadi empat tab:

- **Soal & Jawaban**, berisi soal, kunci jawaban, dan penjelasan. Gunakan tombol salin untuk menyalin soal atau kunci jawabannya.
- **Sumber**, berisi kutipan dari buku yang dipakai untuk menyusun soal.
- **Validasi**, berisi hasil pemeriksaan otomatis beserta catatannya.
- **Jejak Prompt**, berisi catatan percakapan dengan AI saat soal dibuat. Tab ini lebih berguna untuk developer.

Klik **Buka percakapan** di pojok kanan atas untuk kembali ke chat tempat soal itu dibuat, misalnya untuk merevisinya.

## Mengunduh soal

![Menu Ekspor](img/04-14-export-menu.png) ![Hasil ekspor](img/05-01-export-result.png)

Klik **Ekspor**, lalu pilih salah satu:

- **Unduh lengkap dengan kunci jawaban**, setiap soal langsung diikuti kunci jawabannya.
- **Unduh lembar soal (kunci di akhir)**, cocok dibagikan ke siswa karena kunci jawaban dikumpulkan di bagian akhir.
- **Salin ke clipboard**, menyalin semua soal tanpa mengunduh file.

Yang diekspor adalah soal yang sedang tampil. Jadi, atur filter lebih dulu kalau hanya ingin mengekspor soal dari buku, level, atau status tertentu.

Pilihan **Salin ke clipboard** paling mudah untuk dipakai di Word: klik, lalu tempel (**Ctrl + V**) di dokumen Word. Dua pilihan lainnya mengunduh file berakhiran `.md`, yaitu file teks biasa. File ini bisa dibuka dengan Notepad, lalu isinya disalin ke Word.

## Menghapus buku dan percakapan

- **Buku:** klik menu **⋯** di kartu buku, atau tombol **Hapus** di halaman detail buku. Buku dihapus permanen **bersama semua percakapan dan soal yang dibuat dari buku itu**. Ekspor dulu soal yang masih ingin kamu simpan.
- **Percakapan:** klik menu **⋯** di samping percakapan pada **Riwayat Chat**, lalu pilih **Hapus**. Soal dari percakapan itu ikut terhapus.

Soalnya selalu meminta konfirmasi sebelum menghapus.

# Kalau Ada Masalah

:::lead
Ada yang tidak berjalan seperti biasa? Cari masalahnya di sini beserta cara mengatasinya.
:::

## Buku ditolak saat diunggah

Beberapa masalah langsung terdeteksi saat kamu menekan **Unggah**. Pesannya muncul di dialog **Unggah Buku**, dan buku tidak disimpan.

| Pesan yang muncul | Yang bisa dilakukan |
|---|---|
| Ukuran file melebihi 50 MB | Perkecil ukuran PDF, atau pisahkan buku per beberapa bab |
| Hanya file dengan ekstensi .pdf yang didukung / File bukan PDF yang valid | Pilih file berformat PDF |
| Dokumen hanya … halaman, terlalu pendek | Pastikan buku punya minimal 10 halaman |
| PDF terkunci kata sandi | Buka PDF di komputer, lalu simpan ulang tanpa kata sandi |
| PDF rusak atau tidak dapat dibaca | Pastikan file bisa dibuka di komputer, lalu simpan ulang atau unduh ulang file-nya |

## Buku berstatus Gagal

:::split
![Buku gagal diproses](img/07-02-document-failed.png)

Masalah lain baru ketahuan setelah Soalnya membaca isi buku. Buku itu tetap muncul di halaman **Dokumen** dengan label **Gagal**, dan alasannya tertulis dengan warna merah di kartu buku.
:::

| Pesan yang muncul | Yang bisa dilakukan |
|---|---|
| Teks tidak dapat dibaca. Kemungkinan PDF hasil scan | Pakai PDF asli yang teksnya bisa diseleksi |
| File ini sepertinya bukan buku pelajaran | Unggah buku pelajaran, modul, atau LKS. Pastikan **Mata pelajaran** sesuai isi buku |
| Terjadi kesalahan saat memproses buku | Hapus buku itu, lalu unggah ulang |

Hapus buku yang gagal, lalu unggah ulang setelah masalahnya diperbaiki.

## Status Diproses tidak kunjung selesai

Membaca buku tebal bisa memakan waktu beberapa menit. Status di halaman **Dokumen** diperbarui otomatis, jadi kamu cukup menunggu. Kalau statusnya tidak berubah lebih dari 15 menit, hapus buku itu lalu unggah ulang.

## Muncul pesan "Tidak dapat terhubung ke server"

![Pesan gagal terhubung ke server](img/07-01-server-error.png)

Artinya aplikasi tidak bisa menghubungi server Soalnya. Periksa koneksi internet, lalu klik **Coba lagi**. Kalau Soalnya dijalankan di komputer sendiri, pastikan backend sudah berjalan (lihat Bab 8).

## Soal berlabel Perlu Tinjauan

Label ini bukan berarti soalnya salah. Soal tersebut hanya belum lolos semua pemeriksaan otomatis. Buka detail soal, lalu lihat tab **Validasi** untuk mengetahui catatannya. Setelah itu, kamu bisa memakai soal itu apa adanya, memintanya direvisi lewat chat (lihat Bab 4), atau menyuntingnya sendiri di Word setelah diekspor. Soal tidak bisa disunting langsung di Soalnya.

## Soal lama sekali dibuat

Lama pembuatan soal dipengaruhi jumlah soal, kecepatan internet, dan antrean di layanan AI. Coba minta lebih sedikit soal sekaligus, misalnya 5 soal dulu.

## Hal-hal yang belum bisa dilakukan

| Hal | Ketentuan |
|---|---|
| **Tipe soal** | Isian Singkat, Esai Pendek, dan Esai. Pilihan ganda belum tersedia |
| **Level** | C1–C4. Level C5 dan C6 belum tersedia |
| **Jumlah soal** | 1–20 soal per permintaan |
| **Bahasa** | Soal dan tampilan menggunakan bahasa Indonesia |
| **Format unduhan** | Hanya file `.md` atau salin ke clipboard |
| **Sunting soal** | Belum bisa langsung di aplikasi. Revisi lewat chat atau sunting di Word setelah ekspor |
| **Nama percakapan** | Belum bisa diganti |
| **Lupa password** | Belum tersedia. Simpan password dengan baik atau hubungi pengelola aplikasi |
| **Sesi login** | Berlaku 7 hari, atau 30 hari jika kamu mencentang **Ingat saya** |
| **Koneksi** | Harus terhubung ke internet |

:::warn
Soal dibuat oleh AI, jadi tetap baca ulang sebelum dipakai, terutama yang berlabel **Perlu Tinjauan**.
:::

# Kebutuhan Sistem Soalnya

:::lead
Bagian ini untuk developer: spesifikasi komputer, layanan AI, dan model yang dipakai Soalnya.
:::

## Spesifikasi minimum

| Komponen | Minimum | Disarankan |
|---|---|---|
| **Sistem operasi** | Windows 10, macOS, atau Linux 64-bit | Windows 11 / macOS terbaru |
| **Prosesor** | 2 core | 4 core |
| **RAM** | 4 GB | 8 GB |
| **Ruang disk kosong** | 4 GB | 8 GB |
| **Internet** | Stabil | Broadband |
| **Browser** | Chrome, Edge, atau Firefox versi terbaru | Chrome / Edge |
| **Program** | Python 3.11+, Node.js 20+, uv, bun | Git |
| **Akun** | API key DeepInfra (biaya sesuai pemakaian) | |

Ruang disk sebagian besar terpakai untuk pustaka Python dan Node.js (±1,1 GB), cache build frontend (±1 GB), dan buku yang diunggah.

## Model AI di balik Soalnya

| Peran | Model | Berjalan di |
|---|---|---|
| **Penyusun soal**, sekaligus memeriksa jenis buku saat diunggah | Qwen/Qwen3-Next-80B-A3B-Instruct | DeepInfra (online) |
| **AI juri**, untuk menilai kualitas soal | deepseek-ai/DeepSeek-V4-Flash | DeepInfra (online) |
| **Embedding**, untuk mencari bagian buku dan mencocokkan soal dengan isi buku | BAAI/bge-m3 | DeepInfra (online) |

Semua model dipanggil lewat API DeepInfra, jadi tidak ada yang diunduh ke komputer. Model bisa diganti di `backend/configs/settings.yaml`.

# Memasang dan Menjalankan Soalnya

:::lead
Ingin menjalankan Soalnya di komputer sendiri? Cukup pasang sekali, lalu jalankan dengan dua perintah.
:::

## 1. Ambil kode sumber

Salin repositori Soalnya dengan Git, atau ekstrak file zip kode sumbernya, lalu masuk ke foldernya:

```bash
git clone <alamat-repositori-soalnya> soalnya
cd soalnya
```

## 2. Pasang program yang dibutuhkan

Pasang **Python 3.11+** (python.org) dan **Node.js 20+** (nodejs.org). Setelah itu, pasang **uv** dan **bun**. Di Windows, jalankan di PowerShell:

```bash
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
powershell -c "irm bun.sh/install.ps1 | iex"
```

Di macOS atau Linux:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
curl -fsSL https://bun.sh/install | bash
```

Tutup lalu buka lagi terminal agar perintah `uv` dan `bun` dikenali.

## 3. Isi file .env

Buat **API key DeepInfra** di deepinfra.com → API Keys. Lalu di folder `backend`, salin file `.env.example` menjadi `.env` dan isi key-nya:

```env
DEEPINFRA_API_KEY=isi_dengan_api_key_kamu
JWT_SECRET=
```

`JWT_SECRET` dipakai untuk mengamankan sesi login. Boleh dikosongkan, karena Soalnya akan membuatnya otomatis di `backend/data/.jwt_secret`.

## 4. Jalankan backend

```bash
cd backend
uv sync
uv run fastapi dev
```

Tunggu sampai muncul tulisan **Application startup complete**. Untuk memastikan backend berjalan, buka **http://localhost:8000/health** di browser. Jika muncul `"status":"ok"`, backend sudah siap. Daftar API lengkap bisa dilihat di **http://localhost:8000/docs**.

![Backend sehat](img/03-03a-health.png) ![Dokumentasi API](img/03-03b-docs.png)

## 5. Jalankan frontend

Buka terminal kedua, lalu jalankan:

```bash
cd frontend
bun install
bun dev
```

![Frontend siap di localhost:3000](img/03-04-frontend-running.png)

Buka **http://localhost:3000** di browser, dan Soalnya siap dipakai. Untuk menghentikannya, tekan **Ctrl + C** di kedua terminal.

## Mengganti alamat backend

Secara bawaan, frontend menghubungi backend di `http://localhost:8000/api/v1`. Kalau backend berjalan di alamat lain, buat file `frontend/.env.local`:

```env
NEXT_PUBLIC_API_URL=http://alamat-backend:8000/api/v1
```

Kalau frontend dibuka dari alamat selain `http://localhost:3000`, tambahkan alamat tersebut ke `cors_origins` di `backend/configs/settings.yaml`. Setelah itu, jalankan ulang backend dan frontend.

## Masalah saat instalasi

| Masalah | Penyebab dan solusi |
|---|---|
| `uv` atau `bun` tidak dikenali | Terminal belum dibuka ulang setelah pemasangan. Tutup lalu buka lagi terminal |
| `uv sync` gagal | Versi Python di bawah 3.11. Pasang Python 3.11 atau lebih baru |
| Port 8000 atau 3000 sudah dipakai | Tutup program lain yang memakai port itu, atau hentikan Soalnya yang masih berjalan di terminal lain |
| Buku gagal diproses atau soal gagal dibuat | API key DeepInfra salah atau saldonya habis. Periksa `.env` dan saldo di dasbor DeepInfra |
| Frontend menampilkan "Tidak dapat terhubung ke server" | Backend belum berjalan, atau alamatnya berbeda. Lihat bagian **Mengganti alamat backend** |

## Data dan cadangan

Semua data Soalnya tersimpan di folder `backend/data/`:

- `rag_aqg.db`, database berisi akun, buku, percakapan, dan soal.
- `chroma/`, indeks pencarian isi buku.
- `raw/`, file PDF yang diunggah.

Untuk membuat cadangan, hentikan backend lalu salin seluruh folder `backend/data/`. Untuk memulai dari awal, hentikan backend lalu hapus folder tersebut. Folder ini akan dibuat ulang saat backend dijalankan lagi.
