"""Bangun leksikon kamus dari edisi cetak (DR, GM, CD) -> JSON (frekuensi >= 2). Dipakai untuk penanda 'ragu' di htr_get_page.
python3 tools/htr_index/build_lexicon.py --out <berkas.json>   lalu atur HTR_LEXICON=<berkas.json> pada server MCP."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from htr_index import clean  # noqa: E402
import eval_clean  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    lex = clean.build_lexicon(eval_clean.printed_texts())
    clean.save_lexicon(lex, a.out)
    print(f"{sum(1 for n in lex.values() if n >= 2)} bentuk (frek>=2) disimpan ke {a.out}")
