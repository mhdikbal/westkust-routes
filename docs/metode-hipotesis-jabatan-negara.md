# Metode Pengujian Hipotesis "Jabatan Negara" (Bendahara dan Jabatan Sejajar)

Dokumen ini menetapkan kerangka metodologis untuk menguji dan menguji-salah hipotesis mengenai sebaran istilah jabatan negara (*Bendahara*, *Temenggung*, *Laksamana*, *Syahbandar*) di beberapa kerajaan Nusantara abad ke-17–18 dalam korpus VOC dan teks perbandingan. Dokumen ini **tidak** menjawab pertanyaan asal-usul jabatan dan **tidak** memenangkan hipotesis mana pun; tujuannya adalah menyusun ukuran deskriptif yang dapat diulang, dapat diaudit sampai baris sumber, dan terbuka untuk falsifikasi.

## 1. Empat Hipotesis Bersaing

Keempat hipotesis berikut diperlakukan sejajar; seluruhnya berstatus **belum ditentukan**.

| Kode | Rumusan hipotesis | Status |
|---|---|---|
| **H1** | **Melaka sebagai acuan bersama**: tata jabatan di kerajaan-kerajaan pasca-Melaka (Aceh, Johor, Indragiri, Padang, Barus) mengacu pada susunan jabatan istana Melaka. | belum ditentukan |
| **H2** | **Kosakata jabatan Melayu-Islam yang umum tanpa satu model tunggal**: istilah jabatan beredar luas dalam jaringan niaga dan kepustakaan Melayu-Islam tanpa satu pusat tunggal yang menjadi model penurunannya. | belum ditentukan |
| **H3** | **Standardisasi istilah oleh juru tulis dan penerjemah Belanda (lapisan L1 VOC)**: keseragaman sebutan seperti *Bandara* atau *Sabandar* dalam arsip VOC mencerminkan kebiasaan terjemahan/pencatatan juru tulis dan panitera Belanda, bukan keseragaman jabatan lokal yang sebenarnya. | belum ditentukan |
| **H4** | **Aceh sebagai perantara di Pantai Barat**: jabatan atau sebutan jabatan negara yang muncul di pesisir barat Sumatera (Padang, Barus, Cottatenga) dimediasi oleh penguasaan dan praktik pemerintahan Aceh pada abad ke-17. | belum ditentukan |

## 2. Prediksi yang Dapat Diamati, Kriteria Penolakan, dan Data Relevan di Repositori

### H1 — Melaka sebagai acuan bersama (status: belum ditentukan)
- **Prediksi bila benar**: paket jabatan (*Bendahara*, *Temenggung*, *Laksamana*, *Syahbandar*) cenderung muncul bersama dalam satu dokumen/kontrak kerajaan yang terhubung dengan tradisi Melaka (terutama Johor dan Indragiri) dengan fungsi yang konsisten dan sejalan antara catatan sezaman abad ke-16/17 dan tradisi tertulis; terdapat rujukan eksplisit pada adat atau teladan Melaka dalam sumber sezaman.
- **Apa yang menolaknya**: tidak ditemukannya rujukan sezaman pada Melaka sebagai acuan; ketiadaan pola ko-kemunculan paket jabatan yang khas di luar Johor; atau temuan bahwa jabatan di Padang/Barus/Aceh memiliki susunan dan istilah lokal yang tidak bertumpu pada paket empat jabatan Melaka.
- **Data yang sudah ada di repo**:
  - `data/research/adat_tree/melaka_bendahara_evidence.csv` (SM01–SM05 dari terjemahan Leyden 1821 atas *Sejarah Melayu* — teks tradisi; WN01–WN04 dari Winstedt 1953 — literatur sekunder).
  - `data/research/adat_tree/bendahara_offices_evidence.csv` (BM03–BM04 Johor 1689, BM06 Indragiri 1758 dengan catatan editor mengenai *bandahara*, *tommangong*, *sjahbandar*).

### H2 — Kosakata jabatan Melayu-Islam yang umum tanpa satu model tunggal (status: belum ditentukan)
- **Prediksi bila benar**: bentuk-bentuk jabatan tersebar luas lintas kawasan dan lintas kerajaan (tidak hanya sekitar Selat Melaka, tetapi juga Banten, Palembang, Jambi, Aceh, pesisir barat) dengan kombinasi yang bervariasi menurut kebutuhan lokal (mis. *Sabandar* muncul luas sebagai pejabat pelabuhan tanpa selalu disertai *Bendahara* atau *Temenggung*, dan *Bendahara* mengemban fungsi yang berbeda-beda antar kerajaan).
- **Apa yang menolaknya**: sebaran jabatan ternyata hanya terkonsentrasi rapat di satu lingkar kerajaan dengan paket tetap yang seragam dan terdapat pernyataan tertulis sezaman mengenai satu pusat acuan tunggal.
- **Data yang sudah ada di repo**:
  - `data/research/adat_tree/bendahara_offices_evidence.csv` (BM01–BM14 melintasi Aceh, Johor, Indragiri, Padang, Cottatenga, Barus, Troesang, catatan editor CD3).
  - `data/research/adat_tree/adat_tree_seed.json` (`TITLE:BENDAHARA` berstatus `multi_polity` dengan 7 pemegang tanpa tautan lintas kerajaan).

### H3 — Standardisasi istilah oleh juru tulis dan penerjemah Belanda (status: belum ditentukan)
- **Prediksi bila benar**: kemunculan ejaan atau pasangan istilah seperti *"Bandara"* / *"Sabandar"* lebih seragam menurut **juru tulis, kantor pencatat, atau volume arsip** (mis. pola seragam pada *Dagh-Register* Batavia atau editor *Corpus Diplomaticum* tertentu) daripada menurut kerajaan; penerjemah/juru tulis menambahkan glosa Belanda tetap (*rijksbestuurder*, *eerste staatsdienaar*, *havenmeester*) untuk jabatan lokal yang berbeda-beda.
- **Apa yang menolaknya**: variasi bentuk istilah mengikuti kerajaan secara tajam meskipun dicatat dalam volume/periode VOC yang sama oleh juru tulis yang sama, atau naskah lokal/non-VOC sezaman menunjukkan bentuk jabatan yang sama persis.
- **Data yang sudah ada di repo**:
  - `data/research/adat_tree/bendahara_offices_evidence.csv` (BM03 `"dato bandhara of rijksbestuurder"`, BM07 `"eerste raatsheer van Padang"`, BM11 peringatan editor CD2 bahwa gelar dan nama sering tertukar pada tanda tangan kontrak, BM12 catatan editor CD3 `"eerste staatsdienaar"`).
  - `data/research/adat_tree/roster_attestations.csv` (pembedaan lapisan `L1_VOC_TERM` dan `LOCAL_FORMULA`).

### H4 — Aceh sebagai perantara di Pantai Barat (status: belum ditentukan)
- **Prediksi bila benar**: kemunculan istilah jabatan negara di Pantai Barat (Padang, Priaman, Tiku, Barus, Painan/Sillida) terkonsentrasi pada masa dominasi Aceh atau tepat sesudahnya (sebelum dan sekitar 1660-an), berkaitan dengan pejabat yang ditunjuk atau disahkan Aceh (seperti *panglima* atau *Dato bandara* yang didelegasikan Ratu Aceh), dan meredup atau bergeser setelah Aceh tersingkir dari pesisir barat.
- **Apa yang menolaknya**: jabatan *Bendahara* di Padang, Cottatenga, dan Barus tetap muncul atau justru baru tercatat stabil pada dekade 1670-an–1680-an dalam konteks lokal/VOC tanpa keterkaitan administratif dengan Aceh, atau Aceh sendiri pada korpus abad ke-17 lebih banyak dicatat memakai *panglima* dan *orangkaya* di Pantai Barat daripada *Bendahara*.
- **Data yang sudah ada di repo**:
  - `data/research/adat_tree/bendahara_offices_evidence.csv` (BM01 Perak di bawah Ratu Aceh 1655, BM02 Aceh 1683, BM07–BM08 Padang 1678–1683, BM10 Cottatenga, BM11 Barus 1673, BM13–BM14 Lombard).
  - `data/research/adat_tree/political_relations.csv` (pergeseran relasi politik Aceh → VOC sekitar 1660–1663).

