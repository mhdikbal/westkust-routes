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
    ("PANGLIMA", r"(?:panglima|panglivm|panghma|pangl\.|pangliema|ponglima|pangluma|pang[uh]ma|pangl[ij]ma)(?:[- ]+(?:radja|raja|muda|moeda|moedo))?"),
    ("BENDAHARA", r"datou?w?\s*bandh?ara|datu\s*bendahara|datuk\s*bandahara|radja\s*bandahara|bandhara|bendahara|datu\s*bandar"),
    ("PENGHULU", r"p[oa]ng?h?o?u?l[ou]+\w*|penghu\S?\w*|panghoul\w*|pangoul\w*|pangoeloe\w*|poungoul\w*|poungoel\w*|pounglou\w*|pongoul\w*|ponglou\w*|penghut\w*|panghulu\w*"),
    ("MANTRI", r"mantr\w*|mentr\w*"),
    ("REGENT", r"hoofdregen\w*|mederegent\w*|regent\w*"),
    ("LAIN", r"manca-?boem\w*|berggroten|opperhoofd|commandeur|gezaghebber|resident\b"),
    ("HOOFD", r"hoofden|hoofd\b|grooten"),
    ("RAADSLID", r"raetsheer\w*|raedsheer\w*|raetsh\w*"),
    ("RADJA", r"\bradja\b|\braja\b|racua|racija"),
    ("SULTAN", r"sulthan|sultan|\bsutan\b"),  # istilah Melayu-Arab (dieja Belanda)
    ("KEYSER_KONING", r"keyser|keizer|keyzer|kaiser|[ck]oning\b|vorst|prins\b|prince"),  # label Belanda (L1): bukan nama jabatan lokal
    ("UTUSAN", r"afgezond\w*|gezant\w*|af+gesant\w*"),
]
RELATIVE = r"\b(weduwe|zoon|zwager|swager|neef|oom|broeder|schoonzoon|dochter)\b"
EVENTS = [("DIANGKAT", r"nieuwe?\b|verkoren|aangesteld|benoemd|bevestigd"), ("DISINGKIRKAN", r"afgezet\w*|afgevallen|verjaagd\w*|uytgeweken?|ontslagen|ontheven"),
          ("WAFAT", r"overleden|overleeden|\bdood\b"), ("KOSONG", r"vacatures?")]
ANAPHORA = r"genoemde|voornoemde|voormelde|voorsz|voorn\.|dier plaats|aldaar|gem\.|het laatste|dezelfde"
REGIONS = r"tigablas|tigabala|sapuluh|v kotta|xii kotta|vii kotta|salappan|sambilangh|tiga\s*blas"
EXTERNAL = r"atchin|atjeh|achin|aceh"
PREP = r"(?:van|te|tot|der|dier|in|uit|uyt|uijt|voor)"
OFFICE_WORD = r"(?:regent\w*|hoofdregen\w*|panglima|pangl\w*|pongl\w*|ponglou\w*|penghul\w*|panghoul\w*|poungoul\w*|pounglou\w*|mantr\w*|radja|raja|hoofd\w*|datou?\s*\w+|raetsh\w*)"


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


def _main(folded):
    """Teks di luar kurung: isi kurung adalah keterangan (kerabat, status, kandidat), bukan jabatan atau kedudukan pelaku."""
    main = re.sub(r"\([^)]*\)?", " ", folded)
    return main if re.search(r"[a-z]", main) else folded


def _aside(folded):
    return " ".join(re.findall(r"\(([^)]*)\)?", folded))


CONFERRAL = [
    ("DIPILIH", r"verkoren|gekoren|verkiez|verkies"),
    ("DIANGKAT", r"aengestel|aangestel|aenstel|benoemd|gesteld tot|aengestelt"),
    ("DIKUKUHKAN", r"bevestig|gecontinu|bekrachtig"),
    ("DISETUJUI_VOC", r"approb"),
    ("DISUMPAH", r"be[ëe]+edig|beeyd"),
    ("DIPECAT_DIBUANG", r"afgezet|afsett|afgesetten|ontslagen|ontheft|verbann"),
]


def conferral(quote):
    """Kata kerja pemberian pada KUTIPAN sumber (bukan ringkasan peneliti): dipilih, disetujui VOC (approbatie), diangkat, dikukuhkan, disumpah, dipecat atau dibuang.
    Pelaku pemilihan atau pengangkatan TIDAK disimpulkan; hanya kata kerja yang tertulis. Kosong = tidak dinyatakan pada kutipan."""
    t = _fold(quote or "")
    return [code for code, rx in CONFERRAL if re.search(rx, t)]


