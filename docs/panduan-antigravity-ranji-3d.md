# Panduan kerja: Ranji 3D Penguasa Pantai Barat di lingkungan Antigravity

Dokumen ini adalah titik masuk bagi model baru (mis. Gemini) dan peneliti yang melanjutkan pekerjaan di lingkungan
Antigravity. Isinya: apa yang sudah ada, apa yang boleh diubah, apa yang tidak boleh dilanggar, dan cara memeriksa
bahwa perubahan tidak merusak data. Keadaan pada 2026-12-09, commit terakhir `0ea706a` (lokal, belum di-push).

Bahasa kerja: Indonesia. Nama gelar, istilah arsip, dan kutipan tetap dalam ejaan sumber.

---

## 1. Tujuan

Merekonstruksi **ranji (silsilah) adat penguasa Pantai Barat Sumatera abad ke-17–18** sebagai klaim bersumber:
garis gelar, pemegang pada satu waktu, kerabat yang dinyatakan sumber, dan struktur politik. Bentuk akhirnya adalah
visualisasi 3D yang bisa diperiksa: setiap simpul dan garis harus bisa dibuka sampai kutipan sumber dan lokatornya.

Bukan tujuan: menyimpulkan siapa orang di balik sebuah gelar, atau melengkapi pohon agar tampak utuh.

---

## 2. Peta repositori

```
data/research/adat_tree/            <- SUMBER KEBENARAN (jangan disunting oleh model visual)
  adat_tree_seed.json                  benih tervalidasi: garis gelar, pemegang, kerabat, struktur, kursi, tautan kandidat
  secondary_claims.json                klaim literatur sekunder (Wells 1970, 1976)
  place_glosses.json                   glosa nama tempat dan penempatan oleh peneliti (hipotesis)
  roster_attestations.csv              720 atestasi nama 1628–1681 (ekstraksi terarah, belum ditinjau)
  political_relations.csv              461 frasa kedudukan, diklasifikasi
  *_evidence.csv                       kutipan terverifikasi per topik (aliansi, Tigablas, Indragiri, GM III/IV, dst.)
  SCHEMA_README.md                     keterangan skema benih

tools/adat_tree/
  schema.py                            VALIDATOR benih (gerbang utama)
  export_neo4j.py                      benih -> Cypher + CSV untuk Neo4j
  promote_roster.py, promote_political.py

tools/adat_viz/                     <- WILAYAH KERJA model visual
  export_viz.py                        benih + CSV -> data/viz_data.json (KONTRAK DATA untuk tampilan)
  data/viz_data.json                   hasil ekspor; dibaca app.js
  index.html, style.css, app.js        prototipe three.js (tanpa server aplikasi; file statis)
  ui_check.mjs                         uji UI Playwright (64 pemeriksaan)
  README.md

tools/corpus_index/index.py         indeks SQLite FTS5 untuk mencari di korpus (DR, CD, GM, LIT, ...)
tests/test_*.py                     tes unit (stdlib unittest)

docs/DR/  docs/cd/  docs/GM/        korpus sumber: BACA SAJA (Dagh-Register, Corpus Diplomaticum, Generale Missiven)
docs/DH/                            catatan DH dan PDF jurnal; TIDAK PERNAH di-commit
outputs/                            keluaran sementara dan indeks (tidak dilacak; jangan jadikan sumber)
```

Alur data: **korpus -> ekstraksi dan peninjauan -> benih JSON -> (validator) -> `viz_data.json` dan Neo4j -> tampilan**.
Benih JSON adalah satu-satunya sumber tunggal. Tampilan dan Neo4j hanya turunan.

---

## 3. Aturan yang tidak boleh dilanggar

Aturan ini dijaga tes. Jangan dilonggarkan demi tampilan.

1. **Garis gelar bukan orang.** Gelar pusako melintasi banyak pemegang. Pemegang-pada-waktu punya id sendiri; identitasnya
   selalu `UNRESOLVED` atau `CANDIDATE`, tidak pernah `CONFIRMED`.
2. **Kerabat hanya bila sumber menyatakannya**, dengan kutipan persis dan lokator. Istilah Belanda (`soon`, `dochter`,
   `neve`, `broeder`, `cousijn`, `susterszone`, `vermaegschapt`) dicatat apa adanya sebagai lapisan sumber (L1) dengan
   catatan tafsir. Mamak–kemenakan tidak disimpulkan; `UNCLE_NEPHEW` butuh minimal dua kutipan korroborasi.
3. **Kemiripan nama tidak menyatukan orang.** Ahmad Syah/Agmetchia, Mamoulia, Jang de Pertuan, Siry Nara muncul di banyak
   tempat; hubungan antar-sebutan hanya `POSSIBLE_SAME_HOLDER` berstatus `CANDIDATE` dengan alasan dan label "bukan bukti".
