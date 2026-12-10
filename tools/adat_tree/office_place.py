"""Algoritma jabatan dan atribusi lokasi untuk pernyataan sumber 1700-1790 (rencana: docs/plan-ranji-jabatan-lokasi-1700-1790.md).
Dua fungsi murni, deterministik, tanpa jaringan: classify_office(role) dan attribute_places(role, place_as_written).
Prinsip: tidak menebak; setiap keputusan membawa 'rule' (basis) dan 'confidence'; yang tidak tersurat ditandai, bukan diisi.
Lokasi berpori: SATU pernyataan boleh punya beberapa tempat dengan peran (scope) berbeda; tidak ada batas polity tertutup.
Jabatan kolektif ('regenten van Padang', '20 mantrijs') adalah jabatan, bukan orang: keluarannya satu entri jabatan dengan jumlah, bukan pemegang individu."""
import re, sys, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_viz import export_viz as X  # noqa: E402  (PLACE_DEFS = pola ejaan tempat kanonik)

NUMWORDS = {"een": 1, "twee": 2, "drie": 3, "vier": 4, "vijf": 5, "zes": 6, "zeven": 7, "acht": 8, "negen": 9, "tien": 10, "elf": 11, "twaalf": 12, "twintig": 20}
# Urutan = prioritas pola; (kelas, regex). Kelas lokal (Melayu dieja Belanda) dan eksonim VOC (L1) dipisah sesuai aturan lapisan gelar.
OFFICES = [
    ("PANGLIMA", r"(?:panglima|panglivm|panghma|pangl\.|pangliema|ponglima|pangluma|pangl[ij]ma)(?:[- ]+(?:radja|raja|muda|moeda|moedo))?"),
    ("BENDAHARA", r"datou?w?\s*bandh?ara|datu\s*bendahara|datuk\s*bandahara|radja\s*bandahara|bandhara|bendahara|datu\s*bandar"),
    ("PENGHULU", r"p[oa]ng?h?o?u?l[ou]+\w*|penghul\w*|panghoul\w*|pangoul\w*|pangoeloe\w*|poungoul\w*|pounglou\w*|pongoul\w*|ponglou\w*|penghut\w*|panghulu\w*"),
    ("MANTRI", r"mantr\w*|mentr\w*"),
    ("REGENT", r"hoofdregent\w*|mederegent\w*|regent\w*"),
    ("HOOFD", r"hoofden|hoofd\b|opperhoofd|berggroten|grooten"),
    ("RAADSLID", r"raetsheer\w*|raedsheer\w*|raetsh\w*"),
    ("RADJA", r"\bradja\b|\braja\b|racüa|racija"),
    ("SULTAN_KEYSER", r"sulthan|sultan|\bsutan\b|keyser|kaiser|koning\b|vorst|prins\b|prince|manca-?boem\w+"),
    ("UTUSAN", r"afgezond\w*|gezant\w*"),
]
RELATIVE = r"\b(weduwe|zoon|zwager|swager|neef|oom|broeder|schoonzoon|dochter)\b"
EVENTS = [("DIANGKAT", r"nieuwe?\b|verkoren|aangesteld|benoemd|bevestigd"), ("DISINGKIRKAN", r"afgezet\w*|afgevallen|verjaagd\w*|uytgeweken?|ontslagen|ontheven"),
          ("WAFAT", r"overleden|overleeden|\bdood\b"), ("KOSONG", r"vacatures?")]
ANAPHORA = r"genoemde|voornoemde|voormelde|voorsz|voorn\.|dier plaats|aldaar|gem\.|het laatste|dezelfde"
REGIONS = r"tigablas|tigabala|sapuluh|v kotta|xii kotta|vii kotta|salappan|sambilangh|tiga\s*blas"
EXTERNAL = r"atchin|atjeh|achin|aceh"
PREP = r"(?:van|te|tot|der|dier|in|uit|voor)"