## 3. Daftar Bias dan Batas Sumber

1. **Bias korpus kontrak VOC**: *Corpus Diplomaticum* (CD) hanya memuat perjanjian yang melibatkan VOC; kerajaan, pejabat, atau urusan dalam negeri yang tidak bertransaksi langsung dengan VOC tidak masuk ke korpus ini.
2. **Asimetri bukti**: `"tidak tercatat"` dalam korpus **bukan** berarti `"tidak ada"` secara historis. Ketiadaan hit pada satu dekade atau kerajaan dapat disebabkan ketiadaan volume, hilangnya surat, atau fokus pelaporan VOC.
3. **Kerancuan gelar dan nama pribadi**: catatan editor CD2 (pada kontrak Barus 1673, BM11) secara eksplisit memperingatkan bahwa *titels en persoonsnamen zijn in de onderteekening der contracten dikwijls dooreen gebruikt* — kata seperti *Bandara* atau *Laksamana* dapat berupa nama pribadi atau julukan, bukan jabatan negara.
4. **Status teks tradisi dan literatur sekunder**: *Sejarah Melayu* adalah teks tradisi yang disusun belakangan, bukan dokumen sezaman abad ke-15; terjemahan Leyden (1821) dan kajian Winstedt (1953) bukan sumber primer sezaman, sehingga tidak boleh digabungkan dalam hitungan sezaman VOC/CD.
5. **Kualitas OCR dan batas jendela konteks**: berkas `.md` korpus adalah hasil OCR/konversi sehingga varian ejaan atau kerusakan huruf dapat menyebabkan hit terlewat (*false negative*) atau keliru (*false positive*); penentuan kerajaan $k$ dari jendela $\pm 4$ baris adalah pendekatan mekanis yang dapat keliru ketika satu halaman membicarakan lebih dari satu kerajaan.
6. **Ketidakseragaman unit dokumen**: pemisahan dokumen berbeda antar-korpus (per kontrak bernomor Romawi pada CD, per surat XML pada GM Dataverse, per entri tanggal pada DR), sehingga ko-kemunculan lintas korpus tidak setara satu-banding-satu tanpa melihat jenis korpusnya.

## 4. Definisi Formal dan Rumus

### 4.1 Daftar Eksplisit Bentuk Gelar ($t$)
Pencarian hanya menggunakan daftar bentuk berikut (tanpa huruf besar/kecil, batas kata `\b...\b`; tidak boleh ditambah diam-diam):

| Gelar kanonik ($t$) | Bentuk yang dicari |
|---|---|
| `Bendahara` | `Bendahara`, `Bandara`, `Bandhara`, `Bandahara`, `Bhandara` |
| `Temenggung` | `Temenggung`, `Tommagon`, `Tommangong`, `Thumungon` |
| `Laksamana` | `Laksamana`, `Laxamana` |
| `Syahbandar` | `Syahbandar`, `Sabandar`, `Sjabandhar`, `Schabandar` |

### 4.2 Penentuan Kerajaan ($k$) dari Konteks $\pm 4$ Baris
Untuk setiap hit pada baris $i$, diperiksa jendela konteks baris $[i - 4, i + 4]$ dalam volume yang sama. Bila satu atau lebih kata kunci kerajaan cocok, dipilih kerajaan dengan jarak baris terkecil $|j - i|$ (bila seri, mengikuti urutan daftar di bawah). Bila tidak ada yang cocok, dicatat `tidak_teridentifikasi`.

| Kerajaan ($k$) | Pola kata kunci (case-insensitive) |
|---|---|
| `Aceh` | `\b(atjeh\|atchin\|atchijn\|aetchin\|atsjin\|aceh\|aetsji)\b` |
| `Johor` | `\b(johor\|johoor\|djohor\|johor[es]*)\b` |
| `Indragiri` | `\b(indragir[iy]\|andragir[iy]\|anderagir[iy])\b` |
| `Padang` | `\bpadang\b` |
| `Barus` | `\b(baros\|barus\|baroes)\b` |
| `Minangkabau` | `\b(man[ia]c\w*ab\|maning\w*ab\|minang\w*ab\|manincab\|pagaruy\|pagaroy)\b` |
| `Indrapura` | `\b(indrapo?u?ra\|indrapoera\|inderapoera)\b` |
| `Melaka` | `\b(malac+a\|malak+a\|melaka)\b` |
| `Perak` | `\b(perak\|peragh\|perach)\b` |
| `Jambi` | `\b(jamb[iy]\|djamb[iy])\b` |
| `Palembang` | `\bpalembang\b` |
| `Banten` | `\b(bantam\|banten)\b` |
| `Priaman` | `\b(priaman\|pariaman\|priamon)\b` |
| `Tiku` | `\b(ticou\|tiko\|tiku\|tykou\|tico)\b` |
| `Painan_Sillida` | `\b(painan\|paijnang\|pienen\|pynang\|sill?ida\|selida\|salida)\b` |

### 4.3 Hitungan Frekuensi Baris $c(t, k, p)$
$$c(t, k, p) = \left|\{\, (v, i) \in \mathcal{L} \mid \text{baris } (v, i) \text{ memuat bentuk } t,\ \text{konteks}_{\pm 4}(v, i) \mapsto k,\ \text{dekade}(v, i) = p \,\}\right|$$
dengan $\mathcal{L}$ adalah himpunan baris korpus CD, DR, dan GM yang dipindai, dan $p$ adalah dekade (mis. `1660s`, `1670s`, atau `tidak_diketahui` bila tahun tidak ditemukan).

### 4.4 Ko-kemunculan dalam Dokumen yang Sama $n(t_1, t_2, d)$ dan $N(t_1, t_2, k)$
Untuk pasangan dua gelar berbeda $(t_1, t_2)$ dengan $t_1 < t_2$ dan satu dokumen/kontrak $d$:
$$n(t_1, t_2, d) = \begin{cases} 1 & \text{bila } t_1 \text{ dan } t_2 \text{ keduanya muncul pada sekurang-kurangnya satu baris di } d \\ 0 & \text{selainnya} \end{cases}$$
$$N(t_1, t_2, k) = \sum_{d \in D_k} n(t_1, t_2, d)$$
dengan $D_k$ adalah himpunan dokumen di mana salah satu atau kedua gelar tersebut dikaitkan dengan kerajaan $k$ pada konteks $\pm 4$ barisnya (dicatat pula per dekade $p$ pada `office_counts.csv`).

### 4.5 Presisi Penarikan dan Selang Kepercayaan Wilson 95%
Untuk setiap gelar $t$, diambil sampel acak deterministik sebanyak $n = 20$ hit (seed tetap `20261209`). Setiap hit dinilai secara manual (`benar` atau `salah`) dengan membaca konteks langsung di berkas sumber untuk memeriksa apakah kata yang cocok benar merujuk pada jabatan negara/pejabat terkait (bukan nama tempat, kesalahan OCR, nama pribadi yang jelas bukan jabatan, atau kata asing lain).

Dengan $x$ jumlah hit yang dinilai `benar` dari $n$ sampel ($\hat{p} = x / n$) dan $z = 1.96$ (tingkat kepercayaan 95%), selang kepercayaan Wilson adalah:
$$\left[\,\text{bawah},\ \text{atas}\,\right] = \frac{\hat{p} + \frac{z^2}{2n} \pm z\sqrt{\frac{\hat{p}(1 - \hat{p})}{n} + \frac{z^2}{4n^2}}}{1 + \frac{z^2}{n}}$$

### 4.6 Batas Kelayakan Tafsir
Setiap sel hitungan dengan $n < 5$ **wajib** diberi label **`tidak dapat ditafsirkan`** (`tidak_dapat_ditafsirkan` pada CSV). Sel dengan $n \ge 5$ diberi label `deskriptif_saja`.

## 5. Larangan Penafsiran

