# Paket Tabel & Hasil Pemodelan Komputasional Jurnal

> **Target Artikel:** *From Colonial Recordkeeping to Computational Evidence: Provenance, Parallel Witnesses, and Archival Silences in the VOC Records of West Sumatra*

## Tabel 1. Indeks Asimetri Optik Arsip $A(e)$ dengan 95% Bootstrap CI (`1.055.539` Halaman VOC HTR)

| Entitas / Wilayah | Padang (hlm) | Pantai Timur (hlm) | Rate Padang (/10k) | Rate Timur (/10k) | $A(e)$ | 95% CI | Fisher $p$ | Rezim Optik |
| :--- | ---: | ---: | ---: | ---: | :---: | :---: | :---: | :--- |
| `JAMBU_LIPO` | 0 | 0 | 0.00 | 0.00 | **SILENT** | — | `1.00e+00` | ARCHIVAL_SILENCE |
| `JAMBU_MINANG_CONTEXT` | 14 | 2 | 2.27 | 0.21 | **-0.831** | [-1.000, -0.554] | `9.77e-05` | PADANG_WESTKUST_DOMINANT |
| `LUBUK_TAROK` | 0 | 0 | 0.00 | 0.00 | **SILENT** | — | `1.00e+00` | ARCHIVAL_SILENCE |
| `BAGINDO_TAN_AMEH_KALAMBU` | 0 | 0 | 0.00 | 0.00 | **SILENT** | — | `1.00e+00` | ARCHIVAL_SILENCE |
| `SIJUNJUNG` | 6 | 5 | 0.97 | 0.52 | **-0.301** | [-0.790, +0.318] | `3.59e-01` | BICOASTAL_BRIDGE |
| `KOTO_VII` | 36 | 1 | 5.84 | 0.10 | **-0.965** | [-1.000, -0.882] | `5.20e-14` | PADANG_WESTKUST_DOMINANT |
| `SUMPUR_KUDUS` | 0 | 0 | 0.00 | 0.00 | **SILENT** | — | `1.00e+00` | ARCHIVAL_SILENCE |
| `BUO_LINTAU` | 1 | 2 | 0.16 | 0.21 | **+0.127** | [-1.000, +1.000] | `1.00e+00` | BICOASTAL_BRIDGE |
| `PULAU_PUNJUNG_DHARMASRAYA` | 0 | 2 | 0.00 | 0.21 | **+1.000** | [+1.000, +1.000] | `5.23e-01` | EAST_COAST_DOMINANT |
| `SIGUNTUR` | 17 | 5 | 2.76 | 0.52 | **-0.681** | [-0.918, -0.358] | `5.89e-04` | PADANG_WESTKUST_DOMINANT |
| `MAKHUDUM_SUMANIK` | 1 | 1 | 0.16 | 0.10 | **-0.216** | [-1.000, +1.000] | `1.00e+00` | BICOASTAL_BRIDGE |
| `BATANG_HARI` | 1 | 29 | 0.16 | 3.04 | **+0.898** | [+0.675, +1.000] | `1.28e-05` | EAST_COAST_DOMINANT |
| `KUANTAN_INDRAGIRI` | 160 | 300 | 25.97 | 31.40 | **+0.095** | [+0.009, +0.188] | `5.57e-02` | BICOASTAL_BRIDGE |
| `LIMA_PULUH_KOTA_PATAPAHAN` | 17 | 235 | 2.76 | 24.60 | **+0.798** | [+0.710, +0.885] | `2.90e-32` | EAST_COAST_DOMINANT |
| `KAMPAR_SIAK_ROKAN` | 15 | 2408 | 2.44 | 252.03 | **+0.981** | [+0.971, +0.990] | `0.00e+00` | EAST_COAST_DOMINANT |
| `RAO_PASAMAN` | 125 | 3 | 20.29 | 0.31 | **-0.970** | [-1.000, -0.932] | `1.05e-46` | PADANG_WESTKUST_DOMINANT |
| `SUNGAI_PAGU_KERINCI` | 25 | 1 | 4.06 | 0.10 | **-0.950** | [-1.000, -0.826] | `1.10e-09` | PADANG_WESTKUST_DOMINANT |
| `PAGARUYUNG_MINANGKABAU` | 26 | 1 | 4.22 | 0.10 | **-0.952** | [-1.000, -0.820] | `4.47e-10` | PADANG_WESTKUST_DOMINANT |
| `SURUASO` | 111 | 5 | 18.02 | 0.52 | **-0.944** | [-0.988, -0.891] | `9.30e-39` | PADANG_WESTKUST_DOMINANT |
| `SUNGAI_TARAP` | 43 | 1 | 6.98 | 0.10 | **-0.971** | [-1.000, -0.903] | `8.74e-17` | PADANG_WESTKUST_DOMINANT |
| `PADANG_GANTING_BATIPUAH` | 95 | 6 | 15.42 | 0.63 | **-0.922** | [-0.975, -0.851] | `1.48e-31` | PADANG_WESTKUST_DOMINANT |
| `RAJO_ADAT_IBADAT_BASA` | 27 | 4 | 4.38 | 0.42 | **-0.826** | [-0.962, -0.632] | `4.92e-08` | PADANG_WESTKUST_DOMINANT |

