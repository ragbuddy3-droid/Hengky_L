# Deploy Soalnya: Vercel (frontend) + Railway (backend)

Frontend memanggil `/api/v1/*` di domainnya sendiri, lalu Next.js meneruskannya ke backend Railway
(`rewrites` di `frontend/next.config.ts`). Bagi browser, frontend dan backend terlihat satu domain,
sehingga cookie login (`SameSite=Lax`) tetap berfungsi dan CORS tidak perlu diatur.

## 0. Persiapan

1. Push semua commit ke GitHub (`git push`).
2. Siapkan:
   - API key DeepInfra (`DEEPINFRA_API_KEY`)
   - JWT secret acak:
     ```bash
     python -c "import secrets; print(secrets.token_urlsafe(48))"
     ```

## 1. Backend di Railway

1. Buka https://railway.com → **Login with GitHub**.
2. **New Project → Deploy from GitHub repo** → pilih repo ini.
3. Klik service yang terbentuk → tab **Settings**:
   - **Root Directory**: `backend`
   - **Config File Path**: `/backend/railway.json` (config file tidak mengikuti Root Directory)
4. Tab **Variables** → tambahkan:

   | Nama | Nilai |
   |---|---|
   | `DEEPINFRA_API_KEY` | API key DeepInfra |
   | `JWT_SECRET` | hasil perintah di langkah 0 |
   | `COOKIE_SECURE` | `true` |

5. Tambah **Volume** (klik kanan di canvas project → *Volume*, atau `Ctrl+K` → "volume"):
   - hubungkan ke service backend
   - **Mount path**: `/app/data`

   Di sini SQLite, Chroma, PDF upload, dan log disimpan. Tanpa volume, semua data hilang setiap redeploy.
6. Tab **Settings → Networking → Generate Domain**. Salin URL-nya, misalnya
   `https://soalnya-backend-production.up.railway.app`.
7. Tunggu deploy selesai, lalu buka `<URL>/health`. Harus muncul `{"status":"ok", ...}`.

## 2. Frontend di Vercel

1. Buka https://vercel.com → **Continue with GitHub**.
2. **Add New → Project** → import repo ini.
3. **Root Directory**: `frontend` (framework Next.js terdeteksi otomatis).
4. **Environment Variables**:

   | Nama | Nilai |
   |---|---|
   | `BACKEND_URL` | URL Railway dari langkah 1.6, **tanpa** `/` di akhir |
   | `NEXT_PUBLIC_API_URL` | `/api/v1` |

5. **Deploy**. Setelah selesai, kamu dapat URL `https://<nama>.vercel.app`.

> Kedua variabel ini dibaca saat build. Kalau nanti diubah, lakukan **Redeploy** di Vercel.

## 3. Uji coba

1. Buka URL Vercel → daftar akun → login.
2. Upload satu PDF, tunggu statusnya *ready*.
3. Buat sesi chat dan generate soal; progres harus muncul.
4. Refresh halaman: kamu harus tetap login.

## 4. Update aplikasi

Cukup `git push` ke `main`. Railway dan Vercel akan deploy ulang otomatis.

## Batasan yang perlu diketahui

- **Timeout proxy Vercel 30 detik.** Upload dan generasi soal berjalan di background, jadi aman.
  Balasan chat yang menunggu LLM lebih dari 30 detik akan gagal; coba kirim ulang.
  Kalau stream progres generasi terputus, frontend menyambung ulang sendiri dan tetap mengecek status lewat polling.
- **Upload PDF besar** belum diuji lewat proxy Vercel. Kalau upload file besar gagal, coba file yang lebih kecil.
- **Railway trial**: kredit $5 untuk 30 hari, setelah itu Free plan hanya $1/bulan. Mulai trial dekat tanggal sidang.
