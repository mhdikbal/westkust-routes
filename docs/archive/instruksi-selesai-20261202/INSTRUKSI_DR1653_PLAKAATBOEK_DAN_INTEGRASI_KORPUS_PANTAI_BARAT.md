# INSTRUKSI DR1653, PLAKAATBOEK, DAN INTEGRASI KORPUS PANTAI BARAT

## Nama eksekusi

`DR1653_PLAKAATBOEK_SOURCE_PROCESSING_AND_CORPUS_INTEGRATION_PASS`

## Status resmi sebelum eksekusi

```text
KAYSER_TITLE_ADJUDICATION = IN_PROGRESS / CONTINUE_EXISTING_PASS
DR1672_1675_CORPUS_TRACE = READY
DR1673_SOURCE_EXPLORER = READY
SULTAN_BUYUNG_CAUSAL_SYNTHESIS = READY
GRAPH_BASELINE = 70 nodes / 101 edges
TIMELINE_BASELINE = 141 events
SERVER_8089 = RUNNING
D4 = PENDING
K1–K8 = UNCHANGED UNLESS EXISTING KAYSER PASS COMPLETES
```

Sumber tambahan yang telah disediakan peneliti:

```text
docs/DR1653.md or another local DR1653 file in docs/
docs/Plakaatboek/
```

Putaran ini bukan alasan untuk mengulang adjudikasi Kayser, Sultan Buyung, Tambo, EIC, atau graph–timeline. Tujuannya adalah memproses dua sumber tambahan secara bounded, menghubungkannya ke data yang sudah ada, dan menilai apa yang benar-benar berubah.

---

# 1. Tujuan utama

1. Audit dan profilkan <File>DR1653</File> sebagai tambahan awal untuk urutan Daghregister Pantai Barat.
2. Inventaris dan profilkan seluruh berkas dalam <File>docs/Plakaatboek/</File> tanpa mengasumsikan isinya homogen.
3. Ekstrak passage yang relevan terhadap Pantai Barat Sumatra, Aceh, Minangkabau, Indrapura, Painan, Padang, Tiku, Pariaman, Salida/Sillida, Barus, Bengkulu/Silebar, dan jaringan VOC.
4. Tentukan apakah sumber baru mengubah atau hanya memberi konteks terhadap:
   - penggunaan gelar `Kayser`, `Coninck`, dan `Jang de Pertuan`;
   - mekanisme kontrak, pengakuan, delegasi, dan klaim kedaulatan;
   - daftar surat dan dokumen yang telah dikumpulkan;
   - coverage graph dan 141 linimasa;
   - model `DocumentWitness`, `TitleOccurrence`, dan `LegalInstrument`.
5. Tambahkan volume dan dokumen yang layak ke penjelajah sumber yang sama pada port 8089.
6. Berhenti sebelum baseline graph/timeline write.

---

# 2. Batas keras

Dilarang mengulang:

```text
- inventory Kayser 733 occurrence;
- manual review selected Kayser set;
- DR1673 halaman cetak 162 transcription;
- Sultan Buyung causal synthesis;
- Tambo V2;
- EIC documentary lock;
- coding mekanisme tiga episode;
- graph-timeline staging;
- place adjudication TP-C002, TP-C004, FORT:15;
- source acquisition planning SG-01–SG-11.
```

Dilarang:

```text
identity merge
place merge
new EVK2
reviewed relation
canonical genealogy
baseline graph write
baseline timeline insertion
commit
push
merge
deploy
publish
```

Sumber baru hanya boleh menghasilkan:

```text
SOURCE_PROFILE
PASSAGE_LEDGER
DOCUMENT_WITNESS
LEGAL_INSTRUMENT_CANDIDATE
TITLE_OCCURRENCE
TIMELINE_EVENT_RECOMMENDATION
MECHANISM_EVIDENCE_UPDATE
SOURCE_EXPLORER_ENTRY
RESEARCHER_DECISION_CARD
```

---

# 3. Tahap A — Audit file lokal

## 3.1 DR1653

Cari secara aman:

```text
docs/DR1653.md
docs/DR/DR1653.md
docs/DR/1653.md
docs/DR1653.pdf
docs/DR/DR1653.pdf
docs/DR/1653.pdf
```

Jangan memindahkan apa pun sebelum inventory dan hash dibuat.

Rekam:

