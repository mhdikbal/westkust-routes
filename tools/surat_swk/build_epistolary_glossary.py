#!/usr/bin/env python3
"""Pembangun Kamus & Glosarium Epistoler WNT–Melayu Terpadu (`epistolary_glossary_wnt.json`).

Menggabungkan:
1. `data/research/enclosure_salido/wnt_salido_glossary.json` (28 lema WNT + 8 istilah teknis)
2. `MANUAL_ID_DEFS` dari `scrawling/seed_glossary.py` (30 komoditas VOC)
3. `data/research/graph/adjudication/researcher_glosses_v2.json` (glos peneliti)
4. ~54 lema epistoler & diplomatik VOC–Minangkabau (opsional diperkaya via API IvDNT WNT dengan --fetch-wnt)
"""
import argparse
import ast
import json
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WNT_SALIDO_PATH = ROOT / "data/research/enclosure_salido/wnt_salido_glossary.json"
SEED_GLOSSARY_PY = ROOT / "scrawling/seed_glossary.py"
RESEARCHER_GLOSSES_PATH = ROOT / "data/research/graph/adjudication/researcher_glosses_v2.json"
OUT_PATH = ROOT / "data/research/surat_swk/epistolary_glossary_wnt.json"

BANNED_RE = re.compile(
    r"\b(terbukti|dikonfirmasi|terkonfirmasi|mengonfirmasi|membuktikan|identik|pasti|mutlak|tuntas|confirmed|dominan|skor|peringkat)\b|orang yang sama",
    re.IGNORECASE,
)

