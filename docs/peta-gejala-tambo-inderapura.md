# Peta gejala Tambo Inderapura (bahan uji, bukan bukti)

Dokumen ini menyusun *Tambo Inderapura* (transliterasi Pramono dan Chairullah, 2023; `docs/TAMBO INDERAPURA_2023.md`) sebagai **himpunan gejala yang perlu diuji**. Dasarnya sikap peneliti pada Bagian 8 `docs/metode-hipotesis-jabatan-negara.md`: tambo dibuka dengan ungkapan *"kaba urang kami kabakan, duto urang kami indak sato"*, yaitu syarat agar pembaca menelaah, mengkritik sumber, dan menguji silang. Angka pada dokumen ini dihitung dari tabel data di bawah, bukan ditulis tangan (tes menjaga kecocokannya).

## 1. Struktur buku dan lapisan

| Bagian | Baris pada berkas | Lapisan |
|---|---|---|
| Prakata, pengantar, daftar isi | 38-152 | modern (editor dan penerbit) |
| Bagian Satu: Pendahuluan | 153-289 | modern (pengantar editor) |
| Bagian Dua: Pedoman transliterasi | 290-434 | modern (kaidah penyuntingan) |
| **Bagian Tiga: Transliterasi naskah** | **435-9371** | **teks tambo** (303 halaman naskah, penanda `/n/` dipakai sebagai lokator halaman naskah) |
| Bagian Empat: Penutup, daftar pustaka, indeks | 9372-9786 | modern |

Hanya Bagian Tiga yang dihitung sebagai gejala tambo. Lapisan modern tidak dihitung sebagai sumber tambo. Di dalam Bagian Tiga terdapat pergantian bagian teks (misalnya judul "Mula-Mula Orang Menunggu Negeri Ipu", halaman naskah 199, baris 6287), sehingga naskah ini bukan satu tutur tunggal.

## 2. Rentetan waktu: apa yang ada dan apa yang tidak

Editor menyebut tambo ini "berisi kronologis peristiwa" (baris 9380). Pengukuran pada Bagian Tiga memberi gambaran yang lebih rumit:

- **67 penyebutan tahun** tercatat (`tambo_inderapura_date_anchors.csv`), tersebar pada **49 dari 303 halaman naskah** (sisanya tanpa tahun).
- **Rentang 1347 sampai 1936.** Sebaran per abad: 1300-an 2, 1400-an 4, 1500-an 7, 1600-an 14, 1700-an 3, 1800-an 13, 1900-an 24 penyebutan.
- **Urutan tidak linear:** bila penyebutan tahun diurutkan menurut halaman naskah, **39% pasangan terbalik** (tahun yang lebih awal muncul sesudah tahun yang lebih akhir). Tahun 1660 disebut 7 kali di halaman berbeda.
- **Label kalender membingungkan:** dari 67 penyebutan, 13 berlabel "hijrah", 6 berlabel Masehi/Almasih, dan 48 tanpa label. Label "hijrah" sering dipasangkan dengan angka yang berada di rentang Masehi ("1560 hijrah Isa", "1660 hijrah Almasih", "1833 hijrah Almasih": TD008, TD031, TD034, TD054), jadi "hijrah" di sini tampaknya berarti tahun kelahiran/"hijrah" Isa, bukan tahun Hijriah. Tahun Hijriah sungguhan baru terlihat pada bagian abad ke-20 ("9 Rajab sanah 1355" bersama 1936, TD063). Tafsir ini adalah **dugaan dari pola kata, belum dibaca per baris**.
- **Lapisan abad ke-20:** 24 penyebutan jatuh pada 1900-1936 (catatan pemilik, penyalin, atau peristiwa kemudian, mis. 1903, 1911, 1933, 1935, 1936). Artinya naskah ini diteruskan atau dicatati sampai 1936; ia bukan teks yang selesai pada satu waktu.
- **Suksesi disebut tanpa tanggal:** 29 pernyataan pergantian (`tambo_inderapura_succession_stated.csv`) tercatat menurut urutan penyebutan; 27 dari 29 tidak memiliki tahun dalam delapan baris di sekitarnya. Urutan penyebutan **bukan** kronologi.

## 2b. Apa yang dikatakan pengantar editor dan naskah tentang dirinya sendiri

Data: `data/research/adat_tree/tambo_inderapura_codicology.csv` (13 fakta, kutipan terverifikasi; lapisan editor dan lapisan naskah dipisah).

