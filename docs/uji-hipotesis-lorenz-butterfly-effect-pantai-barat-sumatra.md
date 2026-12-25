# Uji Falsifikasi Hipotesis *Butterfly Effect* Berbasis Tulisan Asli Edward N. Lorenz (`1963`, `1972`, `1993`) pada Korpus Pantai Barat Sumatra

> **Pagar Epistemik (*Zero-Overclaim*):** Dokumen ini menguji sepuluh hipotesis rantai bifurkasi pada [graph_v2_data.json](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/tools/graph_v2/web/data/graph_v2_data.json) (`796` simpul, `1.783` sisi aktif, `Fano 5 tahun = 52,4876`) secara **falsifikatif** terhadap teks asli **Edward N. Lorenz** dan pembacaan dekat arsip primer lokal (`KORPUS_CETAK`, `GT_PAGEXML_NA`, `HTR_DIVERIFIKASI_PENELITI`, `HTR_UNCHECKED`).

---

## 1. Apa yang Sebenarnya Ditulis Edward N. Lorenz (`1963`, `1972`, `1993`)?

Dalam pidatonya di pertemuan ke-139 AAAS, Washington, D.C., tanggal **29 Desember 1972** — *"Predictability: Does the Flap of a Butterfly's Wings in Brazil Set Off a Tornado in Texas?"* — yang diterbitkan kembali sebagai Lampiran 1 (*"The Butterfly Effect"*) dalam ***The Essence of Chaos*** (University of Washington Press, 1993, hlm. 181–184), serta berakar pada makalah klasiknya ***"Deterministic Nonperiodic Flow"*** (*Journal of the Atmospheric Sciences* 20(2), 1963, hlm. 130–141), Edward N. Lorenz merumuskan tiga prinsip yang menolak penyederhanaan budaya pop ("setiap hal kecil selalu meledak menjadi bencana"):

1. **Ketergantungan Sensitif & Horison Prediksi Terbatas (Lorenz, 1963):** Pada sistem deterministik non-linear yang aperiodik, selisih kecil pada kondisi awal (*Sensitive Dependence on Initial Conditions / SDIC*) berdivergensi cepat hingga membatasi rentang prediksi (*finite range of predictability*), tanpa meniadakan keteraturan struktur sistem.
2. **Proposisi 1 Lorenz (Anti-Monokausalitas, 1972/1993):**
   > *"If a single flap of a butterfly's wing can be instrumental in generating a tornado, so also can all the previous and subsequent flaps of its wings, as can the flaps of the wings of millions of other butterflies, not to mention the activities of innumerable more powerful creatures, including our own species."*
3. **Proposisi 2 & 3 Lorenz (Simetri Pencegahan & Pengubahan Urutan, 1972/1993):**
   > *"If the flap of a butterfly's wings can be instrumental in generating a tornado, it can equally well be instrumental in **preventing** a tornado."*
   >
   > *"More generally, I am proposing that over the years minuscule disturbances neither increase nor decrease the frequency of occurrences of various weather events such as tornados; the most they may do is to modify the **sequences** in which they occur."*

Dalam historiografi, **George A. Reisch** (*"Chaos, History, and Narrative"*, *History and Theory* 30(1), 1991), **Michael Shermer** (*"Exorcising Laplace's Demon"*, *History and Theory* 34(1), 1995), **William H. Sewell Jr.** (*"Historical Events as Transformations of Structures"*, *Theory and Society* 25(6), 1996), dan **John Lewis Gaddis** (*The Landscape of History*, 2002) menunjukkan bahwa narasi sejarah pasca-*chaos* wajib melacak **mekanisme amplifikasi spesifik** dan berani memisahkan: (a) pemicu mikro yang benar-benar membelokkan urutan, (b) guncangan makro-struktural, dan (c) gangguan mikro yang **diredam sistem (*damped perturbation*)**.

---

## 2. Protokol Uji 6 Kriteria (`L1–L6`) & Tipologi 5 Vonis