1. **Tidak ada hipotesis yang dinyatakan menang atau "didukung".** Hitungan $c(t, k, p)$, $N(t_1, t_2, k)$, dan presisi Wilson hanya bersifat deskriptif untuk menyempitkan kemungkinan dan memandu pembacaan arsip lanjutan.
2. **Tidak ada skor, bobot, atau peringkat buatan.** Skrip dan berkas keluaran dilarang memuat kolom `skor`, `score`, `weight`, `bobot`, atau `peringkat`.
3. **Tidak ada klaim keturunan atau penularan antar-kerajaan.** Kemunculan gelar yang sama di dua kerajaan atau ko-kemunculan dalam kontrak VOC tidak membuktikan bahwa satu kerajaan menurunkan atau meniru jabatan dari kerajaan lain.
4. **Status seluruh hipotesis (H1–H4) tetap `"belum ditentukan"`** kecuali dan sampai bukti primer sezaman secara eksplisit menyatakannya.

## 6. Pra-pendaftaran Subkorpus Pantai Barat, Penggabungan Sel, dan Analisis Sensitivitas

Bagian ini ditetapkan **sebelum** penghitungan subkorpus Pantai Barat dan analisis sensitivitas dijalankan, guna mencegah pemilihan penggabungan sel (*post-hoc pooling*) setelah melihat angka. Seluruh berkas keluaran lama (`office_hits.csv`, `office_counts.csv`, `office_precision_sample.csv`) tetap dipertahankan tanpa perubahan; analisis ini menulis ke berkas terpisah (`office_hits_pb.csv`, `office_counts_pb.csv`, `office_sensitivity.csv`, `office_precision_sample_pb.csv`). Status seluruh hipotesis (H1–H4) tetap **`belum ditentukan`**.

### 6.1 Daftar Eksplisit Kerajaan Pantai Barat dan Pembanding

Hanya hit yang terhubung ke salah satu kerajaan pada dua daftar di bawah ini yang masuk ke subkorpus analisis Pantai Barat (`office_hits_pb.csv` dan `office_counts_pb.csv`). Kerajaan di Jawa (Mataram, Pati, Demak, Surabaya, Gresik, Cirebon, Karawang), Banten, Batavia, Perak, serta hit `tidak_teridentifikasi` **dikecualikan** dari analisis Pantai Barat (tetap ada di berkas lama).

**Daftar Pantai Barat (`kelompok = Pantai Barat`, 11 negeri/kerajaan):**

| Kerajaan ($k$) | Pola kata kunci (case-insensitive) |
|---|---|
| `Padang` | `\b(padangh?\|paddangh?)\b` |
| `Priaman` | `\b(priaman\|pariaman\|priamon)\b` |
| `Tiku` | `\b(ticou\|tiko\|tiku\|tykou\|tico\|tycou)\b` |
| `Barus` | `\b(baros\|barus\|baroes)\b` |
| `Indrapura` | `\b(indrapo?u?ra\|indrapoera\|inderapoera)\b` |
| `Cottatenga` | `\b(cottateng\w*\|kotateng\w*\|kota\s+teng\w*\|cotateng\w*)\b` |
| `Painan_Sillida` | `\b(painan\|paijnang\|pienen\|sill?ida\|selida\|salida\|zillida)\b` *(kata `pynang` dikeluarkan karena audit atribusi menemukan kecocokan keliru dengan pinang sirih)* |
| `Bayang` | `\b(bayangh?\|bajangh?)\b` |
| `Ulakan` | `\b(oelacan\|oelakan\|ulakan\|oelaccan\|ulacan)\b` |
| `Pauh` | `\b(pauh\|pouh)\b` *(bentuk `pauw` tidak dipakai agar tidak keliru menangkap nama kapal VOC `de Pauw`)* |
| `Pasaman` | `\b(pas+aman\|passaman\|passamman)\b` |

**Daftar Pembanding (`kelompok = Pembanding`, 6 kerajaan):**

| Kerajaan ($k$) | Pola kata kunci (case-insensitive) |
|---|---|
| `Aceh` | `\b(atjeh\|atchin\|atchijn\|aetchin\|atsjin\|aceh\|aetsji)\b` |
| `Johor` | `\b(johor\|johoor\|djohor\|johor[es]*)\b` |
| `Melaka` | `\b(malac+a\|malak+a\|melaka)\b` |
| `Indragiri` | `\b(indragir[iy]\|andragir[iy]\|anderagir[iy])\b` |
| `Jambi` | `\b(jamb[iy]\|djamb[iy])\b` |
| `Palembang` | `\b(palembangh?\|palimbangh?)\b` |

Urutan pemecahan seri jarak baris pada satu jendela mengikuti urutan daftar di atas (Pantai Barat lalu Pembanding).

### 6.2 Aturan Penggabungan Sel (Pra-terdaftar)

Pada `office_counts_pb.csv`, setiap baris diberi kolom `jenis_sel` bernilai `tunggal` atau `gabungan`:
- **`tunggal`**: hitungan $c(t, k, p)$ untuk satu gelar $t \in \{\text{Bendahara}, \text{Temenggung}, \text{Laksamana}, \text{Syahbandar}\}$, satu kerajaan $k$ pada daftar 6.1, dan satu dekade $p$.
- **`gabungan`**: **hanya** sel gabungan berikut yang diizinkan (penggabungan lain **dilarang**):
  1. Gabungan kerajaan `Pantai Barat` (menggabungkan ke-11 kerajaan Pantai Barat) $\times$ tiap gelar $t \in \{\text{Bendahara}, \text{Temenggung}, \text{Laksamana}, \text{Syahbandar}\}$ $\times$ jendela periode `1640-1669` dan `1670-1699`;
  2. Gabungan kerajaan `Pantai Barat` $\times$ gabungan semua gelar (`SEMUA_GELAR`) $\times$ jendela periode `1640-1669` dan `1670-1699`.

Aturan batas kelayakan tafsir dari Bagian 4.6 tetap berlaku untuk seluruh sel tunggal maupun gabungan: setiap sel dengan $n < 5$ wajib berlabel `tidak_dapat_ditafsirkan`, dan sel dengan $n \ge 5$ berlabel `deskriptif_saja`.

### 6.3 Empat Aturan Atribusi untuk Analisis Sensitivitas

Untuk mengukur kepekaan hitungan $c(t, k, p)$ terhadap aturan penetapan kerajaan, setiap hit pada korpus CD, DR, dan GM dievaluasi menggunakan empat aturan atribusi:
1. **`win2` (jendela $\pm 2$ baris)**: pencocokan daftar 6.1 pada baris $[i - 2, i + 2]$, jarak baris terkecil dipilih.
2. **`win4` (jendela $\pm 4$ baris, aturan acuan)**: pencocokan daftar 6.1 pada baris $[i - 4, i + 4]$, jarak baris terkecil dipilih.
3. **`win8` (jendela $\pm 8$ baris)**: pencocokan daftar 6.1 pada baris $[i - 8, i + 8]$, jarak baris terkecil dipilih.
4. **`kepala_dokumen`**: kerajaan ditetapkan dari judul/kepala dokumen yang memuat hit (daftar 6.1 dicocokkan pada kepala dokumen tersebut; bila tidak ada kecocokan, bernilai `tidak_teridentifikasi`):
   - **CD**: baris tajuk kontrak Romawi beserta hingga 5 baris pembuka kontrak tepat di bawahnya;
   - **DR**: baris pembuka entri tanggal beserta hingga 5 baris pertama entri tersebut, atau baris tajuk surat/bagian terdekat sebelumnya (`MISSIVE`, `TRANSLAAT`, nama wilayah kapital) dalam entri yang sama;
   - **GM**: judul/metadata surat (`title`) beserta hingga 5 baris pembuka surat/rekaman.

### 6.4 Kriteria Label Deskriptif `stabil` dan `peka`

Untuk setiap sel $(t, k, p)$ pada `office_sensitivity.csv` dengan himpunan empat hitungan $\{n_{\text{win2}}, n_{\text{win4}}, n_{\text{win8}}, n_{\text{kepala}}\}$:
$$n_{\min} = \min(n_{\text{win2}}, n_{\text{win4}}, n_{\text{win8}}, n_{\text{kepala}}), \qquad n_{\max} = \max(n_{\text{win2}}, n_{\text{win4}}, n_{\text{win8}}, n_{\text{kepala}})$$
$$\Delta_{\text{rel}} = \begin{cases} 0 & \text{bila } n_{\max} = 0 \\ \dfrac{n_{\max} - n_{\min}}{n_{\max}} & \text{bila } n_{\max} > 0 \end{cases}$$

