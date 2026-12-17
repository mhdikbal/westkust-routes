# Audit Kebocoran `/atlas/riset`, Persiapan Deploy Enclosure & Ranji 3D, dan Runbook Server + Database Non-Root

**Tanggal audit & remediasi:** 17 Desember 2026  
**Target produksi:** `https://silida.org` (VPS `origrata` / `westkust-prod`, host Nginx `/etc/nginx/conf.d/silida.conf` + Docker Compose `127.0.0.1:8084` / `voc_nginx`)  
**Kebijakan:** Tidak ada password, API key, hash, atau secret yang ditulis di dokumen ini atau dimasukkan ke Git.

---

## 0. Ringkasan Eksekusi Penutupan Kebocoran, Audit API, DB Non-Root & Update Server (17 Des 2026)

1. **Penutupan Kebocoran `/atlas/riset/*` di `voc_nginx` VPS (Selesai & Terverifikasi Live):**
   - **Akar masalah sesungguhnya:** `voc_nginx` (`nginx/nginx.conf` di `/home/ubuntu/westkust-routes/`) menyajikan seluruh direktori statis `/srv/astro/atlas/riset/` melalui `location ^~ /atlas/` **tanpa `auth_request`**, dan direktori itu menyimpan salinan statis Astro (`index.html`, `letter/`, `pelayaran-eic/`, `kargo-budak/`, serta `pemodelan/index.html`, `pemodelan/local-review-client`, dan `pemodelan/derived/`).
   - **Remediasi:** Backup dibuat di `nginx.conf.bak.20261217` pada VPS; blok `location = /_internal/research-auth-check`, `location @atlas_riset_login`, `location = /atlas/riset` (`308 https://$host/atlas/riset/`), dan `location ^~ /atlas/riset/` berproteksi `auth_request /_internal/research-auth-check;` + `error_page 401 = @atlas_riset_login;` + header `Cache-Control: private, no-store` & `X-Robots-Tag: noindex, nofollow` dipasang sebelum `location = /atlas`, lalu diuji `nginx -t` dan di-reload (`nginx -s reload`) tanpa downtime.
   - **Verifikasi live pasca-patch & pasca-update:**
     - Halaman publik tetap `200`: `https://silida.org/`, `https://silida.org/atlas/`, `https://silida.org/api/forts/`.
     - Tanpa trailing slash: `https://silida.org/atlas/riset` → `308 https://silida.org/atlas/riset/` (downgrade `301 http://` tertutup).
     - Seluruh rute riset terkunci (`302` ke `https://silida.org/atlas/accounts/login/?next=...`): `/atlas/riset/`, `/atlas/riset/letter/`, `/atlas/riset/pelayaran-eic/`, `/atlas/riset/kargo-budak/`, `/atlas/riset/pemodelan/`, `/atlas/riset/pemodelan/index.html`, `/atlas/riset/pemodelan/local-review-client`, `/atlas/riset/tema/`, dan `/atlas/linimasa/`.
2. **Audit Kebocoran API Produksi `https://silida.org` (Terverifikasi Live):**
   - Seluruh endpoint riset dan ekspor massal terblokir **`403`**: `/api/research/linimasa`, `/api/research/sankey-tema`, `/api/research/sankey-tema/rows`, `/api/research/sankey-tema/triples`, `/api/research/network-pelabuhan`, `/api/research/atjeh-trade`, `/api/research/pemodelan-dashboard`, `/api/forts/power-status?year=1663`, dan `/api/voyages/export`.
   - Dokumentasi skema API (`/docs`, `/redoc`, `/openapi.json`) mengembalikan **`404`**.
   - Endpoint publik yang memang dimaksudkan untuk peta (`200`): `/api/health`, `/api/forts/`, `/api/voyages/`, `/api/forts/1/enrichment`, `/api/glossary/`.
   - **Audit paparan secret/key di HTML & JS live:** Nol kebocoran `DJANGO_SECRET_KEY`, password DB, maupun private key pada `/`, `/atlas/`, `/westkust/`, maupun `/js/atlas.js`. Pada `/atlas/` dan `/js/atlas.js` (`silida.org`), `CARTO_BASEMAP_KEY` tidak terekspos (`False`); namun pada prefix warisan `/westkust/` (`https://silida.org/westkust/`), variabel `window.CARTO_BASEMAP_KEY` (kunci basemap sisi klien) masih tersemat di HTML Django sehingga disarankan memensiunkan prefix `/westkust/` serta merotasi kunci CARTO sesuai catatan audit sebelumnya.
