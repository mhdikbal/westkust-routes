# Laporan Tahap 1: Uji Matriks Dyadic (Pagaruyung ↔ 7 Politi) & Uji Kausalitas Komputasional Anti-Overclaim

- **Tanggal:** 30 Desember 2026
- **Skrip Reproduksi:** [test_pagaruyung_dyadic_causality.py](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/tools/research/test_pagaruyung_dyadic_causality.py)
- **Tes Penjaga Anti-Overclaim:** [test_dyadic_causality_guard.py](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/tests/test_dyadic_causality_guard.py)
- **Keluaran Data:** [pagaruyung_dyadic_matrix.csv](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/data/research/pagaruyung_dyadic_matrix.csv) · [pagaruyung_causality_tests.json](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/data/research/pagaruyung_causality_tests.json)

---

## 1. Protokol Anti-Overclaim & Pemisahan 5 Sumbu

Seluruh temuan pada tahap ini memisahkan secara ketat 5 sumbu relasi yang dalam historiografi populer sering dicampuradukkan:
1. **Kekerabatan Biologis / Perkawinan** (`axis1_kinship_bio`) — dipisahkan tegas dari **Adopsi / Patronase Filial Fiktif** (`axis1b_kinship_fictive`, mis. *"als haar Eijgen soon aangenomen"*, *"geadopteerden soon"*, *"soon en soons sonen"*, *"mengaku anak"*).
2. **Struktur Adat & Dewan Penghulu** (`axis2_adat_structure`) — hanya menggunakan saksi arsip primer.
3. **Kelembagaan, Gelar, & Cap Kerajaan** (`axis3_institutional_seal`).
4. **Koridor Ekonomi-Komoditas & DAS** (`axis4_economic_corridor`).
5. **Memori / Tambo sebagai Gejala** (`axis5_tambo_symptom` = `TAMBO_SYMPTOM_ONLY`, tidak pernah dipakai sebagai bukti silsilah atau kausalitas abad ke-17–18).

Seluruh **18/18 jangkar kutipan verbatim** diverifikasi secara otomatis terhadap file korpus aslinya, dengan `0` label `"CONFIRMED"` dan `0` kata overclaim.

---

## 2. Matriks Uji Dyadic `Pagaruyung ↔ 7 Politi + Kontrol Negatif`

| Pasangan Uji | Co-occ. Cetak (`DR/GM/CD`) | Surat Kurasi | `kin_edges` (Bio / Fiktif-Pol.) | Kekerabatan Biologis | Patronase Fiktif/Adopsi | Struktur Adat | Kelembagaan & Cap | Jalur Ekonomi/DAS | Jangkar Verbatim |
| :--- | :---: | :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: |
| **1. Pagaruyung ↔ Indrapura** | 4 | 0 | `0 / 3` | `NON_ATTESTED_IN_CORPUS` | `SYMBOLIC_PATRONAGE_ONLY` | `ATTESTED_INDIRECT_MEDIATED` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `3/3` |
| **2. Pagaruyung ↔ Sungai Pagu** | 0 | 0 | `0 / 0` | `NON_ATTESTED_IN_CORPUS` | `NON_ATTESTED_IN_CORPUS` | `ATTESTED_INDIRECT_MEDIATED` | `ATTESTED_INDIRECT_MEDIATED` | `ATTESTED_PRIMARY` | `2/2` |
| **3. Pagaruyung ↔ Padang** | 10 | 20 | `1 / 0` | `ATTESTED_INDIRECT_MEDIATED` | `NON_ATTESTED_IN_CORPUS` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `3/3` |
| **4. Pagaruyung ↔ Salido, Painan, & Banda Sapuluah** | 5 | 0 | `0 / 0` | `NON_ATTESTED_IN_CORPUS` | `NON_ATTESTED_IN_CORPUS` | `ATTESTED_PRIMARY` | `ATTESTED_INDIRECT_MEDIATED` | `ATTESTED_PRIMARY` | `2/2` |
| **5. Pagaruyung ↔ Pariaman, Ulakan, Tiku, Barus, & Agam** | 10 | 10 | `0 / 1` | `NON_ATTESTED_IN_CORPUS` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `2/2` |
| **6. Pagaruyung ↔ Siguntur, Sitiung, & Jambi** | 23 | 0 | `0 / 1` | `NON_ATTESTED_IN_CORPUS` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `3/3` |
| **7. Pagaruyung ↔ Indragiri, Patapahan/Kampar, Siak, Batu Bara, & Rembau** | 17 | 7 | `0 / 0` | `NON_ATTESTED_IN_CORPUS` | `SYMBOLIC_PATRONAGE_ONLY` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `2/2` |
| **8. Kontrol Negatif: Pagaruyung ↔ Jambu Lipo** | **0** | **0** | `0 / 0` | `NON_ATTESTED_IN_CORPUS` | `NON_ATTESTED_IN_CORPUS` | `NON_ATTESTED_IN_CORPUS` | `NON_ATTESTED_IN_CORPUS` | `NON_ATTESTED_IN_CORPUS` | `1/1` |