```text
file_path
extension
size
sha256
line_count_if_text
page_count_if_pdf
text_layer_status
extraction_method
```

Jika Markdown berada di `docs/DR/`, pindahkan ke `docs/DR1653.md` secara hash-preserving. PDF tetap di `docs/DR/`.

## 3.2 Plakaatboek

Inventaris recursive:

```text
docs/Plakaatboek/
```

Untuk setiap file:

```text
relative_path
file_name
extension
size
sha256
page_count
text_layer_status
language_candidate
printed_year_or_range
volume_or_part
extraction_status
```

Jangan menyimpulkan semua file sebagai plakat dari periode yang sama. Pisahkan:

```text
printed volume
index
register
editorial introduction
legal instrument text
appendix
OCR derivative
duplicate
unknown
```

## 3.3 Duplicate audit

Gunakan hash untuk menemukan:

```text
exact duplicate
same PDF with different name
same Markdown derivative
partial copy candidate
```

Jangan menghapus duplicate. Catat dan pilih one authoritative processing copy.

---

# 4. Tahap B — Profil sumber DR1653

Buat profil:

```text
source_id = DR1653
source_type = PUBLISHED_DAGHREGISTER_VOLUME
year = 1653
repository_path
editorial_layer
entry_structure
page_marker_quality
OCR/MarkItDown quality
documentary_voice coverage
```

## 4.1 Pertanyaan riset DR1653

1. Apakah Pantai Barat Sumatra muncul pada 1653?
2. Apakah Aceh masih diposisikan sebagai pusat klaim/kontrol atas bandar pesisir?
3. Apakah terdapat Minancabo/Manicabo, Pagger Oedjong, atau gelar penguasa pedalaman?
4. Apakah `Kayser`, `Coninck`, atau `Jang de Pertuan` muncul, dan dalam suara siapa?
5. Apakah muncul surat lokal atau hanya narasi VOC?
6. Apakah terdapat kontrak, plakat, larangan dagang, izin, tribut, atau pengutusan?
7. Apakah DR1653 memberi antecedent untuk Painan 1662–1663 atau krisis berikutnya?

## 4.2 Query DR1653

```text
Indrapoera
Indrapoura
Indrapura
Painan
Peynang
Padang
Tico
Ticco
Priaman
Pariaman
Sillida
Salida
Baros
Barus
Bengcoolen
Silebar
Atchin
Achin
Minancabo
Manicabo
Pagger Oedjong
Kayser
Keyser
Keijser
Coninck
Jang de Pertuan
Jan de Pertuan
Sultan
Radja
brief
contract
verbondt
placcaet
ordonnantie
verbodt
tribut
hulde
```

Setiap hit material harus mempunyai exact source form, locator, documentary voice, dan verification status.

---

# 5. Tahap C — Profil Plakaatboek

## 5.1 Jangan memperlakukan Plakaatboek sebagai narasi kronologis

`Plakaatboek` kemungkinan memuat instrumen hukum, keputusan, larangan, tarif, monopoli, prosedur, atau publikasi resmi. Karena itu gunakan model berbeda dari Daghregister.

Tipe dokumen:

```text
PLAKKAAT
ORDONNANTIE
RESOLUTIE
INSTRUCTIE
PUBLICATIE
TARIEF
VERBOD
TRACTAAT_OR_CONTRACT_COPY
APPOINTMENT_OR_COMMISSION
LEGAL_REGISTER_ENTRY
EDITORIAL_SUMMARY
UNKNOWN_LEGAL_TEXT
```

## 5.2 Struktur per instrument

```text
instrument_id
source_volume
printed_page
pdf_page
folio_if_any
instrument_type
instrument_date
publication_date
issuing_authority
recipients_or_scope
places
persons_or_offices
commodities
obligations
prohibitions
sanctions
exceptions
duration
supersedes
source_quote
verification_status
```

## 5.3 Pertanyaan riset Plakaatboek

1. Apakah terdapat instrumen yang mencakup Sumatra's Westkust?
2. Apakah terdapat Painan, Padang, Tiku, Pariaman, Indrapura, Salida/Sillida, Barus, Bengkulu, atau Silebar?
3. Apakah VOC mengatur perdagangan lada, emas, garam, tekstil, senjata, mesiu, budak, kapal, atau akses pelabuhan?
4. Apakah terdapat formula hukum mengenai kontrak dengan elite lokal?
5. Apakah plakat membedakan raja, penghulu, mantri, radja, sultan, atau company officers?
6. Apakah terdapat aturan yang menjelaskan tindakan VOC pada Painan 1662–1663 atau Indrapura 1680-an?
7. Apakah instrumen adalah kebijakan pusat Batavia atau aturan lokal Pantai Barat?

