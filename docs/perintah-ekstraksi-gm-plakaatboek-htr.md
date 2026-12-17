# Perintah Ekstraksi Terstruktur: *Generale Missiven* (GM), *Plakaatboek* (PB), *Dagh-Register* (DR), dan Sumber HTR VOC

Dokumen ini berisi **perintah siap pakai** (untuk dijalankan melalui LLM lokal seperti **Neon** maupun skrip Python/Bash di repositori lokal Anda) guna mengekstrak petikan *verbatim* dari korpus cetak (*GM*, *PB*, *DR*) dan berkas ekstrak **HTR / Ground Truth PAGE XML** (`NA VOC 1.04.02`) ke dalam format `.md` yang bersih dan siap diunggah untuk verifikasi langsung penyusunan **Bab IV**.

---

## 1. Aturan Ketat Ekstraksi (Wajib Diterapkan)

1. **Dilarang Mengarang atau Memperhalus Teks (*Zero Silent Editing*):** Pertahankan ejaan asli Belanda/Jerman abad ke-17–18, tanda baca, kesalahan OCR mesin (misalnya `f. IHOO` pada `GM V` hlm. 327, `Manssta` pada `9372_0278`, `Ercq` pada `7964_0020`), dan selisih hitung juru tulis VOC apa adanya.
2. **Sertakan Konteks Baris (`± 25 baris`):** Jangan hanya mengambil 1 kalimat terpotong. Ekstrak rentang baris yang memuat **kepala surat/tanggal/resolusi**, **isi pokok**, dan **penutup/tanda tangan** agar konteks subjek dan waktunya tidak kabur.
3. **Pisahkan Status Epistemik Setiap Petikan:**
   * `KORPUS_CETAK` (untuk *GM*, *PB*, *DR*, Vogel)
   * `GT_PAGEXML_NA` (untuk transkripsi pelatihan manusia *Ground Truth* PAGE XML)
   * `HTR_DIVERIFIKASI_PENELITI` (untuk HTR yang sudah dicocokkan dengan citra pindai asli)
   * `HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI` (untuk HTR luaran mesin Transkribus yang belum dicek terhadap citra pindai asli)
4. **Hapus Jalur Komputer Lokal:** Pada berkas luaran `.md` yang akan diunggah, gunakan rujukan arsip/cetak resmi (misalnya `GM V: 326–327` atau `NA VOC 1.04.02, inv.nr. 8519, scan 0066, L10–L31`), **bukan** tautan jalur lokal `file:///Users/...`.

---

## 2. Prompt Perintah Siap Pakai untuk LLM Lokal (Neon)

Salin dan tempelkan prompt berikut ke **Neon** di lingkungan lokal Anda:

```markdown
Tugas: Ekstrak petikan VERBATIM beserta konteks ±25 baris sebelum dan sesudah dari daftar file sumber lokal di bawah ini untuk verifikasi Bab IV tesis Calculative Enclosure Tambang Emas Salido.

ATURAN KETAT:
1. DILARANG mengarang, menambah, meringkas tanpa teks asli, atau memperbaiki ejaan/angka OCR secara diam-diam.
2. Jika suatu file atau rentang baris tidak ditemukan di workspace lokal, tuliskan secara eksplisit: "TIDAK_DITEMUKAN_DI_WORKSPACE_LOKAL" dan JANGAN mengisi celahnya.
3. Untuk setiap petikan, wajib tampilkan metadata persis:
   - ID Referensi (mis. VOC-MC-01 / HTR-P3-12)
   - Rujukan Resmi (Edisi Cetak/Halaman atau NA VOC 1.04.02, inv.nr., scan, baris L_start–L_end)
   - Status Epistemik (KORPUS_CETAK / GT_PAGEXML_NA / HTR_DIVERIFIKASI_PENELITI / HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI)
   - Teks Verbatim Asli (dalam blok kutipan persis seperti isi file, tanpa menghapus catatan pinggir atau angka yang tampak ganjil).
4. Jangan sertakan tautan file:///Users/... pada output akhir.
5. Simpan hasil ekstraksi menjadi dua file terpisah di folder output Anda:
   - `ekstrak_gm_pb_dr_bab4.md` (khusus korpus cetak GM, Plakaatboek, DR)
   - `ekstrak_htr_kunci_bab4.md` (khusus ekstrak HTR dan GT PAGE XML)

Kerjakan berdasarkan DAFTAR TARGET EKSTRAKSI di bawah ini.
```

---

## 3. Daftar Target Ekstraksi A — Korpus Cetak (*GM*, *Plakaatboek*, *DR*)

