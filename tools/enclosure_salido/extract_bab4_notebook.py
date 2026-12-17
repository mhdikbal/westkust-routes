"""Ekstraksi deterministik korpus cetak (GM, Plakaatboek, DR) dan 29 berkas HTR/GT kunci Bab IV
sesuai perintah pada docs/perintah-ekstraksi-gm-plakaatboek-htr.md dengan rujukan resmi Chicago Style
(Nationaal Archief NL-HaNA 1.04.02 & Liesbeth Keijser 2024, https://doi.org/10.5281/zenodo.11209325).

Idempoten: python3 -B tools/enclosure_salido/extract_bab4_notebook.py"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_CETAK = ROOT / "docs/ekstrak_gm_pb_dr_bab4.md"
OUT_HTR = ROOT / "docs/ekstrak_htr_kunci_bab4.md"
CSV_PACKETS = ROOT / "data/research/enclosure_salido/htr_salido_1670_1738_evidence_packets.csv"

ZENODO_NOTE = (
    "diakses melalui Liesbeth Keijser, *6000 ground truth of VOC and notarial deeds "
    "3.000.000 HTR of VOC, WIC and notarial deeds*, versi 8.1 (Zenodo, 17 Mei 2024), "
    "https://doi.org/10.5281/zenodo.11209325"
)

CHICAGO_PRINTED = {
    "docs/GM/GeneraleMissiven_1.md": (
        "W. Ph. Coolhaas, ed., *Generale Missiven van Gouverneurs-Generaal en Raden aan Heren XVII "
        "der Verenigde Oostindische Compagnie, Deel I: 1610–1638*, Rijks Geschiedkundige Publicatiën "
        "Grote Serie 104 ('s-Gravenhage: Martinus Nijhoff, 1960)"
    ),
    "docs/GM/GeneraleMissiven_4.md": (
        "W. Ph. Coolhaas, ed., *Generale Missiven van Gouverneurs-Generaal en Raden aan Heren XVII "
        "der Verenigde Oostindische Compagnie, Deel IV: 1675–1685*, Rijks Geschiedkundige Publicatiën "
        "Grote Serie 134 ('s-Gravenhage: Martinus Nijhoff, 1971)"
    ),
    "docs/GM/GeneraleMissiven_5.md": (
        "W. Ph. Coolhaas, ed., *Generale Missiven van Gouverneurs-Generaal en Raden aan Heren XVII "
        "der Verenigde Oostindische Compagnie, Deel V: 1686–1697*, Rijks Geschiedkundige Publicatiën "
        "Grote Serie 150 ('s-Gravenhage: Martinus Nijhoff, 1975)"
    ),
    "docs/GM/GeneraleMissiven_6.md": (
        "W. Ph. Coolhaas, ed., *Generale Missiven van Gouverneurs-Generaal en Raden aan Heren XVII "
        "der Verenigde Oostindische Compagnie, Deel VI: 1698–1713*, Rijks Geschiedkundige Publicatiën "
        "Grote Serie 159 ('s-Gravenhage: Martinus Nijhoff, 1976)"
    ),
    "docs/GM/GeneraleMissiven_7.md": (
        "W. Ph. Coolhaas, ed., *Generale Missiven van Gouverneurs-Generaal en Raden aan Heren XVII "
        "der Verenigde Oostindische Compagnie, Deel VII: 1713–1725*, Rijks Geschiedkundige Publicatiën "
        "Grote Serie 164 ('s-Gravenhage: Martinus Nijhoff, 1979)"
    ),
    "docs/GM/GLOBALISE/GM_9.txt": (
        "J. van Goor, ed., *Generale Missiven van Gouverneurs-Generaal en Raden aan Heren XVII "
        "der Verenigde Oostindische Compagnie, Deel IX: 1729–1737*, Rijks Geschiedkundige Publicatiën "
        "Grote Serie 205 ('s-Gravenhage: Instituut voor Nederlandse Geschiedenis / Nijhoff, 1988), korpus teks GLOBALISE"
    ),
    "docs/GM/GLOBALISE/GM_10.txt": (
        "J. van Goor, ed., *Generale Missiven van Gouverneurs-Generaal en Raden aan Heren XVII "
        "der Verenigde Oostindische Compagnie, Deel X: 1737–1743*, Rijks Geschiedkundige Publicatiën "
        "Grote Serie 250 (Den Haag: Instituut voor Nederlandse Geschiedenis, 2004), korpus teks GLOBALISE"
    ),
    "docs/Plakaatboek/PB-3-1678-1709.md": (
        "J. A. van der Chijs, ed., *Nederlandsch-Indisch Plakaatboek, 1602–1811, Derde Deel: 1678–1709* "
        "(Batavia: Landsdrukkerij; 's-Hage: M. Nijhoff, 1886)"
    ),
    "docs/Plakaatboek/PB-4-1709-1743.md": (
        "J. A. van der Chijs, ed., *Nederlandsch-Indisch Plakaatboek, 1602–1811, Vierde Deel: 1709–1743* "
        "(Batavia: Landsdrukkerij; 's-Hage: M. Nijhoff, 1887)"
    ),
    "docs/DR/DR1681.md": (
        "*Dagh-Register gehouden int Casteel Batavia vant passerende daer ter plaetse als over geheel "
        "Nederlands-India, Anno 1681* (Batavia / 's-Gravenhage: Departement van Koloniën / Martinus Nijhoff)"
    ),
}

# Gabungan Bagian 3 (tabel A.1–A.2) + Bagian 5 (TARGETS_CETAK), dengan konteks >= ±25 baris.
TARGETS_CETAK = [
    ("VOC-MC-06 (c. 1635, perdagangan emas pribadi SWK & Jambi)", "docs/GM/GeneraleMissiven_1.md", 13984, 14040),
    ("VOC-MC-07 (1678–1680, dugaan knoeierij Melchior Hurdt)", "docs/GM/GeneraleMissiven_4.md", 3297, 3350),
    ("Pembanding Salido 1676 (tekor residen Salido)", "docs/GM/GeneraleMissiven_4.md", 4612, 4663),
    ("Assajeurs 1677, budak Solor/Nias, & knoeierij Jan de Graeff", "docs/GM/GeneraleMissiven_4.md", 9147, 9239),
    ("Sirkuit Sillida 139 budak Madagaskar & De Graaf (GM IV)", "docs/GM/GeneraleMissiven_4.md", 24696, 24748),
    ("VOC-MC-09 (skorsing Ds. De Pape, pencurian kotak emas)", "docs/GM/GeneraleMissiven_4.md", 30015, 30069),
    ("VOC-MC-13 (1691, emas 17–17½ karat Hofman & rugi kamper)", "docs/GM/GeneraleMissiven_5.md", 10747, 10802),
    ("VOC-MC-18 & VOC-MC-19 (1689, Berghopman Müller, f. IHOO, & rugi emas Coromandel)", "docs/GM/GeneraleMissiven_5.md", 15182, 15301),
    ("VOC-MC-14 & tebusan 1693 (takaran minyak Tiku & lada Air Bangis)", "docs/GM/GeneraleMissiven_5.md", 27096, 27211),
    ("VOC-MC-03, 10, 23 (1696–1697, Boudens, Teluk Buton, & Ds. Valentijn)", "docs/GM/GeneraleMissiven_5.md", 36214, 36299),
    ("VOC-MC-11 (1706, kartel morshandel Padang)", "docs/GM/GeneraleMissiven_6.md", 19445, 19504),
    ("VOC-MC-20 (1708, penilaian De Heyde / Schepmoes)", "docs/GM/GeneraleMissiven_6.md", 24470, 24539),
    ("VOC-MC-12 (1717, skandal Cingkuk, Padang, Baros)", "docs/GM/GeneraleMissiven_7.md", 12759, 12816),
    ("Kasteel Batavia & tekor administrasi SWK (GM VII)", "docs/GM/GeneraleMissiven_7.md", 13571, 13663),
    ("Deportasi ke Kasteel Batavia (GM VII)", "docs/GM/GeneraleMissiven_7.md", 14475, 14527),
    ("VOC-MC-21 (1717–1718, total tekor kas f. 123.983)", "docs/GM/GeneraleMissiven_7.md", 14976, 15035),
    ("Sewa Sirinara 80 rsd (1720, GM VII)", "docs/GM/GeneraleMissiven_7.md", 21262, 21312),
    ("VOC-MC-22 & Kieling 1721 (rugi emas f. 3.044 & runtuhan terowongan Salido)", "docs/GM/GeneraleMissiven_7.md", 25411, 25481),
    ("Perkara Brandstigting Salido (GM IX)", "docs/GM/GLOBALISE/GM_9.txt", 30517, 30577),
    ("Mandat tutup tambang 10 Nov 1735 (GM X)", "docs/GM/GLOBALISE/GM_10.txt", 954, 1010),
    ("Likuidasi Tambang Salido & kapal De Boot 1738 (GM X)", "docs/GM/GLOBALISE/GM_10.txt", 4581, 4640),
    ("VOC-MC-15 (tera garam Baros 1½ kan, GM X)", "docs/GM/GLOBALISE/GM_10.txt", 6701, 6757),
    ("Pembentukan Berg-raad 12 Sep 1679 (PB III)", "docs/Plakaatboek/PB-3-1678-1709.md", 1262, 1312),
    ("Regulasi Weeskamer & emansipasi budak 1686 (PB III, Bagian 3 A.2)", "docs/Plakaatboek/PB-3-1678-1709.md", 6524, 6630),
    ("VOC-MC-16 (1715, larangan pengangkatan Regenten sementara SWK, PB IV)", "docs/Plakaatboek/PB-4-1709-1743.md", 2344, 2398),
    ("Anak luar nikah & larangan repatriasi 1716 (PB IV)", "docs/Plakaatboek/PB-4-1709-1743.md", 3158, 3222),
    ("VOC-MC-01 (10 Mei 1732, kolusi morshandel & pilih budak Nias terbaik, PB IV)", "docs/Plakaatboek/PB-4-1709-1743.md", 11051, 11115),
    ("Pembatasan adopsi semu 1735 (PB IV)", "docs/Plakaatboek/PB-4-1709-1743.md", 13513, 13588),
    ("VOC-MC-17 (21 Feb 1738, pembatalan vonis desersi rekrut Moor, PB IV)", "docs/Plakaatboek/PB-4-1709-1743.md", 15214, 15276),
    ("VOC-MC-08 (10 Jun 1681, pencopotan Johan de Graeff & peninjauan Air Haji, DR 1681)", "docs/DR/DR1681.md", 18198, 18273),
    ("Instruksi Berg-ordre Benjamin Olits (DR 1681, Bagian 3 A.2)", "docs/DR/DR1681.md", 19309, 19359),
    ("Pengiriman 25 pekerja tambang & Jan de Graeff (DR 1681, Bagian 3 A.2)", "docs/DR/DR1681.md", 22492, 22542),
    ("Ekspedisi Thomas de Lima & konteks Sungai Pagu (DR 1681)", "docs/DR/DR1681.md", 23005, 23060),
]

HTR_FILES = [
    ("NL-HaNA_1.04.02_8519_0066.txt", "VOC-MC-04: bunga 8 stuivers/rd Bergmeester Mettenius & genderang gundik"),
    ("NL-HaNA_1.04.02_8496_0148.txt", "VOC-MC-05: kasus Ouderling Joannes Hofman & penangguhan ibadah Melayu"),
    ("NL-HaNA_1.04.02_8536_0320_GT.txt", "VOC-MC-02 (GT_PAGEXML_NA): seleksi 40 budak terkuat (door een soet lyntje)"),
    ("NL-HaNA_1.04.02_8536_0218_GT.txt", "Pelarian 4 budak Madagaskar ke istri mereka & rujukan naamrolle"),
    ("NL-HaNA_1.04.02_8536_0048.txt", "Tanggal kepala surat akta kematian Lijnspossen (22 Jan vs 25 Feb 1737)"),
    ("NL-HaNA_1.04.02_8536_0014.txt", "Selisih 232 (catatan pinggir L6) vs 147+25=172 di De Boot (HTR)"),
    ("NL-HaNA_1.04.02_8536_0014_GT.txt", "Kolasi Ground Truth PAGE XML untuk selisih 232 vs 147+25=172 di De Boot"),
    ("NL-HaNA_1.04.02_8536_0341.txt", "Konteks kalimat 237 lifijgenen ... sonder gereekend 67 slaaven"),
    ("NL-HaNA_1.04.02_8536_0012.txt", "Rujukan penghentian kerja tambang & likuidasi awal 1738"),
    ("NL-HaNA_1.04.02_8536_0015.txt", "Realokasi budak Padang & batas susut gudang niet boven de 3 p=r C=to"),
    ("NL-HaNA_1.04.02_8536_0016.txt", "Penghapusan buku (afschrijving) & penyelesaian pasca-likuidasi"),
    ("NL-HaNA_1.04.02_8536_0093.txt", "Rujukan aturan susut & penyelesaian administrasi Salido"),
    ("NL-HaNA_1.04.02_8536_0095.txt", "Perataan bepaggering (16 Jan 1738) & likuidasi aset Salido"),
    ("NL-HaNA_1.04.02_8488_0403.txt", "Varian pengiriman kapal Sillida dari Madagaskar (236 -> 139 jiwa)"),
    ("NL-HaNA_1.04.02_8584_0085.txt", "Varian pengiriman kapal Sillida dari Madagaskar (244 -> 144 jiwa)"),
    ("NL-HaNA_1.04.02_8510_0030.txt", "Perbandingan header OCR 1739 vs tanggal kontrak Sirinara 18 Jan 1720"),
    ("NL-HaNA_1.04.02_8530_0260.txt", "Permohonan batas susut gudang 3% di Padang (1735)"),
    ("NL-HaNA_1.04.02_8585_0080.txt", "Laporan Ziegenhirtt (Jan 1737) tentang susut 3% sebelum likuidasi"),
    ("NL-HaNA_1.04.02_8494_0184.txt", "Tebus diri kolektif budak Rote @ 40–50 rd (1690)"),
    ("NL-HaNA_1.04.02_8494_0344.txt", "Daftar 11 budak Rote + 6 anak kecil = 17 jiwa (4 Agt 1690)"),
    ("NL-HaNA_1.04.02_8528_0028.txt", "Putusan Raad van Justitie Baros (gerabraakt budak Nias Silen/Badjiloe)"),
    ("NL-HaNA_1.04.02_8528_0029.txt", "Penghentian kirim budak ke Baros & penyewaan 10 vrije Niassers"),
    ("NL-HaNA_1.04.02_8530_0093.txt", "Lanjutan rantai kausal pelarian dan perkara pidana budak Nias di Baros"),
    ("NL-HaNA_1.04.02_8531_0401.txt", "Kebijakan 15 Jan 1736 atas vrije Niassers (Houtbaaij & verpanding)"),
    ("NL-HaNA_1.04.02_9372_0277.txt", "Konteks awal vonis perkara pembakaran Salido (berkas HTR pembanding)"),
    ("NL-HaNA_1.04.02_9372_0278.txt", "Vonis pembakaran hidup-hidup 2 buruh upahan Melayu & algojo budak VOC"),
    ("NL-HaNA_1.04.02_9372_0279.txt", "Lanjutan amar eksekusi & met de koopde pada perkara pembakaran Salido"),
    ("NL-HaNA_1.04.02_9372_0287.txt", "Siksaan pemberat 2 x 25 lb & pemeriksaan terdakwa perkara pembakaran"),
    ("NL-HaNA_1.04.02_9372_0290.txt", "Lanjutan berkas pemeriksaan ulang Padang vs perwira tambang Salido"),
]


def load_packet_index():
    by_fname = {}
    with CSV_PACKETS.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            fn = Path(row["extract_file"]).name
            by_fname.setdefault(fn, []).append(row)
    return by_fname


def normalize_status(header_line2, csv_rows):
    if csv_rows:
        st = csv_rows[0]["reading_status"].strip()
        if st in ("GT_PAGEXML_NA", "HTR_DIVERIFIKASI_PENELITI", "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI"):
            return st
    if "GT_PAGEXML_NA" in header_line2:
        return "GT_PAGEXML_NA"
    if "HTR_DIVERIFIKASI_PENELITI" in header_line2:
        return "HTR_DIVERIFIKASI_PENELITI"
    return "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI"


def parse_inv_scan(fname):
    m = re.match(r"NL-HaNA_1\.04\.02_(\d+)_([0-9A-Za-z_]+)\.txt$", fname)
    if not m:
        return ("?", "?")
    return m.group(1), m.group(2)


def generate_cetak():
    out = [
        "# Ekstrak Verbatim Korpus Cetak Bab IV (*GM*, *Plakaatboek*, *DR*)",
        "",
        "Dokumen ini dihasilkan secara deterministik sesuai prosedur dalam `docs/perintah-ekstraksi-gm-plakaatboek-htr.md` "
        "(mencakup seluruh target Tabel Bagian 3 dan `TARGETS_CETAK` Bagian 5 beserta konteks minimal ±25 baris). "
        "Seluruh teks dipertahankan *verbatim* apa adanya (termasuk variasi ejaan abad ke-17–18 dan anomali OCR seperti `f. IHOO`).",
        "",
        "- **Status Epistemik Koleksi Ini:** `KORPUS_CETAK` (sumber kolonial edisi cetak resmi; angka tidak disatukan lintas periode).",
        "- **Jumlah Entri:** 33 segmen petikan terverifikasi.",
        "",
        "---",
        "",
    ]
    for label, rel_path, start, end in TARGETS_CETAK:
        p = ROOT / rel_path
        chicago = CHICAGO_PRINTED[rel_path]
        out.append(f"## {label}")
        out.append(f"- **Status Epistemik:** `KORPUS_CETAK`")
        out.append(f"- **Rujukan Resmi (Model Chicago):** {chicago}; korpus lokal `{rel_path}` (baris `L{start}–L{end}`).")
        out.append("")
        if not p.exists():
            out.append("> TIDAK_DITEMUKAN_DI_WORKSPACE_LOKAL\n")
            continue
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        hi = min(len(lines), end)
        lo = max(1, start)
        snippet = [f"L{i}: {lines[i-1]}" for i in range(lo, hi + 1)]
        out.append("```text")
        out.extend(snippet)
        out.append("```")
        out.append("")

    out.extend([
        "---",
        "",
        "## Daftar Pustaka (Model Chicago)",
        "",
        "- Coolhaas, W. Ph., ed. *Generale Missiven van Gouverneurs-Generaal en Raden aan Heren XVII der Verenigde Oostindische Compagnie*. Deel I, IV–VII. Rijks Geschiedkundige Publicatiën Grote Serie 104, 134, 150, 159, 164. 's-Gravenhage: Martinus Nijhoff, 1960–1979.",
        "- Goor, J. van, ed. *Generale Missiven van Gouverneurs-Generaal en Raden aan Heren XVII der Verenigde Oostindische Compagnie*. Deel IX–X. Rijks Geschiedkundige Publicatiën Grote Serie 205, 250. Den Haag: Instituut voor Nederlandse Geschiedenis / Martinus Nijhoff, 1988–2004.",
        "- Chijs, J. A. van der, ed. *Nederlandsch-Indisch Plakaatboek, 1602–1811*. Derde Deel (1678–1709) en Vierde Deel (1709–1743). Batavia: Landsdrukkerij; 's-Hage: M. Nijhoff, 1886–1887.",
        "- *Dagh-Register gehouden int Casteel Batavia vant passerende daer ter plaetse als over geheel Nederlands-India, Anno 1681*. Batavia / 's-Gravenhage: Departement van Koloniën / Martinus Nijhoff.",
        "",
    ])
    OUT_CETAK.write_text("\n".join(out), encoding="utf-8")


def generate_htr():
    by_fname = load_packet_index()
    htr_dir = ROOT / "data/research/enclosure_salido/htr_extracts"
    counts = {"GT_PAGEXML_NA": 0, "HTR_DIVERIFIKASI_PENELITI": 0, "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI": 0}
    out = [
        "# Ekstrak Verbatim Sumber HTR & *Ground Truth PAGE XML* Kunci Bab IV",
        "",
        "Dokumen ini mengekstrak **seluruh 29 berkas** pada `HTR_FILES` (`docs/perintah-ekstraksi-gm-plakaatboek-htr.md` Bagian 4–5) secara utuh mulai dari `L1` "
        "agar kepala surat, tanggal, catatan pinggir, dan seluruh isi berkas terbaca tanpa pemotongan. Seluruh rujukan mengikuti **Chicago Style** ke arsip resmi "
        "**Nationaal Archief (NL-HaNA), Den Haag (VOC 1.04.02)** melalui repositori dataset Zenodo resmi proyek HTR/GT VOC.",
        "",
        "---",
        "",
    ]
    for fname, focus in HTR_FILES:
        p = htr_dir / fname
        inv, scan = parse_inv_scan(fname)
        out.append(f"## `{fname}`")
        if not p.exists():
            out.append("> TIDAK_DITEMUKAN_DI_WORKSPACE_LOKAL\n")
            continue
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        hdr2 = lines[1] if len(lines) > 1 else ""
        csv_rows = by_fname.get(fname, [])
        status = normalize_status(hdr2, csv_rows)
        counts[status] += 1
        pkt_ids = ", ".join(f"`{r['packet_id']}`" for r in csv_rows) if csv_rows else "*(berkas HTR pembanding langsung; belum ber-ID paket CSV)*"
        chicago_note = (
            f"Nationaal Archief (NL-HaNA), Den Haag, Archief van de Verenigde Oostindische Compagnie (VOC), "
            f"nummer toegang 1.04.02, inv.nr. {inv}, scan {scan}, baris L1–L{len(lines)}, {ZENODO_NOTE}."
        )
        out.append(f"- **ID Paket / Referensi:** {pkt_ids}")
        out.append(f"- **Fokus Verifikasi:** {focus}")
        out.append(f"- **Status Epistemik:** `{status}`")
        out.append(f"- **Rujukan Resmi (Model Chicago):** {chicago_note}")
        out.append("")
        out.append("```text")
        out.extend(f"L{i}: {line}" for i, line in enumerate(lines, 1))
        out.append("```")
        out.append("")

    out.extend([
        "---",
        "",
        "## Rekapitulasi Status Epistemik (29 Berkas)",
        f"- `GT_PAGEXML_NA`: **{counts['GT_PAGEXML_NA']}** berkas",
        f"- `HTR_DIVERIFIKASI_PENELITI`: **{counts['HTR_DIVERIFIKASI_PENELITI']}** berkas",
        f"- `HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI`: **{counts['HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI']}** berkas",
        "",
        "## Daftar Pustaka Arsip & Dataset (Model Chicago)",
        "",
        "- Nationaal Archief (NL-HaNA), Den Haag. *Archief van de Verenigde Oostindische Compagnie (VOC), 1602–1795*. Nummer toegang 1.04.02.",
        "- Keijser, Liesbeth. *6000 ground truth of VOC and notarial deeds 3.000.000 HTR of VOC, WIC and notarial deeds*. Versi 8.1. Zenodo, 17 Mei 2024. https://doi.org/10.5281/zenodo.11209325.",
        "",
    ])
    OUT_HTR.write_text("\n".join(out), encoding="utf-8")
    return counts


if __name__ == "__main__":
    generate_cetak()
    counts = generate_htr()
    print("Generated:", OUT_CETAK.relative_to(ROOT), "and", OUT_HTR.relative_to(ROOT))
    print("HTR counts:", counts)