## 5.4 Query Plakaatboek

Gunakan query sumber dan varian ejaan:

```text
Sumatras Westcust
Sumatra's Westkust
Westcust
Painan
Padang
Tico
Priaman
Indrapoera
Sillida
Baros
Bengcoolen
Atchin
Minancabo
peper
pepper
lada
goud
gold
slaven
lijfeigenen
buskruit
kruit
wapenen
schepen
haven
contract
verbondt
placcaet
verbodt
monopolie
boete
confiscatie
```

Query hit bukan legal rule sampai instrument boundary teridentifikasi.

---

# 6. Tahap D — Documentary voice dan legal authority

## 6.1 Daghregister voice

Gunakan schema yang sudah ada:

```text
LOCAL_SENDER_VIA_DUTCH_TRANSLATION
LOCAL_SPEAKER_REPORTED_BY_VOC
VOC_NARRATION
VOC_ADMINISTRATIVE_CLASSIFICATION
VOC_TRANSLATOR_FORMULATION
EDITORIAL_HEADING
PRINTED_INDEX
UNCLEAR_VOICE
```

## 6.2 Plakaatboek authority

Gunakan:

```text
BATAVIA_CENTRAL_AUTHORITY
WEST_COAST_LOCAL_VOC_AUTHORITY
GOVERNOR_GENERAL_AND_COUNCIL
LOCAL_COMMANDER_OR_COUNCIL
REPRODUCED_LOCAL_AGREEMENT
EDITORIAL_COMPILER
UNCLEAR_AUTHORITY
```

Jangan menyamakan issuing authority dengan actor yang disebut dalam text.

## 6.3 Normative vs descriptive

Setiap passage/instrument:

```text
DESCRIPTIVE_REPORT
NORMATIVE_RULE
LEGAL_PROHIBITION
ADMINISTRATIVE_INSTRUCTION
CONTRACTUAL_OBLIGATION
PENAL_SANCTION
HISTORICAL_RECITATION
```

Ini penting agar plakat tidak diperlakukan sebagai bukti bahwa aturan benar-benar dilaksanakan.

---

# 7. Hubungan dengan hasil Kayser

DR1653 dan Plakaatboek tidak boleh membuka kembali inventory 733 occurrence. Buat additive evidence update saja.

Jika ditemukan `Kayser/Coninck/Jang de Pertuan`:

```text
NEW_OCCURRENCE_SOURCE = DR1653_OR_PLAKAATBOEK
ADJUDICATION_STATUS = ADDENDUM_PENDING
```

Periksa:

- documentary voice;
- position;
- holder;
- polity;
- translator mediation;
- legal/narrative function.

Jangan mengubah denominator 57 sebelum occurrence baru direview sesuai rule yang sama. Buat denominator impact preview:

```text
old_N
new_candidate_N
new_material_N
possible_ratio_change
```

Keputusan Kayser lama tetap berlaku sampai addendum disahkan.

---

# 8. Hubungan dengan tiga episode mekanisme

## Painan 1662–1663

DR1653 dapat menjadi antecedent context untuk:

```text
PA-M01 CONTRACTUAL_AMBIGUITY
PA-M03 INTERMEDIARY_GATEKEEPING
PA-M04 DELEGATED_AUTHORITY
PA-M06 ACEH_SUPRAREGIONAL_CLAIM_ONLY
```

Plakaatboek dapat memberi legal-policy context, tetapi tidak otomatis menjadi evidence episode.

## Minangkabau 1679–1685

Relevansi hanya jika terdapat title/recognition precedent yang eksplisit.

## Indrapura 1680–1695

Plakaatboek dapat memberi administrative/legal context untuk:

```text
company competition
trade access
weapons and powder
local authority
contract enforcement
slavery/coerced labour regulation
```

Jangan memproyeksikan aturan umum Batavia ke Indrapura tanpa scope eksplisit.

---

# 9. Daftar surat dan dokumen yang harus diperbarui

Gunakan `LETTER_WITNESS_REGISTER` dari pass Kayser sebagai baseline dan tambahkan hanya dokumen baru yang ditemukan.

