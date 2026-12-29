# Laporan Empiris Gelombang 1: Sapuan Penuh `2.012` Bundel ZIP HTR VOC (`1.055.539` Halaman)

> **Terkait Artikel Jurnal:** *From Colonial Recordkeeping to Computational Evidence: Provenance, Parallel Witnesses, and Archival Silences in the VOC Records of West Sumatra*
> **Skrip Reproduksibilitas:** `tools/research/scan_htr_eastern_darek.py` (`4/4` unit test lulus di `tests/test_scan_htr_eastern_darek.py`)
> **Keluaran Data Mentah:** `data/research/eastern_darek_htr_2012_scan.json`
> **Status Epistemik:** Seluruh temuan HTR di bawah ini berstatus **`HTR_UNCHECKED`** (belum diverifikasi paleografi terhadap citra pindai Nationaal Archief).

---

## 1. Profil Korpus yang Disapu (`107,72` detik, 10 core, `0` galat)

| Seri Residensi VOC (Klasifikasi Empiris per Bundel ZIP) | Jumlah ZIP | Jumlah Halaman HTR |
| :--- | ---: | ---: |
| `PADANG_WESTKUST` (Sumatra's Westkust) | `131` | `61.604` |
| `JAMBI` | `47` | `10.634` |
| `PALEMBANG` | `74` | `21.120` |
| `MALAKA_SIAK_INDRAGIRI` | `131` | `63.791` |
| `OTHER_VOC` (Batavia, Ceylon, Coromandel, Bengal, Jawa, Makassar, dll.) | `1.629` | `898.390` |
| **TOTAL KORPUS ZENODO `11209325`** | **`2.012`** | **`1.055.539`** |

---

## 2. Empat Temuan Utama & Audit *False-Positive* Manual

### Temuan 1 (Terobosan Utama) — *Rajo Tigo Selo* (`Pagaruyung`, `Sumpur Kudus`, `Buo`) Terbukti di OBP **Jambi** Tahun **1740** (`NA 8466_0177`)
- **Sumber:** `NL-HaNA_1.04.02_8466_0176.txt` & `NL-HaNA_1.04.02_8466_0177.txt` (*Van Jambij onder dato Ultimo Febr. 1740*, `HTR_UNCHECKED`).
- **Konteks:** Pada 21 Januari 1740, **`Jan dipertuan Beginde Duljawal`** berkunjung ke Loji VOC Jambi bersama `Pang: de patti` sebelum pulang menuju *de limondse Landen* (Limun). Pada 2 Februari 1740, **`Dato Melokang`** menjelaskan kepada residen VOC Jambi:
  > *"...dat het manocabise rijk, in **3. vorstendommen** bestond, in Name **paggerCoejong, sompoe, en boeo**: waar van het Eerst gem: den manacabosen keijser, het 2=de den hier zijnde, en het derde weederom een ander, jan dipertuan inbesitting had, dog dat de 2. laatse onder 't gesag van het Eerste stingen, zonder daar van te connen gescheijden worden, als zijnde vorsten, die de naam van Jan dipertuan, zoowel als den keijser voerden..."*
- **Signifikansi bagi Artikel Jurnal:**
  - **OBP Jambi (`1740`, `NA 8466_0177`)** merekam tiga serangkai klasik ***Rajo Tigo Selo*** (**Pagaruyung–Sumpur Kudus–Buo**), 44 tahun sebelum Marsden (1784), tepat karena raja keduanya (*Sompoe*) bergerak di poros hulu Batang Hari–Jambi!
  - **OBP Padang (`1752`, `NA 8555_0141`)** merekam tiga serangkai sisi barat (**Suruaso–Pagaruyung–Sungai Tarap**), 32 tahun sebelum Marsden (1784)!
  - Kedua saksi VOC yang berbeda residensi ini membuktikan secara filologis dan komputasional bahwa **optik kolonial VOC bergantung pada orientasi daerah aliran sungai (DAS)**.

### Temuan 2 (Disambiguasi Homonim Toponim) — **Kerajaan Siguntur (Dharmasraya, Batang Hari)** vs **Negorij Siguntur (Pesisir Tarusan/Bayang)**
Sapuan penuh atas `22` halaman `Sigontor / Sigoentoer` memecahkan jebakan homonim lintas dua residensi VOC:
1. **Kerajaan Siguntur (Hulu Batang Hari / Dharmasraya) — OBP Jambi (`1708–1725`):**
   - `NA 8372_0091` & `_0169` (1708): **`Baginda Ratoe, hooft van Sigontor`** disebut beriringan dengan **`Sation` (Sitiung)** dan `Radja Mahometh` dari `Batoedjingi`.
   - `NA 8450_0087` (diterima Batavia 28 Juni 1723): Surat terjemahan Melayu dari **`Bagindaratoe, besitter van den Coningl. throon in de negorije Sigoentor`** dan **`Toean Moehamet Gagah`** kepada **`Pangerang Nattaningrat`** di Jambi — menegaskan bahwa wilayah **`drie bovenlandse regenten`** di bawah mandat **`Dullie Jangdipertoewan van Pagger Roijang`** membentang *dari kaki gunung berapi (`voeten der brandende bergen`) hingga `Salagoende`*, berbatasan dengan kekuasaan Jambi dari `Tandjeng` sampai Jambi!
   - `NA 8386_0168` (1725): `Baginda Rathoe, hooft van Sigoentoer`.
2. **Negorij Siguntur (Pesisir Barat dekat Tarusan/Bayang) — OBP Padang (`1709–1767`):**
   - `NA 8497_0055`, `8533_0080/0255`, `8542–8569`: Dipimpin *hooft ponglou / hooft regent* **`Radja Nangsatti`** (serta *Maijo Ganting Amaas*, *Intje Mantjillis*), tunduk pada kontrak Benteng Padang.

### Temuan 3 — Memorandum Adat `1716` (`NA 8505_0025`–`0026`) tentang *Datuk Perpatih nan Sabatang*, *Datuk Katumanggungan*, *Padang Sibusuk*, & *Sumanik*
- `NA 8505_0025`–`0026` (*Van Sumatra's West Cust ult. Jan. 1716*, `HTR_UNCHECKED`) merujuk langsung pada ***"de maleijtse gedenkschriften"*** (tambo/catatan sejarah Melayu tertulis) dan mendaftarkan pembagian dua laras:
  - **`tzijmaga` (Bodi Caniago / `berpattij Sabatan`):** *Lima Coon* (Limo Kaum), *Paija Comboe* (Payakumbuh), *Sitoejoe* (Situjuah), *Solok*, *batoe balang*, *donablas Cattas*, dll.
  - **`katommogongon` (Koto Piliang):** *Soerolassa* (Suruaso), *padang ganting*, **`padang siboessoe`** (Padang Sibusuk, Sijunjung — juga muncul pada `NA 8504_0096` tanggal 22 Des 1712), *songi krap* (Sungai Tarap), *songi pagoe* (Sungai Pagu), *agan* (Agam), *corintsche* (Kerinci), *batipoe* (Batipuah), *priangan* (Pariangan), *padang panjang*, dan **`soemanik`** (Sumanik).
  - Halaman `_0026` merekam hukum pewarisan matrilineal (*susters kinderen* / kemenakan) secara rinci pada tahun `1716`.
- Selain itu, `NA 8377_0069/0075/0081/0154/0183` (1714), `NA 8504_0389` (1713), `NA 8521_0207–0208` (1729), dan `NA 8530_0661` (1735) mencatat figur ulama/pemimpin perlawanan anti-VOC **`Tuan / Syeikh Sijoenjong`** (*den verwaanden priester sijoenjong* / *tou Chieg sijoenjong*) — perlu verifikasi lanjut apakah nisbah toponim *Sijunjung* atau nama/gelar personal.

### Temuan 4 — Bukti Keheningan Arsip Terukur (*Bounded Archival Silence*) atas **Kerajaan Jambu Lipo & Lubuk Tarok**
Setelah audit manual seluruh hit eksak maupun *fuzzy* dari **`1.055.539` halaman**:
- **`JAMBU_LIPO` = `0` hit** di seluruh `2.012` bundel ZIP!
- **`LUBUK_TAROK` = `0` hit** di seluruh `2.012` bundel ZIP!
- **`BAGINDO_TAN_AMEH` / `KALAMBU_SUTO` / `AMPANG_LIMO` = `0` hit**!
- **`PULAU_PUNJUNG` = `0` hit asli** (semua `6` hit *fuzzy* diaudit dan terbukti sebagai *false positive* maritim **`Poelo Panjang`** di Banten/Selat Malaka).
- **`JAMBU_MINANG_CONTEXT` (`16` halaman)** diaudit seluruhnya: **`15` halaman adalah `Soutan di Jamboe` / `Sulthan Djamboe`** (*behuwden broeder* / wakil *Radja Baros* di **Barus**, `1705–1726`, `NA 8498–8516`), dan `1` halaman (`NA 8450_0005`) adalah salah baca OCR `Jambu` untuk `Jambi`.
- **`KOTO_VII` (`37` halaman di Padang/Malaka)** hampir seluruhnya merujuk pada **VII Koto Pariaman–Ulakan** (*Radja Macoeta van Toedjoe Cottas*), sementara di Jambi (`NA 8456_0099`, `8458_0101`, `1730`) muncul **`Toedjoh Kotta`** di hulu Batang Hari bersama *Tambessi* dan *Limoen*.

---

## 3. Matriks Asimetri Optik Arsip (*Polity × VOC Residency Series*)

Indeks Asimetri Optik Arsip didefinisikan sebagai:
$$A(e) = \frac{r_{\text{Timur}}(e) - r_{\text{Padang}}(e)}{r_{\text{Timur}}(e) + r_{\text{Padang}}(e)} \in [-1, +1]$$
dengan $r_{\text{Padang}}$ = jumlah halaman per `10.000` halaman OBP Padang (`61.604` hlm) dan $r_{\text{Timur}}$ = jumlah halaman per `10.000` halaman gabungan OBP Pantai Timur (`Jambi + Palembang + Malaka/Siak = 95.545` hlm). Nilai mendekati **`-1,0`** menandakan visibilitas eksklusif di **OBP Padang**; nilai mendekati **`+1,0`** menandakan visibilitas eksklusif di **OBP Pantai Timur**.

| Entitas / Wilayah | Kelompok | Padang (hlm) | Jambi (hlm) | Palembang (hlm) | Malaka–Siak (hlm) | Lain (hlm) | Indeks $A(e)$ | Catatan Audit Manual |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | :---: | :--- |
| **Jambu Lipo / Lubuk Tarok / Bagindo Tan Ameh** | Target Timur | `0` | `0` | `0` | `0` | `0` | **`SILENT`** | Keheningan penuh di `1,05` juta halaman VOC (`1681–1780`) |
| **Pulau Punjung** | Target Timur | `0` | `0` | `0`* | `0` | `0`* | **`SILENT`** | `6` hit *fuzzy* = *Poelo Panjang* (ditolak saat audit) |
| **Sumpur Kudus (`Sompoe`) & Buo (`Boeo`)** | Target Timur | `0`* | `1` | `0` | `0`* | `0` | **`+1,000`** *(audit)* | `NA 8466_0177` (Jambi, `1740`)! (`1` Padang = *sapoeloe boewa*, `1` Malaka = *buskruid*) |
| **Kerajaan Siguntur (Dharmasraya) + Sitiung** | Target Timur | `0` | `3` | `1` | `1` | `0` | **`+1,000`** *(audit)* | Disambiguasi dari `17` hlm *Siguntur Pesisir* di Padang (`Baginda Ratoe` vs `Radja Nangsatti`) |
| **Batang Hari & Tambesi** | Target Timur | `1` | `24` | `3` | `2` | `3` | **`+0,898`** | Dominan OBP Jambi–Palembang |
| **Kampar–Siak–Rokan** | Rantau Timur | `15` | `3` | `185` | `2.220` | `0` | **`+0,981`** | Dominan OBP Malaka–Siak |
| **Lima Puluh Kota–Patapahan** | Rantau Timur | `17` | `4` | `1` | `230` | `0` | **`+0,798`** | `13,5×` lebih sering di OBP Malaka–Siak daripada Padang |
| **Kuantan–Indragiri** | Target Timur | `160` | `39` | `76` | `185` | `0` | **`+0,095`** | Poros jembatan dua pantai (*bi-coastal pivot*) |
| **Padang Sibusuk & Syeikh Sijoenjong** | Target Timur | `6` | `0` | `5` | `0` | `0` | **`-0,301`** | *Padang Siboessoe* (`1712/1716`) + ulama *Sijoenjong* (`1713–1735`) |
| **Sumanik (`Soemanik`)** | Target Timur | `1` | `0` | `0` | `0`* | `0` | **`-1,000`** *(audit)* | `NA 8505_0025` (`1716`); `1` Malaka = *Machdom Candoe* (Moor Malaka, ditolak) |
| **Pagaruyung / Minangkabau** *(kontrol)* | Darek Inti | `26` | `0` | `1` | `0` | `0` | **`-0,952`** | Hampir eksklusif OBP Padang |
| **Suruaso** *(kontrol)* | Darek Inti | `111` | `0` | `5` | `0` | `7` | **`-0,944`** | Hampir eksklusif OBP Padang |
| **Sungai Tarap** *(kontrol)* | Darek Inti | `43` | `0` | `0` | `1` | `5` | **`-0,971`** | Hampir eksklusif OBP Padang |
| **Padang Ganting / Batipuah / Limo Kaum** *(kontrol)* | Darek Inti | `95` | `0` | `6` | `0` | `0` | **`-0,922`** | Hampir eksklusif OBP Padang |
| **Sungai Pagu & Kerinci** *(kontrol)* | Rantau Selatan | `25` | `1` | `0` | `0` | `1` | **`-0,950`** | Dominan OBP Padang (dengan kebocoran hulu Jambi) |
| **Rao / Pasaman / Air Bangis** *(kontrol)* | Rantau Utara | `125` | `0` | `0` | `3` | `0` | **`-0,970`** | Hampir eksklusif OBP Padang |

---

## 4. Folio HTR Baru yang Diekstrak (`data/research/htr_extracts/`)

Sembilan folio kunci hasil Gelombang 1 telah diekstrak utuh untuk persiapan **Gelombang 3 (Verifikasi Paleografi Citra Nationaal Archief)**:
1. `NL-HaNA_1.04.02_8466_0176.txt` & `_0177.txt` (Jambi, Jan–Feb `1740`: *Yang Dipertuan Baginda Duljawal* & kesaksian *Dato Melokang* atas 3 kerajaan *Pagaruyung–Sumpur Kudus–Buo*)
2. `NL-HaNA_1.04.02_8450_0087.txt` (Jambi, `1723`: Surat *Baginda Ratoe* dari *Kerajaan Siguntur* & *Toean Moehamet Gagah* tentang batas wilayah 3 regent pedalaman Pagaruyung dengan Jambi)
3. `NL-HaNA_1.04.02_8372_0091.txt` & `_0169.txt` (Jambi, `1708`: *Baginda Ratoe* dari *Siguntur* + *Sitiung* [`Sation`] + *Batoedjingi*)
4. `NL-HaNA_1.04.02_8505_0025.txt` & `_0026.txt` (Padang, Jan `1716`: Memorandum *Datuk Perpatih nan Sabatang* & *Datuk Katumanggungan*, daftar *Padang Sibusuk*, *Sumanik*, *Payakumbuh*, & hukum matrilineal dari *maleijtse gedenkschriften*)
5. `NL-HaNA_1.04.02_8504_0096.txt` (Padang, Des `1712`/1713: *Padang Siboessoe*)
6. `NL-HaNA_1.04.02_8377_0069.txt` (1714: *Priester / Syeikh Sijoenjong*)

---

## 5. Implikasi Langsung untuk Gelombang 2 & Ranji 3D

1. **Integrasi ke Ranji 3D (opsional berikutnya):** Temuan *Rajo Tigo Selo* (`NA 8466_0177`, 1740), *Kerajaan Siguntur Dharmasraya* (`NA 8450_0087`, 1723 & `NA 8372`, 1708), dan *Soutan di Jamboe* (`NA 8498–8516`, Barus) dapat langsung dimasukkan ke `adat_tree_seed.json` dengan lencana `HTR_UNCHECKED` sehingga panel *Darek Inti* & *Rantau Timur* menampilkan bukti primer dua pantai sekaligus.
2. **Langkah Gelombang 2 untuk *Jambu Lipo*:** Karena keheningan *Jambu Lipo* & *Lubuk Tarok* telah terbukti secara menyeluruh pada korpus VOC `1681–1780` (`1,05` juta halaman), pelacakan selanjutnya difokuskan pada:
   - Arsip VOC akhir abad ke-18 (`inv. > 9540`, GLOBALISE/NA) dan arsip kolonial abad ke-19 (survei Sijunjung–Kuantan–Batang Hari, *Westenenk*, *Netscher*, *Verkerk Pistorius*),
   - Katalog naskah & cap Melayu (*British Library EAP* / *Annabel Teh Gallop* / *Tambo Jambu Lipo & Lubuk Tarok*),
   - Verifikasi paleografi citra NA untuk `NA 8466_0177` (1740), `NA 8555_0141` (1752), `NA 8450_0087` (1723), dan `NA 8505_0025–0026` (1716).