def _fold(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def _count(text, start, end):
    """Jumlah yang tertulis tepat sebelum kata jabatan (angka, kata bilangan, atau 'alle')."""
    pre = text[max(0, start - 22):start]
    m = re.search(r"(\d+)\s*(?:\w+\s+)?$", pre)
    if m:
        return int(m.group(1))
    for w, n in NUMWORDS.items():
        if re.search(r"\b" + w + r"\s*(?:\w+\s+)?$", pre) or text[start - len(w):start] == w:
            return n
    return None


def classify_office(role):
    """-> {'offices': [{'class','count','plural','at'}], 'relative': bool, 'events': [...], 'unclassified': bool}"""
    t = _fold(role)
    hits = []
    for cls, rx in OFFICES:
        for m in re.finditer(rx, t):
            if any(m.start() < h[2] and m.end() > h[1] for h in hits):
                continue  # tumpang tindih dengan pola berprioritas lebih tinggi
            hits.append((cls, m.start(), m.end(), m.group(0)))
    hits.sort(key=lambda h: h[1])
    rel = re.search(RELATIVE, t)
    first = hits[0][1] if hits else None
    relative = bool(rel and (first is None or rel.start() < first))
    offices = []
    for cls, a, b, w in hits:
        plural = bool(re.search(r"(en|s|e)$", w)) and cls in ("REGENT", "PENGHULU", "MANTRI", "HOOFD", "RAADSLID") or cls == "PENGHULU" and w.endswith("us")
        n = _count(t, a, b)
        offices.append({"class": cls, "count": n if n is not None else (None if plural else 1), "plural": plural or bool(n and n > 1), "at": w})
    events = [n for n, rx in EVENTS if re.search(rx, t)]
    return {"offices": offices, "relative": relative, "events": events, "unclassified": not offices}


def canonical_place(name):
    for pid, _label, rx, *_ in X.PLACE_DEFS:
        if rx != r"$^" and re.search(rx, name, re.I):
            return pid
    return "UNMAPPED:" + re.sub(r"[^A-Z0-9]+", "_", _fold(name).upper()).strip("_")


def _cands(place_as_written):
    out = []
    for p in (place_as_written or "").split(";"):
        p = p.strip()
        if p and p != "TIDAK_ADA":
            out.append(p)
    return out


def attribute_places(role, place_as_written):
    """-> [{'place','place_id','scope','rule','confidence'}] (scope: SEAT | REGION | MENTIONED | EXTERNAL; kosong bila tidak tersurat)."""
    t = _fold(role)
    cands = _cands(place_as_written)
    for pid, _l, rx, *_ in X.PLACE_DEFS:  # tempat yang tertulis di teks jabatan tetapi tidak ada di kolom tempat
        if pid in ("PLACE:UMUM", "PLACE:LUAR", "PLACE:BANDAR_X", "PLACE:MINANGKABAU") or rx == r"$^":
            continue
        m = re.search(rx, t)
        if m and not any(canonical_place(c) == pid for c in cands):
            cands.append(re.sub(r"\s+", " ", role[m.start():m.end()]).strip() or pid)
    out, used = [], set()
    res = lambda p, scope, rule, conf: out.append({"place": p, "place_id": canonical_place(p), "scope": scope, "rule": rule, "confidence": conf})
    anaphoric = bool(re.search(ANAPHORA, t))
    for i, p in enumerate(cands):
        f = _fold(p)
        stem = re.sub(r"[^a-z]", "", f)[:max(4, len(re.sub(r'[^a-z]', '', f)) - 1)]
        in_role = stem and stem in re.sub(r"[^a-z ]", "", t)
        if re.search(EXTERNAL, f):
            res(p, "EXTERNAL", "KERAJAAN_LUAR", "HIGH" if in_role else "MEDIUM"); used.add(i); continue
        if re.search(REGIONS, f):
            res(p, "REGION", "NAMA_WILAYAH", "HIGH" if in_role else "MEDIUM"); used.add(i); continue
        if in_role:
            if re.search(PREP + r"\s+(?:\w+\s+){0,2}" + re.escape(stem), t) or re.search(re.escape(stem) + r"(se|sen|sche|son|lse)\b", t):
                res(p, "SEAT", "PREPOSISI_ATAU_DEMONIM", "HIGH"); used.add(i); continue
            if re.search(r"(panglima|pangl\w*|radja|raja|racija|datou?\s*\w+)\s+" + re.escape(stem), t):
                res(p, "SEAT", "DESIGNASI_JABATAN_TEMPAT", "HIGH"); used.add(i); continue
            res(p, "SEAT", "DISEBUT_DALAM_PERAN", "MEDIUM"); used.add(i); continue
    rest = [i for i in range(len(cands)) if i not in used]
    if rest and anaphoric and not any(o["scope"] == "SEAT" for o in out):
        i = rest.pop(0); res(cands[i], "SEAT", "ANAFORA_KANDIDAT_PERTAMA", "MEDIUM")
    elif rest and len(cands) == 1 and not out:
        i = rest.pop(0); res(cands[i], "SEAT", "KANDIDAT_TUNGGAL", "LOW")
    for i in rest:
        res(cands[i], "MENTIONED", "HANYA_DISEBUT_PADA_BAGIAN", "LOW")
    return out


def analyse(role, place_as_written):
    return {**classify_office(role), "places": attribute_places(role, place_as_written)}
