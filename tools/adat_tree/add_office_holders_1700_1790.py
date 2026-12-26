"""Pemegang jabatan KOLEKTIF 1700-1790 di benih, dari lapisan turunan office_statements_1700_1790.csv dan place_attributions_1700_1790.csv (algoritma office_place.py).
Satu pemegang = satu (kelas jabatan, tempat kedudukan, tahun); ia BUKAN satu orang. Syarat: kedudukan (SEAT) berkeyakinan tinggi atau sedang, bukan baris kerabat, dan hanya kelas
penghulu (ponglou), regent, mantri (semua tempat) serta panglima dan bendahara (hanya Padang). Radja (sebutan menurut tempat), sultan/keyser, hoofd, raadslid, utusan, dan jabatan lain tidak
dijadikan pemegang di sini. Tanpa sisi kerabat, tanpa penyatuan. Garis gelar baru: PENGHULU_PONGLOU dan MANTRI (lokal), REGENT (eksonim VOC L1; kandidat padanan penghulu menurut
glosa sumber 'ponglous ofte mederegenten', bukan penyatuan). Idempoten: python3 -B tools/adat_tree/add_office_holders_1700_1790.py"""
import collections, csv, json, re, sys, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402
from adat_tree.add_ranji_1700_1790 import locate  # noqa: E402

AT = ROOT / "data/research/adat_tree"
SEED = AT / "adat_tree_seed.json"
MARK = "Jabatan kolektif 1700-1790 (office_statements)"
TITLE = {"PENGHULU": "TITLE:PENGHULU_PONGLOU", "REGENT": "TITLE:REGENT", "MANTRI": "TITLE:MANTRI", "PANGLIMA": "TITLE:PANGLIMA_RADJA_PADANG", "BENDAHARA": "TITLE:BENDAHARA"}
LABEL = {"PENGHULU": "penghulu (ponglou)", "REGENT": "regent", "MANTRI": "mantri", "PANGLIMA": "panglima", "BENDAHARA": "datu bendahara"}
PLACE_CLEAN = {
    "Vlakan": "Ulakan",
    "Ulaka": "Ulakan",
    "Oulaccan": "Ulakan",
    "Natter": "Natal",
    "Ayerbangis": "Air Bangis",
    "Ayor Bangis": "Air Bangis",
    "Chincol": "Singkil (Chincol)",
    "Ticou": "Tiku",
    "Troussang": "Tarusan",
    "Tello": "Kubuang Tigo Baleh (Tello)",
    "Salida": "Sillida",
    "Cottatenga": "Cottatenga",
    "Sicarbou": "Sicarbou",
    "Sikilang": "Sikilang",
    "Goegoe": "Goegoe",
    "Larago": "Larago",
    "Mangopo": "Mangopo",
}
POLITY = {"PLACE:PADANG": "PADANG", "PLACE:INDRAPURA": "INDRAPURA", "PLACE:MINANGKABAU": "MINANGKABAU", "PLACE:SILLIDA": "BANDAR_X", "PLACE:BANDAR_X": "BANDAR_X", "PLACE:BAYANG": "BAYANG"}
NEW_TITLE_LINES = [
    {"title_line_id": "TITLE:PENGHULU_PONGLOU", "label": "Penghulu / Ponglou / Panghulu (jabatan kolektif)", "layer": "LOCAL_GELAR", "multi_polity": True, "holder_model": "UNKNOWN_SUCCESSIVE_HOLDERS",
     "individual_identity_claimed": False, "source_forms": ["ponglous", "ponglou", "pounglous", "poungoulous", "penghulus", "panghulus", "panghoulous", "pongoulous"],
     "note": "Jabatan kolektif 1700-1790: satu pemegang pada benih mewakili satu pernyataan jabatan (kelas, tempat, tahun), BUKAN satu orang. Ejaan Belanda atas penghulu Melayu; kedudukan menurut algoritma atribusi lokasi."},
    {"title_line_id": "TITLE:MANTRI", "label": "Mantri / Mantris (jabatan kolektif)", "layer": "LOCAL_GELAR", "multi_polity": True, "holder_model": "UNKNOWN_SUCCESSIVE_HOLDERS",
     "individual_identity_claimed": False, "source_forms": ["mantris", "mantrijs", "mentries", "mantries"],
     "note": "Jabatan kolektif 1700-1790: satu pemegang pada benih mewakili satu pernyataan jabatan, BUKAN satu orang."},
    {"title_line_id": "TITLE:REGENT", "label": "Regent / Hoofdregent / Mederegent (istilah VOC)", "layer": "L1_VOC_EXONYM", "multi_polity": True, "holder_model": "UNKNOWN_SUCCESSIVE_HOLDERS",
     "individual_identity_claimed": False, "exonym_candidate_of": ["TITLE:PENGHULU_PONGLOU"], "source_forms": ["regent", "regenten", "hoofdregent", "mederegenten"],
     "note": "Istilah VOC (L1), tidak diasumsikan resmi atau adat. Sumber sendiri menyamakan 'ponglous ofte mederegenten' (padang_offices_1698_1715.csv PO016, PO035); itu dicatat sebagai kandidat padanan, bukan penyatuan. Jabatan kolektif: satu pemegang = satu pernyataan, BUKAN satu orang."},
]


