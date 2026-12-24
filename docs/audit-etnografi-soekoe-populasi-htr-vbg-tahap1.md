# Audit Etnografi, Sebaran *Soekoe*, & Populasi Pantai Barat Sumatra (Tahap 1 — Korpus Awal `/atlas/riset/etnografi/`)

> **Pemisahan Epistemik:** Korpus ini dipisahkan secara tegas dari tesis S2 akuntansi (*Calculative Enclosure Tambang Emas Salido*). Seluruh entri HTR VOC berstatus **`HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI`** dan angka cacah jiwa/rumah tidak dijumlahkan lintas abad.

---

## 1. Berkas Kanonik yang Dihasilkan (`data/research/etnografi_swk/`)
1. [swk_soekoe_distribution.csv](../data/research/etnografi_swk/swk_soekoe_distribution.csv) — **6 entri awal** sebaran *soekoe* / *stammen* dari `NA 8504`, `8501`, `8502`, *Westenenk (1918)*, dan *Darwis Thaib (1965)*.
2. [swk_population_households.csv](../data/research/etnografi_swk/swk_population_households.csv) — **42 entri awal** cacah *coppen/koppen*, *negorijen*, *inwoners*, dan *zielen* dari `NA 8498, 8503, 8542, 8497, 8492, 8488`, *Netscher VBG XLI (1881)*, serta *Westenenk (1918)*.
3. [swk_bataviaasch_genootschap_catalog.csv](../data/research/etnografi_swk/swk_bataviaasch_genootschap_catalog.csv) — **8 sumber** *Bataviaasch Genootschap* (VBG/TBG) & etnografi: `3` sudah tersedia lokal (`BG-01` Netscher *VBG XLI*, `BG-02` Westenenk 1918, `BG-03` Darwis Thaib 1965) dan `5` target unduhan terbuka (`BG-04` E. Francis 1839, `BG-05` H. von Rosenberg *VBG XXX* 1854–1863, `BG-06` P.J. Kooreman 1892–1900, `BG-07` E.B. Kielstra 1887–1892, `BG-08` J.L. van der Toorn 1885–1891).
4. [swk_ethnography_gaps_and_fieldwork.json](../data/research/etnografi_swk/swk_ethnography_gaps_and_fieldwork.json) — **3 celah prioritas** untuk riset lapangan & modul web `/atlas/riset/etnografi/`.

---

## 2. Temuan Kunci HTR VOC (`soekoe` & Cacah Jiwa/Negorij)
* **Sebaran *Soekoe* dalam Arsip VOC (`HTR_UNCHECKED`):**
  * **`NA 8501_0185` (`1710`, Indrapura / Air Haji):** Menyebut *"radja aijeradja de panghoelos van pain tiga iboe ende panghoelos van ampat soekoe"* (*Panghulu Tiga Ibu* & *Panghulu Ampat Soekoe* — [Cek 8501_0185](https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@8501/file/NL-HaNA_1.04.02_8501_0185)).
  * **`NA 8504_0126` (`22 Mar 1713`, Padang / Air Haji):** Surat Melayu *"door radja aijerhadja nevens soekoe Jan..."* ([Cek 8504_0126](https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@8504/file/NL-HaNA_1.04.02_8504_0126)).
  * **`NA 8504_0223` (`1713`, Baros):** Menyebut *"magat soekoe..."* ([Cek 8504_0223](https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@8504/file/NL-HaNA_1.04.02_8504_0223)).
  * **`NA 8502_0306` (`1711`, Padang):** Menyebut *"de stammen Si..."* ([Cek 8502_0306](https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@8502/file/NL-HaNA_1.04.02_8502_0306)).
* **Cacah *Coppen* & *Negorijen* (`HTR_UNCHECKED`):**
  * `8498_0139` (`1705`, Pariaman: `20 Coppen`), `8498_0142` (`1705`, Pariaman/Koto Tangah: `7 negorijen`), `8503_0143` (`1712`, Baros: `400 koppen`), `8503_0304` (`1712`, Pariaman/Pauh: `63 Coppen`), `8503_0351` (`1712`, Padang: `167 Coppen`).

---

## 3. Langkah Berikutnya (Tahap 2)
1. Unduh 5 terbitan *Bataviaasch Genootschap* berstatus `BELUM_DIUNDUH_TARGET_OPEN_ACCESS` (`BG-04..BG-08`).
2. Bangun antarmuka web `/atlas/riset/etnografi/` (`tools/etnografi_swk/web/`) untuk memvisualisasikan peta sebaran *soekoe*, cacah populasi diakronis, dan celah lapangan (`GAP-ETN-01..03`).
