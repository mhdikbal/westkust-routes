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
