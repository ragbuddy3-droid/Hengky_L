# Deploy Soalnya ke VPS + domain gratis (DuckDNS)

Frontend (Next.js) dan backend (FastAPI) jalan di VPS lewat **pm2**, di belakang **nginx** yang sudah ada di server:

```
Browser ─HTTPS─> soalnya.duckdns.org (nginx)
                   ├─ /api/*  -> FastAPI  127.0.0.1:7100
                   └─ lainnya -> Next.js  127.0.0.1:7200
```

Port 7100/7200 dipilih karena rentang 3000-an, 5000-an dan 8000-an sudah dipakai di VPS.
Kalau mau diganti, ubah di `deploy/ecosystem.config.cjs` **dan** `deploy/nginx-soalnya.conf`.

Karena frontend dan backend berada di satu domain, cookie login (`SameSite=Lax`) langsung berfungsi dan
CORS tidak perlu diatur. SQLite, Chroma dan PDF tersimpan di `backend/data` di disk VPS.

File pendukung ada di folder [`deploy/`](deploy/): `nginx-soalnya.conf`, `ecosystem.config.cjs` (pm2), dan `update.sh`.
Contoh perintah di bawah untuk **Ubuntu/Debian**, dijalankan dari akun login-mu sendiri (yang punya `sudo`).

## 1. Domain DuckDNS

1. Buka https://www.duckdns.org lalu login (GitHub/Google).
2. Buat subdomain, misalnya `soalnya` → `soalnya.duckdns.org`.
3. Isi kolom **current ip** dengan IP publik VPS, lalu **update ip**.

## 2. Port

nginx sudah melayani aplikasi lain, jadi port 80 dan 443 seharusnya sudah terbuka.
Port 7100/7200 **tidak** perlu dibuka ke internet; hanya nginx yang mengaksesnya dari localhost.

Pastikan 7100 dan 7200 masih kosong (tidak boleh ada output):
```bash
sudo ss -tlnp | grep -E ':(7100|7200) '
```

## 3. Swap (kalau RAM ≤ 2 GB)

`next build` butuh 1–2 GB RAM. Cek dulu dengan `free -h`; kalau belum ada swap:

```bash
sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile
```
```bash
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

## 4. Install tools

Lewati yang sudah terpasang (cek dengan `node -v`, `uv --version`, `bun --version`, `pm2 -v`, `certbot --version`).

```bash
sudo apt update && sudo apt install -y git curl unzip
```

Node.js 22 (Next.js butuh Node ≥ 20.9):
```bash
curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash - && sudo apt install -y nodejs
```

uv dan bun, dipasang di `/usr/local/bin` supaya langsung ada di PATH:
```bash
curl -LsSf https://astral.sh/uv/install.sh | sudo env UV_INSTALL_DIR=/usr/local/bin UV_NO_MODIFY_PATH=1 sh
```
```bash
curl -fsSL https://bun.sh/install | sudo env BUN_INSTALL=/usr/local bash
```

pm2 dan certbot (HTTPS untuk nginx):
```bash
sudo npm install -g pm2
```
```bash
sudo apt install -y certbot python3-certbot-nginx
```

## 5. Ambil kode

```bash
cd ~ && git clone https://github.com/HengkyLaurencio/Soalnya.git
```

## 6. Secret backend

Buat JWT secret:
```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

Tulis `backend/.env`:
```bash
nano ~/Soalnya/backend/.env
```
```
DEEPINFRA_API_KEY=isi_api_key_deepinfra
JWT_SECRET=hasil_perintah_di_atas
COOKIE_SECURE=true
```
```bash
chmod 600 ~/Soalnya/backend/.env
```

`.env` tidak ikut di git, jadi aman dari `git pull`.

## 7. Build dan jalankan dengan pm2

Build lalu start keduanya (perintah yang sama dipakai setiap kali update):
```bash
bash ~/Soalnya/deploy/update.sh
```

Supaya pm2 menyalakan aplikasi lagi setelah VPS reboot (cukup sekali). Perintah ini mencetak satu baris
`sudo env PATH=... pm2 startup ...`: salin dan jalankan baris itu.
```bash
pm2 startup
```

Cek statusnya:
```bash
pm2 status
```
```bash
curl http://127.0.0.1:7100/health
```

## 8. nginx dan HTTPS

Ganti `soalnya.duckdns.org` di `deploy/nginx-soalnya.conf` dengan domainmu kalau berbeda, lalu pasang sebagai site baru.
Konfigurasi aplikasi lain di nginx tidak disentuh.

Kalau server memakai `sites-available` / `sites-enabled` (bawaan Ubuntu/Debian):
```bash
sudo cp ~/Soalnya/deploy/nginx-soalnya.conf /etc/nginx/sites-available/soalnya && sudo ln -s /etc/nginx/sites-available/soalnya /etc/nginx/sites-enabled/soalnya
```

Kalau server hanya memakai `/etc/nginx/conf.d/`:
```bash
sudo cp ~/Soalnya/deploy/nginx-soalnya.conf /etc/nginx/conf.d/soalnya.conf
```

Cek konfigurasinya dulu, baru reload. **Jangan reload kalau `nginx -t` gagal**, supaya aplikasi lain tidak ikut mati:
```bash
sudo nginx -t && sudo systemctl reload nginx
```

Pasang sertifikat HTTPS (gratis dari Let's Encrypt). Certbot menambahkan blok 443 dan redirect HTTP → HTTPS
ke file site Soalnya saja, dan memperpanjang sertifikatnya otomatis:
```bash
sudo certbot --nginx -d soalnya.duckdns.org
```

## 9. Uji coba

1. Buka `https://soalnya.duckdns.org` → daftar akun → login.
2. Upload PDF, tunggu statusnya *ready*.
3. Buat sesi chat dan generate soal; progres harus muncul.
4. Refresh halaman: kamu harus tetap login.

## Update aplikasi

Di laptop: `git push origin main`. Lalu di VPS, satu perintah ini melakukan `git pull`, build, dan restart:
```bash
bash ~/Soalnya/deploy/update.sh
```

Kalau `deploy/nginx-soalnya.conf` ikut berubah, salin manual ke lokasi di langkah 8. File yang terpasang sudah
diubah certbot, jadi jangan ditimpa begitu saja: tambahkan perubahannya ke file yang ada.

## Perawatan

Log:
```bash
pm2 logs soalnya-backend
```
```bash
pm2 logs soalnya-frontend
```

Restart manual:
```bash
pm2 restart soalnya-backend soalnya-frontend
```

**Backup**: semua data ada di `~/Soalnya/backend/data` (database, Chroma, PDF, JWT secret cadangan).
Salin folder itu secara berkala, misalnya dengan `scp -r` ke laptop.

**Memindahkan data lokal** (opsional, misalnya akun dan dokumen hasil eksperimen): `pm2 stop soalnya-backend`,
salin isi `backend/data` dari laptop ke `~/Soalnya/backend/data` di VPS, lalu `pm2 start soalnya-backend`.