def classify_office(role):
    """-> {'offices': [{'class','count','plural','at'}], 'relative': bool, 'events': [...], 'unclassified': bool}"""
    full = _fold(role)
    t = _main(full)
    hits = []
    for cls, rx in OFFICES:
        for m in re.finditer(rx, t):
            if any(m.start() < h[2] and m.end() > h[1] for h in hits):
                continue  # tumpang tindih dengan pola berprioritas lebih tinggi
            hits.append((cls, m.start(), m.end(), m.group(0)))
    hits.sort(key=lambda h: h[1])
    keep = []
    for h in hits:
        pre = t[max(0, h[1] - 14):h[1]]
        if re.search(r"\b(ofte|of)\s+(?:\w+\s+)?$", pre):
            continue  # nama lain dari jabatan sebelumnya ('ponglous ofte mederegenten'), bukan jabatan kedua
        if re.search(r"\b(kandidaat|onder)\b[^;]*$", t[:h[1]]) and not re.search(r";", t[:h[1]][-3:]):
            continue  # kandidat, atasan dari pelaku lain, atau pengganti: bukan jabatan yang dipegang pernyataan ini
        keep.append(h)
    hits = [h for h in keep if not (h[0] == "HOOFD" and re.match(r"\s*(ofte|of)\s", t[h[2]:]))]  # 'hoofden of pangoulous': HOOFD hanya sebutan umum
    if not hits:  # apositif dalam kurung ('(Gemelte regent)') menerangkan pelaku yang sama
        a = _aside(full)
        if re.search(r"\b(gemelte|gem\.|voornoemde|dito)\b", a):
            for cls, rx in OFFICES:
                for m in re.finditer(rx, a):
                    hits.append((cls, m.start(), m.end(), m.group(0)))
    else:
        a = _aside(full)
        if re.search(r"\b(gemelte|gem\.)\b", a):
            for cls, rx in OFFICES:
                for m in re.finditer(rx, a):
                    if cls not in {h[0] for h in hits}:
                        hits.append((cls, 10_000 + m.start(), 10_000 + m.end(), m.group(0)))
    rel = re.search(RELATIVE, t)
    first = hits[0][1] if hits else None
    relative = bool(rel and (first is None or rel.start() < first))
    offices = []
    for cls, a, b, w in hits:
        plural = bool(re.search(r"(en|s|e)$", w)) and cls in ("REGENT", "PENGHULU", "MANTRI", "HOOFD", "RAADSLID") or cls == "PENGHULU" and w.endswith("us")
        n = _count(t, a, b)
        offices.append({"class": cls, "count": n if n is not None else (None if plural else 1), "plural": plural or bool(n and n > 1), "at": w})
    events = [n for n, rx in EVENTS if re.search(rx, full)]  # peristiwa boleh tertulis di dalam kurung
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


_CORPUS = {}


def window_text(file, line_start, line_end, pad=5):
    """Teks korpus pada rentang baris +/- pad (jendela baca yang sama dengan anotasi emas)."""
    lines = _CORPUS.setdefault(file, (ROOT / file).read_text(encoding="utf-8", errors="ignore").split("\n"))
    a, b = max(1, int(line_start) - pad), min(len(lines), int(line_end) + pad)
    return " ".join(lines[a - 1:b])


