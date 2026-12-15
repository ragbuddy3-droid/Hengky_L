# Daftar Gambar yang Diperlukan — Manual Book Soalnya

## Status (19 Okt 2026)

Semua screenshot aplikasi sudah diambil otomatis (Edge headless, 1440×900, skala 2× ≈ 2880 px lebar, tema terang) dengan akun contoh **Guru Contoh** dan buku *Pendidikan Pancasila Kelas 6 SD*. Hasilnya: 13 soal (5 soal C3 bab 2 + 8 soal level beragam).

**Masih perlu disiapkan sendiri:**
- **3.1** Halaman API key DeepInfra. Ini akun pribadi kamu, jadi tidak saya buka; jangan lupa blur key-nya.
- **Logo universitas** dan **data cover**.

**Catatan:**
- **3.2 dan 3.4** (terminal) dirender ulang dari log asli server pada sesi ini, bukan tangkapan jendela terminal langsung. Silakan ganti dengan screenshot terminal sendiri bila perlu.
- **Diagram** 1.1 dan 6.1–6.3 dibuat di tahap desain.
- Semua soal contoh berstatus **Final**, jadi belum ada contoh soal **Perlu Tinjauan** atau soal yang melalui perbaikan.

Simpan semua file di `docs/manual/img/` dengan nama persis seperti kolom **File**.

## Panduan pengambilan screenshot

- **Ukuran jendela browser:** 1440 × 900 (desktop). Zoom browser 100%.
- **Tema:** Terang (kecuali gambar khusus tema gelap).
- **Data contoh:** pakai satu buku contoh yang sama di semua gambar (misalnya buku IPAS SD Kemendikbud), akun contoh dengan nama netral (misalnya "Guru Contoh"), dan minimal 10–20 soal di Bank Soal.
- **Format:** PNG. Jangan dikompres ke JPG supaya teks tetap tajam saat dicetak.
- **Privasi:** samarkan API key, email pribadi, dan password.
- **Callout (kotak/nomor merah):** tidak perlu digambar sendiri. Cukup screenshot polos, nanti callout ditambahkan saat desain sesuai nomor di tabel manual.

## A. Screenshot aplikasi & instalasi

