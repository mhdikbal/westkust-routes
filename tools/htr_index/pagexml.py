"""Pembaca PAGE XML (Transkribus/Loghi). Data tak tepercaya: berkas dengan DOCTYPE atau ENTITY dilewati, tidak pernah diproses."""
import re
import xml.etree.ElementTree as ET
from pathlib import Path

SCAN_RE = re.compile(r"NL-HaNA_1\.04\.02_(\d{4})_(\d{4})")
_ORDER = re.compile(r"index:(\d+)")
HYPHEN_MARKS = "„="  # penanda pemenggalan kata pada transkripsi (akhir baris) dan penyambung (awal baris berikutnya)


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _first_point(el):
    pts = el.get("points", "") if el is not None else ""
    first = pts.split(" ")[0] if pts else ""
    try:
        x, y = first.split(",")
        return int(x), int(y)
    except ValueError:
        return None


def _order(el, default):
    m = _ORDER.search(el.get("custom", "") or "")
    return int(m.group(1)) if m else default


def parse_scan(path):
    path = Path(path)
    try:
        raw = path.read_bytes()
    except OSError:
        return None
    head = raw.upper()
    if b"<!DOCTYPE" in head or b"<!ENTITY" in head:
        return None
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        return None
    m = SCAN_RE.search(path.name)
    inv, scan = (m.group(1), m.group(2)) if m else ("", "")
    scan_id = m.group(0) if m else path.stem
    lines, pos = [], 0
    for ri, region in enumerate(el for el in root.iter() if _local(el.tag) == "TextRegion"):
        r_idx = _order(region, ri)
        for line in (c for c in region if _local(c.tag) == "TextLine"):
            text = None
            for eq in (c for c in line if _local(c.tag) == "TextEquiv"):
                for u in (c for c in eq if _local(c.tag) == "Unicode"):
                    text = u.text
            if not text or not text.strip():
                continue
            base = next((c for c in line if _local(c.tag) == "Baseline"), None)
            pos += 1
            lines.append({"id": line.get("id", ""), "text": text.strip(), "baseline_start": _first_point(base), "_k": (r_idx, _order(line, pos), pos)})
    lines.sort(key=lambda l: l["_k"])
    for l in lines:
        del l["_k"]
    return {"scan_id": scan_id, "inventory": inv, "scan": scan, "lines": lines}


def iter_scans(directory, stats=None):
    if stats is not None:
        stats.update({"read": 0, "skipped": 0})
    for p in sorted(Path(directory).glob("*.xml")):
        s = parse_scan(p)
        if stats is not None:
            stats["read" if s else "skipped"] += 1
        if s:
            yield s


def page_text_map(lines):
    """Gabungkan baris menjadi satu teks; pemenggalan kata ('pe„' + '„langit') disambung tanpa spasi.
    Mengembalikan (teks, spans) dengan spans[i] = (awal, akhir) baris ke-i pada teks."""
    out, spans = "", []
    join_next = False
    for l in lines:
        t = l["text"].strip()
        t = t.lstrip(HYPHEN_MARKS + " ") if (join_next or t[:1] in HYPHEN_MARKS) else t
        ends = t[-1:] in HYPHEN_MARKS and len(t) > 1
        if ends:
            t = t.rstrip(HYPHEN_MARKS)
        if out and not join_next:
            out += " "
        start = len(out)
        out += t
        spans.append((start, len(out)))
        join_next = ends
    return out, spans


def page_text(lines):
    return page_text_map(lines)[0]


MAX_TXT_BYTES = 2_000_000  # batas satu halaman teks; anggota zip lebih besar dilewati (bukan halaman wajar)


def iter_txt_zip(zip_path, stats=None):
    """Baca satu zip HTR massal (satu .txt per scan) di memori; tidak mengekstrak ke disk, nama anggota tidak pernah dipakai sebagai path."""
    import zipfile
    if stats is not None:
        stats.setdefault("read", 0)
        stats.setdefault("skipped", 0)
    try:
        z = zipfile.ZipFile(zip_path)
    except (zipfile.BadZipFile, OSError):
        if stats is not None:
            stats["skipped"] += 1
        return
    with z:
        for info in sorted(z.infolist(), key=lambda i: (SCAN_RE.search(i.filename).group(0) if SCAN_RE.search(i.filename) else i.filename)):
            m = SCAN_RE.search(info.filename)
            if info.is_dir() or not info.filename.lower().endswith(".txt") or not m:
                continue
            if info.file_size > MAX_TXT_BYTES:
                if stats is not None:
                    stats["skipped"] += 1
                continue
            try:
                raw = z.read(info).decode("utf-8", errors="replace")
            except (zipfile.BadZipFile, RuntimeError, OSError):
                if stats is not None:
                    stats["skipped"] += 1
                continue
            lines = [{"id": f"L{i}", "text": t.strip(), "baseline_start": None}
                     for i, t in enumerate((t for t in raw.splitlines() if t.strip()), 1)]
            if stats is not None:
                stats["read"] += 1
            yield {"scan_id": m.group(0), "inventory": m.group(1), "scan": m.group(2), "lines": lines}


def iter_txt_zip_dir(directory, stats=None):
    if stats is not None:
        stats.update({"read": 0, "skipped": 0, "zips": 0})
    for zp in sorted(Path(directory).glob("*.zip")):
        if stats is not None:
            stats["zips"] += 1
        yield from iter_txt_zip(zp, stats=stats)


_YEAR = re.compile(r"\b(1[67]\d\d)\b")


def estimate_years(scans):
    """Perkiraan tahun sekumpulan halaman dari angka tahun 16xx/17xx pada teksnya: (persentil 10, median, persentil 90), atau None.
    Hanya petunjuk kasar (satu inventaris dapat memuat berbagai tahun); bukan tanggal peristiwa."""
    ys = sorted(int(y) for s in scans for l in s["lines"] for y in _YEAR.findall(l["text"]))
    if not ys:
        return None
    n = len(ys)
    return ys[n // 10], ys[n // 2], ys[(9 * n) // 10]
