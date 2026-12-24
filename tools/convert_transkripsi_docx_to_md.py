#!/usr/bin/env python3
"""Konversi korpus transkripsi manual peneliti (*.docx) menjadi Markdown terindeks.

Membaca:
  docs/transkripsi-1682-1738/*.docx

Menghasilkan:
  docs/transkripsi-1682-1738/md/<slug>.md
  docs/transkripsi-1682-1738/INDEX_KORPUS_TRANSKRIPSI_1682_1738.md
"""
from __future__ import annotations

import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCX_DIR = ROOT / "docs" / "transkripsi-1682-1738"
MD_DIR = DOCX_DIR / "md"
INDEX_PATH = DOCX_DIR / "INDEX_KORPUS_TRANSKRIPSI_1682_1738.md"

NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
URL_RE = re.compile(r"https?://\S+", re.I)
SCAN_RE = re.compile(r"NL-HaNA_1\.04\.02_\d+_\d+")
INV_RE = re.compile(r"1\.04\.02[^\n]*|\b(?:7542|7964|8463|8492|8495|8536)\b")

DOCS = [
    ("penelitian-salida-1682.docx", "penelitian-salida-1682.md", "Korpus Transkripsi Manual Tambang Salido 1681-1718 (NA 7964, 8492, 8495, 7542)"),
    ("Dari Sillida-1733.docx", "dari-sillida-1733.md", "Korpus Transkripsi Manual Dari Sillida 1733 (Madagaskar 201/208, Het Duijfjen, Rapat Dewan)"),
    ("Salido-1736.docx", "salido-1736.md", "Korpus Transkripsi Manual Salido April 1736 (NA 8463_0031, Laporan Bollmann & Ziegenhirt)"),
    ("Salida-1738.docx", "salida-1738.md", "Korpus Transkripsi Manual Penutupan Tambang Salida 1736-1738 & Register Visum Budak (NA 8536_0230)"),
]


def load_paragraphs(docx_path: Path) -> list[str]:
    with zipfile.ZipFile(docx_path) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    paras: list[str] = []
    for p in root.findall(".//w:p", NS):
        txt = "".join(t.text for t in p.findall(".//w:t", NS) if t.text).strip()
        if txt:
            paras.append(txt)
    return paras


def is_section_heading(text: str) -> bool:
    if len(text) > 150:
        return False
    patterns = (
        r"^1\.04\.02\b",
        r"^https?://",
        r"^Dari Sillida,",
        r"^Sillida, di Pantai Barat",
        r"^Sillida,\s+\d+",
        r"^Salido,\s+\d+",
        r"^Poulo Chinco,\s+den\b",
        r"^Pulau Cingkuk,\s+\d+",
        r"^Van Sumatra",
        r"^Dari Pantai Barat Sumatra,",
        r"^Dibuat pada\s+",
        r"^INVENTARIS HARTA PENINGGALAN",
        r"^PENUTUP INVENTARIS$",
        r"^Di Tambang Emas Sillida",
        r"^Tambang (?:Emas )?Sillida",
        r"^(?:Senin|Selasa|Rabu|Kamis|Jumat|Sabtu|Minggu),\s+\d+\s+",
        r"^(?:Maandag|Dingsdag|Woensdag|Donderdag|Vrijdag|Zaterdag|Zondag),\s+den\s+\d+",
        r"^Terjemahan(?:\s+Bahasa\s+Indonesia|\s+ringkasnya|\s+catatan|\s+judul)?:?$",
        r"^Dua orang pelarian",
        r"^Perjalanan pejabat VOC",
        r"^Rapat Dewan Politik",
    )
    return any(re.match(pat, text, re.I) for pat in patterns)


