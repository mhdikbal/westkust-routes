# Baseline stabilisasi rilis dan keterbatasan riset

Dokumen ini mencatat keadaan riset pada saat seri commit stabilisasi (Pass F) dibuat. Ia sengaja menyebut apa yang **belum** lengkap, supaya riwayat Git yang rapi tidak dibaca sebagai bukti yang lengkap.

## 1. Angka baseline

| Ukuran | Nilai |
|---|---|
| Graf orang–tempat (proyeksi) | 70 node / 101 edge |
| Edge ber-locator | 70/101 |
| Relasi ter-review | **0/101** |
| Edge antar-tempat | 0 (hanya penyebutan bersama orang–tempat) |
| Timeline (`data/research/linimasa_events.csv`) | 198 baris |
| Register surat V4 (overlay efektif) | 160 baris (154 dari V3 + 6 saksi baru) |
| Penjelajah sumber Daghregister | 9 volume berteks-penuh; 44 dari 58 tahun punya sumber lokal; 0 tahun disertifikasi lengkap |
| Lapisan bukti (skema 1.0.1) | staging saja; 9 `RelationAssertion`; **0 `ReviewedRelation`** |

## 2. Pembedaan yang harus dijaga
- `RelationAssertion` (asersi bukti pada lapisan staging) **bukan** `ReviewedRelation` (relasi yang diadjudikasi). Graf tidak boleh disebut lengkap atau ter-review.
- Gelar (panglima, sabandaer, coninck, …) bukan person; pengirim kolektif adalah satu saksi dokumen dengan banyak pernyataan pengirim, bukan satu tokoh.
- Saksi paralel (mis. `DR1636.md` dan `DR1637`; `DR1641-1642.md` dan `DR1643-1644`) tidak menambah garis-keturunan bukti independen.
- Ejaan sumber dipertahankan; koreksi token OCR hanya pada bacaan bersih.

## 3. Keterbatasan riset yang diketahui
1. **Sumber kebenaran proyeksi graf tidak ada di repositori terlacak.** Proyeksi `person_place_graph_projection/v1` adalah artefak turunan yang disalin ke puluhan paket runtime di `outputs/`; tidak ada generator atau data hulu terlacak. Koreksi tiga edge 1637 (PP-000028, PP-000029, PP-000035; tanggal 1636 → 1637-02-13) hanya ada sebagai berkas artefak, bukan pada sumber terlacak, dan belum berlaku pada penjelajah.
2. PP-000033 dan PP-000034 ditandai `SOURCE_SUPPORT_MISMATCH` (target Priaman dan Sillida tidak ada pada passage yang dikutip) dan menunggu re-review; tidak diubah.
3. Korpus sumber (`docs/DR*.md`, `docs/DR/`, `docs/Plakaatboek/`, dll.) belum terlacak git (±1,9 GB untuk `docs/DR`); kebijakan pelacakan menunggu keputusan peneliti.
4. Tes kutipan pada timeline yang bergantung pada berkas tesis tak terlacak dilewati pada checkout bersih (134 lulus, 1 dilewati) dan lulus penuh di pohon kerja (135).
5. Verifikasi gambar baru mencakup halaman target 1637 (surat Panglima Indrapura, surat kolektif Priaman, dan dua halaman pembanding); halaman lain berstatus lapisan teks saja.
6. Volume Daghregister 1643–1645 dipecah per lokasi; tahun per entri belum diresolusi.
7. Graphify tidak dijalankan; `graphify-out/` tidak terlacak dan usang terhadap pohon kerja.

## 4. Pekerjaan yang ada di pohon kerja tetapi belum dikomit
Pekerjaan yang bercampur dengan sesi lain (UX Banda, perbaikan peta/provenance, antarmuka penjelajah sumber, auth/keamanan, Het Painan, letter corpus, arsip Hawkes) tidak dapat dipisah secara atomik tanpa menulis ulang hunk dan karenanya sengaja **tidak** dikomit. Rinciannya ada pada paket keluaran Pass F (`outputs/release-stabilization-and-commit-series-v1/`, tidak terlacak).

## 5. Jejak
Instruksi kanonik tiap pass ada pada `docs/instructions/`. Paket keluaran tiap pass ada pada `outputs/<nama-pass>/<stempel>/` (tidak terlacak; bukan sumber kebenaran).

## 6. Perubahan sesudah baseline ini (2026-12-02)

Angka pada bagian 1 adalah keadaan saat Pass F. Perubahan sesudahnya:

| Ukuran | Saat Pass F | Sekarang |
|---|---|---|
| Sisi graf (rekaman fisik) | 101 | 101 (graf sumber tidak diubah) |
| Sisi aktif pada graf historis | 101 | 100: PP-000062 ditolak lewat overlay (`REJECTED_UNSUPPORTED`) |
| Relasi ter-review peneliti | 0/101 | 0/100 aktif; tetap 0 |
| Tempat dengan ID stabil | tidak ada | 1 (Painan, dengan varian `Paijnang`) |
| Tampilan graf default | langsung ke kandidat | `CONFIRMED_AND_REVIEWED` (kosong); kandidat opt-in (kontrak di `tools/graph_adjudication/`) |

Keterbatasan 1 (sumber kebenaran proyeksi) sebagian tertangani oleh komit `88a37b2` (lihat `TRACKED_DATA_ARCHITECTURE.md`); keterbatasan lain pada bagian 3 tetap berlaku. Temuan baru: lokator sisi PP-000095/096 dan lima sisi DR1676 meleset dari passage sebenarnya, dan koreksinya tercatat pada `data/research/graph/adjudication/locator_corrections.json`, belum diterapkan ke graf sumber.

