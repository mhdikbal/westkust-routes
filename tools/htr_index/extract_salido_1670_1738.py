#!/usr/bin/env python3
"""Deterministic read-only HTR scanner, inventory matrix builder, and line-numbered extractor
for Salido Enclosure Enclave (1670-1738) cross-testing.

Never modifies any file inside docs/HTR results VOC TXT/, docs/HTR results 1.04.02 Oost-Indische
Testamenten TXT/, or docs/VOC Ground truths of the trainingset in PAGE xml/.
Never overwrites the 6 pre-existing extracts in data/research/enclosure_salido/htr_extracts/.
"""
from __future__ import annotations

import argparse
import csv
import json
import multiprocessing as mp
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

from htr_index import pagexml as P  # noqa: E402

VOC_ZIP_DIR = ROOT / "docs/HTR results VOC TXT"
TEST_ZIP_DIR = ROOT / "docs/HTR results 1.04.02 Oost-Indische Testamenten TXT"
GT_XML_DIR = ROOT / "docs/VOC Ground truths of the trainingset in PAGE xml"
JAAR_JSON = ROOT / "docs/ringkasan_htrmesin_wilayah_selatan.csv.tahun_inventaris.json"
EXTRACT_DIR = ROOT / "data/research/enclosure_salido/htr_extracts"
MATRIX_CSV = ROOT / "data/research/enclosure_salido/htr_salido_1670_1738_inventory_matrix.csv"

PROTECTED_EXTRACTS = {
    "NL-HaNA_1.04.02_8488_0048.txt",
    "NL-HaNA_1.04.02_8488_0403.txt",
    "NL-HaNA_1.04.02_8490_0270.txt",
    "NL-HaNA_1.04.02_8494_0338.txt",
    "NL-HaNA_1.04.02_8520_0142.txt",
    "NL-HaNA_1.04.02_8535_0096.txt",
}

PRIO_A = {
    "2287": ("1734", "Fase 2 (1688-1735)", "Dertigste boek Batavia's ingekomen brievenboek deel V SWK/Salida (<7527 di luar batch HTR lokal)", "8528, 8529, 8530, 9372, GM_9, GM_10"),
    "8530": ("1733-1735", "Fase 2 (1688-1735)", "SWK pra-likuidasi 1735 (diperkirakan Bab IV; TERSEDIA LOKAL)", ""),
    "8584": ("1682-1684", "Fase 1 (1682-1687)", "Salida 1684 laporan tambang & kapal Sillida Madagaskar 244->144 budak (TERSEDIA LOKAL)", ""),
    "8589": ("1682-1683", "Fase 1 (1682-1687)", "Kopie-rapporten SWK Olitsch/Vogel/goudmijn (TERSEDIA LOKAL)", ""),
    "11255": ("1684-1685", "Fase 1 (1682-1687)", "Kopie-rapporten betreffende de goudmijnen van Salida (>9540 di luar batch HTR lokal)", "8360 (1685-1686 Mijns en assaij Rapporten), 8489, 8490, 8681"),
    "8585": ("1736-1737", "Fase 3 (1736-1738)", "Laporan Bollman & Dewan Salido nov. 1736 - jan. 1737 (TERSEDIA LOKAL)", ""),
    "8463": ("1736", "Fase 3 (1736-1738)", "Missive & dagregister Bollman mrt-apr 1736 (TERSEDIA LOKAL)", ""),
    "8623": ("1737", "Fase 3 (1736-1738)", "Laporan tambang 3-5 apr 1737 via Knappenhof (TERSEDIA LOKAL)", ""),
    "4858": ("1723-1725", "Fase 2 (1688-1735)", "Opsional: Stukken onderzoek mijnen SWK (<7527 di luar batch HTR lokal)", "8510, 8511, 8512, 8513, 8514, 8515, GM_8"),
    "4862": ("z.d.", "Lintas Fase", "Opsional: Aantekening benodigdheden mijnarbeid (<7527 di luar batch HTR lokal)", "Perlu unduhan langsung dari NA Den Haag"),
}

