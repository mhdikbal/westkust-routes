# Dari Pencatatan Kolonial ke Bukti Komputasional: Provenans, Saksi Paralel, dan Kesenyapan Arsip dalam Rekaman VOC Sumatra Barat

> **Status Naskah:** Draf Akademik Terstruktur Bahasa Indonesia (Format IMRaD & Sitasi APA Edisi ke-7 · Edisi Selaras `Graf v2.1.1` & `Model 8 Opsi B`)  
> **Jangkar Reproduksibilitas:** Dibangun langsung dari dataset lokal terverifikasi (`data/research/journal_computational_evidence_pack.json`, `data/research/canonical_entity_crosswalk.json`, `data/research/pagaruyung_dyadic_matrix.csv`, `data/research/pagaruyung_causality_tests.json`, `docs/journal_tables/tables_computational_evidence.md`), 5 figur publikasi (`docs/journal_figures/fig1–fig5.{svg,png}`), 7 model interaktif Lab DH (`m1`–`m6`, `m8`), lampiran paleografi 12 folio IIIF Nationaal Archief (`docs/appendix-paleography-12-na-iiif-folios.md`), dan rangkaian **`99/99` tes verifikasi otomatis** (`95` Python + `4` Rust).  
> **Pemberitahuan Epistemik:** Seluruh dua belas folio prioritas HTR dari Nationaal Archief Belanda (`NL-HaNA 1.04.02`) telah melalui pemeriksaan paleografi visual awal terhadap pindaian IIIF resmi (`2200px`, menghasilkan 10 koreksi terdokumentasi atas HTR mentah; tercatat berstatus `SCAN_VERIFIED_PENDING_HUMAN_SIGNOFF` pada `docs/lembar-verifikasi-citra-gelombang3-jurnal.md` menunggu pengesahan akhir paleografer manusia sebelum dipromosikan ke `HTR_DIVERIFIKASI_PENELITI`). Saksi cetak (`GM`, `DR`, `CD`, `Plakaatboek`, `Marsden`) berstatus `KORPUS_CETAK` atau `EIC_PARALLEL_WITNESS`, sedangkan tradisi *tambo* lokal dianalisis secara ketat sebagai **gejala historis (`TAMBO_SEBAGAI_GEJALA`)**, bukan buku kronologi.

---

## Abstrak

Arsip kolonial terdigitalisasi—khususnya korpus *Handwritten Text Recognition* (HTR) berskala besar milik *Vereenigde Oostindische Compagnie* (VOC)—kini memperluas kajian historiografi Asia Tenggara awal-modern. Namun, pencarian kata kunci naif pada transkripsi yang bising berisiko memproyeksikan sudut pandang administratif satu residensi ke atas politi pribumi atau menyalahartikan *noise* transkripsi sebagai ketiadaan historis. Menjembatani historiografi kualitatif Sumatra (Drakard, 1999; Gallop, 2015; Veevers, 2021) dengan studi komputasional mengenai kesenyapan dan bias arsip (Borrini et al., 2026; Kestemont et al., 2022; Luthra et al., 2024; Pepping, 2024; Petram et al., 2024), penelitian ini mengembangkan alur kerja provenans terkalibrasi yang diterapkan pada **1.108.909 halaman manuskrip HTR** (`1.055.539` halaman *Overgekomen Brieven en Papieren* [OBP] VOC lintas `2.012` inventaris, `1681–1780`; serta `53.370` halaman *Oost-Indische Testamenten*) dan **1.724.233 baris teks cetak serta *English East India Company* (EIC)** lintas tujuh korpus (`1602–1811`, dengan catatan harian Sumatra berkelanjutan sejak `1624`), diperluas dengan `1.031.952` baris *GLOBALISE v2* (`1641–1680`, `1779–1792`). Dengan memadukan Indeks Asimetri Optik Arsip $A(e)$ atas subset Padang ($N_P = 61.604$ halaman) dan Pantai Timur ($N_E = 95.545$ halaman) beserta interval kepercayaan *bootstrap* persentil ($B = 2.000$), pemodelan *capture–recapture* empat aliran, kalibrasi *false-negative* pada *ground truth* PAGE-XML ($n = 74$ halaman, $835$ bigram nama diri), analisis jejaring tripartit, pemodelan ketahanan masa jabatan Kaplan–Meier, serta uji kausalitas *dyadic* lima sumbu, studi ini merumuskan tiga temuan utama. Pertama, visibilitas VOC terbelah tajam oleh garis pemisah daerah aliran sungai Bukit Barisan: politi *Darek* Timur dan *Rantau Timur* (*Kampar–Siak*, $A = +0{,}981$; *Batang Hari*, $+0{,}898$; *Lima Puluh Kota–Patapahan*, $+0{,}798$) mendominasi catatan Pantai Timur, sedangkan *Darek* Barat (*Sungai Tarap*, $-0{,}971$; *Pagaruyung*, $-0{,}952$; *Suruaso*, $-0{,}944$) terkonsentrasi di Padang, dengan *Kuantan–Indragiri* ($+0{,}095$) berperan sebagai poros penghubung dua pantai bervolume tinggi. Kedua, triangulasi lintas-residensi dan cetak-ke-HTR merekam *Rajo Tigo Selo* (`paggerCoejong, sompoe, boeo`) di OBP Jambi pada `1740` (44 tahun sebelum Marsden), menguatkan triad Hulu Batang Hari (*Baginda Ratoe* dan *Radja Itam*) melalui saksi independen *Generale Missiven VIII* (`1726`), serta mengidentifikasi *Soutan Abdul Jalil* dalam empat folio Padang (`1716–1717`). Ketiga, kalibrasi empiris HTR ($\hat{p}_{\text{det}} = 0{,}9557$ dengan asumsi independensi bersyarat pada sampel `74` halaman) tidak mendukung anggapan bahwa angka `0` hit *Kerajaan Jambu Lipo* ($P(0 \mid k=3) < 9 \times 10^{-5}$; $P(0 \mid k=5) = 1{,}7 \times 10^{-7}$) semata-mata bersumber dari kegagalan HTR, melainkan menunjuk pada *kesenyapan struktural terbatas* (*bounded structural silence*) yang hipotesis penjelasnya—meliputi ketiadaan interaksi fiskal langsung dengan pos pesisir, kristalisasi penamaan *tambo* pasca-1780, atau penyamarataan label oleh juru tulis (diilustrasikan, tanpa menyamakan *Manicabers* Jambi dengan *Jambu Lipo*, oleh catatan juru tulis Jambi `1761` bahwa *"alle bovenlanders worden Manicabers genoemd"*)—tidak dapat diputuskan oleh arsip VOC semata.

**Kata Kunci:** sejarah komputasional; arsip VOC; *Handwritten Text Recognition* (HTR); kesenyapan arsip; Sumatra Barat; Minangkabau; provenans; analisis jejaring; saksi paralel.

---

## 1. Pendahuluan: Optik Kolonial, Kesenyapan Arsip, dan Epistemologi *Tambo*

