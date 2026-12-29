# Laporan Gelombang 4 — Saksi Paralel Ke-4 (Surat & Cap Melayu · Gallop 2015) & Katalog Incaran Arsip Luar Jendela Zenodo (`1660–1680` & `1781–1798`)

> **Tanggal:** 2026-12-30  
> **Data Mesin & Rujukan Primer:** `data/research/journal_computational_evidence_pack.json` (Model 2 v4-aliran), `tools/surat_swk/out/surat_data.json` (`198` surat diplomasi), `docs/2015-IMW-Minangkabau seals.md` (Annabel Teh Gallop 2015, *Indonesia and the Malay World* 43:126, hlm. 270–297), `data/research/na_wave4_out_of_window_targets.csv` (`10` target arsip).

## 1. Integrasi Aliran Saksi Ke-4: Surat & Cap Diplomasi Melayu (`n4 = 12/14`)

Model 2 (*Capture–Recapture*) pada `tools/research/computational_evidence_models.py` telah diperluas dari 3 aliran menjadi **4 aliran saksi independen**:
1. **Aliran 1 — VOC Cetak (`DR`, `GM`, `CD`, `Plakaatboek`):** $n_1 = 11$ polity.
2. **Aliran 2 — VOC OBP HTR (`2.012` ZIP, `1.055.539` hlm):** $n_2 = 14$ polity.
3. **Aliran 3 — Saksi Paralel EIC (`Marsden`, `BL IOR`, `Fort Marlborough`):** $n_3 = 9$ polity.
4. **Aliran 4 — Surat & Cap Diplomasi Melayu (`198` surat di `surat_data.json` + surat cap bersama `NA 8450_0087` + katalog cap kerajaan Minangkabau Annabel Teh Gallop 2015):** $n_4 = 12$ polity (termasuk dua matriks cap patronase Pagaruyung–Jambi yang tersimpan pada ahli waris **Raja Adat Buo**, cap **Datuk Bendahara Putih Sungai Tarap** 1799 `SOAS MS 40320/11 f.122`, cap **Kerinci** `#1409`, cap **Sultan Mahmud Syah Siak** `#659`, dan cap **Raja Ali Rembau** `#266`).

### Dampak Kuantitatif 4-Aliran
- **Konvergensi Chapman & Chao1:** Penambahan Aliran ke-4 menurunkan polity aliran-tunggal ($f_1$) dari `3` → **`1`** (hanya *Muara Jujuhan & Tabir*), sehingga **batas bawah Chao1 menyusut dari `15,0` → `14,0` (`estimated_unobserved_min = 0,0`)**, menyatu sempurna dengan estimasi Chapman–Lincoln–Petersen ($\hat{N} = 14,0$).
- **Distribusi deteksi:** $f_4 = 9$ polity muncul di seluruh 4 aliran; $f_3 = 1$ (*Siguntur Dharmasraya & Sitiung*); $f_2 = 3$ (*Sumpur Kudus & Buo*, *Padang Sibusuk & Sumanik*, *Lima Puluh Kota*); $f_1 = 1$ (*Muara Jujuhan & Tabir*).
- **Penguatan Kebisuan Terbatas (*Jambu Lipo* & *Pulau Punjung*):** Keduanya tetap **`0/4` aliran** (`VOC Cetak = 0`, `VOC HTR = 0`, `EIC = 0`, `Surat & Cap Melayu / Gallop 2015 = 0`).

## 2. Empat Temuan Kritis dari Triangulasi Gallop (2015) × VOC OBP Jambi/Padang

