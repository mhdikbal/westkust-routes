"""Integrasi lapisan multi-klaim Keyser / Jang de Pertuan (1680-1692) ke Ranji 3D:
1. Poros Indrapura-Menjuta (Keyser van Indrapoura 1680-1692, suaka Keyser Mametchia & Radja Adil 1689,
   perantara Radja Cheleman van Majutta 1687, Jang di Pertuan van Zillebar na Majutte 1689).
2. Akta Painan 23 Jan 1687 (CDXCVII: Jang de pertuang nang satie & nang moeda) beserta korelasi teks
   kontrak tipuan VOC atas Radjas Duachelas (NA 8492 f.0079) dan penguasa Piamanpare Siry Pado (GM V).

Idempoten: python3 -B tools/adat_tree/add_multiclaim_keyser_painan_indrapura_1680_1692.py"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
MARK = "[MultiClaimKeyser1680-1692]"

_FILE_CACHE = {}


def _nz(s):
    return re.sub(r"\s+", "", s).lower()


def _lines(rel):
    if rel not in _FILE_CACHE:
        _FILE_CACHE[rel] = (ROOT / rel).read_text(encoding="utf-8").split("\n")
    return _FILE_CACHE[rel]


def _loc(volume, rel, quote):
    lines = _lines(rel)
    q = _nz(quote)
    matches = [n for n, line in enumerate(lines, 1) if q in _nz(line)]
    assert len(matches) == 1, f"Kutipan harus tepat satu baris di {rel}: {quote!r} -> {matches}"
    return {"file": rel, "line_start": matches[0], "line_end": matches[0], "volume": volume}


def _ev(volume, rel, quote):
    return {"quote": quote, "locator": _loc(volume, rel, quote)}


def build_structures():
    return [
        {
            "structure_id": "STRUCT:INDRAPURA_MENJUTA_1680_1692",
            "label": "Poros Indrapura–Menjuta (1680–1692): Keyser van Indrapoura, suaka Majutte, dan simpul perantara",
            "gloss_status": "SOURCE_STATED",
            "researcher_gloss": (
                "Jaringan kuasa pesisir selatan antara takhta Indrapura ('keyser van Indrapoura') dan distrik Menjuta/Majutte "
                "sebagai simpul perantara diplomatik (1687) sekaligus tempat suaka Keyser Mametchia dan Jang di Pertuan (1689–1692)"
            ),
            "note": (
                f"{MARK} Sumber VOC secara konsisten menyebut penguasa Indrapura dengan gelar 'Keyser van Indrapoura' dan 'Jang de Pertuan' "
                "(DR 1680, CD III 1681). Pada 1687 (NA 8492 f.0077, HTR_DIVERIFIKASI_PENELITI — audit silang GM V/CD3; citra scan NA belum dicek) "
                "tokoh Majutta menjadi perantara cincin Radjas Duachelas ke Batang Kapas, dan pada 1689–1692 (GM V hlm. 324–325, 513) Majutte menjadi "
                "tempat suaka Keyser Mametchia serta persinggahan Jang di Pertuan dari Silebar sementara Radja Adil memegang pemerintahan di Indrapura."
            ),
            "evidence": [
                _ev("CD3", "docs/cd/CD3.md", "keyser van Indrapoura, en Jang de Pertuan Sulthan Besaar,"),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0077.txt", "dat de radjas cheleman van majutta bij hem Was gekomen"),
                _ev("GM05", "docs/GM/GeneraleMissiven_5.md", "Den Keyser Mametchia blijft nog op Majutte en Radja Adil neemt de regeringe"),
            ],
        },
        {
            "structure_id": "STRUCT:PAINAN_AKTA_1687",
            "label": "Akta Painan 23 Januari 1687 (CDXCVII) & korelasi kontrak tipuan VOC atas Radjas Duachelas (NA 8492 f.0079)",
            "gloss_status": "SOURCE_STATED",
            "researcher_gloss": (
                "Perbandingan akta resmi Painan 23 Jan 1687 ('Jang de pertuang nang satie' & 'nang moeda', saksi Radja Carbauw) "
                "dengan instruksi rahasia Padang (NA 8492 f.0079) untuk membuat kontrak tipuan pencabut perjanjian EIC bagi Radjas Duachelas"
            ),
            "note": (
                f"{MARK} Akta CDXCVII (23 Jan 1687, CD III hlm. 423–426) memuat pencabutan seluruh kontrak dengan Inggris oleh dua tokoh "
                "bernama 'Jang de pertuang nang satie' dan 'Jang du pertuang nang moeda' di Painan disaksikan Radja Carbauw. "
                "Laporan 11 Mar 1687 (NA 8492 f.0078–0079, HTR_DIVERIFIKASI_PENELITI — audit silang CD3; citra scan NA belum dicek) merekam bahwa "
                "Radjas Duachelas tinggal di rumah Radja Caroou di Painan sejak 20 Jan 1687 dan Dewan VOC Padang memerintahkan kontrak tipuan "
                "('geveijnsdelijck met haer een contract maecken') dengan klausa pencabutan kontrak Inggris yang identik sebelum menangkap mereka di Salido 27 Jan 1687."
            ),
            "evidence": [
                _ev("CD3", "docs/cd/CD3.md", "sloten tusschen Jang de pertuang nang satie, Jang"),
                _ev("CD3", "docs/cd/CD3.md", "Lager stond: Als getuygen dit van Radja Carbauw, dit van"),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0079.txt", "p.lo chinco off sillida te doen verschijnen, en geveijns delijck"),
            ],
        },
    ]


def build_seats():
    return [
        {
            "seat_id": "SEAT:INDRAPURA_MENJUTA:KEYSER_INDRAPURA",
            "structure_id": "STRUCT:INDRAPURA_MENJUTA_1680_1692",
            "label": "Kedudukan Keyser / Sultan Indrapura (1680–1692)",
            "designation_kind": "JABATAN_ADAT_BERTEMPAT",
            "individual_identity_claimed": False,
            "source_forms": ["des Indrapourisen Keysers", "keyser van Indrapoura", "Keyser Mametchia", "afgeweken Sulthan van Indrapoura"],
            "gloss_status": "SOURCE_STATED",
            "researcher_gloss": "Kedudukan penguasa tertinggi Indrapura yang disebut Keyser/Jang de Pertuan dalam korpus VOC 1680–1692",
            "note": f"{MARK} Kedudukan struktural penguasa Indrapura di korpus DR/CD/GM tanpa menggabungkan pemegang tahun 1680, 1681, 1689, dan 1692 menjadi satu individu.",
            "evidence": [
                _ev("CD3", "docs/cd/CD3.md", "keyser van Indrapoura, en Jang de Pertuan Sulthan Besaar,"),
                _ev("GM05", "docs/GM/GeneraleMissiven_5.md", "Den Keyser Mametchia blijft nog op Majutte en Radja Adil neemt de regeringe"),
            ],
        },
        {
            "seat_id": "SEAT:INDRAPURA_MENJUTA:MENJUTA_PERANTARA",
            "structure_id": "STRUCT:INDRAPURA_MENJUTA_1680_1692",
            "label": "Simpul Menjuta / Majutte (perantara diplomatik 1687 & ruang temu 1689)",
            "designation_kind": "DESIGNASI_TOPONIMIK",
            "individual_identity_claimed": False,
            "source_forms": ["van majutta", "op Majutte", "mantrys van Majutte"],
            "gloss_status": "SOURCE_STATED",
            "researcher_gloss": "Simpul wilayah Menjuta/Majutte sebagai perantara ke Batang Kapas (1687) dan ruang temu pengungsi/penuntut (1689)",
            "note": f"{MARK} Penunjukan menurut tempat Menjuta/Majutte: menjadi jalur cincin perundingan Radjas Duachelas pada Jan 1687 (NA 8492 f.0077) dan arena Majutte pada 1689 (GM V).",
            "evidence": [
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0077.txt", "dat de radjas cheleman van majutta bij hem Was gekomen"),
                _ev("GM05", "docs/GM/GeneraleMissiven_5.md", "Majutte met eenige Bouginesen en Macassaren etc. aangekomen en bij den Keyser"),
            ],
        },
        {
            "seat_id": "SEAT:PAINAN_AKTA_1687:KONTRAK_JDP",
            "structure_id": "STRUCT:PAINAN_AKTA_1687",
            "label": "Para penanda tangan bergelar Jang de pertuang pada Akta Painan 23 Jan 1687",
            "designation_kind": "JABATAN_ADAT_BERTEMPAT",
            "individual_identity_claimed": False,
            "source_forms": ["Jang de pertuang nang satie", "Jang du pertuang nang moeda"],
            "gloss_status": "SOURCE_STATED",
            "researcher_gloss": "Dua kedudukan berpasangan pada akta CDXCVII Painan 23 Jan 1687 yang berkorespondensi dengan kontrak tipuan VOC di NA 8492 f.0079",
            "note": f"{MARK} Memetakan simpul kontrak Painan 23 Jan 1687 tanpa menyamakan secara mutlak siapa tokoh di balik masing-masing tanda tangan.",
            "evidence": [
                _ev("CD3", "docs/cd/CD3.md", "sloten tusschen Jang de pertuang nang satie, Jang"),
                _ev("CD3", "docs/cd/CD3.md", "du pertuang nang moeda,*) ende de vier jongst aan­"),
            ],
        },
    ]


def build_struct_edges():
    return [
        {
            "edge_id": "SE:KEYSER_INDRAPURA_1680_KURSI",
            "kind": "MEMBAWAHI",
            "from_id": "H:KEYSER_INDRAPOERA_1680",
            "to_id": "SEAT:INDRAPURA_MENJUTA:KEYSER_INDRAPURA",
            "confidence": "HIGH",
            "quote": "mede seecker origineel Maleyts Lriellie van den Radja Jamby, soon des Ludrapourisen",
            "locator": _loc("DR1680", "docs/DR/DR1680.md", "mede seecker origineel Maleyts Lriellie van den Radja Jamby, soon des Ludrapourisen"),
            "note": f"{MARK} Atestasi gelar Keyser Indrapura pada DR 1680.",
        },
        {
            "edge_id": "SE:SULTHAN_MAMET_CHIA_1681_KURSI",
            "kind": "MEMBAWAHI",
            "from_id": "H:SULTHAN_MAMET_CHIA_INDRAPURA_1681",
            "to_id": "SEAT:INDRAPURA_MENJUTA:KEYSER_INDRAPURA",
            "confidence": "HIGH",
            "quote": "keyser van Indrapoura, en Jang de Pertuan Sulthan Besaar,",
            "locator": _loc("CD3", "docs/cd/CD3.md", "keyser van Indrapoura, en Jang de Pertuan Sulthan Besaar,"),
            "note": f"{MARK} Atestasi Jang de Pertuan Sultan Mamet-chia, keyser van Indrapoura pada akta 27 Feb 1681.",
        },
        {
            "edge_id": "SE:KEYSER_MAMETCHIA_1689_KURSI",
            "kind": "MEMBAWAHI",
            "from_id": "H:KEYSER_MAMETCHIA_MAJUTTE_1689",
            "to_id": "SEAT:INDRAPURA_MENJUTA:KEYSER_INDRAPURA",
            "confidence": "HIGH",
            "quote": "Den Keyser Mametchia blijft nog op Majutte en Radja Adil neemt de regeringe",
            "locator": _loc("GM05", "docs/GM/GeneraleMissiven_5.md", "Den Keyser Mametchia blijft nog op Majutte en Radja Adil neemt de regeringe"),
            "note": f"{MARK} Atestasi Keyser Mametchia saat berada di Majutte (1689).",
        },
        {
            "edge_id": "SE:SULTHAN_AFGEWEKEN_1692_KURSI",
            "kind": "MEMBAWAHI",
            "from_id": "H:SULTHAN_INDRAPOERA_AFGEWEKEN_1692",
            "to_id": "SEAT:INDRAPURA_MENJUTA:KEYSER_INDRAPURA",
            "confidence": "MEDIUM",
            "quote": "geweken Sulthan van Indrapoura tegen Majutta ende de Engelse vrunden aldaar",
            "locator": _loc("GM05", "docs/GM/GeneraleMissiven_5.md", "geweken Sulthan van Indrapoura tegen Majutta ende de Engelse vrunden aldaar"),
            "note": f"{MARK} Sultan Indrapura yang menyingkir pada GM V 1692 (tidak disebut nama diri).",
        },
        {
            "edge_id": "SE:RADJA_CHELEMAN_MAJUTTA_1687_KURSI",
            "kind": "MEMBAWAHI",
            "from_id": "H:RADJA_CHELEMAN_MAJUTTA_1687",
            "to_id": "SEAT:INDRAPURA_MENJUTA:MENJUTA_PERANTARA",
            "confidence": "HIGH",
            "quote": "dat de radjas cheleman van majutta bij hem Was gekomen",
            "locator": _loc("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0077.txt", "dat de radjas cheleman van majutta bij hem Was gekomen"),
            "note": f"{MARK} Perantara asal Menjuta pada Jan 1687.",
        },
        {
            "edge_id": "SE:JDP_MAJUTTE_1689_KURSI",
            "kind": "MEMBAWAHI",
            "from_id": "H:JDP_MAJUTTE_1689",
            "to_id": "SEAT:INDRAPURA_MENJUTA:MENJUTA_PERANTARA",
            "confidence": "HIGH",
            "quote": "Majutte met eenige Bouginesen en Macassaren etc. aangekomen en bij den Keyser",
            "locator": _loc("GM05", "docs/GM/GeneraleMissiven_5.md", "Majutte met eenige Bouginesen en Macassaren etc. aangekomen en bij den Keyser"),
            "note": f"{MARK} Kedatangan Jang di Pertuan dari Silebar ke Majutte pada 1689.",
        },
        {
            "edge_id": "SE:JDP_NANG_SATIE_1687_PAINAN",
            "kind": "MEMBAWAHI",
            "from_id": "H:JDP_NANG_SATIE_1687",
            "to_id": "SEAT:PAINAN_AKTA_1687:KONTRAK_JDP",
            "confidence": "HIGH",
            "quote": "sloten tusschen Jang de pertuang nang satie, Jang",
            "locator": _loc("CD3", "docs/cd/CD3.md", "sloten tusschen Jang de pertuang nang satie, Jang"),
            "note": f"{MARK} Penanda tangan pertama pada Akta Painan 23 Jan 1687.",
        },
        {
            "edge_id": "SE:JDP_NANG_MOEDA_1687_PAINAN",
            "kind": "MEMBAWAHI",
            "from_id": "H:JDP_NANG_MOEDA_1687",
            "to_id": "SEAT:PAINAN_AKTA_1687:KONTRAK_JDP",
            "confidence": "HIGH",
            "quote": "du pertuang nang moeda,*) ende de vier jongst aan­",
            "locator": _loc("CD3", "docs/cd/CD3.md", "du pertuang nang moeda,*) ende de vier jongst aan­"),
            "note": f"{MARK} Penanda tangan kedua pada Akta Painan 23 Jan 1687.",
        },
    ]


def build_holders():
    return [
        {
            "holder_id": "H:KEYSER_MAMETCHIA_MAJUTTE_1689",
            "holder_kind": "TITLED_AT_TIME",
            "identity_status": "UNRESOLVED",
            "period": "1689",
            "place_hint": "Majutte (Menjuta)",
            "polity": "INDRAPURA",
            "source_form": "Keyser Mametchia op Majutte",
            "title_line_id": "TITLE:KEYSER_INDRAPOERA",
            "evidence": [
                _ev("GM05", "docs/GM/GeneraleMissiven_5.md", "Majutte met eenige Bouginesen en Macassaren etc. aangekomen en bij den Keyser"),
                _ev("GM05", "docs/GM/GeneraleMissiven_5.md", "Mametchia ende de mantrys van Majutte genegentlyk ontfangen was."),
                _ev("GM05", "docs/GM/GeneraleMissiven_5.md", "Den Keyser Mametchia blijft nog op Majutte en Radja Adil neemt de regeringe"),
            ],
            "note": (
                f"{MARK} Pemegang gelar Keyser Indrapura yang pada 1689 bermukim di Majutte dan menyambut rombongan Jang di Pertuan dari Silebar "
                "sementara Radja Adil menjalankan pemerintahan di Indrapura (GM V hlm. 324–325). Hanya berstatus CANDIDATE terhadap H:SULTHAN_MAMET_CHIA_INDRAPURA_1681."
            ),
        },
        {
            "holder_id": "H:RADJA_ADIL_INDRAPURA_1689",
            "holder_kind": "NAMED_UNBOUND",
            "identity_status": "UNRESOLVED",
            "period": "1689",
            "place_hint": "Indrapoura",
            "polity": "INDRAPURA",
            "source_form": "Radja Adil (regeringe op Indrapoura)",
            "title_line_id": None,
            "evidence": [
                _ev("GM05", "docs/GM/GeneraleMissiven_5.md", "Den Keyser Mametchia blijft nog op Majutte en Radja Adil neemt de regeringe"),
                _ev("GM05", "docs/GM/GeneraleMissiven_5.md", "waar op Indrapoura."),
            ],
            "note": (
                f"{MARK} Pemegang kendali pemerintahan di Indrapura pada 1689 ketika Keyser Mametchia berada di Majutte (GM V hlm. 325). "
                "Dipisahkan dari atestasi Radja Adil tahun 1682 (H:RADJA_ADIL_1682)."
            ),
        },
        {
            "holder_id": "H:JDP_MAJUTTE_1689",
            "holder_kind": "TITLED_AT_TIME",
            "identity_status": "UNRESOLVED",
            "period": "1689",
            "place_hint": "Majutte (Menjuta)",
            "polity": "MINANGKABAU",
            "source_form": "Jang di Pertuan (van Zillebar na Majutte)",
            "title_line_id": "TITLE:JANG_DE_PERTUAN",
            "evidence": [
                _ev("GM05", "docs/GM/GeneraleMissiven_5.md", "( ook al is de rijksbestuurder bereid hen aan te voeren; Jang di Pertuan"),
                _ev("GM05", "docs/GM/GeneraleMissiven_5.md", "Majutte met eenige Bouginesen en Macassaren etc. aangekomen en bij den Keyser"),
                _ev("GM05", "docs/GM/GeneraleMissiven_5.md", "Mametchia ende de mantrys van Majutte genegentlyk ontfangen was."),
            ],
            "note": (
                f"{MARK} Tokoh bergelar Jang di Pertuan yang pada 1689 menyingkir dari Silebar/Bengkulu menuju Majutte bersama pengikut Bugis dan Makassar "
                "lalu diterima baik oleh Keyser Mametchia dan mantri Majutte (GM V hlm. 324). Konteks literatur sekunder Wells (1970 hlm. 58–61) mengaitkannya "
                "dengan Ahmad Shah / Raja Sakti, namun tetap dipisah sebagai simpul tahun 1689 dan tidak ditautkan di holder_links ke H:JDP_PRETENDER_1686."
            ),
        },
        {
            "holder_id": "H:SIRY_PADO_PIAMANPARE_1687",
            "holder_kind": "NAMED_UNBOUND",
            "identity_status": "UNRESOLVED",
            "period": "1687",
            "place_hint": "Piamanpare (Sapuluh Buah Banda)",
            "polity": "BANDAR_X",
            "source_form": "Siry Pado, Koningsken van Piamanpare",
            "title_line_id": None,
            "evidence": [
                _ev("GM05", "docs/GM/GeneraleMissiven_5.md", "Door instigatie van eenen Siry Pado, Koningsken van Piamanpare, onder [de]"),
                _ev("GM05", "docs/GM/GeneraleMissiven_5.md", "de Radjas Doa Chelas [was] verweckt, daar hij 't mede zoo verre bragt, dat deselve,"),
            ],
            "note": (
                f"{MARK} Penguasa Piamanpare (salah satu tempat niaga timah/Sapuluh Buah Banda) pada GM V 23 Des 1687 hlm. 135 yang disebut menghasut/menggerakkan "
                "kekisruhan bersama Radjas Doa Chelas. Dipadankan sebagai CANDIDATE dengan H:RADJA_PIAMAN_PARA_BANDAR_X_1686 di NA 8492 f.0068."
            ),
        },
    ]


def build_holder_links():
    return [
        {
            "link_id": "LK:DUACHELAS_1687_JDP_NANG_SATIE_PAINAN",
            "link_type": "POSSIBLE_SAME_HOLDER",
            "a": "H:RADJAS_DUACHELAS_LIMO_KAUM_1686_1687",
            "b": "H:JDP_NANG_SATIE_1687",
            "status": "CANDIDATE",
            "basis": (
                "Paralel klausa-demi-klausa instruksi kontrak tipuan VOC di Painan (NA 8492 f.0079 L6-34; f.0078: tiba di Painan 20 Jan 1687 di rumah Radja Caroou) "
                "dengan Akta CDXCVII 23 Jan 1687 di Painan (saksi Radja Carbauw); pemetaan individu cegam gam/celikan ke nang satie tidak dinyatakan (bukan identitas)."
            ),
        },
        {
            "link_id": "LK:DUACHELAS_1687_JDP_NANG_MOEDA_PAINAN",
            "link_type": "POSSIBLE_SAME_HOLDER",
            "a": "H:RADJAS_DUACHELAS_LIMO_KAUM_1686_1687",
            "b": "H:JDP_NANG_MOEDA_1687",
            "status": "CANDIDATE",
            "basis": (
                "Paralel klausa-demi-klausa instruksi kontrak tipuan VOC di Painan (NA 8492 f.0079 L6-34) dengan Akta CDXCVII 23 Jan 1687 di Painan; "
                "pemetaan individu cegam gam/celikan ke nang moeda tidak dinyatakan (bukan identitas)."
            ),
        },
        {
            "link_id": "LK:PIAMAN_PARA_1686_SIRY_PADO_1687",
            "link_type": "POSSIBLE_SAME_HOLDER",
            "a": "H:RADJA_PIAMAN_PARA_BANDAR_X_1686",
            "b": "H:SIRY_PADO_PIAMANPARE_1687",
            "status": "CANDIDATE",
            "basis": (
                "NA 8492 f.0068 (radja piaman para membawa radjas duachelas ke pesisir) sejajar dengan GM V hlm. 135 (Siry Pado, Koningsken van Piamanpare, "
                "menggerakkan Radjas Doa Chelas); status CANDIDATE karena nama diri Siry Pado hanya muncul di GM V."
            ),
        },
        {
            "link_id": "LK:SULTHAN_MAMET_CHIA_1681_KEYSER_MAMETCHIA_1689",
            "link_type": "POSSIBLE_SAME_HOLDER",
            "a": "H:SULTHAN_MAMET_CHIA_INDRAPURA_1681",
            "b": "H:KEYSER_MAMETCHIA_MAJUTTE_1689",
            "status": "CANDIDATE",
            "basis": (
                "Sama-sama menyandang gelar Keyser Indrapura dan unsur nama Mamet-chia/Mametchia (1681 di Indrapura, 1689 di Majutte); "
                "tetap berstatus CANDIDATE tanpa penyatuan individu biologis."
            ),
        },
    ]


def apply(raw):
    seed = json.loads(raw)

    new_structs = build_structures()
    mine_s = {s["structure_id"] for s in new_structs}
    seed["structures"] = [s for s in (seed.get("structures") or []) if s["structure_id"] not in mine_s]
    seed["structures"].extend(new_structs)
    seed["structures"].sort(key=lambda x: x["structure_id"])

    new_seats = build_seats()
    mine_seats = {s["seat_id"] for s in new_seats}
    seed["seats"] = [s for s in (seed.get("seats") or []) if s["seat_id"] not in mine_seats]
    seed["seats"].extend(new_seats)
    seed["seats"].sort(key=lambda x: x["seat_id"])

    new_edges = build_struct_edges()
    mine_se = {e["edge_id"] for e in new_edges}
    seed["structure_edges"] = [e for e in (seed.get("structure_edges") or []) if e["edge_id"] not in mine_se]
    seed["structure_edges"].extend(new_edges)
    seed["structure_edges"].sort(key=lambda x: x["edge_id"])

    new_holders = build_holders()
    mine_h = {h["holder_id"] for h in new_holders}
    taken_h = {h["holder_id"] for h in seed["holders"] if not (h.get("note") or "").startswith(MARK)}
    assert not (mine_h & taken_h), f"Holder ID bentrok: {mine_h & taken_h}"
    seed["holders"] = [h for h in seed["holders"] if h["holder_id"] not in mine_h]
    seed["holders"].extend(new_holders)
    seed["holders"].sort(key=lambda x: x["holder_id"])

    new_links = build_holder_links()
    mine_l = {l["link_id"] for l in new_links}
    seed["holder_links"] = [l for l in (seed.get("holder_links") or []) if l["link_id"] not in mine_l]
    seed["holder_links"].extend(new_links)
    seed["holder_links"].sort(key=lambda x: x["link_id"])

    errs = S.validate(seed)
    assert not errs, f"Validasi gagal: {errs}"
    return S.canonical_dumps(seed)


if __name__ == "__main__":
    raw = SEED.read_text(encoding="utf-8")
    out = apply(raw)
    if out != raw:
        SEED.write_text(out, encoding="utf-8")
    data = json.loads(out)
    print(f"structures={len(data['structures'])} seats={len(data['seats'])} struct_edges={len(data['structure_edges'])} holders={len(data['holders'])} holder_links={len(data['holder_links'])}")
