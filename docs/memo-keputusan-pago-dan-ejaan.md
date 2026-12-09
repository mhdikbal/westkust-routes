# Memo Keputusan Penelitian: Pembacaan "revier Pago" dan Aturan Penautan Ejaan Berbeda

> **Status dokumen: rekomendasi model, bukan keputusan peneliti.**
> Dokumen ini menyiapkan analisis bukti, evaluasi kelemahan, opsi keputusan, dan draf perubahan teks (`diff`) untuk dua keputusan yang menunggu persetujuan peneliti. Tidak ada perubahan yang diterapkan pada benih (`adat_tree_seed.json`), skema, CSV, kode visualisasi, atau tes. Status `HYPOTHESIS_RESEARCHER` hanya boleh ditetapkan oleh peneliti sendiri.

---

## Butir 1: Apakah `"revier Pago"` (DR1673 L8414–8421) = Sungai Pagu naik dari `CANDIDATE_READING` menjadi glosa peneliti?

### 1.1 Bukti pendukung yang ada di repo (kutipan dan lokator terverifikasi)

1. **Surat ke-3 raja-raja Indrapura (DR1673, 20–21 Juni 1673)** — pernyataan satu pihak yang bermusuhan dengan Siry Narra:
   - `docs/DR/DR1673.md` L8420–8421:
     > `"het geslaghte van Mamma Siry Narra is oorspronckelyck van de luyden uyt hetgeberghteaende revierPago,dieopSillidasyngekomen;"`
   - `docs/DR/DR1673.md` L8436–8438 (16 baris kemudian dalam surat yang sama, menyebut raja yang dilayani Siry Narra):
     > `"een goet herte toe draeght, omdat hy, een dienaervanRadja"` ... `"Zongipago"` (baris tabel L8438: `Zongipago synde, soo groot geworden is.`).
2. **Surat empat raja Painan / Bandar X (DR1663, 4 April 1663)** — bukti praktik penerjemahan VOC di korpus primer:
   - `docs/DR/DR1663.md` L7019–7020:
     > `"een weynig goud van de revier Pagoe, omtrent de wichte van twee teyl en een quart"`
   - `docs/DR/DR1663.md` L7034–7035:
     > `"een weynig boatana van de revier Pagoc"` (ejaan OCR `Pagoc` untuk `Pagoe`).
3. **De Leeuw 1926** (`docs/HetPainanschContract.md`):
   - L702–703:
     > `"Ten Noorden van Indrapoera lag het rijk van Painan of Salida, ook genaamd het gebied van JSongipagou."` (ejaan OCR `JSongipagou`).
   - L1515–1516:
     > `"Siere Nare te Bongepassang ongeveer vierhonderd Songipagouers verzameld had"`
4. **Vogel, *Reisebeschreibung*** (`docs/bsb10468472.txt`, catatan perjalanan sezaman ~1690-an):
   - L23659–23661:
     > `"regieret durch den Gouverneur Sire Narra und 8. Pongoulous, als 4. die gebürtig sind aus Songy Pagoe"`
   - L23673–23675 (konteks emas dari Sungai Pagu di belakang Sillida):
     > `"das Gold aber wird durch eine drey tägige Reise auf dem Wege nacher Cambangh von Songy Pagoe abgebracht"`
5. **Westenenk** (`docs/westenenk_nagari.md`):
   - L1613:
     > `"Toeankoe Sambah di Soengai Pagoe"` (konteks tradisi adat bagi sebutan pemimpin Sungai Pagu; tidak menyebut Siry Narra ataupun `revier Pago`).
