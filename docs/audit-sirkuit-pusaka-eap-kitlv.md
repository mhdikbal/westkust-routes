# Audit Tahap C: Penelusuran Sirkuit *Pusaka* & Naskah Melayu Non-VOC (`EAP117/144/205/352` & `KITLV Or. 414/415`)

> **Status Epistemik:** `VERIFIED_CATALOG` (berdasarkan katalog resmi British Library Endangered Archives Programme `eap.bl.uk` dan Leiden University Libraries Digital Collections `KITLV`) + `CATALOG_NEGATIVE_INDEX_RESULT`. Tidak ada klaim isi folio yang belum dibaca langsung.

---

## 1. Ringkasan Temuan Katalog

| ID Katalog | Repositori | Judul & Pemimpin Proyek | Cakupan Wilayah | Jenis Sumber & Aksara | Signifikansi untuk Studi |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`EAP117`** | British Library EAP | *Sacred heirlooms from Kerinci, Sumatra, Indonesia* (Ulrich Kozok) | **Kerinci** (`PL-KERINCI`) ↔ Jambi & Pagaruyung | *Pusaka* keluarga/klan, piagam, surat (*Incung* & *Jawi*) | Menunjukkan bahwa surat/piagam *pusaka* Kerinci merujuk otoritas **Sultan Jambi** dan **Raja Pagaruyung** di luar arsip VOC. |
| **`EAP144`** | British Library EAP | *The digitisation of Minangkabau's manuscript collections in Suraus* (Zuriati, Univ. Andalas, 2007) | **Padang Pariaman** & **Tanah Datar** (5 *surau*) | Naskah keagamaan & *surau* (Arab & Jawi) | Mendokumentasikan jaringan literasi *surau* di Pariangan, Malalo, dan Pariaman (`Surau Baru Bintungan Tinggi`, `Surau Batang Kapeh`, `Surau Lubuk Ipuh`). |
| **`EAP205`** | British Library EAP | *Endangered Manuscript Collections of Sufi Brotherhoods in Western Sumatra* | **Lima Puluh Kota** (`PL-LIMA_PULUH_KOTA`) & **Pasaman Barat** | Naskah tarekat (*Naqshbandiyyah* / *Shattariyah*; Arab & Melayu) | Menutup celah saksi Non-VOC untuk `PL-LIMA_PULUH_KOTA` (`Surau Sheikh Abdurrahman`, `Surau Tuo Taram`). |
| **`EAP352`** | British Library EAP | *Western Sumatra and the Province of Jambi: Collections of Sufi brotherhoods* | **Sumatra Barat** & **Jambi** (abad ke-18–awal ke-20) | Naskah multibahasa (Arab, Melayu, Jawa, Minang, Belanda) | Sub-koleksi **`EAP352/8`** memuat risalah *adat* Minangkabau dan korespondensi masa kolonial. |
| **`KITLV Or. 414 / 415`** | Leiden University Libraries | Dokumentasi foto *pusaka* & *surat cap* Kerinci (Petrus Voorhoeve, 1941) | **Kerinci**, **Serampas**, *Rajo Tigo Selo*, Jambi | Foto plat *pusaka* (`Or. 414`) & transkripsi/catatan (`Or. 415`) | Memperkuat model sirkuit ganda Gallop (2015): naskah cap/*piagam* pedalaman beredar di jalur *pusaka* lokal, terpisah dari korespondensi pantai VOC. |

---

## 2. Temuan Negatif Terkendali (`CATALOG_NEGATIVE_INDEX_RESULT`)

Penelusuran kata kunci terindeks pada domain katalog `eap.bl.uk` untuk **`"Jambu Lipo"`, `"Lubuk Tarok"`, `"Siguntur"`, `"Sumpur Kudus"`, dan `"Sijunjung"`** menghasilkan **nol (`0`) kecocokan kata kunci terindeks** pada deskripsi proyek EAP daring saat ini.

- **Interpretasi Metodologis (Anti-Overclaim):** Hasil nol pada indeks katalog EAP **bukan** bukti ketiadaan naskah di lapangan (mengingat naskah Sijunjung/Surau Simaung atau *pusaka* Lubuk Tarok berada di tangan pewaris lokal atau belum terindeks dengan kata kunci tersebut di katalog daring). Sebaliknya, keberadaan **`EAP117`** (Kerinci) dan **`KITLV Or. 414/415`** membuktikan secara positif bahwa sirkuit dokumen *pusaka*/*piagam* pedalaman yang merujuk Pagaruyung dan Jambi memang nyata secara historis di luar jangkauan arsip pantai VOC.

---

## 3. Integrasi ke Model 1 (`non_voc_place_witnesses.csv`)

Dua wilayah yang sebelumnya tercatat sebagai zona monopoli saksi VOC (`PL-KERINCI` dan `PL-LIMA_PULUH_KOTA`) kini ditautkan secara terverifikasi ke katalog Non-VOC:
1. **`PL-KERINCI`** $\leftarrow$ `EAP117` (*Sacred heirlooms from Kerinci*) & `KITLV Or. 414/415` (`data/research/pusaka_malay_manuscript_catalog.csv`, baris `2` & `6`).
2. **`PL-LIMA_PULUH_KOTA`** $\leftarrow$ `EAP205` (*Sufi Brotherhoods in Western Sumatra*, `Surau Tuo Taram` / Lima Puluh Kota, baris `4`).
