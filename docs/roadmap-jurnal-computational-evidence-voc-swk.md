# Peta Jalan Riset & Cetak Biru Artikel Jurnal

> **Judul Target Artikel:**
> ***From Colonial Recordkeeping to Computational Evidence: Provenance, Parallel Witnesses, and Archival Silences in the VOC Records of West Sumatra***
>
> **Status:** Versi 1.0 (disusun di atas basis data & mesin matematis Ranji 3D v1.1.1 — komit `3660be8`..`4874523`)
> **Prinsip Epistemik Wajib:** Nol fabrikasi sumber; pemisahan tegas antara `KORPUS_CETAK`, `HTR_UNCHECKED` (belum diverifikasi paleografi citra), `TAMBO_ADAT`, dan `LITERATUR`; tidak ada penyamaan identitas (`CONFIRMED`) tanpa bukti verbatim primer.

---

## 1. Arsitektur Artikel Jurnal (4 Pilar Utama)

Artikel ini tidak sekadar menyajikan katalog tokoh atau visualisasi silsilah, melainkan mendemonstrasikan bagaimana catatan administrasi kolonial VOC dapat diubah menjadi **bukti komputasional yang dapat diaudit (*auditable computational evidence*)** dengan tetap menampakkan bias optik, ketidakpastian identifikasi, dan keheningan arsipnya.

### Pilar I — *Colonial Recordkeeping & Provenance* (Jejak Sumber yang Terlacak)
- **Unit Dasar Bukti:** Setiap node pada korpus Ranji 3D (`553` entri seed; `550` entri visualisasi aktif + karantina; `77` tepi kekerabatan verbatim `kin_edges`; `492` tepi relasional total) terikat pada *locator* sumber yang dapat diverifikasi kata demi kata (`test_seed_quotes_found_at_locators`).
- **Stratifikasi Epistemik Eksplisit (4 Lapisan Terpisah):**
  1. `KORPUS_CETAK`: *Dagh-Register* (`DR`), *Generale Missiven* (`GM`), *Corpus Diplomaticum* (`CD`), *Vogel/Hesse* (`1704`), *Marsden* (`1784`).
  2. `HTR_UNCHECKED`: Transkripsi mesin GLOBALISE / Zenodo `11209325` (`NL-HaNA 1.04.02`) yang **wajib** diberi lencana peringatan sampai dicocokkan langsung dengan citra pindai Nationaal Archief.
  3. `TAMBO_ADAT`: Tradisi lokal (*Tambo Inderapura*, *Undang-Undang Adat Minangkabau*, *Tambo Jambu Lipo / Lubuk Tarok*, doktrin *Sapiah Balahan–Kuduang Karatan–Kapak Radai–Timbang Pacahan*, struktur *Rajo Tigo Selo* & *Basa Ampek Balai* — `8` lembaga pembanding pada `tambo_adat_layer.py`) diperlakukan sebagai **saksi pembanding yang disandingkan, bukan dicampur ke statistik primer VOC**.
  4. `LITERATUR`: Studi sekunder (*Westenenk*, *Drakard*, *Kroeskamp*, *Dobbin*, *Kathirithamby-Wells*, *Gallop*) untuk konteks historiografis dan triangulasi.

### Pilar II — *Computational Evidence* (Formalisme Matematis yang Terukur)
Seluruh klasifikasi, pembersihan kandidat, dan tata letak ranji dijalankan secara deterministik di Python (`tools/adat_viz/`), bukan melalui kurasi ad-hoc:

| Komponen | Model Matematis | Hasil Empiris Terverifikasi (Basis `math_pack.json`) | Modul |
| :--- | :--- | :--- | :--- |
| **Pembersihan Kategori Geografis** | *Bayesian Multi-Signal Geo-Posterior* + *2-Pass Harmonic Label Propagation* (ambang $P_{\max} \ge 0{,}85$, entropi $H \le 0{,}80$ bit) | `542` entri aktif bersih di `9` wilayah Sumatra (`507` kanonis + `35` dipulihkan dari `PESISIR_UMUM`); `8` entri dikarantina (`7` luar Sumatra + `1` tak terlokalisasi); wadah taksonomi artifisial `PESISIR_UMUM` dihapus. | `category_cleaner.py` |
| **Rekonsiliasi & Deduplikasi Entitas** | *Fellegi–Sunter EM* (`377` pasangan kandidat, $\hat{\pi} = 0{,}5067$) + *Hard Cannot-Link Constraints* + *Sample-Adjusted Spatial Entropy* $H_{\text{adj}}(t)$ + Kernel Spasio-Temporal $K(\Delta t, d_{\text{km}})$ | `107` pasangan *Cannot-Link* (`0` pelanggaran; `49` veto otomatis); `22` kandidat *false-positive* dibersihkan (`19` homonim gelar lintas wilayah seperti *Radja Pasisir*, `2` ketidaklayakan spasio-temporal, `1` luar kategori); menyisakan `5` duplikat keras (*Tier 1*), `21` kandidat jejak (*Tier 2*), dan `2` mobilitas lintas tempat (*Tier 3*); waktu hitung `169 ms`. | `dedup_engine.py` |
| **Tata Letak Ranji 4-Lapisan Tanpa Tumpang Tindih** | *Union-Find Acyclic Spanning-Forest Gate* + *Layered Sugiyama* (`16:9`) dengan prioritas `KIN` → `CANDIDATE_ID` → `SUCCESSION` → `CO_ATTEST` | `9/9` pohon wilayah (`REGION:*`) memiliki **`0` tumpang tindih kartu (`card_overlaps = 0`)** dan menghubungkan entri yang sebelumnya terpecah menjadi pulau `1–4` node tanpa menciptakan siklus visual. | `math_engine.py`, `layout_math_solver.py` |
| **Dinamika Temporal & Struktur Gelar** | *Poisson Temporal Bursts* (`era_bursts`) + *Correspondence Analysis* (`correspondence_analysis`) + *Leiden Communities* | Asosiasi signifikan wilayah–gelar (*Cramér's* $V = 0{,}4713$), membedakan rezim kolonial pesisir (*Regen/Panglima* di Padang–Salido–Painan) dari rezim pedalaman/kerajaan (*Keizer/Sultan/Yang Dipertuan*). | `math_engine.py` |

### Pilar III — *Parallel Witnesses* (Saksi Paralel & Triangulasi Lintas Arsip)
Kasus-kasus kunci yang membuktikan kekuatan penggabungan HTR VOC + korpus cetak + saksi non-VOC:
1. **Tripartit Pagaruyung 32 Tahun Sebelum Marsden (1752 vs 1784):**
   - `NA 8555_0141` (*HTR_UNCHECKED*, 1752) mencatat *"ouden zulthan Maharadja Alpha"* serta *"de 3 thans bysondere Rijken van Sourouassa, Paggerroeijong en Songitrap"* — menjadi saksi VOC kontemporer atas pembagian tiga pusat kuasa (*Suruaso–Pagaruyung–Sungai Tarap*) jauh sebelum deskripsi William Marsden (*History of Sumatra*, 1784).
2. **Jejaring Kekerabatan Lintas Koridor (*Salido ↔ Sungai Pagu*):**
   - `DR1673` (*KORPUS_CETAK*) mencatat *Mamma Siry Narra* di Salido yang secara eksplisit disebut bersepupu (*neef*) dengan *Radja Zongipago*, serta jejaring keluarga besar *Panglima Radja Padang ↔ Radja Parampoan Pauh* (`1710–1726`, `GM VIII hlm. 50`) dan *Sultan Indrapura*.
3. **Saksi Non-VOC sebagai Penyeimbang Bias Kompeni:**
   - Laporan EIC (*Sumatra Factory Records*, BL `IOR G/35`), catatan saksi mata (*Vogel/Hesse 1704*), surat-surat dan cap Melayu (*Annabel Teh Gallop*, *Jane Drakard 1999*), serta *Tambo Inderapura* memperlihatkan entitas dan legitimasi yang sengaja disederhanakan atau tidak dipahami juru tulis Benteng Padang.

### Pilar IV — *Archival Silences as Evidence* (Keheningan Arsip sebagai Bukti Struktural)
- **Tesis Utama:** Ketiadaan nama suatu negeri atau kerajaan pedalaman dalam arsip VOC Padang **bukan bukti ketiadaan historis**, melainkan jejak matematis dari **Optik Ekstraksi Pesisir (*Coastal-Extraction Optics*)** dan **Asimetri Hidrologi Bukit Barisan**.
- VOC Padang hanya merekam entitas pedalaman yang melintasi celah barat menuju simpul emas, lada, dan garam Pesisir Barat (*Suruaso, Sungai Tarap, Padang Ganting, Batipuah, Limo Kaum, Sungai Pagu, Agam, XIII Koto*).
- Negeri-negeri *darek* timur dan hulu sungai besar pantai timur — khususnya **Jambu Lipo (Lubuk Tarok, Sijunjung)**, **Koto VII**, **Sumpur Kudus**, **Buo**, **Pulau Punjung / Dharmasraya**, **Makhudum di Sumanik**, dan sebagian besar **Lima Puluh Kota** — berorientasi ke jaringan sungai **Batang Kuantan–Indragiri**, **Batang Hari–Jambi**, dan **Kampar–Siak**. Akibatnya, mereka nyaris sunyi di bundel Padang, dan hanya dapat dideteksi lewat **bundel OBP Pantai Timur (Jambi, Palembang, Malaka–Siak)** dan **naskah/tambo lokal**.

---

## 2. Hasil Sapuan Awal: Peta Keheningan Arsip (*Jambu Lipo* dkk.)

Sapuan empiris tahap awal telah dilakukan terhadap seluruh korpus cetak VOC lokal (`DR`, `GM`, `CD`), *Westenenk*, *Tambo Inderapura*, *Undang-Undang Adat Minangkabau*, serta **398 bundel ZIP HTR Zenodo `11209325`** (sampel awal seri `76xx, 80xx, 84xx, 85xx` dari total **`2.012` berkas ZIP** yang tersedia lokal di `docs/HTR results VOC TXT/`).

| Entitas / Wilayah Target | Korpus Cetak VOC (`DR/GM/CD`) | Sampel Awal `398` ZIP HTR (`76xx/80xx/84xx/85xx`) | Korpus Lokal / Pembanding (`Tambo`, `Westenenk`, OBP Timur) | Interpretasi Awal |
| :--- | :---: | :---: | :---: | :--- |
| **Jambu Lipo / Lubuk Tarok / Bagindo Tan Ameh / Kalambu Suto** | `0` hit terverifikasi | `0` hit terverifikasi | Literatur & tradisi adat (*sapiah balahan* Pagaruyung; struktur cermin *Rajo Tigo Selo* + *Ampang Limo Rajo*; etimologi *"jan bu lupo"*) | **Keheningan struktural di OBP Padang**; wajib dilacak di `1.614` ZIP sisa (terutama bundel **Jambi, Indragiri, Malaka–Siak**) + katalog manuskrip Melayu/EAP. |
| **Sijunjung / Koto VII / Padang Sibusuk** | `0` hit terverifikasi | `0` hit terverifikasi *(false positive: nama Tionghoa `Sitiong`)* | `docs/westenenk_nagari.md` (`6` hit: *Koto VII / Tanah Datar di baroeah*) & `TAMBO INDERAPURA_2023.md` | Orientasi DAS Kuantan–Batang Hari; nyaris tak melewati pelabuhan VOC Padang abad ke-17–18. |
| **Pulau Punjung / Siguntur (Dharmasraya) / Koto Besar / Tiumang** | `0` hit terverifikasi | `0` hit terverifikasi | `TAMBO INDERAPURA_2023.md` (`6` hit: *Sultan Sri Alam Berjanggut Putih di Pulau Punjung*) | Terhubung ke poros **Batang Hari–Jambi** dan memori kerajaan selatan; target utama sapuan OBP Jambi. |
| **Sumpur Kudus / Buo / Makhudum Sumanik** | `0` hit terverifikasi *(selain catatan *Buo* sebagai *false positive* OCR Dutch `boea/buo`)* | `0` hit terverifikasi | Tradisi *Rajo Ibadat* (Sumpur Kudus) & *Rajo Adat* (Buo) dalam *Rajo Tigo Selo* | Kontras tajam: VOC merekam *Suruaso* & *Sungai Tarap* (*Rajo Alam / Indomo / Bandaharo*), tetapi nyaris sunyi soal *Sumpur Kudus* & *Buo* — bukti kuat *Coastal-Extraction Optics*! |
| **Batang Hari (Hulu Jambi: Tambesi, Muara Som, Kerinci)** | **Ada** (`DR1679`, `GM II/IV/V/VI/VII`, `CD6`) | **Ada** (OBP Jambi: `inv. 8444_0361`, `inv. 8455_0231`) | Mengonfirmasi keberadaan jalur sungai pedalaman timur yang melampaui cakupan Benteng Padang | **Bukti jembatan (*control positive*):** menunjukkan bahwa bundel OBP Jambi & Palembang memang merekam hulu Sumatra Tengah yang absen di bundel Padang. |
| **Rao / Lubuk Sikaping / Pasaman Pedalaman** | Sangat jarang | Perlu sapuan penuh seri `75xx–95xx` (koridor Barus–Tiku–Rokan) | Rantau utara penghubung Agam–Mandailing–Rokan | Target paralel Gelombang 1 bersama poros Kampar–Siak–Indragiri. |

> **Temuan Kunci untuk Naskah Jurnal:**
> Perbandingan antara **kehadiran tinggi *Suruaso–Sungai Tarap–Pagaruyung*** di OBP Padang dengan **keheningan total `0` hit *Jambu Lipo–Sumpur Kudus–Buo–Sijunjung–Pulau Punjung*** (sekaligus keberadaan *Batang Hari* di OBP Jambi `inv. 8444/8455`) menjadi bukti empiris langsung bahwa **peta kekuasaan Minangkabau yang dibangun semata dari arsip Padang terdistorsi oleh geometri fiskal VOC**.

---

## 3. Kamus Varian Ejaan Komputasional (Target Sapuan Penuh `2.012` ZIP + GLOBALISE)

Karena juru tulis VOC abad ke-17–18 menulis toponim dan gelar Melayu secara fonetis Belanda (*oe/ou = u, dj/j/y = j, tj/ch/c = c, sj/sch = sy, gh/k = k/g*) dan mesin HTR kerap menghasilkan galat karakter (*a/o, u/n, b/h, l/t, r/c*), sapuan otomatis **tidak boleh** hanya memakai pencocokan persis (*exact string*). Gunakan kamus berlapis berikut (regex toleran + *Levenshtein/phonetic fuzzy matching*):

### A. Klaster Jambu Lipo, Sijunjung, & Hulu Kuantan–Batang Hari
| Entitas Kanonis | Varian Ejaan VOC / Melayu / Belanda Klasik | Pola Toleran HTR (*OCR-Noise*) |
| :--- | :--- | :--- |
| **Jambu Lipo** | `Jambu Lipo`, `Djamboe Lipo`, `Jamboe Lipo`, `Jamboe Lippo`, `Djamboolipo`, `Jamboelipa`, `Janboelipo`, `Jan Boe Loepo` | `\b[dj]amb[ou]e?[\s\-]*l[ie]p[poa]{1,2}\b`, `iambo.*lipo` |
| **Lubuk Tarok** | `Lubuk Tarok`, `Loebook Tarok`, `Loebock Tarok`, `Loebou Tarok`, `Lubok Tarok`, `Loebok Taro` | `\blo?e?b[ou]{1,2}[ckg]?[\s\-]*tar[oa][ckh]?\b` |
| **Bagindo Tan Ameh / Istano Kalambu Suto** | `Bagindo Tan Ameh`, `Baginda Tan Amas`, `Tan Amas`, `Tan Ameh`, `Kalambu Suto`, `Kelamboe Soeto`, `Calombo Soeto` | `\bbagind[ao]\s+tan\s+am[ae][sh]\b`, `\b[ck]al[ao]mbo[e]?\s+s[ou]e?t[oa]\b` |
| **Sijunjung & Koto VII** | `Sijunjung`, `Sidjoendjoeng`, `Sidjondjong`, `Sidjoendjong`, `Koto VII`, `Kotta VII`, `Toedjoe Kotta`, `Toedjoeh Cotta`, `Padang Sibusuk`, `Padang Siboessoe`, `Silokek`, `Muaro Sijunjung` | `\bsid?j[ou]e?nd?j[ou]e?ng\b`, `\btoed?joe[h]?\s+[ck]ott?a`, `padang\s+sib[ou]e?s` |
| **Sumpur Kudus & Buo** | `Sumpur Kudus`, `Soempoer Koedoes`, `Sompoer Coedoes`, `Boewa`, `Boeo`, `Boewah`, `Buo`, `Kumanis`, `Tantang`, `Lintau` | `\bs[ou]e?mp[ou]e?r\s+[ck]o?e?d[ou]e?s\b`, `\blintau\b`, `\bkoemanis\b` *(Catatan: `Buo` wajib difilter dengan jendela konteks Sumatra Tengah agar tidak menangkap *false positive* `boea/buo`)* |
| **Pulau Punjung, Dharmasraya, & Batang Hari** | `Pulau Punjung`, `Poelau Pondjong`, `Poelo Pondjong`, `Siguntur`, `Sigoentoer`, `Sitiung`, `Sitioeng`, `Koto Besar`, `Tiumang`, `Tioemang`, `Sungai Dareh`, `Batang Hari`, `Batangharie`, `Tambesi`, `Tambessi`, `Muara Som`, `Moewara Som` | `\bp[ou]e?l[ao]u?[\s\-]+p[ou]nd?j[ou]ng\b`, `\bsig[ou]e?nt[ou]e?r\b`, `\bbatang\s*har[iy]e?\b`, `\btambess?[iy]\b` |
| **Kuantan & Indragiri** | `Kuantan`, `Quantan`, `Quantam`, `Kwantan`, `Indragiri`, `Andragiry`, `Andragiri`, `Indragiry`, `Rengat`, `Taluk Kuantan` | `\b[qk]o?u?ant[ae][nm]\b`, `\b[ai]ndrag[iy]r[iy]\b` |

### B. Klaster Rantau Utara–Timur & Penyangga Darek
| Entitas Kanonis | Varian Ejaan VOC / Melayu / Belanda Klasik |
| :--- | :--- |
| **Lima Puluh Kota & Koridor Kampar–Siak** | `Lima Puluh`, `Limo Poeloeh`, `Vijftig Kotta`, `Payakumbuh`, `Patapahan`, `Pattapahan`, `Kampar`, `Campar`, `Kuntu`, `Koentoe`, `Tapung`, `Tappong`, `Siak`, `Siack`, `Rokan`, `Roccan`, `Andiko 44` |
| **Rao, Lubuk Sikaping, & Pasaman** | `Rao`, `Rawa`, `Rhauwe`, `Lubuk Sikaping`, `Loebok Sikaping`, `Pasaman`, `Passaman`, `Talu`, `Taloe`, `Air Bangis`, `Ayer Bangis` |
| **Rantau Selatan–Tenggara** | `Sungai Pagu`, `Songy Pago`, `Zongipago`, `Sangir`, `XII Koto`, `Kerinci`, `Corincien`, `Korintji`, `Muko-Muko`, `Moco-Moco`, `Manjuto`, `Majutte` |

### C. Klaster Kelembagaan Adat & Doktrin Genealogis
- **Rajo Tigo Selo:** `Rajo Alam` / `Radja Alam`, `Rajo Adat` / `Radja Adat`, `Rajo Ibadat` / `Radja Ibadat` / `Radja Ebadat`
- **Basa Ampek Balai:** `Bandaharo` (`Bandhara` / `Bandara`) Sungai Tarap, `Indomo` (`Indoma` / `Endomo`) Suruaso, `Makhudum` (`Machedoem` / `Machdoem` / `Magdoem`) Sumanik, `Tuan Kadi` (`Toean Cadi` / `Cady`) Padang Ganting, plus `Tuan Gadang` (`Toean Gedang` / `Gadang`) Batipuah
- **Perangkat Jambu Lipo & Pemekaran:** `Ampang Limo`, `Sapiah Balahan`, `Kuduang Karatan`, `Kapak Radai`, `Timbang Pacahan`, `Raja Alam` / `Yang Dipertuan` / `Keizer` / `Sultan`

---

## 4. Rencana Kerja Eksekusi Bertahap (Gelombang 1–4)

### Gelombang 1 — Sapuan Penuh `2.012` Bundel ZIP Zenodo Lokal (Biaya API `0`, Prioritas Tinggi)
1. **Bangun skrip pemindai korpus terindeks (`tools/research/scan_htr_eastern_darek.py`):**
   - Pindai **seluruh `2.012` berkas ZIP** di `docs/HTR results VOC TXT/` (menutup `1.614` bundel yang belum tersapu, khususnya seri **Jambi, Palembang, Malaka, Siak, dan Indragiri** pada rentang `inv. 7527–9540`).
   - Terapkan dua tahap pencocokan: (a) regex fonetik ketat dari Bagian 3, dan (b) *fuzzy n-gram* berbasis `rapidfuzz` pada jendela ±250 karakter untuk menangkap OCR rusak (`djamboe -> diamboe`, `sigoentoer -> sigoenter`), lengkap dengan filter *negative list* (mis. menolak `Sitiong` Tionghoa dan `boea` non-Sumatra).
   - Keluarkan keluaran terstruktur: `data/research/eastern_darek_scan_report.json` + ringkasan tabel per bundel (`inv_no`, `region_series`, `hit_count`, `context_snippet`, `false_positive_risk`).
2. **Uji Hipotesis Keheningan Arsip secara Kuantitatif:**
   - Hitung matriks *Polity × VOC Residency Series* (`Padang OBP` vs `Jambi OBP` vs `Palembang OBP` vs `Malaka–Siak OBP`) untuk mengukur **Indeks Asimetri Optik Arsip (*Archival Optics Asymmetry Index*)** — figur kunci untuk Pilar IV artikel jurnal.

### Gelombang 2 — Menutup Celah Eksternal (`GLOBALISE / DataverseNL`, EIC, & Katalog Naskah Melayu)
1. **Celah Kronologis VOC di Luar Zenodo `11209325`:**
   - **Pra-1681 (`inv. < 7527`):** `KA 1149`, `KA 1158`, `KA 1184` (era awal kontrak Painan, migrasi/pembentukan jabatan Panglima→Regen, serta relasi awal Indragiri–Jambi–Minangkabau).
   - **Pasca-1780 (`inv. > 9540`):** korespondensi era *Sultan Arifin Muningsyah*, memori serah terima akhir abad ke-18 (`inv. 11256` Van Mechelen, `inv. 11257` Binnewijzend).
2. **Saksi Paralel Non-VOC untuk Jambu Lipo & Pedalaman Timur:**
   - Katalog cap & surat raja Melayu (*Annabel Teh Gallop*, *British Library EAP* — naskah *Tambo Jambu Lipo* / *Lubuk Tarok* / *Sijunjung*).
   - Laporan *Memorie van Overgave* & survei kolonial abad ke-19 (*Westenenk*, *Netscher*, *Verkerk Pistorius*, *Kielstra*) sebagai lapisan *retrospective colonial witness* (dipisahkan tegas dari abad ke-17–18).
   - EIC *Sumatra Factory Records* (`BL IOR G/35`) untuk triangulasi pesisir selatan & jejaring lada/emas.

### Gelombang 3 — Verifikasi Paleografi Citra Nationaal Archief (Promosi `HTR_UNCHECKED`)
1. Prioritaskan **10–15 folio kunci** Pagaruyung & Sumatra Tengah `1683–1754` untuk dicek langsung ke citra pindai Nationaal Archief:
   - **`NA 8555_0141` (1752):** *"ouden zulthan Maharadja Alpha"* & *"3 thans bysondere Rijken van Sourouassa, Paggerroeijong en Songitrap"* (temuan unggulan artikel!).
   - **`NA 8504_0281` & `8504_0349` (1715–1716):** dinamika surat-surat Pagaruyung–Suruaso–Sungai Tarap.
   - **`NA 8511_0302`, `8540_0037`, `8555_0134`, `8556_0243`, `8587_0384`, `8589_0139`, `8497_0215`:** yang baru diekstrak ke `data/research/htr_extracts/` pada komit `3660be8`.
   - **`NA 8444_0361` & `8455_0231`:** koridor Batang Hari–Jambi sebagai kontrol positif pantai timur.
2. Setelah citra dibaca langsung oleh peneliti, tingkatkan status epistemiknya dari `HTR_UNCHECKED` → `HTR_DIVERIFIKASI_PENELITI` lengkap dengan catatan variasi bacaan paleografis.

### Gelombang 4 — Paket Reproduksibilitas Jurnal & Publikasi Portal
1. **Paket Figur & Tabel Siap-Terbit:**
   - Tabel 1: Taksonomi 4-Lapisan Epistemik & Distribusi Bukti (`550` entri, `77` kekerabatan verbatim, `9` wilayah).
   - Tabel 2: Tolok Ukur Pembersihan Kategori & Deduplikasi *Fellegi–Sunter* (`107` *Cannot-Link*, `0` pelanggaran, `22` pemangkasan homonim/spasio-temporal).
   - Figur 1: Peta 3D Sumatra + Asimetri Optik Arsip (*Padang OBP* vs *Jambi/Malaka OBP* vs *Tambo/Adat*).
   - Figur 2: Pohon Ranji 4-Lapisan (*Acyclic Sugiyama*) untuk studi kasus *Darek Inti (Pagaruyung–Suruaso–Sungai Tarap)* dan *Salido–Sungai Pagu*.
   - Figur 3: Garis Masa *Poisson Bursts* & *Correspondence Analysis* ($V = 0{,}4713$) pergeseran Panglima → Regen vs Penghulu.
2. **Arsip Kode & Data (Zenodo DOI):**
   - Bekukan rilis kode + `adat_tree_seed.json` + `math_pack.json` + `dedup_audit_report.json` + tes deterministik (`73/73 OK`) untuk lampiran reproduksibilitas jurnal.
3. **Audit Keamanan & Sinkronisasi Portal:**
   - Jalankan audit keamanan penuh dan deploy Ranji 3D v1.1.1 ke `silida.org/atlas/riset/ranji-3d/` setelah persetujuan akhir pengguna.

---

## 5. Jejak Komit Dasar (Reproducibility Anchor)

| Urutan | Hash | Ringkasan Komit |
| :---: | :--- | :--- |
| 1 | `3660be8` | `data(adat-tree): add 1683-1799 sync, Radja Parampoan 1726, Sri Nara-Sungai Pagu, and Pagaruyung Paket A+B enrichment` |
| 2 | `ff4f9ad` | `feat(ranji-3d): add Bayesian category cleaner, entropy-filtered Fellegi-Sunter dedup, 4-layer Sugiyama engine, and Tambo/Adat layer` |
| 3 | `1ba92d2` | `data(ranji-3d): rebuild deterministic viz_data, math_pack (9 clean regions, 4-layer trees), and audit artifacts` |
| 4 | `4874523` | `feat(ranji-3d): launch 3D MapLibre Sumatra map, full-screen 4-layer Geni popover, and strict epistemic badges` |
| 5 | *(komit ini)* | `docs(research): add computational evidence journal roadmap and Jambu Lipo archival-silence plan` |
