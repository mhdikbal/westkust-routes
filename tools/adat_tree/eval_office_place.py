"""Mengukur office_place.py terhadap anotasi emas independen (data/research/adat_tree/office_place_gold.csv, Tugas 40).
Jalankan: python3 -B tools/adat_tree/eval_office_place.py [--detail]  -> laporan per kolom, per jenis baris, dan daftar ketidaksepakatan."""
import csv, re, sys, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import office_place as O  # noqa: E402

AT = ROOT / "data/research/adat_tree"
SENTINEL = {"", "TIDAK_ADA", "TIDAK_TERSURAT"}


def fold(s):
    f = re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower())
    return re.sub(r"(sen|se|sche|son)$", "", f) if len(f) > 6 else f  # demonim (Padangse = Padang) dinormalkan di kedua sisi


def pset(v):
    return {fold(x) for x in v.split("|") if x.strip() not in SENTINEL and fold(x)}


def load():
    with open(ROOT / "docs/lembar_anotasi_jabatan_lokasi_1700_1790.csv", newline="", encoding="utf-8") as fh:
        sheet = {r["no"]: r for r in csv.DictReader(fh)}
    with open(AT / "office_place_gold.csv", newline="", encoding="utf-8") as fh:
        gold = list(csv.DictReader(fh))
    return sheet, gold


def compare(sheet, gold):
    rows = []
    for g in gold:
        s = sheet[g["no"]]
        a = O.analyse(s["role_as_written"], s["place_as_written"], O.window_text(s["file"], s["line_start"], s["line_end"]))
        gc = [c for c in g["office_classes"].split("|") if c not in SENTINEL]
        ac = [("SULTAN_KEYSER" if o["class"] in ("SULTAN", "KEYSER_KONING") else o["class"]) for o in a["offices"]]  # gold Neon memakai kelas gabungan
        gcnt = [c for c in g["office_counts"].split("|")] if gc else []
        acnt = ["TIDAK_TERTULIS" if o["count"] is None else str(o["count"]) for o in a["offices"]]
        by = {k: set() for k in ("SEAT", "REGION", "EXTERNAL", "MENTIONED")}
        for x in a["places"]:
            by[x["scope"]].add(fold(x["place"]))
        gold_seat = pset(g["seat_places"])
        r = {"no": g["no"], "row_id": g["row_id"], "kind": s["kind"], "unresolved": g["unresolved"] == "YA", "role": s["role_as_written"], "place": s["place_as_written"],
             "classes": (set(gc) == set(ac), gc, ac), "class_seq": gc == ac,
             "counts": (gc == ac and gcnt == acnt, gcnt, acnt) if gc == ac else None,
             "relative": (g["relative"] == ("YA" if a["relative"] else "TIDAK"), g["relative"], "YA" if a["relative"] else "TIDAK"),
             "events": (set(e for e in g["events"].split("|") if e not in SENTINEL) == set(a["events"]), g["events"], "|".join(a["events"])),
             "seat": (gold_seat == by["SEAT"], sorted(gold_seat), sorted(by["SEAT"])),
             "region": (pset(g["region_places"]) == by["REGION"], sorted(pset(g["region_places"])), sorted(by["REGION"])),
             "external": (pset(g["external_places"]) == by["EXTERNAL"], sorted(pset(g["external_places"])), sorted(by["EXTERNAL"])),
             "mentioned": (pset(g["mentioned_places"]) == by["MENTIONED"], sorted(pset(g["mentioned_places"])), sorted(by["MENTIONED"])),
             "invented": g["seat_places"] == "TIDAK_TERSURAT" and bool(by["SEAT"]),
             "missed_seat": bool(gold_seat) and not by["SEAT"]}
        rows.append(r)
    return rows


def report(rows, detail=False):
    def acc(key, sel=lambda r: True):
        xs = [r for r in rows if sel(r) and r[key] is not None]
        return (sum(1 for r in xs if (r[key][0] if isinstance(r[key], tuple) else r[key])), len(xs))
    for title, sel in (("SEMUA", lambda r: True), ("TANPA_NAMA", lambda r: r["kind"] == "TANPA_NAMA"), ("BERNAMA", lambda r: r["kind"] == "BERNAMA"), ("TANPA unresolved=YA dikeluarkan", lambda r: not r["unresolved"])):
        n = sum(1 for r in rows if sel(r))
        parts = [f"{k}={acc(k, sel)[0]}/{acc(k, sel)[1]} ({100 * acc(k, sel)[0] / max(1, acc(k, sel)[1]):.0f}%)" for k in ("classes", "counts", "relative", "events", "seat", "region", "external", "mentioned")]
        inv = sum(1 for r in rows if sel(r) and r["invented"]); ms = sum(1 for r in rows if sel(r) and r["missed_seat"])
        print(f"[{title}] n={n} | " + " | ".join(parts) + f" | SEAT_DIISI_PADAHAL_TIDAK_TERSURAT={inv} | SEAT_TERLEWAT={ms}")
    if detail:
        for key in ("classes", "counts", "relative", "events", "seat", "region", "external", "mentioned"):
            bad = [r for r in rows if r[key] is not None and not r[key][0]]
            print(f"\n--- {key}: {len(bad)} ketidaksepakatan")
            for r in bad[:60]:
                print(f"  #{r['no']} {r['row_id']} {r['kind'][:5]}{' (unres)' if r['unresolved'] else ''} gold={r[key][1]} algo={r[key][2]} | {r['role'][:46]} | {r['place'][:30]}")


if __name__ == "__main__":
    report(compare(*load()), detail="--detail" in sys.argv)
