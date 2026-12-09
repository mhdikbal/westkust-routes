"""Ekstraksi deskriptif hit dan ko-kemunculan gelar jabatan negara pada korpus VOC (CD, DR, GM).

Hanya menggunakan pustaka standar Python. Membaca indeks SQLite korpus bila tersedia
(`outputs/corpus-index-v1/20261203T070816/corpus.sqlite`), atau langsung membaca berkas
`docs/cd/`, `docs/DR/`, `docs/GM/`.

Aturan:
- Hanya hitungan deskriptif (c, N) dan selang kepercayaan Wilson 95%; TANPA skor, bobot, atau peringkat.
- Sel dengan n < 5 wajib berlabel `tidak_dapat_ditafsirkan`.
- Keluaran deterministik (dua kali jalan = byte-identik).

Pemakaian:
  python3 -B tools/adat_tree/office_cooccurrence.py
"""
import argparse
import csv
import json
import math
import random
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = ROOT / "outputs/corpus-index-v1/20261203T070816/corpus.sqlite"
DEFAULT_HITS = ROOT / "data/research/adat_tree/office_hits.csv"
DEFAULT_COUNTS = ROOT / "data/research/adat_tree/office_counts.csv"
DEFAULT_PB_HITS = ROOT / "data/research/adat_tree/office_hits_pb.csv"
DEFAULT_PB_COUNTS = ROOT / "data/research/adat_tree/office_counts_pb.csv"
DEFAULT_PB_SENS = ROOT / "data/research/adat_tree/office_sensitivity.csv"

# Daftar bentuk gelar EKSPLISIT (jangan ditambah diam-diam; selaras dengan docs/metode-hipotesis-jabatan-negara.md)
TITLE_FORMS = {
    "Bendahara": ("Bendahara", "Bandara", "Bandhara", "Bandahara", "Bhandara"),
    "Temenggung": ("Temenggung", "Tommagon", "Tommangong", "Thumungon"),
    "Laksamana": ("Laksamana", "Laxamana"),
    "Syahbandar": ("Syahbandar", "Sabandar", "Sjabandhar", "Schabandar"),
}
TITLE_ORDER = ("Bendahara", "Temenggung", "Laksamana", "Syahbandar")
TITLE_REGEX = {
    t: re.compile(r"\b(" + "|".join(re.escape(f) for f in forms) + r")\b", re.IGNORECASE)
    for t, forms in TITLE_FORMS.items()
}

# Daftar kata kunci kerajaan EKSPLISIT untuk konteks +-4 baris
POLITY_PATTERNS = [
    ("Aceh", re.compile(r"\b(atjeh|atchin|atchijn|aetchin|atsjin|aceh|aetsji)\b", re.IGNORECASE)),
    ("Johor", re.compile(r"\b(johor|johoor|djohor|johor[es]*)\b", re.IGNORECASE)),
    ("Indragiri", re.compile(r"\b(indragir[iy]|andragir[iy]|anderagir[iy])\b", re.IGNORECASE)),
    ("Padang", re.compile(r"\bpadang\b", re.IGNORECASE)),
    ("Barus", re.compile(r"\b(baros|barus|baroes)\b", re.IGNORECASE)),
    ("Minangkabau", re.compile(r"\b(man[ia]c\w*ab|maning\w*ab|minang\w*ab|manincab|pagaruy|pagaroy)\b", re.IGNORECASE)),
    ("Indrapura", re.compile(r"\b(indrapo?u?ra|indrapoera|inderapoera)\b", re.IGNORECASE)),
    ("Melaka", re.compile(r"\b(malac+a|malak+a|melaka)\b", re.IGNORECASE)),
    ("Perak", re.compile(r"\b(perak|peragh|perach)\b", re.IGNORECASE)),
    ("Jambi", re.compile(r"\b(jamb[iy]|djamb[iy])\b", re.IGNORECASE)),
    ("Palembang", re.compile(r"\bpalembang\b", re.IGNORECASE)),
    ("Banten", re.compile(r"\b(bantam|banten)\b", re.IGNORECASE)),
    ("Priaman", re.compile(r"\b(priaman|pariaman|priamon)\b", re.IGNORECASE)),
    ("Tiku", re.compile(r"\b(ticou|tiko|tiku|tykou|tico)\b", re.IGNORECASE)),
    ("Painan_Sillida", re.compile(r"\b(painan|paijnang|pienen|pynang|sill?ida|selida|salida)\b", re.IGNORECASE)),
]

HITS_COLUMNS = ["hit_id", "title", "matched_form", "corpus", "volume", "file", "line_no", "doc_id", "polity", "decade", "quote"]
COUNTS_COLUMNS = ["metric", "title", "title_2", "polity", "decade", "n", "label_tafsir"]

# Daftar kerajaan PRA-TERDAFTAR (Bagian 6.1 docs/metode-hipotesis-jabatan-negara.md)
PB_POLITY_NAMES = (
    "Padang", "Priaman", "Tiku", "Barus", "Indrapura",
    "Cottatenga", "Painan_Sillida", "Bayang", "Ulakan", "Pauh", "Pasaman",
)
PEMBANDING_POLITY_NAMES = ("Aceh", "Johor", "Melaka", "Indragiri", "Jambi", "Palembang")
PB_POLITY_SET = set(PB_POLITY_NAMES)
PEMBANDING_POLITY_SET = set(PEMBANDING_POLITY_NAMES)
PB_ALL_POLITY_SET = PB_POLITY_SET | PEMBANDING_POLITY_SET

