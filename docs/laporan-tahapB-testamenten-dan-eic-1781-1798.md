# Laporan Tahap B (Jalur 2) — Prosopografi 51 ZIP *Oost-Indische Testamenten* (`53.370` Hlm) & Korpus EIC/Netscher Pasca-1780 (`1781–1799`)

> **Tanggal:** 2026-12-30  
> **Skrip & Data Mesin:**  
> - `tools/research/extract_testamenten_prosopography.py` → `data/research/testamenten_sumatra_prosopography.json`, `data/research/testamenten_sumatra_records.csv`  
> - `tools/research/scan_eic_post1780_corpus.py` → `data/research/eic_post1780_index.json`

## 1. Prosopografi Sosial-Hukum *Oost-Indische Testamenten* (`51` ZIP · `53.370` Halaman)

Pemindaian seluruh `51` berkas ZIP wasiat VOC (`NL-HaNA 1.04.02 inv. 6847–6897`) mengekstrak **`576` halaman terhubung ke Sumatra** (dekade `1680s–1790s`, puncak pada `1740s–1770s`) dengan **`0` kemunculan Jambu Lipo**.

### Distribusi Wilayah, Peran Sosial, & Penanda Aset
- **Wilayah Sumatra:** `Padang` (`406`), `Palembang` (`97`), `Jambi` (`48`), `Barus` (`46`), `Pariaman` (`3`), `Painan` (`3`), `Siak` (`2`), `Minangkabau` (`1`), `Salido` (`1`).
- **Struktur Peran:** Pejabat dagang/administrasi `KOOPMAN_ADMIN` (`287`), jaringan keluarga/perempuan `FAMILY_WOMEN` (`160`), perbudakan & pemerdekaan `ENSLAVED_EMANCIPATION` (`85`), `COMMANDEUR_OPPERHOOFD` (`69`), militer `MILITARY` (`59`), pelaut `MARITIME` (`44`), medis/rohaniwan `MEDICAL_CLERGY` (`21`), perantara lokal `INDIGENOUS_INTERMEDIARY` (`21`), pekerja tambang/pengrajin `MINING_ARTISAN` (`5`).
- **Penanda Harta & Hukum:** Utang/kas `CASH_DEBT` (`216`), emas/perhiasan `GOLD_JEWELRY` (`63`), **klausul pemerdekaan budak (`MANUMISSION`: `31` halaman)**, rumah/tanah `PROPERTY_LAND` (`9`).

### Temuan Prosopografis Kunci (Terpisah dari Korpus Diplomatik)
1. **Tautan Kandidat Pejabat VOC (`36` kecocokan, seluruhnya berstatus `CANDIDATE_PROSOPOGRAPHIC_MATCH`, bukan `"CONFIRMED"`):**
   - `inv. 6856_0181` (`1750`, Padang & Salido): menyebut **`Commandeur Meijert Johan van Idzinga`** (HTR: `Tosinga`) bersama Dewan Padang — tokoh VOC yang sama dengan penerima surat kerajaan Pagaruyung–Suruaso `1752` (`NA 8555_0141`).
   - `inv. 6882`: kemunculan kandidat **`Abraham Patras`** (mantan Residen VOC Jambi penerima surat *Radja Jbrahim* `14 Jul 1711`, kemudian Raad van Indië / Gubernur Jenderal).
   - `inv. 6885–6891` (`1734`): **`Secretaris Haavelaar`** di *hoofd Comptoire Padang* yang melegalisasi akta-akta wasiat lokal di Pantai Barat Sumatra.
2. **Pemulihan Sejarah Sosial *Subaltern* — `42` Individu Bernama Asal Sumatra dalam Wasiat VOC:**
   - Memulihkan nama-nama budak, perempuan merdeka (*vrije vrouw*), dan keluarga lintas-etnis asal Sumatra yang nyaris tidak pernah muncul dalam kontrak resmi VOC: **`Dina van Padang`** (`6854_0765`, 1774, dimerdekakan), **`Patra van Padang`** (`6856_0411` & `6894_0507`, 1775–1783, bersama *Dorinda van Calcatta*), **`Diana van Padang`** beserta 3 anaknya (`6874_0871`, 1768), **`Sitie van Padang`** (`6897_0439`, 1799), **`Iunij van Pariaman`** bersama istrinya *Zarippa van Maccasser* (`6850_0428`), **`Cassan(dt) van Priamang`** usia ~30 tahun (`6856_0208` & `6877_1104`), **`Candasa [van] Manicabo`** dan istrinya *Clarinda van Bengale* (`6847_0284`), **`Vrije Vrouw Anna Sophia Dints van Padang`** (pewaris `200 Rd` beserta instrumen astronomi & matematika, `6867_0622–0624`), serta **`Vrije Vrouw Marsadie van Jambij`** (`6857_0523`, 1762) dan **`Annatje van Palembang`** (`6857_0518`).

## 2. Penutupan Celah Pasca-1780: Korpus EIC Fort Marlborough & Netscher (`1781–1799`)

Pemindaian **`9` sumber lokal pasca-1780 (`57.593` baris)**—mencakup surat-surat *Fort Marlborough* (`docs/30.txt`, `docs/36.txt`, `IOR/G/35/23`, *Henry Botham* 1781, *Van Kempen* 1781), *British West Sumatra*, dan E. Netscher (*Padang in het laatst der XVIIIe eeuw*)—menghasilkan **cakupan kronologis berkesinambungan untuk setiap tahun `1780–1799`** (puncak `1781`: `100` sebutan, `1782`: `56`, `1785`: `36`, `1795`: `27`) dan **`0` kemunculan Jambu Lipo**.

### Temuan Utama Pasca-1780
- **Penyerahan Pulau Cingkuk (`16 Agt 1781`) & Padang (`17 Agt 1781`):** Surat *L. Harries* dari *Poolo Cinquo* (`21 Agt 1781`, `docs/36.txt`, `IOR/G/35/23` no. 36) melaporkan penyerahan garnisun VOC (`14–15` tawanan Eropa), penunjukan **`Raddeen Tamonggong` beserta kedua putranya** menjaga Pulau Cingkuk bersama serdadu Inggris, penerimaan pesan persahabatan dari para kepala lokal (*chiefs*), serta kabar surat *Henry Botham* (`18 Agt 1781`) bahwa Padang telah menyerah pada `17 Agt 1781`.
- **Korespondensi Rahasia Fort Marlborough (`11 Okt 1781`):** Surat Dewan *Fort Marlborough* (*Hew Stewart, Edward Coles, John Crisp, Robert Braham, Henry Botham*, `docs/30.txt` no. 30) kepada Kapten *John Clements* (kapal *Glatton*) mengirim paket laporan ekspedisi Padang ke *Court of Directors* London dengan instruksi menenggelamkan paket bila dicegat musuh (`IOR/H/160`).
- **Dinamika Elit Lokal & Keruntuhan VOC (`1782–1799`):** Terpetakan `466` baris isu perdagangan/penyelundupan/emas/lada, `54` baris elit lokal (*Panglima Radja Djalil/Jelel* digulingkan Pauh & Koto Tangah 1782, *Tengku/Dato Bendahara*, *Raddeen Tamonggong*), serangan korsair Prancis *François Le Même* (`1793`, `68` baris), hingga penyerahan Padang era *Chassé* (`1795–1799`, `70` baris) — mengonfirmasi keberlanjutan ketegangan patron-klien kolonial hingga pembubaran VOC `1799`.
