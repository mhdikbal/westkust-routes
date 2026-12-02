# BASELINE RILIS GRAPH, KORPUS SURAT DAGHREGISTER, GELAR PENGUASA LOKAL, DAN BACKLOG UX BANDA SAPULUAH

## Nama pekerjaan lanjutan

`HETPAINAN_RELEASE_BASELINE_GRAPH_LETTER_CORPUS_AND_BANDA_UX_PASS`

## Tujuan dokumen

Dokumen ini menjadi handoff tunggal untuk:

1. mencatat temuan overlap marker Banda Sapuluah sebagai backlog UX;
2. merancang pane interaksi khusus Banda Sapuluah tanpa mengubah makna visual;
3. menetapkan baseline final yang layak dibawa menuju rilis;
4. menjelaskan progres graph 70 node / 101 edge dan batas integrasinya;
5. mengaudit apakah kumpulan surat Daghregister telah terkumpul sesuai daftar kerja;
6. menyusun daftar nama dan gelar penguasa lokal dari sumber yang sudah tersedia;
7. membedakan nama orang, gelar adat/lokal, eksonim VOC, jabatan administratif, dan normalisasi editor;
8. menyiapkan instruksi satu putaran untuk Claude Code tanpa mengulang penelitian yang sudah selesai.

Dokumen ini bukan izin otomatis untuk commit, push, merge, deploy, publish, Graphify, person merge, place merge, EVK2, event insertion, atau perubahan baseline graph dan linimasa.

---

# 1. Status baseline final sebelum rilis

## 1.1 Aplikasi dan tes

```text
MAP_APP_TEST_STATUS = MAP_APP_360_TESTS_READY
BROWSER_POPUP_STATUS = BROWSER_POPUP_SMOKE_TEST_PASSED
DJANGO_TESTS_TOTAL = 360
DJANGO_TESTS_FAILED = 0
DJANGO_TESTS_ERRORS = 0
DJANGO_TESTS_SKIPPED = 4
BROWSER_POPUP_CHECKS = 15/15
```

Kebijakan UI yang sudah disahkan:

```text
HOVER_ONLY_TOOLTIP = PROHIBITED
CLICK_POPUP = ALLOWED
PERSISTENT_EVIDENCE_PANEL = PREFERRED
DUAL_PIPELINE_PROVENANCE_WARNING = REQUIRED
HAWKES_STATUS = ARCHIVED_EXPLORATORY_DEPRECATED
```

## 1.2 Graph dan linimasa

```text
GRAPH_NODES = 70
GRAPH_EDGES = 101
TIMELINE_CSV_ROWS = 198
TIMELINE_DATABASE_ROWS = 198
GRAPHIFY_LAST_RUN = NOT_IN_CURRENT_PASS
GRAPHIFY_OUT_FILES = 6815 [retain existing baseline unless audit says otherwise]
```

Jangan lagi memakai 141 atau 180 sebagai baseline linimasa efektif. Angka tersebut merupakan baseline tahap sebelumnya.

## 1.3 Source explorer

Sumber yang sudah tersedia pada penjelajah lokal meliputi:

```text
DR1653
DR1672
DR1673
DR1674
DR1675
Plakaatboek / Instrumen hukum VOC
```

DR1673 sudah memiliki locator target:

```text
printed page = 162
PDF page = 171
entry heading = 20 JUNY
letter label = 3de BRIEF
markdown lines = L8334–L8378
```

## 1.4 Database dan API linimasa

```text
POSTGRESQL_ROWS = 198
CSV_ROWS = 198
API_STATUS = VERIFIED_BY_EXISTING_PASS
REDIS_TIMELINE_CACHE = REBUILT_IN_AUTHORIZED_RESEED_PASS
```

Tidak diperlukan reseed baru dalam pekerjaan ini.

---

# 2. Backlog UX: overlap marker Banda Sapuluah

## 2.1 Temuan

