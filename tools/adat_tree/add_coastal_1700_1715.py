"""Menambah pemegang pesisir 1700-1712 (Indrapura, Priaman, Baros, Tiku) ke benih dari bacaan yang sudah ada
(data/research/adat_tree/coastal_head_successions_1666_1715.csv). Pemetaan EKSPLISIT per baris. Satu pemegang = satu bentuk nama pada satu tahun;
tanpa penyatuan lintas tahun/ejaan/dokumen; tanpa sisi kerabat baru. Semua NAMED_UNBOUND: tidak ada garis gelar yang dinyatakan sumber untuk
peran ini (kadja, ponglou, regent, panglima Tiku), dan menautkannya ke garis gelar yang ada akan menyiratkan kesinambungan yang belum diuji.
Idempoten: python3 -B tools/adat_tree/add_coastal_1700_1715.py"""
import csv, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
CSV = ROOT / "data/research/adat_tree/coastal_head_successions_1666_1715.csv"
POLITY = {"INDRAPURA": "INDRAPURA", "PRIAMAN": "OTHER", "BAROS": "OTHER", "TIKU": "OTHER"}
HINT = {"INDRAPURA": "Indrapura", "PRIAMAN": "Priaman", "BAROS": "Baros", "TIKU": "Tiku"}


def _h(hid, negeri, form, year, rows):
    return {"holder_id": hid, "negeri": negeri, "source_form": form, "year": year, "rows": rows}


HOLDERS = [
    _h("H:RADJA_PASSISSER_INDRAPURA_1704", "INDRAPURA", "Radja Passisser", 1704, ["CH026"]),
    _h("H:RADZJA_PASSISSER_INDRAPURA_1706", "INDRAPURA", "Radzja Passisser", 1706, ["CH027"]),
    _h("H:KADJA_MAHKUTA_INDRAPURA_1711", "INDRAPURA", "Kadja Mahkuta", 1711, ["CH028"]),
    _h("H:RADJA_SULAIMAN_INDRAPURA_1712", "INDRAPURA", "Radja Sulaiman", 1712, ["CH029"]),
    _h("H:MAHARADJA_NANDA_PRIAMAN_1705", "PRIAMAN", "Maharadja Nanda", 1705, ["CH039"]),
    _h("H:SIRY_AMAR_BERBENGSA_DIRADJA_PRIAMAN_1709", "PRIAMAN", "Siry Amar Berbengsa Diradja", 1709, ["CH040"]),
    _h("H:RADJA_IBRAHIM_PRIAMAN_1711", "PRIAMAN", "Radja Ibrahim", 1711, ["CH043"]),
    _h("H:MAGA_INKAN_BAROS_1700", "BAROS", "Maga Inkan", 1700, ["CH065"]),
    _h("H:RADZJA_MANNUARSSA_BAROS_1706", "BAROS", "Radzja Mannuarssa", 1706, ["CH066"]),
    _h("H:RADJA_MINUASSA_BAROS_1707", "BAROS", "radja Minuassa", 1707, ["CH067"]),
    _h("H:MANGAT_SOUCA_BAROS_1709", "BAROS", "Mangat Souca", 1709, ["CH068"]),
    _h("H:RADJA_MINUASSA_BAROS_1712", "BAROS", "Radja Minuassa", 1712, ["CH069"]),
    _h("H:RADJA_MINUASA_BAROS_1712", "BAROS", "Radja Minuasa", 1712, ["CH070"]),
    _h("H:RADJA_BONGSOU_BAROS_1712", "BAROS", "Radja Bongsou (alias Magat Souccat)", 1712, ["CH071", "CH072"]),
    _h("H:RADJA_MALAPPER_TIKU_1712", "TIKU", "radja-Malapper", 1712, ["CH081"]),
]


def _volume(f):
    return "GM06" if "GeneraleMissiven_6" in f else "CD4"


def _entry(spec, rows):
    rs = [rows[r] for r in spec["rows"]]
    roles = "; ".join(f'{r["id"]}: {r["role_as_written"]}' for r in rs)
    kin = sorted({r["kin_statement"] for r in rs if r["kin_statement"] not in ("TIDAK_ADA", "")})
    note = (f"Bacaan coastal_head_successions_1666_1715.csv ({roles}). Nama pada waktu itu menurut ejaan yang tertulis; "
            "tidak ditautkan dengan pemegang lain, ejaan lain, atau tahun lain.")
    if any(r["status"] == "CATATAN_EDITOR" for r in rs):
        note += " Termasuk catatan editor GM atau CD (bukan pernyataan sumber VOC)."
    if kin:
        note += f" Penanda kerabat pada CSV bacaan: {', '.join(kin)} (tanpa sisi kerabat)."
    return {"holder_id": spec["holder_id"], "holder_kind": "NAMED_UNBOUND", "identity_status": "UNRESOLVED", "note": note,
            "period": str(spec["year"]), "place_hint": HINT[spec["negeri"]], "polity": POLITY[spec["negeri"]],
            "source_form": spec["source_form"], "title_line_id": None,
            "evidence": [{"quote": r["quote"], "locator": {"file": r["file"], "line_start": int(r["line_start"]), "line_end": int(r["line_end"]), "volume": _volume(r["file"])}} for r in rs]}


def apply(raw):
    seed = json.loads(raw)
    rows = {r["id"]: r for r in csv.DictReader(open(CSV, newline="", encoding="utf-8"))}
    mine = {spec["holder_id"] for spec in HOLDERS}
    seed["holders"] = [h for h in seed["holders"] if h["holder_id"] not in mine]  # bangun ulang entri milik modul ini
    for spec in HOLDERS:
        seed["holders"].append(_entry(spec, rows))
    seed["holders"].sort(key=lambda h: h["holder_id"])
    return S.canonical_dumps(seed)


if __name__ == "__main__":
    raw = SEED.read_text(encoding="utf-8")
    out = apply(raw)
    if out != raw:
        SEED.write_text(out, encoding="utf-8")
    print("holders:", len(json.loads(out)["holders"]))
