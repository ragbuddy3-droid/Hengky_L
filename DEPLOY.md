# Publish Soalnya ke Server

Soalnya bisa dipublish ke server mana pun (VPS, server kampus, atau cloud) yang bisa menjalankan Python dan Node.js.
Aplikasi terdiri dari dua proses: **backend** (FastAPI) dan **frontend** (Next.js).

## 1. Kebutuhan

- Python 3.11+, Node.js 20+, [uv](https://docs.astral.sh/uv/), [bun](https://bun.sh), dan Git
- RAM minimal 2 GB (build frontend membutuhkan 1–2 GB; tambahkan swap bila kurang)
- API key [DeepInfra](https://deepinfra.com)

## 2. Ambil kode

```bash
git clone <alamat-repositori> soalnya
cd soalnya
```

## 3. Konfigurasi backend

Salin `backend/.env.example` menjadi `backend/.env`, lalu isi:

```
DEEPINFRA_API_KEY=isi_api_key_deepinfra
JWT_SECRET=string_acak_yang_panjang
COOKIE_SECURE=true
```

- `JWT_SECRET` bisa dibuat dengan `python3 -c "import secrets; print(secrets.token_urlsafe(48))"`.
- `COOKIE_SECURE=true` hanya bila aplikasi diakses lewat HTTPS.
- Bila frontend dibuka dari domain yang berbeda dengan backend, tambahkan domain frontend ke `cors_origins` di `backend/configs/settings.yaml`.

## 4. Jalankan backend

```bash
cd backend
uv sync --no-dev
uv run fastapi run --host 0.0.0.0 --port 8000
```

Gunakan satu worker saja, karena pemrosesan buku dan pembuatan soal berjalan sebagai background task di dalam proses yang sama.
Cek dengan membuka `http://<server>:8000/health`; hasilnya harus `"status":"ok"`.

## 5. Build dan jalankan frontend

Alamat API dimasukkan saat build, jadi isi dulu `frontend/.env.local`:

```
NEXT_PUBLIC_API_URL=http://<alamat-backend>:8000/api/v1
```

Bila frontend dan backend disajikan di domain yang sama (backend di path `/api`), cukup isi `NEXT_PUBLIC_API_URL=/api/v1`.

```bash
cd frontend
bun install
bun run build
bun run start -- -p 3000
```

## 6. Agar tetap berjalan

- Jalankan backend dan frontend dengan process manager (misalnya pm2, systemd, atau supervisor) agar otomatis menyala lagi setelah server restart.
- Arahkan domain ke server dan pasang HTTPS sesuai infrastruktur yang digunakan.

## Update aplikasi

```bash
git pull
cd backend && uv sync --no-dev
cd ../frontend && bun install && bun run build
```

Lalu restart kedua proses.

## Backup

Semua data (database SQLite, vektor ChromaDB, PDF yang diunggah, dan cadangan JWT secret) ada di `backend/data`.
Salin folder ini secara berkala.