6. **Klaim Wells 1976 yang tercatat di `data/research/adat_tree/secondary_claims.json`**:
   - `W-SRI-NARA-BUNGA-PASANG` (hlm. 75): `"leaving Adilas in the care of Sri Nara, the influential chief of Bunga Pasang."`
   - `W-ADILAS-INDRAPURA-PLAN` (hlm. 75): `"leaving Adilas in the care of Sri Nara, the influential chief of Bunga Pasang. It was evidently the Company's broader aim to resuscitate the kingdom of Inderapura, incorporating Adilas, under Sultan Muhammad Syah."`
   - `W-BANDAR-X-STRUCTURE` (hlm. 75): `"This extensive pepper area, which included Painan and Salida and composed the territory between Inderapura and Padang, consisted, as the name suggests, of ten districts, each under a chief."`
   - *Catatan cakupan*: klaim Wells yang tercatat di `secondary_claims.json` tidak menyebut nama "Sungai Pagu" atau "revier Pago" secara langsung; ia hanya menempatkan Sri Nara sebagai kepala Bunga Pasang di kawasan Salida/Bandar X.

### 1.2 Pengujian argumen bahasa dan kelemahannya

- **Argumen bahasa**: Unsur `Songy`/`Zongi` dalam ejaan VOC (`Songy Pagou`, `Songy Pagoe`, `Zongipago`) adalah kata Melayu *sungai*. Jika juru bahasa VOC menerjemahkan unsur *sungai* ke Belanda *revier* (`rivier`), nama *Sungai Pagu* keluar secara harfiah sebagai `"revier Pago"` atau `"revier Pagoe"`. Pola terjemahan ini tampak jelas pada surat empat raja Painan tahun 1663 (`DR1663` L7019–7020: `"goud van de revier Pagoe"`), yang sejalan dengan keterangan Vogel (`docs/bsb10468472.txt` L23673–23675) bahwa emas dibawa dari `Songy Pagoe`. Dalam DR1673 sendiri, `"revierPago"` (L8421) dan `"Radja Zongipago"` (L8437–8438) muncul berdekatan dalam satu surat mengenai tokoh yang sama (Siry Narra).
- **Kelemahan yang harus diperhitungkan**:
  1. **Kemungkinan sungai lain bernama Pago**: Kesamaan bentuk kata tidak menutup kemungkinan penerjemah merujuk sungai lokal lain bernama Pago (atau nama yang terdengar mirip) di pedalaman Salida/Indrapura.
  2. **Hulu sungai vs wilayah politik**: Frasa `"de luyden uyt hetgeberghteaende revierPago"` menunjuk orang pegunungan di tepi/hulu sungai Pago, sedangkan `"Radja Zongipago"` menunjuk raja suatu wilayah politik. Keduanya bisa menunjuk hulu sungai di dalam wilayah Sungai Pagu, tetapi teks DR1673 tidak menyatakan batas geografisnya.
  3. **Pemisahan pada indeks edisi DR1673**: Editor edisi cetak DR1673 mengindeks `"Pago (rivier), 163."` (`docs/DR/DR1673.md` L19449) dan `"Soengi-pago, 164."` (`docs/DR/DR1673.md` L19582) sebagai dua entri terpisah tanpa rujukan silang.
  4. **Bias surat satu pihak**: Surat ke-3 DR1673 ditulis lawan politik Siry Narra untuk merendahkan kedudukannya di hadapan Gubernur Jenderal.

### 1.3 Independensi tiap sumber

Sumber yang bersandar pada Dagh-Register tidak dihitung sebagai bukti terpisah:

| Sumber | Status independensi | Peran terhadap butir 1 |
|---|---|---|
| Surat DR1673 (L8420–8421, L8436–8438) | Sumber primer utama (pernyataan satu pihak) | Memuat `"revierPago"` dan `"Radja Zongipago"` dalam satu dokumen. |
| Surat Painan DR1663 (L7019–7020, L7034–7035) | Primer VOC; independen dari redaksi surat 1673, tetapi masih satu tradisi terjemahan DR/VOC | Memperlihatkan penerjemah DR memakai `"revier Pagoe"` untuk daerah emas di belakang Painan. |
| De Leeuw 1926 (`HetPainanschContract.md`) | **Tidak independen dari DR** (disusun dari DR dan jurnal Ketting/Groenewegen) | **Tidak dihitung sebagai saksi terpisah** dari DR. |
| Wells 1976 (`secondary_claims.json`) | **Tidak diverifikasi independen** (memakai arsip VOC/EIC; catatan kaki tidak diperiksa di repo; kutipan tercatat tidak menyebut Sungai Pagu/Pago) | **Tidak dihitung sebagai saksi terpisah**. |
| Vogel (`bsb10468472.txt`, ~1690-an) | **Independen dari DR1673** (catatan perjalanan sezaman) | Saksi terpisah atas keterkaitan Sillida/Sire Narra dengan `Songy Pagoe` dan jalur emas `Songy Pagoe`. |
| Westenenk (`westenenk_nagari.md`) | **Independen dari DR1673** (tradisi adat dan arsip) | Saksi terpisah untuk keberadaan gelar `"Toeankoe Sambah di Soengai Pagoe"`, tanpa menyebut Siry Narra atau `revier Pago`. |