| No | File | Halaman / sumber | Kondisi yang harus terlihat | Callout | ✔ |
|---|---|---|---|---|---|
| 3.1 | `03-01-deepinfra-api-key.png` | deepinfra.com/dash/api_keys | Daftar API key. **Nilai key diblur.** | – | ☐ |
| 3.2 | `03-02-backend-running.png` | Terminal backend | `uv run uvicorn ...` → `Uvicorn running on http://127.0.0.1:8000` dan `Application startup complete` | – | ✅ |
| 3.3 | `03-03a-health.png` + `03-03b-docs.png` | `localhost:8000/health` + `/docs` | Respons JSON `{"status":"ok",...}` dan halaman Swagger (2 file terpisah) | – | ✅ |
| 3.4 | `03-04-frontend-running.png` | Terminal frontend | `bun dev` → `Local: http://localhost:3000`, `Ready` | – | ✅ |
| 4.1 | `04-01-layout.png` | `/chat` (login) | Sidebar lengkap + Riwayat Chat berisi beberapa sesi + kartu akun | 1–7 | ✅ |
| 4.2 | `04-02-login.png` | `/login` | Halaman penuh, form kosong | 1–6 | ✅ |
| 4.3 | `04-03-register.png` | `/register` | Form terisi, indikator kekuatan password terlihat (misalnya "Sedang") | – | ✅ |
| 4.4 | `04-04-guest-full.png` (+ `04-04-guest-sidebar.png` crop) | `/chat` (mode tamu) | Sidebar dengan banner tamu, **Mode tamu**, tombol Masuk/Daftar | – | ✅ |
| 4.5 | `04-05-documents.png` | `/documents` | Minimal 3 buku: Siap, Diproses, Gagal | 1–6 | ✅ |
| 4.6 | `04-06-upload-modal.png` | `/documents` → **Unggah Buku** | File PDF sudah dipilih, Mata pelajaran terisi | – | ✅ |
| 4.7 | `04-07-document-detail.png` | `/documents/[id]` | 4 kotak statistik + daftar Potongan Teks, satu potongan terbuka | – | ✅ |
| 4.8 | `04-08-new-chat.png` | `/chat` | Dropdown **Sumber soal** terbuka + chip contoh | – | ✅ |
| 4.9 | `04-09-chat-progress.png` | `/chat/[id]` saat proses | Progress bar + nama tahap; panel kanan menampilkan status campuran (Menulis, Memvalidasi, Lolos) | 1–6 | ✅ |
| 4.10 | `04-10-chat-result.png` | `/chat/[id]` setelah selesai | Pesan "Berhasil membuat N soal!" + daftar soal | – | ✅ |
| 4.11 | `04-11-params-popover.png` | `/chat/[id]` → **Atur parameter** | Jumlah 5, Level C3, Bab terpilih, baris "Pesan yang dikirim" | – | ✅ |
| 4.12 | `04-12-preview-drawer.png` | `/chat/[id]` → klik soal di panel kanan | Drawer Pratinjau Soal terbuka | – | ✅ |
| 4.13 | `04-13-question-bank.png` | `/questions` | Statistik, sebaran Bloom, filter, kartu soal (gunakan data yang memiliki Final dan Perlu Tinjauan) | 1–5 | ✅ |
| 4.14 | `04-14-export-menu.png` | `/questions` → **Ekspor (N)** | Menu 3 pilihan terbuka | – | ✅ |
| 4.15 | `04-15-detail-qa.png` | `/questions/[id]` tab **Soal & Jawaban** | Kunci, penjelasan, poin pengetahuan, referensi | – | ✅ |
| 4.16 | `04-16-detail-source.png` | tab **Sumber** | Bukti grounding + potongan teks dengan Hal. N | – | ✅ |
| 4.17 | `04-17-detail-validation.png` | tab **Validasi** | Pilih soal yang pernah diperbaiki (ada Percobaan 1 & 2) + tabel aspek juri | – | ✅ |
| 4.18 | `04-18-detail-prompt.png` | tab **Jejak Prompt** | Satu entri terbuka, mode **Prompt** atau **Output terstruktur** | – | ✅ |
| 4.19 | `04-19-settings.png` | Kartu akun → **Pengaturan** | 4 file: `04-19a`…`04-19d-settings.png` (Profil, Keamanan, Tampilan, Akun) | – | ✅ |
| 5.1 | `05-01-export-result.png` | VS Code / editor Markdown | File `bank-soal-*.md` dengan pratinjau | – | ✅ |

### Opsional (menambah nilai tampilan)

| No | File | Kondisi | ✔ |
|---|---|---|---|
| 4.20 | `04-20-dark-mode.png` | Halaman Bank Soal / Percakapan dalam tema gelap | ✅ |
| 4.21 | `04-21-mobile.png` | Tampilan ponsel (375 px), sidebar terbuka | ✅ |
| 7.1 | `07-01-server-error.png` | Alert "Server tidak merespons" (backend dimatikan) | ✅ |
| 7.2 | `07-02-document-failed.png` | Kartu buku berstatus Gagal beserta pesan errornya | ✅ |

## B. Diagram (dibuat saat tahap desain, SVG)

| No | File | Isi |
|---|---|---|
| 1.1 | `diagram-alur-penggunaan.svg` | Masuk → Unggah → Siap → Chat → Tinjau → Bank Soal → Ekspor |
| 6.1 | `diagram-arsitektur.svg` | Browser ↔ FastAPI/LangGraph ↔ SQLite, ChromaDB, bge-m3, DeepInfra (Qwen3 & DeepSeek-V4) |
| 6.2 | `diagram-ingestion.svg` | PDF → Ekstraksi → Pembersihan → Deteksi bab → Chunking 1000/150 → Kategori → Embedding |
| 6.3 | `diagram-pipeline.svg` | Analisis → Bloom → Rencana → Kerangka → Tulis → Validasi 3 lapis → Perbaikan → Top-up → Simpan |

## C. Aset lain

| Aset | File | Sumber | ✔ |
|---|---|---|---|
| Logo Soalnya | `logo-soalnya.svg` | Disalin dari `frontend/src/app/icon.svg` | ✅ |
| Logo universitas | `logo-universitas.png` | Disiapkan sendiri (PNG transparan, ≥ 600 px) | ☐ |
| Data cover | — | Nama, NIM, pembimbing + gelar, prodi, fakultas, universitas, tahun, judul skripsi | ☐ |
