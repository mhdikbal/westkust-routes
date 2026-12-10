"""Ukur mutu perapian kamus: HTR massal (zip) vs transkripsi tangan (PAGE XML) pada scan yang sama.
python3 tools/htr_index/eval_clean.py --gt <folder PAGE XML> --zipdir <folder zip TXT> [--sample 600] [--print-examples 25]
Catatan: model HTR dilatih pada scan ground truth ini, jadi galat HTR di sini lebih sedikit daripada pada arsip lain (batas atas mutu)."""
import argparse
import difflib
import glob
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from htr_index import clean, pagexml  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def printed_texts():
    for pat in ("docs/GM/*.md", "docs/cd/*.md", "docs/DR/*.md"):
        for f in sorted(glob.glob(str(ROOT / pat))):
            yield open(f, encoding="utf-8", errors="ignore").read()


def tokens_of(lines):
    return [m.group(0).lower() for t in pagexml.page_text(lines).split("\n") for m in clean.TOKEN.finditer(t)]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True)
    ap.add_argument("--zipdir", required=True)
    ap.add_argument("--sample", type=int, default=600)
    ap.add_argument("--min-freq", type=int, default=20)
    ap.add_argument("--margin", type=float, default=3.0)
    ap.add_argument("--print-examples", type=int, default=0)
    a = ap.parse_args(argv)
    lex = clean.build_lexicon(printed_texts())
    print(f"leksikon: {len(lex)} bentuk, {sum(lex.values())} token")
    gts = sorted(Path(a.gt).glob("*.xml"))
    random.Random(7).shuffle(gts)
    pairs, ex, pages, tok_h, tok_eq = [], [], 0, 0, 0
    zips = {}
    for g in gts:
        if pages >= a.sample:
            break
        gs = pagexml.parse_scan(g)
        if not gs:
            continue
        inv = gs["inventory"]
        if inv not in zips:
            zp = Path(a.zipdir) / f"{inv}.zip"
            zips[inv] = {s["scan_id"]: s for s in pagexml.iter_txt_zip(zp)} if zp.exists() else {}
        hs = zips[inv].get(gs["scan_id"])
        if not hs:
            continue
        pages += 1
        h_pairs = []
        for l in hs["lines"]:
            r = clean.clean_line(l["text"], lex, min_freq=a.min_freq, margin=a.margin)
            h_pairs += [(t.lower(), (c.lower() if c else None)) for t, c in r["token"]]
        h_tok = [t for t, _ in h_pairs]
        g_tok = tokens_of(gs["lines"])
        sm = difflib.SequenceMatcher(None, h_tok, g_tok, autojunk=False)
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op == "equal":
                tok_eq += i2 - i1
                for k in range(i1, i2):
                    pairs.append((h_tok[k], h_pairs[k][1], g_tok[j1 + k - i1]))
            elif op == "replace" and (i2 - i1) == (j2 - j1):
                for k in range(i2 - i1):
                    pairs.append((h_tok[i1 + k], h_pairs[i1 + k][1], g_tok[j1 + k]))
        tok_h += len(h_tok)
    sc = clean.score_pairs(pairs)
    print(f"halaman: {pages} | token HTR: {tok_h} | token sama dengan ground truth: {tok_eq} ({tok_eq / max(tok_h, 1):.1%})")
    print(f"usulan: {sc['diubah']} | benar: {sc['benar']} | salah: {sc['salah']} | MERUGIKAN (asli sudah benar): {sc['merugikan']} | presisi: {sc['presisi']:.1%} | bersih: {sc['bersih']}")
    if a.print_examples:
        shown = {"benar": 0, "salah": 0, "merugikan": 0}
        for h, c, g in pairs:
            if not c or c == h:
                continue
            k = "benar" if c == g else ("merugikan" if h == g else "salah")
            if shown[k] < a.print_examples // 3:
                shown[k] += 1
                print(f"  [{k}] HTR={h} -> usulan={c} | tangan={g}")


if __name__ == "__main__":
    main()