1. **Keselarasan Kata-demi-Kata Rumus Wilayah Cap Patronase Pagaruyung–Jambi (`Gallop 2015, hlm. 283–284, Fig. 4–5` ↔ `NA 8450_0087`, 23 Mar 1723):**
   - Cap patronase *Sultan Abdul Jalil* (Minangkabau) untuk *Sultan Abdul Muhyiuddin* (Jambi) dalam Gallop (hlm. 284) berbunyi: **`menyerahkan rakyat hingga kaki Gunung Berapi hilir hingga kuala Jambi mudik`**.
   - Terjemahan Belanda surat cap bersama *Baginda Ratoe* (Siguntur Dharmasraya) & *Toean Moehamet Gagah* kepada *Pangerang Nattaningrat* Jambi (`NA 8450_0087` fol. 75, telah diverifikasi scan IIIF NA) memuat terjemahan persis rumus sigilografi tersebut: **`van de voeten der brandende bergen tot aen salagoende neder en opwaerts, ende dat het gebied en heerschappije van tandjong tot op Jambij toe neder en opwaerts`**.
2. **Menjawab Keraguan Historiografis *Rajo Tigo Selo* Pra-Abad ke-19 (`Gallop 2015, hlm. 277` ↔ `NA 8466_0177`, 2 Feb 1740):**
   - Gallop (hlm. 277, mengutip Drakard 1999: 99) menekankan bahwa teks *Kaba Cindo Mata* tentang *Raja Adat–Raja Ibadat–Raja Alam* mungkin baru berasal dari abad ke-19 dan *"by no means certain that this structure can be assumed to hold for an earlier period"*.
   - Kesaksian kontemporer *Dato Melokang* di Loji VOC Jambi pada **2 Februari 1740** (`NA 8466_0177` fol. 152, scan IIIF NA: `3. vorstendommen ... paggerCoejong, sompoe, en boeo`) beserta dua matriks cap *Raja Adat Buo* dalam Gallop (hlm. 283) membuktikan bahwa konfigurasi tripartit *Pagaruyung–Sumpur Kudus–Buo* sudah eksis secara empiris di poros timur jauh sebelum abad ke-19 — sementara Padang (`NA 8555_0141`, 10 Des 1752) merekam triad istana barat (*Suruaso–Pagaruyung–Sungai Tarap*).
3. **Landasan Sigilografi bagi Disiplin Non-Identitas `Ranji 3D` (`UNRESOLVED` & `0` `"CONFIRMED"`):**
   - Gallop (hlm. 270–271, 277–278) membuktikan bahwa dari ~1.900 cap Melayu Nusantara, hanya cap kerajaan Minangkabau yang bersifat **institusional non-referensial (*seals of office*)**—tidak menamai individu raja tertentu melainkan gelar generik (*Sultan Maharaja Diraja* / patron *Sultan Abdul Jalil*). Fenomena sigilografi ini memvalidasi keputusan metodologis `Ranji 3D` untuk tidak pernah menggabungkan pemegang gelar lintas dekade secara otomatis.
4. **Sirkulasi *Rantau* dari Jambi ke Buo, Sungai Tarap, Siak, hingga Rembau (1688–1833):**
   - Fakta bahwa empat matriks cap patronase Jambi justru ditemukan dipakai di *Sungai Tarap* (1799), *Raja Adat Buo*, dan *Rembau* (1811–1819) memperlihatkan mobilitas simbolik dokumen legitimasi Minangkabau melintasi DAS timur hingga Semenanjung Melayu — sejajar dengan jejak *Radja Ketjil* Siak (`GM VII`) dan *Sulthan Achmat* Rembau (`CD6`).

## 3. Katalog Incaran Arsip Luar Jendela Zenodo (`1660–1680` & `1781–1798`)

Daftar terstruktur tersedia di `data/research/na_wave4_out_of_window_targets.csv` (`10` target):
- **Pra-1681 (`1640–1680`):** 3 seri EAD NA `1.04.02` (*OBP Westkust*, *OBP Jambi–Indragiri*, *OBP Malaka–Siak*).
- **Pasca-1780 (`1779–1798`):** `NA 1.04.02 inv. 8303` (*Pulau Chinco 2 Jan–14 Apr 1781*, terverifikasi `0 scans` online), `IOR/H/160` (`pp. 19–253`), `IOR/G/35/23` (`14 Apr 1781–8 Sep 1798`), `IOR/G/35/20` (`4 Jun 1779–7 Oct 1781`), dan `AJCP M829` (*Henry Botham* 12 Okt 1781).