**Dari pengantar editor (lapisan modern):**
- Penulis memakai berkas digital naskah dari Pak Yulizal Yunus; pemilik asli dan riwayat naskah tidak diuraikan (KD01).
- Aksara Melayu (Jawi) dan Latin (Latin untuk nama asing seperti Bartolomeyus Diaz dan Vasco Degama), bahasa Melayu dan Minangkabau (KD02).
- Perkiraan editor: kertas lokal dan tulisan berasal dari **awal abad ke-20**; isinya **salinan dari teks yang ditulis beberapa abad sebelumnya**, tanpa menetapkan usia teks asal (KD03, KD04).
- Editor menyatakan tambo ini bertahun, berbeda dari tambo Minangkabau lain (KD05); pengukuran pada bagian 2 menunjukkan tahun itu tersebar dan tidak berurutan.

**Dari naskah sendiri (pengakuan penyalin):**
- "Salinan yang keseblas kali dari asalnya" (hal. 252): salinan kesebelas, jadi sampai sepuluh salinan sebelumnya yang tidak kita miliki (KD06).
- "Banyak salah waktu menyalin sebab surat-suratnya tidak terang-terang lagi dan kertasnya banyak yang cabik-cabik" (hal. 85-86) (KD07).
- "banyak melampau nomor karena waktu menyalin dari buku lama banyak melopat-lompat" (hal. 109): **penjelasan langsung dari naskah untuk urutan yang tidak linear** (KD08).
- Sebagian pertengahan tambo tidak disalin ("disampir saja dalam buku ini", hal. 270) (KD09).
- Catatan harian di dalam tambo (hal. 220): "Hari Kamis 19/3 ... Tuanku Regent minta disalin berapa orang sultan-sultan ... mulai Sultan Maharaja Diraja", kebetulan **25 orang**, diserahkan Jumat 20/3. 19 Maret hanya jatuh pada hari Kamis pada tahun 1936 (1935: Selasa), jadi lapisan catatan ini bertahun 1936 (KD11, KD12). Daftar 25 sultan itu sendiri berada di tempat lain pada naskah dan belum diekstrak.
- Gelar "Sultan Muhammad Syah" dipegang seorang "regent" (istilah Belanda) yang menulis Alquran (hal. 74): gelar berlanjut sampai masa kolonial (KD13).

**Akibat bagi pembacaan waktu:** urutan tahun yang terbalik tidak mengherankan, karena penyalin sendiri mengaku urutan melompat dan sebagian dilewati. Tarikh fisik (awal abad ke-20) dan tarikh teks asal adalah dua hal berbeda; yang kedua tidak diketahui.

## 3. Kelemahan sebagai sumber sejarah (kritik sumber)

1. **Tidak ada rentetan waktu tunggal.** Hanya sekitar seperenam halaman naskah bertanggal, dan urutan tahun terbalik pada sepertiga lebih pasangan.
2. **Naskah berlapis.** Dari abad ke-14 (1347) sampai 1936; bagian lama dan catatan baru bercampur. Pengarang, penyalin, dan tarikh teks asal tidak dapat ditetapkan (lihat bagian 2b: hanya tarikh fisik kertas yang diperkirakan editor, awal abad ke-20).
3. **Kalender ambigu** (bagian 2).
4. **Bentuk nama dan gelar berubah ejaan,** dan satu gelar dapat dipegang beberapa tokoh (mis. "Sultan Muhammad Syah" untuk Sultan Mansur dan Sutan Perhimpunan Alam; TG05 dan TG06 pada `tambo_inderapura_symptoms.csv`). Satu nama tidak otomatis satu orang.
5. **Transliterasi modern memuat tanda editor** (tanda tanya, tanda hubung, penggalan), jadi kutipan harus diperiksa pada naskah aslinya bila dipakai lebih jauh.
6. **Tidak ada rujukan eksternal di dalam teks** untuk hampir semua peristiwa; rujukan tahun adalah satu-satunya jangkar.

## 4. Peta gejala per tema

Jumlah penyebutan kata kunci pada Bagian Tiga (untuk menunjukkan di mana gejala menumpuk, **bukan** bobot kebenaran):

| Kata kunci | Penyebutan |
|---|---|
| Aceh | 171 |
| Muhammad Syah | 70 |
| Kerinci | 37 |
| Bandaharo/Bandaro | 30 |
| Pagaruyung | 22 |
| Panglima | 17 |
| Jambi | 11 |
| Sungai Pagu | 6 |
| Painan | 6 |
| Batang Kapas | 5 |