- Sel diberi label **`stabil`** bila $\Delta_{\text{rel}} \le 0{,}20$ (perubahan maksimum antar-aturan $\le 20\%$);
- Sel diberi label **`peka`** bila $\Delta_{\text{rel}} > 0{,}20$.

Label `stabil` dan `peka` bersifat **deskriptif semata** untuk menunjukkan ketergantungan hitungan pada aturan atribusi; keduanya **bukan** skor, bobot, peringkat, ataupun bukti bagi hipotesis mana pun.

### 6.5 Pengukuran Ulang Presisi Pencarian Kata untuk Pantai Barat

Khusus untuk hit pada kelompok `Pantai Barat` (dengan aturan acuan `win4`), diambil sampel deterministik (seed tetap `20261209`) hingga 20 hit per gelar (atau seluruh hit yang ada bila jumlahnya $< 20$) dan disimpan di `data/research/adat_tree/office_precision_sample_pb.csv`. Setiap butir dinilai `benar` atau `salah` dengan membaca konteks sumber secara langsung, lalu diringkas menggunakan selang kepercayaan Wilson 95% (`wilson_interval`) dan dibandingkan secara deskriptif dengan presisi korpus penuh sebelumnya tanpa menarik kesimpulan atas hipotesis H1–H4.

## 7. Pemisahan "Melaka" dan evaluasi aturan atribusi (pra-pendaftaran Tugas 7; ditulis SEBELUM penghitungan)

Bagian ini ditulis sebelum angka apa pun dihitung. Bagian 1-6 tidak diubah. Status keempat hipotesis tetap **belum ditentukan**; bagian ini hanya memperbaiki alat ukur.

### 7.1 Pemisahan "Melaka"

Bentuk `Malacca/Malaka/Melaka` pada korpus abad ke-17 dan sesudahnya tidak dapat berarti Kesultanan Melaka sebagai kerajaan sezaman: kesultanan itu kehilangan ibu kotanya pada 1511 (penaklukan Portugis), dan VOC merebut kota itu pada 1641 (tanggal sejarah umum, bukan hasil hitungan). Maka setiap hit yang diatribusikan ke "Melaka" dipisah menurut tahun hit:

| Varian | Aturan |
|---|---|
| `Melaka_Portugis` | tahun hit <= 1640 (kota di bawah Portugis, atau rujukan retrospektif) |
| `Melaka_VOC` | tahun hit >= 1641 (kota/gubernemen VOC Malaka) |
| `Melaka_tahun_tidak_diketahui` | tahun hit tidak dapat ditetapkan |

Konsekuensi yang dicatat di muka: (a) hitungan korpus ini **tidak dapat menguji H1** untuk Kesultanan Melaka, karena kesultanan itu tidak menjadi pihak dalam dokumen sezaman; bukti tentang Kesultanan hanya datang dari teks tradisi dan literatur sekunder (tabel terpisah, Bagian 1-3); (b) rujukan retrospektif ke masa kesultanan dapat muncul di teks mana pun dan tidak dihitung di sini.

### 7.2 Evaluasi empat aturan atribusi

Populasi evaluasi: hit pada `office_attribution_sample.csv` yang berpenilaian `benar` atau `salah` (butir `ambigu` dikecualikan). Label benar `T(h)`: bila `benar`, kerajaan yang ditetapkan pada sampel; bila `salah`, `polity_benar_menurut_teks`. `T(h)` dipetakan ke daftar (Pantai Barat gabungan pembanding, Bagian 6.1) memakai nama persis; selain itu `T(h) = luar_daftar`.

Untuk tiap aturan `r` dalam {`win2`, `win4`, `win8`, `kepala_dokumen`}:

- `A_r`: jumlah hit yang diberi kerajaan di dalam daftar oleh aturan `r`.
- `TP_r`: jumlah hit dengan kerajaan aturan `r` sama dengan `T(h)` dan di dalam daftar.
- presisi `P_r = TP_r / A_r` dengan selang Wilson 95% (fungsi yang sama dengan Bagian 4).
- `R`: jumlah hit dengan `T(h)` di dalam daftar; cakupan penarikan `C_r = TP_r / R`.
- Label `tidak_dapat_ditafsirkan` bila `A_r < 5` atau `R < 5`.

Larangan: tidak ada skor gabungan, tidak ada peringkat aturan, dan tidak ada pernyataan "aturan terbaik". Hanya `P_r` dan `C_r` yang dilaporkan.

### 7.3 Batas

Sampel atribusi diambil bertingkat menurut atribusi lama (jendela +-4 baris dengan daftar kerajaan lama), sehingga bukan sampel acak seluruh korpus; hit yang tidak pernah diberi kerajaan oleh aturan lama berada di luar kerangka sampel. Angka `P_r` dan `C_r` berlaku untuk sampel ini saja dan tidak boleh diperlakukan sebagai presisi seluruh korpus.

### 7.4 Catatan pasca-penghitungan (ditulis SESUDAH angka dihitung; bukan bagian pra-pendaftaran)

- Pemetaan `T(h)` memakai nama pertama yang muncul pada teks kerajaan-benar. Dua butir bernilai "Minangkabau (hulu Jambi)" terpetakan ke `Jambi` padahal kerajaan yang dimaksud Minangkabau (di luar daftar). Aturan pra-pendaftaran tidak diubah; dampaknya diukur terpisah: bila kedua butir dianggap `luar_daftar`, `TP` dan `R` turun masing-masing 1-2 (misalnya `win4`: presisi 0,469 menjadi 0,455; `R` 110 menjadi 108), tidak mengubah label tafsir.
- Pada kerangka sampel ini aturan `win4` lebih diuntungkan karena sampel diambil bertingkat menurut atribusi `win4` lama (Bagian 7.3); perbandingan antar aturan tidak boleh dibaca sebagai "aturan mana lebih baik" untuk seluruh korpus.
- Semua hit yang diatribusikan ke "Melaka" (50 hit pada aturan `win4`) berada pada varian `Melaka_Portugis` (8) atau `Melaka_VOC` (42); tidak ada hit yang dapat diatribusikan ke Kesultanan Melaka sezaman, sesuai konsekuensi 7.1(a).

## 8. Status sumber lokal: tambo sebagai himpunan gejala (pernyataan peneliti, 2026-12-09)

Naskah lokal seperti *Tambo Inderapura* (transliterasi Pramono dan Chairullah, 2023; `docs/TAMBO INDERAPURA_2023.md`) diperlakukan sebagai **himpunan gejala-gejala**, bukan sebagai bukti. Gejala adalah bahan untuk membentuk dan menguji hipotesis: nama, gelar, peristiwa, dan tempat yang disebut tambo dicatat apa adanya, lalu diuji silang dengan sumber lain. Peristiwa dan tokoh dapat terkonfirmasi lewat uji silang itu; kalimat tambo sendiri tidak pernah menjadi dasar konfirmasi.

Peneliti mencatat bahwa tradisi lisan pembacaan tambo dibuka dengan ungkapan *"kaba urang kami kabakan, duto urang kami indak sato"* ("kabar orang kami kabarkan, dusta orang kami tidak serta"). Ungkapan ini diperlakukan sebagai syarat dan ketentuan pembacaan: pendengar atau pembaca diminta menelaah, mengkritik sumber, dan menguji silang. Metode di dokumen ini mengikuti sikap itu.

Aturan operasional:
1. Setiap gejala tambo dicatat di `data/research/adat_tree/tambo_inderapura_symptoms.csv` dengan kutipan dan lokator, berstatus `GEJALA_BELUM_TERKONFIRMASI` (tes menjaga status itu).
2. Hasil uji silang memakai kosakata tetap: `PERLU_UJI`, `BERBEDA`, `SEJALAN`, `TIDAK_ADA_PADANAN`. `SEJALAN` tidak berarti terkonfirmasi; ia hanya mencatat bahwa tidak ada pertentangan pada hal yang diuji.
3. Kemiripan nama atau kata bukan bukti identitas.
4. Gejala tambo tidak dimasukkan ke benih sebagai pemegang, sisi kerabat, atau sisi struktur tanpa sumber lain yang menyatakannya.

## 9. Garis penurunan gelar: lewat ayah atau lewat ibu? (pra-pendaftaran; ditulis SEBELUM penghitungan, 2026-12-09)