Buat register gabungan:

```text
DOCUMENT_WITNESS
LETTER_WITNESS
LEGAL_INSTRUMENT
REGISTER_ENTRY
SOURCE_VOLUME
```

Minimum existing set tetap mencakup:

```text
- surat Raja Minangkabau dan surat kolektif pesisir 19 Maret 1668;
- konteks Mohammatsa 1671;
- surat kolektif Indrapura 3 November 1672;
- tiga surat 20 Juni 1673;
- konteks Jambi 1674;
- EIC letters Juni dan September 1686;
- surat Aceh 1612 jika tersedia lokal;
- surat Sultan/Raja Parampoean 1691 dan 1695;
- Plakaatboek instruments yang lolos materiality review;
- DR1653 local letters or document segments yang ditemukan.
```

Setiap row:

```text
document_id
document_type
source_volume
date
sender_assertions
recipient_assertions
place_scope
documentary_voice
translation_status
boundary_status
verification_status
related_event_ids
related_claim_ids
```

Metadata tidak lengkap tetap `PARTIAL_WITNESS`.

---

# 10. Implikasi pemodelan data

## 10.1 Source layer

```text
SOURCE_VOLUME
SOURCE_FILE
SOURCE_PAGE
SOURCE_CHUNK
```

## 10.2 Document layer

```text
DOCUMENT_WITNESS
DOCUMENT_SEGMENT
LETTER_WITNESS
LEGAL_INSTRUMENT
SENDER_ASSERTION
RECIPIENT_ASSERTION
ISSUING_AUTHORITY_ASSERTION
```

## 10.3 Claim layer

```text
CLAIM
LEGAL_NORM
HISTORICAL_RECITATION
TITLE_OCCURRENCE
PLACE_ASSERTION
ACTOR_ROLE_ASSERTION
```

## 10.4 Event layer

Legal instrument publication is not automatically a historical event in baseline. Use:

```text
TIMELINE_EVENT_RECOMMENDATION
```

only if:

- exact date exists;
- action/material consequence is clear;
- source is verified;
- event adds analytical value.

## 10.5 Graph layer

Allowed staging types:

```text
STG:LEGAL_INSTRUMENT:*
STG:DOCUMENT_WITNESS:*
STG:TITLE_OCCURRENCE:*
STG:POLICY_SCOPE:*
```

No title/person merge and no baseline write.

## 10.6 Legal applicability

For each plakaat:

```text
territorial_scope
personal_scope
commodity_scope
temporal_scope
institutional_scope
```

Do not infer applicability from volume title alone.

---

# 11. Penjelajah sumber 8089

## 11.1 DR1653

Tambahkan ke selector Daghregister jika source profile valid.

Fitur:

```text
search
source spelling
line locator
page marker
PDF reference
MarkItDown/OCR warning
verification status
copy passage
```

## 11.2 Plakaatboek

Tambahkan tab baru dalam halaman sumber yang sama atau section legal sources, bukan aplikasi paralel.

Label:

```text
Plakaatboek / Instrumen hukum VOC
```

Fitur minimum:

```text
volume selector
instrument type filter
year/date filter
place filter
commodity filter
issuing authority filter
full-text search
instrument drawer
```

Jangan menambahkan ke graph explorer secara langsung.

## 11.3 Regression

Semua volume Daghregister yang sudah ada harus tetap termuat. Server 8089 tetap HTTP 200.

---

# 12. Tahapan eksekusi

## Phase A — Local inventory

1. inventaris DR1653;
2. inventaris recursive Plakaatboek;
3. duplicate/hash audit;
4. source profiles;
5. no content interpretation yet.

## Phase B — Text readiness

1. detect text layer;
2. use existing Markdown if present;
3. if conversion needed, record method;
4. do not run OCR on all files blindly;
5. identify material volumes first.

## Phase C — Targeted extraction

1. query DR1653;
2. query Plakaatboek;
3. identify document/instrument boundaries;
4. make material passage ledger;
5. manual review all selected passages.

## Phase D — Crosswalk and impact

1. update letter/document register;
2. Kayser addendum preview;
3. mechanism evidence impact;
4. timeline recommendations;
5. graph staging objects;
6. no baseline write.

## Phase E — UI source explorer

1. register DR1653;
2. add Plakaatboek source section;
3. implement filters/drawers;
4. run regression and UI tests;
5. keep 8089 running.

