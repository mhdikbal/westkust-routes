# Rancangan Desain, Topologi & Kebutuhan: `/atlas/riset/justitie/`
**Raad van Justitie Padang & Hukum Kolonial Sumatra's Westkust (1681–1781)**

> **Prinsip Arsitektur:** Ringan (100% statis, tanpa 3D/reka ulang berat, tanpa backend baru), *low cognitive load*, bebas *AI slop*, nol grafik batang, dan mematuhi pagar epistemik ketat (`HTR_DIVERIFIKASI_PENELITI` · `KORPUS_CETAK` · `HTR_UNCHECKED` · `RUJUKAN_BUKU_SEKUNDER`).

---

## 1. Topologi Sistem & Aliran Data

```mermaid
flowchart LR
  subgraph S["1. Sumber Data Terkurasi (Sudah Ada di data/research/)"]
    S1["salido_raad_justitie_verdicts.csv\n(25 vonis terverifikasi & Salido)"]
    S2["raad_van_justitie_padang_cases.csv\n(192 perkara OBP 1681–1781)"]
    S3["raad_van_justitie_9xxx_westkust.json\n(57 folio pidana berat 9xxx)"]
    S4["westkust_concubinage_candasa_corpus.json\n+ salido_slavinnen_children_rvj_deep.json\n(83 Testamenten, Mixtiezen, Weeskamer)"]
    S5["Kurasi Manual:\nGlosarium Hukum + Struktur RvJ\n+ Lemanire 1717 (RUJUKAN_BUKU_SEKUNDER)"]
  end

  subgraph B["2. Builder Ringan (1 Skrip Python)"]
    PY["tools/justitie_padang/build_justitie_bundle.py\n• Sanitasi & deduplikasi\n• Tagging status epistemik\n• Agregasi Sunburst & Timeline"]
  end

  subgraph W["3. Paket Web Statis Ringan (< 300 KB JSON)"]
    WEB["tools/justitie_padang/web/\n• index.html (4 Tab Utama)\n• style.css (Hairline Editorial)\n• app.js (ECharts 5 Canvas + Leaflet 2D)\n• data/justitie_data.json"]
  end

  subgraph P["4. Produksi silida.org (Infrastruktur Eksisting)"]
    PROD["/atlas/riset/justitie/\n• Nginx + Cloudflare Auth (302/401)\n• CSP ketat (self + jsdelivr + unpkg)\n• Cross-link ke Dashboard & Enclosure"]
  end

  S1 & S2 & S3 & S4 & S5 --> PY --> WEB --> PROD
```

---

## 2. Topologi UI/UX (4 Tab Utama, *Zero Choice Overload*)

| Komponen | Spesifikasi Desain | Batas Kognitif |
| :--- | :--- | :--- |
| **Header 1 Baris** | Judul + 4 aksi (`← Dashboard`, `→ Enclosure Salido`, `Tema`, `Keluar`). | Maks. 4 tombol; nol menu bertumpuk. |
| **Tab 1 · Sejarah & Kelembagaan *(Halaman Awal Default)*** | *(a)* **Linimasa Horizontal Evolusi *Raad van Justitie* Padang (`1663 → 1717 → 1738 → 1757 → 1781`)** dengan 4 tonggak arsip interaktif, *(b)* **Bagan Struktur & Alur Kelembagaan Padang** (ECharts `graph`: *President/Gezaghebber → Fiscaal, Gecommitteerde Leden, Secretaris → Geweldiger & Scherpregter Claas Nias* + cabang *Banding Batavia* & *Yurisdiksi Adat Sillidase Landraad*), *(c)* **4 Fungsi Utama di Padang & Kamus Hukum Romawi-Belanda / VOC** (filter instan). | Pembaca memahami sejarah pendirian, struktur jabatan, fungsi, & istilah hukum dulu di halaman awal sebelum masuk ke peta/vonis. |
| **Tab 2 · Peta & Spektrum Hukuman** | *(a)* **Peta 2D Geografi Eksekusi (Leaflet)** — 5 titik kunci (*Benteng Padang, Lapangan Seberang Batang Arau, Pulau Pisang, Tambang Salido, Rute Pembuangan Edam/Batavia/Robben*), *(b)* **Diagram *Sunburst* Radial** (ECharts `sunburst`: *Status Terdakwa → Delik → Vonis*; klik irisan menyaring perkara). | 100% dinamis Canvas & 2D Leaflet; **nol grafik batang**, **nol 3D berat**. |
| **Tab 3 · Direktori Perkara (`1681–1781`)** | 1 baris filter (`Status Epistemik`, `Kategori Delik`, `Jenis Hukuman`, `Cari`) + kartu ***progressive disclosure*** (tampilan awal hanya 3 sinyal: Tahun/Terdakwa, Vonis + Lencana Epistemik, Ringkasan 1 baris; klik **"Lihat transkrip & sumber"** membuka kutipan Belanda, terjemahan, & rujukan `NA 1.04.02`). | Mencegah *wall of text* & *horror vacui*. |
| **Tab 4 · Pergundikan, *Mixtiezen* & Adat** | *(a)* Kartu terkurasi pergundikan & *manumissie* (*Christina van Bengala*, *Candasa van Manicabo*, *Sietjie van Nias*, *Anna Sophia Dints*, *Weeskamer/Diaconie*), *(b)* Tabel komparasi ringkas yurisdiksi ***Raad van Justitie* Padang vs. *Sillidase Landraad*** (adat/penghulu). | Memisahkan isu sosial-moral & pluralisme hukum dari pidana umum. |