# (lemma_modern, language, archival_variants, category, definition_id, wnt_url_or_source)
EPISTOLARY_CURATED_LEMMAS = [
    # Formulaik & Diplomasi
    ("vriendschap", "DUTCH_VOC_WNT", ["vriendschap", "vrundschap", "vrindschap", "vriendschappen"], "FORMULAIK_DIPLOMASI", "Persahabatan diplomatik atau persekutuan damai; lazim dipakai pada salam pembuka maupun penegasan traktat.", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=vriendschap"),
    ("broederschap", "DUTCH_VOC_WNT", ["broederschap", "broederschappen"], "FORMULAIK_DIPLOMASI", "Persaudaraan politik antar-penguasa atau antara raja pedalaman dan Kompeni.", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=broederschap"),
    ("verbond", "DUTCH_VOC_WNT", ["verbond", "verbont", "nader verbond", "contract", "tractaet", "traktaat"], "FORMULAIK_DIPLOMASI", "Ikatan perjanjian atau kontrak politik-dagang tertulis (mis. Nader Verbond 1680).", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=verbond"),
    ("bevelbrief", "DUTCH_VOC_WNT", ["bevelbrief", "bevelbrieven", "bevelschrift"], "OTORITAS_MATERAI", "Surat perintah atau piagam titah resmi dari raja/pembesar kepada utusan atau wilayah pesisir.", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=bevelbrief"),
    ("valsch", "DUTCH_VOC_WNT", ["valsch", "valsche", "vals", "vervalscht"], "OTORITAS_MATERAI", "Palsu atau dipalsukan; dalam surat Westkust merujuk pada penolakan atas bevelbrief bermaterai palsu.", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=valsch"),
    ("zegel", "DUTCH_VOC_WNT", ["zegel", "gesegelde", "gesegelde blanco", "materai", "tjap", "cap"], "OTORITAS_MATERAI", "Cap/materai resmi penguasa yang mengesahkan keabsahan surat atau blanco berstempel.", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=zegel"),
    ("translaat", "DUTCH_VOC_WNT", ["translaat", "translaet", "overgeset"], "FORMULAIK_DIPLOMASI", "Terjemahan resmi surat Melayu/Minangkabau ke dalam bahasa Belanda untuk arsip VOC.", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=translaat"),
    ("gezant", "DUTCH_VOC_WNT", ["gezant", "gesant", "afgesant", "afgesanten", "utusan"], "FORMULAIK_DIPLOMASI", "Utusan atau duta resmi yang membawa surat dan berunding langsung atas nama penguasa.", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=gezant"),
    ("hommage", "DUTCH_VOC_WNT", ["homagie", "hommage", "hulde"], "FORMULAIK_DIPLOMASI", "Penghormatan atau pengakuan ketundukan/kesetiaan politik dalam tata krama istana.", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=hommage"),
    ("sembah", "MALAY_MINANG", ["sombayen", "sembah", "menjunjung", "somba"], "FORMULAIK_DIPLOMASI", "Penghormatan adat tertinggi atau upeti pengakuan kepada penguasa.", "Korpus Melayu–VOC SWK"),
    ("puji-pujian", "MALAY_MINANG", ["puji-pujian", "segenap hormat", "salam", "tabik"], "FORMULAIK_DIPLOMASI", "Formula pembuka surat Melayu klasik berisi salam hormat sebelum masuk ke pokok tuntutan.", "Korpus Epistoler Melayu"),
    ("surat emas", "MALAY_MINANG", ["surat emas", "golden letter", "gouden brief"], "OTORITAS_MATERAI", "Surat diplomatik kerajaan berhias emas dan cap kebesaran (seperti surat Sultan Iskandar Muda 1615).", "MS. Laud Or. b. I (1615)"),
    ("gelijk gezag", "DUTCH_VOC_WNT", ["een gelijck gesag", "gelijck gesag", "gelijk gezag"], "NEGOSIASI_KUASA", "Doktrin kesetaraan kewenangan antara raja/penghulu pedalaman (Darek) dan panglima pesisir (Padang Ganting 1702).", "NA 8368_0420–0450"),

    # Keluhan, Protes, Konflik, & Hukum
    ("onverdraaglijk", "DUTCH_VOC_WNT", ["onverdraaglijk", "onverdraeglijck", "onverdraeglijk"], "PROTES_KONFLIK", "Tak tertahankan; dipakai berulang dalam frasa 'onverdraeglijck jock' terhadap kekuasaan Aceh.", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=onverdraaglijk"),
    ("juk", "DUTCH_VOC_WNT", ["juk", "jock", "juck"], "PROTES_KONFLIK", "Kuk atau beban penindasan/kekuasaan yang dipikul oleh negeri bawahan.", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=juk"),
    ("klagen", "DUTCH_VOC_WNT", ["klagen", "clagen", "claegen", "geclaegt", "klacht"], "PROTES_KONFLIK", "Mengeluh atau menyampaikan pengaduan resmi atas pelanggaran, pemerasan, atau ketidakadilan.", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=klagen"),
    ("protesteren", "DUTCH_VOC_WNT", ["protesteren", "protest", "tegenspreken", "weigeren"], "PROTES_KONFLIK", "Menyatakan keberatan, bantahan, atau penolakan resmi atas tuntutan maupun perjanjian.", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=protesteren"),
    ("dreigen", "DUTCH_VOC_WNT", ["dreigen", "dreijgen", "gedreijgt", "dreigement"], "PROTES_KONFLIK", "Mengancam atau memberi peringatan keras apabila tuntutan atau larangan tidak dipenuhi.", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=dreigen"),
    ("oorlog", "DUTCH_VOC_WNT", ["oorlog", "oorlogen", "vijand", "vyand", "aanval"], "PROTES_KONFLIK", "Perang, permusuhan bersenjata, atau penyerangan antar-negeri.", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=oorlog"),
    ("vrede", "DUTCH_VOC_WNT", ["vrede", "vreede", "verzoening", "versoening", "damai"], "FORMULAIK_DIPLOMASI", "Perdamaian, pemulihan hubungan, atau penghentian perselisihan bersenjata.", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=vrede"),
    ("bijstand", "DUTCH_VOC_WNT", ["bijstand", "bystand", "adsistentie", "assistentie", "hulp", "hulpe", "protectie"], "PERMOHONAN_BANTUAN", "Bantuan militer, dukungan logistik, atau perlindungan politik yang dimohonkan dalam surat.", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=bijstand"),
    ("verzoeken", "DUTCH_VOC_WNT", ["verzoeken", "versoecken", "versoek", "verzoek"], "PERMOHONAN_BANTUAN", "Memohon, meminta izin, atau mengajukan usulan resmi (mis. pembukaan kembali pasar/balai).", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=verzoeken"),
    ("gerechtigheid", "DUTCH_VOC_WNT", ["gerechtigheid", "geregtigheijt", "gerechtigheijt"], "NEGOSIASI_KUASA", "Hak pungut/upeti adat, keadilan hukum, atau bagian cukai yang sah bagi penguasa lokal.", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=gerechtigheid"),
    ("onderdanigheid", "DUTCH_VOC_WNT", ["onderdanigheid", "onderdanigheijt", "onderdaen"], "OTORITAS_MATERAI", "Status bawahan atau ketundukan administratif terhadap suatu otoritas politik.", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=onderdanigheid"),
    ("gehoorzaamheid", "DUTCH_VOC_WNT", ["gehoorzaamheid", "gehoorsaemheijt"], "OTORITAS_MATERAI", "Kepatuhan atau ketaatan terhadap perintah dan ikatan kontrak.", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=gehoorzaamheid"),
    ("boete", "DUTCH_VOC_WNT", ["boete", "boeten", "denda"], "HUKUM_ADAT", "Denda hukum adat maupun peradilan VOC atas pelanggaran aturan atau kesepakatan.", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=boete"),
    ("eed", "DUTCH_VOC_WNT", ["eed", "eede", "alcoran", "reuckwercken", "benzuin", "sumpah"], "HUKUM_ADAT", "Sumpah pengesahan perjanjian (di atas Al-Qur'an, membakar kemenyan, atau minum air keris).", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=eed"),
    ("buffel", "DUTCH_VOC_WNT", ["buffel", "buffels", "carbouw", "kerbau"], "HUKUM_ADAT", "Kerbau yang disembelih sebagai ritus sumpah, perdamaian adat, atau isyarat mobilisasi.", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=buffel"),
    ("tol", "DUTCH_VOC_WNT", ["tol", "tollen", "beea", "cukai", "salimoet"], "NEGOSIASI_KUASA", "Bea masuk/keluar pelabuhan atau pungutan dagang yang sering menjadi pokok negosiasi surat.", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=tol"),
    ("monopolie", "DUTCH_VOC_WNT", ["monopolie", "alleenhandel", "geforceert", "dwang"], "PROTES_KONFLIK", "Hak dagang tunggal atau pemaksaan niaga yang kerap memicu keluhan penguasa lokal.", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=monopolie"),
    ("slaven", "DUTCH_VOC_WNT", ["slaven", "slaaf", "lijfeigenen", "budak", "tawanan"], "PROTES_KONFLIK", "Orang-orang diperbudak atau tawanan dalam sengketa antar-nagari maupun pos dagang.", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=slaaf"),

    # Institusi & Gelar Lokal
    ("suku", "MALAY_MINANG", ["soekoe", "souco", "soucco", "souccos", "suku", "geslagten"], "INSTITUSI_ADAT", "Satuan kekerabatan matrilineal Minangkabau yang diwakili oleh penghulu dalam musyawarah.", "Korpus VOC & Westenenk 1918"),
    ("penghulu", "MALAY_MINANG", ["pounglou", "pounglous", "ponglou", "ponglous", "panghulu", "penghulu"], "INSTITUSI_ADAT", "Kepala kaum atau pemuka adat nagari yang menandatangani surat dan memutus perkara.", "Korpus VOC & Tambo"),
    ("nagari", "MALAY_MINANG", ["negorij", "negory", "negorijen", "nagari", "cotta", "koto"], "INSTITUSI_ADAT", "Kesatuan wilayah adat berpemerintahan sendiri (terdiri atas suku-suku dan balai adat).", "Korpus VOC & Westenenk 1918"),
    ("regent", "DUTCH_VOC_WNT", ["regent", "regenten", "hoofdregenten", "gesamentlijke regenten"], "INSTITUSI_ADAT", "Istilah administratif VOC untuk para kepala/pemerintah nagari atau distrik di Westkust.", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=regent"),
    ("radja", "MALAY_MINANG", ["radja", "radjas", "raja", "radia"], "INSTITUSI_ADAT", "Gelar penguasa lokal pesisir maupun pedalaman (beragam tingkat kewenangan).", "Korpus VOC SWK"),
    ("sultan", "MALAY_MINANG", ["sulthan", "sultan", "soltan", "sulten"], "INSTITUSI_ADAT", "Gelar kedaulatan bertradisi Islam yang dipakai penguasa Aceh, Indrapura, Pagaruyung, dan Siak.", "Korpus VOC SWK"),
    ("panglima", "MALAY_MINANG", ["panglima", "panglijma", "panglima radja"], "INSTITUSI_ADAT", "Gelar pemimpin pemerintahan/militer pesisir (Padang, Pariaman, Tiku) — berbeda dari raja pedalaman.", "Korpus VOC SWK"),
    ("bandhara", "MALAY_MINANG", ["bandhara", "bhandara", "bandara", "bandaro"], "INSTITUSI_ADAT", "Gelar pejabat tinggi adat (seperti Dato Bandhara Panjang di Batipuah atau Bandhara Pariangan/Sungai Tarab).", "Korpus VOC SWK"),
    ("datuk", "MALAY_MINANG", ["datou", "dato", "datoe", "datuk"], "INSTITUSI_ADAT", "Gelar penghulu adat yang memegang tampuk pimpinan kaum dan perundingan nagari.", "Korpus VOC SWK"),
    ("balai", "MALAY_MINANG", ["baleij", "balei", "balai", "bazaar", "pasar"], "INSTITUSI_ADAT", "Ruang sidang adat terbuka atau gedung musyawarah tempat surat dibacakan dan diputuskan.", "NA 7612_0265 & Westenenk 1918"),
    ("keizer", "DUTCH_VOC_WNT", ["keyser", "keijser", "keizer", "vorst", "coninck", "koning"], "INSTITUSI_ADAT", "Gelar Eropa (Kaisar/Raja) yang disematkan VOC kepada penguasa Minangkabau tanpa identifikasi personal otomatis.", "https://gtb.ivdnt.org/iWDB/search?wdb=WNT&lemmodern=keizer"),
    ("orang kaya", "MALAY_MINANG", ["orangcaya", "orangkaija", "orang kaya", "grooten"], "INSTITUSI_ADAT", "Pembesar atau tokoh terpandang di pelabuhan pantai barat yang turut meneken akta dan surat.", "Korpus VOC SWK"),
    ("bunga setangkai", "MALAY_MINANG", ["bondel bloemkens", "bunga setangkai", "goenong perappi"], "SIMBOL_LEGITIMASI", "Sebutan takhta/pusat simbolik dalam surat 1669 & 1710 (een bondel bloemkens; Goenong Perappi).", "DR1668–1669 & NA 8501"),
    ("batu nisan", "MALAY_MINANG", ["grafsteen", "batu nisan", "steenen"], "SIMBOL_LEGITIMASI", "Tanda kehormatan diplomatik (mis. tuntutan dua batu nisan Priaman oleh Achmetchia pada 1713).", "GM VII hlm. 15"),
    ("niaga pasar", "MALAY_MINANG", ["pasar", "paffaers", "negotie", "handel", "beras", "rijs", "zout", "garam"], "EKONOMI_DAGANG", "Aktivitas perdagangan pedalaman–pesisir, pembukaan balai pasar, serta pasokan beras dan garam.", "Korpus VOC SWK"),
]


def _load_commodity_manual_defs() -> dict[str, str]:
    tree = ast.parse(SEED_GLOSSARY_PY.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id == "MANUAL_ID_DEFS":
                return ast.literal_eval(node.value)
    return {}


def _fetch_wnt_snippet(lemma: str) -> str:
    try:
        q = urllib.parse.urlencode({"actie": "results", "wdb": "WNT", "lemmodern": lemma})
        req = urllib.request.Request(
            f"https://gtb.ivdnt.org/iWDB/search?{q}",
            headers={"User-Agent": "westkust-research/1.0"},
        )
        with urllib.request.urlopen(req, timeout=8) as r:
            xml_txt = r.read().decode("utf-8", "ignore")
        root = ET.fromstring(xml_txt)
        for res in root.iter("result"):
            if res.get("Subentry") != "true" and (res.get("Modern_lemma") or "").strip().lower() == lemma.lower():
                return f"WNT ID {res.get('id')} ({res.get('Woordsoort') or 'lema'})"
    except Exception:
        pass
    return ""


def build_glossary(fetch_wnt: bool = False) -> dict:
    entries: list[dict] = []
    seen_lemmas: set[str] = set()

    def add_entry(lemma_modern: str, lang: str, variants: list[str], cat: str, def_id: str, src: str):
        key = lemma_modern.strip().lower()
        if not key or key in seen_lemmas:
            return
        seen_lemmas.add(key)
        clean_vars = []
        for v in variants:
            vv = v.strip()
            if vv and vv.lower() not in {x.lower() for x in clean_vars}:
                clean_vars.append(vv)
        if key not in {x.lower() for x in clean_vars}:
            clean_vars.insert(0, lemma_modern.strip())
        assert not BANNED_RE.search(f"{lemma_modern} {def_id} {src}"), f"Overclaim in glossary {lemma_modern}"
        entries.append({
            "lemma_id": f"GL-{len(entries)+1:03d}",
            "lemma_modern": lemma_modern.strip(),
            "language": lang,
            "archival_variants": clean_vars,
            "category": cat,
            "definition_id": def_id.strip(),
            "source_ref": src.strip(),
        })

    # 1. Curated epistolary & WNT diplomatic lemmas
    for lem, lang, variants, cat, def_id, src in EPISTOLARY_CURATED_LEMMAS:
        wnt_note = src
        if fetch_wnt and lang == "DUTCH_VOC_WNT":
            hit = _fetch_wnt_snippet(lem)
            if hit:
                wnt_note = f"{hit} · {src}"
            time.sleep(0.25)
        add_entry(lem, lang, variants, cat, def_id, wnt_note)

    # 2. Import 28 Dutch WNT & 8 technical terms from wnt_salido_glossary.json
    if WNT_SALIDO_PATH.is_file():
        wnt_salido = json.loads(WNT_SALIDO_PATH.read_text(encoding="utf-8"))
        for row in wnt_salido.get("dutch_wnt_entries", []):
            lem = (row.get("modern_lemma") or "").strip()
            variants = [v.strip() for v in str(row.get("archival_forms") or "").split("/") if v.strip()]
            note = (row.get("bab4_note") or "").strip()
            if lem and note:
                add_entry(lem, "DUTCH_VOC_WNT", variants, "AKUNTANSI_HUKUM_VOC", note, "wnt_salido_glossary.json (WNT IvDNT)")

    # 3. Import 30 VOC commodities from scrawling/seed_glossary.py
    for term, def_id in _load_commodity_manual_defs().items():
        add_entry(term, "COMMODITY_VOC", [term], "KOMODITAS_DAGANG", def_id, "scrawling/seed_glossary.py (VOC Glossarium)")

    # 4. Import researcher glosses v2 (toponyms/titles)
    if RESEARCHER_GLOSSES_PATH.is_file():
        rg = json.loads(RESEARCHER_GLOSSES_PATH.read_text(encoding="utf-8"))
        for g in rg.get("glosses", []):
            phrase = (g.get("applies_to_label_contains") or "").strip()
            note = (g.get("gloss") or "").strip()
            if phrase and note:
                add_entry(phrase, "MALAY_MINANG", [phrase], "GLOS_PENELITI", note, f"{g.get('gloss_id', '')} · {g.get('source_locator', '')}")

    payload = {
        "schema": "epistolary_glossary_wnt/1",
        "total_entries": len(entries),
        "sources": [
            "IvDNT Woordenboek der Nederlandsche Taal (gtb.ivdnt.org)",
            "data/research/enclosure_salido/wnt_salido_glossary.json",
            "scrawling/seed_glossary.py (VOC Glossarium)",
            "data/research/graph/adjudication/researcher_glosses_v2.json",
        ],
        "entries": entries,
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return payload


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch-wnt", action="store_true", help="Ambil metadata lema langsung dari gtb.ivdnt.org WNT API")
    args = ap.parse_args()
    res = build_glossary(fetch_wnt=args.fetch_wnt)
    print(f"Wrote {OUT_PATH} ({res['total_entries']} entries)")