---

# 13. Formula coverage

Define:

- `F` = all files in Plakaatboek;
- `F_p` = files profiled;
- `F_t` = files with usable text;
- `I` = legal instruments identified;
- `I_b` = instruments with safe boundaries;
- `I_s` = instruments with explicit scope;
- `P` = material passages DR1653 + Plakaatboek;
- `P_v` = manually reviewed passages;
- `D` = document witnesses;
- `D_m` = document witnesses with metadata status.

```text
C_profile = |F_p| / |F|
C_text = |F_t| / |F|
C_boundary = |I_b| / |I|
C_scope = |I_s| / |I|
C_manual = |P_v| / |P|
C_document = |D_m| / |D|
```

Gates:

```text
C_profile = 1
C_manual = 1 for selected material passages
all legal instruments have authority + scope status = 1
baseline graph/timeline unchanged = 1
```

No minimum `C_text`; image-only files may remain pending.

---

# 14. Decision cards

## P1 — DR1653 explorer inclusion

Options:

```text
INCLUDE_NOW
PROFILE_ONLY
BLOCKED_BY_TEXT_QUALITY
```

## P2 — Plakaatboek UI inclusion

```text
ADD_LEGAL_SOURCE_TAB
ADD_SOURCE_SECTION_ONLY
DEFER_UI
```

## P3 — Kayser addendum

```text
NO_IMPACT
ADD_OCCURRENCES_NO_DECISION_CHANGE
REOPEN_K1_K6_REQUIRED
```

Default: do not reopen unless denominator or voice conclusion materially changes.

## P4 — Timeline recommendations

No insertion without researcher approval.

## P5 — Legal instrument model

Approve staging only, no baseline application.

## P6 — D4

D4 remains pending. Do not mark an option unless the researcher explicitly chooses one.

---

# 15. Output wajib

Buat folder:

```text
outputs/dr1653-plakaatboek-source-processing-v1/<timestamp>/
```

Artefak:

```text
00_PASS_MANIFEST.json
01_LOCAL_FILE_INVENTORY.csv
02_DUPLICATE_AND_HASH_AUDIT.csv
03_DR1653_SOURCE_PROFILE.md
04_PLAKAATBOEK_SOURCE_PROFILES.csv
05_TEXT_READINESS_MATRIX.csv
06_DR1653_TARGET_HIT_REGISTER.csv
07_PLAKAATBOEK_TARGET_HIT_REGISTER.csv
08_MATERIAL_PASSAGE_LEDGER.csv
09_DOCUMENTARY_VOICE_AND_AUTHORITY_AUDIT.csv
10_LEGAL_INSTRUMENT_REGISTER.csv
11_LEGAL_SCOPE_MATRIX.csv
12_LETTER_AND_DOCUMENT_WITNESS_REGISTER_V2.csv
13_KAYSER_ADDENDUM_IMPACT.csv
14_MECHANISM_EVIDENCE_IMPACT.csv
15_TIMELINE_EVENT_RECOMMENDATIONS.csv
16_GRAPH_STAGING_PROJECTION.json
17_DATA_MODEL_IMPACT.md
18_SOURCE_EXPLORER_IMPLEMENTATION_LOG.md
19_SOURCE_EXPLORER_UI_TEST_REPORT.md
20_BASELINE_INTEGRITY_AUDIT.md
21_RESEARCHER_DECISION_CARDS.md
22_PASS_TEST_REPORT.md
23_DR1653_PLAKAATBOEK_REPORT.md
24_FINAL_RESEARCH_HANDOFF.md
```

---

# 16. Tests

1. DR1653 located or status explicitly blocked.
2. Every Plakaatboek file inventoried.
3. Exact duplicates identified by hash.
4. No duplicate deleted.
5. Source profiles complete.
6. Text readiness recorded for every file.
7. All selected passages manually reviewed.
8. All legal instruments have boundary status.
9. All legal instruments have issuing-authority status.
10. All legal instruments have territorial-scope status.
11. Normative and descriptive text separated.
12. Existing letter register preserved.
13. No metadata invented.
14. Kayser denominator not changed without adjudicated occurrence.
15. No title/person merge.
16. No place merge.
17. TP-C002 remains Tiku candidate.
18. TP-C004 and FORT:15 remain unmerged.
19. Graph remains 70/101.
20. Timeline remains 141.
21. No event insertion.
22. No EVK2.
23. No reviewed relation.
24. DR explorer regression = 0.
25. Plakaatboek UI does not create graph objects.
26. 8089 returns HTTP 200.
27. No Redis-writing endpoint called.
28. D4 remains pending.
29. No web search/acquisition.
30. No commit/push/merge/deploy/publish.
31. Secret scan clean.