def build_markdown(docx_name: str, title: str, paras: list[str]) -> str:
    joined = "\n".join(paras)
    scans = sorted(set(SCAN_RE.findall(joined)))
    urls = sorted(set(URL_RE.findall(joined)))
    scans_str = ", ".join(scans) if scans else "lihat_tajuk_internal"
    lines = [
        "---",
        f"sumber_docx: docs/transkripsi-1682-1738/{docx_name}",
        "source_layer: TRANSKRIPSI_PENELITI_DOCX",
        "verification_status: TRANSKRIPSI_MANUAL_PENELITI",
        "peneliti: Ikbal",
        f"jumlah_paragraf: {len(paras)}",
        f"scan_na_terdeteksi: \"{scans_str}\"",
        "---",
        "",
        f"# {title}",
        "",
        "> **Catatan Epistemik:** Teks ini hasil konversi deterministik dari berkas kerja peneliti "
        f"`docs/transkripsi-1682-1738/{docx_name}` (transkripsi manual/Transkribus & terjemahan peneliti). "
        "Nomor paragraf asli dipertahankan lewat penanda `[P<n>]` pada tiap paragraf agar rujukan baris akurat.",
        "",
    ]
    if urls:
        lines.append("**Tautan Arsip NA yang Tercantum dalam Naskah:**")
        for u in urls:
            lines.append(f"- {u}")
        lines.append("")

    for idx, p in enumerate(paras):
        if is_section_heading(p):
            lines.append(f"### [P{idx}] {p}")
        else:
            lines.append(f"[P{idx}] {p}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def extract_visum_rows(md_lines: list[str]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    i = 0
    while i < len(md_lines):
        ln = md_lines[i]
        m = re.match(r"^### \[P(\d+)\] (Dibuat pada .+)$", ln)
        if m:
            date_hdr = m.group(2).replace("Dibuat pada ", "").rstrip(".")
            start_line = i + 1
            end_line = start_line
            block: list[str] = []
            j = i + 1
            while j < len(md_lines) and not md_lines[j].startswith("### [P"):
                if md_lines[j].strip():
                    block.append(md_lines[j])
                    end_line = j + 1
                j += 1
            block_txt = " ".join(block)
            surgeon = ""
            for b in block:
                if "ahli bedah" in b.lower():
                    surgeon = re.sub(r"^\[P\d+\]\s*", "", b).rstrip(";")
                    break
            names_m = re.search(r"bernama\s+([^,.]+(?:,\s*[^,.]+)*(?:,\s*dan\s+[^,.]+)?)", block_txt, re.I)
            subject = names_m.group(1).strip() if names_m else "(lihat teks akta)"
            cause_m = re.search(r"meninggal akibat\s+([^.;]+)", block_txt, re.I)
            cause = cause_m.group(1).strip() if cause_m else "(lihat teks akta)"
            rows.append({
                "date": date_hdr,
                "surgeon": surgeon,
                "subject": subject,
                "cause": cause,
                "lines": f"L{start_line}-L{end_line}",
            })
            i = j
        else:
            i += 1
    return rows


def find_marker_line(md_lines: list[str], pattern: str) -> int | None:
    rx = re.compile(pattern, re.I)
    for idx, ln in enumerate(md_lines, start=1):
        if rx.search(ln):
            return idx
    return None


def main() -> int:
    MD_DIR.mkdir(parents=True, exist_ok=True)
    md_cache: dict[str, list[str]] = {}
    summary_rows: list[tuple[str, str, int, int, str]] = []

    for docx_name, md_name, title in DOCS:
        docx_path = DOCX_DIR / docx_name
        paras = load_paragraphs(docx_path)
        md_text = build_markdown(docx_name, title, paras)
        md_path = MD_DIR / md_name
        md_path.write_text(md_text, encoding="utf-8")
        lines = md_text.splitlines()
        md_cache[md_name] = lines
        scans = sorted(set(SCAN_RE.findall(md_text)))
        summary_rows.append((docx_name, md_name, len(paras), len(lines), ", ".join(scans) if scans else "-"))
        print(f"wrote {md_path.relative_to(ROOT)}: {len(paras)} paras, {len(lines)} lines")

    p82 = md_cache["penelitian-salida-1682.md"]
    p33 = md_cache["dari-sillida-1733.md"]
    p36 = md_cache["salido-1736.md"]
    p38 = md_cache["salida-1738.md"]

    visum_rows = extract_visum_rows(p38)

    anchors = [
        ("penelitian-salida-1682.md", "NA 7964_0023 — Surat ke GG Cornelis Speelman & Inspeksi Princenstolle / Oudemijne / Zuijderschagt (12 Mar 1682)", find_marker_line(p82, r"NL-HaNA_1\.04\.02_7964_0023")),
        ("penelitian-salida-1682.md", "Inventaris Harta Peninggalan Kepala Tambang Benjamin Olitsch (Padang, 8 Juli 1682)", find_marker_line(p82, r"INVENTARIS HARTA PENINGGALAN BENJAMIN OLITSCH")),
        ("penelitian-salida-1682.md", "NA 8492 — Surat Pantai Barat Sumatra (25 Jul 1687): Ponglous Ampat Soucas, Dato Siri Nara (f 3.074:5:1), Sillidase geregtigheijt (f 892:2:3)", find_marker_line(p82, r"\[P7312\]|8492 1687 mrt")),
        ("penelitian-salida-1682.md", "NA 8495 — Surat Pantai Barat Sumatra (29 Des 1691)", find_marker_line(p82, r"8495 1691 dec\. 29")),
        ("penelitian-salida-1682.md", "NA 7542 — Surat Pantai Barat Sumatra (7 Mar 1718): Radja Aijer Hadja, 2 pelarian & Kapten Bugis Silvius dari Majutti", find_marker_line(p82, r"7542 1718 maart 20")),
        ("dari-sillida-1733.md", "Surat dari Sillida (20 Okt 1733): Kedatangan kapal 't Huijs ten Donk membawa 201/208 budak Madagaskar", find_marker_line(p33, r"^### \[P0\] Dari Sillida, 20 Oktober 1733")),
        ("dari-sillida-1733.md", "Surat dari Sillida (20 Des 1733): Rumah sakit Pulau Cingkuk pindah ke tambang & tutup buku beban f 171.441:14:8", find_marker_line(p33, r"^### \[P17\] Sillida,")),
        ("dari-sillida-1733.md", "Resolusi Dewan Politik (24 Agt 1733): Kedatangan 4 terhukum kerja rantai kapal Het Duijfjen", find_marker_line(p33, r"^\[P130\]")),
        ("salido-1736.md", "NA 8463_0031 — Laporan Kemajuan Tambang Van Cloon, Lubang Udara, & Printsen (31 Mar – 9 Apr 1736)", find_marker_line(p36, r"Salido, 9 April 1736")),
        ("salida-1738.md", "NA 8536_0230 — Penutupan & Pengosongan Tambang Emas Sillida (26 Jan 1738; 67 budak ke Padang, sewa 160 rd/th)", find_marker_line(p38, r"NL-HaNA_1\.04\.02_8536_0230")),
        ("salida-1738.md", "Awal Register Akta Visum Kematian Budak Tambang Salido (8 Okt 1736 – Des 1737)", find_marker_line(p38, r"Dibuat pada 8 Oktober 1736")),
    ]

    idx_lines = [
        "# Indeks Korpus Transkripsi Manual Peneliti (1682–1738)",
        "",
        "> **Status Epistemik:** `TRANSKRIPSI_PENELITI_DOCX` (`TRANSKRIPSI_MANUAL_PENELITI`, Peneliti: Ikbal). "
        "Korpus ini merupakan transkripsi manual dan terjemahan peneliti dari naskah VOC `NA 1.04.02` serta disusun terpisah dari baris `HTR_UNCHECKED`.",
        "",
        "## 1. Daftar Berkas Markdown Hasil Konversi",
        "",
        "| Berkas Asal (`.docx`) | Markdown (`docs/transkripsi-1682-1738/md/`) | Paragraf | Baris MD | Scan NA Terdeteksi |",
        "| :--- | :--- | ---: | ---: | :--- |",
    ]
    for docx_name, md_name, n_par, n_ln, scans in summary_rows:
        idx_lines.append(f"| `{docx_name}` | [md/{md_name}](md/{md_name}) | {n_par} | {n_ln} | `{scans}` |")

    idx_lines.extend([
        "",
        "## 2. Titik Jangkar Seksi Kunci (Baris Markdown Eksak)",
        "",
        "| Berkas | Seksi / Pokok Arsip | Baris Awal |",
        "| :--- | :--- | :--- |",
    ])
    for md_name, desc, ln in anchors:
        loc = f"[`md/{md_name}#L{ln}`](md/{md_name}#L{ln})" if ln else "(tidak ditemukan)"
        idx_lines.append(f"| `{md_name}` | {desc} | {loc} |")

    idx_lines.extend([
        "",
        f"## 3. Register Akta Visum Kematian Budak Tambang Salido dalam `salida-1738.md` ({len(visum_rows)} Akta)",
        "",
        "Seluruh akta berikut dicatat oleh panitera Christoffel Stigehuijs atas permintaan kepala tambang Johan Andreas Bollmann dengan pemeriksaan ahli bedah (Christiaan August Müller, Jan Barents Lont, dan Thomas Wildschut) sebagai dasar legal-akuntansi penghapusan buku aset manusia VOC sebelum penutupan tambang Januari 1738:",
        "",
        "| # | Tanggal Akta | Subjek yang Diperiksa | Ahli Bedah | Sebab Tercatat | Lokasi di `salida-1738.md` |",
        "| ---: | :--- | :--- | :--- | :--- | :--- |",
    ])
    for k, r in enumerate(visum_rows, start=1):
        start_num = r["lines"].split("-")[0].lstrip("L")
        idx_lines.append(
            f"| {k} | {r['date']} | {r['subject']} | {r['surgeon']} | {r['cause']} | "
            f"[`{r['lines']}`](md/salida-1738.md#L{start_num}) |"
        )

    INDEX_PATH.write_text("\n".join(idx_lines) + "\n", encoding="utf-8")
    print(f"wrote {INDEX_PATH.relative_to(ROOT)} ({len(visum_rows)} visum acts)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
