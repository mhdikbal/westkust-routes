#!/usr/bin/env python3
"""Python ETL untuk modul mandiri Diaspora Minangkabau Abad XVII-XVIII (/atlas/riset/diaspora/).

Fungsi:
1. Memaketkan 19 scan HTR Banda & pembanding Kaap dari `data/research/htr_extracts/`
   ke `data/research/diaspora_minang/diaspora_transcriptions.json`.
2. Mengindeks surat-surat lintas wilayah / rantau dari `data/research/surat_swk/swk_letters_corpus.csv`
   secara baca-saja ke `data/research/diaspora_minang/rantau_letters_index.json`.
3. Menyediakan kait `--ingest-kaap-dir` untuk pemindaian arsip HTR `inv. 3988-4373` atau
   transkripsi TANAP Kaap di masa depan.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = ROOT / "data" / "research" / "diaspora_minang"
EXTRACTS_DIR = ROOT / "data" / "research" / "htr_extracts"
TRANSLATIONS_PATH = OUT_DIR / "diaspora_translations_id.json"
LETTERS_CSV = ROOT / "data" / "research" / "surat_swk" / "swk_letters_corpus.csv"

EXILE_SCANS: list[tuple[str, str, str, str, str]] = [
    ("BANDA", "7623", "0210", "19 Januari 1714", "Batavia -> Banda: perintah penahanan Maharadja Laout & Berbangsa di Radja + 12 pengikut, pemisahan dari Pringabaija, dan jatah bulanan 24 rds + natura"),
    ("BANDA", "7623", "0219", "19 Januari 1714", "Batavia -> Banda: daftar kapal ('t Huijs te Loo, Sanderhoeff, Lockhorst) & daftar nama buangan termasuk Marhabbang"),
    ("BANDA", "7976", "0719", "19 Agustus 1714", "Banda -> Batavia: pengantar terjemahan surat Melayu Panglima Maharadja Lawaet & Datoh Berbangsa di Radja"),
    ("BANDA", "7976", "0720", "19 Agustus 1714", "Banda -> Batavia: isi surat Melayu memohon izin berjalan bebas di kota Banda (vrijen uijtgang)"),
    ("BANDA", "7977", "0375", "4 Mei 1715", "Banda -> Batavia: surat kedua Maharadja Lawaet & Berbangsa di Radja memohon izin menghadap ke Jakarta"),
    ("BANDA", "7977", "0376", "4 Mei 1715", "Banda -> Batavia: lanjutan surat 4 Mei 1715 ('onse onophoudelijke beden soo bij dage als bij nagte')"),
    ("BANDA", "7977", "0452", "20 September 1715", "Banda -> Batavia: pemisahan Berbangsa Diradja + 5 pengikut dari Maharadja Laout ke Kasteel Belgica"),
    ("BANDA", "7613", "0490", "6 September 1724", "Dagregister Batavia: kabar dari Banda mengenai wafatnya Panglima Maharadja Laout pada 13 April 1724"),
    ("BANDA", "7989", "0341", "25 September 1730", "Banda -> Batavia: petisi Berbangsa Diradja memohon ampun dan izin pulang ke Padang"),
    ("BANDA", "7993", "0391", "16 Agustus 1735", "Banda -> Batavia: wafatnya Berbangsa Diradja (5 Agu 1735), surat wasiat lintas samudra, & Radja Johan sebagai Executeur"),
    ("BANDA", "7994", "0400", "20 Agustus 1736", "Banda -> Batavia: hasil lelang boedel Berbangsa Diradja sebesar 919:28 rds masuk kas Kompeni"),
    ("BANDA", "7995", "0140", "4 Juni 1737", "Banda -> Batavia: nota kuitansi Radja Johan (20 Mar 1737) senilai 181:5 rds (kenduri 3-7-9-40-100 hari, beras 11 budak & 1 putra, Basaer Wagter)"),
    ("BANDA", "7995", "0141", "4 Juni 1737", "Banda -> Batavia: persetujuan Dewan Banda membayar nota Radja Johan dari kas hasil lelang boedel"),
    ("BANDA", "8551", "0631", "26 April 1750", "Padang -> Batavia: pembuka surat Melayu Panglima Radja Alam II kepada GG Van Imhoff"),
    ("BANDA", "8551", "0632", "26 April 1750", "Padang -> Batavia: permohonan pemulangan Radja Desoekan dari Banda setelah masa hukumannya berakhir"),
    ("BANDA", "8551", "0633", "26 April 1750", "Padang -> Batavia: permohonan pemulangan sisa harta dan pengikut almarhum Marah Laut & Berbangsa Diradja dari Banda"),
    ("BANDA", "8555", "0070", "10 Desember 1752", "Padang -> Batavia: usulan pemulangan 'ouden Radja Johan' dari Banda agar Kompeni hemat biaya tahunan"),
    ("SALIDO_SUNGAI_PAGU", "8564", "0133", "10 Mei 1759", "Salido/Pulau Cingkuk -> Batavia: surat Melayu Panglima Siri Nara & 8 Penghulu Salido memohon pemulangan Datoe Moeda, Bandhara Hitam (Sungai Pagu/Ceylon), dan istri Radja Alam"),
    ("BARUS_SINGKEL", "7528", "0196", "31 Mei 1684", "Barus: perkara Radja Lelewangsa dalam ballingschap & wafatnya Radja Hilir Tua di belenggu VOC"),
    ("PADANG_MELAKA", "8492", "0177", "11 Maret 1687", "Padang -> Melaka: pengasingan sukarela & surat Melayu Panglima Radja Padang"),
    ("KAAP_RUMOR", "8494", "0146", "26 Juli 1690", "Sumatra Barat -> Kaap: rumor kematian & ancaman pembuangan ke Cabo de Goede Hoop"),
    ("BARUS_SINGKEL", "8501", "0012", "31 Januari 1710", "Barus: ancaman Magat Souka yang dibuang bersama pasukan Batak Dairi"),
    ("PARIAMAN_VKOTO", "8502", "0042", "ca. 1711", "Pariaman & V Koto: pembuangan Siri Amar & Soetan Padang Manggis ke pegunungan"),
    ("BARUS_SINGKEL", "8503", "0064", "23 Januari 1712", "Barus & Singkel (Chincol): kesepakatan mempertahankan pembuangan Magat Souka"),
    ("BANDAR_SEPULUH", "8527", "0174", "2 April 1733", "Lakitan: hukum adat kepala nagari membuang kemenakan keluar negeri"),
    ("PADANG_JUSTITIE", "8555", "0131", "10 Desember 1752", "Padang: vonis cambuk, cap besi, & pembuangan Ponghul Mara Hindo dari distrik VOC"),
    ("PARIAMAN", "8564", "0045", "15 Januari 1759", "Pariaman -> Batavia: penggantian hoofdregent Radja Nando yang dibuang ke Batavia"),
    ("KAMBANG", "8569", "0061", "15 Desember 1761", "Kambang: kasus Sipahat yang dibuang dari Kambang namun kembali bergelar Radja"),
    ("KAMBANG", "8569", "0081", "15 Desember 1761", "Kambang/Pesisir Selatan: pencopotan Radja Nang Sattie & pembuangan ke pegunungan"),
    ("BANDAR_SEPULUH", "8577", "0056", "ca. 1779", "Salido/Bandar Sepuluh: Dewan Pribumi Salido membuang Simadang dari Bandar Sepuluh"),
    ("SALIDO_BATAVIA", "9486", "0319", "ca. 1758-1759", "Salido -> Batavia: ekstrak resolusi Padang memohonkan ampun bagi penghulu Salido Radja Alam"),
    ("TAMBANG_SALIDO", "9197", "0068", "ca. 1689", "Batavia -> Tambang Emas Salido: pembuangan arah balik 50 tahun kerja paksa"),
    ("KAAP", "8498", "0711", "19 Januari 1705", "Cabo de Goede Hoop -> Batavia: pembuka surat Melayu buangan Radja Tambora kepada GG Joan van Hoorn (pembanding Kaap)"),
    ("KAAP", "8498", "0712", "19 Januari 1705", "Cabo de Goede Hoop -> Batavia: lanjutan surat Melayu Radja Tambora dari Tanjung Harapan"),
]

RANTAU_KEYWORDS = (
    "malaka", "melaka", "siak", "indragiri", "inderagiri", "kampar", "patapahan",
    "banten", "batavia", "banda", "kaap", "ceylon", "johor", "jambi", "palembang",
    "bengkulu", "bencoolen", "bengkulen", "fort marlborough", "pagaroyongh",
)

KAAP_SEARCH_RE = re.compile(
    r"\b(padang|sumatra|westkust|west\s*cust|baros|indrapo?u?ra|radja\s*bo[ei]kiet|radja\s*alam|banneling|balling|robben)\b",
    re.IGNORECASE,
)


def load_translations_id() -> dict:
    if not TRANSLATIONS_PATH.is_file():
        return {}
    payload = json.loads(TRANSLATIONS_PATH.read_text(encoding="utf-8"))
    return payload.get("items") or {}


def build_transcriptions() -> dict:
    """Kemas 19 berkas HTR hasil ekstrak ke format JSON terstruktur beserta terjemahan kerja ID."""
    translations = load_translations_id()
    items = []
    translated_count = 0
    for section, inv, scan, date_label, summary in EXILE_SCANS:
        path = EXTRACTS_DIR / f"NL-HaNA_1.04.02_{inv}_{scan}.txt"
        if not path.is_file():
            raise FileNotFoundError(f"Berkas ekstrak HTR tidak ditemukan: {path}")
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
        "schema_version": "diaspora_transcriptions_v1",
        "status_note": "Teks HTR arsip Den Haag berstatus HTR_CHECKED (telah diperiksa peneliti).",
        "total_scans": len(items),
        "translated_scans_count": translated_count,
        "items": items,
    }


def build_rantau_letters_index() -> dict:
    """Indeks surat lintas-kawasan/rantau dari swk_letters_corpus.csv secara baca-saja."""
    if not LETTERS_CSV.is_file():
        return {"total": 0, "items": []}
    items = []
    with LETTERS_CSV.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            blob = " ".join([
                row.get("zone", ""),
                row.get("sender_label", ""),
                row.get("recipient_label", ""),
                row.get("summary_id", ""),
                row.get("source_citation", ""),
            ]).lower()
            if row.get("zone") == "RANTAU" or any(kw in blob for kw in RANTAU_KEYWORDS):
                items.append({
                    "letter_id": row.get("letter_id", "").strip(),
                    "zone": row.get("zone", "").strip(),
                    "year": row.get("year", "").strip(),
                    "date_label": row.get("date_label", "").strip(),
                    "sender_label": row.get("sender_label", "").strip(),
                    "recipient_label": row.get("recipient_label", "").strip(),
                    "direction": row.get("direction", "").strip(),
                    "source_layer": row.get("source_layer", "").strip(),
                    "source_citation": row.get("source_citation", "").strip(),
                    "summary_id": row.get("summary_id", "").strip(),
                })
    items.sort(key=lambda r: (r["year"], r["letter_id"]))
    return {
        "schema_version": "diaspora_rantau_letters_v1",
        "source_file": LETTERS_CSV.relative_to(ROOT).as_posix(),
        "total": len(items),
        "items": items,
    }


def ingest_kaap_dir(kaap_dir: Path) -> dict:
    """Kait pemindaian berkas HTR inv. 3988-4373 atau transkripsi TANAP Kaap."""
    if not kaap_dir.exists():
        raise FileNotFoundError(f"Direktori Kaap tidak ditemukan: {kaap_dir}")
    hits = []
    for p in sorted(kaap_dir.rglob("*.txt")):
        text = p.read_text(encoding="utf-8", errors="ignore")
        if KAAP_SEARCH_RE.search(text):
            matched_lines = [
                {"line_no": idx, "text": ln.strip()}
                for idx, ln in enumerate(text.splitlines(), 1)
                if KAAP_SEARCH_RE.search(ln)
            ]
            hits.append({
                "file": p.name,
                "source_tier": "HTR_CHECKED",
                "matches": matched_lines[:20],
            })
    return {"scanned_dir": str(kaap_dir), "matched_files": len(hits), "items": hits}


def main() -> None:
    parser = argparse.ArgumentParser(description="Build sumber JSON untuk Diaspora Minangkabau.")
    parser.add_argument("--ingest-kaap-dir", type=Path, default=None, help="Opsional: direktori HTR inv. 3988-4373 atau TANAP Kaap.")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    trans = build_transcriptions()
    trans_path = OUT_DIR / "diaspora_transcriptions.json"
    trans_path.write_text(json.dumps(trans, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    rantau = build_rantau_letters_index()
    rantau_path = OUT_DIR / "rantau_letters_index.json"
    rantau_path.write_text(json.dumps(rantau, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"WROTE {trans_path} (total_scans={trans['total_scans']})")
    print(f"WROTE {rantau_path} (total_letters={rantau['total']})")

    if args.ingest_kaap_dir is not None:
        kaap_out = ingest_kaap_dir(args.ingest_kaap_dir)
        kaap_path = OUT_DIR / "kaap_ingest_candidates.json"
        kaap_path.write_text(json.dumps(kaap_out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"WROTE {kaap_path} (matched_files={kaap_out['matched_files']})")


if __name__ == "__main__":
    main()