Sumatra awal-modern menghadirkan paradoks klasik dalam historiografi Asia Tenggara. Sejak pertengahan abad ketujuh belas, *Vereenigde Oostindische Compagnie* (VOC) mempertahankan pos dan benteng permanen di pesisir barat (*Sumatra's Westkust*, berpusat di Padang, Salido, Painan, Pariaman, dan Barus) sekaligus di muara sungai pantai timur (Jambi, Palembang, Indragiri, Siak, dan Malaka). Karena Kompeni menghasilkan arsip manuskrip yang sangat besar (yang darinya `1.055.539` halaman HTR OBP lintas `2.012` inventaris [`1681–1780`] dan `53.370` halaman *Testamenten* dianalisis dalam studi ini), para sejarawan lama bertumpu pada korespondensi administratif Padang untuk merekonstruksi pergeseran kepemimpinan pesisir—dari *panglima* masa Aceh menjadi *regenten* bergaji VOC (Amran, 1981; Kato, 1982; Dobbin, 1983; Drakard, 1999)—serta menafsirkan dinamika politik di pedalaman Minangkabau (*Darek*). Secara sejajar, kajian atas pos *English East India Company* (EIC, `1680–1730`) di pesisir barat memperlihatkan bagaimana upaya Eropa menegakkan batas teritorial berbenteng berbenturan dengan mobilitas sungai-dan-pegunungan dunia *alam Minangkabau* yang lentur (Veevers, 2021, hlm. 58–89).

Namun arsip kolonial bukanlah sensor yang netral. Arsip adalah instrumen kelembagaan yang dirancang mengelilingi monopoli dagang, upeti fiskal (*recognitie*), usaha tambang (Salido), dan simpul pelayaran. Apa yang masuk ke dalam surat Kompeni bergantung pada *residensi mana yang menulisnya*, *daerah aliran sungai mana yang mengalirkan emas atau lada ke muara mana*, dan *bagaimana juru tulis Eropa menerjemahkan politi pribumi ke dalam kategori diplomatik Eropa*. Ketika peneliti modern hanya menelusuri arsip Pantai Barat Padang—atau menelusuri korpus HTR baru tanpa mengendalikan cakupan residensi dan *noise* transkripsi—dua kesalahan berlawanan kerap muncul:

1. **Titik buta akibat optik residensi:** Politi pedalaman yang berorientasi ekonomi ke Selat Malaka dan Laut Tiongkok Selatan (melalui Sungai Kampar, Kuantan/Indragiri, dan Batang Hari) tampak redup atau absen dalam rekaman Padang, menciptakan ilusi kemarginalan politik (sebagaimana terjadi pada *Lima Puluh Kota*, *Sumpur Kudus*, *Buo*, dan *Siguntur Dharmasraya*).
2. **Konflasi anakronistik tradisi lisan/naskah (*tambo*) dengan kronologi arsip:** Narasi *tambo*—seperti tradisi mengenai *Rajo Tigo Selo*, *Basa Ampek Balai*, atau kerajaan timur *Jambu Lipo* di Lubuk Tarok—sering dipaksa sejajar satu-banding-satu dengan kronologi surat VOC, atau sebaliknya ditolak mentah-mentah ketika pencarian kata kunci naif menghasilkan nol hit.

Dalam artikel ini, kedua ekstrem tersebut ditolak. Mengikuti kritik sumber historis dan digital (Trouillot, 1995; Stoler, 2009; Putnam, 2016; Koolen et al., 2020), kami memperlakukan *tambo* secara ketat sebagai **gejala historis untuk dianalisis**—rekaman memori, legitimasi teritorial, dan tata kosmologis—alih-alih buku kronologi untuk digabungkan ke korespondensi Kompeni. Pada saat yang sama, kami memperlakukan *kesenyapan arsip* bukan sekadar metafora retoris maupun klaim ketiadaan historis, melainkan **besaran yang dapat diuji secara empiris dan dibatasi secara probabilistik**.

### 1.1 Kontribusi dan Jembatan Historiografis–Komputasional

Studi ini menjembatani dua tradisi keilmuan yang sebelumnya terpisah: kritik sumber kualitatif atas relasi Minangkabau–VOC/EIC dan pendekatan komputasional terhadap kesenyapan arsip dalam Humaniora Digital. Dalam historiografi Sumatra, Drakard (1999) menunjukkan bagaimana korespondensi VOC di Pantai Barat membiaskan otoritas kerajaan Minangkabau melalui asumsi niaga dan keagamaan Eropa; Gallop (2015, hlm. 270–297) memperlihatkan bahwa cap kerajaan Minangkabau berfungsi secara unik sebagai *"seals of office"* institusional tanpa tarikh (*Maharaja Diraja*) berdampingan dengan cap patronase bergelar *Sultan Abdul Jalil* yang rujukan historisnya masih langka dalam kronik Melayu; sedangkan Veevers (2021, hlm. 58–89) menunjukkan bagaimana proyek pembuatan batas berbenteng (*border making*) EIC di Bengkulu dan Anak Sungai (`1680–1730`) memicu depopulasi, biaya sekuritisasi yang melampaui laba lada, dan penolakan lokal. Dengan memperluas penyelidikan ke residensi VOC Pantai Timur, korpus cetak, dan transkripsi *GLOBALISE v2*, kami menghadirkan padanan arsip atas rumus batas sigilografis Gallop (di Jambi, `1723`), melacak struktur tiga takhta timur *Rajo Tigo Selo* hingga `1740`, dan mengidentifikasi *Soutan Abdul Jalil* dalam empat folio Padang (`1716–1717`).

Sebaliknya, dalam kajian arsip komputasional, Luthra et al. (2024, hlm. 1080–1105) merintis pengenalan entitas otomatis (*Entity Recognition and Classification*) untuk memunculkan individu terperbudak dan tak bernama pada HTR *Testamenten* VOC sambil memperingatkan bahaya kategorisasi otomatis yang meragukan; Pepping (2024, hlm. 1–10) memetakan tantangan multilingualisme dan *code-switching* korpus GLOBALISE VOC; Petram et al. (2024, hlm. 1–17) merumuskan *record linkage* konservatif dan standardisasi toponim pada `774.200` catatan awak kapal VOC (*VOC-opvarenden*); Kestemont et al. (2022, hlm. 765–769) menerapkan estimator *unseen species* (`Chao1`) sebagai batas bawah nonparametrik kelangsungan budaya; dan Borrini et al. (2026) memodelkan graf pengetahuan koleksi arsip untuk menandai anomali struktural. Membangun di atas fondasi tersebut, kontribusi kami bersifat ganda. Secara metodologis, kami memadukan batas *false-negative* empiris PAGE-XML ($P(0 \mid k)$), normalisasi lintas-residensi ($A(e)$), kelengkapan *capture–recapture* empat aliran, dan batasan *Cannot-Link* Fellegi–Sunter dengan inspeksi paleografi visual atas pindaian IIIF Nationaal Archief serta penjenjangan epistemik empat lapis. Secara substantif, kami menawarkan kerangka diagnostik yang dapat dialihkan (*transferable analytical diagnostic*) untuk menguantifikasi bagaimana batas daerah aliran sungai dan label payung juru tulis bersama-sama membentuk visibilitas arsip Eropa di Sumatra awal-modern, dengan tetap menunggu pengesahan akhir paleografer pada 12 folio IIIF serta validasi empiris pada korpus non-Sumatra.

Untuk mengoperasionalkan posisi epistemologis ini, kami mengajukan tiga pertanyaan penelitian yang saling terkait:

- **RQ1 (Optik Arsip):** Seberapa timpang secara kuantitatif dokumentasi VOC atas politi Minangkabau dan Sumatra di antara seri administratif Pantai Barat (*Padang Westkust*) dan Pantai Timur (*Jambi, Palembang, Malaka–Siak–Indragiri*) melintasi garis pemisah Bukit Barisan?
- **RQ2 (Saksi Paralel & Disambiguasi Prosopografis):** Sejauh mana triangulasi lintas-residensi (HTR Pantai Barat vs. Pantai Timur) bersama korpus cetak VOC dan saksi EIC menyelesaikan konflasi homonim (seperti *Siguntur Pesisir* vs. *Siguntur Dharmasraya*) dan memulihkan jejaring diplomatik pedalaman yang tak tampak dari Padang?
- **RQ3 (Kesenyapan Arsip Terbatas):** Ketika suatu politi penting dalam *tambo*—khususnya *Kerajaan Jambu Lipo* (Lubuk Tarok) dan tokoh tradisinya (*Bagindo Tan Ameh*, *Kalambu Suto*)—menghasilkan nol hit terverifikasi melampaui **`1.108.909` halaman HTR VOC** dan enam korpus cetak/EIC/wasiat lainnya, dapatkah kita membatasi secara matematis peluang kegagalan HTR serta mengidentifikasi mekanisme kelembagaan yang mungkin menyertai kesenyapan tersebut?

---

## 2. Arsitektur Korpus dan Stratifikasi Epistemik Empat Lapis

### 2.1 Tujuh Korpus Historis Independen (`1.108.909` Halaman HTR + `1.724.233` Baris Cetak/EIC)

Alur bukti komputasional dasar kami menghimpun **tujuh korpus historis** yang membentang pada `1602–1811` (Tabel 0, dengan catatan harian Sumatra berkelanjutan sejak `1624`), mencakup **1.108.909 halaman manuskrip HTR** (`1.055.539` halaman OBP dan `53.370` halaman *Testamenten*) serta **1.724.233 baris teks cetak dan EIC** (`2.833.142` unit teks heterogen [halaman HTR + baris cetak/EIC]). Korpus HTR OBP VOC merupakan subset `2.012` inventaris (`1681–1780`) dari infrastruktur digital GLOBALISE yang secara keseluruhan berjumlah sekitar lima juta halaman (Pepping, 2024, hlm. 3), dilengkapi oleh data awak kapal Eropa VOC oleh Petram et al. (2024, hlm. 1–17) sebagai pembanding metodologi *record linkage*; seluruh unit teks diindeks secara lokal melalui skrip Python dan Rust yang deterministik.

| # | Korpus / Seri | Provenans & Cakupan | Rentang Waktu | Volume / Skala | Peran Utama dalam Studi |
| :-: | :--- | :--- | :---: | ---: | :--- |
| 1 | **VOC OBP HTR (`NL-HaNA 1.04.02`)** | Rilisan Zenodo `11209325` selaras infrastruktur GLOBALISE | `1681–1780` | `2.012` ZIP (`1.055.539` hlm.) | Korpus manuskrip multi-residensi utama (`Padang`: `131` ZIP / `61.604` hlm.; `Jambi`: `47` / `10.634` hlm.; `Palembang`: `74` / `21.120` hlm.; `Malaka–Siak–Indragiri`: `131` / `63.791` hlm.; `VOC Lainnya`: `1.629` / `898.390` hlm.) |
| 2 | ***Dagh-Register gehouden int Casteel Batavia* (`DR`)** | Catatan harian kolonial cetak | `1624–1682` | `29` jilid (`790.176` baris) | Basis cetak pra-1681 & atestasi awal Jambi–Minangkabau (`1631–1641`) |
| 3 | ***Generale Missiven* (`GM 1–14`)** | Surat umum Batavia–Republiek cetak (teks GLOBALISE) | `1610–1767` | `14` jilid (`566.498` baris) | Saksi cetak independen penguat temuan HTR (`GM VIII:47`, `GM XII:107–108`) |
| 4 | ***Corpus Diplomaticum Neerlando-Indicum* (`CD 2–6`)** | Traktat & kontrak cetak VOC | `1650–1799` | `5` jilid (`155.879` baris) | Norma kontraktual, sumpah, & tata kelola *recognitie* |
| 5 | ***Nederlandsch-Indisch Plakaatboek*** | Maklumat & regulasi cetak VOC | `1602–1811` | `6` jilid (`178.193` baris) | Kodifikasi hukum-kelembagaan & dekrit penyelundupan |
| 6 | **Saksi Paralel Inggris / EIC** | William Marsden (*History of Sumatra*), `BL IOR/G/35/198`, surat Fort Marlborough (`1781–1798`), Botham | `1685–1811` | `4` sumber (`33.487` baris) | Pengamat non-VOC untuk *Limun*, *Batang Asei*, *Pagaruyung*, & pelarian niaga |
| 7 | ***Oost-Indische Testamenten* (`1.04.02` HTR)** | Koleksi HTR wasiat kolonial VOC | `Abad XVII–XVIII` | `51` ZIP (`53.370` hlm.) | Penyelidikan sosial-hukum (`533` hit kata kunci awal; `576` hlm. diekstrak pada Tahap B) |

### 2.2 Kontrak Provenans Epistemik Empat Lapis

Prinsip arsitektural utama penelitian ini adalah bahwa **status epistemik harus menjadi properti data yang dapat ditegakkan oleh perangkat lunak**, bukan sekadar catatan kaki. Di seluruh ekosistem tiga aplikasi riset yang terhubung—*Ranji 3D* (`11` wilayah aktif), *Graf v2.1.1* (`61` tempat, `1.214` simpul, `2.969` tepi aktif, `109` peristiwa linimasa), dan atlas transisi kelembagaan `/regen/` (`22` politi, `93` transisi, `53` tokoh, `1631–1799`)—setiap entitas, klaim, dan sisi ditandai dengan salah satu dari empat lapis provenans yang saling eksklusif:

1. **`KORPUS_CETAK` (Saksi Primer Cetak):** Atestasi verbatim yang ditambatkan ke jilid, halaman, dan rentang baris persis pada edisi arsip cetak (`GM`, `DR`, `CD`, `Plakaatboek`). Tes unit otomatis (`test_seed_quotes_found_at_locators`) memverifikasi secara terprogram bahwa setiap kutipan ada secara verbatim di lokasi berkas dan barisnya.
2. **`HTR_UNCHECKED` / `SCAN_VERIFIED_PENDING_HUMAN_SIGNOFF` (Lapisan Manuskrip Bacaan Mesin):** Temuan dari HTR otomatis atas folio `NL-HaNA 1.04.02`. Sebelum paleografer manusia memeriksa dan menandatangani citra pindaian asli Nationaal Archief, catatan ini dilarang dipromosikan menjadi status tersahkan. Daftar periksa **Gelombang 3** (`data/research/paleography_wave3_checklist.csv` dan `docs/lembar-verifikasi-citra-gelombang3-jurnal.md`) mencakup **12 folio prioritas tertinggi** (`P1`: `8466_0176`, `8466_0177`, `8555_0141`, `8450_0087`, `8372_0091`, `8480_0022`; `P2`: `8485_0191`, `8459_0179`, `8505_0025`, `8499_0288`, `8444_0360`, `8064_0176`), seluruhnya telah diperiksa secara visual (`SCAN_VERIFIED_PENDING_HUMAN_SIGNOFF`) dan menunggu pengesahan akhir paleografer.
3. **`EIC_PARALLEL_WITNESS` (Saksi Inggris Independen):** Pengamatan dari arsip non-VOC (`Marsden`, `Fort Marlborough`, `BL IOR`, serta kerangka Veevers, 2021) untuk menguji rute niaga, anak sungai emas, dan istilah kelembagaan secara independen dari bingkai birokrasi Belanda.
4. **`TAMBO_SEBAGAI_GEJALA` (*Tambo* sebagai Gejala Historis):** Narasi adat (*Rajo Tigo Selo*, *Basa Ampek Balai*, *Sapiah Balahan*, *Jambu Lipo*, *Andiko 44*) dikodekan ketat sebagai lapisan pembanding analitis—tidak pernah digabung sebagai tanggal faktual maupun tautan darah ke aktor VOC abad XVII–XVIII.

Untuk mencegah klaim berlebih selama rekayasa data berulang, rangkaian tes otomatis menegakkan invarian negatif keras: **nol kebocoran status identitas `"CONFIRMED"`** di seluruh `587` pemegang jabatan prosopografis dan `89` sisi kekerabatan (`test_seed_no_confirmed_anywhere`), penyaring leksikon terlarang pada tabel transisi, serta reproduksibilitas penuh pada **`99/99` tes otomatis (`95` Python + `4` Rust)**.

---

## 3. Metodologi Komputasional

### 3.1 Penautan Rekaman Prosopografis, Pengelompokan Spasial, & Ketahanan Masa Jabatan

Sebelum menganalisis optik arsip tingkat makro, rekaman prosopografis dari sumber Westkust dan Pantai Timur (`587` pemegang jabatan, `89` sisi kekerabatan/kolegial, `93` transisi kelembagaan lintas `22` politi Sumatra) melewati tiga tahap pemrosesan matematis:

- **Posterior Geografis Bayesian & Propagasi Label Harmonik:** Atribusi pesisir yang bising (seperti *"Pesisir Barat"* atau *"Pesisir Umum"*) dibersihkan melalui posterior Dirichlet–Bayesian beraturan yang dipadukan dengan propagasi harmonik berbasis graf atas sisi ko-okurensi, mengelompokkan pemegang jabatan aktif ke dalam **11 wilayah geografis Sumatra yang koheren** (termasuk *Darek Timur–Sijunjung* dan *Jambi–Batang Hari*) tanpa pemilahan manual sepihak.
- ***Record Linkage* Fellegi–Sunter dengan Batasan *Cannot-Link* Keras:** Karena gelar Melayu abad XVII–XVIII (mis. *Baginda Ratoe*, *Radja Itam*, *Sutan Mansur*, *Raja Alam*) berulang lintas generasi dan politi, deduplikasi identitas menggunakan penyekor probabilistik Fellegi–Sunter EM (Fellegi & Sunter, 1969; Abramitzky et al., 2021)—sejalan dengan prinsip konservatif untuk menekan *Type I error* pada arsip VOC oleh Petram et al. (2024, hlm. 6)—yang dipadukan dengan **107 batasan *Cannot-Link* eksplisit** (mis. *Siguntur Dharmasraya* $\neq$ *Siguntur Pesisir*; *Soutan di Jamboe* Barus $\neq$ *Jambu Lipo*) dengan **0 pelanggaran batasan**, sementara *solver* Sugiyama Asiklik 4-Lapis merender tata letak silsilah regional dengan **0 kartu bertumpuk**.
- **Ketahanan Masa Jabatan Kaplan–Meier & *Odds Ratio* Penyelundupan:** Untuk mengukur kerapuhan kelembagaan elite pesisir yang diangkat VOC, kami menerapkan estimasi ketahanan nonparametrik Kaplan–Meier pada `n = 31` pemegang jabatan individual berbatas waktu awal/akhir (`10` putus jabatan akibat pemakzulan, pelarian, atau pembuangan ke Batavia/Banda). Secara bersamaan, kami memindai `107` inventaris HTR Westkust (`42.882` pindaian halaman) untuk lema penyelundupan dan pengalihan niaga (*sluikhandel*, *morshandel*, *clandestien*, *smokkel*) yang berko-okurensi dengan rute timur (*Patapahan–Siak–Jambi*), Inggris (*Natal–Bengkulu*), dan utara (*Aceh*), membandingkan Fase I (`1683–1705`) dengan Fase II (`1706–1764`).

### 3.2 Model 1: Indeks Asimetri Optik Arsip $A(e)$ dengan CI Bootstrap

Untuk mengukur apakah suatu entitas $e$ lebih tampak oleh juru tulis Pantai Barat atau Pantai Timur sambil mengendalikan perbedaan ukuran korpus (`Padang`: $N_P = 61.604$ halaman; `Pantai Timur` [Jambi + Palembang + Malaka/Siak/Indragiri]: $N_E = 95.545$ halaman), kami menghitung laju atestasi ternormalisasi per 10.000 halaman:

$$r_P(e) = \frac{c_P(e)}{N_P} \times 10^4, \qquad r_E(e) = \frac{c_E(e)}{N_E} \times 10^4$$

dengan $c_P(e)$ dan $c_E(e)$ menyatakan hit halaman *phonetic-fuzzy* terverifikasi. **Indeks Asimetri Optik Arsip** didefinisikan pada $[-1, +1]$ sebagai:

$$A(e) = \frac{r_E(e) - r_P(e)}{r_E(e) + r_P(e)}$$

Nilai mendekati $+1{,}0$ menunjukkan **dominasi OBP Pantai Timur**, mendekati $-1{,}0$ menunjukkan **dominasi Padang Westkust**, di antara $(-0{,}5, +0{,}5)$ menunjukkan **jembatan dua pantai**, dan $c_P(e) = c_E(e) = 0$ diklasifikasikan sebagai **`ARCHIVAL_SILENCE`**. Ketidakpastian dihitung melalui *resampling bootstrap* persentil nonparametrik ($B = 2.000$ ulangan) dan uji eksak Fisher dua sisi pada tabel kontingensi $2 \times 2$.

### 3.3 Model 2: Kelengkapan *Capture–Recapture* Multi-Aliran

Untuk menilai apakah katalog politi pedalaman dan lintas-DAS yang teramati mendekati kejenuhan arsip, kami memperlakukan aliran saksi independen sebagai kesempatan tangkapan: **Aliran 1** (VOC Cetak: `DR`, `GM`, `CD`, `Plakaatboek`), **Aliran 2** (VOC HTR: `2.012` ZIP OBP), **Aliran 3** (EIC/Marsden), dan **Aliran 4** (Surat & Cap Melayu). Pada dua aliran VOC terbesar ($n_1, n_2$ dengan irisan $m_{12}$), kami menghitung estimator **Chapman–Lincoln–Petersen**:

$$\hat{N}_{\text{Chapman}} = \frac{(n_1 + 1)(n_2 + 1)}{m_{12} + 1} - 1$$

didampingi batas bawah **Chao1** $S_{\text{Chao1}} = S_{\text{obs}} + f_1^2 / (2 f_2)$ (Kestemont et al., 2022, SM L27–L61). Mengikuti Kestemont et al. (2022, SM L53–L61, L89–L97), di bawah probabilitas deteksi yang heterogen atau pengelompokan arsip, $S_{\text{Chao1}}$ ditafsirkan secara ketat sebagai **batas bawah nonparametrik** atas entitas yang terjangkau oleh dokumentasi Eropa/istana yang tersisa, bukan sensus absolut atas seluruh politi di luar aliran sumber.

### 3.4 Model 3: Kalibrasi Kesalahan HTR pada *Ground Truth* PAGE-XML

Sebagaimana ditegaskan Luthra et al. (2024, hlm. 1083, 1090), *noise* HTR berdampak signifikan terhadap ekstraksi hilir dan hanya dapat dimitigasi sebagian pasca-proses. Karena itu, setiap klaim *"nol hit untuk politi $X$"* wajib disertai batas probabilistik *false negative*. Kami mengkalibrasi pemindai *phonetic-fuzzy* (`rapidfuzz` ambang $\ge 78$) terhadap **74 halaman *ground truth* PAGE-XML yang cocok** dari `4.735` berkas XML VOC lokal, mengekstrak **`835` bigram nama diri** dari transkripsi *ground truth* dan menguji tingkat pemulihannya pada teks HTR mentah. Dengan probabilitas deteksi tunggal empiris $\hat{p}_{\text{det}}$ serta asumsi independensi bersyarat antar-$k$ penyebutan tak teramati, batas atas probabilitas mengamati nol hit adalah:

$$P(0 \text{ hit} \mid k \text{ penyebutan}) = (1 - \hat{p}_{\text{det}})^k$$

Untuk mengantisipasi pergeseran domain pada korpus multibahasa VOC yang kaya *code-switching* Melayu–Belanda (Pepping, 2024, hlm. 5–6), kami turut menghitung dua kurva sensitivitas: **batas degradasi konservatif** ($p_{\text{det}} = 0{,}85$) dan **batas degradasi berat** ($p_{\text{det}} = 0{,}75$).

### 3.5 Model 4 & 5: Jejaring DAS Tripartit & *Crosswalk* Kanonik Lintas-Aplikasi

Untuk menguji secara struktural *mengapa* kawasan pedalaman tertentu memintas arsip Padang, kami membangun graf tripartit berbobot $G = (V, E, w)$ (`23` simpul lintas Pesisir Barat, Darek, Rantau Timur, Komoditas, dan Mekanisme Tata Kelola/Perlawanan; `60` sisi berbobot) dan menghitung modularitas *greedy* $Q$, sentralitas *betweenness* berbobot, serta PageRank. Seluruh pengenal entitas divalidasi melalui **Model 5 (`canonical_entity_crosswalk.json`)**, audit integritas referensial yang memastikan keselarasan 100% di antara `Ranji 3D` (`587` pemegang, `89` sisi kekerabatan, `11` wilayah aktif), `Graf v2.1.1` (`61` tempat, `1.214` simpul, `2.969` tepi aktif, `109` peristiwa linimasa), dan `/regen/` (`22` politi, `93` transisi, `53` tokoh, `16` dewan, `18` mekanisme).

---

## 4. Hasil Empiris

### 4.1 Pembelahan Daerah Aliran Sungai Bukit Barisan dalam Optik Kolonial (Tabel 1, Fig. 1)

Membandingkan subset residensi Padang ($N_P = 61.604$ halaman) dan Pantai Timur ($N_E = 95.545$ halaman)—gabungan `157.149` halaman atau `14,89%` dari `1.055.539` halaman HTR OBP VOC—memperlihatkan **bipolarisasi tajam visibilitas arsip kolonial** yang sejajar dengan batas hidrografis Sumatra (Tabel 1; Fig. 1).

| Entitas / Koridor | Padang (`n=61.604` hlm.) | Pantai Timur (`n=95.545` hlm.) | Laju Padang (`/10k`) | Laju Timur (`/10k`) | $A(e)$ | 95% Bootstrap CI | Fisher $p$ | Rezim Optik |
| :--- | ---: | ---: | ---: | ---: | :---: | :---: | :---: | :--- |
| **Kampar · Siak · Rokan** | 15 | 2.408 | 2,44 | 252,03 | **+0,981** | `[+0,971, +0,990]` | `<1e-300` | Dominan Pantai Timur |
| **Batang Hari · Tambesi** | 1 | 29 | 0,16 | 3,04 | **+0,898** | `[+0,675, +1,000]` | `1,28e-05` | Dominan Pantai Timur |
| **Lima Puluh Kota · Patapahan** | 17 | 235 | 2,76 | 24,60 | **+0,798** | `[+0,710, +0,885]` | `2,90e-32` | Dominan Pantai Timur |
| **Buo · Sumpur Kudus (mentah\*)** | 1 | 2 | 0,16 | 0,21 | **+0,127** | `[-1,000, +1,000]` | `1,00` | Jembatan (`+1,00` teraudit) |
| **Kuantan · Indragiri (Jembatan)** | 160 | 300 | 25,97 | 31,40 | **+0,095** | `[+0,009, +0,188]` | `5,57e-02` | **Poros Dua Pantai** |
| **Padang Sibusuk · Sijoenjong** | 6 | 5 | 0,97 | 0,52 | **-0,301** | `[-0,790, +0,318]` | `3,59e-01` | Jembatan Dua Pantai |
| **Siguntur (Pesisir + Dharmasraya\*)** | 17 | 5 | 2,76 | 0,52 | **-0,681** | `[-0,918, -0,358]` | `5,89e-04` | Pisah Homonim (`+1,00` Dharm.) |
| **Rajo Adat/Ibadat · Basa Ampek** | 27 | 4 | 4,38 | 0,42 | **-0,826** | `[-0,962, -0,632]` | `4,92e-08` | Dominan Padang Westkust |
| **Soutan di Jamboe (Barus)** | 14 | 2 | 2,27 | 0,21 | **-0,831** | `[-1,000, -0,554]` | `9,77e-05` | Padang Westkust (non-JL) |
| **Padang Ganting · Batipuah · Limo Kaum** | 95 | 6 | 15,42 | 0,63 | **-0,922** | `[-0,975, -0,851]` | `1,48e-31` | Dominan Padang Westkust |
| **Suruaso** | 111 | 5 | 18,02 | 0,52 | **-0,944** | `[-0,988, -0,891]` | `9,30e-39` | Dominan Padang Westkust |
| **Sungai Pagu · Kerinci** | 25 | 1 | 4,06 | 0,10 | **-0,950** | `[-1,000, -0,826]` | `1,10e-09` | Dominan Padang Westkust |
| **Pagaruyung · Minangkabau** | 26 | 1 | 4,22 | 0,10 | **-0,952** | `[-1,000, -0,820]` | `4,47e-10` | Dominan Padang Westkust |
| **VII Koto (Pariaman–Ulakan)** | 36 | 1 | 5,84 | 0,10 | **-0,965** | `[-1,000, -0,882]` | `5,20e-14` | Dominan Padang Westkust |
| **Rao · Pasaman · Air Bangis** | 125 | 3 | 20,29 | 0,31 | **-0,970** | `[-1,000, -0,932]` | `1,05e-46` | Dominan Padang Westkust |
| **Sungai Tarap** | 43 | 1 | 6,98 | 0,10 | **-0,971** | `[-1,000, -0,903]` | `8,74e-17` | Dominan Padang Westkust |
| **Jambu Lipo · Lubuk Tarok · Bagindo Tan Ameh** | 0 | 0 | 0,00 | 0,00 | **SILENT** | — | `1,00` | **Kesenyapan Terbatas** |

![Fig. 1. Asimetri Optik Arsip Lintas 1.055.539 Halaman HTR OBP VOC (1681–1780)](../journal_figures/fig1_archival_optics_asymmetry.png)

*Gambar 1.* Indeks Asimetri Optik Arsip $A(e)$ dengan interval kepercayaan *bootstrap* persentil 95% ($B = 2.000$) antara Padang Westkust (`61.604` hlm.) dan OBP Pantai Timur (`95.545` hlm.). Sumber vektor: `docs/journal_figures/fig1_archival_optics_asymmetry.svg`.

Dua temuan struktural menonjol dari Gambar 1:

1. ***"Lima Puluh Kota yang Terlupakan" adalah artefak historiografi yang berpusat di Padang.*** Padang hanya mencatat `17` halaman yang menyebut *Lima Puluh Kota / Patapahan* (`2,76 / 10k`), sedangkan OBP Pantai Timur mencatat `235` halaman (`24,60 / 10k`, $A = +0{,}798$, Fisher $p = 2{,}90 \times 10^{-32}$), terhubung langsung dengan koridor *Kampar–Siak–Rokan* (`2.408` halaman Pantai Timur vs. `15` halaman Padang, $A = +0{,}981$).
2. ***Kuantan–Indragiri* berperan sebagai poros penghubung dua pantai bervolume tinggi.** Dengan `160` halaman Padang (`25,97 / 10k`) dan `300` halaman Pantai Timur (`31,40 / 10k`), *Kuantan–Indragiri* mencatat $A = +0{,}095$ (95% CI `[+0,009, +0,188]`), berlawanan dengan kursi *Darek* Barat (*Sungai Tarap*, *Pagaruyung*, *Suruaso*, *Padang Ganting–Batipuah*, *Sungai Pagu*) yang mengelompok rapat di antara $A = -0{,}922$ dan $-0{,}971$.

### 4.2 Saksi Paralel Lintas-Residensi dan Penguatan Cetak-ke-HTR

Penyilangan HTR Pantai Barat, HTR Pantai Timur, korpus cetak VOC (`DR`, `GM`, `CD`), dan saksi EIC menghasilkan empat temuan historiografis konkret:

#### (a) Dua Residensi VOC, Dua Konfigurasi Tiga Takhta (`1740` vs. `1752`)
- **Saksi Pantai Timur (`NA 8466_0177`, OBP Jambi, 2 Februari 1740, fol. 152 — scan IIIF diperiksa, P1):** Melaporkan kunjungan diplomatik *Jan Dipertuan Begindo Duljawal* yang menukar `31` *thail* emas batangan dan lebur di Jambi (f.0176; HTR mentah `beginde`/`huijlden` dikoreksi menjadi `begindo`/`ruijlden`), juru tulis VOC Jambi melalui informan *Dato Melokang* mencatat bahwa kerajaan Minangkabau terdiri atas tiga takhta pedalaman—**`paggerCoejong` (Pagaruyung), `sompoe` (Sumpur Kudus), dan `boeo` (Buo)**—berjarak dua hari perjalanan satu sama lain, **44 tahun sebelum publikasi William Marsden (1784)**.
- **Saksi Pantai Barat (`NA 8555_0141`, OBP Padang, 10 Desember 1752, fol. 127 — scan IIIF diperiksa, P1):** Dua belas tahun berselang—dengan paleografi visual mengoreksi tajuk HTR mentah (`4: ar: 1732`) ke tarikh tinta asli **`10=en decemr 1752`**—juru tulis VOC Padang menyebut tiga pusat kerajaan sebagai **`Sourouassa` (Suruaso), `Paggerroeijong` (Pagaruyung), dan `Songitrap` (Sungai Tarap)** setelah wafatnya *ouden Zulthan Maharadja Alpha*.

Kedua catatan sezaman tersebut akurat dari sudut pandang daerah aliran sungai masing-masing: Jambi berinteraksi dengan poros timur (*Sumpur Kudus* dan *Buo*), sedangkan Padang berinteraksi dengan gugus istana barat (*Suruaso* dan *Sungai Tarap*).

#### (b) Disambiguasi Homonim & Saksi Cetak Triad Hulu Batang Hari (`1708–1732`)
Pencocokan string mentah atas `"Siguntur"` menghasilkan $A = -0{,}681$ (`17` halaman Padang vs. `5` halaman Pantai Timur) akibat konflasi antara *Negorij Siguntur Pesisir* (dekat Tarusan/Bayang di bawah *Radja Nangsatti*) dan **Kerajaan Siguntur Dharmasraya** di Hulu Batang Hari. Audit kontekstual atas seluruh **`22` halaman `"Siguntur"`** memisahkan atestasi Dharmasraya secara eksklusif ke OBP Jambi (`n = 5` halaman; $A_{\text{teraudit}} = +1{,}000$), menampilkan **Triad Penguasa Hulu Batang Hari** sepanjang `1708–1732`: (1) ***Baginda Ratoe* dari Siguntur Dharmasraya** (`NA 8372_0091` [5 Apr 1708, fol. 83], `NA 8450_0087` [23 Mar / 28 Jun 1723, fol. 75, koreksi visual `niet` $\to$ **`met`** sehingga cap kedua penguasa bersifat tunggal dan *unaniem*], `NA 8485_0191` [9 Jun 1729, fol. 183, koreksi `radja Stam` $\to$ **`radja Itam`**], dan `NA 8459_0179` [Nov 1732 / 2 Mar 1733, fol. 165]); (2) ***Toean Moehamet Gagah / Zulthan Machometh* dari Batoedjingi**; dan (3) ***Radja Hitam / Radja Itam* dari Sitiung (`Sation`)**.

Temuan ini dikuatkan secara verbatim oleh saksi cetak independen **`Generale Missiven VIII` (27 Maret 1726, hlm. 47, baris 2061–2068, `KORPUS_CETAK`)** yang mencatat *"den Maningcabosen Vorst Baginda Ratoe met sijn confrater Radja Itam in oorlog geraakt"* serta penggunaan surat palsu (*gefingeerden brief*) atas nama *Poetri Smelan* (Putri Jamilan) untuk memobilisasi pendulang emas di sungai *Tabessie–Tabier–Tebo–Toujouan–Limon*. Di pantai barat laut, audit `NA 8499_0288` (11 Januari 1707, Padang/Barus) menunjukkan secara kontekstual bahwa `Soutan di Jamboe` adalah saudara ipar (*behuwden broeder*) sekaligus wakil *Radja Baros* (`A = -0{,}831`), bukan *Jambu Lipo*.

#### (c) Diplomasi Palembang–Tanah Datar (`1751`) dan Triangulasi EIC
**`Generale Missiven XII` (`1751`, hlm. 107–108, baris 4984–4989, `KORPUS_CETAK`)** mencatat bahwa Sultan Palembang berupaya mengalihkan distrik emas Limun dengan menyurati langsung **Empat Kepala di Tanah Datar** (*de vier hoofden op Tanadatar*, padanan kelembagaan *Basa Ampek Balai*) tanpa melewati Padang. Saksi Inggris Marsden (`1783/1811`, `EIC_PARALLEL_WITNESS`) turut menegaskan posisi *Limun* dan *Batang Asei* sebagai sentra emas utama ke sungai-sungai timur, sejajar dengan temuan Veevers (2021, hlm. 76–86) tentang kemampuan peladang dan pedagang pedalaman memintas *paggars* berbenteng EIC di pesisir barat (`1680–1730`), sementara *Dagh-Register* (`1631–1641`) memundurkan jejak niaga lada *Manicaber* di Jambi hingga dasawarsa `1630-an`.

#### (d) Konvergensi *Capture–Recapture* 4 Aliran & Sigilografi (Gallop, 2015)
Memperluas Model 2 ke **empat aliran saksi** (VOC Cetak `n1=11`, VOC HTR `n2=14`, EIC `n3=9`, dan Surat/Cap Melayu `n4=12` dari `198` surat terkurasi serta katalog Gallop, 2015, hlm. 270–297) menghasilkan tiga konvergensi:
1. **Padanan Arsip atas Rumus Batas Cap Gallop (2015, hlm. 283–284, Figs. 4–5):** Surat terjemahan `NA 8450_0087` (`1723`, fol. 75) dari *Baginda Ratoe* dan *Toean Moehamet Gagah* menerjemahkan secara tepat rumus batas cap patronase Melayu (*"hingga kaki Gunung Berapi hilir hingga kuala Jambi mudik"*) ke dalam bahasa Belanda (*"van de voeten der brandende bergen tot aen salagoende neder en opwaerts ... van tandjong tot op Jambij toe neder en opwaerts"*).
2. **Menjawab Debat *Rajo Tigo Selo* Abad ke-19:** Dua matriks cap milik ahli waris *Raja Adat Buo* dalam Gallop (2015, hlm. 277) bersama saksi OBP Jambi `NA 8466_0177` (`2 Feb 1740`) memperlihatkan bukti sezaman bahwa struktur tiga takhta timur (*PaggerCoejong, Sompoe, Boeo*) sudah beroperasi pada `1740`. Sementara itu, sifat unik cap Minangkabau sebagai *"seals of office"* tanpa nama penguasa personal memberi dasar sigilografis independen bagi kontrak identitas `UNRESOLVED` di *Ranji 3D*.
3. **Konvergensi Estimator:** Dengan $f_4 = 9$ politi muncul di keempat aliran dan $f_1 = 1$, baik **estimator Chapman ($\hat{N} = 14{,}0$, $\text{SE} = 0{,}0$)** maupun **batas bawah Chao1 ($S_{\text{Chao1}} = 14{,}0$)** konvergen pada `14,0`—sedangkan *Jambu Lipo / Lubuk Tarok* dan *Pulau Punjung* tetap **`0/4` aliran**.

#### (e) Menguji Gallop (2015) & Drakard (1999) Lintas `1630–1789` (*GLOBALISE v2* & HTR Sumatra)
Penyelidikan atas `343` inventaris HTR VOC berfokus Sumatra (`124.290` halaman—yaitu subset `383` inventaris Sumatra/Malaka [`157.149` hlm.] pada Tabel 0 setelah menyisihkan `40` seri Malaka non-Sumatra/selat), korpus cetak `DR+GM+CD`, `198` surat diplomatik, dan `21` inventaris *GLOBALISE v2* (`doi:10.34894/50ZYWS`, `1.031.952` baris untuk `1641–1680` & `1779–1792`) menghasilkan empat temuan baru:
1. **Prioritas Pantai Timur (`1630–1645`):** Pada hit cetak yang memiliki atribusi residensi eksplisit, visibilitas Minangkabau/Pagaruyung dekade `1630-an` (`11/25` hit; `14` hit lainnya tanpa atribusi residensi) dan `1640-an` (`12/45` hit; `33` tanpa atribusi residensi) berasal seluruhnya dari **optik Pantai Timur** sebelum VOC masuk ke Padang (`1663`). **`GLOBALISE v2 inv. 1155` (Jambi, `1645`, L3253–3267)** mencatat pemberontak di **`dorp sitijongh` (Sitiung)** di hulu *Quamangh* mencegat surat dan hadiah Pangeran Jambi kepada **`radia pagger Oedjongh ofte manicabousen Coninck`** (*"hun Heere die verre van daer telande woont"*), memundurkan atestasi Sitiung **63 tahun sebelum Triad 1708** sekaligus merekam pengalihan lada ke **Indragiri** (*"ende In andragierij doet aenwasschen"*).
2. **Menjawab Misteri *Sultan Abdul Jalil* (Gallop, 2015, hlm. 289–290):** Sapuan HTR Sumatra menemukan **empat folio Padang Westkust (`Nov 1716 – Jan 1717`: `NA 8505_0164, 0166; NA 8506_0019, 0157`)** yang menyebut pangeran Suruaso berkunjung ke Padang bernama **`radja Soeroeasa, genaamt Soutan abdul jalil ... onder broeder van den radja tot sourouassa`**, diiringi kasus penolakan surat tanpa cap resmi (*`gewoone rijx=segel`*, `NA 8377_0128`, `1714`), gelar Raja Kecil di Buantan *Sirij Sulthan Abdul Jalil Rahametsa* (`NA 8618_0046`, `1732`), serta hubungan Padang–Batu Bahara (`NA 8534_0342`, `1737`).
3. **Kesinambungan Optik Istana Barat (`1779–1789`):** **`GLOBALISE v2 inv. 8303` (`1779`, `604 KB`—sebelumnya `0 scan` daring di NA), `inv. 3583` (`1781`), dan `inv. 3908` (`1788–1789`)** merekam duta tahunan dan kontrak bersumpah Al-Qur'an (*op den Alkoran b'Eedigen*) bersama **`de Huijzen Soeroeasse & Songetrap`**, sementara `4` dataset referensi DataverseNL GLOBALISE 2026 (`UFFFNO`, `CGQ4J1`, `PAHO7Q`, `SIAUPO`) dan seluruh `1.031.952` baris `GLOBALISE v2` kembali mencatat **`0` hit *Jambu Lipo*** (total indeks gabungan `3.865.094` halaman HTR dan baris teks).
4. **Sintesis Sirkuit Ganda Drakard & Gallop:** Pemisahan Gallop (2015, hlm. 272–273) antara **surat eksternal ke kuasa Eropa** dan **sirkuit *pusaka* internal Melayu** (seperti naskah pusaka Kerinci `KITLV Or. 414` / `EAP117`) menjelaskan mengapa kesenyapan `0` hit *Jambu Lipo* lebih selaras dengan sirkuit internal *pusaka*/*tambo* daripada klaim ketiadaan historis.

### 4.3 Mengukur Kesenyapan Arsip Terbatas: Kasus *Jambu Lipo* (Fig. 2)

Di seluruh **tujuh korpus historis dasar** (`1.108.909` halaman HTR + `1.724.233` baris cetak/EIC; `2.833.142` unit heterogen), penyisiran fonetik dan ortografis menghasilkan **nol (`0`) atestasi terverifikasi** untuk *Kerajaan Jambu Lipo*, *Lubuk Tarok*, *Bagindo Tan Ameh*, *Kalambu Suto*, dan *Pulau Punjung*. Sebaliknya, politi tetangganya di *Darek* Timur dan Hulu Batang Hari (*Siguntur Dharmasraya*, *Sitiung*, *Sumpur Kudus*, *Buo*, *Padang Sibusuk*, *Sumanik*, *Kuantan*, *Batang Hari*, *Limun*) mencatat **`761` hit halaman HTR OBP** pada Tabel 1 (`3.184` jika mencakup *Kampar–Siak–Rokan*).

![Fig. 2. Kalibrasi Probabilistik Kesenyapan Arsip via PAGE-XML Ground Truth & Triangulasi Lintas-Korpus](../journal_figures/fig2_htr_false_negative_calibration.png)

*Gambar 2.* (A) Kurva probabilitas *false-negative* empiris PAGE-XML $P(0 \text{ hit} \mid k)$ pada tingkat deteksi $\hat{p}_{\text{det}} = 0{,}9557$ beserta batas sensitivitas konservatif ($0{,}85$) dan berat ($0{,}75$). (B) Atestasi multi-korpus politi tetangga di *Darek* Timur dan Hulu Batang Hari versus nol hit terverifikasi untuk *Jambu Lipo / Lubuk Tarok*. Sumber vektor: `docs/journal_figures/fig2_htr_false_negative_calibration.svg`.

Dengan asumsi independensi bersyarat pada sampel kalibrasi **`74` halaman PAGE-XML** (`835` bigram nama diri; kemiripan karakter median HTR vs. *ground truth* `0,6550`, CER proksi `0,3411`), detektor *phonetic-fuzzy* kami (`fuzzy >= 78`) mencapai probabilitas deteksi tunggal **$\hat{p}_{\text{det}} = 0{,}9557$**, sehingga peluang luput gabungan akibat kesalahan HTR menyusut cepat: $P(0 \mid 1) = 0{,}04431$, $P(0 \mid 2) = 0{,}00196$, $P(0 \mid 3) = 0{,}00009$ ($<10^{-4}$), dan $P(0 \mid 5) = 1{,}7 \times 10^{-7}$ (dan bahkan pada batas degradasi berat $0{,}75$, $P(0 \mid k \ge 5) < 0{,}001$). Dengan demikian, Model 3 tidak mendukung anggapan bahwa ketiadaan *Jambu Lipo* semata-mata bersumber dari kesalahan baca mesin HTR.

Namun secara krusial, **batas probabilistik atas ketiadaan di korpus BUKANlah klaim ketiadaan historis**. Sebagai salah satu ilustrasi bagaimana juru tulis VOC memampatkan kategori pedalaman, **OBP Jambi `8 Desember 1761` (`NA 8480_0022`)**—yang melaporkan kedatangan *Beginda Radja Zullthan* (putra *Jam-Pat Tunan Zatti*, Raja Gunung Hijau) di koridor **Tungkal–Jambi**—memuat catatan parentetis berpenekanan Latin **`NB`** (*Nota Bene*; terbaca HTR mentah sebagai `Na`, dan `maar` sebagai `waar`):

> *".../: want NB alle bovenlanders worden Manicabers genoemd dus die naam niet aan 't Land maar aan 't volk, dat het bewoont eijgen :/..."*  
> ("...karena *Nota Bene* semua orang pedalaman disebut *Manicabers*, sehingga nama itu melekat bukan pada negerinya, melainkan pada rakyat yang mendiaminya...")

**Pagar anti-konflasi ketat:** `NA 8480_0022` mendokumentasikan pengunjung istana dan orang pedalaman Minangkabau di **koridor Jambi–Batang Hari**, dan **tidak boleh** disamakan dengan atau dianggap sebagai bagian dari *Kerajaan Jambu Lipo*. Kalimat sezaman tersebut semata-mata mengilustrasikan satu mekanisme visibilitas arsip di antara beberapa hipotesis pesaing yang tidak dapat dipilah oleh korpus VOC sendiri: (1) juru tulis di muara timur cenderung meleburkan kelompok pedalaman di luar gesekan kontrak langsung ke dalam etnonim payung (*Manicabers*, *bovenlanders*), (2) *Jambu Lipo* tidak memiliki interaksi fiskal-diplomatik langsung dengan loji VOC selama `1681–1780`, atau (3) artikulasi nama dan kelembagaannya dalam *tambo* mengkristal pada periode pasca-1780. *Jambu Lipo* dengan demikian ditempatkan sebagai **kesenyapan arsip struktural terbatas (`TAMBO_SEBAGAI_GEJALA`)** tanpa memproyeksikan identitas anakronistik ke atas *Manicabers* yang tercatat di Jambi.

### 4.4 Brokerage Jejaring, Kerapuhan Kelembagaan, & Pelarian Niaga ke Pantai Timur (Fig. 3–4)

Model 4 (Graf Tripartit DAS–Komoditas–Mekanisme; `23` simpul, `60` sisi berbobot, modularitas *greedy* $Q = 0{,}3016$) memperlihatkan dominasi gerbang Pantai Timur dalam *brokerage* lintas-DAS (Fig. 3): **`Jambi, Limun & Tambesi` (`betweenness = 0,2079`)** dan **`Patapahan & Kampar` (`0,1219`)** keduanya melampaui **`Padang` (`0,0960`)**.

![Fig. 3. Jejaring Tripartit DAS–Komoditas–Mekanisme](../journal_figures/fig3_watershed_commodity_network.png)

*Gambar 3.* Jejaring tripartit berbobot yang menghubungkan pelabuhan VOC Pantai Barat (merah), pusat *Darek* (ungu), koridor *Rantau Timur* (toska), komoditas (jingga), dan mekanisme tata kelola/perlawanan (abu-abu). Sumber vektor: `docs/journal_figures/fig3_watershed_commodity_network.svg`.

![Fig. 4. Ketidakstabilan Kelembagaan vs. Pelarian Niaga ke Pantai Timur](../journal_figures/fig4_tenure_survival_and_smuggling.png)

*Gambar 4.* (A) Kurva ketahanan masa jabatan Kaplan–Meier pada `n = 31` pemegang jabatan Westkust individual (`10` putus jabatan akibat pemakzulan, pelarian, atau pembuangan). (B) Prevalensi pelaporan penyelundupan per `1.000` scan HTR lintas `107` inventaris Westkust (`42.882` scan), membandingkan Fase I (`1683–1705`) vs. Fase II (`1706–1764`). Sumber vektor: `docs/journal_figures/fig4_tenure_survival_and_smuggling.svg`.

Penghubungan buku daftar kelembagaan `/regen/` (`93` transisi terdokumentasi di `22` politi) dengan sapuan `107` inventaris Westkust HTR menunjukkan dinamika yang sama (Fig. 4):
- **Kerapuhan jabatan di bawah patronase VOC (Fig. 4A):** Ketahanan bebas-putus Kaplan–Meier (`n = 31` tokoh individual) turun ke **`83,2%`** pada tahun ke-5, **`71,4%`** (tahun ke-10), **`66,6%`** (tahun ke-15), dan **`61,0%`** pada tahun ke-16+, mencerminkan ketegangan kronis para *penghulu* yang terjepit di antara legitimasi *anak nagari* dan gaji *recognitie* VOC.
- **Lonjakan perlawanan pengalihan niaga (Fig. 4B):** Ketika intervensi VOC menguat pada Fase II (`1706–1764`), penyebutan penyelundupan dan pelarian dagang melonjak dari **`3,2` per `1.000` scan (`n = 23`)** pada Fase I (`1683–1705`) menjadi **`8,1` per `1.000` scan (`n = 290`)** pada Fase II (**`OR = 2,55`**, 95% CI `[1,67, 3,91]`, Fisher $p = 1{,}37 \times 10^{-6}$), dengan kanal pelarian mengarah ke pos EIC di Natal/Bengkulu (`105` ko-okurensi), Aceh (`87`), dan jalur timur Patapahan–Siak–Jambi (`5` penyebutan di HTR Westkust—memperlihatkan mengapa pelarian ke timur harus diukur *di arsip Pantai Timur*).

### 4.5 Relasi Struktural *Dyadic* (`Pagaruyung ↔ 7 Politi & Darek Inti–Timur`) & Uji Kausalitas Anti-Overclaim (Tabel 5, Fig. 5)

Untuk mencegah penyamaan *patronase epistolari* dengan *kekerabatan biologis*, kami menyusun **matriks bukti *dyadic* lima sumbu** (`data/research/pagaruyung_dyadic_matrix.csv`; 18/18 jangkar verbatim terverifikasi) yang pada **Model 8 (`Opsi B`)** menampilkan **7 politi/koridor luar plus baris ke-8 `Darek Inti & Timur`**, sedangkan **`Jambu Lipo` (`0` hit di seluruh 5 sumbu arsip)** ditempatkan secara terpisah pada catatan **Kontrol Negatif Metodologis** di luar matriks variabel (Tabel 5; Fig. 5).

| Pasangan *Dyadic* (`Pagaruyung ↔ Politi / Koridor`) | S1: Darah / Kawin | S1b: Adopsi / Patronase | S2: Adat & Dewan | S3: Cap & Lembaga | S4: Ekonomi & DAS | S5: *Tambo* (Gejala) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Indrapura (termasuk Anak Sungai)** | `NON_ATTESTED` | `SYMBOLIC_PATRONAGE_ONLY` | `MEDIATED` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `SYMPTOM_ONLY` |
| **2. Sungai Pagu** | `NON_ATTESTED` | `NON_ATTESTED` | `MEDIATED` | `MEDIATED` | `ATTESTED_PRIMARY` | `SYMPTOM_ONLY` |
| **3. Padang (Panglima & 12 Penghulu)** | `MEDIATED` (1 kawin lateral, 1718) | `NON_ATTESTED` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `SYMPTOM_ONLY` |
| **4. Salido, Painan, & Banda Sapuluah** | `NON_ATTESTED` | `NON_ATTESTED` | `ATTESTED_PRIMARY` | `MEDIATED` | `ATTESTED_PRIMARY` | `SYMPTOM_ONLY` |
| **5. Pariaman, Ulakan, Tiku, Barus, & Agam** | `NON_ATTESTED` | `ATTESTED_PRIMARY` (adopsi 1713) | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `SYMPTOM_ONLY` |
| **6. Siguntur Dharmasraya, Sitiung, & Jambi** | `NON_ATTESTED` | `ATTESTED_PRIMARY` (`hun Heere` 1645) | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `SYMPTOM_ONLY` |
| **7. Indragiri, Patapahan, Siak, Batu Bara, Rembau** | `NON_ATTESTED` | `SYMBOLIC_PATRONAGE_ONLY` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `SYMPTOM_ONLY` |
| **8. Darek Inti & Timur (Suruaso · Sungai Tarap · Limo Kaum · Buo · Sumpur Kudus)** | `MEDIATED` | `NON_ATTESTED` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `SYMPTOM_ONLY` |

> **Catatan Kontrol Negatif Metodologis (Di Luar Matriks Variabel):** *Kerajaan Jambu Lipo* (Lubuk Tarok) diuji dengan protokol yang sama sebagai kontrol negatif kalibrasi dan mencatat **`NON_ATTESTED` pada seluruh 5 sumbu arsip (`S1–S4`)** (`0` hit di `~3,86 juta` unit teks) serta **`SYMPTOM_ONLY`** pada `S5` (*tambo*), dan dipisahkan dari matriks agar seluruh 8 baris merepresentasikan koridor yang teratestasi dalam arsip primer.

![Fig. 5. Kekerabatan Horizontal Pesisir vs. Patronase Vertikal & Divergensi Spatial DiD](../journal_figures/fig5_dyadic_kinship_and_causality.png)

*Gambar 5.* (A) Sebaran kekerabatan biologis/perkawinan versus relasi adopsi/patronase/politik pada jalur horizontal pesisir–kaki bukit (`29/34`) dan jalur vertikal Pagaruyung lintas-politi (`1/8`, Fisher exact $p = 0{,}000205$, $\text{OR} = 0{,}0246$). (B) *Spatial Difference-in-Differences* (`1665–1704` vs. `1705–1760`) pada pangsa transisi kendali kelembagaan VOC antara Orbit Barat VOC dan Koridor Otonom Timur ($\text{DiD} = +51{,}2$ pp, 95% bootstrap CI `[+19,1, +81,0]`). Sumber vektor: `docs/journal_figures/fig5_dyadic_kinship_and_causality.svg`.

Empat temuan empiris lahir dari rangkaian uji kausalitas (Fig. 5):
1. **Kekerabatan Horizontal Pesisir vs. Patronase Vertikal (`Uji 4`, Fisher $p = 0{,}000205$, $\text{OR} = 0{,}0246$):** Pada **`n = 42` sisi lintas-politi** (`34` horizontal pesisir–kaki bukit dan `8` vertikal Pagaruyung) dari `89` `kin_edges` setelah mengecualikan relasi internal satu politi, **ikatan biologis/perkawinan terkonsentrasi pada jalur horizontal (`29/34 = 85,3%`**), sedangkan jalur vertikal Pagaruyung didominasi **`7/8` (`87,5%`) relasi fiktif/adopsi/epistolari** (seperti pengangkatan *Radja Jonhan* Ulakan *"als haar Eijgen soon"* oleh *Putri Jamilan*, `NA 8504_0349`, `1713`; sapaan *"myn soon en soons sonen"* ke Indrapura, `DR 1666–1667`; dan sebutan *"hun Heere"* di Sitiung, `1645`) serta hanya **`1/8` (`12,5%`)** aliansi perkawinan lateral (`GM VII` `1718`, setelah VOC meluruskan rumor awal sebagai *"ten deele onwaar bevonden"*).
2. **Hasil *Null* Jujur pada Uji Granger Tahunan & *Confounder* Volume Arsip (`Uji 1`, `1660–1789`, $N = 130$):** Uji-$F$ bergaya Granger resolusi tahunan menolak kausalitas linear naif dari guncangan kelembagaan VOC Westkust terhadap diplomasi Pagaruyung ($F_{\text{fwd}} = 1{,}11$, $p = 0{,}349$) maupun penyelundupan Pantai Timur ($F_{\text{fwd}} = 2{,}00$, $p = 0{,}117$). Sebaliknya, penyelundupan timur berkorelasi kuat dengan volume mentah baris arsip VOC cetak ($r = 0{,}7622$), menunjukkan keharusan mengaudit bias kepadatan arsip sebelum mengklaim pemicu kausal.
3. ***Spatial Difference-in-Differences* Lintas-DAS (`Uji 2`, `1665–1704` vs. `1705–1760`):** Membandingkan pangsa transisi kendali kelembagaan (`DEPOSITION_EXILE`, `RECOGNITIE_FISCAL`, `CRITERIA_SELECTION`, `CONTRACT_RITUAL`) di **Orbit Barat VOC** vs. **Koridor Otonom Timur** menghasilkan divergensi **`+51,2` poin persentase** ($\text{DiD} = +0{,}5123$, 95% bootstrap CI `[+0,1905, +0,8095]`, Fisher pasca-1705 $p = 4{,}7 \times 10^{-5}$; vonis: `MEDIATED_INSTITUTIONAL_ASSOCIATION`, dibatasi oleh pencatatan Padang yang lebih rapat).
4. **Boolean QCA pada `16` Politi Terkurasi (`Uji 3`):** Keberadaan dewan *penghulu* pra-VOC menunjukkan konsistensi *necessity* `1,000` (`10/10` politi *Regen* memiliki dewan adat), sedangkan orbit *recognitie*/benteng VOC mencatat konsistensi *sufficiency* `0,778` pada sampel `16` politi terkurasi `/regen/`.