def attribute_places(role, place_as_written, quote=None):
    """-> [{'place','place_id','scope','rule','confidence'}] (scope: SEAT | REGION | MENTIONED | EXTERNAL; kosong bila tidak tersurat)."""
    full = _fold(role)
    t = _main(full)
    aside = _aside(full)
    cands = _cands(place_as_written)
    qf = re.sub(r"[^a-z ]", "", _fold(quote)) if quote else None
    for pid, _l, rx, *_ in X.PLACE_DEFS:  # tempat yang tertulis di teks jabatan tetapi tidak ada di kolom tempat
        if pid in ("PLACE:UMUM", "PLACE:LUAR", "PLACE:BANDAR_X", "PLACE:MINANGKABAU") or rx == r"$^":
            continue
        m = re.search(rx, full)
        if m and not any(canonical_place(c) == pid for c in cands):
            cands.append(re.sub(r"\s+", " ", role[m.start():m.end()]).strip() or pid)
    out, used = [], set()
    res = lambda p, scope, rule, conf: out.append({"place": p, "place_id": canonical_place(p), "scope": scope, "rule": rule, "confidence": conf})
    anaphoric = bool(re.search(ANAPHORA, t))
    for i, p in enumerate(cands):
        f = _fold(p)
        stem = re.sub(r"[^a-z]", "", f)[:max(4, len(re.sub(r'[^a-z]', '', f)) - 1)]
        if qf is not None and stem and stem not in qf.replace(" ", ""):
            used.add(i); continue  # tempat tidak tertulis pada kutipan sumber (hanya pada ringkasan): tidak tersurat, tidak diisi
        full_name = re.sub(r"[^a-z]", "", f)
        in_role = stem and stem in re.sub(r"[^a-z ]", "", t)
        if stem and not in_role and stem in re.sub(r"[^a-z ]", "", aside):
            res(p, "MENTIONED", "HANYA_DALAM_KURUNG", "LOW"); used.add(i); continue
        if re.search(EXTERNAL, f):
            res(p, "EXTERNAL", "KERAJAAN_LUAR", "HIGH" if in_role else "MEDIUM"); used.add(i); continue
        if re.search(REGIONS, f):
            res(p, "REGION", "NAMA_WILAYAH", "HIGH" if in_role else "MEDIUM"); used.add(i); continue
        if in_role:
            if re.search(PREP + r"\s+(?:\w+\s+){0,2}" + re.escape(stem), t) or re.search(re.escape(full_name) + r"(se|sen|sche|son|lse)\b", t):
                res(p, "SEAT", "PREPOSISI_ATAU_DEMONIM", "HIGH"); used.add(i); continue
            # lanjutan daftar: 'van A, B en C' -> B dan C juga kedudukan jabatan yang sama
            m = re.search(re.escape(stem), re.sub(r"[^a-z ,/]", "", t))
            if m and any(x["scope"] == "SEAT" and x["rule"] in ("PREPOSISI_ATAU_DEMONIM", "LANJUTAN_DAFTAR_TEMPAT") for x in out):
                before = re.sub(r"[^a-z ,/]", "", t)[:m.start()].rstrip()
                if re.search(r"(,|/|\ben|\bofte|\bof)$", before):
                    res(p, "SEAT", "LANJUTAN_DAFTAR_TEMPAT", "MEDIUM"); used.add(i); continue
            if re.search(r"(panglima|pangl\w*|radja|raja|racija|datou?\s*\w+)\s+" + re.escape(stem), t):
                res(p, "SEAT", "DESIGNASI_JABATAN_TEMPAT", "HIGH"); used.add(i); continue
            res(p, "SEAT", "DISEBUT_PADA_JABATAN_TANPA_PREPOSISI", "LOW"); used.add(i); continue
    win = re.sub(r"[^a-z ]", " ", _fold(quote)) if quote else ""
    for i in [i for i in range(len(cands)) if i not in used]:  # jabatan tanpa tempat pada teks jabatan: cari 'jabatan + preposisi + tempat' pada jendela baca
        st = re.sub(r"[^a-z]", "", _fold(cands[i]))
        st = st[:max(4, len(st) - 1)]
        roles_here = [rx for cls, rx in OFFICES if re.search(rx, t)]
        office_here = "(?:" + "|".join(roles_here) + ")" if roles_here else None
        if office_here and win and st and re.search(office_here + r"\s+(?:\w+\s+){0,3}" + PREP + r"\s+(?:\w+\s+){0,2}" + re.escape(st), win):
            res(cands[i], "MENTIONED", "KANDIDAT_PREPOSISI_PADA_JENDELA_BACA", "LOW"); used.add(i)
    rest = [i for i in range(len(cands)) if i not in used]
    if rest and anaphoric and not any(o["scope"] == "SEAT" for o in out):
        i = rest.pop(0); res(cands[i], "MENTIONED", "ANAFORA_RUJUKAN_TIDAK_TERSELESAIKAN", "LOW")
    elif rest and len(cands) == 1 and not out:
        i = rest.pop(0); res(cands[i], "MENTIONED", "TEMPAT_TUNGGAL_TANPA_PERNYATAAN_KEDUDUKAN", "LOW")
    for i in rest:
        res(cands[i], "MENTIONED", "HANYA_DISEBUT_PADA_BAGIAN", "LOW")
    return out


def analyse(role, place_as_written, quote=None):
    return {**classify_office(role), "places": attribute_places(role, place_as_written, quote)}