### 1.4 Bukti yang menentang atau ambigu

- **Metode pencarian**: Pencarian pola regex `(?:\b|revier|rivier)pago\b|\bpagoe\b|\bpagou\b|\bpagu\b|zongipago` (tanpa peka kapital) pada 48 berkas korpus yang tersedia di repo (`docs/DR/*.md`, `docs/cd/*.md`, `docs/GM/*.md`, `docs/HetPainanschContract.md`, `docs/bsb10468472.txt`, `docs/westenenk_nagari.md`, `docs/KerajaanAcehZamanSultanIskandarMuda.md`, `docs/BRITISHWESTSUMATRADURINGTHEPRESIDENCYPERIOD.md`, `docs/TheHistoryofSumatra.md`, `docs/DJAJADININGRAT.md`, `docs/biostor-176520.md`, `docs/travelsineastind00bick.md`).
- **Hasil pencarian**: Ditemukan 59 baris cocok; 14 di antaranya memuat bentuk `Pago` tanpa `Songy`/`Sungai`. Sebelas dari 14 baris itu adalah potongan kata *pagoden* (mata uang atau kuil di India/Jepang pada CD3, CD5, CD6, GM1–GM7, dan Vogel L24430, L25935). Tiga sisanya seluruhnya di `docs/DR/DR1673.md` (L8421 `revierPago`, L19449 indeks `Pago (rivier)`, L19582 indeks `Soengi-pago`).
- **Bukti menentang langsung**: **Tidak ditemukan** teks dalam 48 berkas korpus yang menyebut sungai lain bernama "Pago" di pesisir barat Sumatra yang terpisah dari Sungai Pagu.
- **Bukti ambigu yang ditemukan**:
  1. Indeks DR1673 memisahkan `Pago (rivier)` (L19449) dan `Soengi-pago` (L19582).
  2. Lokasi asal/basis Siry Narra disebut berbeda antar-sumber: `revier Pago` → `Sillida` (DR1673 L8421), `negorij Batangkapas` (De Leeuw L1504: `"naar zijn negorij Batangkapas terug te willen keeren"`), dan `Bunga Pasang` (Wells `W-SRI-NARA-BUNGA-PASANG`).

### 1.5 Tiga opsi dan dampaknya

| Opsi | Akibat pada benih (`adat_tree_seed.json`) | Akibat pada tampilan UI | Tes yang perlu diubah |
|---|---|---|---|
| **(a) Naik ke glosa peneliti (`HYPOTHESIS_RESEARCHER`)** | `PLACE:REVIER_PAGO.gloss_status` diubah dari `CANDIDATE_READING` menjadi `HYPOTHESIS_RESEARCHER`; `gloss` dan `note` diperbarui sebagai pernyataan hipotesis peneliti (bukan temuan sumber; tidak pernah `CONFIRMED`). | Panel `revier Pago` menampilkan status `"hipotesis peneliti"` alih-alih `"usulan pembacaan (bukan pernyataan peneliti, belum diputuskan peneliti)"`. | `tests/test_place_note_pago.py` (`test_note_content`, `test_viz_export_keeps_actual_status`), `tests/test_dr1673_letter_statements.py` (`test_pago_note_has_zongipago_evidence_and_stays_candidate`), `tools/adat_viz/ui_check.mjs` (`V-81`); regenerasi `viz_data.json`. |
| **(b) Tetap `CANDIDATE_READING`** | Tidak ada perubahan. | Label tetap `"usulan pembacaan (bukan pernyataan peneliti, belum diputuskan peneliti)"`. Pembacaan silang (`CR01–CR04`, `CR10`) tetap tampil di panel. | Tidak ada. |
| **(c) Tolak pembacaan Sungai Pagu** | `gloss` pada `PLACE:REVIER_PAGO` dihapus rujukannya ke Sungai Pagu (mis. `"sungai 'Pago' (belum diidentifikasi)"`); penautan `PLACE:REVIER_PAGO` di `CROSSREAD_LINKS` perlu ditinjau ulang. | Panel tidak lagi menyebut usulan "Sungai Pagu". | `tests/test_place_note_pago.py`, `tests/test_adat_viz_export.py`, `tools/adat_viz/ui_check.mjs` (`V-81`, `V-88`); regenerasi `viz_data.json`. |