Tema dan tabelnya:
- **Tokoh dan gelar:** `tambo_inderapura_symptoms.csv` (11 gejala; mis. Si Kacik panglima raja, Datuk Raja Sinaro dari Selayo, Raja Bandaro asal Perak).
- **Peristiwa bertanggal:** `tambo_inderapura_date_anchors.csv` (67 penyebutan tahun).
- **Suksesi menurut tambo:** `tambo_inderapura_succession_stated.csv` (29 pernyataan).
- **Hubungan luar** (Aceh, Jambi, Kerinci, Pagaruyung): belum diekstrak; tema berikutnya.

## 5. Rencana uji bertahap

1. **Jangkar tahun yang jatuh pada cakupan korpus kita.** Penyebutan 1600-an ada 14 (TD005, TD011, TD018, TD024, TD025, TD030, TD031, TD035, TD036, TD039, TD040, TD047, TD048, TD053); seluruh yang bertahun sampai 1800 ada 30. Korpus kita (DR, CD, GM, Plakaatboek, dokumen Inggris) dapat menguji sebagian besar; penyebutan 1801-1899 ada 13 dan sebagian besar berada di luar korpus kita (perjanjian abad ke-19), dan penyebutan 1900-an adalah lapisan catatan kemudian.
2. **Uji konsistensi internal:** apakah pernyataan suksesi pada bagian naskah yang berbeda menyebut urutan yang sama.
3. **Uji gejala per tema** terhadap sumber lain, dengan kosakata hasil tetap: `PERLU_UJI`, `BERBEDA`, `SEJALAN`, `TIDAK_ADA_PADANAN`. `SEJALAN` tidak berarti terkonfirmasi.

### 5b. Hasil uji jangkar abad ke-17 (langkah 2)

Data: `data/research/adat_tree/tambo_anchor_tests_1600s.csv` (14 jangkar tahun 1600-an; uji sebagian pada korpus repo).

Hasil: **7 tidak ditemukan padanan**, **4 perlu diuji**, **2 sejalan**, **1 berbeda**. Hasil negatif hanya berarti nama atau tempat tidak ada di korpus kita, bukan bahwa klaimnya keliru.

- **Kelompok "1660" (tujuh penyebutan: TD018, TD024, TD030, TD031, TD035, TD036, TD053):** tujuh cerita berbeda (wafat dan makam sultan di Pungguk, kedatangan Tuanku dari Jawa, sumpah dupati Kerinci, Putri Gumala Intan, pasukan Aceh) semuanya dikaitkan dengan "1660". Frasa yang menyertainya sering "zaman" ("1660 zaman kerajaan Inderapura", "tahun 1660 zaman Tuanku hilang"), sehingga 1660 tampak berfungsi sebagai **penanda zaman**, bukan tahun peristiwa yang tepat. Ini dugaan dari pola kata.
- **Satu uji hari-bulan-tahun (TD036):** "hari Selasa 17 Jumadil Awal Tahun 1660". Dengan kalender tabular, 17 Jumadil Awal 1070 H (Januari 1660) jatuh pada Jumat; hari Selasa justru cocok untuk 1071 H (Januari 1661). Kalender tabular bisa meleset 1-2 hari menurut pengamatan, tetapi selisih empat hari melampaui itu: salah tahun atau salah hari pada penyalinan.
- **Dua selingan sejarah dunia (TD047, TD048):** Pengepungan Wina 1683 dan penutupan Jepang 1638-1853 sejalan dengan pengetahuan umum (tidak diverifikasi di korpus repo). Keduanya berada pada halaman 242-243 dan konsisten dengan dugaan adanya penyusun yang memakai pengetahuan sejarah Eropa/Asia modern, bukan teks asal Indrapura.
- **Dua yang paling layak ditindaklanjuti:** TD011 (Sultan Sidi Alam Syah ditikam di Muara Urai, 1692): tahun berdekatan dengan British Fort Inderapura (1685-31 Des 1692) dan dengan laporan kematian Raja Sakti 1691 pada Wells, tetapi tokoh dan tempat berbeda; TD024 (Sultan Muhammad Syah, 1660): bunyi gelar mirip Sulthan Mametcha pada DR, tanpa bukti identitas.

### 5c. Rantai suksesi internal (langkah 1)

Data: `data/research/adat_tree/tambo_inderapura_internal_chain.csv` (29 pernyataan pergantian dibaca manual dari konteks; ditambahkan pembacaan "dari siapa ke siapa" sebagaimana tertulis). Daftar 25 sultan yang menurut catatan harian 1936 diserahkan kepada Tuanku Regent **tidak termuat** pada teks naskah yang kita miliki; yang tersedia hanya rantai penyebutan ini.

