"""Bagian 16 (docs/metode-hipotesis-jabatan-negara.md): pelacakan BENTUK nama daftar bernama UU (LST01, LST02)
terhadap bentuk nama Padang pada register VOC 1698-1715. Kesamaan bentuk bukan identitas. Tanpa skor.
Pakai: python3 -B tools/adat_tree/name_form_trace.py  (menulis data/research/adat_tree/name_form_trace.csv)"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "data" / "research" / "adat_tree"
LISTS = ("LST01", "LST02")
DROP = {"tuanku", "nan", "datuk", "dato", "datou", "datoe", "di", "de", "koto", "piliang", "caniago", "bodi"}
FOLD = {"rajo": "raja", "radja": "raja", "maharajo": "maharaja", "maharadja": "maharaja", "mahara": "maharaja",
        "sultan": "sutan", "soutan": "sutan", "mansyur": "mansur", "mangsor": "mansur", "ilier": "hilir",
        "laout": "laut", "lauwt": "laut", "darad": "darat", "jamby": "jambi", "mara": "marah"}
CAVEAT = "Kesamaan bentuk nama setelah lipatan ejaan Bagian 16; bukan identitas, bukan jabatan yang sama, bukan konfirmasi; tanggal naskah dan dokumen VOC tidak bersandingan."


ROLE_B = {"bandaharo", "mandahari", "bendahara"}


def key(name, drop=frozenset()):
    s = name.lower().replace("’", "'").replace("`", "'")
    s = re.sub(r"\bd'", "", s)
    s = re.sub(r"(?<=\w)-(?=\w)", "", s)
    out = []
    for t in re.findall(r"[a-z]+", s):
        if t in DROP or t in drop:
            continue
        if t in ("maralaut", "moaralaout"):
            out += ["marah", "laut"]
            continue
        out.append(FOLD.get(t, t))
    return " ".join(out[:2]) if len(out) >= 2 else None


def key_b(name):
    return key(name, ROLE_B)


def run():
    voc, voc_b = {}, {}
    for r in csv.DictReader(open(D / "padang_offices_1698_1715.csv", encoding="utf-8")):
        k = key(r["form_as_written"])
        if k:
            voc.setdefault(k, set()).add((r["form_as_written"], r["year"]))
        kb = key_b(r["form_as_written"])
        if kb:
            voc_b.setdefault(kb, set()).add((r["form_as_written"], r["year"]))
    rows = []
    for r in csv.DictReader(open(D / "uu_padang_named_lists.csv", encoding="utf-8")):
        if r["list_id"] not in LISTS:
            continue
        k = key(r["name_as_written"])
        hit = sorted(voc.get(k, ())) if k else []
        kb = key_b(r["name_as_written"])
        hit_b = sorted(voc_b.get(kb, ())) if kb else []
        res_b = "TIDAK_DIHITUNG" if not kb else ("BENTUK_SAMA" if hit_b else "TIDAK_ADA_BENTUK_SAMA")
        res = "TIDAK_DIHITUNG" if not k else ("BENTUK_SAMA" if hit else "TIDAK_ADA_BENTUK_SAMA")
        rows.append({"uu_id": r["id"], "list_id": r["list_id"], "position": r["position"], "uu_name": r["name_as_written"], "key": k or "",
                     "result": res, "voc_forms": "; ".join(sorted({f for f, _ in hit})), "voc_years": "; ".join(sorted({y for _, y in hit})),
                     "key_b": kb or "", "result_b": res_b, "voc_forms_b": "; ".join(sorted({f for f, _ in hit_b})),
                     "status": "KESAMAAN_BENTUK_BUKAN_IDENTITAS", "caveat": CAVEAT})
    return rows


if __name__ == "__main__":
    rows = run()
    with open(D / "name_form_trace.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    import collections
    for lst in LISTS:
        print(lst, "aturan 16:", dict(collections.Counter(r["result"] for r in rows if r["list_id"] == lst)),
              "| varian B:", dict(collections.Counter(r["result_b"] for r in rows if r["list_id"] == lst)))