#### Draf `diff` untuk Opsi (a) — teks usulan saja, BELUM diterapkan

```diff
--- a/data/research/adat_tree/adat_tree_seed.json
+++ b/data/research/adat_tree/adat_tree_seed.json
@@ -2664,9 +2664,9 @@
           "quote": "Zongipago"
         }
       ],
-      "gloss": "kemungkinan Sungai Pagu (usulan pembacaan; teks menulis 'Pago', bukan 'Songy Pagou')",
-      "gloss_status": "CANDIDATE_READING",
-      "note": "Usulan pembacaan asisten riset, bukan pernyataan peneliti dan bukan temuan sumber; tidak pernah CONFIRMED. Konteks DR1673: keturunan ('geslacht') Mamma Siry Narra berasal dari orang gunung di sungai 'Pago' yang pindah ke Sillida. Identifikasi dengan Sungai Pagu menunggu keputusan peneliti.",
+      "gloss": "Sungai Pagu (hipotesis peneliti; teks DR1673 L8421 menulis 'revier Pago', L8438 menulis 'Zongipago')",
+      "gloss_status": "HYPOTHESIS_RESEARCHER",
+      "note": "Hipotesis peneliti, bukan temuan sumber; tidak pernah CONFIRMED. Konteks DR1673: keturunan ('geslacht') Mamma Siry Narra disebut dari orang gunung di sungai 'Pago' yang pindah ke Sillida, dan pada surat sama Siry Narra disebut pelayan 'Radja Zongipago'. Sejalan dengan praktik terjemahan 'revier Pagoe' (DR1663 L7019-7020) dan saksi independen Vogel (Songy Pagoe).",
       "place_note_id": "PLACE:REVIER_PAGO",
       "source_form": "revier Pago"
     }
```

### 1.6 Rekomendasi Butir 1

**Rekomendasi model, bukan keputusan peneliti**: pilih opsi **(a) naik ke `HYPOTHESIS_RESEARCHER`** karena penerjemah DR juga memakai `"revier Pagoe"` untuk kawasan emas di belakang Painan (DR1663 L7019–7020), surat DR1673 menyebut `"Radja Zongipago"` bagi tokoh yang sama, Vogel memberi saksi independen atas keterkaitan Sillida–`Songy Pagoe`, dan tidak ditemukan sungai "Pago" lain pada 48 berkas korpus yang dicari.

---

## Butir 2: Bolehkah aturan benih `"ejaan berbeda tidak ditautkan tanpa bukti"` dilonggarkan bagi bentuk yang sudah diberi glosa peneliti?

### 2.1 Daftar pasangan yang terdampak dan bukti pendukung/penentang

Acuan komposisi diambil dari `data/research/adat_tree/empat_raja_pola.csv` (diverifikasi langsung ke korpus DR; *catatan lokator*: pada `FK04`, berkas CSV mencatat `DR1670-1671.md` L44885–44890, sedangkan kutipan `"Sultan Mobammatsa, Radja Zeleman, Radja Mansorsa en de 20 raedtsheeren van Indrapoera"` pada berkas teks berada di `docs/DR/DR1670-1671.md` L45742–45743).

