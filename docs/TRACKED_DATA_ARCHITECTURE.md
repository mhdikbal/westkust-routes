# Arsitektur Data Riset Terlacak dan Celah yang Tersisa

Dokumen ini mencatat keadaan akhir Pass G (`PROMOTE_TRACKED_RESEARCH_DATA_AND_COMPLETE_COMMIT_SERIES_PASS`).
Pass G selesai **PARTIAL**: commit A, B, C dan G dibuat; D, E dan F tidak dibuat (alasan di bawah).

## 1. Sumber kebenaran terlacak

| Lapisan | Berkas terlacak | Catatan |
|---|---|---|
| Manifest korpus eksternal | `data/research/source_manifest.csv`, `scripts/research/source_manifest.py` | 100 baris / 50 `source_id`; SHA-256, ukuran, halaman, status ketersediaan. Korpus `docs/DR/` (~1,9 GB) TIDAK dikomit; `verify` memeriksa hash terhadap berkas lokal. Tanpa jalur absolut pengguna. |
| Register surat V4 | `data/research/evidence/letter_witness_register_v4.csv` (160 baris) | 154 baris asal + 6 saksi baru. |
| Overlay koreksi | `letter_witness_register_v4_corrections.csv` (12 baris) | Bersifat aditif; tidak menimpa kolom literal. |
| Pemetaan efektif V4 | `letter_witness_register_v4_mapping.csv` | Satu status per surat: 6 EVIDENCE_LAYER_MAPPED, 93 SOURCE_EXPLORER_ONLY, 57 PENDING_BOUNDARY, 4 NOT_ACQUIRED. |
| Skema bukti | `evidence_layer_schema_v1_0_1.json` | Draft 2020-12; `ReviewedRelation` terpisah dari `RelationAssertion`. |
| Paket staging | `evidence_layer_staging.json` | 9 RelationAssertion, 0 ReviewedRelation. |
| Kosakata predikat | `evidence_layer_predicates.json` | 22 predikat: 17 pada enum skema, 5 didefinisikan sebagai STAGING (belum valid pada skema 1.0.1; perlu patch skema 1.0.2 dan persetujuan terpisah). Tidak ada asersi dimigrasikan. `RELATED_TO` dilarang. |
| Relasi tempat | `place_relation_assertions.csv` | 13 baris staging; TP-C004 dan FORT:15 tidak digabung. |
| Graf kanonik | `data/research/graph/person_place_graph_source.json` → `scripts/build_person_place_graph_projection.py` → `person_place_graph_projection.json` | 70 node / 101 edge; deterministik; hanya PP-000028/29/35 dikoreksi. |

## 2. Rekonstruksi graf kanonik

Dossier hulu (`actor_register_*`, `actor_evidence_dossiers.json`, dsb.) tidak terlacak dan tidak tersedia. Sumber kanonik
adalah **pembekuan lossless** dari proyeksi efektif 70/101 (26 salinan identik dari 29 salinan; 2 salinan lama berbeda;
1 salinan Pass E terkoreksi). Dua sidik jari direproduksi persis oleh generator: baseline (`93c0d1b1…`) tanpa koreksi, dan
berkas Pass E (`d6959abd…`) dengan koreksi. `source_forms` tidak ada pada baseline sehingga bernilai null.
PP-000033/34 tidak diubah dan ditandai `SOURCE_SUPPORT_MISMATCH` pada `review_flags` di luar proyeksi.

## 3. Yang TIDAK dikomit dan alasannya

- **Commit D (map):** DIBLOKIR. Pada pohon terisolasi (HEAD + file kandidat), 9 tes gagal dan 1 error karena bergantung pada
  `outputs/painansch-contract-participation-institutional-model-v1/...` dan `data/salido_solver_snapshot/`, keduanya tidak terlacak.
  Perubahan map tetap tidak dikomit sampai dependensi itu dipromosikan atau dihilangkan secara benar.