PB_POLITY_PATTERNS = [
    ("Padang", re.compile(r"\b(padangh?|paddangh?)\b", re.IGNORECASE)),
    ("Priaman", re.compile(r"\b(priaman|pariaman|priamon)\b", re.IGNORECASE)),
    ("Tiku", re.compile(r"\b(ticou|tiko|tiku|tykou|tico|tycou)\b", re.IGNORECASE)),
    ("Barus", re.compile(r"\b(baros|barus|baroes)\b", re.IGNORECASE)),
    ("Indrapura", re.compile(r"\b(indrapo?u?ra|indrapoera|inderapoera)\b", re.IGNORECASE)),
    ("Cottatenga", re.compile(r"\b(cottateng\w*|kotateng\w*|kota\s+teng\w*|cotateng\w*)\b", re.IGNORECASE)),
    ("Painan_Sillida", re.compile(r"\b(painan|paijnang|pienen|sill?ida|selida|salida|zillida)\b", re.IGNORECASE)),
    ("Bayang", re.compile(r"\b(bayangh?|bajangh?)\b", re.IGNORECASE)),
    ("Ulakan", re.compile(r"\b(oelacan|oelakan|ulakan|oelaccan|ulacan)\b", re.IGNORECASE)),
    ("Pauh", re.compile(r"\b(pauh|pouh)\b", re.IGNORECASE)),
    ("Pasaman", re.compile(r"\b(pas+aman|passaman|passamman)\b", re.IGNORECASE)),
    ("Aceh", re.compile(r"\b(atjeh|atchin|atchijn|aetchin|atsjin|aceh|aetsji)\b", re.IGNORECASE)),
    ("Johor", re.compile(r"\b(johor|johoor|djohor|johor[es]*)\b", re.IGNORECASE)),
    ("Melaka", re.compile(r"\b(malac+a|malak+a|melaka)\b", re.IGNORECASE)),
    ("Indragiri", re.compile(r"\b(indragir[iy]|andragir[iy]|anderagir[iy])\b", re.IGNORECASE)),
    ("Jambi", re.compile(r"\b(jamb[iy]|djamb[iy])\b", re.IGNORECASE)),
    ("Palembang", re.compile(r"\b(palembangh?|palimbangh?)\b", re.IGNORECASE)),
]

PB_POOLED_WINDOWS = (("1640-1669", 1640, 1669), ("1670-1699", 1670, 1699))
PB_HITS_COLUMNS = [
    "hit_id", "title", "matched_form", "corpus", "volume", "file", "line_no", "doc_id",
    "polity", "kelompok", "decade", "year", "polity_win2", "polity_win8", "polity_kepala", "quote",
]
PB_COUNTS_COLUMNS = ["jenis_sel", "kelompok", "title", "polity", "periode", "n", "label_tafsir"]
PB_SENS_COLUMNS = [
    "jenis_sel", "kelompok", "title", "polity", "periode",
    "n_win2", "n_win4", "n_win8", "n_kepala", "delta_rel", "label_sensitivitas", "label_tafsir",
]
_DR_SUBHDR = re.compile(
    r"^\s*(?:MISSIVE|TRANSLA[AE]T|BRIEF|CONTRACT|ARTYCULEN|ATJEH|MALAKA|SUMATRA|PADANG|BAROS|JAMBY|PALEMBANG|JOHOR)\b",
    re.IGNORECASE,
)

_CD_HDR = re.compile(r"^(?:#+\s*)?([IVXLCDM]{2,8})\.(?:\s+([A-Z].*))?$")
_DR_DATE = re.compile(
    r"^\s*(?:(\d{1,2})\s+)?(Januarij|Februarij|Maert|Maart|April|Mey|Mei|Junij|Julij|Augustus|September|October|November|December)\b",
    re.IGNORECASE,
)
_YEAR_RX = re.compile(r"\b(1[567]\d\d)\b")
_CD_VOL_YEAR = {"CD2": 1660, "CD3": 1680, "CD4": 1700, "CD5": 1730, "CD6": 1760}