### Ringkasan Temuan Utama Per Pasangan Kunci
- **Pagaruyung ↔ Indrapura:** Tidak ada bukti kekerabatan biologis langsung di arsip primer. Sapaan *"myn soon en soons sonen"* (`DR 1666–1667`) adalah bahasa epistolari/patronase, sedangkan perkawinan dinastik Indrapura yang terverifikasi justru berporos ke Aceh (`DR 1673`) dan Padang (`NA 8496`, 1692). Kesetaraan sebutan `Keizer` dan adopsi titulatur Minangkabau abad ke-19 (Gallop `#1414/#1853`) menandakan persaingan legitimasi diplomatik, bukan silsilah biologis tunggal.
- **Pagaruyung ↔ Sungai Pagu:** Nihil ko-okurensi langsung di korpus cetak maupun surat kurasi (`0` hit langsung). Relasi yang terverifikasi kuat justru bersifat **termediasi/horizontal**: dewan lokal *Radja Soucco Ampat & 4 Geslagten* (`1702`), asal-usul kaum & layanan elite Sungai Pagu ke Salido (*Mamma Siry Narra*, `DR 1673`), serta jalur emas pedalaman.
- **Pagaruyung ↔ Padang:** Dinasti *Panglima Padang* (*Balaimansiang / Orang Kaya Kecil*) tidak berasal dari garis darah Pagaruyung. Rumor pernikahan `1718` sempat dikoreksi VOC sebagai *"ten deele onwaar bevonden"* (`GM VII`), sebelum dicatat satu aliansi pernikahan lateral (*"een andere Radja Pasisir, neef van Suruaso, trouwde te Padang met de dochter van den panglima"*). Poros utamanya bersifat **kelembagaan-ritual**: kunjungan *Sultan Abdul Jalil* (`1716–1717`), utusan `10 Des 1752`, dan saksi kontrak bersumpah Al-Qur'an *Suruaso–Sungai Tarap* (`1779–1789`).

---

## 3. Hasil 4 Uji Kausalitas & Struktur Komputasional

### Uji 1 — Urutan Temporal & *Placebo* Granger/Lead-Lag (`1660–1789`, `N = 130` tahun)
| Pasangan Seri Waktu | Granger Maju (`X → Y`) | Placebo Balik (`Y → X`) | Vonis Anti-Overclaim |
| :--- | :---: | :---: | :--- |
| `VOC_INSTITUTIONAL_SHOCK → PAGARUYUNG_DIPLOMACY_SEAL` | `F = 1,108` (`p = 0,349`) | `F = 0,681` (`p = 0,566`) | `NULL_OR_INSUFFICIENT_POWER` |
| `VOC_INSTITUTIONAL_SHOCK → EAST_COAST_SLUIKHANDEL` | `F = 2,002` (`p = 0,117`) | `F = 1,206` (`p = 0,311`) | `NULL_OR_INSUFFICIENT_POWER` |
| `PAGARUYUNG_DIPLOMACY_SEAL → EAST_COAST_SLUIKHANDEL` | `F = 1,386` (`p = 0,250`) | **`F = 4,078` (`p = 0,0085`)** | `NULL_OR_INSUFFICIENT_POWER` (arah justru terbalik + terkonfounding volume arsip!) |

