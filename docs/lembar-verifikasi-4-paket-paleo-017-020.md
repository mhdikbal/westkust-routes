# Lembar Verifikasi Visual Paleografi: 4 Paket `NEEDS_VISUAL_CHECK` (`PALEO-017` s.d. `PALEO-020`)

> **Status Epistemik Saat Ini:** `NEEDS_VISUAL_CHECK` (diambil dari `data/research/paleography_verification_queue.csv`).  
> **Aturan Keras:** Jangan ubah status menjadi `VERIFIED_MATCH` sebelum peneliti/paleografer memeriksa langsung citra pindaian asli Nationaal Archief (`NL-HaNA 1.04.02`) melalui tautan IIIF di bawah ini.

---

## Ringkasan 4 Paket Tersisa (dari 20 Paket Antrean; 16 Sudah `VERIFIED_MATCH`)

| Paket | Inv & Scan | Tahun (Est.) | Cakupan Tempat | Token HTR Target | Kandidat Bacaan Peneliti |
| :--- | :--- | :---: | :--- | :--- | :--- |
| **`PALEO-017`** | `8498_0015` | `1705` | Padang, Pauh, XIII Koto, Batavia | `maracamat`; `panglima radja alam`; `algemeene gerechtigheijt`; `bongise militairen` | *Marah Laut*; *Panglima Radja Alam I*; *Rekening van Algemeene Geregtigheijt*; *Buginese militairen* |
| **`PALEO-018`** | `8505_0029` | `1716` | Padang | `belij messian`; `samague`; `tanjang`; `mandejling`; `magesamporna`; `moara laant` | *Balaimansiang*; *Caniago (?)*; *Tanjung*; *Mandailing*; *Magesamporna*; *Marah Laut* |
| **`PALEO-019`** | `8508_0086` | `1719` | Padang, Salido, Pulau Cingkuk | `recognitie`; `saliemoe`; `abraham verspreet`; `negotie grootboeken` | *Recognitie / Algemeene Geregtigheijt*; *Salimoet*; Instruksi Abraham Verspreet `23 Mei 1667` |
| **`PALEO-020`** | `8557_0294` | `1755` | Padang | `radija Pingang`; `radpa mongsor`; `banthara Southan bazaar`; `koningelijk geslagt` | *Radja Lingang*; *Radja Mangsor*; *Bandhara Sutan Besar*; *koninklijk geslacht* |

---

## Rincian & Daftar Periksa Tiap Paket

### 1. `PALEO-017` — `NL-HaNA 1.04.02_8498_0015` (`1705`, Padang–Pauh–XIII Koto)
- **URL Scan NA:** https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/8498/file/NL-HaNA_1.04.02_8498_0015
- **Berkas HTR Lokal:** `data/research/htr_extracts/NL-HaNA_1.04.02_8498_0015.txt`
- **Kutipan HTR Mentah:**
  > *"het dimoveeren van Panglima radja alam ... ende de aanstellinge van Maharadja Jndra in desselfs plaats, mitsgaders van sijnen broeder maracamat"*
- **Fokus Pemeriksaan Visual:**
  - [ ] Cek apakah token HTR `maracamat` pada scans `0015–0020` (hlm. 7–12) terbaca sebagai **`Marah Laut`** (saudara *Panglima Radja Alam*) atau ejaan lain.
  - [ ] Konfirmasi ejaan *`algemeene gerechtigheijt`* dan *`bongise militairen`*.

### 2. `PALEO-018` — `NL-HaNA 1.04.02_8505_0029` (`1716`, Padang)
- **URL Scan NA:** https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/8505/file/NL-HaNA_1.04.02_8505_0029
- **Berkas HTR Lokal:** `data/research/htr_extracts/NL-HaNA_1.04.02_8505_0029.txt`
- **Kutipan HTR Mentah:**
  > *"Den Panglimaradja gen=t orangcaija kitchil uijt 't geslagte belij messian ... Den dato bhandaragen=t magesamporna uijt geslagte belij messian"*
- **Fokus Pemeriksaan Visual:**
  - [ ] Verifikasi daftar suku *12 penghulu* Padang (`1666–1716`, scans `0028–0031`, fol. 20–23): `belij messian` (*Balaimansiang*), `samague` (*Caniago (?)*), `tanjang` (*Tanjung*), `mandejling` (*Mandailing*), `magesamporna`, dan `moara laant` (*Marah Laut*).

### 3. `PALEO-019` — `NL-HaNA 1.04.02_8508_0086` (`1719`, Padang–Salido–Pulau Cingkuk)
- **URL Scan NA:** https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/8508/file/NL-HaNA_1.04.02_8508_0086
- **Berkas HTR Lokal:** `data/research/htr_extracts/NL-HaNA_1.04.02_8508_0086.txt`
- **Kutipan HTR Mentah:**
  > *"agtervolgens het ter nederstaende inde jnstructie, nagelaten doorwijlen dE: heer abraham verspreet ... gedateerd den 23. maij 1667"*
- **Fokus Pemeriksaan Visual:**
  - [ ] Verifikasi angka tahun `23. maij 1667`, ejaan `saliemoe` (*Salimoet*), dan nominal gulden `Recognitie` pada laporan Abraham Patras `27 Mar 1719` (khususnya scan `0089`, fol. 42, 77–82).

### 4. `PALEO-020` — `NL-HaNA 1.04.02_8557_0294` (`1755`, Padang)
- **URL Scan NA:** https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/8557/file/NL-HaNA_1.04.02_8557_0294
- **Berkas HTR Lokal:** `data/research/htr_extracts/NL-HaNA_1.04.02_8557_0294.txt`
- **Kutipan HTR Mentah:**
  > *"de eerste een ijverig man indienst van d EComp: zijnde ... dog aan geen koningelijk geslagt ende andere in directe linie daer van is afdaalende"*
- **Fokus Pemeriksaan Visual:**
  - [ ] Verifikasi nama kandidat pada laporan Dewan Padang `23 Apr 1755` (scans `0293–0295`, fol. 263–265): `radija Pingang` (*Radja Lingang*), `radpa mongsor` (*Radja Mangsor*), dan `banthara Southan bazaar` (*Bandhara Sutan Besar*), serta frasa kriteria suksesi *"geen koningelijk geslagt"*.
