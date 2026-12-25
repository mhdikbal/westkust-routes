# Audit Celah Kajian Digital Humanities: Korpus Pantai Barat Sumatra (1600–1785)

Dokumen ini mengaudit secara jujur bagian mana dari kerangka metodologis *Digital Humanities* (5 rujukan utama di `docs/DH/`) maupun agenda sejarah substantif yang **sudah berjalan** dan bagian mana yang **masih kurang atau belum terjawab** pada posisi korpus terkini (**Graf v2:** `798` simpul, `1.794` sisi aktif, `48` wilayah kanonik, `40` peristiwa linimasa, `6` Model DH di [dh_models_summary.json](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/tools/graph_v2/web/data/dh_models_summary.json), dan `16` rantai Kartu Skor Lorenz di [audit_lorenz_hypotheses.py](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/tools/graph_v2/audit_lorenz_hypotheses.py)).

---

## 1. Audit Metodologis terhadap 5 Pilar *Digital Humanities*

| Pilar DH & Rujukan | Yang Sudah Berjalan | Yang Masih Kurang / Belum Terjawab |
|---|---|---|
| **1. Silensi Indeks Kolonial & Tipologi Entitas**<br>*(Luthra dkk., 2022)* | Pemisahan `gender` (`MAN`, `WOMAN`, `COLLECTIVE`, `UNSPECIFIED`) dan `role_category` (mengangkat `18` simpul otoritas perempuan adat dan `12` pekerja/terhukum yang diperbudak), plus `close reading` alih-alih NER otomatis. | Sekitar **`501` simpul** masih `gender = UNSPECIFIED`; `10` simpul *Radja Parampoan* dari `NA 8496–8505` masih berstatus `HTR_UNCHECKED`; belum ada evaluasi kuantitatif CER/WER khusus untuk HTR Melayu–Belanda Westkust. |
| **2. Pemisahan Asal Arsip & Deteksi Silensi**<br>*(Borrini dkk., 2026)* | Pemisahan ketat `identity_status` vs `relation_status`, `absence_risk_by_place`, dan **Model 1** (estimasi Chapman & bias pelaporan VOC vs Non-VOC). | **Model 1** mencatat **`39 dari 48` wilayah (81,25%) masih berada di zona monopoli saksi VOC**; hanya `9` wilayah yang sudah memiliki saksi pembanding Non-VOC (`EIC`, penulis Jerman seperti Vogel/Hesse, atau naskah lokal). |
| **3. Bias Ontologi, LOD, & Arah Waktu**<br>*(Pyzyk dkk., 2026; Tanasescu & O'Connor, 2026)* | Seluruh `48` tempat punya `persistent_uri` internal; `15` tempat tertaut ke `ESTA Location ID` (`doi:10.34894/HCUBNK`) dengan pemisahan eksplisit `PL-PAINAN` dari `ESTA_390`; **Model 3** kini menyatukan `Inderapura` (`1633–1783`) dan memisahkan klaim diplomatik `1615` dari durasi operasional. | **Baru `15/48` tempat** tertaut ke Linked Open Data eksternal (`ESTA`), dan belum ditautkan ke `GeoNames` / `Wikidata` / `GLOBALISE`. **Model 2 (*Multilayer Brokerage*)** masih menghitung *betweenness* agregat `1600–1785` (belum memotong per jendela dekade agar pergeseran peran *Sri Nara* antar-generasi tampak dinamis). |
| **4. Keterbatasan HTR & Gerbang Kausal**<br>*(Frossard dkk., 2026; Petram dkk., 2024; Artamonov dkk., 2026)* | Pemisahan `HTR_UNCHECKED` dari `HTR_DIVERIFIKASI_PENELITI`, `GT_PAGEXML_NA`, dan `KORPUS_CETAK`; verifikasi **20/20** lembar Tier 1 Salido; penurunan `HTR_UNCHECKED` pada Kartu Skor Lorenz dari **`6/16` → `3/16`**. | **Model 4 (*Signed Hawkes*) masih `0/10 PASS`** (`G_causal = 0`): baru **`1/141` baris** yang memenuhi syarat `E1` sekaligus presisi hari tepat (`EXACT_DAY`). Di **Graf v2**, masih terdapat **`239` sisi berlabel `HTR_UNCHECKED`**, dan **3 rantai Lorenz** (`BIF-1705-KERBAU`, `BIF-1702-PAUH`, `BIF-1705-INDRAPURA`) masih menunggu verifikasi citra NA di [lembar-verifikasi-citra-tier3-lorenz-htr.md](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/docs/lembar-verifikasi-citra-tier3-lorenz-htr.md). |
| **5. Dekonstruksi Kategori Kolonial & CARE/FAIR**<br>*(Husemann dkk., 2026; Carroll dkk., 2020)* | Tag `term_origin` (`ADAT_LOCAL_TITLE`, `VOC_COLONIAL_TERM`, `MIXED`) pada simpul dan blok `fair_care_metadata` (`CC-BY-4.0`) + **Model 6** pelacak pergeseran frasa (*Legal Boomerang* 3 tahap `1663 → 1667 → 1687 → 1713`). | Sekitar **`251` simpul** masih `term_origin = UNCLASSIFIED`. Selain Surat Emas `1615` (`MS. Laud Or. b. I (R)`) dan salinan abad ke-20 *Tambo Inderapura*, korpus masih minim naskah Jawi/adat kontemporer abad ke-17 yang berdiri di luar saluran terjemahan sekretariat VOC/EIC. |

---

## 2. Audit Substantif Sejarah & Sinkronisasi Draf Artikel

1. **Sinkronisasi Draf Artikel ([draf-artikel-from-colonial-recordkeeping-west-sumatra.md](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/docs/draf-artikel-from-colonial-recordkeeping-west-sumatra.md)):**
   - Draf artikel dan berkas `.docx`-nya masih merujuk statistik lama (**`714` simpul / `1.584` sisi / `47` tempat**) alih-alih posisi aktual (**`798` simpul / `1.794` sisi aktif / `48` tempat / `6` Model DH**).
   - Temuan baru yang sudah masuk ke korpus & model namun belum dinarasikan utuh di draf artikel:
     - **Kronologi 3 tahap *Legal Boomerang*** (`1663` tanpa *Stadhouder* → `1667` rakitan Jacob Pits → `1687` proyeksi retroaktif VOC → `1680/1686/1702/1713` pembajakan balik).
     - **Radja Tancas / Tanckas (`1639/1648`)** di Pariaman serta **Surat Indrapura–Aceh (`20 Jun 1673`, `DR1673`)** mengenai asal-usul *Sri Nara* (Sungai Pagu) dan *Panglima Radja* (Sungai Limau/Biring).
     - **Pemisahan lapisan klaim Surat Emas Iskandar Muda `1615`** (*pihak maghrib* vs pengakuan *negri dusun, lagi jauh* untuk Tiku–Pariaman) di **Model 3**.
2. **Lubang Kronologis Pra-Painan (`1600–1659`):**
   - Sebelum kontrak dagang 1660–1663, data operasional pelabuhan *Pasisia* sangat jarang dan didominasi klaim diplomatik (*Surat 1615*) atau peristiwa hukuman (*Indrapura 1633*). Arsip Portugis (Malaka), Johor, dan Banten/Jambi awal abad ke-17 belum disaring secara sistematis untuk menguji periode sebelum kemunculan *Pagaruyung* pada 1641.
3. **Skema Ekonomi-Politik Budak Nias & Etnografi Sosial Sehari-hari:**
   - Jalur pengadaan budak Madagaskar (`Binnewijsend` 1732) dan *20 visum* kematian budak Salido (`1736–1737`) sudah terstruktur, tetapi **mekanisme transaksi/kontrak antara penguasa lokal Nias dan agen VOC** (serta komposisi penduduk/suku harian di luar elite diplomasi) masih perlu diperdalam di `linimasa_events.csv` dan `etnografi_swk`.
4. **Kalibrasi Bias Panjang Berkas pada Model 6 (*Semantic Drift*):**
   - **Model 6** menghitung kemunculan mentah `1.649` frasa di 5 blok korpus yang panjang berkasnya tidak seragam; perlu normalisasi frekuensi per `10.000` atau `100.000` token agar perbandingan era tidak bias oleh tebalnya berkas `DR`/`GM`.

---

## 3. Matriks Prioritas Tindak Lanjut

| Prioritas | Sasaran Kerja | Dampak Langsung |
|---|---|---|
| **P0** | Selesaikan cek citra **3 rantai** pada [lembar-verifikasi-citra-tier3-lorenz-htr.md](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/docs/lembar-verifikasi-citra-tier3-lorenz-htr.md) (`NA 8498_0357`, `NA 8368_0420–0450`, `NA 8498_0114`) | Menurunkan `HTR_UNCHECKED` di Kartu Skor Lorenz menjadi **`0/16`**. |
| **P0** | Sinkronkan draf artikel & `.docx` dengan metrik Graf v2 terbaru (`798/1.794/48`), **6 Model DH**, *Legal Boomerang* 3 tahap, *Radja Tancas*, dan Surat `1615`/`1673` | Menjaga konsistensi angka & argumen antara naskah publikasi dan aplikasi riset. |
| **P1** | Tambah saksi Non-VOC (EIC `BL IOR` / Fort Marlborough, catatan pelayaran Jerman/Prancis/Melayu) untuk `39` wilayah monopoli VOC di Model 1 | Mengurangi bias observasi tunggal VOC dan menurunkan rasio zona monopoli saksi. |
| **P1** | Normalisasi frekuensi per `100.000` kata pada **Model 6** dan tambah *temporal brokerage* per dekade pada **Model 2** | Memperkuat ketahanan kuantitatif argumen pergeseran hukum dan peran broker adat. |
| **P2** | Verifikasi 10 berkas Tier 2 (`NA 8490, 8494, 8536, 9372, 11257`) & perluas baris `E1 + EXACT_DAY` untuk membuka gerbang Model 4 Hawkes | Mengangkat kesiapan kausal Model 4 dari `1/141` baris menuju ambang uji empiris. |
