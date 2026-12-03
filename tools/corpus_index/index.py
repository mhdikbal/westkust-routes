"""Indeks pencarian korpus lokal: SQLite + FTS5 (stdlib murni). Hanya membaca korpus; menulis hanya berkas indeks.

Lokator = (corpus, volume, line_no) dengan nomor baris 1-based dari pemisah "\\n" (BUKAN splitlines, supaya form-feed tidak
menggeser nomor baris). Surat GM (CSV) diindeks per baris teks surat dengan volume "<volume>:<surat_id>" dan metadata JSON.

CLI: python3 -B -m corpus_index.index build <out.sqlite> | regex <db> <pola> [--corpus X] [--context N] [--limit N] | fts <db> <kueri>
(jalankan dari folder tools/)."""
import csv
import json
import re
import sqlite3
import sys
from pathlib import Path

SCHEMA = """
CREATE TABLE lines(id INTEGER PRIMARY KEY, corpus TEXT NOT NULL, volume TEXT NOT NULL, line_no INTEGER NOT NULL, text TEXT NOT NULL, meta TEXT);
CREATE INDEX lines_loc ON lines(corpus, volume, line_no);
CREATE VIRTUAL TABLE lines_fts USING fts5(text, content='lines', content_rowid='id', tokenize='unicode61 remove_diacritics 2');
"""


def _rows_from_text(corpus, volume, text, meta=None):
    for n, line in enumerate(text.split("\n"), 1):
        yield (corpus, volume, n, line, meta)


def build(db_path, sources, gm_csv=None):
    """sources = [(corpus, path_berkas_teks)]. Menimpa indeks lama. Mengembalikan statistik."""
    db_path = Path(db_path)
    if db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(db_path)
    con.executescript(SCHEMA)
    total = 0
    by = {}
    def put(rows):
        nonlocal total
        batch = list(rows)
        con.executemany("INSERT INTO lines(corpus,volume,line_no,text,meta) VALUES (?,?,?,?,?)", batch)
        total += len(batch)
        for r in batch:
            by[r[0]] = by.get(r[0], 0) + 1
    for corpus, path in sources:
        p = Path(path)
        put(_rows_from_text(corpus, p.stem, p.read_text(encoding="utf-8", errors="replace")))
    if gm_csv:
        csv.field_size_limit(10 ** 9)
        with open(gm_csv, newline="", encoding="utf-8", errors="replace") as fh:
            for r in csv.DictReader(fh):
                meta = json.dumps({k: r.get(k) for k in ("page", "title", "tempat_asal_surat", "penulis", "tahun_surat")}, ensure_ascii=False)
                # 'text' = cuplikan pendek hasil ekstraksi; teks surat lengkap ada di 'text_asli' (rata-rata ~52 ribu karakter)
                body = r.get("text_asli") or r.get("text") or ""
                put(_rows_from_text("GM", f"{r['volume']}:{r['surat_id']}", body, meta))
    con.execute("INSERT INTO lines_fts(rowid, text) SELECT id, text FROM lines")
    con.commit()
    con.close()
    return {"lines": total, "by_corpus": by}


def _context(con, corpus, volume, line_no, n):
    if not n:
        return None
    rows = con.execute("SELECT text FROM lines WHERE corpus=? AND volume=? AND line_no BETWEEN ? AND ? ORDER BY line_no",
                       (corpus, volume, line_no - n, line_no + n)).fetchall()
    return [r[0] for r in rows]


def search_regex(db_path, pattern, corpus=None, context=0, limit=None, flags=re.IGNORECASE):
    """Pemindaian penuh dengan regex Python (cocok untuk varian ejaan OCR). Mengembalikan daftar dict lokator."""
    rx = re.compile(pattern, flags)
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    q = "SELECT corpus,volume,line_no,text,meta FROM lines" + (" WHERE corpus=?" if corpus else "") + " ORDER BY corpus,volume,line_no"
    out = []
    for c, v, n, t, m in con.execute(q, (corpus,) if corpus else ()):
        if rx.search(t):
            out.append({"corpus": c, "volume": v, "line_no": n, "text": t, "meta": m, "context": _context(con, c, v, n, context)})
            if limit and len(out) >= limit:
                break
    con.close()
    return out


def search_fts(db_path, query, corpus=None, context=0, limit=200):
    """Kueri FTS5 (token, awalan 'abc*', OR/AND/NEAR)."""
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    q = ("SELECT l.corpus,l.volume,l.line_no,l.text,l.meta FROM lines_fts f JOIN lines l ON l.id=f.rowid WHERE lines_fts MATCH ?"
         + (" AND l.corpus=?" if corpus else "") + " ORDER BY l.corpus,l.volume,l.line_no LIMIT ?")
    args = (query,) + ((corpus,) if corpus else ()) + (limit,)
    out = [{"corpus": c, "volume": v, "line_no": n, "text": t, "meta": m, "context": _context(con, c, v, n, context)}
           for c, v, n, t, m in con.execute(q, args)]
    con.close()
    return out


def default_sources(root):
    root = Path(root)
    src = []
    for pat, corpus in (("docs/DR/DR*.md", "DR"), ("docs/cd/CD*.md", "CD"), ("docs/Plakaatboek/PB-*.md", "PB")):
        src += [(corpus, p) for p in sorted(root.glob(pat))]
    for name in ("DR1653.md", "DR1659.md", "westenenk_nagari.md", "HetPainanschContract.md", "BRITISHWESTSUMATRADURINGTHEPRESIDENCYPERIOD.md",
                 "DJAJADININGRAT.md", "KerajaanAcehZamanSultanIskandarMuda.md", "biostor-176520.md"):
        p = root / "docs" / name
        if p.exists():
            src.append(("DR" if name.startswith("DR") else "LIT", p))
    for name, corpus in (("bsb10468472.txt", "VOGEL"), ("BL_IOR_G_35_198.txt", "EIC")):  # Vogel (BSB) dan arsip EIC (British Library IOR)
        p = root / "docs" / name
        if p.exists():
            src.append((corpus, p))
    return src


def _cli(argv):
    if len(argv) >= 2 and argv[0] == "build":
        root = Path(__file__).resolve().parents[2]
        gm = root / "docs/thesis/GM/gm_corpus.csv"
        print(json.dumps(build(argv[1], default_sources(root), gm_csv=gm if gm.exists() else None), ensure_ascii=False))
        return
    if len(argv) >= 3 and argv[0] in ("regex", "fts"):
        db, pat = argv[1], argv[2]
        kw = {}
        rest = argv[3:]
        for i in range(0, len(rest) - 1, 2):
            kw[rest[i].lstrip("-")] = rest[i + 1]
        corpus = kw.get("corpus")
        ctx = int(kw.get("context", 0))
        lim = int(kw["limit"]) if "limit" in kw else None
        rows = (search_regex(db, pat, corpus, ctx, lim) if argv[0] == "regex" else search_fts(db, pat, corpus, ctx, lim or 200))
        for r in rows:
            print(f"{r['corpus']}|{r['volume']}|L{r['line_no']}|{re.sub(chr(32)+'+', chr(32), r['text'])[:200]}")
        return
    print(__doc__)


if __name__ == "__main__":
    _cli(sys.argv[1:])