- **Isi rantai:** 25 pergantian takhta Indrapura (satu lagi bertahun 1546: Sultan Gagar Alam Syah), tiga pernyataan lain (keluarga Pangkalan Jambu, Aceh, kaidah mamak-kemenakan). Gelar penerus: Muhammad Syah 11, Firman Syah 5, lain 9. Gelar takhta bergantian antara Muhammad Syah dan Firman Syah, tetapi tidak murni berselang-seling.
- **Hubungan kerabat yang dinyatakan sangat sedikit:** hanya mamak (Sultan Muhammad Syah digantikan "mamaknya" Sultan Alim bergelar Sultan Melapar Syah, TS003), saudara (TS004), anak (TS007), dan "wakil" (TS024). Selebihnya (21 dari 25) tidak menyebut hubungan, dan sebelas tidak menyebut nama pendahulu.
- **Ulangan:** TS028 mengulang TS013 (Sultan Sidi Alam Syah), TS029 mengulang TS019 (Sultan Ahmad Syah, "titel kepada regent"), dan TS024 mengulang TS023; ada bagian-bagian paralel pada naskah.
- **Urutan halaman bertentangan dengan penanda era di dalam teks sendiri:**
  - TS010 (Sultan Firman Syah di Pungguk, dikaitkan 1660 pada TD018 dan TD053) disusul langsung TS011 (zaman "Tuan Rafles" di Bengkulu, era Raffles abad ke-19; dokumen Inggris menempatkan Raffles pada abad ke-19, `docs/BRITISHWESTSUMATRADURINGTHEPRESIDENCYPERIOD.md` baris 6389): satu langkah suksesi harus mencakup sekitar 160 tahun bila 1660 benar.
  - TS012 ("Tuanku Pulang Dari Jawa", dikaitkan 1660 pada TD024) berada **sesudah** TS011.
  - TS015 (Pulau Cingkuk dan "kompeni Ulanda") berada sesudah zaman Raffles, padahal Pulau Cingkuk diserahkan ke VOC pada 1667 (linimasa 1667, CD2) dan direbut EIC 1781; VOC tercatat aktif pada korpus sampai 1780-an.
  - Jabatan "regent" (TS020, TS023, TS024) adalah istilah era Belanda.
  Kesimpulan yang sah: **urutan penyebutan bukan kronologi**, sejalan dengan pengakuan penyalin bahwa urutan melompat (bagian 2b). Rantai ini tidak boleh dibaca sebagai silsilah berurutan, dan tidak masuk benih.

### 5d. Uji hari-bulan-tahun pada tanggal lengkap (langkah 2)

Data: `data/research/adat_tree/tambo_weekday_tests.csv`. Hanya tujuh tanggal di Bagian Tiga yang memuat nama hari bersama tanggal; hasil: **5 cocok, 1 selisih satu hari, 1 tidak cocok**.

- **Lapisan 1930-an konsisten** (DW01 sampai DW04 dan DW06): Sabtu 14/3/36, Selasa 17/3, Kamis 19/3, Jumat 20/3 (1936), dan Jumat 25 September 1936 yang tertulis bersama 9 Rajab 1355. Konversi Hijriah juga cocok: 9 Rajab 1355 H jatuh pada Jumat 25 September 1936 menurut kalender tabular. Satu selisih (DW05): "Kamis malam Jumat jalan 3 April 1935", sedangkan 3 April 1935 adalah Rabu.
- **Satu-satunya tanggal abad ke-17 tidak cocok** (DW07): "hari Selasa 17 Jumadil Awal Tahun 1660"; 17 Jumadil Awal 1070 H (Januari 1660) jatuh pada Jumat, sedangkan Selasa cocok untuk 1071 H (Januari 1661).
- **Pola yang bisa diuji lebih lanjut:** catatan sezaman penyusun (1930-an) akurat sampai hari dan konversi kalendernya, sedangkan angka pada bahan yang disalin dari buku lama tidak. Itu konsisten dengan pengakuan penyalin (bagian 2b), tetapi dengan tujuh baris ini hanya dugaan.
- Kecocokan hari tidak menjadi bukti bahwa peristiwanya benar; ia hanya menunjukkan bahwa tanggal tertulisnya konsisten.

## 6. Larangan

- Jangan menetapkan tahun suatu peristiwa dari angka tambo saja.
- Jangan memasukkan gejala tambo ke benih sebagai pemegang, sisi kerabat, atau struktur tanpa sumber lain yang menyatakannya.
- Jangan menyamakan tokoh berdasarkan kemiripan nama.