Pada zoom sekitar 6, titik Banda Sapuluah dapat tertutup ikon benteng sehingga target klik sulit digunakan. Pada zoom 11–13, titik dan popup bekerja normal.

Status backlog:

```text
backlog_id = UX-MAP-BSP-001
name = MAP_LOW_ZOOM_HIT_TARGET_OCCLUSION
scope = Banda Sapuluah layer
severity = MODERATE
release_blocker = NO
status = CONFIRMED_NONBLOCKING
```

Bukti smoke test:

```text
BSP-10 Bungo Pasang popup = PASS
corridor popup = PASS
Sungai Tunu + Palangai combined marker popup = PASS
hover tooltip absent = PASS
JS exception = 0
```

## 2.2 Risiko

- Pengguna pada zoom rendah dapat mengira Banda Sapuluah tidak mempunyai titik interaktif.
- Benteng tampak lebih dominan daripada locality yang sedang diteliti.
- Pengguna touch device tidak mempunyai alternatif hover.
- Menaikkan ukuran simbol secara visual dapat memberi kesan bobot historis yang tidak didukung.

## 2.3 Solusi yang dipilih

Gunakan pane interaksi khusus, bukan memperbesar ikon secara global.

```javascript
const bandaInteractionPane = "bandaInteractionPane";

if (!map.getPane(bandaInteractionPane)) {
  map.createPane(bandaInteractionPane);
  map.getPane(bandaInteractionPane).style.zIndex = "660";
  map.getPane(bandaInteractionPane).style.pointerEvents = "auto";
}
```

Semua marker interaktif Banda Sapuluah menggunakan:

```javascript
pane: "bandaInteractionPane"
```

Jika ikon visual tetap tertutup atau terlalu kecil, tambahkan target klik transparan terpisah:

```javascript
L.circleMarker(latlng, {
  pane: "bandaInteractionPane",
  radius: 18,
  opacity: 0,
  fillOpacity: 0,
  interactive: true,
  bubblingMouseEvents: false
});
```

Target transparan harus membuka popup atau detail panel yang sama dengan marker visual.

## 2.4 Batas implementasi

```text
- jangan ubah z-index seluruh marker benteng;
- jangan menambah tooltip hover;
- jangan memperbesar simbol visual sampai mengubah hierarchy peta;
- jangan membuat duplikat popup;
- jangan mengubah graph data;
- jangan menjalankan Graphify;
- jangan mengubah source evidence.
```

## 2.5 Acceptance criteria

```text
A1 marker Banda dapat diklik pada zoom 6
A2 marker benteng tetap dapat diklik
A3 popup yang benar terbuka
A4 tidak ada tooltip hover
A5 tidak ada JS exception
A6 tidak ada visual displacement pada zoom 11–13
A7 target transparan tidak terlihat
A8 keyboard/click contract tetap bekerja jika implementasi mendukung
A9 mobile viewport minimum 320 px tidak horizontal-scroll
A10 map test suite tetap hijau
```

## 2.6 Status rilis

Perbaikan pane adalah peningkatan UX, bukan blocker baseline rilis. Terapkan hanya dalam paket UI terpisah setelah baseline report selesai.

---

# 3. Progres graph yang sudah dibangun

## 3.1 Baseline kuantitatif

```text
70 node
101 edge
```

Graph saat ini sudah cukup sebagai exploration baseline, tetapi belum merupakan representasi lengkap seluruh surat dan 198 peristiwa.

Temuan staging sebelumnya:

```text
- hanya sebagian kecil event production mempunyai crosswalk langsung ke graph;
- banyak evidence mekanisme masih berada pada prototype event;
- source witness dan place mention lebih matang daripada identity merge;
- title lexeme belum boleh diwujudkan sebagai person node;
- TP-C002 tetap Tiku candidate;
- TP-C004 dan FORT:15 tetap kandidat Indrapura terpisah;
- Sultan Buyung hanya comparative research module, bukan node person/event.
```

