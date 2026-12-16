"""Menambah pemegang Padang 1700-1715 ke benih dari bacaan yang sudah ada (data/research/adat_tree/padang_offices_1698_1715.csv).
Pemetaan EKSPLISIT per baris (bukan aturan otomatis) agar dapat diperiksa peneliti. Satu pemegang = satu bentuk nama pada satu tahun;
tidak ada penyatuan lintas tahun, lintas ejaan, atau lintas dokumen; tidak ada sisi kerabat baru. Idempoten: python3 -B tools/adat_tree/add_padang_1700_1715.py
Aturan: kandidat (kandidaat, ingedrongen, voorgesteld) dan peran yang bukan jabatan panglima atau datou bandhara -> NAMED_UNBOUND (tanpa garis gelar)."""
import csv, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402
SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
CSV = ROOT / "data/research/adat_tree/padang_offices_1698_1715.csv"
PR, BD, NS = "TITLE:PANGLIMA_RADJA_PADANG", "TITLE:BENDAHARA", "TITLE:RADJA_NANGSATTI"
T, U = "TITLED_AT_TIME", "NAMED_UNBOUND"


def _h(hid, kind, title, form, year, rows):
    return {"holder_id": hid, "kind": kind, "title_line_id": title, "source_form": form, "year": year, "rows": rows}


HOLDERS = [
    # --- panglima (jabatan tertulis sebagai pemegang atau bekas pemegang) ---
    _h("H:RADJA_ALAM_PADANG_1705", T, PR, "Radja Alam", 1705, ["PO020", "PO022", "PO037"]),
    _h("H:MARAH_LAUT_PADANG_1705", T, PR, "Marah Laut", 1705, ["PO033"]),
    _h("H:MAHARA_LAUWT_PADANG_1705", T, PR, "Mahara Lauwt", 1705, ["PO025"]),
    _h("H:MARA_LAOUT_PADANG_1705", T, PR, "Mara Laout", 1705, ["PO096", "PO098", "PO099"]),
    _h("H:MARAH_LAUT_PADANG_1706", T, PR, "Marah Laut", 1706, ["PO041"]),
    _h("H:RADJA_ALAM_PADANG_1706", T, PR, "Radja Alam", 1706, ["PO043"]),
    _h("H:RADJA_ALAM_PADANG_1709", T, PR, "radja Alam", 1709, ["PO049"]),
    _h("H:MARALAUT_PADANG_1711", T, PR, "Maralaut", 1711, ["PO055"]),
    _h("H:MAHARADJA_LAUT_PADANG_1711", T, PR, "Maharadja Laut", 1711, ["PO063"]),
    _h("H:RADJA_MOARA_LAOUWT_PADANG_1712", T, PR, "Radja Moara Laouwt", 1712, ["PO068"]),
    _h("H:RADJA_MOARA_LAOUT_PADANG_1712", T, PR, "Radja Moara Laout", 1712, ["PO070"]),
    _h("H:MOARA_LAOUT_PADANG_1712", T, PR, "Moara-laout", 1712, ["PO101"]),
    # --- datou bandhara ---
    _h("H:RADJA_DARAD_BENDAHARA_PADANG_1706", T, BD, "Radja Darad", 1706, ["PO045"]),
    # --- nama tanpa garis gelar (kandidat, penghulu/ponglou, utusan, instrumen) ---
    _h("H:RADJA_IBRAHIM_PADANG_1701", U, None, "Radja Ibrahim", 1701, ["PO008"]),
    _h("H:RADJA_EBRAHIM_PADANG_1702", U, None, "Radja Ebrahim ofte panglima Ticou", 1702, ["PO010"]),
    _h("H:MAHARADJA_INDRA_PADANG_1702", U, None, "Maharadja Indra", 1702, ["PO011"]),
    _h("H:MAHARADJA_INDRA_PADANG_1703", U, None, "Maharadja Indra", 1703, ["PO012"]),
    _h("H:MAHARADJA_INDRA_PADANG_1705", U, None, "Maharadja Indra", 1705, ["PO024"]),
    _h("H:MAHARADJA_INDRA_PADANG_1711", U, None, "Maharadja Indra", 1711, ["PO051"]),
    _h("H:RADJA_DARAT_PADANG_1705", U, None, "Radja Darat", 1705, ["PO023", "PO032"]),
    _h("H:MAHARADJA_LEUI_PADANG_1705", U, None, "Maharadja LeUi", 1705, ["PO026"]),
    _h("H:RADJA_BUDJANG_PADANG_1705", U, None, "Radja Budjang", 1705, ["PO027"]),
    _h("H:RADJA_MANORSSA_PADANG_1705", U, None, "Radja Manorssa", 1705, ["PO028"]),
    _h("H:NACHODA_LELA_PADANG_1705", U, None, "Nachoda Lela", 1705, ["PO029"]),
    _h("H:PONGLOU_MOARA_PADANG_1705", U, None, "Ponglou Moara", 1705, ["PO030"]),
    _h("H:RADJA_NANGSATTY_PADANG_1705", T, NS, "Radja Nangsatty", 1705, ["PO031"]),
    _h("H:RADJA_MANSUR_PADANG_1705", U, None, "Radja Mansur", 1705, ["PO034"]),
    _h("H:RADJA_BESAAR_PADANG_1706", U, None, "Radja Besaar", 1706, ["PO039"]),
    _h("H:MAHARADJA_HESAR_PADANG_1706", U, None, "Maharadja Hesar", 1706, ["PO040"]),
    _h("H:RADJA_BOUMY_PADANG_1711", U, None, "Radja Boumy", 1711, ["PO053"]),
    _h("H:RADJA_JAMBY_PADANG_1711", U, None, "Radja Jamby", 1711, ["PO054"]),
    _h("H:MAHARADJA_BASAAR_PADANG_1711", U, None, "Maharadja Basaar", 1711, ["PO058"]),
    _h("H:RADJA_MANNINGTAN_PADANG_1711", U, None, "Radja Manningtan", 1711, ["PO059"]),
    _h("H:ABDUL_CARIM_PADANG_1711", U, None, "Abdul Carim", 1711, ["PO060"]),
    _h("H:RADJA_INDRABOUMY_PADANG_1711", U, None, "Radja Indraboumy", 1711, ["PO061"]),
    _h("H:DATOU_MAHARADJA_PADANG_1711", U, None, "Datou Maharadja", 1711, ["PO062"]),
]


