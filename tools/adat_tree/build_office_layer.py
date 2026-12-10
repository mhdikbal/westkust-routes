"""Membangun lapisan turunan jabatan dan lokasi 1700-1790 dari CSV bacaan lewat office_place.py (rencana: docs/plan-ranji-jabatan-lokasi-1700-1790.md).
Keluaran: data/research/adat_tree/office_statements_1700_1790.csv (satu baris per pernyataan tak bernama = jabatan) dan
place_attributions_1700_1790.csv (satu baris per tempat pada tiap baris bacaan >=1700 yang punya teks tempat). Benih tidak diubah.
Jalankan: python3 -B tools/adat_tree/build_office_layer.py"""
import csv, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import office_place as O  # noqa: E402

AT = ROOT / "data/research/adat_tree"
SOURCES = ["ranji_1700_1790_statements", "padang_offices_1698_1715", "coastal_head_successions_1666_1715"]
OS_COLS = ["id", "source_csv", "row_id", "year", "file", "line_start", "line_end", "classes", "counts", "plural", "relative", "events", "pemberian", "unclassified", "role_as_written", "quote", "status"]
PA_COLS = ["id", "source_csv", "row_id", "kind", "year", "file", "line_start", "line_end", "place", "place_id", "scope", "rule", "confidence"]


def _rows(f):
    with open(AT / f"{f}.csv", newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def build():
    os_rows, pa_rows = [], []
    for f in SOURCES:
        for r in _rows(f):
            if not (r["year"].isdigit() and int(r["year"]) >= 1700):
                continue
            place = r.get("place_as_written") or r.get("negeri", "")
            role = r["role_as_written"]
            if r["form_as_written"] == "TANPA_NAMA":
                a = O.analyse(role, place, O.window_text(r["file"], r["line_start"], r["line_end"]))
                os_rows.append({"id": f"OS{len(os_rows) + 1:03d}", "source_csv": f + ".csv", "row_id": r["id"], "year": r["year"], "file": r["file"],
                                "line_start": r["line_start"], "line_end": r["line_end"],
                                "classes": "|".join(o["class"] for o in a["offices"]),
                                "counts": "|".join("" if o["count"] is None else str(o["count"]) for o in a["offices"]),
                                "plural": "|".join("YA" if o["plural"] else "TIDAK" for o in a["offices"]),
                                "relative": "YA" if a["relative"] else "TIDAK", "events": "|".join(a["events"]),
                                "pemberian": "|".join(O.conferral(r["quote"]) or ["TIDAK_DINYATAKAN"]),
                                "unclassified": "YA" if a["unclassified"] else "TIDAK", "role_as_written": role, "quote": r["quote"], "status": r["status"]})
            if place and place != "TIDAK_ADA":
                for x in O.attribute_places(role, place, O.window_text(r["file"], r["line_start"], r["line_end"])):
                    pa_rows.append({"id": f"PA{len(pa_rows) + 1:04d}", "source_csv": f + ".csv", "row_id": r["id"],
                                    "kind": "TANPA_NAMA" if r["form_as_written"] == "TANPA_NAMA" else "BERNAMA", "year": r["year"],
                                    "file": r["file"], "line_start": r["line_start"], "line_end": r["line_end"],
                                    "place": x["place"], "place_id": x["place_id"], "scope": x["scope"], "rule": x["rule"], "confidence": x["confidence"]})
    return os_rows, pa_rows


def _write(path, cols, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    os_rows, pa_rows = build()
    _write(AT / "office_statements_1700_1790.csv", OS_COLS, os_rows)
    _write(AT / "place_attributions_1700_1790.csv", PA_COLS, pa_rows)
    print("office_statements:", len(os_rows), "| place_attributions:", len(pa_rows))