### 4.6 Lapisan Awal Pra-VOC (`1515–1621`), Sirkuit *Pusaka* Non-VOC, dan Koridor Salido–Sungai Pagu (`1681`)

Memperluas garis dasar empiris ke periode sebelum Perjanjian Painan `1663` (`early_westkust_5sources_model_v2`) melalui enam korpus Eropa awal—Tomé Pires (`1515`), Jean & Raoul Parmentier (`1529`), Henrique Dias (`1561`), Lancaster/Middleton/Best (`1602–1613`), Walter Peyton dalam Kerr Vol. 9 (`1616`), serta Augustin de Beaulieu (`1621`)—menunjukkan ekspansi bertahap suzerinitas Aceh di pantai barat Sumatra, bukan kekuasaan tunggal sejak awal abad ke-16:

1. **Uji Silang Klaim *Surat Emas* `1615` terhadap Saksi Mata Pelabuhan (`1616–1621`):** *Surat Emas* Sultan Iskandar Muda (`1615`) kepada Raja James I mengklaim `7` politi di pantai barat dan lintas Sumatra. Uji silang terhadap saksi mata Inggris dan Prancis (`1616–1621`) bersesuaian secara operasional untuk **`4/7` (`57,1%`)** pelabuhan (*Barus*, *Pasaman*, *Tiku*, dan *Pariaman*), bertolak belakang dengan klaim pada **`2/7` (`28,6%`)** politi yang masih otonom di luar kendali operasional Aceh (*Indrapura* dan *Jambi*), serta menyisakan **`1/7` (`14,3%`, *Salido*)** tanpa atestasi operasional hingga `1621`.
2. **Difusi Utara–Selatan & Pelapisan Kelembagaan (`1515–1667`):** Pelacakan enam pelabuhan pantai barat dari Pires (`1515`) dan Parmentier (`1529`: `19` sebutan *Ticou*, `9` *Indapour*, dan `0` *Aceh* pada narasi primer `1529`) melalui Dias (`1561`) hingga Beaulieu (`1621`: *Padang* sebagai batas taklukan paling selatan Aceh, sedangkan *Indrapura*, *Manimcabo*, dan *Jambi* otonom) menghasilkan gradien utara-ke-selatan positif (Spearman $\rho = +0{,}7143$, exact one-sided permutation $p = 0{,}0681$, $n = 6$ pelabuhan—arah positif yang konsisten dengan ekspansi ke selatan, namun berdaya uji terbatas pada $n = 6$). Narasi karamnya *São Paulo* karya Dias (`1561`, `docs/kisah_kapal_karam_sumatra.txt`) menjembatani celah `1529–1602` dalam tiga hal kunci: (a) menjelaskan kesenyapan arsip Eropa di pesisir luar (*banda de fora*) sebagai *blind spot* jalur pelayaran (*"atégora não é navegada"*, hlm. 84) sembari mencatat aliran `12–15 quintal/tahun` emas *Monancabo* ke Malaka beserta jalur darat `10` hari; (b) merekam pengaruh Aceh pada `1561` di selatan khatulistiwa sebagai *reputasi teror militer* (*"os temem como a próprios demónios"*, hlm. 100, dipakai sebagai gertakan pedagang sagu lokal), bukan aneksasi teritorial; dan (c) mendokumentasikan politi muara *Menencabo–Campar* yang otonom dengan `80` perahu perang (*almadias*), *Xabandar/Xeque*, *Bendara*, serta *Baleus d'El Rei* bersama *principaes* (`hlm. 106–108`). Rangkaian ini merekam lima lapisan kelembagaan: *Three Kings of Menangkabau* & kerajaan pesisir otonom (`1515`), *Chabandaire/Seigneurie* (`1529`), *Xabandar/Bendara/Baleus/Principaes* (`1561`), *Governor + Council of 16 Chiefs* Aceh (`1612–1621`), dan konversi *Regent* VOC (`1663–1667`).
3. **Sirkuit *Pusaka* Non-VOC & Kepemilikan Tambang `1681`:** Triangulasi katalog British Library `EAP117/144/205/352` dan Leiden `KITLV Or. 414/415` menutup kesenjangan saksi Non-VOC untuk `PL-KERINCI` (`EAP117`, `KITLV Or. 414/415`) dan `PL-LIMA_PULUH_KOTA` (`EAP205`), sementara `0` temuan kata kunci `"Jambu Lipo"` pada indeks daring EAP dicatat ketat sebagai hasil negatif indeks katalog (`CATALOG_NEGATIVE_INDEX_RESULT`). Di koridor Salido–Sungai Pagu, buku harian *Thomas de Lima* (`1681`, `132` paragraf; pengutusannya terjangkar dalam `DR 1681`, `19 Juli 1681`, hlm. cetak `425`) mencatat kepemilikan `120` saham tambang (*mijnen*) milik *Gubernur Sri Narra* Salido di Sungai Pagu yang dijual kepada VOC (`P047`), sekaligus mengidentifikasi empat *Hooftregenten* Sungai Pagu (`1681`: *Maharaja Lela*, *Datuak Bandaro*, *Radja Boekit*, dan *Tigo Laras*, `P070–P108`).