def _volume(f):
    return "GM06" if "GeneraleMissiven_6" in f else "CD4"


def _entry(spec, rows):
    rs = [rows[r] for r in spec["rows"]]
    roles = "; ".join(f'{r["id"]}: {r["role_as_written"]}' for r in rs)
    kin = sorted({r["kin_statement"] for r in rs if r["kin_statement"] not in ("TIDAK_ADA", "")})
    note = f"Bacaan padang_offices_1698_1715.csv ({roles}). Pemegang atau nama pada waktu itu menurut ejaan yang tertulis; tidak ditautkan dengan pemegang lain, ejaan lain, atau tahun lain."
    if any(r["status"] == "CATATAN_EDITOR" for r in rs):
        note += " Termasuk catatan editor GM atau CD (bukan pernyataan sumber VOC)."
    if kin:
        note += f" Penanda kerabat pada CSV bacaan: {', '.join(kin)} (tanpa sisi kerabat)."
    if spec["kind"] == U and any("kandidaat" in r["role_as_written"] for r in rs):
        note += " Disebut sebagai kandidat; tidak tertulis sebagai pemegang jabatan."
    e = {"holder_id": spec["holder_id"], "holder_kind": spec["kind"], "identity_status": "UNRESOLVED", "note": note,
         "period": str(spec["year"]), "place_hint": "Padang", "polity": "PADANG", "source_form": spec["source_form"],
         "title_line_id": spec["title_line_id"],
         "evidence": [{"quote": r["quote"], "locator": {"file": r["file"], "line_start": int(r["line_start"]), "line_end": int(r["line_end"]), "volume": _volume(r["file"])}} for r in rs]}
    if spec["kind"] == U:
        e["title_line_id"] = None
    return e


def apply(raw):
    seed = json.loads(raw)
    rows = {r["id"]: r for r in csv.DictReader(open(CSV, newline="", encoding="utf-8"))}
    by_id = {h["holder_id"]: h for h in seed["holders"]}
    for spec in HOLDERS:
        entry = _entry(spec, rows)
        if spec["holder_id"] not in by_id:
            seed["holders"].append(entry)
        elif (by_id[spec["holder_id"]].get("holder_kind"), by_id[spec["holder_id"]].get("title_line_id")) != (entry["holder_kind"], entry["title_line_id"]):
            by_id[spec["holder_id"]]["holder_kind"] = entry["holder_kind"]
            by_id[spec["holder_id"]]["title_line_id"] = entry["title_line_id"]
    seed["holders"].sort(key=lambda h: h["holder_id"])
    return S.canonical_dumps(seed)


if __name__ == "__main__":
    raw = SEED.read_text(encoding="utf-8")
    out = apply(raw)
    if out != raw:
        SEED.write_text(out, encoding="utf-8")
    print("holders:", len(json.loads(out)["holders"]))