**Pertanyaan.** Pada pernyataan kekerabatan naskah lokal, apakah dua orang yang sama-sama menyandang gelar lebih sering dihubungkan oleh istilah garis ayah (ayah, bapak) atau garis ibu (mande, anduang, kemenakan)? Dalam adat Minangkabau gelar pusako lazim turun lewat garis ibu; temuan sebaliknya hanya akan menjadi gejala yang perlu diuji, bukan kesimpulan.

**Satuan.** Satu baris pernyataan pada berkas pernyataan kekerabatan (`uu_padang_kinship_statements.csv` untuk UU Adat Lembaga; berkas setara untuk Tambo Inderapura). Dua sumber dilaporkan **terpisah**, tidak digabung, karena keduanya mungkin berbagi tradisi salinan.

**Baris layak (semua syarat harus terpenuhi).**
1. `person_a` dan `person_b` masing-masing mengandung salah satu penanda gelar: `bergelar`, `Tuanku`, `Datuk`, `Datuak`, `Bandaharo`, `Panglimo`, `Raja`, `Maharaja`, `Imam`, `Pendito`, `Bagindo`. Kata `Sutan`, `Marah`, `Puti`, dan `si` tidak dihitung sebagai penanda gelar (nama pribadi atau sebutan kelahiran).
2. `person_b` satu nama (tanpa tanda `;`).
3. Istilah pada `term_as_written` (huruf kecil) tergolong **garis ayah**: `ayah`, `bapak`; atau **garis ibu**: `mande`, `mandenyo`, `mandenya`, `anduang`, `kemenakan`, `niniak`, `ninik`. Istilah lain (anak, baranak, beranak, sumando, saudara, sampu, berlaki) tidak ikut karena tidak menentukan garis.
4. Baris tidak ditandai pada `uu_padang_kinship_audit.csv` dengan masalah `PARSE_INFERRED` atau `ARAH_PEMBACAAN_LEMAH`, dan tidak berarah `TIDAK_JELAS` pada `uu_padang_kinship_direction.csv`.

**Keluaran.** n = jumlah baris layak; k = jumlah yang bergaris ayah; proporsi k/n dengan interval Wilson 95%. Daftar baris layak dan baris yang tersisih (dengan alasan) ditulis ke berkas hasil.

**Aturan tafsir (ditetapkan sekarang).**
- Jika n < 10: hasil dilaporkan sebagai "sampel terlalu kecil untuk disimpulkan", apa pun nilai k/n.
- Jika n ≥ 10 dan batas bawah Wilson untuk garis ayah > 0,5: dicatat sebagai "gejala garis ayah pada sumber ini", perlu uji pada sumber lain.
- Jika n ≥ 10 dan batas atas Wilson < 0,5: dicatat sebagai "gejala garis ibu pada sumber ini".
- Selain itu: "tidak menentukan".
- Dilarang mengubah daftar penanda, daftar istilah, atau ambang n sesudah penghitungan. Perubahan hanya sebagai analisis sensitivitas yang diberi label pasca-hoc.

**Batasan.** Pernyataan memuat kata istilah, bukan pewarisan gelar; dua orang bergelar yang berayah-anak belum berarti gelar itu turun dari ayah. Penyalin menulis silsilah dari sudut pandang keluarga tertentu, sehingga sampel bias oleh siapa yang diceritakan. Hasil ini hanya menguji pola penyebutan.

## 10. Pernyataan aturan peralihan gelar dan takhta pada sumber lokal dan sekunder (pra-pendaftaran; ditulis SEBELUM pengumpulan, 2026-12-09)

**Mengapa bagian ini ada.** Uji Bagian 9 hanya menjangkau pasangan orang bergelar yang disebut dengan nama; pada kedua sumber lokal hasilnya n = 1 (UU Padang) dan n = 5 (Tambo Inderapura), sehingga tidak dapat disimpulkan. Westenenk (De Minangkabausche Nagari) tidak memuat pasangan kerabat bernama, tetapi memuat pernyataan umum tentang aturan. Bagian ini mengumpulkan **pernyataan aturan**, bukan pasangan nama.

**Dua gejala peneliti (hipotesis, tidak terkonfirmasi).**
- G-R1: "adat rajo turun temurun" (peneliti, 2026-12-09). Makna operasionalnya untuk bagian ini: teks menyatakan bahwa kedudukan raja atau gelar turun dalam satu garis keturunan.
- G-R2: "adat puti sunduik basunduik" (ejaan dari peneliti; maknanya belum didefinisikan peneliti dan tidak ditafsirkan di sini). Pencarian ejaan `sunduik`, `basunduik`, `sunduk` pada Tambo Inderapura, UU Adat Lembaga, Westenenk, dan Winstedt (2026-12-09) tidak menemukan satu pun kemunculan; hasil negatif ini bukan bukti bahwa adat itu tidak ada, hanya bahwa ejaan itu tidak tertulis pada teks yang kita punya.

**Satuan.** Satu pernyataan: satu kalimat atau klausa yang menyatakan cara peralihan gelar, kedudukan raja, atau takhta (aturan umum atau praktik), dengan kutipan dan lokator.

**Sumber.** `docs/TAMBO INDERAPURA_2023.md` (baris 435-9371), `docs/UndangAdatLembagaMinang.md` (baris 206-5058), `docs/westenenk_nagari.md`, `docs/winstedt1953.md`. Dilaporkan per sumber, tidak digabung.

**Kata pencari (tetap).** `turun temurun`, `temurun`, `pusaka`, `pusako`, `sunduik`, `sunduak`, `sunduk`, `basunduk`, `basunduik`, `bersunduk`, `diganti`, `menggantikan`, `kemenakan`, `mamak`, `opvolg`, `erft`, `moeder`, `zuster`, `successie`. Penambahan kata hanya sebagai analisis sensitivitas berlabel pasca-hoc.

**Kelas jalur (tetap).** `LEWAT_IBU` (kemenakan, saudara perempuan, garis ibu), `LEWAT_AYAH` (anak laki-laki, ayah), `LEWAT_SAUDARA` (saudara, adik, kakak), `DALAM_SATU_GARIS_TANPA_JALUR` (turun temurun tanpa penentu jalur), `TIDAK_DISEBUT`. Jalur ditentukan hanya oleh kata pada kalimat, bukan oleh pengetahuan adat.

**Keluaran.** Tabel pernyataan dan hitungan per sumber per kelas jalur. Tidak ada uji hipotesis dan tidak ada interval; ini deskripsi. G-R1 dan G-R2 dilaporkan sebagai "ada/tidak ada pernyataan yang cocok" per sumber, dengan kutipan.

**Larangan.** Tidak menyimpulkan aturan dari contoh nama; tidak menggabungkan pernyataan sumber berbeda menjadi satu "adat"; tidak memakai kata terbukti atau dikonfirmasi.

## 11. Peralihan raja pada sumber VOC: anak, saudara, atau kemenakan? (pra-pendaftaran; ditulis SEBELUM pengumpulan dan penghitungan, 2026-12-09)

**Pertanyaan.** Pada sumber VOC (DR dan CD, 1650-1700), ketika pergantian raja atau pemegang takhta disebut dengan nama dan hubungan kerabat, jalur mana yang dinyatakan: anak (garis ayah), saudara, atau kemenakan (garis ibu)? Ini menguji secara independen gejala Bagian 10 bahwa aturan adat umum lewat kemenakan tetapi praktik raja lebih sering lewat anak. Sumber VOC bukan sumber lokal, tetapi menulis tanpa bergantung pada tambo; keduanya mungkin berbagi pengamat yang sama, sehingga independensinya parsial.

**Satuan.** Satu peristiwa pergantian: satu kalimat atau klausa pada DR atau CD yang menyatakan bahwa orang B menggantikan atau mewarisi kedudukan raja, sultan, keyser, koning, atau radja dari orang A, **dengan istilah kekerabatan eksplisit antara A dan B** pada kalimat itu atau kalimat yang bersambung langsung.

**Istilah (tetap, huruf kecil, termasuk ejaan 1650-1700).** Garis anak: `zoon`, `soon`, `dochter`, `kind`, `kinderen`, `erfgenaam` hanya bila disertai zoon atau dochter. Saudara: `broeder`, `broer`, `zuster`. Kemenakan: `neef`, `nicht`, `oom`, `swager` tidak ikut (ipar). Istilah lain tidak ikut. Penambahan istilah hanya sebagai analisis sensitivitas berlabel pasca-hoc.

