# KEPUTUSAN PASCA-AUDIT RILIS: D4, UX BANDA SAPULUAH, GRAPH, DAN BACKLOG KORPUS

## Status keputusan

```text
AUDIT_PACKAGE = HETPAINAN_RELEASE_BASELINE_PARTIAL
RELEASE_GATES = 21/21 PASS
PARTIAL_REASON = SOURCE_AND_REGISTER_COVERAGE_GAPS
BASELINE_FAILURE = NO
GRAPH_WRITE = NO
TIMELINE_WRITE = NO
```

Status `PARTIAL` diterima. Paket tidak gagal. Seluruh gate teknis lulus, tetapi register surat, crosswalk linimasa, dan register nama/gelar belum cukup lengkap untuk menyebut audit rilis `READY`.

---

# 1. Baseline efektif yang dikunci

```text
GRAPH_NODES = 70
GRAPH_EDGES = 101
REVIEWED_RELATIONS = 0
EDGES_WITH_LOCATOR = 70/101
TIMELINE_CSV = 198
TIMELINE_DB = 198
GRAPH_TIMELINE_CROSSWALK = 4/198
DJANGO_TESTS = 360
DJANGO_FAILURES = 0
DJANGO_SKIPS = 4
BROWSER_POPUP_SMOKE = 15/15
```

Interpretasi:

- graph adalah baseline eksploratif, bukan graph review final;
- 70 edge ber-locator belum sama dengan 70 relasi yang telah direview;
- 31 edge tanpa locator tidak boleh dinaikkan statusnya;
- 194 event yang belum terhubung ke graph bukan bukti ketiadaan relasi;
- 57 baris tambahan yang belum dinilai harus berstatus `NOT_YET_ASSESSED`, bukan `NO_EVIDENCE`.

---

# 2. Keputusan D4

Temuan audit menunjukkan paket `p1-p6-d4-decision-record-v1` telah mencatat pilihan peneliti:

```text
D4_SELECTED_OPTION = OPTION_B
D4_APPLIED_TO_BASELINE_OR_RUNTIME = FALSE
```

Karena itu status `D4 = PENDING` tidak lagi presisi.

Gunakan status efektif:

```text
D4_DECISION_STATUS = DECIDED_OPTION_B
D4_APPLICATION_STATUS = NOT_APPLIED
D4_RUNTIME_EFFECT = NONE
D4_BASELINE_EFFECT = NONE
```

Makna:

- keputusan telah dibuat;
- keputusan belum diterapkan;
- audit tidak boleh menandai pilihan lain;
- baseline 70/101 dan runtime tidak berubah;
- penerapan Option B memerlukan pass tersendiri dan izin eksplisit.

Jangan mengubah paket lama. Buat overlay keputusan aditif.

---

# 3. Keputusan UX Banda Sapuluah

## 3.1 Masalah

Pada zoom sekitar 6, seluruh 10 titik Banda berada maksimal sekitar 14,3 piksel dari ikon benteng. Menaikkan seluruh marker Banda ke pane `z-index: 660` akan membuat target Banda menangkap klik dan dapat menghalangi benteng. Membiarkannya di bawah membuat titik Banda sulit diklik.

Jadi pane z-index tunggal tidak cukup untuk memenuhi sekaligus:

```text
A1 titik Banda dapat diklik
A2 marker benteng tetap dapat diklik
```

## 3.2 Opsi yang dipilih

Pilih **collision-aware offset interaction proxies**, bukan pane-overwrite sederhana.

Status:

```text
DC-UX1 = SELECT_COLLISION_AWARE_OFFSET_PROXIES
DIRECT_PANE_ONLY = REJECTED
GLOBAL_FORT_ZINDEX_CHANGE = PROHIBITED
VISUAL_MARKER_ENLARGEMENT = PROHIBITED
```

### Struktur implementasi

1. Buat pane khusus interaksi Banda:

```javascript
const paneName = "bandaInteractionPane";
if (!map.getPane(paneName)) {
  map.createPane(paneName);
  map.getPane(paneName).style.zIndex = "660";
  map.getPane(paneName).style.pointerEvents = "auto";
}
```