## 3.2 Kekuatan graph saat ini

1. Sudah memisahkan sebagian besar node orang, tempat, dan hubungan yang didukung sumber.
2. Sudah mempunyai baseline jumlah yang dapat diaudit.
3. Sudah mendukung mode kandidat dan evidence drawer.
4. Sudah dapat dihubungkan dengan source witness dan mechanism annotation tanpa menjadikannya edge historis.
5. Sudah mempunyai batas eksplisit terhadap merge gelar dan identitas.

## 3.3 Kesenjangan graph

```text
GAP-G01 = crosswalk graph–timeline belum mencakup keseluruhan 198 event
GAP-G02 = Indrapura duplicate candidates belum diadjudikasi
GAP-G03 = title occurrence belum dimodelkan secara penuh
GAP-G04 = document witness belum menjadi lapisan graph yang konsisten
GAP-G05 = local offices/titles belum mempunyai ontology final
GAP-G06 = surat kolektif belum selalu memakai many-to-one sender model
GAP-G07 = legal instruments Plakaatboek masih staging
GAP-G08 = 2,850 kandidat instrumen Plakaatboek belum direview
GAP-G09 = nama dan gelar pada daftar eksternal/gambar belum dicross-check
GAP-G10 = release UI belum menunjukkan progress/coverage secara transparan
```

## 3.4 Prinsip pengembangan graph berikut

```text
SOURCE_VOLUME
→ DOCUMENT_WITNESS
→ DOCUMENT_SEGMENT
→ CLAIM / TITLE_OCCURRENCE / PLACE_ASSERTION
→ ACTOR_OR_PLACE_CANDIDATE
→ EVENT_WITNESS_LINK
```

Jangan langsung melompat:

```text
gelar sama → orang sama
dokumen menyebut tempat → polity relation
surat kolektif → satu pengirim person
plakat diterbitkan → aturan dijalankan
```

## 3.5 Coverage yang harus dilaporkan sebelum rilis

Definisikan:

- `N = 70` node graph;
- `E = 101` edge graph;
- `T = 198` event linimasa;
- `T_g` = event dengan crosswalk graph;
- `T_s` = event dengan source witness;
- `D` = document witnesses;
- `D_b` = document witnesses dengan boundary aman;
- `R` = reviewed relations;
- `R_p` = reviewed relations dengan passage locator.

```text
C_event_graph = |T_g| / 198
C_event_source = |T_s| / 198
C_document_boundary = |D_b| / |D|
C_relation_provenance = |R_p| / |R|
```

Untuk rilis, jangan menetapkan minimum palsu. Tampilkan coverage apa adanya.

---

# 4. Status kumpulan surat Daghregister dan sumber terkait

## 4.1 Prinsip register surat

Daftar surat harus memisahkan:

```text
SOURCE_VOLUME
ENTRY
DOCUMENT_WITNESS
DOCUMENT_SEGMENT
SENDER_ASSERTION
RECIPIENT_ASSERTION
TRANSLATION_LAYER
COVER_NOTE
BODY
ENDORSEMENT
```

Satu entry dapat memuat beberapa surat. Satu surat kolektif dapat mempunyai beberapa pengirim. Attribution VOC pada heading tidak otomatis sama dengan pengirim first-person body.

## 4.2 Surat dan dokumen yang sudah terkumpul atau teridentifikasi

### A. Surat Raja Minangkabau dan Pantai Barat, 19 Maret 1668

```text
Document A:
Raja Minangkabau translated letter
key source title form = Coninck

Document B:
collective coastal letter
key source title form = Jan de Pertuan
includes Sulthan Mahomettha van Indrapoura
```

Status:

```text
COLLECTED_OR_LOCATED
DOCUMENTARY_VOICE_REVIEWED
IDENTITY_EQUIVALENCE_NOT_ESTABLISHED
```

### B. Konteks surat Sultan Indrapura 1671