**Rentang.** Tahun 1650 sampai 1700 pada DR dan CD. DR dan CD dilaporkan terpisah dan bersama.

**Layak.** (1) kedudukan yang diganti adalah raja, sultan, keyser, koning, radja, atau jang de pertuan, bukan pejabat bawahan; (2) istilah kerabat menghubungkan A dan B secara langsung; (3) satu peristiwa dihitung satu kali (kutipan yang sama atau surat yang sama bukan peristiwa baru); (4) sumber menyatakan peralihan itu terjadi atau diakui, bukan sekadar klaim yang dibantah (klaim dibantah dicatat terpisah sebagai KLAIM_DIBANTAH dan tidak dihitung).

**Keluaran.** n peristiwa layak; jumlah per jalur ANAK, SAUDARA, KEMENAKAN; proporsi ANAK dengan interval Wilson 95%.

**Aturan tafsir (ditetapkan sekarang).**
- n < 10: "sampel terlalu kecil untuk disimpulkan", apa pun proporsinya.
- n >= 10 dan batas bawah Wilson ANAK > 0,5: "gejala peralihan lewat anak pada sumber VOC".
- n >= 10 dan batas atas Wilson ANAK < 0,5: "gejala peralihan tidak dominan lewat anak".
- Selain itu: "tidak menentukan".
- Kemenakan, saudara, dan anak dilaporkan sebagai tiga kategori; tidak ada penggabungan kategori setelah penghitungan.

**Batasan.** Pemeran VOC memakai istilah Eropa; neef bisa berarti kemenakan atau sepupu dan tidak dibedakan di sini. Istilah "zoon" bagi VOC kadang berarti anak angkat atau sebutan kehormatan. Pergantian yang disebut tanpa istilah kerabat tidak masuk, sehingga sampel bias ke peristiwa yang dipandang penting oleh juru tulis.

## 12. Konvensi pembacaan naskah tanpa tanda baca (komunikasi pribadi, 2026-12-10)

Penerjemah naskah UU Adat Lembaga (Yulfira Riza) menjelaskan secara pribadi pada 10 Desember 2026: naskah tidak bertanda baca; pembaca naskah menentukan jeda dan akhir kalimat sesuai konteks. Penanda yang lazim: kalimat baru dengan kata "maka"; paragraf baru dengan "baramulo", "syahdan", atau rubrikasi (kata bertinta merah); peralihan topik dengan kata "fasal".

Akibat bagi register ini:
1. Titik dan koma pada transliterasi adalah **keputusan pembaca naskah**, bukan fitur naskah. Pembacaan yang bertumpu pada tanda baca itu (misalnya "X, ayah Y" sebagai aposisi) adalah pembacaan bertingkat dua: naskah, lalu pembacaan transliterator, lalu pembacaan kita.
2. Ke-13 pembacaan arah (`uu_padang_kinship_direction.csv`) bergantung pada tanda baca transliterator; tidak satu pun memuat penanda naskah "maka" pada kutipannya (`uu_padang_kinship_punctuation_dependence.csv`). Arah itu tetap dipakai sebagai gejala, bukan pembacaan pasti.
3. PK010 ("oleh anaknya. Marah Dahan") adalah kasus pokok: titik antara "anaknya" dan "Marah Dahan" adalah pilihan pembaca; pembacaan kita yang menolak menyimpulkan hubungan tetap hati-hati.
4. Penanda topik "Pasal" (pada transliterasi) berguna untuk membatasi satuan baca; pernyataan lintas "Pasal" tidak dianggap satu kalimat.
5. Nama dan istilah kekerabatan yang berdiri sendiri (tanpa bergantung pada jeda) lebih kuat daripada hubungan yang hanya terbaca dari jeda.

## 13. Peralihan jabatan Panglima Radja dan Datou Bandhara Padang, 1666-1715: jalur pewaris (pra-pendaftaran deskriptif; ditulis 2026-12-10 SEBELUM Tugas 27 dibaca dan SEBELUM penghitungan)

**Keterbukaan.** Aturan ini ditulis setelah Tugas 26 (1698-1715) dibaca; bagian 1698-1715 karena itu berlabel **eksploratif**. Bagian 1666-1697 (Tugas 27) belum dibaca saat aturan ditulis dan berlabel **pra-terdaftar**. Keduanya dilaporkan terpisah dan bersama. Ini penghitungan deskriptif, bukan uji hipotesis.

**Pertanyaan.** Bila sumber VOC menyatakan siapa menggantikan atau diangkat pada jabatan Panglima Radja atau Datou Bandhara di Padang, jalur apa yang dinyatakan terhadap pemegang sebelumnya?

**Satuan.** Satu peristiwa pergantian atau pengangkatan pemegang baru pada salah satu dari dua jabatan itu di Padang, yang dinyatakan terjadi (bukan sekadar usulan atau pencalonan), dengan kalimat yang menyebut pemegang baru. Satu peristiwa dihitung satu kali (surat yang sama atau kutipan yang sama bukan peristiwa baru). Jabatan lain (ponglou, wackil, penghulu) tidak ikut; kasus negeri lain (Lakitan, Indrapura, Priaman, Tiku) tidak ikut.

**Kelas jalur (tetap, ditentukan hanya dari kata pada kalimat).**
- `ANAK`: zoon, soon, dochter dari pemegang sebelumnya.
- `SAUDARA`: broeder, zuster.
- `KEMENAKAN`: susters soon, sustera soon, neef, nicht, oom, nigt (anak saudara perempuan atau kerabat serupa yang disebut).
- `KEMENAKAN_MENANTU`: kemenakan seperti di atas yang kalimatnya juga menyebut ia menikah dengan putri pemegang sebelumnya.
- `ANAK_DARI_ANAK_PEREMPUAN`: dogters zoon.
- `TANPA_KERABAT`: sumber menyatakan pergantian tanpa istilah kerabat dengan pendahulu.

**Keluaran.** Tabel peristiwa (id, tahun, jabatan, pemegang baru, pendahulu, kelas jalur, kutipan, lokator) dan hitungan per kelas, per lapisan (eksploratif, pra-terdaftar, gabungan). Dilarang menghitung proporsi dengan interval atau menyebut "dominan" bila n gabungan < 10. Penambahan kelas atau pergeseran peristiwa antar kelas sesudah penghitungan hanya sebagai analisis sensitivitas berlabel pasca-hoc.

**Batasan.** Sumber VOC hanya mencatat pergantian yang menyentuh VOC; peristiwa tanpa istilah kerabat masuk `TANPA_KERABAT` walaupun hubungan kerabat mungkin ada; ejaan dan istilah Belanda (soon, neef) tidak menentukan garis ayah atau ibu.

**Hasil Bagian 13 (2026-12-10; `padang_office_successions.csv` dan ringkasannya).** Lima peristiwa memenuhi aturan: satu pada lapisan pra-terdaftar (1666-1697: pengangkatan orangcaya Quitchil, TANPA_KERABAT) dan empat pada lapisan eksploratif (1698-1715: 1700 Radja Alam, KEMENAKAN_MENANTU; 1705 Maharadja Indra, TANPA_KERABAT, dibunuh sebelum memegang jabatan; 1705 Mahara Lauwt, SAUDARA dari Maharadja Indra; 1705 Radja Darat sebagai datou bandhara, ANAK dari pemegang terdahulu). Gabungan: ANAK 1, SAUDARA 1, KEMENAKAN_MENANTU 1, TANPA_KERABAT 2. n = 5 < 10: **sampel terlalu kecil untuk disimpulkan**; tidak ada klaim dominasi. Catatan: pada 1666-1697 sumber VOC tidak memuat satu pun peralihan yang dinyatakan selain pengangkatan Quitchil; pernyataan anak Panglima Radja (Ketjil, Ibrahim, Ebraim) berupa permohonan, pencalonan, atau jabatan lain, sehingga tidak dihitung sebagai peralihan. Kasus 1705 Radja Darat dapat dibaca sebagai ANAK (ayahnya pemegang terdahulu) atau TANPA_KERABAT (pendahulu langsung tidak disebut); pembacaan kedua hanya sebagai sensitivitas pasca-hoc.

