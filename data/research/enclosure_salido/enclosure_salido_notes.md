# Catatan Metodologis: Uji Silang Enclosure Enclave Salido (Track 1)

Dokumen ini mendampingi [salido_slave_circuits_corpus.csv](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/data/research/enclosure_salido/salido_slave_circuits_corpus.csv) dan [hagerdal_claims_cross_test.csv](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/data/research/enclosure_salido/hagerdal_claims_cross_test.csv).

## 1. Pemisahan Lapisan Bukti
1. `CD_CETAK` (`Corpus Diplomaticum` II–VI): norma hukum/kontrak bilateral (`KORPUS_CETAK`).
2. `DR_CETAK` (`Dagh-Register` Batavia 1666–1681): catatan harian logistik, pelayaran, evaluasi pekerja tambang, dan kematian (`KORPUS_CETAK`).
3. `GM_CETAK` (`Generale Missiven` III–VII, 1671–1719): laporan ikhtisar Batavia ke Heren XVII yang menampung kelanjutan sirkuit Nias–Madagaskar sesudah 1681 (`KORPUS_CETAK`).
4. `PB_CETAK` (`Nederlandsch-Indisch Plakaatboek` II–IV, 1661–1733): plakat/regulasi kelembagaan (*de bayert*, *Berg-raad*, *hoofd tambang Salido*, larangan *negotie in menschenvleys*) (`KORPUS_CETAK`).
5. `VOC_7964_DOCX` (`docs/enclave/salido_hdt_model_v0_4_1/`): transkripsi/model mikro-arsip tambang Januari–Februari 1682 (`DOCX_TIDAK_DIPERIKSA`).
6. `HTR_UNCHECKED` (`data/research/enclosure_salido/htr_extracts/`): lapisan pembanding teks mesin HTR arsip Nationaal Archief 1.04.02 (`8488`, `8490`, `8494`, `8520`, `8535`) yang **belum diperiksa terhadap citra scan** (`HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI`).

## 2. Aturan Anti-Hitung-Ganda & Penanda OCR
* Angka **214 budak + 96 pegawai Belanda** (`DR1681` laporan Jan/Feb 1681), **244 jiwa dasar Jan 1682 + 64 penyintas Madagaskar Feb 1682** (`VOC 7964`), dan **510 budak pekerja + 90 impoten + 70 anak** (`GM5` Des 1687) merupakan **potret waktu terpisah** dan tidak pernah dijumlahkan menjadi satu agregat.
* Ejaan mesin dalam korpus cetak tetap dipertahankan apa adanya dalam kolom `verbatim_quote` (contoh: `Mallahaarse` pada `DR1681.md` L3715 untuk *Malabaarse*; `1073` pada kepala tajuk `GeneraleMissiven_3.md` L38640 untuk `1673`), dengan penjelasan pada kolom `analytical_summary`.
* Pada ekstrak HTR `NL-HaNA_1.04.02_8490_0270.txt`, kata `el master` / `massrs` yang dipertentangkan dengan `Madagascaaren` dan disertai catatan kekurangan `niassers` dibiarkan berstatus `PERLU_KEPUTUSAN_PENELITI` (`HC-10`) hingga citra scan asli diperiksa.
