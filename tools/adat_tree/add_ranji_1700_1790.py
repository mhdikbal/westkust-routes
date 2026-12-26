"""Menambah pemegang 1700-1790 ke benih dari data/research/adat_tree/ranji_1700_1790_statements.csv (bacaan Tugas 37).
Aturan pengelompokan KETAT: satu pemegang = satu ejaan persis + satu tahun + satu polity + satu tempat tertulis pertama. Tidak ada penyatuan lintas
tahun, ejaan, atau dokumen; tidak ada sisi kerabat baru. Hanya baris bernama dengan tahun jelas. Baris yang kolom namanya memuat DAFTAR beberapa nama
(tanda ';') DILEWATI (SKIPPED_LISTS): memecahnya menjadi pemegang individu adalah tafsir. Jabatan bergelar hanya panglima Padang (PANGLIMA_ROWS);
semua lain NAMED_UNBOUND. Idempoten: python3 -B tools/adat_tree/add_ranji_1700_1790.py"""
import csv, json, re, sys, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
CSV = ROOT / "data/research/adat_tree/ranji_1700_1790_statements.csv"
PANGLIMA_ROWS = {"RS099", "RS112", "RS117", "RS125"}  # "Padangsen panglima (radja)" tertulis sebagai pemegang pada tahun itu
SKIPPED_LISTS = ["RS003", "RS007", "RS017", "RS020", "RS022", "RS023", "RS025", "RS028", "RS032", "RS036", "RS039",
                 "RS042", "RS052", "RS060", "RS061", "RS092", "RS097"]
CLEAN_PLACE_HINT = {
    "fndrapura": "Indrapura",
    "ïndrapura": "Indrapura",
    "Indrapoura": "Indrapura",
    "Airha(^i": "Air Haji",
    "Paeuw": "Pauw",
    "Pauw": "Pauh",
    "Oulacca": "Oulacka",
    "Menangkabau": "Minangkabau",
    "Manangcaboe": "Minangkabau",
    "Maningcabou": "Minangkabau",
    "Minangcaboe": "Minangkabau",
}
# Penyatuan varian ejaan/kapitalisasi/OCR HANYA dalam tahun, tempat/polity, dan konteks episode yang sama (TIDAK pernah lintas tahun).
SAME_YEAR_CANONICAL_FORM = {
    ("1707", "radja-Baros"): "Radja-Baros",
    ("1707", "Minuassa"): "Radja Minuassa",
    ("1707", "Radja Putih"): "Radja Pouty",
    ("1713", "radjaGagarAlam"): "Radja Gagaralam",
    ("1714", "Racija Gagaraiam"): "Radja Gagar Alam",
    ("1714", "Berbangsa Diradja"): "Berbangsa di Radja",
    ("1714", "Marah Laut"): "Moara Laout",
    ("1714", "Radja Djouhan Palawan Alam"): "Radja Djouhan Pahalawan Alam",
    ("1716", "Radja Itam [hij]"): "Radja Itam",
    ("1717", "Radja Pasisir Barat"): "Radja Pasisser",
    ("1755", "radja Lingang"): "Radja Lingang",
    ("1755", "radja Lingangh"): "Radja Lingang",
    ("1755", "radja I.ingang"): "Radja Lingang",
}
_MINANG = re.compile(r"^(men|man|min)[a-z]*(cab|kab)", re.I)
_INDRA = re.compile(r"^[^a-z]?[ifn]?[^a-z]?n?drap[ou]", re.I)


def place_first(p):
    p = (p or "").strip()
    if not p or p == "TIDAK_ADA":
        return None
    raw = p.split(";")[0].strip() or None
    return CLEAN_PLACE_HINT.get(raw, raw) if raw else None


def canonical_form_of(year, form):
    return SAME_YEAR_CANONICAL_FORM.get((str(year), form), form)


def polity_of(place):
    f = place_first(place)
    if f is None:
        return "OTHER"
    if re.match(r"^padang", f, re.I):
        return "PADANG"
    if re.search(r"ndrap[ou]", f[:8], re.I):
        return "INDRAPURA"
    if _MINANG.match(f):
        return "MINANGKABAU"
    return "OTHER"


def volume_of(v):
    m = re.match(r"^GeneraleMissiven_(\d+)$", v)
    return f"GM{int(m.group(1)):02d}" if m else v


def _ascii(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Z0-9]+", "_", s.upper()).strip("_") or "X"


MARK = "Bacaan ranji_1700_1790_statements.csv"


def taken_ids(seed):
    """id pemegang yang BUKAN milik modul ini (tidak boleh ditimpa)."""
    return {h["holder_id"] for h in seed["holders"] if not (h.get("note") or "").startswith(MARK)}


_CORPUS = {}


def _norm(s):
    return re.sub(r"\s+", "", s).replace("\u00ad", "").lower()