def _csv(n):
    with open(AT / n, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _ascii(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Z0-9]+", "_", s.upper()).strip("_") or "X"


def _volume(f):
    m = re.search(r"GeneraleMissiven_(\d+)\.md$", f)
    if m:
        return f"GM{int(m.group(1)):02d}"
    m = re.search(r"/(CD\d)\.md$", f)
    return m.group(1) if m else re.search(r"/(DR[\d-]+)\.md$", f).group(1)


def build_specs():
    pa = collections.defaultdict(list)
    for a in _csv("place_attributions_1700_1790.csv"):
        pa[(a["source_csv"], a["row_id"])].append(a)
    groups, rows = collections.defaultdict(list), {}
    for o in _csv("office_statements_1700_1790.csv"):
        if o["relative"] == "YA" or o["unclassified"] == "YA":
            continue
        cls = o["classes"].split("|"); cnt = o["counts"].split("|")
        for a in pa[(o["source_csv"], o["row_id"])]:
            if a["scope"] != "SEAT" or a["confidence"] not in ("HIGH", "MEDIUM"):
                continue
            for i, c in enumerate(cls):
                if c not in TITLE or not (c in ("PENGHULU", "REGENT", "MANTRI") or a["place_id"] == "PLACE:PADANG"):
                    continue
                groups[(c, a["place_id"], o["year"])].append({"o": o, "place": a["place"], "conf": a["confidence"], "count": cnt[i] if i < len(cnt) else ""})
    specs = []
    for (c, pid, year), items in sorted(groups.items(), key=lambda kv: (kv[0][2], kv[0][0], kv[0][1])):
        items.sort(key=lambda x: x["o"]["id"])
        seen, uniq = set(), []
        for it in items:
            if it["o"]["id"] not in seen:
                seen.add(it["o"]["id"]); uniq.append(it)
        pkey = pid.split(":", 1)[1] if pid.startswith("PLACE:") else pid.split(":", 1)[1]
        specs.append({"holder_id": f"H:KOLEKTIF_{c}_{_ascii(pkey)}_{year}", "cls": c, "place_id": pid, "year": year, "place": uniq[0]["place"],
                      "statements": [u["o"]["id"] for u in uniq], "rows": [u["o"] for u in uniq], "items": uniq})
    return specs


def _entry(spec):
    items = spec["items"]; c = spec["cls"]
    counts = [it["count"] or "jumlah tidak tertulis" for it in items]
    confs = sorted({it["conf"] for it in items})
    place_clean = PLACE_CLEAN.get(spec["place"], spec["place"])
    raw_role = spec["rows"][0]["role_as_written"]
    num_counts = [it["count"] for it in items if (it["count"] or "").isdigit()]
    count_prefix = f"{num_counts[0]} " if len(set(num_counts)) == 1 else ""
    clean_sf = f"{count_prefix}{LABEL[c]} {place_clean} (kolektif)"
    note = (f"{MARK}. Jabatan kolektif, bukan satu orang: {LABEL[c]} di {place_clean} pada {spec['year']}; jumlah tertulis per pernyataan: {', '.join(counts)}. "
            f"Frasa tertulis pada CSV: {raw_role}. "
            f"Pernyataan sumber: {', '.join(spec['statements'])}. Kedudukan (tempat) ditentukan algoritma atribusi lokasi (office_place.py; keyakinan {'/'.join(x.lower() for x in confs)}; "
            "terhadap anotasi independen kedudukan sekitar 76 sampai 79%), bukan pernyataan peneliti. source_form adalah ringkasan peneliti (bukan teks sumber). "
            "Tidak ditautkan dengan pemegang lain, tempat lain, atau tahun lain.")
    if c == "REGENT":
        note += " 'Regent' adalah istilah VOC (L1), tidak diasumsikan resmi atau adat."
    if any(r["status"] == "CATATAN_EDITOR" for r in spec["rows"]):
        note += " Termasuk catatan editor GM atau CD (bukan pernyataan sumber VOC)."
    ev = []
    for r in spec["rows"]:
        a, b, q = locate({"id": r["id"], "file": r["file"], "quote": r["quote"], "line_start": r["line_start"], "line_end": r["line_end"]})
        ev.append({"quote": q, "locator": {"file": r["file"], "line_start": a, "line_end": b, "volume": _volume(r["file"])}})
    pid = spec["place_id"]
    return {"holder_id": spec["holder_id"], "holder_kind": "TITLED_AT_TIME", "identity_status": "UNRESOLVED", "note": note, "period": spec["year"], "place_hint": place_clean,
            "polity": POLITY.get(pid, "OTHER"), "source_form": clean_sf, "title_line_id": TITLE[c], "evidence": ev}


def apply(raw):
    seed = json.loads(raw)
    have = {t["title_line_id"] for t in seed["title_lines"]}
    for t in NEW_TITLE_LINES:
        if t["title_line_id"] not in have:
            seed["title_lines"].append(dict(t))
    seed["title_lines"].sort(key=lambda t: t["title_line_id"])
    specs = build_specs()
    taken = {h["holder_id"] for h in seed["holders"] if not (h.get("note") or "").startswith(MARK)}
    mine = {s["holder_id"] for s in specs}
    assert not (mine & taken), f"id bentrok: {mine & taken}"
    seed["holders"] = [h for h in seed["holders"] if h["holder_id"] in taken]
    seed["holders"].extend(_entry(s) for s in specs)
    seed["holders"].sort(key=lambda h: h["holder_id"])
    return S.canonical_dumps(seed)


if __name__ == "__main__":
    raw = SEED.read_text(encoding="utf-8")
    out = apply(raw)
    if out != raw:
        SEED.write_text(out, encoding="utf-8")
    print("holders:", len(json.loads(out)["holders"]), "| title_lines:", len(json.loads(out)["title_lines"]))