2. Marker visual tetap pada posisi geografis dan hierarchy visual semula.

3. Pada zoom `<= 7`, hitung collision terhadap ikon benteng dan marker lain dalam radius layar sekitar `18–24 px`.

4. Jika collision terjadi, buat **proxy interaksi transparan yang di-offset secara radial**, bukan diletakkan tepat di atas benteng.

5. Gunakan offset deterministik berdasarkan stable marker ID agar posisi proxy tidak berubah-ubah antar-render.

6. Proxy membuka popup/detail panel marker Banda asli.

7. Pada fokus keyboard, hover debugging internal, atau klik proxy, tampilkan leader line tipis sementara dari proxy ke titik geografis asli. Leader line tidak ditampilkan permanen.

8. Pada zoom `>= 8`, hapus proxy offset dan gunakan target marker asli.

### Pseudocode

```javascript
function buildBandaInteractionProxy({ map, marker, fortPixels, index }) {
  const zoom = map.getZoom();
  if (zoom >= 8) return null;

  const origin = map.latLngToLayerPoint(marker.getLatLng());
  const collides = fortPixels.some((p) => origin.distanceTo(p) <= 24);
  if (!collides) return null;

  const angle = deterministicAngle(marker.options.stableId, index);
  const radius = 24;
  const proxyPoint = L.point(
    origin.x + Math.cos(angle) * radius,
    origin.y + Math.sin(angle) * radius
  );
  const proxyLatLng = map.layerPointToLatLng(proxyPoint);

  const proxy = L.circleMarker(proxyLatLng, {
    pane: "bandaInteractionPane",
    radius: 11,
    opacity: 0,
    fillOpacity: 0,
    interactive: true,
    bubblingMouseEvents: false
  });

  proxy.on("click", () => marker.openPopup());
  return proxy;
}
```

## 3.3 Mengapa opsi ini dipilih

- benteng tetap dapat diklik pada pusat ikon;
- Banda mendapat target klik terpisah;
- posisi marker historis tidak dipalsukan;
- ikon visual tidak diperbesar;
- tidak memakai tooltip hover;
- implementasi dapat dibatasi pada layer Banda;
- perubahan tidak memengaruhi graph atau evidence.

## 3.4 Acceptance criteria

```text
UX1 10/10 titik Banda dapat diaktifkan pada zoom 6
UX2 fort icon tetap dapat diklik pada zoom 6
UX3 proxy tidak terlihat dalam keadaan normal
UX4 proxy membuka popup/detail marker yang benar
UX5 tidak ada tooltip hover
UX6 offset deterministik antar-render
UX7 proxy hilang pada zoom >= 8
UX8 zoom 11–13 tidak berubah secara visual/interaksi
UX9 tidak ada JS exception
UX10 browser smoke menggunakan mouse event nyata
UX11 mobile viewport 320 px tetap dapat digunakan
UX12 keyboard focus mendapat label yang dapat dibaca
```

Implementasi dilakukan dalam pass UI terpisah, bukan dalam pass audit register.

---

# 4. Keputusan atas progress graph

## 4.1 Status graph

```text
GRAPH_STATUS = EXPLORATORY_BASELINE
GRAPH_RELEASE_READY = PARTIAL
```

Alasan:

- 70 node terdiri dari 56 aktor dan 14 tempat;
- 101 edge tersedia;
- 70 edge mempunyai locator;
- 0 edge berstatus reviewed relation;
- sumber DR1653, DR1672–1675, Plakaatboek, EIC, dan GM belum terwakili sebagai relation evidence;
- crosswalk hanya 4/198 event.

## 4.2 Implikasi

Graph sudah layak untuk:

```text
exploration
candidate browsing
source-oriented investigation
identity review queue
evidence drawer prototype
```

Graph belum layak untuk:

```text
claim of corpus completeness
final social network analysis
centrality interpretation
causal network inference
territorial sovereignty map
canonical genealogy
```

## 4.3 Prioritas graph berikutnya

Prioritas bukan menambah edge secara massal. Urutan yang benar:

```text
P-G1 document-witness layer
P-G2 title-occurrence layer
P-G3 source-to-event crosswalk
P-G4 passage-level relation review
P-G5 duplicate place adjudication
P-G6 only then selective graph application
```