Setiap hipotesis diaudit melalui [audit_lorenz_hypotheses.py](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/tools/graph_v2/audit_lorenz_hypotheses.py) menggunakan enam kriteria:
- **`L1` Skala Pemicu Mikro:** Apakah pemicu awalnya berskala mikro/lokal (bukan perubahan rezim makro)?
- **`L2` Kondisi Awal Tak-Stabil:** Apakah sistem berada di ambang ketegangan (*far-from-equilibrium*)?
- **`L3` Mekanisme Amplifikasi Terlacak:** Apakah arsip primer mencatat transmisi kausal langsung (bukan sekadar kebetulan urutan tahun / *post hoc*)?
- **`L4` Disproporsi & Arah Dampak:** Generatif (memicu eskalasi) atau Preventif (mencegah krisis besar, Proposisi 2)?
- **`L5` Uji Kontrafaktual & Kontrol Peredaman:** Apakah urutan sejarah berbelok, atau justru diredam sistem?
- **`L6` Bobot Epistemik Arsip:** `KORPUS_CETAK` / `GT_PAGEXML_NA` vs `HTR_UNCHECKED`.

---

## 3. Hasil Pengujian 10 Hipotesis (`BIF-1636` s.d. `BIF-1793-BERGMAN`)

| ID Rantai | Vonis Uji Lorenz | `L1` | `L2` | `L3` | `L4` (Arah) | `L5` | `L6` (Lapis Utama) |
| :--- | :--- | :---: | :---: | :---: | :--- | :---: | :--- |
| **`BIF-1686-BANTEN`** | **`PREVENTIVE_BUTTERFLY`** *(Lulus Kuat)* | PASS | PASS | PASS | **PREVENTIVE** | PASS | `KORPUS_CETAK` |
| **`BIF-1705-KERBAU`** | **`GENERATIVE_BUTTERFLY`** *(Provisional)* | PASS | PASS | PASS | **GENERATIVE** | PASS | `HTR_UNCHECKED` |
| **`BIF-1793-BERGMAN`** | **`GENERATIVE_BUTTERFLY`** *(Aktor Tunggal)* | PASS | PASS | PASS | **GENERATIVE** | PARTIAL | `KORPUS_CETAK` |
| **`BIF-1674`** | **`COMPOUND_OR_ELITE_BIFURCATION`** | PARTIAL | PASS | PASS | GENERATIVE | PARTIAL | `KORPUS_CETAK` |
| **`BIF-1681-EKO`** | **`COMPOUND_OR_ELITE_BIFURCATION`** | PARTIAL | PASS | PASS | GENERATIVE | PASS | `HTR_UNCHECKED` |
| **`BIF-1718-TIMUR`** | **`COMPOUND_OR_ELITE_BIFURCATION`** | PARTIAL | PASS | PASS | GENERATIVE | PARTIAL | `KORPUS_CETAK` |
| **`BIF-1636`** | **`MACRO_OR_INSTITUTIONAL_CASCADE`** | FAIL | PASS | PASS | GENERATIVE | PASS | `KORPUS_CETAK` |
| **`BIF-1663`** | **`MACRO_OR_INSTITUTIONAL_CASCADE`** | FAIL | PASS | PASS | GENERATIVE | PASS | `KORPUS_CETAK` |
| **`BIF-1692-ADAT`** | **`DAMPED_OR_POST_HOC_CONTROL`** *(Teredam Sebagian)* | PASS | PASS | PARTIAL | LOCAL_DEFECTION_THEN_DAMPED | FAIL | `HTR_UNCHECKED` |
| **`BIF-1738-BAWAH`** | **`DAMPED_OR_POST_HOC_CONTROL`** *(Risiko Post Hoc)* | PASS | PASS | **FAIL** | NO_CAUSAL_LINK_TO_1740_WAR | **FAIL** | `GT_PAGEXML_NA` |