---

# 17. Stop conditions

Stop if:

1. DR1653 target conflict;
2. Plakaatboek corpus is too large for full extraction; profile all, then select material files and stop at cap;
3. legal instrument boundaries cannot be determined;
4. text quality requires manual OCR beyond bounded scope;
5. interpretation requires identity merge;
6. baseline application becomes necessary;
7. artifacts and tests complete.

Material passage cap:

```text
DR1653 = maximum 50 selected passages
Plakaatboek = maximum 100 selected instruments/passages
```

If cap reached, report `PARTIAL` only if high-priority material remains unreviewed. Otherwise `READY` is allowed with explicit sampling scope.

---

# 18. Instruksi langsung untuk Claude Code

> Jalankan satu `DR1653_PLAKAATBOEK_SOURCE_PROCESSING_AND_CORPUS_INTEGRATION_PASS`. Gunakan semua paket penelitian yang sudah selesai sebagai read-only input. Jangan mengulang pass Kayser, DR1672–1675, Sultan Buyung, Tambo, EIC, coding mekanisme, atau graph–timeline staging. Inventaris dan profilkan `docs/DR1653*` serta seluruh `docs/Plakaatboek/` secara recursive. Hitung hash, ukuran, page count, text-layer status, extraction status, dan duplicate status sebelum membaca isi. Jangan menghapus duplicate. Jika DR1653 Markdown berada di `docs/DR/`, pindahkan ke `docs/DR1653.md` secara hash-preserving; PDF tetap di `docs/DR/`. Profilkan DR1653 sebagai Daghregister 1653 dan Plakaatboek sebagai corpus instrumen hukum yang heterogen. Pisahkan normative rule, descriptive report, contract recital, administrative instruction, prohibition, sanction, and editorial matter. Ekstrak secara bounded passage yang relevan untuk Pantai Barat Sumatra, Aceh, Minangkabau, Indrapura, Painan, Padang, Tiku, Pariaman, Salida/Sillida, Barus, Bengkulu/Silebar, perdagangan, emas, lada, senjata, mesiu, kapal, budak/kerja paksa, contract, tribute, and title forms. Setiap passage material wajib mempunyai locator, documentary voice or issuing authority, boundary status, verification status, and scope. Update letter/document witness register without inventing metadata. Jika ditemukan occurrence Kayser/Coninck/Jang de Pertuan, buat additive impact preview; jangan ubah keputusan Kayser tanpa review dengan rule yang sama. Modelkan Plakaatboek melalui LegalInstrument, IssuingAuthorityAssertion, LegalNorm, TerritorialScope, CommodityScope, and Sanction, bukan sebagai event otomatis. Tambahkan DR1653 ke penjelajah Daghregister dan buat Plakaatboek sebagai legal-source section/tab dalam source explorer yang sama pada 8089; jangan membuat aplikasi paralel dan jangan menautkannya langsung ke graph. Pertahankan D4 pending. Pertahankan graph 70/101, timeline 141, TP-C002 sebagai Tiku candidate, TP-C004/FORT:15 tanpa merge, dan 8089 berjalan. Buat artefak 00–24, jalankan 31 tests, dan berhenti. Jangan melakukan web search, source acquisition, identity/place merge, EVK2, event insertion, reviewed relation, commit, push, merge, deploy, publish, atau endpoint yang menulis Redis.

---

# 19. Status terminal

```text
DR1653_PLAKAATBOEK_PROCESSING_READY
DR1653_PLAKAATBOEK_PROCESSING_PARTIAL
DR1653_PLAKAATBOEK_PROCESSING_BLOCKED
DR1653_PLAKAATBOEK_PROCESSING_FAILED
```

`READY` berarti DR1653 dan corpus Plakaatboek telah diprofilkan, material passage telah ditinjau sesuai scope, register dokumen dan model data telah diperbarui secara staging, serta source explorer siap digunakan. READY tidak berarti seluruh instrumen hukum telah dibaca, diberlakukan pada model, atau ditambahkan ke linimasa.