def wilson_interval(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Selang kepercayaan Wilson untuk proporsi k/n (baku z = 1.96 untuk 95%)."""
    if n <= 0:
        return (0.0, 0.0)
    p = k / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    half = (z * math.sqrt(p * (1.0 - p) / n + z2 / (4.0 * n * n))) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def _decade_of_year(year: int | None) -> str:
    if year is None:
        return "tidak_diketahui"
    return f"{(year // 10) * 10}s"


def _file_for(root: Path, corpus: str, volume: str) -> str:
    if corpus == "CD":
        return f"docs/cd/{volume}.md"
    if corpus == "DR":
        if (root / "docs/DR" / f"{volume}.md").exists():
            return f"docs/DR/{volume}.md"
        return f"docs/{volume}.md"
    if corpus == "GM":
        if ":" in volume:
            return f"docs/thesis/GM/gm_corpus.csv#{volume}"
        return f"docs/GM/{volume}.md"
    return volume


def _load_volumes(root: Path, db_path: Path | None = None):
    """Hasilkan daftar (corpus, volume, file_rel, lines_list, meta_dict) secara deterministik."""
    db = db_path if db_path is not None else (root / "outputs/corpus-index-v1/20261203T070816/corpus.sqlite")
    if db.exists():
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        try:
            cur_key = None
            cur_lines = []
            cur_meta = {}
            q = "SELECT corpus, volume, line_no, text, meta FROM lines WHERE corpus IN ('CD','DR','GM') ORDER BY corpus, volume, line_no"
            for corpus, volume, line_no, text, meta in con.execute(q):
                key = (corpus, volume)
                if key != cur_key:
                    if cur_key is not None:
                        yield (cur_key[0], cur_key[1], _file_for(root, cur_key[0], cur_key[1]), cur_lines, cur_meta)
                    cur_key = key
                    cur_lines = []
                    cur_meta = json.loads(meta) if meta else {}
                cur_lines.append((line_no, text))
            if cur_key is not None:
                yield (cur_key[0], cur_key[1], _file_for(root, cur_key[0], cur_key[1]), cur_lines, cur_meta)
        finally:
            con.close()
        return

    # Cadangan langsung dari berkas teks bila corpus.sqlite tidak tersedia
    sources = []
    for p in sorted((root / "docs/cd").glob("CD*.md")):
        sources.append(("CD", p.stem, str(p.relative_to(root)), p))
    dr_files = sorted((root / "docs/DR").glob("DR*.md"))
    for extra in ("DR1653.md", "DR1659.md"):
        ep = root / "docs" / extra
        if ep.exists():
            dr_files.append(ep)
    for p in sorted(dr_files, key=lambda x: x.stem):
        sources.append(("DR", p.stem, str(p.relative_to(root)), p))
    for p in sorted((root / "docs/GM").glob("GeneraleMissiven_*.md")):
        sources.append(("GM", p.stem, str(p.relative_to(root)), p))
    for corpus, volume, rel, p in sorted(sources, key=lambda x: (x[0], x[1])):
        lines = [(i, ln) for i, ln in enumerate(p.read_text(encoding="utf-8", errors="replace").split("\n"), 1)]
        yield (corpus, volume, rel, lines, {})


def _dr_year(volume: str) -> int | None:
    if volume == "DR166":
        return 1661
    m = re.search(r"(16\d\d|17\d\d)", volume)
    return int(m.group(1)) if m else None


def _polity_from_window(lines: list[tuple[int, str]], idx: int) -> str:
    lo = max(0, idx - 4)
    hi = min(len(lines) - 1, idx + 4)
    best = None  # (abs_dist, order_idx, polity_name)
    for j in range(lo, hi + 1):
        txt = lines[j][1]
        dist = abs(j - idx)
        for p_idx, (pname, rx) in enumerate(POLITY_PATTERNS):
            if rx.search(txt):
                cand = (dist, p_idx, pname)
                if best is None or cand < best:
                    best = cand
    return best[2] if best else "tidak_teridentifikasi"


def _excerpt(line: str, span: tuple[int, int]) -> str:
    a, b = span
    s = max(0, a - 70)
    e = min(len(line), b + 110)
    q = line[s:e].strip()
    return q if q in line else line[a:b]


def extract_hits(root: Path = ROOT, db_path: Path | None = None) -> list[dict]:
    hits = []
    seq = 0
    for corpus, volume, file_rel, lines, meta in _load_volumes(root, db_path):
        cur_doc = f"{corpus}:{volume}:PRE"
        cur_year = None
        if corpus == "GM":
            cur_doc = f"GM:{volume}"
            ty = meta.get("tahun_surat")
            if ty and re.match(r"^\d{4}$", str(ty)):
                cur_year = int(ty)
        elif corpus == "DR":
            cur_year = _dr_year(volume)
        elif corpus == "CD":
            cur_year = _CD_VOL_YEAR.get(volume)

        for idx, (line_no, text) in enumerate(lines):
            if corpus == "CD":
                stripped = text.strip()
                if "...." not in stripped and " . . " not in stripped:
                    mh = _CD_HDR.match(stripped)
                    if mh:
                        cur_doc = f"CD:{volume}:{mh.group(1)}"
                        my = _YEAR_RX.search(stripped)
                        if my:
                            cur_year = int(my.group(1))
                        elif idx + 1 < len(lines):
                            my2 = _YEAR_RX.search(lines[idx + 1][1])
                            if my2:
                                cur_year = int(my2.group(1))
            elif corpus == "DR":
                md = _DR_DATE.match(text)
                if md:
                    day = md.group(1) or "00"
                    mon = md.group(2).lower()[:3]
                    cur_doc = f"DR:{volume}:{mon}-{day}"
                my = _YEAR_RX.search(text)
                if my and cur_year is None:
                    cur_year = int(my.group(1))

            for title in TITLE_ORDER:
                m = TITLE_REGEX[title].search(text)
                if not m:
                    continue
                seq += 1
                polity = _polity_from_window(lines, idx)
                decade = _decade_of_year(cur_year)
                hits.append({
                    "hit_id": f"OH-{seq:05d}",
                    "title": title,
                    "matched_form": m.group(1),
                    "corpus": corpus,
                    "volume": volume,
                    "file": file_rel,
                    "line_no": line_no,
                    "doc_id": cur_doc,
                    "polity": polity,
                    "decade": decade,
                    "quote": _excerpt(text, m.span()),
                })
    return hits


def compute_counts(hits: list[dict]) -> list[dict]:
    c_counts = {}
    doc_titles = {}  # (doc_id, polity, decade) -> set(titles)
    for h in hits:
        ck = (h["title"], h["polity"], h["decade"])
        c_counts[ck] = c_counts.get(ck, 0) + 1
        dk = (h["doc_id"], h["polity"], h["decade"])
        doc_titles.setdefault(dk, set()).add(h["title"])

    n_counts = {}
    for (_, polity, decade), tset in doc_titles.items():
        if len(tset) < 2:
            continue
        ts = [t for t in TITLE_ORDER if t in tset]
        for i in range(len(ts)):
            for j in range(i + 1, len(ts)):
                nk = (ts[i], ts[j], polity, decade)
                n_counts[nk] = n_counts.get(nk, 0) + 1

    rows = []
    for (title, polity, decade), n in sorted(c_counts.items()):
        rows.append({
            "metric": "c",
            "title": title,
            "title_2": "",
            "polity": polity,
            "decade": decade,
            "n": n,
            "label_tafsir": "tidak_dapat_ditafsirkan" if n < 5 else "deskriptif_saja",
        })
    for (t1, t2, polity, decade), n in sorted(n_counts.items()):
        rows.append({
            "metric": "N",
            "title": t1,
            "title_2": t2,
            "polity": polity,
            "decade": decade,
            "n": n,
            "label_tafsir": "tidak_dapat_ditafsirkan" if n < 5 else "deskriptif_saja",
        })
    return rows


def sample_hits_for_precision(hits: list[dict], per_title: int = 20, seed: int = 20261209) -> list[dict]:
    rng = random.Random(seed)
    out = []
    for title in TITLE_ORDER:
        pool = [h for h in hits if h["title"] == title]
        chosen = rng.sample(pool, min(per_title, len(pool)))
        chosen.sort(key=lambda x: x["hit_id"])
        out.extend(chosen)
    return out


def sample_hits_for_attribution(hits: list[dict], per_polity: int = 20, seed: int = 20261209) -> list[dict]:
    """Sampel bertingkat per kerajaan teridentifikasi (20 hit/kerajaan bila >=20; seluruhnya bila <20)."""
    rng = random.Random(seed)
    polities = sorted({h["polity"] for h in hits if h["polity"] != "tidak_teridentifikasi"})
    out = []
    for polity in polities:
        pool = [h for h in hits if h["polity"] == polity]
        chosen = rng.sample(pool, min(per_polity, len(pool))) if len(pool) >= per_polity else list(pool)
        chosen.sort(key=lambda x: x["hit_id"])
        out.extend(chosen)
    return out


ATTR_PRECISION_COLUMNS = [
    "polity", "total_hits", "n_sampel", "benar", "salah", "ambigu",
    "proporsi_benar", "wilson_lo", "wilson_hi", "catatan_sampel", "label_tafsir",
]


def build_attribution_precision(all_hits: list[dict], sample_rows: list[dict]) -> list[dict]:
    """Ringkas presisi atribusi kerajaan beserta selang Wilson 95% (memakai wilson_interval)."""
    tot_by = {}
    for h in all_hits:
        if h["polity"] != "tidak_teridentifikasi":
            tot_by[h["polity"]] = tot_by.get(h["polity"], 0) + 1
    by_pol = {}
    for r in sample_rows:
        by_pol.setdefault(r["polity_assigned"], []).append(r)
    out = []
    for polity in sorted(tot_by):
        rows = by_pol.get(polity, [])
        n = len(rows)
        benar = sum(1 for r in rows if r["penilaian"] == "benar")
        salah = sum(1 for r in rows if r["penilaian"] == "salah")
        ambigu = sum(1 for r in rows if r["penilaian"] == "ambigu")
        lo, hi = wilson_interval(benar, n)
        out.append({
            "polity": polity,
            "total_hits": tot_by[polity],
            "n_sampel": n,
            "benar": benar,
            "salah": salah,
            "ambigu": ambigu,
            "proporsi_benar": f"{(benar / n) if n else 0.0:.3f}",
            "wilson_lo": f"{lo:.3f}",
            "wilson_hi": f"{hi:.3f}",
            "catatan_sampel": "n_kecil" if tot_by[polity] < 20 else "sampel_20",
            "label_tafsir": "tidak_dapat_ditafsirkan" if n < 5 else "deskriptif_saja",
        })
    return out


def _write_csv(path: Path, columns: list[str], rows: list[dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=columns, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def _load_gm_csv_records(gm_csv_path: Path) -> dict[str, tuple[int, str, str, list[str]]]:
    """Muat rekaman GM langsung dari berkas CSV sumber: kunci '<volume>:<surat_id>' -> (baris_csv, volume, surat_id, lines)."""
    csv.field_size_limit(10 ** 9)
    records = {}
    with open(gm_csv_path, newline="", encoding="utf-8", errors="replace") as fh:
        for csv_row, row in enumerate(csv.DictReader(fh), 2):
            vol = row.get("volume") or ""
            sid = row.get("surat_id") or ""
            body = row.get("text_asli") or row.get("text") or ""
            records[f"{vol}:{sid}"] = (csv_row, vol, sid, body.split("\n"))
    return records


def verify_non_plain_text_locators(root: Path, hits: list[dict]) -> list[dict]:
    """Verifikasi langsung hit berpenunjuk non-teks-biasa (mis. docs/thesis/GM/gm_corpus.csv#<volume>:<surat_id>).

    Tidak menghapus hit yang gagal diverifikasi; menandainya dengan status 'tidak_terverifikasi'.
    """
    gm_cache = {}
    results = []
    for h in hits:
        loc_file = h["file"]
        line_no = int(h["line_no"])
        quote = h["quote"]
        if "#" not in loc_file:
            results.append({
                "hit_id": h["hit_id"], "file": loc_file, "csv_row": "", "volume": "", "surat_id": "",
                "line_no": line_no, "status": "tidak_terverifikasi", "alasan": "format penunjuk tanpa pemisah #",
            })
            continue
        rel_csv, rec_key = loc_file.split("#", 1)
        csv_path = root / rel_csv
        if not csv_path.exists():
            results.append({
                "hit_id": h["hit_id"], "file": loc_file, "csv_row": "", "volume": "", "surat_id": "",
                "line_no": line_no, "status": "tidak_terverifikasi", "alasan": f"berkas sumber tidak ada: {rel_csv}",
            })
            continue
        recs = gm_cache.setdefault(rel_csv, _load_gm_csv_records(csv_path))
        if rec_key not in recs:
            results.append({
                "hit_id": h["hit_id"], "file": loc_file, "csv_row": "", "volume": "", "surat_id": "",
                "line_no": line_no, "status": "tidak_terverifikasi", "alasan": f"rekaman {rec_key} tidak ditemukan di {rel_csv}",
            })
            continue
        csv_row, vol, sid, lines = recs[rec_key]
        if 1 <= line_no <= len(lines) and quote in lines[line_no - 1]:
            results.append({
                "hit_id": h["hit_id"], "file": loc_file, "csv_row": csv_row, "volume": vol, "surat_id": sid,
                "line_no": line_no, "status": "terverifikasi", "alasan": "",
            })
        else:
            results.append({
                "hit_id": h["hit_id"], "file": loc_file, "csv_row": csv_row, "volume": vol, "surat_id": sid,
                "line_no": line_no, "status": "tidak_terverifikasi", "alasan": f"kutipan tidak cocok pada baris {line_no} rekaman {rec_key}",
            })
    return results


def run(root: Path = ROOT, hits_out: Path = DEFAULT_HITS, counts_out: Path = DEFAULT_COUNTS, db_path: Path | None = None):
    hits = extract_hits(root, db_path)
    counts = compute_counts(hits)
    _write_csv(hits_out, HITS_COLUMNS, hits)
    _write_csv(counts_out, COUNTS_COLUMNS, counts)
    return hits, counts


def _polity_from_window_patterns(lines: list[tuple[int, str]], idx: int, radius: int, patterns) -> str:
    lo = max(0, idx - radius)
    hi = min(len(lines) - 1, idx + radius)
    best = None
    for j in range(lo, hi + 1):
        txt = lines[j][1]
        dist = abs(j - idx)
        for p_idx, (pname, rx) in enumerate(patterns):
            if rx.search(txt):
                cand = (dist, p_idx, pname)
                if best is None or cand < best:
                    best = cand
    return best[2] if best else "tidak_teridentifikasi"


def _polity_from_header_text(header_text: str, patterns) -> str:
    if not header_text:
        return "tidak_teridentifikasi"
    for pname, rx in patterns:
        if rx.search(header_text):
            return pname
    return "tidak_teridentifikasi"


def _kelompok_of(polity: str) -> str:
    if polity in PB_POLITY_SET:
        return "Pantai Barat"
    if polity in PEMBANDING_POLITY_SET:
        return "Pembanding"
    return "luar_daftar"


def _pb_period_of_year(year: int | None) -> str | None:
    if year is None:
        return None
    for label, lo, hi in PB_POOLED_WINDOWS:
        if lo <= year <= hi:
            return label
    return None


def extract_pb_all_rules(root: Path = ROOT, db_path: Path | None = None) -> list[dict]:
    """Pindai korpus dan evaluasi keempat aturan atribusi pra-terdaftar (win2, win4, win8, kepala_dokumen)."""
    all_rows = []
    for corpus, volume, file_rel, lines, meta in _load_volumes(root, db_path):
        cur_doc = f"{corpus}:{volume}:PRE"
        cur_year = None
        entry_hdr = ""
        sub_hdr = ""
        if corpus == "GM":
            cur_doc = f"GM:{volume}"
            ty = meta.get("tahun_surat")
            if ty and re.match(r"^\d{4}$", str(ty)):
                cur_year = int(ty)
            head_lines = "\n".join(t for _, t in lines[:5])
            entry_hdr = f"{meta.get('title', '')}\n{head_lines}"
        elif corpus == "DR":
            cur_year = _dr_year(volume)
        elif corpus == "CD":
            cur_year = _CD_VOL_YEAR.get(volume)

        for idx, (line_no, text) in enumerate(lines):
            if corpus == "CD":
                stripped = text.strip()
                if "...." not in stripped and " . . " not in stripped:
                    mh = _CD_HDR.match(stripped)
                    if mh:
                        cur_doc = f"CD:{volume}:{mh.group(1)}"
                        entry_hdr = "\n".join(t for _, t in lines[idx : min(len(lines), idx + 6)])
                        sub_hdr = ""
                        my = _YEAR_RX.search(stripped)
                        if my:
                            cur_year = int(my.group(1))
                        elif idx + 1 < len(lines):
                            my2 = _YEAR_RX.search(lines[idx + 1][1])
                            if my2:
                                cur_year = int(my2.group(1))
            elif corpus == "DR":
                md = _DR_DATE.match(text)
                if md:
                    day = md.group(1) or "00"
                    mon = md.group(2).lower()[:3]
                    cur_doc = f"DR:{volume}:{mon}-{day}"
                    entry_hdr = "\n".join(t for _, t in lines[idx : min(len(lines), idx + 6)])
                    sub_hdr = ""
                elif _DR_SUBHDR.match(text):
                    sub_hdr = "\n".join(t for _, t in lines[idx : min(len(lines), idx + 4)])
                my = _YEAR_RX.search(text)
                if my and cur_year is None:
                    cur_year = int(my.group(1))

            for title in TITLE_ORDER:
                m = TITLE_REGEX[title].search(text)
                if not m:
                    continue
                p2 = _polity_from_window_patterns(lines, idx, 2, PB_POLITY_PATTERNS)
                p4 = _polity_from_window_patterns(lines, idx, 4, PB_POLITY_PATTERNS)
                p8 = _polity_from_window_patterns(lines, idx, 8, PB_POLITY_PATTERNS)
                pk = _polity_from_header_text(sub_hdr, PB_POLITY_PATTERNS)
                if pk == "tidak_teridentifikasi":
                    pk = _polity_from_header_text(entry_hdr, PB_POLITY_PATTERNS)
                if not ({p2, p4, p8, pk} & PB_ALL_POLITY_SET):
                    continue
                all_rows.append({
                    "title": title,
                    "matched_form": m.group(1),
                    "corpus": corpus,
                    "volume": volume,
                    "file": file_rel,
                    "line_no": line_no,
                    "doc_id": cur_doc,
                    "polity": p4,
                    "kelompok": _kelompok_of(p4),
                    "decade": _decade_of_year(cur_year),
                    "year": "" if cur_year is None else cur_year,
                    "polity_win2": p2,
                    "polity_win8": p8,
                    "polity_kepala": pk,
                    "quote": _excerpt(text, m.span()),
                })
    return all_rows


def _count_for_rule(all_rows: list[dict], rule_key: str):
    tunggal = {}
    gabungan = {}
    for w_label, _, _ in PB_POOLED_WINDOWS:
        for t in (*TITLE_ORDER, "SEMUA_GELAR"):
            gabungan[(t, "Pantai Barat", w_label)] = 0

    for r in all_rows:
        pol = r[rule_key]
        if pol not in PB_ALL_POLITY_SET:
            continue
        tk = (r["title"], pol, r["decade"])
        tunggal[tk] = tunggal.get(tk, 0) + 1
        if pol in PB_POLITY_SET:
            yr = int(r["year"]) if r["year"] != "" else None
            w = _pb_period_of_year(yr)
            if w is not None:
                gabungan[(r["title"], "Pantai Barat", w)] += 1
                gabungan[("SEMUA_GELAR", "Pantai Barat", w)] += 1
    return tunggal, gabungan


def build_pb_outputs(all_rows: list[dict]):
    pb_hits = []
    seq = 0
    for r in all_rows:
        if r["polity"] not in PB_ALL_POLITY_SET:
            continue
        seq += 1
        row = dict(r)
        row["hit_id"] = f"OHPB-{seq:05d}"
        pb_hits.append(row)

    t2, g2 = _count_for_rule(all_rows, "polity_win2")
    t4, g4 = _count_for_rule(all_rows, "polity")
    t8, g8 = _count_for_rule(all_rows, "polity_win8")
    tk, gk = _count_for_rule(all_rows, "polity_kepala")

    pb_counts = []
    for (title, polity, decade), n in sorted(t4.items()):
        pb_counts.append({
            "jenis_sel": "tunggal",
            "kelompok": _kelompok_of(polity),
            "title": title,
            "polity": polity,
            "periode": decade,
            "n": n,
            "label_tafsir": "tidak_dapat_ditafsirkan" if n < 5 else "deskriptif_saja",
        })
    for w_label, _, _ in PB_POOLED_WINDOWS:
        for t in (*TITLE_ORDER, "SEMUA_GELAR"):
            n = g4[(t, "Pantai Barat", w_label)]
            pb_counts.append({
                "jenis_sel": "gabungan",
                "kelompok": "Pantai Barat",
                "title": t,
                "polity": "Pantai Barat",
                "periode": w_label,
                "n": n,
                "label_tafsir": "tidak_dapat_ditafsirkan" if n < 5 else "deskriptif_saja",
            })

    sens_rows = []
    all_tkeys = sorted(set(t2) | set(t4) | set(t8) | set(tk))
    for key in all_tkeys:
        title, polity, decade = key
        vals = (t2.get(key, 0), t4.get(key, 0), t8.get(key, 0), tk.get(key, 0))
        nmax, nmin = max(vals), min(vals)
        rel = 0.0 if nmax == 0 else (nmax - nmin) / nmax
        sens_rows.append({
            "jenis_sel": "tunggal",
            "kelompok": _kelompok_of(polity),
            "title": title,
            "polity": polity,
            "periode": decade,
            "n_win2": vals[0],
            "n_win4": vals[1],
            "n_win8": vals[2],
            "n_kepala": vals[3],
            "delta_rel": f"{rel:.3f}",
            "label_sensitivitas": "stabil" if rel <= 0.20 + 1e-12 else "peka",
            "label_tafsir": "tidak_dapat_ditafsirkan" if vals[1] < 5 else "deskriptif_saja",
        })
    for w_label, _, _ in PB_POOLED_WINDOWS:
        for t in (*TITLE_ORDER, "SEMUA_GELAR"):
            key = (t, "Pantai Barat", w_label)
            vals = (g2[key], g4[key], g8[key], gk[key])
            nmax, nmin = max(vals), min(vals)
            rel = 0.0 if nmax == 0 else (nmax - nmin) / nmax
            sens_rows.append({
                "jenis_sel": "gabungan",
                "kelompok": "Pantai Barat",
                "title": t,
                "polity": "Pantai Barat",
                "periode": w_label,
                "n_win2": vals[0],
                "n_win4": vals[1],
                "n_win8": vals[2],
                "n_kepala": vals[3],
                "delta_rel": f"{rel:.3f}",
                "label_sensitivitas": "stabil" if rel <= 0.20 + 1e-12 else "peka",
                "label_tafsir": "tidak_dapat_ditafsirkan" if vals[1] < 5 else "deskriptif_saja",
            })

    return pb_hits, pb_counts, sens_rows


def run_pb(
    root: Path = ROOT,
    hits_out: Path = DEFAULT_PB_HITS,
    counts_out: Path = DEFAULT_PB_COUNTS,
    sens_out: Path = DEFAULT_PB_SENS,
    db_path: Path | None = None,
):
    all_rows = extract_pb_all_rules(root, db_path)
    pb_hits, pb_counts, sens_rows = build_pb_outputs(all_rows)
    _write_csv(hits_out, PB_HITS_COLUMNS, pb_hits)
    _write_csv(counts_out, PB_COUNTS_COLUMNS, pb_counts)
    _write_csv(sens_out, PB_SENS_COLUMNS, sens_rows)
    return pb_hits, pb_counts, sens_rows


# --- Tugas 7: pemisahan Melaka dan evaluasi aturan atribusi (Bagian 7 docs/metode-hipotesis-jabatan-negara.md) ---
DEFAULT_ATTR_SAMPLE = ROOT / "data/research/adat_tree/office_attribution_sample.csv"
DEFAULT_MELAKA_SPLIT = ROOT / "data/research/adat_tree/office_melaka_split.csv"
DEFAULT_RULE_EVAL = ROOT / "data/research/adat_tree/office_attribution_rule_eval.csv"
MELAKA_SPLIT_COLUMNS = ["hit_id", "title", "corpus", "volume", "file", "line_no", "doc_id", "year", "polity_win4", "melaka_variant", "quote"]
RULE_EVAL_COLUMNS = ["rule", "n_judged", "n_assigned_in_list", "tp", "precision", "precision_wilson_lo", "precision_wilson_hi",
                     "n_true_in_list", "recall", "label_tafsir"]
RULE_KEYS = (("win2", "win2"), ("win4", "win4"), ("win8", "win8"), ("kepala_dokumen", "kepala"))
_TRUE_NAME_FORMS = (
    ("aceh", "Aceh"), ("johor", "Johor"), ("melaka", "Melaka"), ("malaka", "Melaka"), ("malacca", "Melaka"),
    ("indragiri", "Indragiri"), ("jambi", "Jambi"), ("palembang", "Palembang"), ("padang", "Padang"),
    ("priaman", "Priaman"), ("pariaman", "Priaman"), ("tiku", "Tiku"), ("barus", "Barus"), ("indrapura", "Indrapura"),
    ("cottatenga", "Cottatenga"), ("painan", "Painan_Sillida"), ("sillida", "Painan_Sillida"), ("salida", "Painan_Sillida"),
    ("bayang", "Bayang"), ("ulakan", "Ulakan"), ("pauh", "Pauh"), ("pasaman", "Pasaman"),
)


def melaka_variant(year) -> str:
    """Bagian 7.1: <=1640 Melaka_Portugis; >=1641 Melaka_VOC; tahun tidak diketahui."""
    try:
        y = int(year)
    except (TypeError, ValueError):
        return "Melaka_tahun_tidak_diketahui"
    return "Melaka_Portugis" if y <= 1640 else "Melaka_VOC"


def map_true_polity(text: str) -> str:
    """Petakan teks kerajaan-benar hasil penilaian ke daftar Bagian 6.1 (nama pertama yang muncul), selain itu luar_daftar."""
    low = (text or "").lower()
    best = None
    for form, name in _TRUE_NAME_FORMS:
        i = low.find(form)
        if i >= 0 and (best is None or i < best[0]):
            best = (i, name)
    return best[1] if best else "luar_daftar"


def evaluate_attribution_rules(sample_rows: list[dict], by_hit: dict) -> list[dict]:
    """Bagian 7.2: presisi dan cakupan penarikan per aturan pada hit sampel berpenilaian benar/salah."""
    judged = []
    for r in sample_rows:
        if r["penilaian"] not in ("benar", "salah"):
            continue
        truth = r["polity_assigned"] if r["penilaian"] == "benar" else r["polity_benar_menurut_teks"]
        truth = truth if truth in PB_ALL_POLITY_SET else map_true_polity(truth)
        if truth not in PB_ALL_POLITY_SET:
            truth = "luar_daftar"
        key = (r["file"], int(r["line_no"]), r["title"])
        judged.append((truth, by_hit.get(key, {})))
    n_true = sum(1 for tr, _ in judged if tr in PB_ALL_POLITY_SET)
    out = []
    for name, key in RULE_KEYS:
        assigned = [(tr, h.get(key, "tidak_teridentifikasi")) for tr, h in judged]
        a_list = [(tr, pr) for tr, pr in assigned if pr in PB_ALL_POLITY_SET]
        tp = sum(1 for tr, pr in a_list if tr == pr)
        a = len(a_list)
        lo, hi = wilson_interval(tp, a) if a else (None, None)
        out.append({
            "rule": name, "n_judged": str(len(judged)), "n_assigned_in_list": str(a), "tp": str(tp),
            "precision": f"{tp / a:.3f}" if a else "", "precision_wilson_lo": f"{lo:.3f}" if a else "",
            "precision_wilson_hi": f"{hi:.3f}" if a else "", "n_true_in_list": str(n_true),
            "recall": f"{tp / n_true:.3f}" if n_true else "",
            "label_tafsir": "tidak_dapat_ditafsirkan" if (a < 5 or n_true < 5) else "deskriptif_saja",
        })
    return out


def run_rules(root: Path = ROOT, db_path: Path | None = None, split_out: Path = DEFAULT_MELAKA_SPLIT,
              eval_out: Path = DEFAULT_RULE_EVAL, sample_path: Path = DEFAULT_ATTR_SAMPLE):
    all_rows = extract_pb_all_rules(root, db_path)
    by_hit = {(r["file"], int(r["line_no"]), r["title"]): {"win2": r["polity_win2"], "win4": r["polity"], "win8": r["polity_win8"], "kepala": r["polity_kepala"]}
              for r in all_rows}
    split = []
    for r in all_rows:
        if r["polity"] != "Melaka":
            continue
        split.append({"hit_id": f"MS-{len(split) + 1:05d}", "title": r["title"], "corpus": r["corpus"], "volume": r["volume"], "file": r["file"],
                      "line_no": r["line_no"], "doc_id": r["doc_id"], "year": r["year"], "polity_win4": r["polity"],
                      "melaka_variant": melaka_variant(r["year"]), "quote": r["quote"]})
    with open(sample_path, encoding="utf-8", newline="") as fh:
        sample = list(csv.DictReader(fh))
    ev = evaluate_attribution_rules(sample, by_hit)
    _write_csv(split_out, MELAKA_SPLIT_COLUMNS, split)
    _write_csv(eval_out, RULE_EVAL_COLUMNS, ev)
    return split, ev


def build_arg_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        description="Ekstraksi deskriptif hit gelar jabatan negara dan analisis sensitivitas Pantai Barat."
    )
    ap.add_argument(
        "--mode",
        choices=("pb", "legacy", "rules"),
        default="pb",
        help="pb: hasilkan subkorpus Pantai Barat + sensitivitas (tanpa mengubah keluaran lama); legacy: hasilkan keluaran penuh lama.",
    )
    return ap


def main(argv: list[str] | None = None):
    args = build_arg_parser().parse_args(argv)
    if args.mode == "rules":
        split, ev = run_rules()
        print(f"wrote {len(split)} Melaka split rows to {DEFAULT_MELAKA_SPLIT.relative_to(ROOT)} and {len(ev)} rule rows to {DEFAULT_RULE_EVAL.relative_to(ROOT)}")
    elif args.mode == "legacy":
        hits, counts = run()
        print(f"wrote {len(hits)} hits to {DEFAULT_HITS.relative_to(ROOT)} and {len(counts)} count rows to {DEFAULT_COUNTS.relative_to(ROOT)}")
    else:
        pb_hits, pb_counts, sens_rows = run_pb()
        print(
            f"wrote {len(pb_hits)} PB/comparison hits to {DEFAULT_PB_HITS.relative_to(ROOT)}, "
            f"{len(pb_counts)} count rows to {DEFAULT_PB_COUNTS.relative_to(ROOT)}, "
            f"and {len(sens_rows)} sensitivity rows to {DEFAULT_PB_SENS.relative_to(ROOT)}"
        )


if __name__ == "__main__":
    main()
