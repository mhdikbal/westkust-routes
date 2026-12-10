"""Layanan baca-saja di atas indeks HTR (dipakai server MCP). Semua masukan divalidasi; id scan tidak pernah dipakai sebagai path."""
import json
import re
import time
import zipfile
from pathlib import Path

from htr_index import clean
from htr_index import pagexml as P
from htr_index import search as S

STATUS = "BELUM_DIPERIKSA_PENELITI"
CATATAN = "Teks mesin (HTR) atau transkripsi petugas arsip, bukan bacaan peneliti; cocokkan dengan scan sebelum dipakai."
MAX_PATTERNS, MAX_PATTERN_LEN, MAX_NEAR, RESULT_CAP, DEFAULT_SECONDS = 8, 200, 16, 200, 90
INV_RE = re.compile(r"^\d{4}$")
SCAN_ID_RE = re.compile(r"^NL-HaNA_1\.04\.02_(\d{4})_(\d{4})$")
NESTED_QUANT = re.compile(r"\([^()]*[+*][^()]*\)\s*(?:[+*]|\{\d)")  # (a+)+ dan sejenisnya: risiko backtracking katastrofik
TARGET_DIR = Path(__file__).resolve().parent


class ToolError(Exception):
    pass


def validate_patterns(patterns, field="patterns", maxn=MAX_PATTERNS, allow_empty=False):
    if patterns is None and allow_empty:
        return []
    if not isinstance(patterns, list) or not all(isinstance(p, str) for p in patterns):
        raise ToolError(f"{field} harus berupa daftar string")
    if not patterns and not allow_empty:
        raise ToolError(f"{field} tidak boleh kosong")
    if len(patterns) > maxn:
        raise ToolError(f"{field} maksimal {maxn} pola")
    for p in patterns:
        if not p or len(p) > MAX_PATTERN_LEN:
            raise ToolError(f"pola kosong atau lebih panjang dari {MAX_PATTERN_LEN} karakter")
        if NESTED_QUANT.search(p):
            raise ToolError("pola ditolak: kuantifier bersarang berisiko backtracking katastrofik")
        try:
            re.compile(p, re.I)
        except re.error as e:
            raise ToolError(f"pola tidak valid: {e}")
    return patterns


def validate_inventories(inventories):
    if inventories is None:
        return None
    if not isinstance(inventories, list) or not all(isinstance(i, str) and INV_RE.match(i) for i in inventories):
        raise ToolError("inventories harus daftar nomor inventaris 4 digit")
    return set(inventories)


def _zip_dir(zip_dir):
    if not zip_dir:
        raise ToolError("HTR_ZIP_DIR belum diatur: arahkan variabel lingkungan ke folder zip HTR (satu zip per inventaris)")
    d = Path(zip_dir)
    if not d.is_dir():
        raise ToolError("HTR_ZIP_DIR bukan folder yang ada")
    return d


def _hit_out(h):
    return {"scan_id": h["scan_id"], "inventory": h["inventory"], "line_id": h["line_id"], "matched": h["matched"], "context": h["context"],
            "pemberian": h["pemberian"], "peran_dekat": h.get("peran_dekat", []), "locator": h["locator"]}


def search_text(zip_dir, patterns, near=None, inventories=None, max_results=50, max_seconds=DEFAULT_SECONDS, context_lines=1, label="kustom"):
    d = _zip_dir(zip_dir)
    patterns = validate_patterns(patterns)
    near = validate_patterns(near, "near", MAX_NEAR, allow_empty=True)
    invs = validate_inventories(inventories)
    try:
        max_results = max(1, min(int(max_results), RESULT_CAP))
    except (TypeError, ValueError):
        raise ToolError("max_results harus bilangan bulat")
    target = {"id": "KUSTOM", "label": label, "regexes": patterns, "near": near}
    hits, truncated, timeout, pages = [], False, False, 0
    t0 = time.monotonic()
    zips = [z for z in sorted(d.glob("*.zip")) if invs is None or z.stem in invs]
    for z in zips:
        for scan in P.iter_txt_zip(z):
            pages += 1
            for h in S.search([scan], [target], source_kind="HTR_MESIN", context_lines=context_lines):
                hits.append(_hit_out(h))
                if len(hits) >= max_results:
                    truncated = True
                    break
            if truncated:
                break
            if time.monotonic() - t0 > max_seconds:
                timeout = True
                break
        if truncated or timeout:
            break
    return {"status": STATUS, "catatan": CATATAN, "zip_diperiksa": len(zips), "halaman_dibaca": pages, "hasil": hits,
            "terpotong": truncated or timeout, "waktu_habis": timeout}


def list_targets():
    out = []
    for f in sorted(TARGET_DIR.glob("targets_*.json")):
        for t in json.load(open(f, encoding="utf-8"))["targets"]:
            out.append({"id": t["id"], "label": t.get("label", ""), "berkas": f.name, "jumlah_pola": len(t["regexes"]), "pakai_near": bool(t.get("near"))})
    return {"status": STATUS, "target": out}


def run_target(zip_dir, target_id, inventories=None, max_results=50, max_seconds=DEFAULT_SECONDS):
    for f in sorted(TARGET_DIR.glob("targets_*.json")):
        for t in json.load(open(f, encoding="utf-8"))["targets"]:
            if t["id"] == target_id:
                r = search_text(zip_dir, t["regexes"], near=t.get("near"), inventories=inventories, max_results=max_results, max_seconds=max_seconds, label=t.get("label", target_id))
                r["target_id"] = target_id
                return r
    raise ToolError(f"target tidak dikenal: {target_id}")


def get_page(zip_dir, scan_id, lexicon=None):
    d = _zip_dir(zip_dir)
    m = SCAN_ID_RE.match(scan_id or "")
    if not m:
        raise ToolError("scan_id harus berbentuk NL-HaNA_1.04.02_<inventaris>_<scan>")
    zp = d / f"{m.group(1)}.zip"
    if not zp.is_file():
        raise ToolError(f"halaman tidak ditemukan: zip inventaris {m.group(1)} tidak ada")
    scans = list(P.iter_txt_zip(zp))
    for scan in scans:
        if scan["scan_id"] == scan_id:
            out = {"status": STATUS, "catatan": CATATAN, "scan_id": scan_id, "inventory": scan["inventory"], "scan": scan["scan"],
                   "baris": [{"id": l["id"], "teks": l["text"]} for l in scan["lines"]]}
            if lexicon:
                from collections import Counter
                local = Counter(m.group(0).lower() for s in scans for l in s["lines"] for m in clean.TOKEN.finditer(l["text"]))
                for row in out["baris"]:
                    f = clean.flag_tokens(row["teks"], lexicon, local)
                    if f:
                        row["ragu"] = f
                out["catatan_ragu"] = "Token 'ragu' = tak ada di kamus edisi cetak dan jarang dalam inventaris; terukur 43% memang salah (dasar 4,8%). Penanda, bukan koreksi; teks tidak diubah."
            return out
    raise ToolError(f"halaman tidak ditemukan: {scan_id}")