4. **Istilah VOC (Keyser, Coninck, regent) adalah lapisan sumber**, terpisah dari gelar lokal. Jangan dianggap gelar adat.
5. **"Radja <tempat>" adalah penyebutan menurut tempat**, bukan gelar atau nama kecil (mis. Radja Bonge Passang = Raja Bungo
   Pasang). Bentuk umum (Poety, Maradja, Panglima, Orangkaya, Pongelou, Dato, Moeda) ditandai "jangan ditautkan".
6. **Glosa dan identifikasi dari peneliti selalu berlabel hipotesis** (`HYPOTHESIS_RESEARCHER`) dan tidak boleh tampil sebagai
   temuan sumber.
7. **Tradisi bukan atestasi sezaman.** Westenenk (Basa Ampek Balai, rantau), Tambo, dan catatan editor Coolhaas diberi
   label sendiri (`overlevering`, `catatan editor`).
8. **Celah bukti ditampilkan sebagai celah**, bukan diisi (mis. Sungai Pagu–Indrapura; mobilitas Tigablas Kota ke Bayang
   pada 1660-an; tanggal wafat Keyser Minangkabau). Lihat panel "Analisis politik".
9. **Setiap kutipan harus ada persis** (spasi diabaikan) di rentang baris sumber yang dirujuk. Tes memverifikasinya.
10. **Tidak ada skor kepercayaan buatan.** Hanya `HIGH/MEDIUM/LOW` dari benih, selalu dengan alasan; tingkat bukti
    (primer sezaman, primer retrospektif, primer lewat literatur, sekunder, hipotesis, celah) dibedakan.

Kutipan sumber tidak boleh diubah, dirapikan ejaannya, atau diterjemahkan di tempat kutipan itu disimpan. Terjemahan
atau parafrase hanya di kolom `claim`/`note`.

---

## 4. Perintah

Jalankan dari akar repositori. Tidak ada instalasi paket tambahan untuk tes unit.

```bash
# Tes unit (semua tes ranji): harus OK sebelum dan sesudah perubahan
python3 -B -m unittest tests.test_adat_tree_contract tests.test_adat_viz_export tests.test_export_neo4j \
  tests.test_secondary_claims tests.test_political_relations tests.test_roster_attestations \
  tests.test_alliance_primary_evidence tests.test_ahmad_syah_contexts tests.test_epithet_mamoelia \
  tests.test_indragiri_minangkabau_evidence tests.test_songeytrap_12forten_evidence \
  tests.test_tigablas_cottas_evidence tests.test_gm3_minangkabau_evidence tests.test_gm4_keyser_evidence \
  tests.test_basa_ampek_balai_gm_evidence tests.test_cd3_1680_contract_evidence tests.test_marsden_bickmore_evidence

# Bangun ulang data tampilan dan ekspor Neo4j dari benih
python3 -B tools/adat_viz/export_viz.py
python3 -B tools/adat_tree/export_neo4j.py --out outputs/neo4j-export/latest

# Jalankan tampilan 3D (statis)
python3 -m http.server 8091 --directory tools/adat_viz        # buka http://127.0.0.1:8091/

# Uji UI (Playwright + Chrome lokal; butuh server di atas aktif)
node tools/adat_viz/ui_check.mjs http://127.0.0.1:8091/ <folder_tangkapan_layar>
#   variabel opsional: PW_REQUIRE_FROM=<package.json yang memuat playwright>, CHROME_PATH=<jalur Chrome>

# Cari di korpus (indeks FTS5; jalur indeks ada di outputs/corpus-index-v1/*/corpus.sqlite)
cd tools && python3 -B -m corpus_index.index regex <db> '<pola>' --corpus DR --context 3 --limit 40
```

Setelah perubahan data: jalankan ekspor, tes unit, lalu uji UI. Angka di `ui_check.mjs` (jumlah garis gelar, pemegang,
sisi kerabat, label aliansi) ikut berubah bila benih berubah; perbarui bersama tes, bukan dilonggarkan.

---

## 5. Pembagian wilayah kerja

| Boleh diubah oleh model visual | Hanya dengan keputusan peneliti | Jangan disentuh |
|---|---|---|
| `tools/adat_viz/index.html`, `style.css`, `app.js` | `data/research/adat_tree/*.json`, `*.csv` (benih dan bukti) | `docs/DR`, `docs/cd`, `docs/GM`, `docs/DH` (sumber) |
| Tata letak, warna, interaksi, label, penggaris, navigasi | `tools/adat_tree/schema.py` (validator) | Aplikasi Django/FastAPI/Nginx di repo ini |
| `ui_check.mjs` (menambah pemeriksaan) | `tools/adat_viz/export_viz.py` bila kontrak data berubah | `outputs/` sebagai sumber data |