PRIO_B = {
    "1369": ("1681", "Fase 0 (1670-1681)", "Copie daghregister Thomas de Lima ke Sungai Pagu (<7527 di luar batch HTR lokal)", "DR1681.md, GM4, CD3, serta rujukan retrospektif 1681 di HTR 8488/7964"),
    "7964": ("1681-1682", "Fase 1 (1682-1687)", "Protokol, inventaris, daftar 64 budak Madagaskar, assay Vogel/Hoffman (TERSEDIA LOKAL)", ""),
    "8492": ("1687", "Fase 1 (1682-1687)", "Tunggakan Dato Siri Nara/Radja Carbouw/geregtigheijt & surat 25 Jul 1687 (TERSEDIA LOKAL)", ""),
    "8495": ("1691", "Fase 2 (1688-1735)", "Laporan Camphuyserwerk Van Werdinghoff 29 Des 1691 (TERSEDIA LOKAL)", ""),
    "11257": ("1732", "Fase 2 (1688-1735)", "Dagregister Binnewijzend 190->160 budak Madagaskar (>9540 di luar batch HTR lokal)", "8526 (15 scan Binnewijzend), 8527 (4 scan), Testamenten 6889 (11 scan), GM_9"),
    "8536": ("1738", "Fase 3 (1736-1738)", "Likuidasi Salido 26 Jan 1738, verklaring, afschrijving 36 budak, <=3%, De Boot (TERSEDIA LOKAL)", ""),
}

KEY_DISCOVERY_NOTES = {
    "8360": "Temuan baru utama: Mijns en assaij Rapporten Sillida 16 Jul 1685 - ult. Feb 1686 (via Hoogengeest 13 Mei 1686); jembatan langsung 11255",
    "9372": "Temuan baru utama: Berkas Raad van Justitie perkara brandstigting (pembakaran/sabotase) di Tambang Salido & pemeriksaan Pongel kawal",
    "8510": "Temuan baru utama: Sewa Tambang Salido oleh Panglima Sirinara 80 rd/thn recognitie & perbaikan pagger oleh Van Hoogstraaten",
    "8525": "Laporan Willem Maurits Bruijnink (hoofd gebieder Sillidase mijnwerken, 18 Sep 1732)",
    "8526": "Menjembatani 11257: 15 scan Binnewijzend + catatan zoldij boeken Salido (Padang vs Chinco)",
    "8527": "Menjembatani 11257: 4 scan Binnewijzend + laporan tambang 1733",
    "8681": "Temuan paralel 1681-1685: Joannis Ongeler (hoofd Sillidase tambong) & Joan van Mechelen",
    "8364": "Laporan komisi & operasi SWK/Salido 1688-1693",
    "8365": "Operasi & laporan Salido 1692-1695",
    "8366": "Pasca-kontrak Nias & urusan Salido 1693-1695",
    "6889": "Oost-Indische Testamenten (11 scan Binnewijzend 1732)",
    "6877": "Oost-Indische Testamenten (3 scan Wildschut)",
    "6891": "Oost-Indische Testamenten (3 scan goudmijn)",
}

RE_SALIDO = re.compile(rb"\b(?:s[iy]ll?id[aeo]|salid[aoe]|sill?ied[aeo]|sallid[aoe]|siled[ao])", re.I)
RE_MINE = re.compile(
    rb"(?:goutm[iy]j?n|goudm[iy]j?n|gout\s*m[iy]j?n|goud\s*m[iy]j?n|mijnwer[ck]|bergwer[ck]|berghwer[ck]|"
    rb"bergh?opman|bergh?ooftman|bergh?raad|oppersteijg|assaijeur|marc?kscheijder|princestol|camphui?ser|"
    rb"cloons?\s*stol|ziehschagt|vaartschagt|schichten|schoten|scheijdebanck|ertsen|bepagger|"
    rb"boven[\s-]*pagger|beneden[\s-]*pagger|moer[oa]\s*tambang|afschrijv|staken\s+en\s+abandon|"
    rb"wildschut|ysenkrout|olitsch|werdinghof|binnewijsen|binnewijzen|malua\s*soetan|nan\s*sati|"
    rb"nang\s*sat|cauwa|siri\s*nara|siry\s*nara|carbouw|thomas\s*de\s*lima|brandstigt)",
    re.I,
)
RE_SLAVE = re.compile(
    rb"(?:slav|lijfe[iy]gen|lijff?e[iy]gen|caffer|madagasc|nias|malabaa?r|wegloop|weggeloop|rijstrantsoen|rantsoen|coppen)",
    re.I,
)
RE_YEAR = re.compile(rb"\b(16[6-9]\d|17[0-4]\d)\b")


