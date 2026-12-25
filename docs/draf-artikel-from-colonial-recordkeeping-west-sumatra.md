# From Colonial Recordkeeping to Computational Evidence: Provenance, Parallel Witnesses, and Archival Silences in the VOC Records of West Sumatra

## Pelacakan Asal-Usul Penguasa Pantai Barat Sumatra dan Kemunculan Pagaruyung (1600–1784) — Draf Kerja Naratif-Deskriptif

> **Catatan Ruang Lingkup:** Dokumen ini merupakan **draf awal** (*working draft*, tanpa abstrak) yang berdiri terpisah dari tesis akuntansi *Calculative Enclosure Tambang Emas Salido*. Seluruh kutipan sumber primer, korpus cetak, naskah adat, serta literatur *Digital Humanities* dicantumkan beserta lokatornya, dan berkas HTR mesin yang belum diperiksa pada citra asli Nationaal Archief ditandai eksplisit sebagai **`HTR_UNCHECKED`**.

---

## 1. Pendahuluan: Membaca Ulang Penguasa Pantai Barat Sumatra dari Arsip Kolonial ke Bukti Komputasional

Sejarah politik Pantai Barat Sumatra (*Pasisia*) abad ke-17 hingga ke-18 sering dibaca melalui satu lensa yang tampak rapi: bahwa seluruh bandar pesisir dari Singkil di utara hingga Silebar di selatan merupakan wilayah *rantau* yang tunduk di bawah otoritas terpusat Kerajaan Pagaruyung di pedalaman (*Darek*). Ketika catatan harian (*Dagh-Register*), surat-menyurat gubernur jenderal (*Generale Missiven*), himpunan kontrak (*Corpus Diplomaticum*), dan ribuan halaman transkripsi *Handwritten Text Recognition* (HTR) *Vereenigde Oostindische Compagnie* (VOC) dibaca berdampingan dengan korespondensi *East India Company* (EIC) serta naskah adat Minangkabau, gambaran yang muncul jauh lebih retak, berlapis, dan polisentris.

Arsip VOC bukanlah jendela bening ke masa lalu; ia adalah produk pembukuan dagang dan tata kelola kolonial yang mencatat gelar penguasa lokal demi kepentingan kontrak lada, monopoli emas, dan pengendalian pelabuhan. Sebaliknya, naskah *tambo* yang disalin ulang pada abad ke-19 dan ke-20 merekam ingatan adat serta legitimasi politik di zamannya sendiri. Untuk menjembatani kedua kutub tersebut tanpa terjebak pada klaim sepihak, draf ini menelusuri empat pertanyaan mendasar secara naratif-deskriptif:

1. **Kapan nama *Pagaruyung* muncul dalam rekaman sezaman abad ke-17, dan melalui jalur geografis mana toponim itu masuk ke arsip VOC?**
2. **Siapakah sosok yang disebut VOC sebagai "Kaisar Minangkabau" (*Keyser van Manincabo*) di balik krisis suksesi 1674–1680?**
3. **Bagaimana sistem pemerintahannya bekerja antara pusat pedalaman, dewan penghulu kota dagang, dan otonomi *nagari*?**
4. **Seberapa luas jaringan kuasanya di lapangan, dan dari mana asal-usul batas wilayah *"dari Baros hingga Silebar"*?**

---

## 2. Metode Sejarah dan Kerangka Bukti Komputasional (*Provenance, Parallel Witnesses, and Archival Silences*)

Penulisan sejarah dalam draf ini memadukan empat langkah klasik metode sejarah—**heuristik** (pengumpulan jejak primer dan sekunder), **kritik ekstern dan intern** (uji keaslian dokumen, tanggal, juru tulis, serta kepentingan penulis), **interpretasi** (penafsiran hubungan antarfakta tanpa melompat melampaui daya bukti), dan **historiografi** (penyajian naratif-deskriptif)—dengan disiplin *Digital Humanities* (DH) yang dikembangkan dalam proyek **Graf Wilayah–Aktor–Bukti v2** (`48` tempat kanonik, `759` simpul, `1.574` sisi aktif).

Lima rujukan metodologis *Digital Humanities* dari folder `docs/DH/` menopang arsitektur bukti kajian ini:

* **Silensi Indeks Kolonial dan Tipologi Entitas (Luthra, Todorov, Jeurgens, & Colavizza, 2022):** Dalam evaluasi 68.429 anotasi atas 2.193 halaman unik testamen VOC abad ke-17–18 di ANRI Jakarta dan Nationaal Archief Belanda (CER HTR 5,3%–7,3%), Luthra dkk. menunjukkan bahwa indeks resmi kolonial cenderung mencatat laki-laki Eropa dan membungkam aktor lokal maupun perempuan, sementara model *neural* mengalami penurunan presisi drastis pada kategori khusus seperti *Organization beneficiary* (F1 *strict* 0,13 untuk CRF dan 0 untuk BERTje). Karena itu, pelacakan gelar dan nama penguasa *Pasisia* tidak diserahkan kepada ekstraksi otomatis semata, melainkan melalui pembacaan dekat (*close reading*) dan tipologi gelar adat yang eksplisit.
* **Pemisahan Asal Arsip dan Deteksi Anomali Grafik (Borrini, Papadopoulou, & Blanke, 2026):** Studi jaringan arsip EHRI (38.000 simpul dan ~200.000 sisi) memperlihatkan bahwa pencarian tematis berskala besar (*High Semantic Recall*) dapat menurunkan presisi pemulihan asal arsip (*provenance V-measure* turun dari 0,634 menjadi 0,421) serta mencampur artefak pemodelan dengan pembungkaman historis nyata. Untuk mencegah distorsi tersebut, **Graf v2** memisahkan secara ketat **`identity_status`** (keberadaan figur historis) dari **`relation_status`** (relasi dalam korpus), sehingga kesamaan gelar seperti *Sri Nara* atau *Radja d'Ilier* di dua pelabuhan berbeda tidak pernah disatukan menjadi satu tokoh tanpa saksi paralel langsung.
* **Bias Pengelompokan Ontologi dan Ketiadaan Pengenal Unik (Pyzyk, Curto Pelle, Stahl, & Mordechai, 2026; Tanasescu & O'Connor, 2026):** Kasus proyek FLAME (2 juta koin) dan analisis jaringan terjemahan Liguori (450 penerbit, 30.497 sisi) mengingatkan bahwa penggabungan kategori historis yang berbeda ke satu induk ontologi dan proyeksi graf tanpa arah waktu (*undirected projection*) mengaburkan arah kausalitas. Dalam korpus Sumatra Barat, setiap entri diikat ke tempat kanonik dan rentang tahun tertentu, serta varian ejaan (*Peinen/Pienen/Peinang/Peynang* → `PL-PAINAN`) baru disatukan setelah pemeriksaan konteks lokus.
* **Keterbatasan HTR pada Angka dan Nama Diri (Frossard, Theurel, Al-Kendi, & Gechter, 2026; Petram, Koolen, Wevers, & van Lottum, 2024):** Model pengenalan tulisan tangan tetap rentan salah membaca angka tahun dan nama diri (*hallucinated completions*). Mengikuti standar proyek GLOBALISE (Petram dkk., 2024) dan prinsip *human-in-the-loop verification* (Artamonov dkk., 2026), seluruh kutipan dari `2.012` bundel ZIP HTR lokal (`NA 1.04.02 inv. 7527–9540`) yang belum dicocokkan dengan citra pindaian asli diberi label **`HTR_UNCHECKED`**, terpisah dari korpus cetak (`DR`, `GM`, `CD`, `BL IOR`) dan berkas yang sudah diperiksa citranya (`HTR_DIVERIFIKASI_PENELITI`).
* **Dekonstruksi Kategori Kolonial dan Tata Kelola Etis (Husemann, Kailitz, & Meinecke, 2026; Carroll dkk., 2020):** Sebagaimana Husemann dkk. menunjukkan bahwa label makro menyembunyikan praktik kolonial sub-nasional, istilah *"Kaisar Minangkabau"*, *"Stadhouder"*, maupun *"Maleyers"* dalam arsip VOC diperlakukan sebagai kategori administratif kolonial—bukan cermin langsung struktur sosial Minangkabau—dan disajikan dengan prinsip transparansi *provenance* (CARE & FAIR).

---

## 3. Kapan Nama *Pagaruyung* Muncul dalam Rekaman Sezaman?

Jika tradisi historiografi belakangan sering memproyeksikan nama Kerajaan Pagaruyung jauh ke belakang sebagai penguasa tunggal seluruh Sumatra Tengah sejak abad ke-14, penyisiran kronologis sumber primer memperlihatkan kemunculan toponim **Pagaruyung** (*Pagaroyongh*, *Pagger Oedjong*, *Paggar Oejong*) berlangsung secara bertahap dalam **lima lapisan waktu**:

1. **Abad ke-14 (Prasasti Adityawarman):** Rekaman prasasti di dataran tinggi Sumatra Barat menyebut nama kerajaan ***Malayupura***, belum memunculkan toponim *Pagaruyung*.
2. **Tahun `1512–1632` (Sumber Portugis dan VOC Awal):** Catatan pelaut Portugis maupun laporan awal VOC secara konsisten memakai nama kolektif ***Monancabo / Manincabo*** tanpa menyebut nama *Pagaruyung*.
3. **Tahun `1641–1685` (Kemunculan Perdana via Koridor Rantau Timur):** Dalam korpus cetak VOC yang diperiksa, penyebutan eksplisit *Pagaruyung* justru hadir pertama kali bukan dari Pantai Barat, melainkan melalui **koridor Sungai-Sungai Rantau Timur**:
   * Pada **10 Mei 1641**, *Dagh-Register Casteel Batavia* (`DR1640–1641`, L15096–15115) mencatat pengakuan kuasa di Inderagiri sebagai **`Soltan Pagaroyongh`**, bekas vasal dari almarhum Kaisar Minangkabau yang tua (*"vassael geweest zynde van den ouden overleden Keyser van Manincabo"*), yang setelah wafatnya Kaisar lama itu kerajaannya terbelah dua.
   * Pada **17 Mei 1663** (`NA 1.04.02 inv. 7612_0404`, `HTR_UNCHECKED`), surat dari hulu Jambi menyebut **`Radja Pagger Oedjong`**.
   * Pada **1683–1685**, berkas Malaka dan Siak (`NA 1.04.02 inv. 8589_0076, 0080, 0103` dan `inv. 8064_0024, 0065, 0178, 0275`, `HTR_UNCHECKED`) merekam duta **`Coning van paggar Oejong`** serta misi *Thomas Dias* ke pedalaman—di mana pada `8064_0178`, *Panglima Radja* menegaskan bahwa Thomas Dias sesungguhnya hanya mencapai Kuantan.
4. **Tahun `1686–1687` (Kemunculan Episodik di Pantai Barat):** Selama perjanjian-perjanjian awal *Corpus Diplomaticum II–III* (`1660–1685`) di Pantai Barat, nama *Pagaruyung* tidak muncul. Toponim tersebut baru muncul secara episodik sebanyak **7 kali** di Pantai Barat pada krisis benturan EIC dan VOC tahun `1686–1687` (misalnya `NA 8491_0295, 0297, 0298, 0323` dan `8492_0194`, `HTR_UNCHECKED`), lalu kembali **nol kemunculan** pada rentang `1688–1692` dalam berkas cetak yang diaudit.
5. **Tahun `1702–1730-an` (Konsolidasi Nama Keraton):** Memasuki awal abad ke-18, nama Pagaruyung hadir lebih tetap sebagai pusat rujukan simbolik dalam bundel `NA 8368` (`1702`), `8497–8498` (`1704–1705`), `8501` (`1710`), `8504` (`1713`), serta *Generale Missiven* jilid VII.

Pola lima lapis ini menunjukkan bahwa kemunculan nama *Pagaruyung* dalam arsip tidak serentak: ia terlebih dahulu terdengar oleh VOC dari jaringan sungai pantai timur (Inderagiri–Jambi–Siak/Kuantan) sebelum dipanggil ke panggung diplomasi Pantai Barat di tengah persaingan dagang VOC melawan Inggris.

---

## 4. Siapakah "Kaisar Minangkabau" (`Keyser van Manincabo`) Itu?

Salah satu teka-teki terbesar historiografi Sumatra Barat terletak pada identitas *"Kaisar Minangkabau"* yang wafat tanpa penerus tunggal pada akhir abad ke-17. Penjelajah dan naturalis Amerika Albert S. Bickmore (`1868: 470`, [travelsineastind00bick.md](travelsineastind00bick.md)), mengutip sejarawan Inggris William Marsden (`1811: 335`, [TheHistoryofSumatra.md](TheHistoryofSumatra.md)), menuliskan bahwa sekitar tahun **1680** penguasa Minangkabau bernama **Sultan Alif** wafat tanpa meninggalkan penerus, sehingga kerajaan terpecah dan memicu pertentangan berkepanjangan antara Saruaso dan Sungai Tarab.

Namun, ketika kesaksian retrospektif abad ke-19 itu diuji silang terhadap **arsip sezaman VOC tahun 1674–1680**, muncul tiga temuan penting:

1. **Kematian `Sultan Agmetchia` pada 17 November 1674:** Dalam surat resmi Batavia kepada *Heeren XVII*, penguasa pedalaman yang wafat sebelum 1680 bukanlah tokoh bernama "Sultan Alif" tahun 1680, melainkan **`Paducca Siry Sultan Agmetchia`** yang mangkat pada **`17 November 1674`** (*Generale Missiven* III: 943–944; ditegaskan kembali dalam *Nader Verbond* tanggal `24 Agustus 1680`, `DR1680` L41436–41438). Wafatnya *Agmetchia* memecah elite pedalaman ke dalam dua faksi: kubu **`de buytenkant`** (anak/anak angkat yang mengklaim takhta) melawan kubu **`de binnenkant`** (kemenakan berdasarkan adat matrilineal), sementara empat pembesar utama (*`4 hoofdbandhares`*) mengalami kebuntuan (`GM IV`: 65–66).
2. **Teka-teki Kata *"Alif"* dan Hipotesis Filologis:** Penyisiran kata **`Alif`** di seluruh *Dagh-Register* `1670–1680` dan *Corpus Diplomaticum III* menemukan **7 kemunculan**, dan **ketujuhnya** bukan merujuk kepada nama pribadi seorang raja, melainkan pada **penanggalan tahun pertama siklus windu delapan tahun dalam kalender Hijriah (`'t jaar Alif`, bertepatan dengan `1089–1091 H` / `1678–1680 M`)**. Dengan demikian, ingatan Marsden (`1811`) mengenai "wafatnya Sultan Alif pada 1680" berpeluang merupakan **sintesis ingatan lintas generasi** (*hipotesis filologis*, bukan kesimpulan final) antara wafatnya *Agmetchia* (`1674`), penanggalan surat-surat `'t jaar Alif` (`1678–1680`), dan gelar *Khalifatullah* yang dipakai pengklaim takhta pada 1679.
3. **Dua Kutub Pengklaim Gelar `Keyser` (`1679` vs `1686`):** Pada tahun **1679**, figur bernama **`Zulthan Califatoela`** (*DR1679* L14732–14761, `25 Januari` & `5 Juni 1679`) mengirim dua utusan melalui Jambi ke Batavia untuk menagih uang tahunan wilayah *Baros hingga Silebar*. Audit komandan Padang Melchior Hurdt mengungkap bahwa basis geografis *Zulthan Califatoela* berada di pegunungan ***Sigentang Panggiringan / Battingh Karry*** di hulu Batang Hari—sejajar dengan analisis Kathirithamby-Wells (`1970`) tentang gerakan keagamaan *Ahmad Shah ibn Iskandar*—dan tuntutan uang tahunannya ditolak oleh Batavia. Sebaliknya, pada tahun **1686**, faksi pesisir *Banda Sapuluah* di Batang Kapas bersama EIC justru merekrut dua utusan kecil dari **`Limo Kaum`** (*`Radjas Duachelas: cegam gam & celikan`*, disebut *"het tegen wigt hout van minancabou"*, `NA 8492_0068` L19–37, `HTR_DIVERIFIKASI_PENELITI`)—padahal *Limo Kaum* berasal dari kelarasan *Bodi Caniago* yang secara adat menolak kekuasaan raja tunggal!

Dengan kata lain, di balik sebutan tunggal *"Kaisar Minangkabau"* dalam buku catatan VOC, berdiri beberapa tokoh dan faksi yang saling bersaing: trah istana yang terbelah pasca-wafatnya *Agmetchia* (`1674`), pengklaim religius-kosmologis dari hulu Batang Hari (`Zulthan Califatoela`, `1679`), serta utusan *Limo Kaum* yang dimobilisasi dari pesisir (`1686`).

---

## 5. Bagaimana Sistem Pemerintahannya?

Mengikuti kajian klasik Jane Drakard (`1999`, *A Kingdom of Words*), otoritas raja Minangkabau di pedalaman tidak bekerja melalui tentara tetap atau birokrasi pajak, melainkan melalui **sirkulasi kata-kata, surat perintah (*bevelbrieven*), regalia, dan cap kerajaan (*chiap*)** (`DR1679` L1797–1865; `GM IV` L33960–33986). Namun, pembacaan mikro atas arsip VOC di Pantai Barat memperlihatkan bahwa daya ikat surat-surat istana tersebut **tidak bersifat otomatis dan selalu diuji oleh dewan penguasa pesisir**.

Pada tanggal **20–24 Agustus 1680** (`DR1680` L41434–41830), para *landregenten* di Padang menerima surat dari *Coninck Inderma* di pedalaman. Alih-alih tunduk tanpa syarat, para pembesar Padang terlebih dahulu memeriksa **bahan, bentuk, dan cap surat tersebut (`"materie, forme ende chiap"`)**, menolaknya dari penerimaan upacara resmi, dan merumuskan hubungan mereka hanya sebagai *somba* (penghormatan) tahunan yang bersyarat—dan dapat dicabut apabila mereka diganggu oleh surat perintah palsu (*`valsche bevelbrieven`*). Dua dekade kemudian, kesaksian arsip `25 September 1702` (`NA 1.04.02 inv. 8368_0420–0450`, `HTR_UNCHECKED`) menunjukkan **`Touan Kali Machamedsa` dan para penghulu `Padang Ganting`** membongkar surat palsu serta merumuskan doktrin kesetaraan kuasa (**`een gelijck gesag`**) antara raja di darat dan Panglima di pesisir.

Di tingkat kota dagang dan *nagari*, pemerintahan tidak dipegang oleh satu orang penguasa tunggal, melainkan oleh **dewan kolektif**. Contoh paling gamblang terlihat dalam akta kontrak Padang tanggal **19 Juni 1698** (`CD IV DXCVII`, L6305–6314): dalam satu pertemuan yang sama, lima pemegang jabatan adat-politik menandatangani perjanjian secara terpisah dan bersamaan, yakni **`Panglima-radja`**, **`Dato Bandhara Padang`**, **`Radja d'Ilier`**, **`Radja de Padang`**, dan **`Radja Darat`**. Fakta ini sejalan dengan naskah *Undang-Undang Adat Lembaga Minangkabau* ([UndangAdatLembagaMinang.md](UndangAdatLembagaMinang.md), L4568–4571, L4600–4602) yang memisahkan kedudukan *Tuanku Panglimo Raja di Hilir* (suku *Jambak*) dari *Panglima Rang Kayo Kecil*, serta selaras dengan catatan L. C. Westenenk (`1918`, [westenenk_nagari.md](westenenk_nagari.md)) dan Darwis Thaib (`1965: 121`, [darwis-thaib-seluk-beluk-adat-minangkabau-1965-h112-121.md](darwis-thaib-seluk-beluk-adat-minangkabau-1965-h112-121.md)) bahwa tiap *nagari* berdiri sendiri (*zelfstandig*) di bawah penghulu-penghulu sukunya tanpa atasan tetap, sebagaimana terangkum dalam *kato pusako*: **`"Berdiri Radjo, sekato Alam"`**.

Dalam bundel arsip VOC awal abad ke-18 (`HTR_UNCHECKED`), struktur dewan berbasis suku (*soekoe*) ini juga terekam langsung di pesisir:
* **`NA 8501_0185` (`1710`):** Surat *Radja Aijeradja* dari Air Haji menyebut **`de panghoeloes van pain tiga iboe ende panghoeloes van ampatsoekoe`** (*Panghulu Tiga Ibu* dan *Panghulu Ampat Soekoe*).
* **`NA 8502_0306` (`10 Oktober 1711`):** Surat *Jang Dipertuan Radja Palangit* kepada *Opperhooft* Nicolaas de Groot di Pulau Cingkuk menyebut **`de stammen Sicoembang Jangampat`** (*Suku Sikumbang Nan Ampek*).
* **`NA 8504_0126` (`22 Maret 1713`):** Korespondensi dari Air Haji mencatat aliansi **`radja aijerhadja nevens soekoe Jangampat, en pam Jangtiga Jboe`**, bersama sembilan penghulu Punggasan dan lima penghulu Sungai Tunu.
* **`NA 8504_0223` (`24 April 1713`):** Laporan dari Baros mencatat perpindahan **`magat soekoe`** (*Suku Magek*) di bawah dinamika *Radja Manoewarsah*.

---

## 6. Seberapa Luas Jaringan Kuasanya? Empat Zona Polisentris dan Fiksi Hukum *Stadhouder*

Jika jaringan kuasa Pantai Barat Sumatra tidak membentuk satu piramida tunggal di bawah Pagaruyung, bagaimana peta politik riilnya sepanjang tahun `1600–1784`? Pemetaan korpus pada **Graf v2** (`48` tempat kanonik) menampakkan **empat zona polisentris** dengan logika kuasa yang berbeda-beda:

1. **Zona Pasisia Utara (`Singkil – Baros – Natal – Air Bangis – Pasaman – Tiku – Pariaman – Ulakan` & Pulau Nias):** Sebelum Traktat Painan `1663`, pelabuhan-pelabuhan utara berada di bawah panglima wakil Kesultanan Aceh (seperti *Sirij Paducca Maradja* di Tiku, `1660`, `CD II`). Di Singkil dan Baros, otoritas dipegang oleh dewan lokal (*Regenten & Penghulu Singkil* `1672–1707`, serta dualisme *Radia d'Ilhier / Mage Radia* dan *Radia d'Houlou* di Baros, `CD III DXXXII`, `18 Okt 1690`), bukan wakil Pagaruyung. Sementara itu, Pulau Nias terikat langsung melalui kontrak proteksi `1668–1669` serta **7 traktat ekspedisi *Vaandrig* Joannes Sas (`Jan–Mei 1693`, `CD IV DIL–DLVI`, hlm. 13–54)** dengan *Radja Sillibo*, *Goenoeng Sitoli*, dan desa-desa *Kleyn Gido* untuk perdagangan budak dan ekstradisi pelarian. Di koridor Pariaman–Tiku–Ulakan, intervensi pedalaman baru terasa tajam saat krisis `1674–1676` ketika *Bandhara Panjangh* dari **Batipuah** dan *Bandara Pouty* dari **Sungai Tarab** mengirim pasukan ke Ulakan dan memungut emas dari Pariaman (`GM IV`: 65–66, `23 Nov 1676`).
2. **Zona Pasisia Tengah (`Padang – Pauh – Koto Tangah`):** Di sekitar muara Padang, VOC berhadapan langsung dengan koalisi bersenjata dari perbukitan Pauh dan Koto Tangah (*Radja Poeti* `1680`, `10 Utusan Koto Tangah` `1682`, `Radja Pera & 14 Penghulu Pauh` `1716`, pemberontakan `Abdul Jalil` `1740–1741` yang merujuk ke *Sungai Tarab*, hingga `Panglima Jelel` `1782`), sementara di kota dagang Padang sendiri kekuasaan terbagi dalam lima jabatan dewan kolektif (`1698`).
3. **Zona Tujuh Paksi Pesisir Selatan (`Tarusan – Bayang – Salido – Painan – Banda Sapuluah – Air Haji – Indrapura`):** Pesisir selatan terpecah ke dalam tujuh paksi yang saling bersaing. Di **Painan**, **`Radja Carbou`** berdiri sebagai tuan tanah merdeka (**`vryheer en wettig ervbesitter`**, `CD III CDXLVII`, `10 Mar 1681`) di luar trah Indrapura; di **Salido**, **`Panglima Sri Nara`** yang berasal dari *Sungai Pagu* (*"een dienaer van Radja Zongipago"*, `DR1673` L8420–8438) memegang jabatan *Gouverneur* bentukan VOC yang bersifat bersyarat (*"by onderstelling, en niet absoluijt"*, `NA 8496_0224`); di **Banda Sapuluah**, struktur *4 Suku* (*Maleyo, Tigalares, Panny, Campey*, `CD III CDXCVIII`, `24 Jun 1687`) serta dewan *Salido* (`4` dari *Sungai Pagu* + `4` dari *XIII Kota*, `Vogel` L23660) berakar pada **jaringan adat Sungai Pagu dan XIII Kota**, bukan istana Pagaruyung. Di selatan, Kesultanan **Indrapura** (*Keyser Mametchia*, *Radja Adil*, *Radja Parampoan*) berhadapan dengan otonomi *proatin* Manjuto dan dalam salinan [TAMBO INDERAPURA_2023.pdf](TAMBO%20INDERAPURA_2023.pdf) (L230–238) menolak status *sapiah balahan* dari Pagaruyung—sementara penyaringan `2.012` ZIP HTR mencatat **`0` kemunculan istilah *Basa Ampek Balai / Makhdum*** di selatan (toponim sezaman adalah **`Tiga Loeras / Tappang`**, `NA 8495_0262`, `8551_0544`).
4. **Zona Darek & Rantau Timur (`Suruaso – Sungai Tarab – Batipuah – Limo Kaum – Padang Ganting – Pagaruyung – Inderagiri – Jambi – Kuantan`):** Wilayah inti pedalaman terbagi ke dalam beberapa pusat adat (antara kelarasan *Koto Piliang* di Sungai Tarab–Suruaso dan *Bodi Caniago* di Limo Kaum) yang terhubung lebih awal dalam catatan VOC dengan jaringan sungai timur (`Inderagiri 1641`, `Jambi 1663`, `Siak–Kuantan 1683–1685`).

Lantas, jika kuasa riil di Pantai Barat terpecah ke empat zona di atas, **mengapa klaim teritorial tunggal *"dari Baros hingga Silebar"* (`van Baros af, tot Sillebaar toe`) terus berulang dari `Zulthan Califatoela` (`1679`), `Limo Kaum–EIC` (`1686`), hingga kontrak `VOC` (`1687`)?**

Jawabannya tersimpan dalam catatan editorial J. E. Heeres pada *Corpus Diplomaticum II* (L16910–16913): wilayah *"dari Baros hingga Silebar"* itu **bukan batas administratif kuno Kerajaan Pagaruyung, melainkan fiksi hukum `Stadhouder` (*stedehouder*) yang diciptakan VOC pada `1663–1667`** untuk menggantikan kedaulatan Aceh dan menyatukan puluhan *nagari* pantai di bawah satu payung kontrak atas nama Raja Minangkabau melalui Panglima VOC di Padang. Begitu kerangka hukum *"Baros hingga Silebar"* itu terlanjur dilembagakan oleh VOC, skema tersebut **berbalik dimanfaatkan (*banting-balik*) oleh faksi pesisir dan EIC**: pada krisis Batang Kapas (`12 April 1686`, `NA 8491_0323`; `BL IOR G/35/198`), koalisi *Banda Sapuluah–Limo Kaum–EIC* menggunakan hak nama "Minangkabau" atas jalur Baros–Silebar untuk membatalkan monopoli VOC dan mengundang Inggris mendirikan benteng di Bengkulu (*York Fort*).

---

## 7. Silensi Arsip, Keterbatasan Bukti, dan Daftar Pustaka

Sebagai draf penelitian yang menjaga pagar kehati-hatian bukti (*zero-overclaim*), tiga keterbatasan arsip perlu dicatat secara terbuka:
1. **Celah Arsip Pra-1681 (`inv. < 7527`):** Seluruh `2.012` berkas ZIP HTR lokal di disk baru dimulai dari `inv.nr. 7527`, sehingga bundel surat asli tahun `1660–1680` (termasuk naskah Melayu/Jawi di balik ringkasan *Dagh-Register* 1679 dan *Generale Missiven* III–IV mengenai `Sultan Agmetchia` dan `Zulthan Califatoela`) memerlukan konsultasi langsung di Nationaal Archief Den Haag atau ANRI Jakarta.
2. **Berkas `HTR_UNCHECKED`:** Rujukan `NA 8368` (`1702`), `8491–8492` (`1686–1687`), `8501–8504` (`1710–1713`), `8589`, `8064`, dan `7612` (`1663–1685`) yang belum diperiksa citra pindaiannya tetap berstatus `HTR_UNCHECKED` hingga diverifikasi secara visual folio demi folio.
3. **Silensi Etnografi Kolonial:** Juru tulis VOC mencatat aktor lokal melalui label jabatan atau etnis umum (*"Maleyers"*, *"Niassers"*) tanpa merekam sebaran klan matrilineal (*suku*) maupun populasi sipil secara menyeluruh—sebuah celah yang di luar lingkup draf ini telah mulai dipisahkan ke modul riset etnografi (`/atlas/riset/etnografi/`).

### Daftar Pustaka

**Arsip Primer & Korpus Cetak VOC–EIC:**
* Nationaal Archief (Den Haag), Arsip VOC `1.04.02`: `inv.nr. 7612`, `7619`, `8064`, `8368`, `8488–8504`, `8551`, `8577`, `8589`, `9489`.
* British Library, *India Office Records*: `BL IOR G/35/198, ff. 87–90` (*Samuel Potts & Benjamin Bloome, 1686*).
* *Corpus Diplomaticum Neerlando-Indicum* (ed. J. E. Heeres & F. W. Stapel), Jilid II–VI.
* *Dagh-Register gehouden int Casteel Batavia* (`1640–1681`).
* *Generale Missiven van Gouverneurs-Generaal en Raden aan Heren XVII der Verenigde Oostindische Compagnie*, Jilid I–X.
* Vogel, Johann Wilhelm (`1704`). *Zehen-Jährige Ost-Indianische Reise-Beschreibung* (`bsb10468472.txt`).

**Sumber Etnografi, Sejarah, & Naskah Adat:**
* Bickmore, Albert S. (`1868`). *Travels in the East Indian Archipelago*. London: John Murray (`docs/travelsineastind00bick.md`).
* Darwis Thaib Datuk Sidi Bandaro (`1965`). *Seluk Beluk Adat Minangkabau Bagian I*. Bukittinggi: N.V. Nusantara (`docs/darwis-thaib-seluk-beluk-adat-minangkabau-1965-h112-121.md`).
* Drakard, Jane (`1999`). *A Kingdom of Words: Language and Power in Sumatra*. Shah Alam: Oxford University Press.
* Kathirithamby-Wells, J. (`1970`). "Ahmad Shah ibn Iskandar and the Late 17th Century 'Holy War' in Indonesia." *JMBRAS* 43(1): 48–63.
* Kathirithamby-Wells, J. (`1976`). *The Inderapura Sultanate: The Foundations of Its Rise and Decline, from the Sixteenth to the Eighteenth Centuries*.
* Marsden, William (`1811`). *The History of Sumatra* (edisi ke-3). London (`docs/TheHistoryofSumatra.md`).
* *Tambo Inderapura* (`docs/TAMBO INDERAPURA_2023.pdf`).
* *Undang-Undang Adat Lembaga Minangkabau* (`docs/UndangAdatLembagaMinang.md`).
* Westenenk, L. C. (`1918`). *De Minangkabausche Nagari*. Weltevreden: Visser & Co (`docs/westenenk_nagari.md`).
* Zainal Arifin (`2017`). "Nagari Ba Ampek Suku: Politicisation of Mythical Origins of Minangkabau." (`docs/NAGARI_BA_AMPEK_SUKU_POLITICISATION_OF_M.md`).

**Literatur *Digital Humanities* & Tata Kelola Data (`docs/DH/`):**
* Artamonov, D. S., Demidova, M. V., Mamedov, A. A., Melnichuk, D. V., Nevvazhay, I. D., & Tikhonova, S. V. (`2026`). *Digital Humanities Methods in Historical Memory Studies* (`docs/DH/s42803-026-00137-9.pdf`).
* Borrini, S., Papadopoulou, O., & Blanke, T. (`2026`). *Graph Neural Networks for Archival Silence Detection and Provenance Recovery* (`docs/DH/s42803-026-00129-9.pdf`).
* Carroll, S. R., et al. (`2020`). "The CARE Principles for Indigenous Data Governance." *Data Science Journal*, 19(43): 1–12.
* Frossard, A., Theurel, S., Al-Kendi, L., & Gechter, F. (`2026`). *Benchmarking Multimodal Language Models for Handwritten Text Recognition* (`docs/DH/s42803-026-00139-7.pdf`).
* Husemann, C., Kailitz, S., & Meinecke, S. (`2026`). *Decolonial Visualization and Varieties of Political Regimes (Va-PoReg)* (`docs/DH/s42803-026-00141-z.pdf`).
* Luthra, M., Todorov, K., Jeurgens, C., & Colavizza, G. (`2022`). *Unsilencing Colonial Archives via Automated Entity Recognition* (`docs/DH/UNSILENCINGCOLONIALARCHIVESVIAAUTOMATEDENTITY.pdf`; `outputs/dh-ocr/luthra2022_ocr.txt`).
* Petram, L., Koolen, M., Wevers, M., & van Lottum, J. (`2024`). "Charting Lives and Careers: Enriched Data About the Dutch East India Company's Eighteenth-Century European Workforce." *Journal of Open Humanities Data*, 10: 1–17.
* Pyzyk, M., Curto Pelle, F., Stahl, A., & Mordechai, L. (`2026`). *Linked Open Data Challenges and Dataset Bias in Pre-Modern Numismatics (FLAME)* (`docs/DH/getPDF6.pdf`).
* Tanasescu, R., & O'Connor, A. (`2026`). *Multilingual Translation Networks in the Nineteenth Century* (`docs/DH/s42803-026-00134-y.pdf`).