- **Commit E (source explorer):** DIBLOKIR (`BLOCKED_EXPLORER_CODE_ONLY_IN_OUTPUTS`). Tidak ada kode, generator atau tes explorer
  terlacak di luar `outputs/`. Server (`serve_multiview_readonly.py`) mengikat ke `PACKAGE/runtime/site`; indeks korpus dibangun oleh
  skrip `work/` yang tidak terlacak; regresi DR1653 / DR1672–1675 / Plakaatboek / cakupan tahunan hanya berupa skrip ad hoc.
  Checkout bersih tidak dapat menjalankan tes explorer tanpa `outputs/`.
- **Commit F (`.graphifyignore`):** tidak diperlukan. Berkas itu tidak ada di repo; berkas data kanonik di atas tidak diabaikan git.

## 4. Celah dan langkah berikutnya

1. Rancang promosi explorer: pindahkan kode server/situs ke lokasi terlacak (mis. `tools/source_explorer/`), tulis generator indeks
   dari data terlacak, dan tulis tes regresi yang berjalan tanpa `outputs/`.
2. Putuskan nasib `data/salido_solver_snapshot/` dan paket Het Painan sebelum mengomit file map campuran.
3. Patch skema 1.0.2 bila predikat staging akan dipakai; migrasi asersi hanya dengan persetujuan peneliti.
4. Graphify: tidak dijalankan. Graf Graphify saat ini dibangun pada commit d7ce7ca; tidak ada simpul yang diturunkan dari salinan proyeksi.
5. Runtime 8089 tidak diganti; belum READY_TO_SWAP.
6. Tinjauan keamanan otomatis commit: `RATE_LIMITED_HTTP_429`. Pemindaian rahasia manual: PASSED. Push: NOT_AUTHORIZED.

## 5. Pembaruan sesudah Pass G (2026-12-02)

Bagian 1–4 mencatat keadaan akhir Pass G dan tetap berlaku sebagai catatan historis. Setelah itu ditambahkan, dan sudah terkomit:

| Lapisan | Berkas terlacak | Komit | Catatan |
|---|---|---|---|
| Registri tempat stabil | `data/research/place_registry/*`, `tools/place_registry/*`, `tests/test_place_registry.py` | `e27a905` | Satu tempat kanonik (Painan). ID `PLACE:PL-<UUIDv5>`; namespace produksi UUIDv4 dibuat sekali dan dijaga tes. Varian `Paijnang` = `SAME_PLACE` (keputusan pemilik). Dua simpul graf lama dipetakan ke tempat yang sama. Pienen, Painen, dan Peynang tidak digabung. |
| Overlay status sisi | `tools/place_registry/edge_status.py`, `data/research/place_registry/edge_status_overlay.json`, `tests/test_pp000062_soft_removal.py` | `fd37401` | Soft removal aditif PP-000062 (`REJECTED_UNSUPPORTED`). Rekaman fisik graf sumber tetap 101; sisi aktif 100. Graf sumber tidak diubah. |
| View graf teradjudikasi | `tools/graph_adjudication/*`, `data/research/graph/adjudication/{identity_state,relation_state,locator_corrections}.json`, `tests/test_graph_view_contract.py` | `df96321` | Emitter lapisan: default `CONFIRMED_AND_REVIEWED` (kosong sampai ada keputusan peneliti), kandidat kuat/lemah, antrean belum terselesaikan, split, dan audit penolakan. Status identitas dan relasi dipisah. |

Keadaan terkini yang perlu dibaca bersama bagian 3:
- **Commit E (source explorer) masih belum ada.** `tools/source_explorer/` tidak ada; generator terlacak 0/66 komponen terimplementasi (desain siap 52/66).
- **Keputusan peneliti: 0.** Tidak ada identitas yang terkonfirmasi, tidak ada relasi ditinjau peneliti, dan konfirmasi PB-10 0/72. Templat keputusan (`RESEARCHER_DECISIONS_G6.csv`, 125 baris) sengaja belum terlacak.
- **PB-10:** 72 butir tinjauan model (4 akar penyebab, 4 item koreksi) belum dikonfirmasi peneliti dan belum diimplementasikan.
- Graf sumber tetap `0917d8ed…`; runtime 8089 tidak diganti.