3. **Verifikasi Database PostgreSQL VPS (Non-`root` Terkonfirmasi):**
   - Hasil kueri `pg_roles` pada `voc_db` di VPS hanya menunjukkan 2 login role: `vocapp` (`rolsuper=f`, `rolcreaterole=f`, `rolcreatedb=f`, `rolcanlogin=t`) dan `vocuser` (`rolsuper=f`, `rolcreaterole=f`, `rolcreatedb=f`, `rolcanlogin=t`).
   - User runtime container `voc_backend` terkonfirmasi `backend_user=vocapp` (bukan `root`, bukan superuser). Tidak ada container/layanan database lain yang berjalan.
4. **Hasil Update Paket OS Server VPS (`origrata`):**
   - `apt-get update && apt-get upgrade -y` memperbarui 29 paket (termasuk `docker-ce 5:29.10.2`, `docker-ce-cli 5:29.10.2`, `containerd.io 2.4.3`, `docker-compose-plugin 5.8.1`, `nginx 1.31.11`, serta pembaruan keamanan `perl`, `glib2.0`, `rsync`, `wget`, `snapd`).
   - Kelima container (`voc_db`, `voc_redis`, `voc_backend`, `voc_frontend`, `voc_nginx`) tetap berjalan sehat dan `nginx.service` host aktif (`nginx -t` sukses).
   - Catatan kernel: `5.15.0-208-generic` telah terpasang sementara kernel aktif masih `5.15.0-202-generic` (tidak dilakukan reboot otomatis agar layanan tidak terputus; reboot dapat dijadwalkan manual pada jendela pemeliharaan).

---

## 1. Detail Audit Awal Kebocoran `https://silida.org/atlas/riset` (Live vs Lokal)

### 1.1. Akar Masalah Kebocoran di Produksi (`200 OK` Tanpa Login)
Pengujian HTTP langsung terhadap `https://silida.org` pada 17 Desember 2026 menunjukkan bahwa **4 halaman statis Astro** di direktori web publik host Nginx (`/var/www/salido/dist/atlas/riset/...`) disajikan langsung sebelum permintaan mencapai gerbang autentikasi Django di `127.0.0.1:8084`:

| URL Live | Status HTTP | Ukuran / Perilaku | Diagnosa |
| :--- | :--- | :--- | :--- |
| `https://silida.org/atlas/riset` | `301` | Redirect ke `http://silida.org/atlas/riset/` | **Downgrade skema HTTP** pada redirect tanpa trailing slash |
| `https://silida.org/atlas/riset/` | `200` | ~19 KB HTML Astro (`Riset Atlas Pantai Barat Sumatra`) | **Bocor (publik):** menyajikan hub riset & tautan ke `letter/`, `pelayaran-eic/`, `kargo-budak/`, `pemodelan/` |
| `https://silida.org/atlas/riset/letter/` | `200` | `262.048` byte HTML Astro | **Bocor (publik):** tertimpa halaman statis Astro. Pembanding: `https://silida.org/westkust/riset/letter/` mengembalikan `302` ke `/westkust/accounts/login/?next=/riset/letter/` |
| `https://silida.org/atlas/riset/pelayaran-eic/` | `200` | `176.695` byte HTML Astro | **Bocor (publik):** hanya ada di build statis Astro (`/westkust/riset/pelayaran-eic/` mengembalikan `404`) |
| `https://silida.org/atlas/riset/kargo-budak/` | `200` | `56.123` byte HTML Astro | **Bocor (publik):** hanya ada di build statis Astro (`/westkust/riset/kargo-budak/` mengembalikan `404`) |

### 1.2. Status Rute Django & API di Produksi
- **Rute Django yang sudah terkunci (`302` ke `/atlas/accounts/login/?next=...`):**
  - `/atlas/riset/tema/`
  - `/atlas/riset/petunjuk-arsip/`
  - `/atlas/riset/jaringan/`
  - `/atlas/riset/atjeh-dagang/`
  - `/atlas/riset/kontrak-dagang/`
  - `/atlas/riset/pemodelan/`
  - `/atlas/riset/pemodelan/panduan/`
  - `/atlas/riset/enclave-1682/`
  - `/atlas/riset/letter-model/` (dan `/westkust/riset/letter/` pada prefix lama)
  - `/atlas/riset/letter/data/`
  - `/atlas/riset/bukti/E01/`
  - `/atlas/linimasa/`