```text
source form = Mohammatsa
OCR date/status = uncertain
```

Status:

```text
CONTEXT_ONLY
NO_IDENTITY_BRIDGE
```

### C. Surat kolektif Indrapura, 3 November 1672

Pembuka:

```text
Sultan Mohammatsa
Radja Zeleman
Radja Mansorsa
20 raedtsheeren van Indrapoera
```

Status:

```text
COLLECTED
COLLECTIVE_SENDER
MANY_TO_ONE_SENDER_MODEL_REQUIRED
```

### D. Tiga surat pada entry 20 Juni 1673

```text
L-1673-06-20-01 = first letter
L-1673-06-20-02 = second letter
L-1673-06-20-03 = 3de BRIEF, printed pp.159–164
```

Surat ketiga memuat episode hubungan dinasti:

```text
Sultan Boejang / Raja Boedjongh
Radja Dewi / Radja Diwy
Sultan Magol
Mahometsia/Mametsia context
```

Locator:

```text
printed page 162
PDF page 171
DR1673.md L8334–L8378
```

Status:

```text
COLLECTED
SOURCE_ADDENDUM_AVAILABLE
DIPLOMATIC_READING_REQUIRES_FOLIO_CHECK_FOR_MIDDLE_PAGES
CLAIM_STATUS_NOT_AUTOMATICALLY_CHANGED
```

### E. Konteks 1674, Jang de Pertuan dan Pangeran Jambi

Status:

```text
LOCATED
HOLDER_UNRESOLVED
JANG_DE_PERTUAN_NOT_EQUAL_TO_JAMBI_PERSON
```

### F. DR1653, Sillida dan Sillebar

Passage material:

```text
25 September 1653 at Sillida
panglima and grooten present
Sillebar/Sillebaer occurrences
Coninck van Sillebaer at L4542–L4543
```

Status:

```text
LOCATED
LIMITED_WEST_COAST_COVERAGE
CONINCK_HOLDER_NOT_MERGED
```

### G. EIC 1686

```text
22 June 1686:
Benjamin Bloome → Edward Mountague
voyage instruction to Indrapura

18 September 1686:
Benjamin Bloome → Samuel Potts and Thomas Stobbs
settlement, consultation, Dutch possession, Malay writing

22 September 1686:
letter to Elias Waff
incomplete image set

Potts letter of the 29th:
not acquired
```

Status:

```text
PARTIAL_EIC_LETTER_SET
IMAGE_DERIVED_TRANSCRIPTION_REQUIRED
COMPOSITE_TEXT_NOT_FINAL_WITNESS
```

### H. Surat Aceh kepada Raja James I, 1612

Status:

```text
SOURCE_REFERENCED_AND_DISCUSSION_AVAILABLE
LOCAL_FILE_AND_EXACT_LOCATOR_MUST_BE_CONFIRMED_IN_REGISTER
```

Isi kerja yang sudah dibahas:

```text
claimed east/west coast territories
including Tiku, Priaman, Salida, Indrapura and others
```

Jangan masukkan sebagai `COLLECTED_VERIFIED` bila file dan locator belum tercatat pada register lokal.

### I. Surat Indrapura dan Raja Parampoean, 1691–1695

```text
Sultan Indrapura request/context involving gunpowder
Raja Parampoean request to return to land/subjects and consult husband
Raja Parampoean request for assistance against English and Raja Adil
```

Status:

```text
PASSAGE_LEVEL_EVIDENCE_AVAILABLE
LETTER_BOUNDARY_AND_METADATA_MUST_BE_CONFIRMED_PER_WITNESS
```

## 4.3 Apakah daftar surat yang diberikan pengguna sudah lengkap?

Jawaban kerja:

```text
CORE_SET_SUBSTANTIALLY_COLLECTED = YES
FULL_LETTER_CORPUS_COMPLETE = NO
```

Yang sudah cukup kuat:

- surat kolektif 1668;
- surat kolektif Indrapura 1672;
- tiga surat 20 Juni 1673;
- sejumlah surat/passage Indrapura 1680-an–1690-an;
- dua surat EIC utama tahun 1686.

Yang masih terbuka:

```text
L-GAP-01 complete letter boundaries for some 1673 subdocuments
L-GAP-02 Potts letter dated the 29th
L-GAP-03 complete Elias Waff letter/image set
L-GAP-04 exact local file/locator for Aceh–James I 1612
L-GAP-05 full witness metadata for 1691–1695 Indrapura letters
L-GAP-06 source-level review of DR1670–1671 bounded gap
L-GAP-07 full document boundary for local translated letters cited by GM/Vogel
L-GAP-08 Nationaal Archief item 11256 still unverified
```

---

# 5. Nama dan gelar penguasa lokal

## 5.1 Prinsip ontologi gelar

Gunakan tiga lapisan:

```text
L1 = Dutch exonym / administrative term
L2 = local or Malay-derived term occurring in source
L3 = modern editorial normalization
```

### L1

```text
Kayser / Keyser / Keijser
Coninck / Koning
Regent
Stadhouder
Gouverneur
```

Status:

```text
OFFICIAL_LOCAL_TITLE = NOT_ESTABLISHED
```

### L2

```text
Sultan
Radja/Raja
Jang/Jan de Pertuan
Syahbandar
Datuk
Panglima
Penghulu / Ponglou / Ponghoulou
Orangkaya
Mantri
Maharadja
```

Kemunculan istilah lokal dalam teks Belanda tidak otomatis membuktikan struktur jabatan yang sama di semua locality.

### L3

```text
Pagaruyung ruler
Raja Alam XXVI/XXVII/etc.
modern standardized spellings
modern role glosses
```

L3 tidak boleh menggantikan source form.

## 5.2 Daftar nama dari sumber proyek yang sudah ditelusuri

### Indrapura

```text
Sultan Mohammatsa / Mahometchia / Mametsia / Mametchia
Radja Zeleman
Radja Mansorsa
Raja Adil
Raja Parampoean
Panglima Radja
Mansoersjah
Raja Manancabo [reported grantor; identity unresolved]
Sultan Boejang / Raja Boedjongh [retrospective dynastic memory]
Raja Dewi / Radja Diwy
Sultan Magol
```

Batas:

```text
source variants are not automatically one canonical person
Mametsa/Mametchia normalization remains researcher-controlled
Magol/Moeghal/Sri Alam identity is rejected as established equivalence
```

### Minangkabau/pedalaman

```text
Ahhmadschaah
Zulthan Califatoela
Siry Sultan Agmetchia
Raja Ibrahim
Ahmad Shah ibn Iskandar candidate
Jang de Pertuan holders
Pagger Oedjong holder [VOC ascription context]
Koninck van Manangcabo [translated local-letter form]
Keyser van Manincabo [VOC form]
```

Tidak ada global person node untuk `Jang de Pertuan`, `Kayser`, atau `Koninck`.

### Painan/Padang dan pantai lainnya

Nama pada daftar visual pengguna harus diperlakukan sebagai **external checklist**, belum otomatis verified register. Gambar menunjukkan bentuk seperti:

```text
Padang:
Sampurna Tombisyo
Orang Kaya Kecil
Khatib Muda
Panglima Serinara
Panglima of Padang
Panglima Raja Darat
Sultan Mametia
Sri Raja Uleebalang Bandara
Raja Nangpadang
Raja Tonakel
Raja Seliman
Raja Mankuta
Governor Putih
Raja Hitam
Panglima Raja Padang

Pariaman:
Raja Tankans
Maraja Desa
Lords of Pariaman

Pagaruyung/Minangkabau:
S. Ahmad Yamtuan Sakti
Raja Alam XXVI / Tuanku Perkasa Alam Pemangku
Sultan Indermasyah
Pemangku Raja Alam XXVII / Tuanku Sultan Raja Bagewang II
Raja Alam XXVIII / Tuanku Sultan Arif Badaeunsyah
Raja Alam XXIX / Tuanku Raja Alam Muningsyah I
```

