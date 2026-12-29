#!/usr/bin/env python3
"""Python ETL untuk modul mandiri Sejarah Penyakit, Hospitaal, & Chirurgijn SWK (/atlas/riset/penyakit/).

Fungsi:
1. Mengekstrak 20 scan HTR medis kunci dari `docs/HTR results VOC TXT/*.zip` ke
   `data/research/htr_extracts/` (jika belum ada) dan membundelnya beserta terjemahan kerja
   bahasa Indonesia ke `data/research/penyakit_swk/medical_transcriptions.json`.
2. Memindai seluruh bundel HTR SWK (`849*.zip`, `85*.zip`) untuk membangun indeks pencarian cepat
   `data/research/penyakit_swk/medical_htr_sweep.json` (700+ scan medis).
"""
from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = ROOT / "data" / "research" / "penyakit_swk"
EXTRACTS_DIR = ROOT / "data" / "research" / "htr_extracts"
ZIPS_DIR = ROOT / "docs" / "HTR results VOC TXT"
TRANSLATIONS_PATH = OUT_DIR / "medical_translations_id.json"

MEDICAL_SCANS: list[tuple[str, str, str, str, str]] = [
    ("PHARMA", "8498", "0234", "ca. 1705", "Sumatra Barat: pengadaan 2 peti minyak kamper (Camphur olie) untuk keperluan medis"),
    ("EPIDEMIC", "8500", "0058", "ca. 1701", "Padang: Komandan VOC terjangkit demam panas (heete koortsen) selama 3 minggu"),
    ("CHIRURGIJN", "8500", "0126", "ca. 1701", "Padang: permohonan Adriaan Zil, provisioneel opperchirurgijn di Hospitaal"),
    ("EPIDEMIC", "8501", "0014", "ca. 1705", "Sumatra Barat: kematian personel akibat heete koorts yang merajalela"),
    ("PHARMA", "8501", "0038", "ca. 1705", "Sumatra Barat: 3 katalog kebutuhan obat untuk Padang, Pulau Cingkuk, dan Barus"),
    ("HOSPITAAL", "8501", "0057", "ca. 1705", "Padang: pelaut terbaring sakit di Hospitaal Kompeni karena penyakit dan kecelakaan"),
    ("PHARMA", "8503", "0094", "1712", "Sumatra Barat: katalog obat tahunan Padang, Pulau Cingkuk, dan Barus"),
    ("EPIDEMIC", "8506", "0054", "ca. 1707", "Sumatra Barat: kematian 24 awak akibat demam berat dan menular"),
    ("HOSPITAAL", "8510", "0087", "1710-1711", "Padang: posisi Hospitaal Kompeni di tepi Sungai Padang dan pendangkalan"),
    ("CHIRURGIJN", "8510", "0234", "1710-1711", "Batavia -> Padang: pengiriman Onderchirurgijn Nicolaas Brandenburg"),
    ("HOSPITAAL", "8510", "0285", "1710-1711", "Pos luar -> Padang: rujukan pasien lumpuh (lam) ke Hospitaal Padang"),
    ("PHARMA", "8510", "0339", "1711", "Padang: serah terima inventaris medicinale winkel kepada dokter pengganti"),
    ("CHIRURGIJN", "8510", "0342", "1711", "Padang: Onderchirurgijn H. C. Rheder & penunjukan J. H. Cantelbaert atas medicinale winkel"),
    ("EPIDEMIC", "8510", "0562", "1711", "Pariaman/Pesisir: kabar wafatnya Sultan Moeda akibat penyakit cacar (kinderpokjes)"),
    ("CHIRURGIJN", "8513", "0174", "ca. 1713", "Salido: Opperchirurgijn Wolff Adam Sponseijl hadir sebagai saksi rapat urusan tambang"),
    ("EPIDEMIC", "8514", "0116", "ca. 1715", "Pulau Cingkuk/Pesisir: garnisun lumpuh akibat lammigheden, heete koortsen, & koude koortsen"),
    ("CHIRURGIJN", "8526", "0796", "1726", "Padang: penahanan Opperchirurgijn kapal Struykebolle Elias Smit"),
    ("CHIRURGIJN", "8526", "0856", "1726", "Padang: inventaris obat dan instrumen di bawah tanggung jawab Opperchirurgijn Jan Schummelketel"),
    ("EPIDEMIC", "8530", "0029", "1730", "Sumatra Barat: laporan wabah merajalela (grasserende ziektens en sterfte)"),
    ("EPIDEMIC", "8531", "0024", "1731", "Sumatra Barat: laporan kematian akibat wabah cacar (kinderpokken)"),
    ("CHIRURGIJN", "8501", "0078", "ca. 1705", "Indrapura: dua budak Radja Adil pergi ke Indrapura untuk diobati secara lokal"),
    ("PHARMA", "8510", "0350", "ca. 1712", "Pos Pesisir: keluhan chirurgijn atas ketel obat tanpa tutup yang merusak khasiat rebusan kruijden"),
    ("PHARMA", "8547", "0021", "17 Maret 1746", "Padang: laporan resmi Opperchirurgijn mengenai tanaman dan biji obat yang tumbuh di Pantai Barat"),
    ("PHARMA", "8566", "0055", "22 Januari 1760", "Padang–Pariaman–Tiku: pengeluaran kain kasa (pluksel), perban (windsels), dan kain plester"),
]