![Fig. 6. Ekspansi Aceh di Koridor Westkust Pra-VOC, 1515–1621](../journal_figures/fig_aceh_westkust_1529_1616.png)

*Gambar 6.* Triangulasi enam korpus Eropa awal (`1515–1621`) terhadap klaim *Surat Emas* `1615`, memperlihatkan atestasi operasional utara-ke-selatan (*Barus*, *Pasaman*, *Tiku*, *Pariaman*, *Padang*) dibandingkan politi otonom *Indrapura* dan *Jambi* (`4/7` bersesuaian, `2/7` bertolak belakang, `1/7` tanpa atestasi). Sumber vektor: `docs/journal_figures/fig_aceh_westkust_1529_1616.svg`.

---

## 5. Diskusi, Keterbatasan, dan Signifikansi Metodologis

### 5.1 Dari Pencarian Kata Kunci ke Provenans Komputasional Terkalibrasi

Dengan menanamkan stratifikasi epistemik empat lapis langsung ke dalam skema data dan antarmuka interaktif (*Ranji 3D*, *Graf v2.1.1*, `/regen/`), alur kerja ini memperlihatkan bahwa metode komputasional dapat mempertajam skeptisisme arsip tradisional. Empat pelajaran metodologis berikut merupakan **kerangka analitis yang dapat dialihkan**, menunggu validasi empiris pada korpus non-Sumatra:
1. **Selalu lakukan normalisasi lintas-residensi** melalui $A(e)$ agar optik satu pos tidak disamakan dengan absennya politi pedalaman.
2. **Jangan pernah mengklaim kesenyapan arsip tanpa kalibrasi *error* HTR/OCR** melalui batas $P(0 \mid k)$ pada *ground truth* PAGE-XML.
3. **Pisahkan hit leksikal dari entitas prosopografis** dengan aturan *Cannot-Link* keras agar *Siguntur Pesisir* tidak menutupi *Siguntur Dharmasraya* dan *Soutan di Jamboe* tidak disangka *Jambu Lipo*.
4. **Perlakukan tradisi pribumi (*tambo*) secara simetris sebagai gejala historis** di lapisan `TAMBO_SEBAGAI_GEJALA` agar terhindar dari positivisme arsip kolonial maupun anakronisme silsilah.