- **Rute baru/hardening yang belum ter-deploy di produksi:**
  - `/atlas/riset/hetpainantractat/` → `404`
  - `/atlas/riset/enclosure/`, `/atlas/riset/ranji-3d/` → `404`
  - `/api/forts/power-status-summary?year=1663` → `422` (belum ada endpoint summary di build produksi)
- **API sensitif yang sudah terblokir (`403`):**
  - `/api/research/linimasa`, `/api/research/sankey-tema/triples`, `/api/research/pemodelan-dashboard`, `/api/forts/power-status?year=1663`, `/api/voyages/export` (`403`).
  - `/atlas/docs`, `/atlas/openapi.json` (`404`); `/api/forts/` (`200`, publik).
- **Catatan prefix kembar `/westkust/`:** `/westkust/riset/pemodelan/` masih hidup (`302` ke login) berdampingan dengan `/atlas/`. Sebaiknya `/westkust/` dipensiunkan atau disamakan persis gerbang loginnya.

### 1.3. Kondisi Kode Lokal (`westkust-routes`)
- Pada [urls.py](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/frontend/map_app/urls.py) dan [views.py](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/frontend/map_app/views.py), seluruh rute `/riset/*` dan `/linimasa/` di Django memakai `@login_required` atau `redirect_to_login`.
- Perubahan hardening yang masih berada di working tree lokal (belum di-commit/deploy): [docker-compose.yml](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/docker-compose.yml), [.env.example](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/.env.example), [nginx.conf](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/nginx/nginx.conf), [main.py](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/backend/main.py), [forts.py](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/backend/routers/forts.py), [research.py](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/backend/routers/research.py), [voyages.py](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/backend/routers/voyages.py), [test_forts.py](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/backend/tests/test_forts.py), dan [Dockerfile](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/frontend/Dockerfile).
- Di berkas `.env` lokal, username database adalah `POSTGRES_USER=vocuser` dan runtime `POSTGRES_APP_USER=vocapp_runtime` (bukan `root`).

### 1.4. Perbaikan Wajib di Host Nginx VPS (`/etc/nginx/conf.d/silida.conf`)
1. **Hapus atau keluarkan direktori statis `/var/www/salido/dist/atlas/riset/`** dari root statis publik agar `/atlas/riset/` dan `/atlas/riset/letter/` tidak membocorkan HTML Astro, atau proteksi seluruh `location ^~ /atlas/riset` menggunakan `auth_request` ke `http://127.0.0.1:8084/internal/auth-check/` (fail-closed `401` → `302 https://silida.org/atlas/accounts/login/?next=$request_uri`).
2. Tambahkan `absolute_redirect off;` pada server block Nginx agar tidak terjadi redirect `301 http://silida.org/...` (downgrade HTTP).
3. Tambahkan header `Cache-Control: private, no-store;` dan `X-Robots-Tag: noindex, nofollow;` pada seluruh rute `/atlas/riset*`, lalu lakukan **purge cache Cloudflare** setelah reload Nginx.
4. Pensiunkan prefix `/westkust/` (redirect ke `/atlas/` atau `404`) atau pastikan aturan `auth_request` yang identik berlaku untuk keduanya.

---

## 2. Rancangan Persiapan Deploy Enclosure Salido & Ranji 3D (Di Balik Login `/riset/`)

**Prinsip wajib:** Jangan menaruh berkas JSON, HTML, atau JS Ranji 3D (`viz_data.json`) dan Enclosure Salido (`enclosure_data.json`) ke folder publik Astro (`/var/www/salido/dist`) maupun ke `staticfiles/` Django publik.

### 2.1. Integrasi Ranji 3D (`/atlas/riset/ranji-3d/`)
- Mount direktori `tools/adat_viz/` secara read-only ke container `voc_nginx`.
- Tambahkan blok terproteksi di `nginx/nginx.conf`:
  - `location ^~ /riset/ranji-3d/` dijaga oleh `auth_request /_internal/research-auth-check;`
  - Handler `error_page 401 = @research_login_redirect;` mengarahkan ke `/accounts/login/?next=...` (relatif agar prefix `/atlas/` tetap utuh).
  - Wajib mengirim `Cache-Control "private, no-store"` dan `X-Robots-Tag "noindex, nofollow"`.