Kalau tampilan membutuhkan bidang data baru: tambahkan di `export_viz.py` (dengan tes lebih dulu di
`tests/test_adat_viz_export.py`), bukan dengan memalsukan data di `app.js`.

Ketentuan kerja dengan peneliti: tes ditulis lebih dulu (merah), lalu implementasi; satu perubahan fungsional per
commit; jangan `git push`; jangan mengubah keputusan peneliti tanpa izin; jangan menjalankan perintah berat
(Playwright berulang, `graphify update` penuh) saat mesin lambat. Commit memakai identitas lewat `git -c user.name=... -c user.email=...`;
konfigurasi git tidak diubah.

---

## 6. Tampilan 3D: yang sudah ada

- **Sumbu:** Y = waktu (1625 di bawah, 1720 di atas); X = garis gelar (mode "Garis gelar") atau tempat dari utara ke selatan
  (mode "Klaster tempat"); Z = lapisan (atestasi roster di depan, gelar lokal di tengah, istilah VOC di belakang; jalur
  pedalaman di belakang pesisir).
- **Mode:** garis gelar, klaster tempat (kartu ringkas per tempat-tahun), tabel yang bisa dibaca keyboard.
- **Penggaris nama wilayah** di atas layar (tiga sampai lima baris, tanpa tumpang-tindih) dan **geser kiri–kanan**
  (tombol, `A`/`D`, `Shift`+panah, `Shift`+gulir).
- **Garis:** kerabat, alias, kandidat "mungkin sama", eksonim, relasi politik (ke Aceh/VOC), aliansi struktural antarpolity
  (garis penuh = primer, putus-putus = sekunder), pembagian per tahun.
- **Panel bukti:** kutipan Belanda persis, lokator, catatan tafsir, label lapisan sumber, klaim sekunder yang disandingkan.
- **Panel "Analisis politik":** tabel per periode (pangsa Aceh, sinyal anti-Aceh, kontrak VOC), struktur aliansi, gelar lintas
  tempat, bentuk jabatan/gelar umum, konteks nama Ahmad Syah, dan semua celah bukti.

Pintasan: `K` ganti mode, `1/2/3` sudut pandang, `+/-` zoom, `N` semua nama, `T` tabel, `/` cari, `?` bantuan.

Ide perbaikan visual yang sah (tidak mengubah data): merapikan tumpang-tindih label saat satu tahun padat, keterbacaan
di layar kecil, animasi waktu, tampilan garis gelar vs klaster yang lebih jelas, ekspor gambar. Setiap ide diuji dengan
`ui_check.mjs` dan tidak boleh menyembunyikan label hipotesis atau celah bukti.

---

## 7. Keadaan data dan pertanyaan terbuka

Angka saat ini: 15 garis gelar, 69 pemegang, 27 sisi kerabat, 9 kursi, 5 struktur, 720 atestasi roster,
27 klaim sekunder; ekspor Neo4j 216 simpul dan 262 relasi.

Temuan kunci (semua berbukti, rinci di berkas `*_evidence.csv`):
- Bandar X (Sapuluah Buah Banda) = empat kursi (Palangai, Kambang, Bungo Pasang, Air Haji) dan sepuluh bandar; asal-usul
  wilayah dari "oude Songypagouers" (DR1663 L4512–4513).
- Basa Ampek Balai (Westenenk, tradisi): Bandaharo/Tuanku Titah van Sungai Tarab, rantau ke Simpang Banda Sapuluh dan Bayang
  nan Tujuh; Indomo van Suruaso, rantau ke Padang dan Pariaman. Catatan editor GM IV dan VII mengonfirmasi Bandaharo sebagai
  kepala Bandar nan Sapuloh dan "Radja Bandhare" Soungy Trap.
- Mamoelia: kemungkinan sebutan kehormatan "Maha Mulia" (Djajadiningrat), bukan gelar garis.
- Suksesi Keyser Minangkabau: kabar wafat 1674 (susterszone), pembagian 1676 (anak dan sepupu), 1679 (anak angkat dan neve),
  kontrak 29 Agustus 1680 (Agmet-chia sudah wafat; empat bandares masih berperang).
- Ahmad Syah: hipotesis kerja dua atau tiga pembawa nama (Pagaruyung I; Califatoela 1679 yang mungkin Raja Sakti 1685; Bayang).

Pertanyaan terbuka (jangan diisi tanpa sumber):
1. Tanggal pasti wafat Keyser Minangkabau (1674 atau 1676) dan penyelesaian suksesi (klaim Wells 1976: 1683, berdasar Andaya 1972/73).
2. Hubungan Sungai Pagu dengan Indrapura (belum ada teks).
3. Pergerakan orang Tigabelas Kota (Muaro Paneh, Koto Anau) ke Bayang pada 1660-an (1683 menyebut "voor desen Bajang beheerscht").
4. Rapport J. Cau 13 Januari 1665 (hanya lewat lampiran De Leeuw).
5. Kontrak Indragiri 1838–1851 (situs ANRI menolak akses otomatis; perlu dicari peneliti).
6. Apakah Califatoela 1679 = Raja Sakti 1685.