## Tabel 2. *Capture–Recapture* (Chapman–Lincoln–Petersen & Chao1) Lintas 3 Aliran Saksi

- **Entitas/Polity Teramati ($S_{\text{obs}}$):** `14` (VOC Cetak $n_1=11$, VOC HTR $n_2=14$, EIC $n_3=9$, irisan cetak∩HTR $m_{12}=11$)
- **Estimasi Chapman–Lincoln–Petersen:** $\hat{N} = 14.0$ ($\text{SE} = 0.0$, 95% CI `[14.0, 14.0]`)
- **Batas Bawah Chao1:** $S_{\text{Chao1}} = 14.0$ ($f_1=1, f_2=3$)

## Tabel 3. Kalibrasi Galat HTR Berbasis *PAGE-XML Ground Truth* & Batas *False-Negative*

- **Sampel PAGE-XML dievaluasi:** `74` halaman (dari `4735` berkas XML lokal; `835` bigram nama diri)
- **Kemiripan Karakter Rata-Rata / Median:** `0.6589` / `0.6550` (proksi CER `0.3411`)
- **Probabilitas Deteksi Tunggal (`fuzzy>=78`):** $p_{\text{det}} = 0.9557$
- **Batas *False-Negative* $P(0\text{ hit} \mid k)$:** $k=1: 0.04431$, $k=2: 0.00196$, $k=3: 0.00009$, $k=5: 0.00000$, $k=10: 0.00000$

## Tabel 4. Sentralitas Jejaring Perdagangan–Diplomasi–DAS (`networkx`, Modularitas $Q = 0.3016$)

| Simpul | Kelompok | Derajat | Derajat Bobot | Betweenness | PageRank | Komunitas |
| :--- | :--- | ---: | ---: | ---: | ---: | :---: |
| Jambi, Limun & Tambesi | `RANTAU_TIMUR` | 9 | 38 | 0.2079 | 0.0724 | C1 |
| Emas (Goud / Limoens Goud) | `COMMODITY` | 9 | 39 | 0.1605 | 0.0722 | C1 |
| Patapahan & Kampar | `RANTAU_TIMUR` | 8 | 34 | 0.1219 | 0.0636 | C2 |
| Kain & Garam (Cleeden/Zout) | `COMMODITY` | 6 | 25 | 0.1057 | 0.0496 | C2 |
| Pagaruyung & Suruaso | `DAREK_INTI` | 8 | 33 | 0.0999 | 0.0630 | C1 |
| Padang (Benteng VOC) | `PESISIR_BARAT` | 6 | 24 | 0.0960 | 0.0492 | C3 |
| Lada (Peper) | `COMMODITY` | 4 | 17 | 0.0869 | 0.0401 | C3 |
| Recognitie Kas VOC & Pembuangan | `MECHANISM` | 5 | 19 | 0.0703 | 0.0448 | C3 |
| Sluikhandel / Pengalihan Timur | `MECHANISM` | 8 | 30 | 0.0696 | 0.0592 | C4 |
| Siguntur Dharmasraya & Sitiung | `RANTAU_TIMUR` | 5 | 22 | 0.0527 | 0.0431 | C1 |
| Siak & Malaka | `RANTAU_TIMUR` | 5 | 22 | 0.0398 | 0.0435 | C2 |
| Hadiah Kain & Kontrak Otonom | `MECHANISM` | 6 | 24 | 0.0361 | 0.0481 | C2 |

## Audit Integritas Lintas-Aplikasi (`Canonical Crosswalk`)

- **Status:** `all_checks_passed = True` (`missing_refs = 0`, `ranji_confirmed_leaks = 0`)
- **Cakupan:** Ranji 3D (`587` pemegang, `89` kin_edges) × Graf 2.1.1 (`1214` simpul, `2969` tepi) × `/regen/` (`22` wilayah, `93` transisi, `53` elite).