Status seluruh item visual:

```text
EXTERNAL_LIST_CANDIDATE
SOURCE_AND_LOCATOR_REQUIRED
NO_CANONICAL_MERGE
```

## 5.3 Masalah pada daftar visual

- Daftar mencampur nama personal, gelar, office, dan role gloss Inggris.
- Rentang tahun dapat berasal dari kompilasi modern, bukan passage sumber.
- `Governor Putih` kemungkinan campuran kategori Belanda/terjemahan, bukan gelar adat.
- `Panglima of Padang` adalah role label, bukan source form personal.
- `Lords of Pariaman` adalah collective modern gloss.
- Nomor `Raja Alam XXVI–XXIX` merupakan sistem urutan editorial yang perlu sumber tersendiri.
- Kesamaan `Seliman/Zeleman`, `Mametia/Mametsia`, atau `Sampurna Tombisyo` tidak boleh dimanfaatkan untuk merge tanpa crosswalk passage.

## 5.4 Register yang harus dibuat

```text
actor_candidate_id
source_form
normalized_candidate
name_or_title
title_layer
place_context
first_seen
last_seen
source_id
locator
documentary_voice
verification_status
identity_status
modern_list_match
researcher_decision
```

`name_or_title`:

```text
PERSONAL_NAME
REGNAL_NAME
LOCAL_TITLE
VOC_EXONYM
ADMINISTRATIVE_OFFICE
COLLECTIVE_BODY
MODERN_EDITORIAL_LABEL
UNRESOLVED
```

---

# 6. Baseline rilis yang disarankan

## 6.1 Release label

```text
HETPAINAN_RESEARCH_PROTOTYPE_BASELINE_2026_11
```

## 6.2 Isi baseline

```text
Graph                  = 70/101
Timeline               = 198 CSV/DB
Map tests              = 360 total, 0 failed, 4 skipped
Browser popup smoke    = 15/15 passed
Source explorer        = DR1653, DR1672–1675, Plakaatboek
Title policy           = L1/L2/L3 separation
Kayser policy          = VOC/exonym distinction required
Hawkes                  = archived exploratory deprecated
D4                      = pending
```

## 6.3 Pernyataan rilis

> Baseline ini adalah prototipe riset berbasis sumber untuk menelusuri aktor, tempat, surat, peristiwa, dan hubungan politik Pantai Barat Sumatra. Graph dan linimasa tidak mengklaim kelengkapan korpus atau identitas final. Gelar, nama, relasi, dan event tetap mempertahankan bentuk sumber, provenance, status verifikasi, serta batas interpretasi.

## 6.4 Non-claims

Rilis tidak mengklaim:

```text
- seluruh penguasa lokal telah teridentifikasi;
- graph mencakup seluruh 198 event;
- seluruh surat Daghregister telah dikumpulkan;
- Kayser/Regent/Koning adalah gelar resmi lokal;
- Pagaruyung sama dengan semua mention Minancabo;
- title recurrence berarti person continuity;
- Plakaatboek rules selalu diterapkan;
- Tambo adalah kronologi kontemporer;
- causal mechanisms telah dikonfirmasi secara final.
```

---

# 7. Pekerjaan Claude Code yang diminta

## Scope A — Baseline release report

1. Baca seluruh paket output yang disebut dalam baseline.
2. Verifikasi count 70/101 dan timeline 198 tanpa write.
3. Verifikasi test reports dan smoke-test evidence.
4. Buat release inventory dan non-claims.
5. Jangan menjalankan Graphify.

## Scope B — Graph progress audit