Sumber yang belum tersedia lokal: Generale Missiven volume 8–14 lengkap (ada transkripsi GLOBALISE di `docs/GM/GLOBALISE/`),
Overgekomen Brieven, DR1683, Andaya 1972/73.

---

## 8. Kualitas sumber

Pencarian web hanya dari arsip, perpustakaan, dan jurnal (mis. Huygens, DBNL, ANRI). Bukan blog atau opini. Situs
Huygens `retroboeken` dan ANRI tidak bisa dibaca otomatis; tempelan peneliti dari peramban diperlakukan sebagai kutipan
yang harus tetap diverifikasi barisnya. Data ranji belum diterbitkan dan berada di balik login; jangan dikirim ke layanan
luar.

---

## 9. Korpus yang dibutuhkan tes kutipan

Berkas korpus tidak dilacak git (terlalu besar atau berlisensi riset). Tanpa berkas ini, tes kutipan **dilewati** (skip),
bukan gagal: pada checkout bersih hasilnya `OK (skipped=16)`. Untuk verifikasi penuh, salin berkas berikut ke jalur yang
sama relatif terhadap akar repositori.

| Jalur | Dipakai untuk |
|---|---|
| `docs/DR/DR1624-1629.md`, `DR1631-1634`, `DR1636`, `DR1637`, `DR1640-1641`, `DR1641-1642`, `DR1643-1644`, `DR1644-1645`, `DR1647-1648`, `DR1656-57`, `DR166` (=1661), `DR1663`, `DR1664`, `DR1665`, `DR1666-1667`, `DR1668-1669`, `DR1670-1671`, `DR1672`, `DR1673`, `DR1674`, `DR1675`, `DR1676`, `DR1677`, `DR1678`, `DR1679`, `DR1680`, `DR1681` (`.md`) | Dagh-Register: roster 720 atestasi, benih, bukti aliansi, Songeytrap, Indragiri, Ahmad Syah, Califatoela |
| `docs/cd/CD2.md`, `CD3.md`, `CD6.md` | Corpus Diplomaticum: kontrak Indragiri 1664/1758, kontrak Padang 1680, Bayang, seal 1667 |
| `docs/GM/GeneraleMissiven_3.md`, `_4.md`, `_5.md`, `_7.md` | Generale Missiven (teks PDF Coolhaas): susterszone 1674, Keyser 1676, Basa Ampek Balai, Muaro Paneh/Koto Anau |
| `docs/GM/GLOBALISE/GM_8.txt`, `GM_10.txt` | transkripsi GLOBALISE (CC BY-NC-SA 4.0, https://github.com/globalise-huygens/globalise-generale-missiven-rgp): Tigablas Cottas 1727 dan 1738 |
| `docs/thesis/GM/gm_corpus.csv` | surat GM Dataverse (benih memakai `letter_id`, mis. GM05 p0024) |
| `docs/westenenk_nagari.md` | Westenenk (Basa Ampek Balai, rantau) |
| `docs/HetPainanschContract.md` | De Leeuw 1926 (Painansch Contract) |
| `docs/DJAJADININGRAT.md`, `docs/KerajaanAcehZamanSultanIskandarMuda.md` | Djajadiningrat dan Lombard (Raja Mamulia sebagai julukan; Raja Buyung) |
| `docs/bsb10468472.txt` | Vogel (catatan Songy Pagoe dan Salida) |
| `docs/TheHistoryofSumatra.md`, `docs/travelsineastind00bick.md` | Marsden 1811 dan Bickmore 1868 ("sultan Alif" 1680) |
| `docs/thesis/kathirithamby-wells1976.pdf` (butuh `pdftotext`) | Wells 1976: kutipan klaim sekunder diperiksa terhadap teks PDF (offset halaman +62) |
| `docs/ahmad-shah-ibn-iskandar-and-the-late-17th-century-holy-war-in-indonesia.pdf` | Wells 1970 (halaman kanan terpotong; offset +46) |

Catatan: berkas `.md` di atas adalah hasil OCR dan konversi; nomor baris dihitung dengan `split("\n")`, bukan `splitlines()`.
Nomor baris di kolom `line_start/line_end` mengikuti berkas yang sama persis; jangan menyunting teks korpus karena
semua lokator bergantung pada nomor barisnya.

Indeks pencarian (`outputs/corpus-index-v1/*/corpus.sqlite`) dibangun dari korpus yang sama oleh `tools/corpus_index/index.py`
dan tidak dilacak git; bangun ulang di lingkungan baru bila ingin memakai pencarian.