def classify_phase(years: list[int], inv: str) -> str:
    if inv in PRIO_A:
        return PRIO_A[inv][1]
    if inv in PRIO_B:
        return PRIO_B[inv][1]
    if not years:
        return "Tidak Bertahun / Lintas Fase"
    med = sorted(years)[len(years) // 2]
    if med <= 1681:
        return "Fase 0 (1670-1681)"
    if med <= 1687:
        return "Fase 1 (1682-1687)"
    if med <= 1735:
        return "Fase 2 (1688-1735)"
    if med <= 1738:
        return "Fase 3 (1736-1738)"
    return "Pasca-1738 (Kontekstual)"


def scan_single_zip(args: tuple[str, str]) -> dict:
    zp_str, series = args
    zp = Path(zp_str)
    inv = zp.stem
    total = sal = mine = cooccur = sal_slave = 0
    years: dict[int, int] = {}
    sample_scans: list[str] = []
    try:
        with zipfile.ZipFile(zp) as zf:
            names = sorted(n for n in zf.namelist() if n.lower().endswith(".txt"))
            total = len(names)
            for name in names:
                raw = zf.read(name)
                low = raw.lower()
                s = (b"lid" in low or b"led" in low) and bool(RE_SALIDO.search(raw))
                m = bool(RE_MINE.search(raw))
                sl = bool(RE_SLAVE.search(raw)) if (s or m) else False
                if s:
                    sal += 1
                if m:
                    mine += 1
                if s and m:
                    cooccur += 1
                    if len(sample_scans) < 6:
                        sample_scans.append(Path(name.replace("\\", "/")).stem.split("_")[-1])
                elif s and not sample_scans:
                    sample_scans.append(Path(name.replace("\\", "/")).stem.split("_")[-1])
                if s and sl:
                    sal_slave += 1
                if s or m:
                    for y in RE_YEAR.findall(raw[:1000]):
                        yi = int(y)
                        years[yi] = years.get(yi, 0) + 1
    except Exception as exc:
        return {
            "inventory": inv,
            "series": series,
            "error": str(exc),
            "total": 0,
            "sal": 0,
            "mine": 0,
            "cooccur": 0,
            "sal_slave": 0,
            "years": {},
            "samples": [],
        }
    return {
        "inventory": inv,
        "series": series,
        "total": total,
        "sal": sal,
        "mine": mine,
        "cooccur": cooccur,
        "sal_slave": sal_slave,
        "years": years,
        "samples": sample_scans,
    }


def collect_gt_counts() -> dict[str, int]:
    counts: dict[str, int] = {}
    if not GT_XML_DIR.is_dir():
        return counts
    for p in GT_XML_DIR.glob("*.xml"):
        m = P.SCAN_RE.search(p.name)
        if m:
            inv = m.group(1)
            counts[inv] = counts.get(inv, 0) + 1
    return counts


def build_matrix() -> int:
    jaar = json.loads(JAAR_JSON.read_text(encoding="utf-8")) if JAAR_JSON.exists() else {}
    gt_counts = collect_gt_counts()

    jobs = [(str(p), "VOC_1.04.02_OBP") for p in sorted(VOC_ZIP_DIR.glob("*.zip"))]
    jobs += [(str(p), "VOC_1.04.02_TESTAMENTEN") for p in sorted(TEST_ZIP_DIR.glob("*.zip"))]

    ctx = mp.get_context("fork")
    with ctx.Pool(processes=8) as pool:
        scanned = pool.map(scan_single_zip, jobs, chunksize=16)

    rows = []
    seen_invs = set()

    for r in scanned:
        inv = r["inventory"]
        is_swk = inv.isdigit() and 8488 <= int(inv) <= 8539
        is_prio = inv in PRIO_A or inv in PRIO_B
        is_test_hit = r["series"] == "VOC_1.04.02_TESTAMENTEN" and (r["sal"] > 0 or r["mine"] > 0)

        yr_list = jaar.get(inv) or sorted(k for k, _ in sorted(r["years"].items(), key=lambda kv: -kv[1])[:3])
        in_window = (not yr_list) or any(1668 <= y <= 1739 for y in yr_list)

        keep = is_swk or is_prio or is_test_hit or (r["series"] == "VOC_1.04.02_OBP" and in_window and (r["sal"] > 0 or r["cooccur"] > 0))
        if not keep:
            continue

        seen_invs.add(inv)
        prio_label = "Prioritas A" if inv in PRIO_A else ("Prioritas B" if inv in PRIO_B else ("Testamenten" if r["series"] == "VOC_1.04.02_TESTAMENTEN" else ("SWK Utama" if is_swk else "OBP Paralel")))
        if r["cooccur"] >= 2 or (is_test_hit and r["mine"] >= 1) or (inv in {"8501", "8508", "8532"} and r["sal"] >= 5):
            act = "ADA_AKTIVITAS"
        elif r["sal"] > 0 or (is_test_hit and (r["sal"] + r["mine"]) > 0):
            act = "SEBUTAN_RINGKAS"
        else:
            act = "NIHIL_SALIDO"

        notes = ""
        if inv in PRIO_A:
            notes = PRIO_A[inv][2]
        elif inv in PRIO_B:
            notes = PRIO_B[inv][2]
        elif inv in KEY_DISCOVERY_NOTES:
            notes = KEY_DISCOVERY_NOTES[inv]

        yr_str = f"{min(yr_list)}-{max(yr_list)}" if yr_list else "tidak terdeteksi"
        rows.append({
            "inventory": inv,
            "archive_series": r["series"],
            "priority_bab4": prio_label,
            "local_status": "TERSEDIA_LOKAL",
            "year_range": yr_str,
            "phase": classify_phase(yr_list, inv),
            "total_scans": r["total"],
            "gt_pagexml_scans": gt_counts.get(inv, 0),
            "salido_scans": r["sal"],
            "mine_enclave_scans": r["mine"],
            "salido_mine_cooccur": r["cooccur"],
            "salido_slave_scans": r["sal_slave"],
            "activity_status": act,
            "sample_key_scans": ";".join(r["samples"]),
            "local_bridge_or_notes": notes,
        })

    # Add missing Prioritas A/B entries explicitly
    for prio_dict, prio_label in ((PRIO_A, "Prioritas A"), (PRIO_B, "Prioritas B")):
        for inv, (yr_str, phase, desc, bridge) in prio_dict.items():
            if inv not in seen_invs:
                rows.append({
                    "inventory": inv,
                    "archive_series": "VOC_1.04.02_OBP",
                    "priority_bab4": prio_label,
                    "local_status": "TIDAK_TERSEDIA_LOKAL",
                    "year_range": yr_str,
                    "phase": phase,
                    "total_scans": 0,
                    "gt_pagexml_scans": gt_counts.get(inv, 0),
                    "salido_scans": 0,
                    "mine_enclave_scans": 0,
                    "salido_mine_cooccur": 0,
                    "salido_slave_scans": 0,
                    "activity_status": "TIDAK_TERSEDIA_LOKAL",
                    "sample_key_scans": "",
                    "local_bridge_or_notes": f"{desc} | Jembatan lokal: {bridge}",
                })

    rows.sort(key=lambda d: (0 if d["priority_bab4"].startswith("Prioritas") else 1, int(d["inventory"]) if d["inventory"].isdigit() else 999999, d["inventory"]))

    MATRIX_CSV.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "inventory",
        "archive_series",
        "priority_bab4",
        "local_status",
        "year_range",
        "phase",
        "total_scans",
        "gt_pagexml_scans",
        "salido_scans",
        "mine_enclave_scans",
        "salido_mine_cooccur",
        "salido_slave_scans",
        "activity_status",
        "sample_key_scans",
        "local_bridge_or_notes",
    ]
    with open(MATRIX_CSV, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    print(f"Wrote {len(rows)} inventory rows to {MATRIX_CSV}")
    return len(rows)


def find_zip(inv: str, source: str = "voc") -> Path:
    if source == "testamenten" or (TEST_ZIP_DIR / f"{inv}.zip").exists() and not (VOC_ZIP_DIR / f"{inv}.zip").exists():
        p = TEST_ZIP_DIR / f"{inv}.zip"
    else:
        p = VOC_ZIP_DIR / f"{inv}.zip"
    if not p.exists():
        raise FileNotFoundError(f"Zip not found for inventory {inv}: {p}")
    return p


def read_zip_scan_lines(inv: str, scan: str, source: str = "voc") -> list[str]:
    zp = find_zip(inv, source)
    scan_padded = scan.zfill(4)
    target_prefix = f"NL-HaNA_1.04.02_{inv}_{scan_padded}"
    with zipfile.ZipFile(zp) as zf:
        for name in zf.namelist():
            norm_name = name.replace("\\", "/")
            if norm_name.lower().endswith(".txt") and Path(norm_name).stem == target_prefix:
                raw = zf.read(name).decode("utf-8", errors="replace")
                return [ln.strip() for ln in raw.splitlines() if ln.strip()]
    raise FileNotFoundError(f"Scan {target_prefix} not found in {zp}")


def extract_scan(inv: str, scan: str, use_gt: bool = False, source: str = "voc", write_file_out: bool = True) -> Path | None:
    scan_padded = scan.zfill(4)
    scan_id = f"NL-HaNA_1.04.02_{inv}_{scan_padded}"
    EXTRACT_DIR.mkdir(parents=True, exist_ok=True)
    if use_gt:
        xml_path = GT_XML_DIR / f"{scan_id}.xml"
        parsed = P.parse_scan(xml_path)
        if not parsed:
            raise FileNotFoundError(f"GT PAGE XML not found or invalid: {xml_path}")
        lines = [l["text"] for l in parsed["lines"]]
        out_name = f"{scan_id}_GT.txt"
        header = [
            f"# {scan_id} (GROUND TRUTH PAGE XML)",
            "# source_kind=GT_PAGEXML_NA status=GT_PAGEXML_NA",
            "# Transkripsi acuan pelatihan NA/GLOBALISE; locator = 'baris L<n>' pada berkas ini.",
        ]
    else:
        lines = read_zip_scan_lines(inv, scan_padded, source)
        out_name = f"{scan_id}.txt"
        header = [
            f"# {scan_id}",
            "# source_kind=HTR_MESIN status=HTR_UNCHECKED (BELUM_DIPERIKSA_PENELITI)",
            "# Teks mesin apa adanya; tidak dikoreksi kamus; locator = 'baris L<n>' pada berkas ini.",
        ]

    if out_name in PROTECTED_EXTRACTS:
        print(f"Protected pre-existing extract untouched: {out_name}")
        return EXTRACT_DIR / out_name

    content = "\n".join(header + [f"L{i}\t{ln}" for i, ln in enumerate(lines, 1)]) + "\n"
    if write_file_out:
        out_path = EXTRACT_DIR / out_name
        out_path.write_text(content, encoding="utf-8")
        print(f"Extracted {len(lines)} lines -> {out_path.relative_to(ROOT)}")
        return out_path
    print(content)
    return None


def search_inv(inv: str, pattern: str, context: int = 2, max_hits: int = 40, source: str = "voc") -> None:
    zp = find_zip(inv, source)
    rx = re.compile(pattern, re.I)
    hits = 0
    with zipfile.ZipFile(zp) as zf:
        for name in sorted(zf.namelist()):
            if not name.lower().endswith(".txt"):
                continue
            raw = zf.read(name).decode("utf-8", errors="replace")
            lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
            scan_no = Path(name.replace("\\", "/")).stem.split("_")[-1]
            for idx, ln in enumerate(lines, 1):
                if rx.search(ln):
                    lo = max(1, idx - context)
                    hi = min(len(lines), idx + context)
                    print(f"[{inv}_{scan_no} L{idx}] (L{lo}-L{hi}):")
                    for j in range(lo, hi + 1):
                        mark = ">>>" if j == idx else "   "
                        print(f"  {mark} L{j}\t{lines[j-1]}")
                    hits += 1
                    if hits >= max_hits:
                        print(f"... stopped at max_hits={max_hits}")
                        return


def main() -> None:
    ap = argparse.ArgumentParser(description="Salido HTR 1670-1738 read-only scanner & extractor")
    ap.add_argument("--build-matrix", action="store_true")
    ap.add_argument("--extract-scan", nargs=2, metavar=("INV", "SCAN"))
    ap.add_argument("--extract-scans", nargs=2, metavar=("INV", "SCANS_CSV"))
    ap.add_argument("--gt", action="store_true")
    ap.add_argument("--source", choices=["voc", "testamenten"], default="voc")
    ap.add_argument("--search-inv", nargs=2, metavar=("INV", "REGEX"))
    ap.add_argument("--context", type=int, default=2)
    ap.add_argument("--max-hits", type=int, default=40)
    args = ap.parse_args()

    if args.build_matrix:
        build_matrix()
    if args.extract_scan:
        extract_scan(args.extract_scan[0], args.extract_scan[1], use_gt=args.gt, source=args.source)
    if args.extract_scans:
        inv, scans_csv = args.extract_scans
        for sc in [s.strip() for s in scans_csv.split(",") if s.strip()]:
            extract_scan(inv, sc, use_gt=args.gt, source=args.source)
    if args.search_inv:
        search_inv(args.search_inv[0], args.search_inv[1], context=args.context, max_hits=args.max_hits, source=args.source)


if __name__ == "__main__":
    main()