## 14. Peralihan jabatan kepala negeri pesisir (Indrapura, Priaman, Baros, Tiku), 1666-1715: jalur pewaris (pra-pendaftaran deskriptif; ditulis 2026-12-10 SEBELUM pengumpulan Tugas 28 dan SEBELUM penghitungan)

**Keterbukaan.** Penulis sudah membaca sebagian peristiwa Indrapura 1692-1697 (GM5, register konstelasi) dan Priaman 1691 (GM5) sebelum aturan ini ditulis; peristiwa itu berlabel **eksploratif**. Peristiwa yang baru dikumpulkan lewat Tugas 28 berlabel **pra-terdaftar**. Dilaporkan terpisah dan bersama. Ini penghitungan deskriptif, bukan uji hipotesis.

**Pertanyaan.** Bila sumber VOC menyatakan siapa menggantikan atau diangkat sebagai kepala negeri (raja, sultan, keyser, radja besar, hooft-regent, maharadja, radja d'Oulou atau d'Ilheer) di salah satu dari empat negeri itu, jalur apa yang dinyatakan terhadap pemegang sebelumnya?

**Satuan.** Satu peristiwa pergantian atau pengangkatan pemegang baru pada jabatan kepala negeri di Indrapura, Priaman, Baros, atau Tiku, yang dinyatakan terjadi (bukan usulan, pencalonan, atau permohonan), dengan kalimat yang menyebut pemegang baru. Satu peristiwa satu kali. Jabatan bawahan (ponglou biasa, wackil, penghulu) tidak ikut. Padang tidak ikut (sudah Bagian 13). Takhta yang sudah tercakup pada Bagian 11 (1650-1700, DR dan CD) boleh dihitung lagi di sini hanya bila peristiwa itu terjadi di empat negeri ini; tabel akan memberi penanda `JUGA_BAGIAN_11` agar tidak dihitung ganda pada laporan gabungan.

**Kelas jalur (tetap; sama dengan Bagian 13).** `ANAK`, `SAUDARA`, `KEMENAKAN` (susters soon, sustera soon, neef, nicht, oom, nigt), `KEMENAKAN_MENANTU`, `ANAK_DARI_ANAK_PEREMPUAN` (dogters zoon), `TANPA_KERABAT`. "vermaegtschapt" tanpa istilah yang lebih khusus masuk `TANPA_KERABAT` dengan catatan.

**Keluaran.** Tabel peristiwa (id, lapisan, negeri, tahun, jabatan, pemegang baru, pendahulu, kelas jalur, kutipan, lokator, catatan, penanda) dan hitungan per kelas dan per negeri, per lapisan. Dilarang menyebut "dominan" atau memberi interval bila n gabungan < 10. Perubahan kelas sesudah penghitungan hanya sebagai analisis sensitivitas berlabel pasca-hoc.

**Hasil Bagian 14 (2026-12-10; `coastal_head_successions_table.csv`, ringkasan, dan `coastal_head_successions_exclusions.csv`).** Dari 81 baris Tugas 28, 14 peristiwa memenuhi aturan (Indrapura 7, Priaman 3, Baros 3, Tiku 1); 56 baris dikecualikan dengan alasan tertulis (pencalonan atau rencana yang tidak terlaksana, kabar angin, jabatan bawahan seperti wackil, ponglou, dan orangkaya balee, peristiwa masa lalu tanpa tahun, serta kalimat yang hanya menyatakan kekerabatan). Lapisan eksploratif (Indrapura, dibaca sebelum aturan ditulis): saudara 1, kemenakan 3, tanpa kerabat 3. Lapisan pra-terdaftar (Priaman, Baros, Tiku): anak 1, kemenakan 1, tanpa kerabat 5. Gabungan: ANAK 1, SAUDARA 1, KEMENAKAN 4, KEMENAKAN_MENANTU 0, TANPA_KERABAT 8; n = 14. Aturan terkunci tidak mendefinisikan uji untuk n >= 10, sehingga hasilnya hanya hitungan deskriptif: delapan dari empat belas peristiwa tidak menyebut hubungan kerabat dengan pendahulu, dan empat dari enam yang menyebutnya melalui kemenakan. Satu peristiwa (Baros 1690) memakai "broederssoon" (anak saudara laki-laki) dan dihitung KEMENAKAN menurut frasa "kerabat serupa"; sensitivitas pasca-hoc tanpa baris itu menurunkan KEMENAKAN menjadi 3. Dua catatan: peristiwa Indrapura 1692, 1695, dan 1697 mungkin tahap berbeda dari satu rangkaian peralihan dan tidak disatukan; CD4 Baros 1694 memuat pernyataan "alsoo d'Maleytse wet medebrengt, dat de man de vrouw volgt" tentang aturan perkawinan, yang dicatat terpisah karena bukan peristiwa pergantian.

## 15. Uji silang delapan gejala antara register VOC dan dua naskah lokal (pra-pendaftaran; ditulis 2026-12-10 SEBELUM Tugas 29 dan 30 dikumpulkan dan SEBELUM tabel uji silang disusun)

**Keterbukaan.** Delapan gejala dan hasil awal pada tabel perbandingan lisan (pesan kerja 2026-12-10) ditulis setelah penulis membaca register VOC (Bagian 11, 13, 14) dan aturan peralihan Tambo (Bagian 10); sisi naskah untuk jabatan Padang (UU) dan nama sultan (Tambo) baru dikumpulkan lewat Tugas 29 dan 30. Karena itu hasil pada delapan baris dilaporkan dengan tanda `SUDAH_DIBACA` (sisi yang sudah dibaca sebelum aturan) atau `BARU` (sisi yang dikumpulkan sesudahnya).

**Gejala (tetap, delapan).** G1 peralihan gelar atau jabatan dari mamak ke kemenakan; G2 praktik takhta raja lewat anak atau kemenakan; G3 penguasa perempuan; G4 dua jabatan berpasangan di Padang (panglima dan bandhara); G5 dewan dua belas penghulu atau ponglous; G6 jabatan turun dalam keluarga (Radja Darat); G7 aturan perkawinan "suami mengikuti istri"; G8 Muhammad Syah dan Mansur Syah (mamak dan kemenakan pada takhta Indrapura).

**Hasil per gejala dan per naskah (kosakata tetap).**
- `SEJALAN`: kedua sisi menyatakan hal jenis yang sama (rute, jabatan, atau aturan) tanpa pernyataan yang bertentangan; bukan identitas orang, bukan konfirmasi.
- `BERBEDA`: pernyataan kedua sisi bertentangan pada hal yang sama.
- `PERLU_UJI`: kedua sisi menyebut hal yang bertetangga tetapi kesamaan hanya nama atau arah yang tidak jelas.
- `TIDAK_ADA_PADANAN`: pencarian pada naskah tidak menemukan pernyataan terkait; hasil negatif bukan bukti ketiadaan.

**Aturan tambahan.** (1) Setiap sel hasil harus merujuk kutipan pada kedua sisi. (2) Pembacaan UU yang bergantung pada tanda baca transliterasi (Bagian 12) ditandai `BERGANTUNG_TANDA_BACA` dan tidak dihitung sebagai `SEJALAN` penuh; ia berstatus `PERLU_UJI`. (3) Tambo tidak berurutan waktu; hasil tidak boleh memakai urutan tambo untuk menetapkan sebab atau waktu. (4) Tidak ada skor atau peringkat; hanya kosakata di atas. (5) Perubahan hasil sesudah penyusunan hanya sebagai catatan berlabel pasca-hoc.

## 16. Bentuk nama pada daftar bernama UU Adat Lembaga dan nama Padang pada register VOC 1698-1715 (pra-pendaftaran deskriptif; ditulis 2026-12-10 SEBELUM penghitungan dan SEBELUM Tugas 32 dikumpulkan)

**Keterbukaan.** Penulis sudah membaca kedua daftar UU (Tugas 31B: LST01 dan LST02) dan daftar nama VOC (50 bentuk pada `padang_offices_1698_1715.csv`) dan sudah melihat bahwa beberapa nama tampak mirip (Marah Laut, Raja Alam, Rajo Darat, Rajo di Hilir, Rajo Jambi, Rajo Mansyur). Aturan di bawah ditulis sesudah itu dan karena itu bersifat penelusuran bentuk nama, bukan uji.

