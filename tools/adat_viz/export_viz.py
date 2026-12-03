"""Ekspor data untuk prototipe visualisasi pohon adat (three.js).

Membaca benih terlacak `data/research/adat_tree/adat_tree_seed.json`, memvalidasinya, lalu menulis
`tools/adat_viz/data/viz_data.json` dengan tata letak deterministik:
  - waktu = sumbu vertikal (y), satu satuan per tahun dari YEAR_MIN;
  - garis gelar = kolom; dikelompokkan per GROUPS (pengelompokan tata letak, BUKAN klaim historis);
  - lapisan eksonim VOC (L1) berada di bidang z terpisah dari gelar lokal;
  - pemegang tanpa garis gelar ditambatkan dekat pemegang yang terhubung dengannya.
Tidak ada identitas yang dikonfirmasi; ekspor hanya menyalin bukti dari benih.

Pemakaian: python3 -B tools/adat_viz/export_viz.py   (menulis berkas data di atas)
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
CLAIMS = ROOT / "data/research/adat_tree/secondary_claims.json"
ROSTER = ROOT / "data/research/adat_tree/roster_attestations.csv"
OUT = ROOT / "tools/adat_viz/data/viz_data.json"
YEAR_MIN, YEAR_MAX = 1625, 1720
Z_ATTEST = 3.0
Z_LOCAL, Z_EXONYM = 0.0, -8.0
COL_GAP, GROUP_GAP = 4.0, 6.0
NOTICE = ("Pohon adat kandidat dari sumber VOC. Garis gelar bukan orang; pemegang adalah atestasi pada satu waktu. "
          "Tautan 'mungkin sama' dan alias bukan identitas; tidak ada identitas yang dikonfirmasi. "
          "Istilah kerabat Belanda adalah lapisan sumber, bukan silsilah adat terkonfirmasi.")
# Pengelompokan tata letak (wilayah atestasi utama). Garis gelar baru WAJIB ditambahkan di sini (dijaga tes).
GROUPS = [
    ("MINANGKABAU", "Minangkabau (pedalaman)", ["TITLE:ACHMET_CHIA_MINANGKABAU", "TITLE:KEYSER_MINANCABO", "TITLE:CONINCK_MINANCABO"]),
    ("LINTAS", "Rumus dan garis lintas tempat", ["TITLE:JANG_DE_PERTUAN", "TITLE:POETY"]),
    ("INDRAPURA", "Indrapura", ["TITLE:RADJA_MALAFARCHA", "TITLE:RADJA_MANSOR_CHIA", "TITLE:RADJA_BESAER",
                                 "TITLE:KONINCQ_VAN_INDRAPOERA", "TITLE:KEYSER_INDRAPOERA"]),
    ("PAINAN", "Painan dan Sillida (Banda X)", ["TITLE:SAMPORNA", "TITLE:RADJA_PANJANG", "TITLE:RADJA_CARBOU"]),
    ("PADANG_UTARA", "Padang, Priaman, Tiku, Barus", []),
    ("PESISIR_LAIN", "Pesisir lain / tempat tak tentu", []),
]
# Pemetaan tempat atestasi roster ke kelompok tata letak (pola ejaan sumber; urutan penting).
PLACE_GROUPS = [
    ("INDRAPURA", r"indra|indera|majut|menjut|manjut|batan?g?\s*-?capas|bantaen|ajer\s*hadj|ayer\s*haji"),
    ("PAINAN", r"pa[iy]n[ae]n|pienen|pynang|pynen|peynang|paijnang|pajenan|payenang|sill?ida|selida|salida|bunga|bong[ae]|banda|songy|sungai\s*pagu|pagou|ba[yj]ang|tarus|troes|trous|chinco|sinco"),
    ("PADANG_UTARA", r"padang|cott?a\s*-?t[ae]ng|cotat|koto|pauw|pauh|pr[iy]?aman|pariaman|ti[ck]+o|tiku|ticou|calip|galiff|pasaman|baros|barus|sinckel|singkel|bangis"),
]


def _norm(s):
    return re.sub(r"[\W_]+", "", (s or "").lower())


def _period(p):
    a, b = S.period_range(p)
    return [a, b]


def _corpus(loc):
    v = loc.get("volume", "")
    return "DR" if v.startswith("DR") else "CD" if v.startswith("CD") else "GM" if v.startswith("GM") else "?"


def _ev(e):
    loc = dict(e["locator"])
    loc["corpus"] = _corpus(loc)
    return {"quote": e["quote"], "locator": loc}


def build(seed_path=SEED):
    raw = Path(seed_path).read_bytes()
    seed = json.loads(raw.decode("utf-8"))
    errs = S.validate(seed)
    if errs:
        raise ValueError("benih tidak valid: " + "; ".join(errs[:5]))
    tl_src = {t["title_line_id"]: t for t in seed["title_lines"]}
    group_of = {tid: gid for gid, _, tids in GROUPS for tid in tids}
    missing = sorted(set(tl_src) - set(group_of))
    if missing:
        raise ValueError(f"garis gelar tanpa kelompok tata letak: {missing}")

    # kolom: lokal dan eksonim pada bidang z berbeda, x berurutan per kelompok
    groups, title_lines, x = [], [], 0.0
    for gid, label, tids in GROUPS:
        gx0 = x
        local = [t for t in tids if t in tl_src and tl_src[t]["layer"] == "LOCAL_GELAR"]
        exo = [t for t in tids if t in tl_src and tl_src[t]["layer"] != "LOCAL_GELAR"]
        width = max(len(local), len(exo), 1)
        for row, z in ((local, Z_LOCAL), (exo, Z_EXONYM)):
            for i, tid in enumerate(row):
                t = tl_src[tid]
                title_lines.append({
                    "id": tid, "label": t["label"], "layer": t["layer"], "group": gid,
                    "x": round(gx0 + i * COL_GAP, 3), "z": z, "source_forms": t["source_forms"],
                    "note": t.get("note"), "exonym_of": t.get("exonym_of"),
                    "exonym_candidate_of": t.get("exonym_candidate_of", []),
                    "holder_model": t["holder_model"], "researcher_gloss": t.get("researcher_gloss")})
        groups.append({"id": gid, "label": label, "x_start": gx0, "x_end": round(gx0 + (width - 1) * COL_GAP, 3)})
        x = gx0 + (width - 1) * COL_GAP + COL_GAP + GROUP_GAP
    tl = {t["id"]: t for t in title_lines}

    def y_of(period):
        return round((period[0] + period[1]) / 2 - YEAR_MIN, 3)

    holders, pos = [], {}
    for h in sorted(seed["holders"], key=lambda h: h["holder_id"]):
        per = _period(h["period"])
        rec = {"id": h["holder_id"], "label": h["source_form"], "kind": h["holder_kind"], "title_line_id": h.get("title_line_id"),
               "period": per, "y": y_of(per), "place_hint": h.get("place_hint"), "identity_status": h["identity_status"],
               "note": h.get("note"), "evidence": [_ev(e) for e in h.get("evidence", [])]}
        if rec["title_line_id"]:
            col = tl[rec["title_line_id"]]
            rec["x"], rec["z"] = col["x"], col["z"]
        holders.append(rec)
    hmap = {h["id"]: h for h in holders}

    # pemegang tanpa garis gelar: tambatkan pada pemegang bergelar yang terhubung (sisi kerabat atau tautan), geser deterministik
    neigh = {}
    for k in seed["kin_edges"]:
        neigh.setdefault(k["from_id"], []).append(k["to_id"]); neigh.setdefault(k["to_id"], []).append(k["from_id"])
    for lk in seed.get("holder_links", []):
        neigh.setdefault(lk["a"], []).append(lk["b"]); neigh.setdefault(lk["b"], []).append(lk["a"])
    used = {}
    pending = [h for h in holders if "x" not in h]
    for _ in range(4):  # beberapa putaran: tambatan bisa berantai
        for h in pending:
            if "x" in h:
                continue
            anchor = next((hmap[n] for n in sorted(neigh.get(h["id"], [])) if n in hmap and "x" in hmap[n]), None)
            if anchor:
                i = used.get(anchor["id"], 0) + 1; used[anchor["id"]] = i
                h["x"], h["z"], h["anchor"] = round(anchor["x"] + 1.2 * ((i + 1) // 2) * (1 if i % 2 else -1), 3), round(anchor["z"] + 1.5, 3), anchor["id"]
    orphan_x = x
    orphans = sorted((h for h in holders if "x" not in h), key=lambda h: h["id"])
    for i, h in enumerate(orphans):
        h["x"], h["z"], h["anchor"] = round(orphan_x + i * 1.2, 3), Z_LOCAL + 1.5, None
    if orphans:
        groups.append({"id": "TANPA_GARIS", "label": "Nama tanpa garis gelar (tidak tertambat)", "x_start": orphan_x,
                       "x_end": round(orphan_x + (len(orphans) - 1) * 1.2, 3)})
    # pastikan posisi unik (pemegang pada kolom dan tahun yang sama)
    seen = {}
    for h in holders:
        key = (h["x"], h["y"], h["z"])
        if key in seen:
            seen[key] += 1
            h["z"] = round(h["z"] + 0.6 * seen[key], 3)
        else:
            seen[key] = 0

    edges = []
    for k in sorted(seed["kin_edges"], key=lambda k: k["edge_id"]):
        edges.append({"id": k["edge_id"], "type": "KIN", "from": k["from_id"], "to": k["to_id"], "relation_type": k["relation_type"],
                      "kin_term": k["kin_term_source"], "confidence": k["confidence"], "caveat": k.get("interpretation_caveat"),
                      "quote": k["quote"], "locator": dict(k["locator"], corpus=_corpus(k["locator"]))})
    for a in sorted(seed["alias_statements"], key=lambda a: a["alias_id"]):
        own = hmap[a["holder_id"]]["title_line_id"]
        for t in title_lines:
            if t["id"] == own:
                continue
            forms = [_norm(f) for f in t["source_forms"]]
            if any(_norm(af) and any(f and (f == _norm(af) or f in _norm(af)) for f in forms) for af in a["alias_forms"]):
                edges.append({"id": f"{a['alias_id']}->{t['id']}", "type": "ALIAS", "from": a["holder_id"], "to": t["id"],
                              "alias_forms": a["alias_forms"], "scope": a["scope"], "note": a.get("note"),
                              "evidence": [_ev(e) for e in a.get("evidence", [])]})
    for lk in sorted(seed.get("holder_links", []), key=lambda l: l["link_id"]):
        edges.append({"id": lk["link_id"], "type": "CANDIDATE_SAME_HOLDER", "from": lk["a"], "to": lk["b"],
                      "status": lk["status"], "basis": lk.get("basis")})
    for t in title_lines:
        if t.get("exonym_of"):
            edges.append({"id": f"EXO:{t['id']}->{t['exonym_of']}", "type": "EXONYM_OF", "from": t["id"], "to": t["exonym_of"]})
        for c in t.get("exonym_candidate_of", []):
            edges.append({"id": f"EXOC:{t['id']}->{c}", "type": "EXONYM_CANDIDATE", "from": t["id"], "to": c})

    claims = json.loads(CLAIMS.read_text(encoding="utf-8")) if CLAIMS.exists() else {"sources": {}, "claims": []}
    by_id = {}
    for c in claims["claims"]:
        for i in c["links"]:
            by_id.setdefault(i, []).append(c["claim_id"])
    secondary = {"sources": claims["sources"], "claims": claims["claims"], "by_id": {k: sorted(v) for k, v in sorted(by_id.items())}}
    attestations = []
    if ROSTER.exists():
        import csv
        with open(ROSTER, newline="", encoding="utf-8") as fh:
            rows = [r for r in csv.DictReader(fh) if r["region"] in ("WESTCOAST", "INLAND")]
        gx = {g["id"]: g for g in groups}
        slot = {}
        for r in rows:
            if r["region"] == "INLAND":
                gid = "MINANGKABAU"
            else:
                place = (r["polity_or_place"] + " " + r["actor_form_source"]).lower()
                gid = next((g for g, pat in PLACE_GROUPS if re.search(pat, place)), "PESISIR_LAIN")
            year = int(r["year"]); k = slot.get((gid, year), 0); slot[(gid, year)] = k + 1
            g = gx[gid]
            attestations.append({
                "id": r["roster_id"], "year": year, "y": year - YEAR_MIN, "group": gid,
                "x": round(g["x_start"] + (k % 6) * 0.9, 3), "z": round(Z_ATTEST + (k // 6) * 0.8, 3),
                "place": r["polity_or_place"], "region": r["region"], "actor": r["actor_form_source"], "title": r["title_form_source"],
                "layer": r["layer"], "role": r["role"], "voice": r["voice"], "relation_phrase": r["relation_phrase"],
                "quote": r["quote"], "notes": r["notes"][:300],
                "locator": {"corpus": "DR", "volume": r["volume"], "line_start": int(r["line_start"]), "line_end": int(r["line_end"])}})
    years = [p for h in holders for p in h["period"]]
    return {
        "schema": "adat_viz/1",
        "generated_from": {"seed": str(SEED.relative_to(ROOT)), "seed_sha256": hashlib.sha256(raw).hexdigest()},
        "notice": NOTICE,
        "years": {"min": YEAR_MIN, "max": YEAR_MAX, "attested_min": min(years), "attested_max": max(years)},
        "layout": {"unit_per_year": 1, "z_local": Z_LOCAL, "z_exonym": Z_EXONYM, "z_attest": Z_ATTEST},
        "groups": groups, "title_lines": title_lines, "holders": holders, "edges": edges, "secondary": secondary,
        "attestations": attestations,
        "place_notes": [{"id": p["place_note_id"], "source_form": p["source_form"], "gloss": p["gloss"], "status": p["gloss_status"]}
                        for p in sorted(seed["place_notes"], key=lambda p: p["place_note_id"])],
    }


def dumps(v):
    return json.dumps(v, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(dumps(build()), encoding="utf-8")
    print("wrote", OUT.relative_to(ROOT))