### 5.2 Keterbatasan Eksplisit dan Gerbang Empiris Berikutnya

1. **Pengesahan Akhir Paleografer Manusia (Gerbang Gelombang 3):** Ke-12 folio prioritas HTR telah melalui pemeriksaan visual awal (`SCAN_VERIFIED_PENDING_HUMAN_SIGNOFF`, menghasilkan 10 koreksi konkret seperti `niet` $\to$ `met` pada `NA 8450_0087` dan `radja Stam` $\to$ `radja Itam` pada `NA 8485_0191`), namun tetap menunggu penandatanganan akhir paleografer sebelum dipromosikan ke status tersahkan penuh.
2. **Batas Kronologis Rilisan HTR OBP Zenodo (`1681–1780`):** Pola pra-1681 bertumpu pada korpus cetak `DR`/`GM`/`CD` dan `GLOBALISE v2` (`inv. 1155` tahun `1645`), sedangkan pasca-1780 dijembatani oleh `9` sumber lokal EIC Fort Marlborough & Netscher (`57.593` baris) serta `GLOBALISE v2` (`inv. 8303, 3583, 3908`).
3. **Ajudikasi Prosopografi Wasiat (`Oost-Indische Testamenten`):** Ekstraktor Tahap B lintas `51` ZIP (`53.370` hlm.) mengekstrak `576` halaman terhubung Sumatra, `36` kandidat tautan pejabat VOC (`CANDIDATE_PROSOPOGRAPHIC_MATCH`), `31` klausul manumisi, dan `42` individu Sumatra merdeka maupun terperbudak, yang masih memerlukan ajudikasi manual penuh.