**Pertanyaan.** Berapa nama pada daftar bernama UU (LST01, 18 nama; LST02, 11 nama) yang bentuk namanya (setelah lipatan ejaan) sama dengan bentuk nama pada register VOC Padang 1698-1715?

**Lipatan ejaan (tetap).** Huruf kecil; buang `tuanku`, `nan`, `datuk`, `dato`, `datou`, `datoe`, `di`, `de`, `d'`, tanda baca dan kata laras (`koto piliang`, `caniago`, `bodi caniago`); lipat `rajo`, `radja`, `raja` menjadi `raja`; `maharajo`, `maharadja`, `mahara` menjadi `maharaja`; `sultan`, `soutan`, `sutan` menjadi `sutan`; `mansyur`, `mansur`, `mangsor` menjadi `mansur`; `ilier`, `hilir` menjadi `hilir`; `laout`, `lauwt`, `laut` menjadi `laut`; `darad`, `darat` menjadi `darat`; `jamby`, `jambi` menjadi `jambi`; `mara`, `marah` menjadi `marah`; satu kata `maralaut` atau `moaralaout` menjadi `marah laut`. Tidak ada lipatan lain.

**Kunci bentuk.** Dua kata pertama sesudah lipatan (gelar dan julukan, misalnya `raja alam`, `marah laut`). Nama dengan kurang dari dua kata sesudah lipatan tidak dihitung.

**Hasil per nama UU (kosakata tetap).** `BENTUK_SAMA` (kunci sama dengan kunci minimal satu bentuk VOC; dicatat bentuk VOC dan tahun dokumennya), `TIDAK_ADA_BENTUK_SAMA`, `TIDAK_DIHITUNG` (kurang dari dua kata). Hasil `BENTUK_SAMA` adalah kesamaan ejaan, bukan identitas orang, bukan jabatan yang sama, dan bukan konfirmasi; tanggal naskah dan dokumen VOC tidak bersandingan.

**Tidak dilakukan.** Tidak ada skor, peringkat, uji kemaknaan, atau kesimpulan bahwa daftar UU menyalin atau menyatakan daftar VOC. Daftar UU mana pun dengan kurang dari 10 nama dilabeli terlalu kecil untuk disimpulkan. Hanya dua daftar (LST01, LST02) yang dihitung; daftar lain tidak dimasukkan sebelum aturan ini diperluas lewat bagian baru.

**Catatan naskah.** LST01 berjudul "penghulu nan duo belas" tetapi memuat 18 nama; LST02 melompati kata urut `keenam` (dari `kelima` ke `ketujuh`); keduanya dicatat sebagai keadaan naskah, bukan kesalahan yang diperbaiki. Pembacaan batas nama bergantung pada koma dan titik transliterasi (Bagian 12).

### 16b. Varian pasca-hitung (ditulis SESUDAH hasil aturan Bagian 16 dilihat; tidak menggantikannya)

**Keterbukaan.** Penghitungan menurut aturan 16 (tidak diubah) menghasilkan LST01: 6 `BENTUK_SAMA`, 10 `TIDAK_ADA_BENTUK_SAMA`, 2 `TIDAK_DIHITUNG`; LST02: 11 `TIDAK_ADA_BENTUK_SAMA`. Setelah itu penulis melihat bahwa kata jabatan `Bandaharo` (dan `Mandahari`) pada setiap nama LST02 menjadi kata pertama kunci sehingga semua nama LST02 berkunci `bandaharo ...` dan tidak mungkin cocok dengan bentuk VOC. Itu cacat rancangan aturan 16, bukan hasil yang bermakna. Varian B ditulis sesudah melihat hasil itu, jadi pengaruh pengetahuan tersebut pada rancangan harus diperhitungkan pembaca.

**Varian B.** Sama dengan aturan 16, ditambah membuang kata jabatan `bandaharo`, `mandahari`, dan `bendahara` sebelum kunci diambil. Hasil kedua varian dilaporkan berdampingan pada kolom `result` (aturan 16) dan `result_b` (varian B); tidak ada yang dipilih sebagai "yang benar". Batasan lain aturan 16 tetap berlaku (bukan identitas, tanpa skor, kurang dari 10 nama dilabeli terlalu kecil).

## 17. Panglima Padang berjulukan Kecil: uji silang tiga sumber (pra-pendaftaran deskriptif; ditulis 2026-12-10 SEBELUM tabel disusun)

**Keterbukaan.** Penulis sudah membaca register `radja_kitchil_mentions.csv` (40 penyebutan VOC 1666-1699), kemunculan nama pada Tugas 32 (`name_occurrences_tambo_uu.csv`), dan kutipan kunci pada ketiga sumber, termasuk Tambo L7850-7861 yang menyebut gelar Rangkayo Maharaja Kacik ditukar cucunya dengan Tuanku Sembah, lalu diberi "Tuanku Panglima Kaya". Lima atribut di bawah dipilih sesudah itu; karena itu hasilnya penelusuran bentuk dan jenis pernyataan, bukan uji.

**Dasar bahasa (masukan peneliti, 2026-12-10).** Kitchil/Quitchil/Ketjil pada VOC sama artinya dengan Kecil; `orangcaya` adalah bentuk Belanda untuk orang kaya, dalam ejaan Minang `rangkayo`. Ini dicatat sebagai pembacaan ejaan; kesamaan kata bukan kesamaan tokoh.

**Sumber (tiga, tidak digabung).** VOC: `radja_kitchil_mentions.csv` dan tabel Padang 1698-1715 yang sudah ada. UU: kemunculan "Rangkayo Kecil" (Tugas 32: NO033-NO038) dan UO047, UO055. Tambo: kemunculan "Kacik" dan "Panglima Kaya" (Tugas 32: NO001-NO005; Tambo L7850-7861). Sumber lain tidak ditambahkan sebelum aturan ini diperluas lewat bagian baru.

**Lima atribut (tetap).**
- A1 jabatan: tokoh berjulukan Kecil memegang jabatan panglima, gubernur, wakil, atau raja di Padang.
- A2 julukan: julukan Kecil (ejaan apa pun) dan gelar orang kaya (`orangcaya`, `rangkayo`) berdampingan.
- A3 pengangkat: siapa yang menyatakan mengangkat atau menjadikan tokoh itu.
- A4 gelar Kaya: bentuk "Panglima Kaya" (Kaya, Tsiaya, Taya, Kayo) pada gelar panglima.
- A5 keturunan: pernyataan bahwa jabatan atau gelar itu dimintakan, diwarisi, atau dipegang anak, cucu, atau saudara.

**Hasil per atribut (kosakata tetap).** `SEJALAN` (ketiga sumber menyatakan jenis yang sama tanpa pertentangan), `BERBEDA` (dua sumber atau lebih menyatakan hal yang bertentangan pada atribut yang sama), `PERLU_UJI` (sebagian sumber menyatakan, sebagian tidak, atau hanya kesamaan nama), `TIDAK_ADA_PADANAN` (hanya satu sumber menyatakan). Setiap sel harus memuat kutipan dan lokator; sel yang tidak dicari ditandai `BELUM_DICARI`, sel yang dicari tanpa hasil `TIDAK_DITEMUKAN`. Hasil negatif bukan bukti ketiadaan.

**Tidak dilakukan.** Tidak ada skor, peringkat, atau pernyataan bahwa ketiga sumber menyebut orang yang sama. Dugaan peneliti (Panglima Kaya Radja) dan kaitan Radja Kitchil dengan Rangkayo Kecil tetap hipotesis peneliti dan tidak ditautkan di benih. Pembacaan UU yang bergantung pada tanda baca (Bagian 12) paling tinggi `PERLU_UJI`.

**Catatan struktural dari sumber VOC.** Pada 1666-1667 "orangcaya Quitchil" disebut Gouverneur over Padang dan "nu genaemt Panglima Radja" (RK004, RK007, RK015); pada 1688-1695 "Radja Ketjil" disebut anak panglima radja (RK025-RK034). Julukan Kitchil/Ketjil pada VOC dipakai ayah (1666-1667) dan anak (1688-1695); karena itu A2 tidak dapat dibaca sebagai penanda satu orang.