### 2.2. Integrasi Enclosure Enclave Salido (`/atlas/riset/enclosure/`)
- Tambahkan service Docker internal-only `enclosure` di `docker-compose.yml` (binary Rust `enclosure_salido serve --bind 0.0.0.0:8092`, `expose: ["8092"]`, tanpa `ports` ke host).
- Proksikan `location ^~ /riset/enclosure/` di `nginx/nginx.conf` ke `http://enclosure:8092/` (rewrite strip prefix `/riset/enclosure`) di balik `auth_request /_internal/research-auth-check;` beserta header `no-store` dan `noindex`.
- Pastikan seluruh permintaan API pada `tools/enclosure_salido/web/app.js` memakai jalur relatif `./api/...` (bukan `/api/...` absolut yang akan bertabrakan dengan FastAPI `/api/`).

### 2.3. Halaman Indeks `/riset/` di Django
- Tambahkan rute `path("riset/", views.riset_index, name="riset_index")` berdekorator `@login_required` pada `frontend/map_app/urls.py` & `views.py` untuk menggantikan hub Astro publik yang bocor, lengkap dengan tautan terautentikasi ke Ranji 3D (`/riset/ranji-3d/`), Enclosure Salido (`/riset/enclosure/`), Linimasa, Pemodelan, dan halaman riset lainnya.

---

## 3. Runbook Update Server & Audit Database Non-Root (Siap-Jalankan di VPS)

**Status akses saat audit:** Host Mac lokal tidak memiliki konfigurasi `~/.ssh/config` maupun alias `westkust-prod`, sehingga pemeriksaan SSH dan update langsung ke VPS belum dapat dijalankan dari sesi ini. Jalankan langkah berikut langsung melalui sesi SSH ke VPS:

### 3.1. Audit & Penegakan Database Non-Root di PostgreSQL VPS
```bash
cd /home/ubuntu/westkust-routes

# 1. Periksa seluruh login role PostgreSQL dan pastikan tidak ada user 'root'
docker compose exec -T db psql -U "${POSTGRES_USER:-vocuser}" -d "${POSTGRES_DB:-vocdb}" \
  -c "SELECT rolname, rolsuper, rolcreaterole, rolcreatedb, rolcanlogin FROM pg_roles WHERE rolcanlogin ORDER BY rolname;"

# 2. Periksa username yang dipakai container backend saat runtime (tanpa mencetak password)
docker compose exec -T backend python3 -c \
  "import os, urllib.parse; u = urllib.parse.urlparse(os.environ['DATABASE_URL']); print('backend_db_user=', u.username)"

# 3. Pastikan .env VPS memakai POSTGRES_USER=vocuser (admin non-root) dan
#    POSTGRES_APP_USER=vocapp_runtime (akun runtime non-superuser) dengan password acak unik
grep -E '^(POSTGRES_DB|POSTGRES_USER|POSTGRES_APP_USER)=' .env
```

Bila akun runtime `vocapp_runtime` belum dibuat di PostgreSQL VPS (lakukan sebelum beralih ke `docker-compose.yml` baru; ganti placeholder password lewat prompt interaktif atau file rahasia lokal di luar riwayat shell):
```bash
docker compose exec -T db psql -U "${POSTGRES_USER:-vocuser}" -d "${POSTGRES_DB:-vocdb}" <<'SQL'
-- Jalankan \password vocapp_runtime secara interaktif setelah CREATE ROLE
CREATE ROLE vocapp_runtime LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
GRANT CONNECT ON DATABASE vocdb TO vocapp_runtime;
GRANT USAGE ON SCHEMA public TO vocapp_runtime;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO vocapp_runtime;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO vocapp_runtime;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO vocapp_runtime;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO vocapp_runtime;
SQL
```

### 3.2. Update Aplikasi & Verifikasi Penutupan Kebocoran di VPS
```bash
# 1. Setelah seluruh perubahan hardening & fitur di-push ke origin/main:
cd /home/ubuntu/westkust-routes
git pull origin main
docker compose up -d --build backend frontend nginx

# 2. Tutup kebocoran statis Astro di host Nginx (/etc/nginx/conf.d/silida.conf),
#    pastikan absolute_redirect off; dan auth_request aktif untuk /atlas/riset*, lalu:
sudo nginx -t && sudo systemctl reload nginx

# 3. Verifikasi semua rute riset terkunci (wajib 302 ke login atau 401/403, BUKAN 200):
for path in /atlas/riset/ /atlas/riset/letter/ /atlas/riset/pelayaran-eic/ /atlas/riset/kargo-budak/ /atlas/riset/tema/ /atlas/riset/pemodelan/; do
  curl -s -o /dev/null -w "%{http_code} %{redirect_url} -> $path\n" "https://silida.org$path"
done
```