## 4.4 Denominator baru

Gunakan:

```text
reviewed_relation_coverage = reviewed_relations / 101 = 0/101
locator_coverage = locator_edges / 101 = 70/101
crosswalk_coverage = linked_events / 198 = 4/198
```

Jangan mencampur locator coverage dengan relation review coverage.

---

# 5. Keputusan atas korpus surat

## 5.1 Status

```text
LETTER_REGISTER_ROWS = 145
COLLECTED = 58
LOCATED = 77
PARTIAL_WITNESS = 6
NOT_ACQUIRED = 4
FULL_CORPUS_COMPLETE = NO
CORE_CORPUS_SUBSTANTIALLY_COLLECTED = YES
```

## 5.2 Koreksi metadata

Pemisahan berikut diterima:

```text
*_as_in_source = only literal source wording
*_editorial_gloss = modern/category interpretation
```

Nilai seperti `BATAVIA_CENTRAL_AUTHORITY` tidak boleh ditempatkan pada kolom sender/recipient literal.

Koreksi locator DR1670-L01 diterima sebagai overlay:

```text
old locator = L4130–L4215
correct start = L4048
legacy package = unchanged
```

## 5.3 Yang sudah cukup terkumpul

- surat Raja Minangkabau dan surat kolektif pesisir 19 Maret 1668;
- konteks Mohammatsa 1671;
- surat kolektif Indrapura 3 November 1672;
- tiga surat entry 20 Juni 1673;
- konteks Jambi 1674;
- passage DR1653 Sillida/Sillebar;
- sejumlah surat/passage Indrapura 1680-an–1690-an;
- dua surat EIC utama Juni dan September 1686;
- register Plakaatboek terpilih sebagai legal/document witnesses.

## 5.4 Yang tetap terbuka

```text
Potts letter “29th” = NOT_ACQUIRED
Nationaal Archief item 11256 = NOT_ACQUIRED/UNVERIFIED
Elias Waff complete letter = PARTIAL_WITNESS
Aceh–James I original manuscript = NOT_ACQUIRED
DR1670–1671 full bounded scan = INCOMPLETE
1691–1695 full letter boundaries = PARTIAL
GM/Vogel quoted-letter boundaries = PARTIAL
```

## 5.5 Pass lanjutan yang dibenarkan

Bukan full recrawl. Gunakan satu bounded pass:

```text
DR1670_1671_AND_LETTER_BOUNDARY_COMPLETION_PASS
```

Scope maksimum:

- DR1670–1671 sekitar 49.384 baris;
- hanya query aktor/tempat/gelar/surat yang sudah dalam register;
- perbaiki document boundary dan metadata;
- tidak mencari aktor baru secara bebas;
- tidak menambah graph relation otomatis.

---

# 6. Keputusan atas register nama dan gelar

## 6.1 Ontologi tetap

```text
L1 = Dutch exonym / administrative term
L2 = local or Malay-derived term in source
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
Penghulu/Ponglou/Ponghoulou
Orangkaya
Mantri
Maharadja
```

Status fungsi jabatan harus ditentukan per locality dan passage.

### L3

```text
Raja Alam XXVI–XXIX
modern standardized ruler names
modern English role glosses
```

## 6.2 Daftar visual

Semua 24 item tetap:

```text
EXTERNAL_LIST_CANDIDATE
```

Hasil cross-check:

```text
exact local-text matches = 0
similar but unmerged = 16
not found = 8
```

Keputusan:

```text
NO_CANONICAL_MERGE
SOURCE_AND_LOCATOR_REQUIRED
```

## 6.3 Tujuh identity cards

Pertahankan tanpa merge:

```text
Mametia vs Mametsia/Mametchia
Seliman vs Zeleman
Sampurna Tombisyo
Panglima Raja Padang
Governor Putih
Raja Alam XXVI–XXIX
collective titles
```

---

# 7. Pekerjaan lanjutan yang benar-benar diperlukan

Pisahkan menjadi tiga pass, jangan dicampur.

## Pass A — Banda UX implementation