1. **Pasangan 1: `H:RADJA_SELEMAN_1673` (`Radja Seleman`, 1673) ↔ `H:RADJA_SULEMAN_1667` (`Radja Suleman`, 1667)**
   - *Glosa peneliti di benih*: `Raja Sulaiman` (tercatat 2026-12-09 pada `H:RADJA_SELEMAN_1673`).
   - *Bukti pendukung*: Keduanya disebut dalam kelompok penguasa Indrapura (`FK03` DR1666-1667 L14689–14690: `"Sulthan Monghametsa, Radja Malasharsa en Radja Suleman in Indrapoura"`; `FK06` DR1673 L7995–7996: `"Sulthan Mahometsia, Radja Seleman, Radja Malafarcha, Radja Mansourcha ende 20 raetsheeren"`). Ejaan nama yang mirip muncul beruntun di Indrapura: `Radja Soleyman` (DR1663 L7042), `Silleman` (`FK02` DR1664 L2405), `Suleman` (`FK03` 1667), `Zeleman` (`FK04` DR1670-1671 L45742; `FK05` DR1672 L15641), `Seleman` (`FK06` 1673), dan `Tilleman` (`FK07` DR1673 L9794).
   - *Bukti penentang*: Sumber tidak menyatakan bahwa `Suleman` (1667) dan `Seleman` (1673) adalah satu individu. Komposisi kelompok berubah antar-tahun: November 1663 tidak memuat Seleman (`FK01`: `Malafarcha; Sulthan Mametcha; Maradja; Mansiercha`); 1667 hanya tiga nama tanpa Mansourcha (`FK03`); 1670–1672 tanpa Malafarcha (`FK04–FK05`). Jarak 6 tahun tetap menyisakan kemungkinan pergantian pemegang nama/jabatan.

2. **Pasangan 2: `H:RADJA_MANSOURCHA_1673` (`Radja Mansourcha`, 1673) ↔ `H:RADJA_MANSOR_CHIA_1663` (`Radja Mansor Chia`, 1663)**
   - *Glosa peneliti di benih*: `Raja Mansursyah` (tercatat 2026-12-09 pada `H:RADJA_MANSOURCHA_1673`).
   - *Bukti pendukung*: Keduanya berada pada lingkungan raja Indrapura: April 1663 (`DR1663` L7050: `"waerop wy onse soon, Radja Mansor Chia"`), November 1663 (`FK01` DR1663 L4854: `"Maradja en Radja Mansiercha"`), 1670–1672 (`FK04` DR1670-1671 L45742 & `FK05` DR1672 L15641: `"Radja Mansorsa"`), dan 1673 (`FK06` L7996 & `FK07` L9795: `"Radja Mansourcha"`). Variasi `Chia`/`cha`/`sa` lazim dalam ejaan VOC untuk akhiran *-syah*.
   - *Bukti penentang*: Jarak 10 tahun (1663 ke 1673). Pada komposisi 1664 (`FK02`: `Malafarcha; Silleman`) dan 1667 (`FK03`: `Monghametsa; Malasharsa; Suleman`), nama Mansor/Mansourcha tidak disebut. Pada 1663 ia tercatat sebagai utusan (`"onse soon"`) di garis `TITLE:RADJA_MANSOR_CHIA`, sedangkan pada 1673 ia tercatat `NAMED_UNBOUND` dalam pengirim kolektif surat tanpa keterangan penyatuan individu.

