# INSTRUKSI CLAUDE CODE: RESEED LINIMASA 180 DAN VERIFIKASI

## Otorisasi terbatas

Peneliti mengizinkan Claude Code melakukan **satu kali reseed** tabel `public.linimasa_events` menggunakan peran pemilik tabel yang sudah tersedia dalam konfigurasi lokal yang sah.

Otorisasi ini terbatas pada:

```text
Database            = vocdb
Schema              = public
Table               = linimasa_events
Expected CSV        = data/research/linimasa_events.csv
Expected CSV rows   = 180
Expected CSV SHA256 = cbf9c548... [verifikasi hash lengkap dari artefak audit]
Expected old rows   = 141 preserved in CSV
Expected new rows   = 39
Expected kathirithamby-1965 total = 49
```

Tidak diizinkan:

```text
- mengubah privilege permanen vocapp_runtime;
- menyimpan atau mencetak password;
- mengubah tabel lain;
- menjalankan graphify;
- mengubah graph 70/101;
- mengubah CSV 180;
- build ulang seluruh stack;
- commit, push, merge, deploy, publish;
- FLUSHALL Redis;
- menjalankan reseed kedua bila verifikasi pertama gagal.
```

---

# 1. Baseline yang sudah dipastikan

```text
Application DB user = vocapp_runtime
Table owner          = vocuser
Current DB rows      = 0
Current API items    = 0
Current Redis cache  = empty timeline payload
CSV rows             = 180
CSV source of truth  = data/research/linimasa_events.csv
CSV hash prefix      = cbf9c548
fort_name references = 19/19 valid
```

Gunakan dokumen:

```text
outputs/eic-layer-apply-v1/20261126T131420WIB/04_DATABASE_SOURCE_AUDIT.md
outputs/eic-layer-apply-v1/20261126T131420WIB/05_RESEED_RUNBOOK.md
outputs/eic-layer-apply-v1/20261126T131420WIB/06_RESEED_VALIDATION_CHECKLIST.md
```

sebagai authority operasional. Jangan mengulang audit datasource.

---

# 2. Gate sebelum write

Sebelum menjalankan reseed, verifikasi read-only:

```text
G1 current_database() = vocdb
G2 current_schema()   = public
G3 table owner        = vocuser
G4 current row count  = 0
G5 CSV row count      = 180
G6 CSV SHA256         = hash lengkap yang sudah diaudit
G7 180 stable event IDs unique
G8 old 141 event IDs present
G9 39 additional event IDs present
G10 fort_name references valid = 19/19
G11 transaction rollback path documented
G12 table backup created
```

Jika satu gate gagal:

```text
RESEED_STATUS = BLOCKED
DATABASE_WRITE = 0
```

Berhenti dan laporkan gate yang gagal. Jangan memperbaiki data secara improvisasi.

---

# 3. Credential handling

Gunakan hanya credential owner yang sudah tersedia secara lokal dalam Docker Compose secret, environment, atau konfigurasi administrator.

Aturan:

```text
- jangan echo credential;
- jangan menulis credential ke artefak;
- jangan memasukkan credential ke command history bila dapat dihindari;
- jangan membuat .env baru;
- jangan mengganti DATABASE_URL aplikasi secara permanen;
- jangan memberi vocapp_runtime hak DELETE/TRUNCATE.
```

Jika credential owner tidak tersedia secara sah:

```text
OWNER_CREDENTIAL_AVAILABLE = 0
RESEED_STATUS = BLOCKED
```

Jangan mencari jalan memutar.

---

# 4. Backup sebelum reseed

Walaupun tabel sekarang kosong, buat backup audit:

```text
outputs/eic-timeline-reseed-v1/<timestamp>/backup/
```

Minimum:

```text
linimasa_events_before_seed.sql
pre_seed_database_state.json
csv_sha256.txt
```

Backup harus merekam:

```text
database
schema
table owner
row count
timestamp
CSV hash
```

Jangan menyertakan password.

---

# 5. Metode reseed

## Pilihan utama

Gunakan script seed resmi yang disebut dalam runbook jika script tersebut:

```text
- membaca data/research/linimasa_events.csv;
- bekerja dalam transaksi;
- menargetkan public.linimasa_events saja;
- tidak mengubah tabel lain;
- mempunyai kegagalan atomik/rollback.
```

Jalankan satu kali melalui peran owner.

## Bila script menggunakan TRUNCATE

TRUNCATE diperbolehkan untuk satu eksekusi ini karena:

```text
current table rows = 0
owner authorization = explicit
backup = required
```

Namun jangan memberikan privilege TRUNCATE permanen kepada user aplikasi.

## Bila script tidak transaksional

Jangan jalankan sebelum membungkus operasi dalam transaksi atau membuktikan bahwa kegagalan tidak meninggalkan partial load.

Preferred sequence:

```sql
BEGIN;
TRUNCATE TABLE public.linimasa_events;
-- load exactly 180 rows
-- validation queries
COMMIT;
```

Jika validasi di dalam transaksi gagal:

```sql
ROLLBACK;
```

---

# 6. Validasi di dalam transaksi

Sebelum COMMIT wajib lolos:

```text
DB row count                    = 180
stable event IDs unique         = 180
required fields valid           = 180
old 141 event IDs present       = 141
additional event IDs present    = 39
kathirithamby-1965 total        = 49
held rows absent                = BWS-087, BWS-216, BWS-218, BWS-243
merged BWS-024 not duplicated   = true
fort references valid           = 19/19
```

Jika script tidak dapat memvalidasi sebelum commit, lakukan load ke staging/temp table terlebih dahulu.

---

# 7. Validasi setelah commit

Gunakan koneksi aplikasi `vocapp_runtime` untuk seluruh verifikasi sesudah commit.

Verifikasi:

```text
SELECT count(*) = 180
API item count  = 180 after cache clear
old events      = 141
new events      = 39
kathirithamby   = 49
natural-key duplicates = 0
stable-ID duplicates   = 0
```

Bandingkan hasil DB terhadap CSV berdasarkan stable event ID, bukan database primary key yang dapat berubah.

---

# 8. Cache Redis

Setelah database terverifikasi 180 baris:

1. identifikasi key linimasa yang tepat dari kode/artefak audit;
2. hapus hanya key linimasa tersebut;
3. jangan menggunakan `FLUSHALL` atau `FLUSHDB`;
4. panggil API read-only satu kali untuk membangun ulang cache;
5. verifikasi TTL dan item count.

Jika key tidak dapat dipastikan:

```text
CACHE_CLEAR_STATUS = BLOCKED
```

Jangan menghapus key spekulatif. Database tetap dapat berstatus seeded, tetapi UI verification menjadi partial.

---

# 9. Tes dan pemeriksaan UI

Setelah seed dan cache clear:

```text
- jalankan tests backend linimasa dalam container;
- jalankan 122 tests yang sebelumnya lulus;
- jalankan tests Django EIC layer;
- catat pre-existing failure LinimasaViewTest.test_flags_dual_pipeline_provenance secara terpisah;
- buka API dan /linimasa/;
- pastikan /eic/ menampilkan baseline 141 + tambahan 39 = CSV 180;
- pastikan /linimasa/ menampilkan 180 event dari DB/API.
```

Jangan mengklaim `LIVE_TIMELINE_COUNT = 180` sebelum API dan UI terverifikasi.

---

# 10. Rollback

Rollback diperlukan jika setelah commit:

```text
row count != 180
missing old event IDs > 0
duplicate stable IDs > 0
API payload inconsistent with DB
unexpected table changed
```

Rollback hanya menargetkan `public.linimasa_events` menggunakan backup yang dibuat pada putaran ini.

Karena baseline tabel sebelum seed adalah 0 baris, rollback harus mengembalikan tabel ke 0 baris, lalu menghapus key cache linimasa spesifik.

Jangan rollback tabel lain.

---

# 11. Output wajib

Buat folder:

```text
outputs/eic-timeline-reseed-v1/<timestamp>/
```

Artefak:

```text
00_RESEED_MANIFEST.json
01_PRESEED_GATE_REPORT.md
02_PRESEED_DATABASE_STATE.json
03_BACKUP_LOG.md
04_RESEED_EXECUTION_LOG.md
05_IN_TRANSACTION_VALIDATION.csv
06_POSTSEED_DATABASE_VALIDATION.csv
07_CSV_DATABASE_RECONCILIATION.csv
08_REDIS_CACHE_KEY_AUDIT.md
09_API_VALIDATION.json
10_UI_VALIDATION_REPORT.md
11_TEST_REPORT.md
12_ROLLBACK_READINESS.md
13_SECURITY_AND_CREDENTIAL_HANDLING_ATTESTATION.md
14_FINAL_RESEED_REPORT.md
```

Redaksi log harus menghapus/mask credential dan connection secret.

---

# 12. Tests / gates

1. Database = vocdb.
2. Schema = public.
3. Table = linimasa_events.
4. Owner = vocuser.
5. Pre-seed rows = 0.
6. CSV rows = 180.
7. CSV hash matches audited value.
8. Stable event IDs unique = 180.
9. Old event IDs preserved = 141.
10. New event IDs = 39.
11. fort_name valid = 19/19.
12. Backup exists.
13. Only linimasa_events written.
14. Transaction committed once.
15. Post-seed rows = 180.
16. kathirithamby-1965 total = 49.
17. Held rows absent.
18. BWS-024 not duplicated.
19. Application user verification succeeds.
20. Specific Redis timeline key identified.
21. No FLUSHALL/FLUSHDB.
22. API returns 180.
23. UI /linimasa/ shows 180.
24. /eic/ shows 141 + 39 = 180 CSV.
25. Graph remains 70/101.
26. CSV unchanged.
27. No graphify.
28. No privilege change.
29. No credential persisted or printed.
30. No commit/push/merge/deploy/publish.
31. Rollback readiness documented.

---

# 13. Instruksi langsung untuk Claude Code

> Peneliti mengizinkan Claude Code melakukan satu kali reseed tabel `public.linimasa_events` pada database `vocdb` menggunakan peran pemilik tabel yang tersedia secara sah di konfigurasi lokal. Gunakan artefak audit dan runbook di `outputs/eic-layer-apply-v1/20261126T131420WIB/` sebagai authority. Jangan mengulang audit datasource. Jalankan seluruh pre-seed gate: database/schema/owner, row count 0, CSV 180, hash lengkap, unique stable IDs, old 141 IDs, new 39 IDs, 19/19 fort references, backup, dan rollback path. Jangan mencetak atau menyimpan credential. Jangan mengubah privilege `vocapp_runtime`; gunakan owner credential hanya untuk satu command reseed. Gunakan script seed resmi bila transactional dan hanya menargetkan `linimasa_events`. Bila memakai TRUNCATE, jalankan dalam transaksi dan jangan memberi hak TRUNCATE permanen. Sebelum commit, validasi 180 rows, 141 old, 39 new, 49 total `kathirithamby-1965`, held rows absent, BWS-024 tidak duplikat, dan seluruh references valid. Setelah commit, gunakan user aplikasi untuk verifikasi read-only. Hapus hanya Redis key linimasa yang pasti; jangan FLUSHALL/FLUSHDB. Verifikasi API dan `/linimasa/` menampilkan 180. Verifikasi `/eic/` menampilkan baseline 141 + 39 = 180 CSV. Jalankan tes linimasa dan EIC di container, pisahkan pre-existing failure yang telah didokumentasikan. Jika gate gagal sebelum write, berhenti tanpa write. Jika validasi sesudah commit gagal, jalankan rollback terbatas ke tabel `linimasa_events`. Buat artefak 00–14 dan beri terminal status. Jangan mengubah CSV, graph 70/101, menjalankan graphify, build ulang seluruh stack, mengubah tabel lain, commit, push, merge, deploy, atau publish.

---

# 14. Terminal status

```text
EIC_TIMELINE_RESEED_READY
EIC_TIMELINE_RESEED_PARTIAL
EIC_TIMELINE_RESEED_BLOCKED
EIC_TIMELINE_RESEED_ROLLED_BACK
EIC_TIMELINE_RESEED_FAILED
```

`READY` hanya jika database, cache, API, dan UI semuanya terverifikasi 180. Jika DB 180 tetapi cache/UI belum terverifikasi, gunakan `PARTIAL`.