### A.1. *Generale Missiven* (GM) — Fokus *Stewardship*, *Moral Hazard*, & Operasional Salido
| ID / Konteks | Berkas Lokal Target | Rentang Baris Target | Fokus Verifikasi |
| :--- | :--- | :--- | :--- |
| **`VOC-MC-06`** (c.1635, *ontrouwelijck* emas SWK) | `docs/GM/GeneraleMissiven_1.md` | `L14009–L14015` (+konteks) | Perdagangan emas pribadi *koopman* SWK & Jambi |
| **`VOC-MC-07`** (1678–1680, Melchior Hurdt) | `docs/GM/GeneraleMissiven_4.md` | `L3322–L3325` (+konteks) | Dugaan *knoeierij* Hurdt (*verdacht van knoeierij*) |
| **Pembanding 1676–1677 & De Graeff** | `docs/GM/GeneraleMissiven_4.md` | `L4637–L4638`, `L9172–L9174`, `L9214` | Tekor residen Salido 1676; kesalahan *assajeurs* 1677; *knoeierij* De Graeff |
| **Sirkuit *Sillida* (`139` budak) & `VOC-MC-09`** | `docs/GM/GeneraleMissiven_4.md` | `L24721–L24723`, `L30040–L30044` | Kedatangan `139` budak Madagaskar; pencurian & skorsing Ds. De Pape |
| **`VOC-MC-13`** (1691, emas `17–17½` karat) | `docs/GM/GeneraleMissiven_5.md` | `L10772–L10777` (+konteks) | Pertanggungjawaban Hofman & rugi kamper-kemenyan `f 22.299` |
| **`VOC-MC-18`** (1689, Berghopman Müller) | `docs/GM/GeneraleMissiven_5.md` | `L15207–L15250` (+konteks) | Pencucian `146.000 pond` *slam*, keluhan penambang, cek angka OCR `f. IHOO` (hlm. 327) |
| **`VOC-MC-19`** (1685–1686, emas kadar rendah) | `docs/GM/GeneraleMissiven_5.md` | `L15272–L15276` (+konteks) | Kerugian `f. 15.572` di Koromandel & denda `1.000 rd` Boudens/Hofman |
| **`VOC-MC-14`** & **Tebusan 1693** | `docs/GM/GeneraleMissiven_5.md` | `L27121–L27123`, `L27186` | Pembesaran takaran minyak Tiku & lada Air Bangis oleh Hofman |
| **`VOC-MC-03`, `10`, `23`** (1696–1697, Boudens & Valentijn) | `docs/GM/GeneraleMissiven_5.md` | `L36239–L36274` (+konteks) | Teluk Buton (*Abraham Bouden's volck*), pengalihan tukang/budak/kapal, Valentijn |
| **`VOC-MC-11` & `VOC-MC-20`** (1706–1708) | `docs/GM/GeneraleMissiven_6.md` | `L19470–L19479`, `L24495–L24514` | Kartel *morshandel* Padang & penilaian Schepmoes atas kemunduran dagang |
| **`VOC-MC-12` & `VOC-MC-21`** (1717–1718) | `docs/GM/GeneraleMissiven_7.md` | `L12784–L12791`, `L13596`, `L13637–L13638`, `L14500–L14502`, `L15001–L15010` | Skandal Cingkuk/Padang/Baros, *Kasteel Batavia*, dan total tekor kas `f. 123.983` |
| **Sewa Sirinara 1720, `VOC-MC-22`, & Kieling 1721** | `docs/GM/GeneraleMissiven_7.md` | `L21287`, `L25436–L25456` | Sewa `80 rsd`, rugi emas Cingkuk `f. 3.044`, dan runtuhan terowongan Kieling |
| **Perkara *Brandstigting* Salido** | `docs/GM/GLOBALISE/GM_9.txt` | `L30542–L30552` (+konteks) | Sengketa prosedural pengadilan pembakaran di Tambang Salido |
| **Mandat Tutup 1735, Likuidasi 1738, & `VOC-MC-15`** | `docs/GM/GLOBALISE/GM_10.txt` | `L979–L985`, `L4606–L4615`, `L6726–L6732` | Perintah *Heren XVII* 10 Nov 1735, realokasi *De Boot*, tera garam Baros `1½ kan` |

### A.2. *Nederlandsch-Indisch Plakaatboek* (PB) & *Dagh-Register* (DR)
| ID / Konteks | Berkas Lokal Target | Rentang Baris Target | Fokus Verifikasi |
| :--- | :--- | :--- | :--- |
| **Pembentukan *Berg-raad* 1679 & aturan budak** | `docs/Plakaatboek/PB-3-1678-1709.md` | `L1287`, `L6549–L6605` | Dasar kelembagaan dewan tambang dan regulasi budak |
| **`VOC-MC-16`** (1715, larangan angkat *Regenten*) | `docs/Plakaatboek/PB-4-1709-1743.md` | `L2369–L2373` (+konteks) | Larangan pengangkatan sementara *Regenten* oleh pegawai SWK |
| **Larangan repatriasi & adopsi semu** | `docs/Plakaatboek/PB-4-1709-1743.md` | `L3183–L3197`, `L13538–L13563` | Anak luar nikah pegawai Eropa & pembatasan adopsi |
| **`VOC-MC-01`** (10 Mei 1732, kolusi budak Nias) | `docs/Plakaatboek/PB-4-1709-1743.md` | `L11076–L11090` (+konteks) | Pembiaran *morshandel* dengan syarat pilih budak terbaik |
| **`VOC-MC-17`** (21 Feb 1738, rekrut Moor) | `docs/Plakaatboek/PB-4-1709-1743.md` | `L15239–L15251` (+konteks) | Pembatalan vonis desersi Eropa atas rekrut Moor oleh Batavia |
| **`VOC-MC-08` & Ekspedisi De Lima 1681** | `docs/DR/DR1681.md` | `L18223`, `L18244–L18248`, `L19334`, `L22517`, `L23030` | Pencopotan Johan de Graeff (10 Jun 1681) dan konteks Sungai Pagu |

---

## 4. Daftar Target Ekstraksi B — Berkas HTR & *Ground Truth PAGE XML* (`NA VOC 1.04.02`)

### B.1. Berkas Korupsi/Eksploitasi & Audit Selisih Likuidasi 1737–1738
| Berkas Ekstrak Target | Baris Target | Tujuan Verifikasi Utama |
| :--- | :--- | :--- |
| `data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8519_0066.txt` | Seluruh file (`L1–L40`) | `VOC-MC-04`: bunga `8 stuivers/rd` *Bergmeester* Mettenius & genderang gundik |
| `data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8496_0148.txt` | Seluruh file (`L1–L45`) | `VOC-MC-05`: kasus *Ouderling* Joannes Hofman & penangguhan ibadah Melayu |
| `data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8536_0320_GT.txt` | Seluruh file (`L1–L35`) | `VOC-MC-02` (`GT_PAGEXML_NA`): seleksi 40 budak terkuat (*door een soet lyntje*) |
| `data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8536_0218_GT.txt` | Seluruh file (`L1–L35`) | Pelarian 4 budak Madagaskar ke istri mereka & rujukan *naamrolle* |
| `data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8536_0048.txt` | **`L1–L25` (wajib dari baris 1!)** | Cek tanggal kepala surat akta kematian *Lijnspossen* (**22 Jan vs 25 Feb 1737**) |
| `data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8536_0014.txt` & `_0014_GT.txt` | Seluruh file | Uji selisih `232` (catatan pinggir L6) vs `147+25=172` di *De Boot* |
| `data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8536_0341.txt` | Seluruh file | Uji konteks kalimat `237: lifijgenen ... sonder gereekend 67 slaaven` |
| `data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8536_0012.txt`, `0015.txt`, `0016.txt`, `0093.txt`, `0095.txt` | Seluruh file | Realokasi 67 budak Padang, batas susut `niet boven de 3 p=r C=to`, dan perataan *bepaggering* |

### B.2. Berkas HTR Paralel, Peradilan Pidana, & *Vrije Niassers*
| Berkas Ekstrak Target | Baris Target | Tujuan Verifikasi Utama |
| :--- | :--- | :--- |
| `NL-HaNA_1.04.02_8488_0403.txt` & `NL-HaNA_1.04.02_8584_0085.txt` | Seluruh file | Uji varian kapal *Sillida* (`236→139` vs `244→144`) |
| `NL-HaNA_1.04.02_8510_0030.txt` | Seluruh file | Cek *header* OCR `1739` vs tanggal kontrak Sirinara `18 Jan 1720` |
| `NL-HaNA_1.04.02_8530_0260.txt` & `NL-HaNA_1.04.02_8585_0080.txt` | Seluruh file | Kesinambungan norma batas susut gudang `3%` (1735 & 1736/1737) |
| `NL-HaNA_1.04.02_8494_0184.txt` & `NL-HaNA_1.04.02_8494_0344.txt` | Seluruh file | Penebusan diri kolektif 11 budak Rote + 6 anak kecil (`4 Agt 1690`) |
| `NL-HaNA_1.04.02_8528_0028.txt`, `0029.txt`, `8530_0093.txt`, `8531_0401.txt` | Seluruh file | Rantai kausal eksekusi *gerabraakt* Baros → penghentian kirim budak → *vrije Niassers* di *Houtbaaij* |
| `NL-HaNA_1.04.02_9372_0277.txt`, `0278.txt`, `0279.txt`, `0287.txt`, `0290.txt` | Seluruh file | Cek verbatim `Manssta` & `met de koopde` pada vonis pembakaran buruh upahan Melayu |

---

## 5. Skrip Python Otomatis (Alternatif Deterministik di Terminal Lokal)

Jika Anda ingin mengekstrak seluruh baris di atas secara deterministik tanpa risiko model AI memotong atau mengubah teks, simpan skrip ini sebagai `extract_for_notebook.py` di root repositori Anda dan jalankan dengan `python3 extract_for_notebook.py`:

```python
from pathlib import Path

ROOT = Path(".")
OUT_CETAK = Path("ekstrak_gm_pb_dr_bab4.md")
OUT_HTR = Path("ekstrak_htr_kunci_bab4.md")

TARGETS_CETAK = [
    ("VOC-MC-06 (GM I, c.1635)", "docs/GM/GeneraleMissiven_1.md", 14000, 14025),
    ("VOC-MC-07 (GM IV, Hurdt)", "docs/GM/GeneraleMissiven_4.md", 3315, 3335),
    ("Pembanding Salido 1676 (GM IV)", "docs/GM/GeneraleMissiven_4.md", 4630, 4645),
    ("Assajeurs 1677 & De Graeff (GM IV)", "docs/GM/GeneraleMissiven_4.md", 9165, 9225),
    ("Sillida 139 (GM IV)", "docs/GM/GeneraleMissiven_4.md", 24715, 24735),
    ("VOC-MC-09 De Pape (GM IV)", "docs/GM/GeneraleMissiven_4.md", 30030, 30055),
    ("VOC-MC-13 Hofman emas (GM V)", "docs/GM/GeneraleMissiven_5.md", 10765, 10785),
    ("VOC-MC-18 & 19 Muller/Boudens (GM V)", "docs/GM/GeneraleMissiven_5.md", 15200, 15285),
    ("VOC-MC-14 Takaran Hofman (GM V)", "docs/GM/GeneraleMissiven_5.md", 27115, 27195),
    ("VOC-MC-03, 10, 23 Boudens/Valentijn (GM V)", "docs/GM/GeneraleMissiven_5.md", 36230, 36285),
    ("VOC-MC-11 Morshandel 1706 (GM VI)", "docs/GM/GeneraleMissiven_6.md", 19465, 19490),
    ("VOC-MC-20 De Heyde/Schepmoes (GM VI)", "docs/GM/GeneraleMissiven_6.md", 24485, 24525),
    ("VOC-MC-12 Skandal 1717 (GM VII)", "docs/GM/GeneraleMissiven_7.md", 12775, 12800),
    ("Kasteel Batavia & Tekor (GM VII)", "docs/GM/GeneraleMissiven_7.md", 13590, 13645),
    ("Deportasi Kasteel Batavia (GM VII)", "docs/GM/GeneraleMissiven_7.md", 14495, 14510),
    ("VOC-MC-21 Tekor 123.983 (GM VII)", "docs/GM/GeneraleMissiven_7.md", 14995, 15020),
    ("Sewa Sirinara 1720 (GM VII)", "docs/GM/GeneraleMissiven_7.md", 21280, 21295),
    ("VOC-MC-22 & Kieling 1721 (GM VII)", "docs/GM/GeneraleMissiven_7.md", 25430, 25465),
    ("Brandstigting Salido (GM 9)", "docs/GM/GLOBALISE/GM_9.txt", 30535, 30560),
    ("Mandat Tutup 1735 (GM 10)", "docs/GM/GLOBALISE/GM_10.txt", 970, 995),
    ("Likuidasi 1738 (GM 10)", "docs/GM/GLOBALISE/GM_10.txt", 4600, 4625),
    ("VOC-MC-15 Tera Garam Baros (GM 10)", "docs/GM/GLOBALISE/GM_10.txt", 6720, 6740),
    ("Berg-raad 1679 (PB-3)", "docs/Plakaatboek/PB-3-1678-1709.md", 1280, 1300),
    ("VOC-MC-16 Regenten 1715 (PB-4)", "docs/Plakaatboek/PB-4-1709-1743.md", 2360, 2380),
    ("Anak luar nikah 1716 (PB-4)", "docs/Plakaatboek/PB-4-1709-1743.md", 3175, 3205),
    ("VOC-MC-01 Kolusi Nias 1732 (PB-4)", "docs/Plakaatboek/PB-4-1709-1743.md", 11070, 11100),
    ("Adopsi semu 1735 (PB-4)", "docs/Plakaatboek/PB-4-1709-1743.md", 13530, 13570),
    ("VOC-MC-17 Rekrut Moor 1738 (PB-4)", "docs/Plakaatboek/PB-4-1709-1743.md", 15230, 15260),
    ("VOC-MC-08 De Graeff & De Lima (DR 1681)", "docs/DR/DR1681.md", 18215, 18260),
    ("Ekspedisi De Lima Sungai Pagu (DR 1681)", "docs/DR/DR1681.md", 23020, 23060),
]

HTR_FILES = [
    "NL-HaNA_1.04.02_8519_0066.txt",
    "NL-HaNA_1.04.02_8496_0148.txt",
    "NL-HaNA_1.04.02_8536_0320_GT.txt",
    "NL-HaNA_1.04.02_8536_0218_GT.txt",
    "NL-HaNA_1.04.02_8536_0048.txt",
    "NL-HaNA_1.04.02_8536_0014.txt",
    "NL-HaNA_1.04.02_8536_0014_GT.txt",
    "NL-HaNA_1.04.02_8536_0341.txt",
    "NL-HaNA_1.04.02_8536_0012.txt",
    "NL-HaNA_1.04.02_8536_0015.txt",
    "NL-HaNA_1.04.02_8536_0016.txt",
    "NL-HaNA_1.04.02_8536_0093.txt",
    "NL-HaNA_1.04.02_8536_0095.txt",
    "NL-HaNA_1.04.02_8488_0403.txt",
    "NL-HaNA_1.04.02_8584_0085.txt",
    "NL-HaNA_1.04.02_8510_0030.txt",
    "NL-HaNA_1.04.02_8530_0260.txt",
    "NL-HaNA_1.04.02_8585_0080.txt",
    "NL-HaNA_1.04.02_8494_0184.txt",
    "NL-HaNA_1.04.02_8494_0344.txt",
    "NL-HaNA_1.04.02_8528_0028.txt",
    "NL-HaNA_1.04.02_8528_0029.txt",
    "NL-HaNA_1.04.02_8530_0093.txt",
    "NL-HaNA_1.04.02_8531_0401.txt",
    "NL-HaNA_1.04.02_9372_0277.txt",
    "NL-HaNA_1.04.02_9372_0278.txt",
    "NL-HaNA_1.04.02_9372_0279.txt",
    "NL-HaNA_1.04.02_9372_0287.txt",
    "NL-HaNA_1.04.02_9372_0290.txt",
]

with OUT_CETAK.open("w", encoding="utf-8") as f:
    f.write("# Ekstrak Verbatim Korpus Cetak (GM, Plakaatboek, DR)\n\n")
    for label, rel_path, start, end in TARGETS_CETAK:
        p = ROOT / rel_path
        f.write(f"## {label}\n- **Sumber:** `{rel_path}` (`L{start}–L{end}`)\n\n")
        if not p.exists():
            f.write("> TIDAK_DITEMUKAN_DI_WORKSPACE_LOKAL\n\n")
            continue
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        snippet = [f"L{i}: {lines[i-1]}" for i in range(max(1, start), min(len(lines), end) + 1)]
        f.write("```text\n" + "\n".join(snippet) + "\n```\n\n")

with OUT_HTR.open("w", encoding="utf-8") as f:
    f.write("# Ekstrak Verbatim Sumber HTR & GT PAGE XML Kunci Bab IV\n\n")
    htr_dir = ROOT / "data/research/enclosure_salido/htr_extracts"
    for fname in HTR_FILES:
        p = htr_dir / fname
        f.write(f"## {fname}\n\n")
        if not p.exists():
            f.write("> TIDAK_DITEMUKAN_DI_WORKSPACE_LOKAL\n\n")
            continue
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        numbered = [f"L{i}: {line}" for i, line in enumerate(lines, 1)]
        f.write("```text\n" + "\n".join(numbered) + "\n```\n\n")

print("Selesai:", OUT_CETAK, "dan", OUT_HTR)
```

Setelah skrip atau perintah di atas menghasilkan **`ekstrak_gm_pb_dr_bab4.md`** dan **`ekstrak_htr_kunci_bab4.md`**, unggah kedua berkas tersebut ke notebook agar seluruh kutipan dan angka dapat diuji silang langsung sebelum penulisan final **Bab IV**.