### Rincian Audit Bacaan Dekat Arsip Primer

1. **`BIF-1686-BANTEN` — `PREVENTIVE_BUTTERFLY` (Lulus Kuat Proposisi 2 Lorenz):**
   - Pelarian malam dua pangeran Bengkulu (*Sungai Lemau* & *Sungai Itam*) dari Silebar saat dipaksa *jenang* Banten `Karia Sutra Gistra` ikut ke Jawa ([the-origins-of-the-british-empire-in-asia.md](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/docs/the-origins-of-the-british-empire-in-asia.md#L8286-L8298), `BL IOR G/35/1`, 18 Jan 1686) dicatat langsung oleh saksi sejaman sebagai pematah seluruh ekspedisi `3.000` serdadu Banten–VOC (*"their escape broake ye neck of their designe"*). Ini contoh paling jernih **Proposisi 2 Lorenz**: kepakan kecil justru **mencegah** jatuhnya *York Fort* Bengkulu.
2. **`BIF-1705-KERBAU` — `GENERATIVE_BUTTERFLY` (Provisional `HTR_UNCHECKED`):**
   - [linimasa_htr_batch_carbouw_parampoan_1683_1707.csv](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/data/research/linimasa_htr_batch_carbouw_parampoan_1683_1707.csv#L6) (`NA 8498_0357` L8–26, 30 Mar 1705) merekam hubungan sebab-akibat langsung: denda oleh *Panglima Zilida* atas `1` kepala kerbau (*Cousijn van Radja Carbo*) dan pembelian `1` budak (*Nachoda Maharadja*) membuat rakyat Sungai Pagu dan XIII Koto marah dan menghancurkan negeri Salido (*"om alle welke handelingen ... verbittert zijn geworden en gem: negorije Zilida verdistrueert hebben"*). Lulus `L1–L5`, namun berstatus provisional `L6 = HTR_UNCHECKED` hingga citra pindai NA diperiksa.
3. **`BIF-1793-BERGMAN` — `GENERATIVE_BUTTERFLY` (Aktor Tunggal, Dipisah dari `1738`):**
   - Pembelotan `1` pegawai VOC (`Nicolaas Bergman`, Des 1793, [Padang in het laatst der XVIIIe.md](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/docs/Padang%20in%20het%20laatst%20der%20XVIIIe.md#L2566-L2947)) yang memandu korsar Prancis *Le Même* menduduki Padang ±2 minggu dipisahkan 55 tahun dari peristiwa `1738` agar tidak menciptakan ilusi kesinambungan lintas setengah abad.
4. **`BIF-1674`, `BIF-1681-EKO`, & `BIF-1718-TIMUR` — `COMPOUND_OR_ELITE_BIFURCATION` (Proposisi 1 Lorenz):**
   - Ketiganya menunjukkan **amplifikasi kumulatif** sebagaimana ditekankan Proposisi 1 Lorenz: wafatnya *Agmetchia* (`17 Nov 1674`) baru berujung ke Batang Kapas–Limo Kaum–EIC (`1686`) karena berinteraksi dengan masuknya EIC pasca-Banten (`1682`); gempa `15 Des 1681` + banjir `16 Des 1681` ([bencana-alam-ekstraktif-salido-dan-pantai-barat-sumatera-1673-1738.md](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/docs/bencana-alam-ekstraktif-salido-dan-pantai-barat-sumatera-1673-1738.md#L26-L88)) menumpuk dengan kematian tukang genteng (`1682`), hujan `1690` (`150` budak sakit), dan korupsi hingga tutup fase I (`1695`); sementara *Putri Djamilan* & *Radja Ketjil* (`1717–1718`) bertumpu pada regicide Johor `1699` dan dinamika panjang Rembau (`1684–1785`).
5. **`BIF-1636` & `BIF-1663` — `MACRO_OR_INSTITUTIONAL_CASCADE` (Bukan Kupu-Kupu Mikro):**
   - Keduanya gagal di `L1` karena pemicunya berskala **makro-geopolitik** (wafatnya dua Sultan Aceh berturut-turut, Perang Perak `1651`, beban Traktat `1659` `49.518¾ Real`) atau **umpan balik hukum institusional** (*Stadhouder* `1667` → *Legal Boomerang* `1686` → Nias `1693`). Keduanya penting sebagai **latar ketidakstabilan (`L2`)**, bukan kepakan mikro itu sendiri.
6. **`BIF-1692-ADAT` — `DAMPED_OR_POST_HOC_CONTROL` (Gangguan Teredam Sebagian):**
   - Pembacaan dekat [NL-HaNA_1.04.02_8496_0078.txt](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/data/research/htr_extracts/NL-HaNA_1.04.02_8496_0078.txt#L18-L32) dan [NL-HaNA_1.04.02_8496_0081.txt](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/data/research/htr_extracts/NL-HaNA_1.04.02_8496_0081.txt#L2-L24) memperlihatkan hasil bernuansa: penggeledahan rumah *Radja Parampoan* di Air Haji oleh Resident Boxel (`25 Apr 1692`) disertai upaya penangkapan `Pardana Mantri` memang memicu pembelotan `Pardana Mantri` bersama **`300` rumah tangga** ke pihak Inggris (`L28`), namun amarah *Panglima Radja* Padang (*"op syn vinger bytende"*) dan *Radja Parampoan* berhasil **diredam (`diverteren`)** oleh dewan Padang sehingga tidak berubah menjadi perang terbuka Padang–Indrapura.
7. **`BIF-1738-BAWAH` — `DAMPED_OR_POST_HOC_CONTROL` (Kontrol Negatif / Risiko *Post Hoc*):**
   - [NL-HaNA_1.04.02_8536_0218_GT.txt](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8536_0218_GT.txt#L17-L28) (`GT_PAGEXML_NA`) sahih mencatat pelarian `4` budak Madagaskar (`Jan 1738`) kembali ke tambang mencari istri mereka (*agensi subaltern*), dan `1` orang tertangkap kembali. Namun pemeriksaan dekat atas [NL-HaNA_1.04.02_8539_0116.txt](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/data/research/htr_extracts/NL-HaNA_1.04.02_8539_0116.txt#L1-L26) (ambruknya tembok selatan Kroonenburg `18 Apr 1739`), [NL-HaNA_1.04.02_8542_0568.txt](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/data/research/htr_extracts/NL-HaNA_1.04.02_8542_0568.txt#L1-L10), dan [GM_10.txt](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/docs/GM/GLOBALISE/GM_10.txt#L32147-L32170) menunjukkan **nol tautan kausal** antara `4` budak Madagaskar dan perang `1740–1741`. Sebaliknya, `GM_10` ([L32161–32164](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/docs/GM/GLOBALISE/GM_10.txt#L32161-L32164)) secara eksplisit menyatakan bahwa perang `1740–1741` dipicu **kabar Perang Jawa (*"uyt de gerugten nopens den oorlog op Java, gevoegd bij haaren swacken toestand"*)**. Maka klaim kausal `1738 → 1740` gugur di `L3` dan ditetapkan jujur sebagai **krisis paralel pasca-likuidasi**.

---

## 4. Kesimpulan Uji Lorenz

> **Apakah peristiwa sekecil apa pun bisa menyebabkan peristiwa besar di masa depan?**
> Menurut teks asli Edward N. Lorenz (`1963`, `1972`, `1993`): **bisa mengubah urutan peristiwa (*sequences*)—bukan frekuensi jangka panjang—jika dan hanya jika sistem berada dalam kondisi sensitif tak-stabil (`L2`) serta tersedia mekanisme amplifikasi nyata (`L3`).** Namun secara setara, kepakan mikro juga dapat **mencegah** krisis (`BIF-1686-BANTEN`, Proposisi 2) atau **diredam** oleh sistem (`BIF-1692-ADAT`), dan kedekatan waktu belaka tanpa mekanisme arsip (`BIF-1738-BAWAH` → perang `1740`) wajib ditolak sebagai *post hoc*.

---

## 5. Implikasi Protokol `L1–L6` bagi Gerbang Audit Model 2 Rantai Markov & Model 3 Hawkes

Protokol falsifikasi enam kriteria (`L1–L6`) berbasis Lorenz (`1963`, `1972`, `1993`) di atas bukan hanya alat uji narasi kualitatif, melainkan **jembatan arsip-kausal** yang menutup celah interpretasi pada dua model kuantitatif yang telah dibangun dalam repositori ini: **Model 2 (Rantai Markov)** dan **Model 3 (*Hawkes Self-Exciting Process*)**.

### 5.1 Pemetaan Lintas-Model (`L1–L6` × Model 2 Markov × Model 3 Hawkes)

| Kriteria Uji (`L1–L6`) | Fungsi pada Model 2 (Rantai Markov) ([model2_markov_audit.json](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/data/export/model2_markov_audit.json)) | Fungsi pada Model 3 (*Hawkes Process*) ([HAWKES_BASELINE_V2A_ONTOLOGY_CAUSAL_BOUNDARY.md](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/docs/thesis/pilot_annotation/hawkes_baseline_v2/HAWKES_BASELINE_V2A_ONTOLOGY_CAUSAL_BOUNDARY.md)) |
| :--- | :--- | :--- |
| **`L1` Skala Pemicu Mikro** | Membedakan perpindahan status yang dipicu guncangan makro (`BIF-1636`) dari gejolak lokal | Mencegah pencampuran guncangan eksogen makro dengan eksitasi endogen antar-kejadian |
| **`L2` Kondisi Awal Tak-Stabil** | Menguji apakah sel transisi diam (`S_t → S_t`) berada di ambang ketegangan laten atau stabilitas nyata | Menjelaskan mengapa parameter latar (*baseline intensity* `μ(t)`) tidak stasioner di era transisi |
| **`L3` Mekanisme Amplifikasi Terlacak** | **Pagar anti-*post hoc***: mencegah pembacaan `P(S_{t+1} \| S_t)` sebagai hubungan sebab-akibat otomatis | **Operasionalisasi arsip syarat `E_confounding` & `E_identification` pada `G_causal = 0`** (memisahkan klaster eksogen dari eksitasi endogen) |
| **`L4` Disproporsi & Arah (Generatif vs Preventif)** | Membaca arah hasil tanpa menyamakan kegagalan eskalasi dengan ketiadaan agensi | **Kritik kernel positif (`α ≥ 0`)**: membuka perlunya mekanisme *inhibitory / preventive excitation* (Proposisi 2 Lorenz) |
| **`L5` Kontrol Peredaman & Kontrafaktual** | Membongkar isi transisi bertahan seperti `voc_alliance → voc_alliance (100/142)` (memuat kasus *damped* `BIF-1692-ADAT`) | Menyediakan **kasus kontrol negatif** agar uji residual tidak bias seleksi (*confirmation bias*) |
| **`L6` Bobot Epistemik Arsip** | Menjaga pemisahan set penuh (`corpus_345_all_including_htr_unchecked`) vs set sumber terverifikasi pada [audit_model2_markov_transitions.py](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/tools/audit_model2_markov_transitions.py) | Mengunci syarat sumber `G_sourcecrit` & gerbang `R-O1..R-O10` (`0/10 PASS` pada [HAWKES_BASELINE_V2_RECONSIDERATION_READINESS_DECISION.md](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/docs/thesis/pilot_annotation/hawkes_baseline_v2/HAWKES_BASELINE_V2_RECONSIDERATION_READINESS_DECISION.md)) |

### 5.2 Model 2 (Rantai Markov): Mencegah Membaca Peluang Transisi sebagai Hukum Kausal
Sebagaimana dicatat dalam peringatan resmi [model2_markov_audit.json](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/data/export/model2_markov_audit.json#L2-L60), matriks transisi *pooled* bekerja di atas asumsi *memoryless* dan sangat peka terhadap ketimpangan sampel (`relapse_aceh = 0`). Penerapan `L1–L6` memberi dua koreksi praktis:
1. **Membedah sel berfrekuensi tinggi (`L3`):** Angka transisi besar seperti `internal_conflict → voc_alliance` (`32/54`) atau `voc_alliance → internal_conflict` (`28/142`) hanya merekam **urutan label administratif**, bukan mekanisme kausal. Wajib lolos `L3` sebelum sepasang transisi ditafsirkan sebagai dampak langsung.
2. **Membuka "kotak hitam" transisi diam `S_t → S_t` (`L2` & `L5`):** Pada sel `voc_alliance → voc_alliance` (`100/142`), matriks Markov melihat kestabilan statis. Namun uji `L5` menampakkan bahwa di balik label yang tidak berubah itu tersembunyi **gangguan yang diredam diplomasi** (`BIF-1692-ADAT`: amarah *Panglima Radja* diredam oleh dewan Padang) maupun **kupu-kupu preventif** (`BIF-1686-BANTEN`: pelarian malam 2 pangeran menggagalkan ekspedisi `3.000` serdadu Banten–VOC).

### 5.3 Model 3 (Hawkes Process): Operasionalisasi Arsip untuk `G_causal = 0` & Kritik Kernel Positif
Pada [HAWKES_BASELINE_V2A_ONTOLOGY_CAUSAL_BOUNDARY.md](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/docs/thesis/pilot_annotation/hawkes_baseline_v2/HAWKES_BASELINE_V2A_ONTOLOGY_CAUSAL_BOUNDARY.md#L15-L74), pemodelan Hawkes secara ketat dibatasi oleh identitas terlarang `N_corpus(t) ≠ H(t)` (`G_ontology = 0`, `G_causal = 0`) dan gerbang kesiapan `R-O1..R-O10` (`0/10 PASS`). Protokol `L1–L6` menjawab langsung mengapa penyaringan arsip wajib mendahului estimasi parameter titik-waktu:
1. **Mengapa kedekatan waktu menipu estimasi eksitasi (`L3` vs `E_confounding`):** Pada kasus **`BIF-1738-BAWAH`**, pelarian `4` budak Madagaskar (`Jan 1738`) berada dalam jendela waktu yang dekat dengan pecahnya perang lokal `1740–1741`. Estimator Hawkes klasik cenderung menangkap kedekatan jarak waktu tersebut sebagai potensi *self-excitation* (`α`). Namun uji `L3` lewat bacaan dekat [GM_10.txt](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/docs/GM/GLOBALISE/GM_10.txt#L32161-L32164) memperlihatkan bahwa pemicu perang `1740–1741` bersifat **eksogen** (*"uyt de gerugten nopens den oorlog op Java, gevoegd bij haaren swacken toestand"*). Tanpa saringan `L3`, variasi eksogen akan keliru terbaca sebagai penularan endogen.
2. **Batas kernel positif `α ≥ 0` terhadap Proposisi 2 Lorenz (`L4`):** Hawkes klasik hanya memodelkan eksitasi positif (kejadian masa lalu selalu *menaikkan* intensitas kejadian berikutnya). Temuan **`BIF-1686-BANTEN`** memperlihatkan bahwa satu kejadian mikro di lapangan justru dapat **memadamkan** intensitas konflik bersenjata berskala besar (*inhibitory / preventive excitation*). Apabila pemodelan titik-waktu suatu saat dilanjutkan sesudah syarat `G_sourcecrit` terpenuhi, arsitekturnya perlu mempertimbangkan dinamika bertanda (*signed / inhibitory*) alih-alih mengasumsikan semua gangguan bersifat eksitatif.