```text
scope = collision-aware offset proxies only
code change = atlas.js and tests
historical data change = 0
```

## Pass B — Letter boundary completion

```text
scope = DR1670–1671 + incomplete listed witnesses
source processing only
new relation write = 0
```

## Pass C — Graph evidence application planning

Hanya setelah Pass B:

```text
review source-backed candidate relations
selectively apply reviewed relations
preserve baseline until researcher approval
```

---

# 8. Instruksi langsung untuk Claude Code

> Terapkan keputusan pasca-audit ini sebagai overlay aditif. Jangan mengubah paket `HETPAINAN_RELEASE_BASELINE_PARTIAL`. Buat status D4 menjadi `DECIDED_OPTION_B / NOT_APPLIED`, bukan `PENDING`; jangan menerapkan Option B ke runtime atau baseline. Catat UX-MAP-BSP-001 dengan keputusan `SELECT_COLLISION_AWARE_OFFSET_PROXIES`. Jangan menggunakan pane z-index tunggal sebagai solusi akhir. Rancang proxy hit target transparan yang di-offset radial secara deterministik pada zoom <=7, menjaga marker benteng tetap dapat diklik, dan kembali ke target asli pada zoom >=8. Jangan mengubah kode pada pass keputusan ini. Kunci status graph sebagai `EXPLORATORY_BASELINE`: 70 node, 101 edge, 70 edge ber-locator, 0 reviewed relation, crosswalk 4/198. Bedakan locator coverage dari reviewed-relation coverage. Kunci register surat: 145 row, 58 collected, 77 located, 6 partial, 4 not acquired; metadata literal harus dipisah dari editorial gloss. Simpan koreksi locator DR1670-L01 sebagai overlay, tanpa mengubah paket lama. Pertahankan 24 nama visual sebagai external candidates: 0 exact match, 16 similar-unmerged, 8 not found. Pertahankan tujuh identity cards tanpa merge. Buat rencana tiga pass terpisah: Banda UX implementation, DR1670–1671/letter-boundary completion, dan graph evidence application planning. Jangan menjalankan salah satunya dalam pass overlay ini. Jangan menjalankan Graphify, reseed, Redis clear, source acquisition, identity/place merge, EVK2, event insertion, reviewed relation, commit, push, merge, deploy, atau publish.

## Output

Buat:

```text
outputs/hetpainan-post-release-audit-decisions-v1/<timestamp>/

00_DECISION_MANIFEST.json
01_D4_EFFECTIVE_STATUS.md
02_GRAPH_EFFECTIVE_BASELINE.md
03_GRAPH_COVERAGE_DENOMINATORS.csv
04_LETTER_CORPUS_EFFECTIVE_STATUS.csv
05_DR1670_LOCATOR_CORRECTION_OVERLAY.csv
06_EXTERNAL_NAME_LIST_EFFECTIVE_STATUS.csv
07_BANDA_UX_DECISION.md
08_BANDA_OFFSET_PROXY_DESIGN.md
09_BANDA_OFFSET_PROXY_TEST_MATRIX.csv
10_THREE_PASS_BACKLOG_PLAN.md
11_RESEARCHER_DECISION_CARDS.md
12_POST_DECISION_GATE_REPORT.md
13_FINAL_HANDOFF.md
```

## Gate

```text
D4 = DECIDED_OPTION_B / NOT_APPLIED
Graph = 70/101
Timeline = 198
Reviewed relations = 0
Locator edges = 70
Crosswalk = 4/198
Letter rows = 145
Visual candidates = 24
Identity merges = 0
Graph/timeline writes = 0
Graphify run = 0
```

## Terminal status

```text
HETPAINAN_POST_RELEASE_DECISIONS_READY
HETPAINAN_POST_RELEASE_DECISIONS_PARTIAL
HETPAINAN_POST_RELEASE_DECISIONS_FAILED
```

Keputusan utama: **baseline teknis sehat, tetapi baseline riset masih parsial karena provenance relasi, crosswalk event, dan korpus surat belum lengkap.** Jangan menutup gap tersebut dengan menambah edge atau menyatukan nama. Selesaikan document witness dan title occurrence terlebih dahulu.