---

## 6. Ketersediaan Data, Arsitektur Perangkat Lunak, & Reproduksibilitas

Seluruh tabel, figur, bundel aplikasi, dan tes verifikasi dapat direproduksi secara deterministik dari repositori ini (`Model 5: all_checks_passed = True`, `missing_refs = 0`, `ranji_confirmed_leaks = 0`, **`88/88` tes otomatis inti lulus**: `84` tes unit/kontrak Python pada `12` modul inti + `4` tes kontrak Rust bundler).

---

## Daftar Pustaka

- Abramitzky, R., Boustan, L., Eriksson, K., Feigenbaum, J., & Pérez, S. (2021). Automated linking of historical data. *Journal of Economic Literature*, *59*(3), 865–918. https://doi.org/10.1257/jel.20201599
- Amran, R. (1981). *Sumatera Barat hingga Plakat Panjang*. Sinar Harapan.
- Andaya, B. W. (1993). *To live as brothers: Southeast Sumatra in the seventeenth and eighteenth centuries*. University of Hawai'i Press.
- de Beaulieu, A. (1744). Memoirs of Admiral Beaulieu's voyage to the East Indies (1619–1622). Dalam J. Harris (Ed.), *Navigantium atque Itinerantium Bibliotheca* (Vol. 1). T. Woodward et al.
- Borrini, O. M., Papadopoulou, C., & Blanke, T. (2026). Countering silences in the EHRI collection: A graph neural network approach for archival justice. *International Journal of Digital Humanities*, *8*, 389–414. https://doi.org/10.1007/s42803-026-00134-y
- Colenbrander, H. T., van der Chijs, J. A., de Haan, F., et al. (Eds.). (1887–1931). *Dagh-Register gehouden int Casteel Batavia, 1624–1682* (29 vols.). Landsdrukkerij / Martinus Nijhoff.
- Coolhaas, W. Ph., van Goor, J., Schooneveld-Oosterling, J. E., & s'Jacob, H. K. (Eds.). (1960–2007). *Generale Missiven van Gouverneurs-Generaal en Raden aan Heren XVII der Verenigde Oostindische Compagnie* (Vols. 1–14). Martinus Nijhoff.
- Dias, H. (1735). Relação da viagem e naufrágio da nao S. Paulo que foi para a Índia no anno de 1560. Dalam B. Gomes de Brito (Ed.), *História Trágico-Marítima* (Vol. 1; kisah asli 1561). Officina da Congregação do Oratório.
- Dobbin, C. (1983). *Islamic revivalism in a changing peasant economy: Central Sumatra, 1784–1847*. Curzon Press.
- Drakard, J. (1999). *A kingdom of words: Language and power in Sumatra*. Oxford University Press.
- Fellegi, I. P., & Sunter, A. B. (1969). A theory for record linkage. *Journal of the American Statistical Association*, *64*(328), 1183–1210.
- Gallop, A. T. (2015). Royal Minangkabau seals: Disseminating authority in Malay borderlands. *Indonesia and the Malay World*, *43*(126), 270–297. https://doi.org/10.1080/13639811.2014.957572
- Heeres, J. E., & Stapel, F. W. (Eds.). (1907–1955). *Corpus Diplomaticum Neerlando-Indicum* (Vols. 2–6). *Bijdragen tot de Taal-, Land- en Volkenkunde*.
- Kato, T. (1982). *Matriliny and migration: Evolving Minangkabau traditions in Indonesia*. Cornell University Press.
- Kerr, R. (Ed.). (1813). *A general history and collection of voyages and travels* (Vol. 9). William Blackwood.
- Kestemont, M., Karsdorp, F., de Bruijn, E., Driscoll, M., Kapitan, K. A., Ó Macháin, P., Sawyer, D., Sleiderink, R., & Chao, A. (2022). Forgotten books: The application of unseen species models to the survival of culture. *Science*, *375*(6582), 765–769. https://doi.org/10.1126/science.abl7655
- Koolen, M., van Gorp, J., & van Ossenbruggen, J. (2020). Toward a model for digital tool criticism: Reflection as integrative practice. *Digital Scholarship in the Humanities*, *34*(2), 368–385.
- Luthra, M., Todorov, K., Jeurgens, C., & Colavizza, G. (2024). Unsilencing colonial archives via automated entity recognition. *Journal of Documentation*, *80*(5), 1080–1105. https://doi.org/10.1108/JD-02-2022-0038
- Markham, C. R. (Ed.). (1877). *The voyages of Sir James Lancaster, Kt., to the East Indies*. Hakluyt Society.
- Marsden, W. (1811). *The history of Sumatra* (3rd ed.; terbit pertama 1783). J. McCreery.
- Parmentier, J., & Parmentier, R. (1883). *Le discours de la navigation de Jean et Raoul Parmentier de Dieppe: Voyage à Sumatra en 1529* (C. Schefer, Ed.). Ernest Leroux.
- Pepping, K. W. (2024). Reflections on encoding languages in historical data: Working with the multilingual dimension of the Dutch East India Company archives. *Journal of Open Humanities Data*, *10*, Article 29, 1–10. https://doi.org/10.5334/johd.176
- Petram, L., Koolen, M., Wevers, M., & van Lottum, J. (2024). Charting lives and careers: Enriched data about the Dutch East India Company's eighteenth-century European workforce. *Journal of Open Humanities Data*, *10*, Article 44, 1–17. https://doi.org/10.5334/johd.210
- Pires, T. (1944). *The Suma Oriental of Tomé Pires* (A. Cortesão, Ed.; naskah asli ca. 1515). Hakluyt Society.
- Putnam, L. (2016). The transnational and the text-searchable: Digitized sources and the shadows they cast. *American Historical Review*, *121*(2), 377–402.
- Stoler, A. L. (2009). *Along the archival grain: Epistemic anxieties and colonial common sense*. Princeton University Press.
- Trouillot, M.-R. (1995). *Silencing the past: Power and the production of history*. Beacon Press.
- van der Chijs, J. A. (Ed.). (1885–1900). *Nederlandsch-Indisch Plakaatboek, 1602–1811* (Vols. 1–17). Landsdrukkerij.
- Veevers, D. (2021). Building borders in a borderless land: English colonialism and the *alam Minangkabau* of Sumatra, 1680–1730. *Journal of the British Academy*, *9*(s4), 58–89. https://doi.org/10.5871/jba/009s4.058
- Westenenk, L. C. (1915/1918). *De Minangkabausche Nagari*. Visser & Co.