3. **Pasangan 3: `H:SULTHAN_MAHOMETSIA_1673` (`Sulthan Mahometsia`, 1673) ↔ `H:SULTHAN_MONGHAMETSA_1667` (`Sulthan Monghametsa`, 1667)** *(serta `H:SULTAN_MAMETCHIA_1663`)*
   - *Glosa peneliti di benih*: Tidak ada glosa peneliti penyatu pada `H:SULTHAN_MAHOMETSIA_1673`; catatan benih justru menulis `"Jangan digabung dengan Mahamed Chia / Mametchia tanpa bukti."`
   - *Bukti pendukung*: Keduanya bergelar `Sulthan` dan berada di posisi pertama daftar raja Indrapura (`FK01`, `FK03`, `FK04`, `FK05`, `FK06`, `FK07`).
   - *Bukti penentang*: Bentuk `Monghametsa` (1667) muncul dalam surat pihak luar (Agha Metcha, Minangkabau) yang menyebut tiga tokoh sebagai `"myn soon en soons sonen"` (`DR1666-1667` L14689) tanpa merinci siapa anak dan siapa cucu. Nama *Muhammad Syah* / *Mahomet* berisiko tinggi menimbulkan pencampuran antar-generasi atau homonim di Indrapura.

4. **Pasangan 4: `H:RADJA_MALAFARCHA_1673` (`Radja Malafarcha`, 1673) ↔ `H:RADJA_MALASHARSA_1667` (`Radja Malasharsa`, 1667)** *(serta `H:RADJA_MALAPHAR_1663` / `Malafarcha` 1663–1664)*
   - *Glosa peneliti di benih*: Tidak ada glosa peneliti yang menyatukan `Malasharsa` dengan `Malafarcha`.
   - *Bukti pendukung*: `Malafarcha` tercatat pada 1663 (`FK01`), 1664 (`FK02`), dan 1673 (`FK06`, `FK07`); pada 1667 `Radja Malasharsa` menempati posisi di antara `Sulthan Monghametsa` dan `Radja Suleman` (`FK03`).
   - *Bukti penentang kuat*:
     1. **Absen pada 1670–1672**: `FK04` (`DR1670-1671` L45742) dan `FK05` (`DR1672` L15641) hanya menyebut `Sultan Mohammatsa, Radja Zeleman, Radja Mansorsa en de 20 raedtsheeren`, tanpa Malafarcha.
     2. **Penanda usia pada 1663**: Pada 4 November 1663 (`DR1663` L4852–4853) dan 1664 (`DR1664` L2401), ia sudah disebut `"den ouden Radja Malafarcha"` (yang tua), sehingga `Malafarcha` pada 1673 bisa merupakan pemegang berikutnya pada garis `TITLE:RADJA_MALAFARCHA`.
     3. **Distorsi konsonan**: `Malasharsa` (1667) memiliki konsonan berbeda (`sh`/`s` vs `f`/`ch`) dan hanya berasal dari surat pihak luar (Agha Metcha).

### 2.2 Perbedaan tautan `POSSIBLE_SAME_HOLDER` (`CANDIDATE`) vs penggabungan pemegang, dan usulan aturan sempit

- **Tautan `POSSIBLE_SAME_HOLDER` berstatus `CANDIDATE`** di `holder_links` **tidak menggabungkan pemegang**: kedua `holder_id` tetap terpisah, `identity_status` tetap `UNRESOLVED`, tidak ada sisi kerabat yang dibuat, dan bidang `basis` wajib menyatakan bahwa sumber tidak menyatakan satu orang. Ini berbeda tegas dari **menggabungkan pemegang**, yang menghapus pemisahan atestasi dan secara diam-diam mengklaim satu individu.
- **Usulan rumusan aturan sempit**:
  > Tautan `holder_links` (`link_type = POSSIBLE_SAME_HOLDER`, `status = CANDIDATE`) antar-ejaan berbeda diizinkan **hanya bila**: (1) salah satu atau kedua pemegang sudah memiliki glosa peneliti eksplisit pada benih, (2) keduanya muncul pada kerajaan dan kelompok jabatan yang sama, dan (3) kedua pemegang tetap terpisah (`identity_status = UNRESOLVED`) dengan keterangan eksplisit bahwa sumber tidak menyatakan satu orang.