def locate(r, pad=10):
    """Rentang baris minimal (a, b) dan teks kutipan persis dari korpus. Kutipan CSV mengabaikan spasi dan soft-hyphen; benih menuntut
    kutipan yang ada apa adanya (modulo spasi dan huruf besar) pada lokatornya, jadi teks diambil dari korpus pada rentang yang memuatnya."""
    L = _CORPUS.setdefault(r["file"], (ROOT / r["file"]).read_text(encoding="utf-8").split("\n"))
    q, ls, le = _norm(r["quote"]), int(r["line_start"]), int(r["line_end"])
    lo, hi, best = max(1, ls - pad), min(len(L), le + pad), None
    for a in range(lo, hi + 1):
        acc = ""
        for b in range(a, hi + 1):
            acc += _norm(L[b - 1])
            if q in acc:
                if best is None or (b - a, abs(a - ls)) < (best[1] - best[0], abs(best[0] - ls)):
                    best = (a, b)
                break
    if best is None:
        raise ValueError(f"{r['id']}: kutipan tidak ditemukan dekat {r['file']}:{ls}-{le}")
    a, b = best
    text = "\n".join(L[a - 1:b])
    idx = [i for i, ch in enumerate(text) if not ch.isspace() and ch != "\u00ad"]
    flat = "".join(text[i].lower() for i in idx)
    s0 = flat.index(q)
    quote = re.sub(r"\s+", " ", text[idx[s0]: idx[s0 + len(q) - 1] + 1]).strip()
    assert _norm(quote) == q
    return a, b, quote


def build_specs(rows, taken=frozenset()):
    groups = {}
    for rid in sorted(rows):
        r = rows[rid]
        if r["form_as_written"] in ("TANPA_NAMA", "TIDAK_ADA") or not r["year"].isdigit() or ";" in r["form_as_written"]:
            continue
        cform = canonical_form_of(r["year"], r["form_as_written"])
        key = (cform, r["year"], polity_of(r["place_as_written"]), place_first(r["place_as_written"]))
        groups.setdefault(key, []).append(rid)
    specs, used = [], set(taken)
    for (form, year, pol, place), rids in sorted(groups.items(), key=lambda kv: (kv[0][1], kv[0][0], kv[1][0])):
        loc = pol if pol != "OTHER" else (_ascii(place) if place else "NOPLACE")
        base = f"H:{_ascii(form)}_{loc}_{year}"
        hid = base
        if hid in used:
            vol = volume_of(rows[rids[0]]["volume"])
            cand = f"{base}_{vol}"
            if cand not in used:
                hid = cand
            else:
                n = 2
                while f"{base}_{n}" in used:
                    n += 1
                hid = f"{base}_{n}"
        used.add(hid)
        titled = all(r in PANGLIMA_ROWS for r in rids)
        specs.append({"holder_id": hid, "kind": "TITLED_AT_TIME" if titled else "NAMED_UNBOUND",
                      "title_line_id": "TITLE:PANGLIMA_RADJA_PADANG" if titled else None, "source_form": form,
                      "year": int(year), "polity": pol, "place_hint": place, "rows": rids})
    return specs


def _ev(r):
    a, b, quote = locate(r)
    return {"quote": quote, "locator": {"file": r["file"], "line_start": a, "line_end": b, "volume": volume_of(r["volume"])}}


def _entry(spec, rows):
    rs = [rows[r] for r in spec["rows"]]
    roles = "; ".join(f'{r["id"]}: {r["role_as_written"]}' for r in rs)
    places = sorted({r["place_as_written"] for r in rs if r["place_as_written"] not in ("TIDAK_ADA", "")})
    kin = sorted({r["kin_statement"] for r in rs if r["kin_statement"] not in ("TIDAK_ADA", "")})
    note = (f"Bacaan ranji_1700_1790_statements.csv ({roles}). Nama pada waktu itu menurut ejaan yang tertulis; "
            "tidak ditautkan lintas tahun atau antar-individu; gelar bukan nama personal.")
    raw_forms = []
    for r in rs:
        if r["form_as_written"] not in raw_forms:
            raw_forms.append(r["form_as_written"])
    if len(raw_forms) > 1 or raw_forms[0] != spec["source_form"]:
        note += f" Varian ejaan/OCR dalam tahun & konteks yang sama: {' | '.join(raw_forms)}."
    if places:
        note += f" Tempat tertulis: {' | '.join(places)}."
    if any(r["status"] == "CATATAN_EDITOR" for r in rs):
        note += " Termasuk catatan editor GM atau CD (bukan pernyataan sumber VOC)."
    if kin:
        note += f" Penanda kerabat pada CSV bacaan: {' | '.join(kin)} (tanpa sisi kerabat)."
    return {"holder_id": spec["holder_id"], "holder_kind": spec["kind"], "identity_status": "UNRESOLVED", "note": note,
            "period": str(spec["year"]), "place_hint": spec["place_hint"], "polity": spec["polity"], "source_form": spec["source_form"],
            "title_line_id": spec["title_line_id"],
            "evidence": [_ev(r) for r in rs]}


def apply(raw):
    seed = json.loads(raw)
    rows = {r["id"]: r for r in csv.DictReader(open(CSV, newline="", encoding="utf-8"))}
    taken = taken_ids(seed)
    specs = build_specs(rows, taken)
    assert not ({s["holder_id"] for s in specs} & taken), "id bentrok dengan pemegang lain"
    seed["holders"] = [h for h in seed["holders"] if h["holder_id"] in taken]  # buang entri milik modul ini, bangun ulang
    seed["holders"].extend(_entry(s, rows) for s in specs)
    seed["holders"].sort(key=lambda h: h["holder_id"])
    return S.canonical_dumps(seed)


if __name__ == "__main__":
    raw = SEED.read_text(encoding="utf-8")
    out = apply(raw)
    if out != raw:
        SEED.write_text(out, encoding="utf-8")
    print("holders:", len(json.loads(out)["holders"]))
