#!/usr/bin/env python3
"""Membangun dossier kolasi paleografi HTR 16 folio NA (`docs/dossier-paleografi-htr-16-folio.md`)
secara deterministik dari `data/research/paleography_verification_queue.csv` dan berkas HTR lokal.
"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
QUEUE_PATH = ROOT / "data/research/paleography_verification_queue.csv"
OUT_MD = ROOT / "docs/dossier-paleografi-htr-16-folio.md"

COLLATIONS = [
    (
        "Kolasi 1 — Episode `Radja Akkat` & 5 Gelar Suku (`8553_0209` vs `8553_0451`, 1757)",
        [
            ("Panyalai", "Dato de Sanjule", "dato de paniale", "Periksa aksara awal `P`/`S` dan vokal tengah."),
            ("Magek", "Daducca Maget", "Paducca Maget", "Cek huruf awal `P` pada *Paducca* yang terbaca `D` di 0209."),
            ("Jambak", "Dato dijanila", "dato Dijomba", "Cek lekukan `mb`/`nl` dan vokal akhir."),
            ("Tanjuang", "Dato ditonjong", "dato dintanjong", "Bandingkan vokal `o`/`a` setelah `t`."),
            ("Sikumbang", "Dato siCombang", "Dato Sicombang", "Konsisten di kedua salinan; cek gelar pendamping."),
            ("Raja Adat (?)", "Radja Akkat", "(tidak diulang di 0451)", "Kandidat bacaan peneliti *Raja Adat*; wajib cek aksara `kk` vs `d` di 0209."),
        ],
    ),
    (
        "Kolasi 2 — *Orangkaija Nang Gadang* & *Datou Giddang* di Batipuah (`8491_0290` vs `8502_0278`, 1686 vs 1711)",
        [
            ("Gelar Batipuah 1", "orankana nang gadang (8491_0290)", "daton orang kaija nanggadang (8502_0278)", "Cek aksara `r`/`n` pada `orankana` vs `orang kaija`."),
            ("Gelar Batipuah 2", "datou giddang (8491_0290)", "datou bandhara / radja api (8502_0278)", "Cek apakah `giddang` menulis *Gadang* atau tokoh terpisah."),
        ],
    ),
    (
        "Kolasi 3 — Demografi *Limo Kaum* & *Batipuah* (`8366_0090` vs `8492_0068`, 1695 vs 1687)",
        [
            ("Limo Kaum", "Tinno kouwen (8366_0090)", "limo kouwen (8492_0068)", "Cek huruf awal `L`/`T` dan `m`/`nn` pada manuskrip 8366_0090."),
            ("Jumlah Jiwa", "deruig duijsend Coppan (8366_0090)", "(tidak disebut angka di 8492)", "Cek apakah `deruig` adalah `dertig` (`30.000` jiwa)."),
            ("Pariangan (?)", "Erijhangene (8366_0090)", "(tidak disebut di 8492)", "Cek kemungkinan bacaan *Priangan/Pariangan* di sisi selatan."),
        ],
    ),
    (
        "Kolasi 4 — Poros *Suruaso*–*Sungai Tarab*–*Pariangan*–*Sumanik* (`8083_0415` vs `8083_0487`, 1715)",
        [
            ("Sungai Tarab", "Tongi trap (8083_0415)", "sougi trap (8083_0487)", "Cek huruf awal `S`/`T` pada *Songi Trap*."),
            ("Sumanik & Gunuang Paninjauan", "(tidak tercantum di 0415)", "sol manik goekang pantjawan (8083_0487)", "Cek ejaan *Sumanik* dan *Gunuang Paninjauan*."),
            ("Sulit Air & Padang Ganting", "(tidak tercantum di 0415)", "padatig, ganting ... zoeli aijer (8083_0487)", "Cek pemenggalan `padatig, ganting` dan `zoeli aijer`."),
        ],
    ),
]


def _resolve_local_htr(row: dict) -> Path | None:
    cand = ROOT / (row.get("local_htr_file") or "")
    if cand.is_file():
        return cand
    inv_scan = (row.get("inv_scan") or "").strip()
    for p in (
        ROOT / f"data/research/htr_extracts/{inv_scan}.txt",
        ROOT / f"data/research/htr_extracts/NL-HaNA_1.04.02_{inv_scan}.txt",
    ):
        if p.is_file():
            return p
    return None


def _find_context_lines(htr_path: Path, tokens_str: str) -> list[str]:
    lines = htr_path.read_text(encoding="utf-8", errors="ignore").splitlines()
    tokens = [t.strip() for t in re.split(r"[;|,]", tokens_str) if len(t.strip()) >= 4]
    hit_idx = None
    for tok in tokens:
        low_tok = tok.lower()
        for i, ln in enumerate(lines):
            if ln.startswith("#"):
                continue
            if low_tok in ln.lower():
                hit_idx = i
                break
        if hit_idx is not None:
            break
    if hit_idx is None:
        return [ln for ln in lines if ln.strip() and not ln.startswith("#")][:7]
    lo = max(0, hit_idx - 3)
    hi = min(len(lines), hit_idx + 4)
    return [ln for ln in lines[lo:hi] if ln.strip()]


def build_dossier() -> str:
    with QUEUE_PATH.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    verified_n = sum(
        1 for r in rows if (r.get("verification_status") or "").strip().upper() in ("VERIFIED_MATCH", "VERIFIED_CORRECTED")
    )
    out = [
        "# Dossier Kolasi Paleografi HTR (16 Folio Prioritas *Nationaal Archief*)",
        "",
        f"Dokumen ini disusun otomatis dari [paleography_verification_queue.csv](file:///Users/ladangid/Documents/wsl-recovery/naro/westkust-routes/data/research/paleography_verification_queue.csv) dan berkas ekstrak HTR lokal (`{verified_n}/{len(rows)}` terverifikasi citra; seluruh baris yang belum diperiksa peneliti tetap berstatus `PENDING_IMAGE_CHECK` / `HTR_UNCHECKED`).",
        "",
        "---",
        "",
        "## Bagian 1 — Tabel Kolasi Ejaan Berdampingan",
        "",
    ]
    for title, pairs in COLLATIONS:
        out.append(f"### {title}")
        out.append("")
        out.append("| Istilah / Kandidat | Salinan A | Salinan B | Catatan Paleografi |")
        out.append("| :--- | :--- | :--- | :--- |")
        for term, a, b, note in pairs:
            out.append(f"| {term} | `{a}` | `{b}` | {note} |")
        out.append("")

    out.extend([
        "---",
        "",
        "## Bagian 2 — Lembar Kerja Konteks Verbatim per Paket (`PALEO-001`–`PALEO-016`)",
        "",
    ])
    for r in rows:
        pid = r["packet_id"]
        inv_scan = r["inv_scan"]
        htr_path = _resolve_local_htr(r)
        out.append(f"### {pid} — `NA {inv_scan}` ({r['year_approx']}, {r['place_scope']})")
        out.append(f"- **Status:** `{r['verification_status']}` | **Tautan Citra NA:** [{inv_scan}]({r['na_scan_url']})")
        out.append(f"- **Token Target HTR:** `{r['target_htr_tokens']}`")
        out.append(f"- **Kandidat Bacaan Peneliti:** {r['researcher_candidate_reading']}")
        out.append(f"- **Catatan Epistemik:** {r['epistemic_note']}")
        if htr_path is not None:
            rel = htr_path.relative_to(ROOT)
            ctx = _find_context_lines(htr_path, r["target_htr_tokens"])
            out.append(f"- **Konteks Berkas Lokal** ([{htr_path.name}](file://{htr_path})) (`{rel}`):")
            out.append("```text")
            out.extend(ctx)
            out.append("```")
        else:
            out.append("- **Kutipan HTR Ringkas:** `" + (r.get("raw_htr_excerpt") or "") + "`")
        out.append("- **Perintah Catat Hasil Cek Citra:**")
        out.append("```bash")
        out.append(
            f'python3 tools/graph_v2/record_paleography_check.py --packet {pid} --status VERIFIED_MATCH --reading "{r["researcher_candidate_reading"].replace(chr(34), "")}" --by "Muhammad Ikbal" --rebuild'
        )
        out.append("```")
        out.append("")

    text = "\n".join(out)
    OUT_MD.write_text(text, encoding="utf-8")
    return text


if __name__ == "__main__":
    txt = build_dossier()
    print(f"Wrote {OUT_MD.relative_to(ROOT)} ({len(txt.splitlines())} lines)")