- **Peringatan Confounder Volume Arsip:** Korelasi seri `EAST_COAST_SLUIKHANDEL` dengan volume baris cetak tahunan `DR/GM/CD` mencapai **`r = 0,7622`** (`PAGARUYUNG_DIPLOMACY` `r = 0,3615`; `VOC_SHOCK` `r = 0,1308`). Oleh karena itu, data seri tahunan **tidak** mendukung klaim kausalitas linear sederhana bahwa guncangan VOC di Padang secara mekanis memicu surat/cap Pagaruyung; justru dinamika perdagangan/penyelundupan timur mendahului kemunculan diplomasi Pagaruyung pada arsip VOC.

### Uji 2 — *Difference-in-Differences* (DiD) Spasial (`1665–1704` vs `1705–1760`)
- Membandingkan proporsi peristiwa kendali kelembagaan VOC (`DEPOSITION_EXILE`, `RECOGNITIE_FISCAL`, `CRITERIA_SELECTION`, `CONTRACT_RITUAL`) di **Orbit Benteng Barat** vs **Koridor DAS Timur Otonom**:
  - **Estimasi DiD:** **`+0,5123`** (`+51,2` poin persentase)
  - **95% Bootstrap CI (`10.000` iterasi):** **`[+0,1905, +0,8095]`**
  - **Uji Fisher pasca-1705 (Barat vs Timur):** **`p = 0,000047`**
  - **Vonis:** `MEDIATED_INSTITUTIONAL_ASSOCIATION` (dengan catatan *confounder* bahwa kepadatan pencatatan VOC SWK memang berpusat di Benteng Padang).

### Uji 3 — Boolean QCA / *Fisher's Exact* Syarat Perlu & Cukup (`N = 16` Politi)
- `has_council` (dewan penghulu): **konsistensi perlu = `1,000`** (`10/10` politi yang dikooptasi menjadi *Regen* memiliki dewan penghulu).
- `has_voc_recognitie` (orbit kas/kontrak VOC): konsistensi perlu = `0,700`, konsistensi cukup = `0,778` (`p = 0,302`).
- `has_pag_cap` (cap/utusan Pagaruyung): konsistensi perlu = `0,400`, cukup = `0,444` (`p = 0,145`).
- `has_east_das` (akses sungai timur): konsistensi perlu = `0,200`, cukup = `0,400` (`p = 0,299`).
- **Makna:** Kooptasi *Regen* berkorelasi lebih erat dengan jangkauan kas/benteng VOC daripada keberadaan cap Pagaruyung, namun pada `N = 16` belum mencapai signifikansi *Fisher* tunggal sehingga dilaporkan secara deskriptif tanpa overclaim.

### Uji 4 — Struktur Kekerabatan Horizontal vs Vertikal (`89` `kin_edges` pada `adat_tree_seed.json`)
- Setelah memisahkan kunjungan utusan internal Suruaso (`Sultan Abdul Jalil ↔ Radja Suruaso` dan `Radja Pasisir ↔ Radja Suruaso` yang hanya *berkunjung* ke Padang):
  - **Poros Vertikal (`Pagaruyung/Suruaso ↔ Politi Pesisir/Luar`):** **`1` biologis/perkawinan lateral** (`12,5%`, pernikahan `1718` di Padang) berbanding **`7` adopsi/epistolari/politik** (`87,5%`).
  - **Poros Horizontal (`Pesisir ↔ Pesisir / Kaki Bukit`, mis. Padang–Indrapura, Salido–Bayang–Indrapura, Salido–Sungai Pagu, Tarusan–Padang, Padang–Pariaman/Tiku):** **`29` biologis/perkawinan** (`85,3%`) berbanding **`5` non-biologis** (`14,7%`).
  - **Odds Ratio:** **`0,0246`** (~`40,6×` lebih rendah pada poros vertikal Pagaruyung) · **Fisher's Exact `p = 0,000205`**.
- **Kesimpulan Struktural Anti-Overclaim:** Dalam korpus primer VOC, jaringan **kekerabatan biologis dan perkawinan** beroperasi kuat secara **horizontal antar-politi pesisir dan kaki bukit**, sedangkan otoritas **Pagaruyung/Suruaso** beroperasi secara **vertikal melalui mekanisme kelembagaan, cap/bevelbrief, adopsi politik-adat (*aangenomen soon*), dan ritual saksi kontrak** — bukan melalui jaringan genealogis biologis langsung ke seluruh politi rantau.