---

## 3. Skema Data Minimalis (`justitie_data.json`)

```json
{
  "meta": {
    "period": "1681-1781",
    "counts": { "verified_1757": 6, "obp_cases": 192, "criminal_9xxx": 57, "concubinage_wills": 83, "secondary_book": 1 },
    "epistemic_note": "Lemanire & Sienna (18 Des 1717) bertanda RUJUKAN_BUKU_SEKUNDER sambil menunggu salinan Kamer Amsterdam NA 1.04.02."
  },
  "glossary": [
    { "term": "Exhibitum in Judicio", "cluster": "ACARA_SIDANG", "meaning_id": "...", "archival_example": "NA 8582_0032 (25 Mei 1757)" }
  ],
  "institutions": [
    { "id": "PRESIDENT", "role": "President (Ketua Sidang)", "holder": "Commandeur / Gezaghebber SWK", "function": "...", "named_officials": ["..."] }
  ],
  "execution_sites": [
    { "id": "PULAU_PISANG", "name": "Pulau Pisang", "lat": -0.996, "lng": 100.341, "legal_function": "Pajangan mayat (ten prooije van lugt en voogelen)", "cases": ["Lemanire 1717", "Silameh 1757", "Simadang 1757"] }
  ],
  "cases": [
    { "case_id": "RVJ-1717-LEMANIRE", "year": 1717, "defendant": "Lemanire & Sienna (Nias)", "status_group": "BUDAK_NIAS", "offense": "PEMBUNUHAN", "verdict_class": "BAKAR_TIANG", "epistemic_status": "RUJUKAN_BUKU_SEKUNDER", "source_ref": "Arsya & Ikbal (2024), hlm. 175–176", "summary_id": "...", "excerpt_nl": "..." }
  ],
  "concubinage_cases": [],
  "sunburst_tree": []
}
```

---

## 4. Checklist Kebutuhan & Keamanan Sebelum Implementasi

- [x] **Data Primer & Sekunder:** Seluruh 4 dataset hasil tambang sudah tersimpan dan dikomit di `data/research/` (`17951f8`).
- [x] **Infrastruktur Produksi & CSP:** Nginx + Cloudflare auth (`302/401`) dan CSP (`cdn.jsdelivr.net`, `unpkg.com`) sudah aktif; tinggal tambah 1 blok `rsync` di `scripts/deploy_riset_graf_enclosure.sh` dan 1 kartu tautan di `tools/riset_dashboard/web/index.html`.
- [ ] **Tahap Implementasi (Nanti Saat Disetujui):**
  1. Buat `tools/justitie_padang/build_justitie_bundle.py` (rakit `justitie_data.json` + uji skema & anti-overclaim).
  2. Buat `tools/justitie_padang/web/{index.html,style.css,app.js}` (4 tab, sanitasi `esc()`, ECharts 5 Canvas + Leaflet 2D).
  3. Tambahkan tautan kartu di Dashboard Riset (`/atlas/riset/`) & tautan aktif di banner jembatan Enclosure Salido (`/atlas/riset/enclosure/`).
  4. Uji lokal, audit keamanan XSS/Gitleaks, commit, dan deploy.