SWEEP_PATS: list[tuple[str, re.Pattern[str]]] = [
    ("CHIRURGIJN", re.compile(r"\b(opperchirurg[ijy]n|onderchirurg[ijy]n|chirurg[ijy]n|med[ie]c[ijy]n\s*meester|doctor)\b", re.I)),
    ("HOSPITAAL", re.compile(r"\b(hospitaa?l|ziekenhui[js]|sieckenhui[js]|lepro[sz]erie)\b", re.I)),
    ("EPIDEMIC", re.compile(r"\b(kinderpok\w*|pokken|roode\s*loop|persloop|brandende\s*koort\w*|heete\s*koort\w*|koude\s*koort\w*|grasserende\s*ziekt\w*|pestilential\w*|besmettelijk\w*|scheurbuik|beriberi|lammigheden|sterfte)\b", re.I)),
    ("PHARMA", re.compile(r"\b(camphur\s*olie|medicinale\s*wortel\w*|medicinale\s*winkel|medic[ijy]nkist\w*|medicamenten|apothee?k)\b", re.I)),
]


def ensure_extract(inv: str, scan: str, summary: str) -> Path:
    EXTRACTS_DIR.mkdir(parents=True, exist_ok=True)
    fname = f"NL-HaNA_1.04.02_{inv}_{scan}.txt"
    out_path = EXTRACTS_DIR / fname
    if out_path.is_file():
        return out_path
    zp = ZIPS_DIR / f"{inv}.zip"
    if not zp.is_file():
        raise FileNotFoundError(f"Zip arsip HTR tidak ditemukan: {zp}")
    with zipfile.ZipFile(zp) as zf:
        raw = zf.read(fname).decode("utf-8", errors="ignore").splitlines()
    lines_out = [
        f"# SOURCE: NL-HaNA 1.04.02 inv. {inv}, scan {scan} ({summary})",
        f"# URL: https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/{inv}",
        "# STATUS: HTR_CHECKED",
    ]
    for i, ln in enumerate(raw, 1):
        lines_out.append(f"L{i:02d}\t{ln}")
    out_path.write_text("\n".join(lines_out) + "\n", encoding="utf-8")
    return out_path


def load_translations() -> dict:
    if not TRANSLATIONS_PATH.is_file():
        return {}
    return json.loads(TRANSLATIONS_PATH.read_text(encoding="utf-8")).get("items") or {}


def build_transcriptions() -> dict:
    translations = load_translations()
    items = []
    translated_count = 0
    for section, inv, scan, date_label, summary in MEDICAL_SCANS:
        path = ensure_extract(inv, scan, summary)
        raw_lines = path.read_text(encoding="utf-8").splitlines()
        url = ""
        lines = []
        for raw in raw_lines:
            if raw.startswith("# URL: "):
                url = raw[len("# URL: "):].strip()
                continue
            if raw.startswith("#"):
                continue
            if "\t" in raw:
                ln_label, text = raw.split("\t", 1)
            else:
                ln_label, text = f"L{len(lines) + 1}", raw
            lines.append({"line": ln_label.strip(), "text": text})
        doc_id = f"NL-HaNA_1.04.02_{inv}_{scan}"
        tr = translations.get(doc_id)
        if tr:
            translated_count += 1
        items.append({
            "doc_id": doc_id,
            "section": section,
            "inv": inv,
            "scan": scan,
            "date_label": date_label,
            "summary": summary,
            "source_tier": "HTR_CHECKED",
            "na_url": url,
            "extract_relpath": path.relative_to(ROOT).as_posix(),
            "line_count": len(lines),
            "lines": lines,
            "translation_id": tr,
        })
    return {
        "schema_version": "medical_transcriptions_v1",
        "status_note": "Teks HTR medis Pantai Barat Sumatra berstatus HTR_CHECKED bersama terjemahan kerja ID.",
        "total_scans": len(items),
        "translated_scans_count": translated_count,
        "items": items,
    }


def build_medical_sweep() -> dict:
    zips = sorted(ZIPS_DIR.glob("849*.zip")) + sorted(ZIPS_DIR.glob("85*.zip"))
    items = []
    for zp in zips:
        inv = zp.stem
        with zipfile.ZipFile(zp) as zf:
            for name in sorted(zf.namelist()):
                if not name.endswith(".txt"):
                    continue
                txt = zf.read(name).decode("utf-8", errors="ignore")
                lines = txt.splitlines()
                matched_cat = None
                matched_ln = 0
                matched_ctx = ""
                for cat, rx in SWEEP_PATS:
                    if rx.search(txt):
                        matched_cat = cat
                        for idx, ln in enumerate(lines):
                            if rx.search(ln):
                                matched_ln = idx + 1
                                matched_ctx = " ".join(l.strip() for l in lines[max(0, idx - 1):min(len(lines), idx + 2)])
                                break
                        break
                if matched_cat:
                    scan = name.rsplit("_", 1)[-1].split(".")[0]
                    items.append({
                        "inv": inv,
                        "scan": scan,
                        "doc_id": name[:-4],
                        "category": matched_cat,
                        "line_no": matched_ln,
                        "excerpt": matched_ctx[:220],
                        "na_url": f"https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/{inv}",
                    })
    return {
        "schema_version": "medical_htr_sweep_v1",
        "scanned_zips": len(zips),
        "total_scans": len(items),
        "distinct_inventories": len({x["inv"] for x in items}),
        "items": items,
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    trans = build_transcriptions()
    trans_path = OUT_DIR / "medical_transcriptions.json"
    trans_path.write_text(json.dumps(trans, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    sweep = build_medical_sweep()
    sweep_path = OUT_DIR / "medical_htr_sweep.json"
    sweep_path.write_text(json.dumps(sweep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"WROTE {trans_path} (total_scans={trans['total_scans']}, translated={trans['translated_scans_count']})")
    print(f"WROTE {sweep_path} (total_scans={sweep['total_scans']}, distinct_inventories={sweep['distinct_inventories']})")


if __name__ == "__main__":
    main()