- **Dampak pada tes**:
  - *Tes yang berubah (hanya bila Opsi a disetujui)*: `tests/test_adat_tree_contract.py` (`test_seed_resolved_unclear_rows_jamby_agha_metcha_poeti`, L368–370) mengeluarkan `H:RADJA_SULEMAN_1667` dari larangan mutlak `holder_links`, lalu menambahkan asersi bahwa tautan `H:RADJA_SULEMAN_1667` hanya boleh `CANDIDATE` (`POSSIBLE_SAME_HOLDER`) ke `H:RADJA_SELEMAN_1673` sambil menjaga `holder_kind = NAMED_UNBOUND` dan `identity_status = UNRESOLVED`.
  - *Tes yang WAJIB TETAP melarang*: `H:RADJA_MALASHARSA_1667` dan `H:SULTHAN_MONGHAMETSA_1667` tetap dilarang memiliki `holder_links` ke `Malafarcha` atau `Mahometsia`/`Mametchia`.

### 2.3 Tiga opsi dan dampaknya

| Opsi | Pasangan yang ditautkan (`CANDIDATE`) | Akibat pada benih, UI, dan tes |
|---|---|---|
| **(a) Longgarkan secara sempit** | Hanya 2 pasangan berglosa peneliti di kelompok Indrapura: `Seleman 1673 ↔ Suleman 1667` dan `Mansourcha 1673 ↔ Mansor Chia 1663`. | +2 entri `holder_links` (`CANDIDATE`); 0 penggabungan pemegang; garis titik-titik `"mungkin pemegang sama"` tampil di 3D untuk dua pasangan itu; `test_adat_tree_contract.py` L369 diubah khusus untuk `SULEMAN`, sementara larangan `MALASHARSA` dan `MONGHAMETSA` dipertahankan; `viz_data.json` diregenerasi. |
| **(b) Pertahankan aturan saat ini** | 0 pasangan baru. | Tidak ada perubahan benih, UI, atau tes. Glosa peneliti tetap terbaca di catatan teks pemegang 1673, tetapi tidak ada tautan grafis `CANDIDATE` ke atestasi 1663/1667. |
| **(c) Longgarkan penuh** | Semua 4 pasangan (termasuk `Monghametsa 1667 ↔ Mahometsia 1673` dan `Malasharsa 1667 ↔ Malafarcha 1673`). | Menghapus perlindungan tes atas `MALASHARSA` dan `MONGHAMETSA`; berisiko mengaburkan absennya `Malafarcha` pada 1670–1672, keterangan `"den ouden"` 1663, dan risiko homonim `Muhammad Syah`. |

#### Draf `diff` untuk Opsi (a) — teks usulan saja, BELUM diterapkan

```diff
--- a/data/research/adat_tree/adat_tree_seed.json
+++ b/data/research/adat_tree/adat_tree_seed.json
@@ -232,6 +232,20 @@
       "link_id": "LK:AGMETCHIA_1680_KEYSER_1676",
       "link_type": "POSSIBLE_SAME_HOLDER",
       "status": "CANDIDATE"
+    },
+    {
+      "a": "H:RADJA_MANSOR_CHIA_1663",
+      "b": "H:RADJA_MANSOURCHA_1673",
+      "basis": "Kandidat saja (aturan sempit: glosa peneliti 'Raja Mansursyah' dan kelompok raja Indrapura); jarak 10 tahun dan komposisi kelompok berubah; sumber tidak menyatakan satu orang.",
+      "link_id": "LK:MANSOR_1663_MANSOURCHA_1673",
+      "link_type": "POSSIBLE_SAME_HOLDER",
+      "status": "CANDIDATE"
+    },
+    {
+      "a": "H:RADJA_SULEMAN_1667",
+      "b": "H:RADJA_SELEMAN_1673",
+      "basis": "Kandidat saja (aturan sempit: glosa peneliti 'Raja Sulaiman' dan kelompok raja Indrapura); jarak 6 tahun dan komposisi kelompok berubah; sumber tidak menyatakan satu orang.",
+      "link_id": "LK:SULEMAN_1667_SELEMAN_1673",
+      "link_type": "POSSIBLE_SAME_HOLDER",
+      "status": "CANDIDATE"
     },
```