1. Inventaris 70 node dan 101 edge berdasarkan type/status.
2. Hitung berapa node/edge memiliki passage locator.
3. Hitung crosswalk terhadap 198 event.
4. Pisahkan canonical, candidate, staging, and rejected relations.
5. Identifikasi surat/document witness yang belum direpresentasikan.
6. Jangan menambah graph objects.

## Scope C — Letter corpus audit

1. Gabungkan register surat yang sudah ada.
2. Cocokkan daftar surat pengguna dengan register.
3. Beri status `COLLECTED`, `LOCATED`, `PARTIAL_WITNESS`, `NOT_ACQUIRED`, atau `EXTERNAL_LIST_ONLY`.
4. Jangan mengarang metadata.
5. Cantumkan exact source path dan locator.

## Scope D — Local ruler/title register

1. Ekstrak nama dan gelar dari register sumber proyek.
2. Masukkan daftar visual pengguna sebagai external checklist.
3. Jangan melakukan OCR tambahan terhadap gambar bila teks sudah diberikan dalam dokumen ini; gunakan sebagai candidate list saja.
4. Cross-check hanya terhadap sumber lokal yang tersedia.
5. Pisahkan L1, L2, L3.
6. Buat identity decision cards untuk kemiripan nama penting.

## Scope E — Banda UX backlog and pane spec

1. Catat UX-MAP-BSP-001.
2. Buat implementation spec pane dan target klik transparan.
3. Jangan ubah kode pada pass reporting ini.
4. Buat test specification untuk pass implementasi terpisah.

---

# 8. Output wajib

Buat folder:

```text
outputs/hetpainan-release-baseline-and-corpus-audit-v1/<timestamp>/
```

Artefak:

```text
00_RELEASE_MANIFEST.json
01_FINAL_RELEASE_BASELINE.md
02_RELEASE_FILE_AND_RUNTIME_INVENTORY.csv
03_GRAPH_70_101_PROGRESS_AUDIT.csv
04_GRAPH_PROVENANCE_COVERAGE.csv
05_TIMELINE_198_GRAPH_CROSSWALK_SUMMARY.csv
06_LETTER_WITNESS_MASTER_REGISTER.csv
07_LETTER_CORPUS_GAP_REGISTER.csv
08_LOCAL_RULER_AND_TITLE_REGISTER.csv
09_TITLE_LAYER_L1_L2_L3_AUDIT.csv
10_EXTERNAL_VISUAL_LIST_CROSSWALK.csv
11_IDENTITY_SIMILARITY_DECISION_CARDS.md
12_BANDA_SAPULUAH_UX_BACKLOG.md
13_BANDA_INTERACTION_PANE_SPEC.md
14_BANDA_PANE_TEST_SPEC.md
15_RELEASE_NON_CLAIMS_AND_LIMITATIONS.md
16_RESEARCHER_DECISION_CARDS.md
17_RELEASE_GATE_TEST_REPORT.md
18_FINAL_HANDOFF.md
```

---

# 9. Release gates

1. Graph count = 70/101.
2. Timeline CSV = 198.
3. Timeline DB = 198.
4. Django suite = 360, 0 fail, 4 skip.
5. Browser smoke = 15/15.
6. Graphify not run.
7. Source explorer HTTP 200.
8. Letter register has no invented metadata.
9. Every collected letter has source/locator or explicit pending status.
10. Visual list entries marked external candidates.
11. Kayser/Regent/Koning not marked official local titles.
12. Local titles preserve source forms.
13. No global Kayser/Jang de Pertuan person.
14. TP-C002 remains Tiku candidate.
15. TP-C004 and FORT:15 remain unmerged.
16. D4 remains pending.
17. Banda backlog recorded.
18. Pane spec does not alter historical meaning.
19. No graph/timeline write.
20. No commit/push/merge/deploy/publish.
21. Secret scan clean.

---

# 10. Stop conditions

Berhenti jika:

1. baseline count conflict ditemukan;
2. source register tidak dapat direkonsiliasi tanpa dugaan;
3. visual candidate membutuhkan source yang tidak tersedia;
4. graph modification diperlukan;
5. seluruh artefak dan gates selesai.

