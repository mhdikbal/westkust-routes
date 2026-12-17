"""Integrasi polarisasi pedalaman 1686-1721 ke Ranji 3D:
Limo Kaum (limo kouwen / Limacaon sebagai 'het tegen wigt ... van minancabou'),
Radjas Duachelas (Segangam & Selika, hipotesis leksikal: Rajo Duo Selo),
Radja Piaman Para (Bandar X), Radja Cheleman van Majutta (Menjuta), serta poros
Jang depertuan Indermasyah & Radja Soeroeassa (Minangkabau-Suruaso).

Idempoten: python3 -B tools/adat_tree/add_limo_kaum_duachelas_indermasyah_1686_1721.py"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
MARK = "[LimoKaumDuachelas1686-1721]"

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
            "structure_id": "STRUCT:LIMO_KAUM",
            "label": "Limo Kaum (limo kouwen / Limacaon — penyeimbang struktural Minangkabau–Suruaso)",
            "gloss_status": "HYPOTHESIS_RESEARCHER",
            "researcher_gloss": (
                "Negeri induk pedalaman (Limo Kaum / limo kouwen) yang dalam laporan VOC 1687 disebut menjaga "
                "perimbangan kuasa terhadap Minangkabau–Suruaso ('het tegen wigt ... van minancabou') dan pada 1721 dilaporkan berperang dengan Suruaso (GM VII)"
            ),
            "note": (
                f"{MARK} Laporan VOC 11 Mar 1687 (NA 8492 f.0068, HTR_DIVERIFIKASI_PENELITI — audit silang GM V/CD3; citra scan NA belum dicek) memposisikan 'limo kouwen' bersama negeri bawahannya "
                "sebagai penyeimbang kekuasaan Minangkabau–Suruaso, serta menjadi induk pelindung 'radjas duachelas' (Segangam & Selika). "
                "Lebih dari tiga dekade kemudian, GM VII 31 Mar & 30 Nov 1721 (hlm. 540, 564) melaporkan perang terbuka antara rakyat Radja Soeroeassa dan 'die van Limacaon'. "
                "Pembanding naskah adat lokal: Undang-Undang Adat Lembaga Minangkabau (L3554-3556) menempatkan 'Limo Kaum dua belas Koto' sebagai poros Laras Caniago."
            ),
            "evidence": [
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0068.txt", "negorijen limo kouwen sorteeren, en zijn uijt haer"),
                _ev("GM07", "docs/GM/GeneraleMissiven_7.md", "schen sijne volkeren en die van Limacaon ')."),
            ],
        },
        {
            "structure_id": "STRUCT:PAGARUYUNG_SURUASO",
            "label": "Poros Minangkabau–Suruaso & Sekutu (Padang Ganting, Sungai Tarab, Batipuah)",
            "gloss_status": "SOURCE_STATED",
            "researcher_gloss": (
                "Dua negeri warisan Jang depertuan Indermasyah (Minangkabau & Suruaso) beserta tiga sekutu utamanya "
                "(Padang Ganting, Sungai Tarab, Batipuah) menurut laporan VOC 11 Mar 1687"
            ),
            "note": (
                f"{MARK} Dalam laporan VOC 11 Mar 1687 (NA 8492 f.0068, HTR_DIVERIFIKASI_PENELITI — audit silang GM V/CD3; citra scan NA belum dicek), Minangkabau ('minancabou') dan Suruaso ('sourouassa') "
                "dinyatakan sebagai dua negeri milik turun-temurun 'Jang depertuan inder matchahij', sedangkan Padang Ganting, Sungai Tarab ('songj trap'), "
                "dan Batipuah ('batipo') merupakan sekutu ('bondgenooten en toegenegene vrinden'). Balasan Padang 6 Apr 1687 (NA 8492 f.0218) memakai cap bundar hitam bertulis putih "
                "'geslagte van iskander zoulcarnaim' untuk 'Jang de pertuan Indermatsiha'. Poros Suruaso kembali berhadapan dengan Limo Kaum pada GM VII 1721."
            ),
            "evidence": [
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0068.txt", "zijn die Jang depertuan inder matchahij (dat is den keijser"),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0068.txt", "de Negorijen padang-=ganting songj trap en batipo zijn"),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0218.txt", "Indermatsiha etc."),
            ],
        },
    ]


def build_seats():
    return [
        {
            "seat_id": "SEAT:LIMO_KAUM:NEGERI_BAWAHAN",
            "structure_id": "STRUCT:LIMO_KAUM",
            "label": "Negeri-negeri kecil di bawah perlindungan induk Limo Kaum",
            "designation_kind": "DESIGNASI_TOPONIMIK",
            "individual_identity_claimed": False,
            "source_forms": ["cleene negorijen ... onder de hooft negorijen limo kouwen", "die van Limacaon"],
            "gloss_status": "HYPOTHESIS_RESEARCHER",
            "researcher_gloss": "Negeri-negeri kecil di bawah perlindungan induk Limo Kaum",
            "note": (
                f"{MARK} Penunjukan menurut tempat ('onder de hooft negorijen limo kouwen sorteeren', NA 8492 f.0068 L2-6): "
                "berpasukan sedikit dan bergantung pada perlindungan induk Limo Kaum."
            ),
            "evidence": [
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0068.txt", "negorijen limo kouwen sorteeren, en zijn uijt haer"),
            ],
        },
        {
            "seat_id": "SEAT:PAGARUYUNG_SURUASO:JANG_DEPERTUAN",
            "structure_id": "STRUCT:PAGARUYUNG_SURUASO",
            "label": "Kedudukan warisan Jang depertuan di Minangkabau dan Suruaso",
            "designation_kind": "JABATAN_ADAT_BERTEMPAT",
            "individual_identity_claimed": False,
            "source_forms": ["Jang depertuan inder matchahij", "Jang de pertuan Indermatsiha", "Radja Soeroeassa"],
            "gloss_status": "SOURCE_STATED",
            "researcher_gloss": "Kedudukan warisan Jang depertuan di Minangkabau dan Suruaso",
            "note": (
                f"{MARK} Kedudukan yang menurut laporan 11 Mar 1687 (NA 8492 f.0068 L12-14) mewarisi negeri Minangkabau dan Suruaso, "
                "berlanjut pada sebutan Radja Soeroeassa (GM VII 1721) tanpa mengasumsikan satu orang yang menetap."
            ),
            "evidence": [
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0068.txt", "zijn die Jang depertuan inder matchahij (dat is den keijser"),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0218.txt", "geslagte van iskander zoulcarnaim"),
            ],
        },
    ]


def build_struct_edges():
    return [
        {
            "edge_id": "SE:DUACHELAS_DI_BAWAH_LIMO_KAUM",
            "kind": "MEMBAWAHI",
            "from_id": "H:RADJAS_DUACHELAS_LIMO_KAUM_1686_1687",
            "to_id": "SEAT:LIMO_KAUM:NEGERI_BAWAHAN",
            "confidence": "HIGH",
            "quote": "negorijen limo kouwen sorteeren, en zijn uijt haer",
            "locator": _loc("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0068.txt", "negorijen limo kouwen sorteeren, en zijn uijt haer"),
            "note": f"{MARK} Laporan VOC 11 Mar 1687 (NA 8492 f.0068) menempatkan radjas duachelas (Segangam & Selika) di bawah induk Limo Kaum (berbeda dari varian GM V 13 Des 1686 yang menyebut 'twee neven' berizin ke atas Jambi).",
        },
        {
            "edge_id": "SE:KOLEKTIF_LIMO_KAUM_1721_KURSI",
            "kind": "MEMBAWAHI",
            "from_id": "H:KOLEKTIF_LIMO_KAUM_1721",
            "to_id": "SEAT:LIMO_KAUM:NEGERI_BAWAHAN",
            "confidence": "HIGH",
            "quote": "schen sijne volkeren en die van Limacaon ').",
            "locator": _loc("GM07", "docs/GM/GeneraleMissiven_7.md", "schen sijne volkeren en die van Limacaon ')."),
            "note": f"{MARK} Menautkan atestasi konflik Limo Kaum ('die van Limacaon') 1721 pada GM VII ke struktur Limo Kaum.",
        },
        {
            "edge_id": "SE:INDERMASYAH_1687_KURSI_SURUASO",
            "kind": "MEMBAWAHI",
            "from_id": "H:JDP_INDERMASYAH_SURUASO_1687",
            "to_id": "SEAT:PAGARUYUNG_SURUASO:JANG_DEPERTUAN",
            "confidence": "HIGH",
            "quote": "zijn die Jang depertuan inder matchahij (dat is den keijser",
            "locator": _loc("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0068.txt", "zijn die Jang depertuan inder matchahij (dat is den keijser"),
            "note": f"{MARK} Menautkan Jang depertuan inder matchahij (1687) ke kedudukan warisan Minangkabau–Suruaso.",
        },
        {
            "edge_id": "SE:RADJA_SOEROEASSA_1721_KURSI_SURUASO",
            "kind": "MEMBAWAHI",
            "from_id": "H:RADJA_SOEROEASSA_MINANGKABAU_1721",
            "to_id": "SEAT:PAGARUYUNG_SURUASO:JANG_DEPERTUAN",
            "confidence": "MEDIUM",
            "quote": "Van de Manincaboesen Prins Radja Soeroeassa was in het gepasseerde jaar geen ge-",
            "locator": _loc("GM07", "docs/GM/GeneraleMissiven_7.md", "Van de Manincaboesen Prins Radja Soeroeassa was in het gepasseerde jaar geen ge-"),
            "note": f"{MARK} Menautkan atestasi Radja Soeroeassa (1721) di GM VII ke kedudukan Minangkabau–Suruaso; tidak menautkan sebagai satu individu dengan pemegang 1687.",
        },
    ]


def build_holders():
    return [
        {
            "holder_id": "H:RADJAS_DUACHELAS_LIMO_KAUM_1686_1687",
            "holder_kind": "COLLECTIVE_SPEAKER",
            "identity_status": "UNRESOLVED",
            "period": "1686-1687",
            "place_hint": "Limo Kaum (limo kouwen)",
            "polity": "MINANGKABAU",
            "source_form": "Radjas Dua Selas / radjas duachelas (cegam gam en celikan)",
            "title_line_id": None,
            "evidence": [
                _ev("GM05", "docs/GM/GeneraleMissiven_5.md", "hebben geprocureert, hoewel van twee zoogenoemde Radjas Dua Selas'), die uyt"),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0068.txt", "negorijen limo kouwen sorteeren, en zijn uijt haer"),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0218.txt", "uE maj=ts stad sonder de persoonen cegam gam en celikan"),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0218.txt", "rijck onder de Naem van radjas duachelas uijtgaven, en dese"),
            ],
            "note": (
                f"{MARK} Hipotesis leksikal peneliti: Rajo Duo Selo. Dua tokoh bernama 'cegam gam en celikan' (Segangam & Selika) dengan dua varian asal di korpus VOC: "
                "(a) GM V 13 Des 1686 hlm. 52 (KORPUS_CETAK): disebut dua kemenakan yang berizin mengunjungi kerabat di atas Jambi; "
                "(b) NA 8492 f.0068 L2-35 (11 Mar 1687, HTR_DIVERIFIKASI_PENELITI — audit silang GM V/CD3; citra scan NA belum dicek): disebut penguasa negeri kecil di bawah induk 'limo kouwen' (Limo Kaum) yang dijemput ke pesisir oleh radja piaman para "
                "dan dijanjikan EIC kontrak dagang/hadiah 1.000 rd di Batang Kapas–Sapoeloeh Boeah Bandar (mengaku 'Keysers van Manicabo', ditolak surat dari Sungai Pagu f.0069 & didenda Ponglous van songij pago f.0077). "
                "Radja Cheleman dari Majutta sempat menjadi perantara cincin ke Batang Kapas (f.0077 L36-39), sebelum keduanya dibekuk VOC di rumah Panglima Sirij Narra Salido pada 27 Jan 1687 (f.0078) dan dideportasi ke Batavia. "
                "Sezaman (1686-1687) dengan H:JDP_PRETENDER_1686 (Ahmad Shah / Raja Sakti di Belitung–Lampung–Bengkulu–Menjuta), namun dicatat terpisah."
            ),
        },
        {
            "holder_id": "H:JDP_INDERMASYAH_SURUASO_1687",
            "holder_kind": "TITLED_AT_TIME",
            "identity_status": "UNRESOLVED",
            "period": "1687",
            "place_hint": "Suruaso (sourouassa)",
            "polity": "MINANGKABAU",
            "source_form": "Jang depertuan inder matchahij / Jang de pertuan Indermatsiha",
            "title_line_id": "TITLE:JANG_DE_PERTUAN",
            "evidence": [
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0068.txt", "zijn die Jang depertuan inder matchahij (dat is den keijser"),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0218.txt", "Indermatsiha etc."),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0218.txt", "geslagte van iskander zoulcarnaim"),
            ],
            "note": (
                f"{MARK} Pemegang gelar Jang de Pertuan yang menguasai negeri warisan Minangkabau dan Suruaso dengan sekutu Padang Ganting, Sungai Tarab, dan Batipuah (11 Mar 1687, NA 8492 f.0068). "
                "Melalui duta Masaradja Laxamana dan balasan Padang 6 Apr 1687 (f.0218, cap hitam bertulis putih keturunan Iskandar Zulkarnain), memerintahkan penangkapan 'cegam gam en celikan'. "
                "Terpisah dari penuntut lain pada dekade yang sama (H:RADJAS_DUACHELAS_LIMO_KAUM_1686_1687 dan H:JDP_PRETENDER_1686)."
            ),
        },
        {
            "holder_id": "H:RADJA_PIAMAN_PARA_BANDAR_X_1686",
            "holder_kind": "NAMED_UNBOUND",
            "identity_status": "UNRESOLVED",
            "period": "1686",
            "place_hint": "Sapuluh Buah Banda (Priamanpare / Piaman Para)",
            "polity": "BANDAR_X",
            "source_form": "radja piaman para",
            "title_line_id": None,
            "evidence": [
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0068.txt", "En gemerckt den radja piaman para een strand Heer"),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0068.txt", "Piaman Para de radjas druackelas aengesogt en inde benede"),
            ],
            "note": (
                f"{MARK} Penguasa pesisir ('een strand Heer onder de sapoelaboubandaers') yang berkontrak dengan Sultan Indrapura dan EIC serta mendaki pegunungan untuk membawa 'radjas duachelas' "
                "ke Batang Kapas–Sapoeloeh Boeah Bandar pada 1686 (NA 8492 f.0068 L19-30); digantikan oleh Sultan Bassaar pada Mei 1686 menurut f.0069 L28-33."
            ),
        },
        {
            "holder_id": "H:RADJA_CHELEMAN_MAJUTTA_1687",
            "holder_kind": "NAMED_UNBOUND",
            "identity_status": "UNRESOLVED",
            "period": "1687",
            "place_hint": "Majutta (Menjuta)",
            "polity": "OTHER",
            "source_form": "de radjas cheleman van majutta",
            "title_line_id": None,
            "evidence": [
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0077.txt", "dat de radjas cheleman van majutta bij hem Was gekomen"),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0077.txt", "met een ringetje vande radjas duackelas tot teecken dat tot"),
            ],
            "note": (
                f"{MARK} Tokoh asal Menjuta ('majutta') yang pada Januari 1687 (NA 8492 f.0077 L35-40) mendatangi panji VOC di Batang Kapas sambil membawa cincin kecil "
                "dari radjas duachelas sebagai tanda kesediaan berunding di Kotatowa."
            ),
        },
        {
            "holder_id": "H:KOLEKTIF_LIMO_KAUM_1721",
            "holder_kind": "COLLECTIVE_SPEAKER",
            "identity_status": "UNRESOLVED",
            "period": "1721",
            "place_hint": "Limo Kaum (Limacaon)",
            "polity": "MINANGKABAU",
            "source_form": "die van Limacaon",
            "title_line_id": None,
            "evidence": [
                _ev("GM07", "docs/GM/GeneraleMissiven_7.md", "schen sijne volkeren en die van Limacaon ')."),
                _ev("GM07", "docs/GM/GeneraleMissiven_7.md", "te Padang. mogelijk wegens een oorlog tussen Minangkabau en Limakaum: Radja Pasisir, Ko"),
            ],
            "note": (
                f"{MARK} Pihak kolektif Limo Kaum ('die van Limacaon' / 'Limakaum') pada GM VII 31 Mar & 30 Nov 1721 (hlm. 540, 564) "
                "yang dilaporkan sedang berperang dengan rakyat Radja Soeroeassa sehingga menghalangi perutusan Suruaso ke Padang."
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

    errs = S.validate(seed)
    assert not errs, f"Validasi gagal: {errs}"
    return S.canonical_dumps(seed)


if __name__ == "__main__":
    raw = SEED.read_text(encoding="utf-8")
    out = apply(raw)
    if out != raw:
        SEED.write_text(out, encoding="utf-8")
    data = json.loads(out)
    print(f"structures={len(data['structures'])} seats={len(data['seats'])} struct_edges={len(data['structure_edges'])} holders={len(data['holders'])}")