*(Catatan: bila Opsi (a) disetujui, frasa `"TIDAK ditautkan"` pada bidang `note` milik `H:RADJA_SELEMAN_1673`, `H:RADJA_SULEMAN_1667`, dan `H:RADJA_MANSOURCHA_1673` juga perlu disesuaikan agar konsisten dengan tautan `CANDIDATE`, serta `tests/test_adat_tree_contract.py` L369–370 diubah seperti draf berikut.)*

```diff
--- a/tests/test_adat_tree_contract.py
+++ b/tests/test_adat_tree_contract.py
@@ -366,8 +366,11 @@
             self.assertTrue(x["interpretation_caveat"])
             self.assertNotEqual(x["relation_type"], "PARENT_CHILD")
         links = {frozenset((l["a"], l["b"])) for l in self.d["holder_links"]}
-        for hid in ("H:SULTHAN_MONGHAMETSA_1667", "H:RADJA_MALASHARSA_1667", "H:RADJA_SULEMAN_1667"):
-            self.assertFalse(any(hid in pair for pair in links), hid)  # ejaan berbeda tidak ditautkan ke Mametchia/Malafarcha/Silleman
+        for hid in ("H:SULTHAN_MONGHAMETSA_1667", "H:RADJA_MALASHARSA_1667"):
+            self.assertFalse(any(hid in pair for pair in links), hid)  # tetap dilarang tanpa glosa penyatu
+        suleman_links = [l for l in self.d["holder_links"] if "H:RADJA_SULEMAN_1667" in (l["a"], l["b"])]
+        self.assertTrue(all(l["status"] == "CANDIDATE" and l["link_type"] == "POSSIBLE_SAME_HOLDER" for l in suleman_links))
```

### 2.4 Rekomendasi Butir 2

**Rekomendasi model, bukan keputusan peneliti**: pilih opsi **(a) longgarkan secara sempit** dengan menambahkan tautan `POSSIBLE_SAME_HOLDER` berstatus `CANDIDATE` khusus bagi pasangan berglosa peneliti pada kelompok raja Indrapura (`Seleman 1673 ↔ Suleman 1667` dan `Mansourcha 1673 ↔ Mansor Chia 1663`) tanpa menggabungkan pemegang, sambil mempertahankan larangan tes untuk `Malasharsa 1667` dan `Monghametsa 1667`.

---

## Keputusan yang diterapkan (2026-12-09, atas delegasi peneliti)

Peneliti meminta keputusan atas kedua butir dikerjakan. Diterapkan opsi yang direkomendasikan memo:

- **Butir 1 (opsi a):** `PLACE:REVIER_PAGO` naik dari `CANDIDATE_READING` ke `HYPOTHESIS_RESEARCHER` (glosa "Sungai Pagu"). Catatan pada benih memuat kalimat "Ditetapkan atas delegasi peneliti (2026-12-09) ... peneliti dapat membatalkan", dan kalimat itu tampil pada panel. Dukungan: surat DR1673 ("Radja Zongipago" dan "revier Pago" pada satu surat), "Songy" = sungai, "revier Pagoe" pada DR1663 L7019-7020 (surat penguasa Banda X), dan Vogel (Songy Pagoe). Tetap hipotesis, bukan temuan sumber.
- **Butir 2 (opsi a):** dua tautan `POSSIBLE_SAME_HOLDER` berstatus `CANDIDATE`: Suleman 1667 dengan Seleman 1673, dan Mansor Chia 1663 dengan Mansourcha 1673. Pemegang tidak digabung (tetap `UNRESOLVED`), tidak ada sisi kerabat. Larangan tetap berlaku untuk Malasharsa 1667 dan Monghametsa 1667 (tidak ada tautan ke Malafarcha atau Mahometsia/Mametchia).
- **Membatalkan:** hapus dua entri `holder_links` (`LK:MANSOR_1663_MANSOURCHA_1673`, `LK:SULEMAN_1667_SELEMAN_1673`) dan kembalikan status Pago ke `CANDIDATE_READING`; tes dan uji UI terkait diubah kembali (V-81, V-90, dan tes kontrak benih).