Gunakan `PARTIAL` bila register surat atau nama tidak dapat diselesaikan karena sumber belum tersedia. Jangan mengisi gap dengan inferensi.

---

# 11. Instruksi langsung untuk Claude Code

> Jalankan satu `HETPAINAN_RELEASE_BASELINE_GRAPH_LETTER_CORPUS_AND_BANDA_UX_PASS`. Ini adalah audit rilis dan handoff, bukan pass implementasi graph. Gunakan seluruh paket output yang sudah selesai sebagai read-only input. Verifikasi baseline efektif: graph 70/101, timeline CSV/DB 198, suite map_app 360 tes dengan 0 gagal dan 4 skip, browser popup smoke 15/15, source explorer DR1653 dan DR1672–1675 serta Plakaatboek, dan Graphify tidak dijalankan pada pass terakhir. Catat temuan overlap marker Banda Sapuluah sebagai `UX-MAP-BSP-001` dan buat spesifikasi pane interaksi khusus dengan z-index terbatas serta target klik transparan, tanpa mengubah kode. Audit progres graph: jenis node/edge, provenance locator, crosswalk terhadap 198 event, candidate/staging boundaries, dan document-witness gaps. Jangan menambah node/edge. Gabungkan seluruh daftar surat yang sudah terkumpul dari Daghregister, Generale Missiven, EIC, dan sumber lokal lain; bedakan `COLLECTED`, `LOCATED`, `PARTIAL_WITNESS`, `NOT_ACQUIRED`, dan `EXTERNAL_LIST_ONLY`. Jangan mengarang sender, recipient, date, atau boundary. Buat register nama dan gelar penguasa lokal. Terapkan ontology L1 Dutch exonym/administrative term, L2 local/Malay-derived term in source, dan L3 modern editorial normalization. Kayser, Regent, Koning/Coninck, Stadhouder, dan Gouverneur tidak boleh ditandai sebagai gelar resmi lokal tanpa endonym evidence. Syahbandar, Datuk, Panglima, Penghulu, Orangkaya, Mantri, Raja, Sultan, Maharaja, dan Jang de Pertuan masuk L2 ketika bentuk itu memang ada dalam sumber, tetapi tidak boleh diasumsikan mempunyai fungsi identik di semua locality. Masukkan daftar visual pengguna untuk Padang, Pariaman, dan Pagaruyung hanya sebagai `EXTERNAL_LIST_CANDIDATE`; cross-check terhadap sumber lokal, jangan merge berdasarkan kemiripan. Khususnya audit Mametia/Mametsia, Seliman/Zeleman, Sampurna Tombisyo, Panglima Raja Padang, Raja Alam numbered sequence, dan gelar-gelar kolektif. Buat release baseline report, non-claims, coverage formula, decision cards, dan final handoff. Pertahankan TP-C002 sebagai Tiku candidate, TP-C004/FORT:15 tanpa merge, D4 pending, Sultan Buyung sebagai comparative module, dan gelar bukan person node. Jangan menjalankan Graphify, reseed, Redis clear, source acquisition, identity/place merge, EVK2, event insertion, reviewed relation, commit, push, merge, deploy, atau publish. Buat artefak 00–18, jalankan 21 release gates, dan berhenti.

---

# 12. Terminal status

```text
HETPAINAN_RELEASE_BASELINE_READY
HETPAINAN_RELEASE_BASELINE_PARTIAL
HETPAINAN_RELEASE_BASELINE_BLOCKED
HETPAINAN_RELEASE_BASELINE_FAILED
```

`READY` berarti baseline rilis, progres graph, register surat, register nama/gelar, dan backlog UX telah terdokumentasi untuk keputusan peneliti. READY tidak berarti seluruh surat telah diperoleh atau seluruh kandidat nama telah diadjudikasi.
