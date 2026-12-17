"""Integrasi pemerintahan ganda Salido (Hooge Raad 4 suku + Panglima), tiga penguasa penyerah wilayah (Bayang, Indrapura, Tarusan 1667/1681),
pemisahan Daton Siri Nara (Salido) vs Radja Carbouw / Sultan Sampourna (Painan), dan kolektif Batang Kapas (1687) ke Ranji 3D.

Idempoten: python3 -B tools/adat_tree/add_salido_dual_governance_1667_1687.py"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
MARK = "[DualGov1667-1687]"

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
            "structure_id": "STRUCT:SALIDO_HOOGE_RAAD",
            "label": "Hooge Raad der Sapoelo Boabandaars di Salido (VOC + Panglima + 4 Pengulu Suku)",
            "gloss_status": "SOURCE_STATED",
            "researcher_gloss": "Dewan pemerintahan ganda Salido–Banda Sapuluah (VOC sebagai presidie, Panglima sebagai vicepreses, dan 4 pangulu suku asal Bandar X di Salido)",
            "evidence": [
                _ev("CD3", "docs/CD/CD3.md", "pounglous uyt de soucos of 4 geslagten, als Maleyo, Tigalares."),
                _ev("CD3", "docs/CD/CD3.md", "gen souverain de presidie heeft, die een panglima tot desen raad"),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0262.txt", "de 4 panigious uijt de soucas en 4 geslagten als maleijo, tiga„"),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0262.txt", "Panglima tot desen raad als vice press gelieft te qualificeren"),
            ],
        }
    ]


def build_seats():
    return [
        {
            "seat_id": "SEAT:SALIDO:PANGLIMA",
            "structure_id": "STRUCT:SALIDO_HOOGE_RAAD",
            "label": "Panglima tot Sillida (Vicepreses Hooge Raad; bukan poetjoek adat)",
            "designation_kind": "JABATAN_ADAT_BERTEMPAT",
            "individual_identity_claimed": False,
            "source_forms": ["panglima", "vicepreses", "vice press"],
            "gloss_status": "HYPOTHESIS_RESEARCHER",
            "note": (
                f"{MARK} Jabatan panglima di Salido yang ditetapkan VOC sebagai wakil ketua (vicepreses) di bawah VOC (presidie) dalam Pasal 4 Acte van Submissie 24 Jun 1687. "
                "Perbandingan Westenenk: nagari ba ampek soekoe lazimnya memiliki panghoeloe kaampe soekoe dengan atau tanpa poetjoek adat; "
                "dalam Hooge Raad bentukan VOC, posisi puncak diisi pejabat VOC dan Panglima, bukan poetjoek adat."
            ),
            "evidence": [
                _ev("CD3", "docs/CD/CD3.md", "gen souverain de presidie heeft, die een panglima tot desen raad"),
                _ev("CD3", "docs/CD/CD3.md", "als vicepreses gelieft te qualificeren, om alle saaken van gewigte,"),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0262.txt", "Panglima tot desen raad als vice press gelieft te qualificeren"),
                _ev("LIT-WESTENENK", "docs/westenenk_nagari.md", "kan zijn een der vier  sóekoehoofden;  hjj  kan  ook  buiten hén"),
            ],
        },
        {
            "seat_id": "SEAT:SALIDO:MALEYO",
            "structure_id": "STRUCT:SALIDO_HOOGE_RAAD",
            "label": "Pengulu Suku Maleyo / Melayu di Sillida (Anggota 4 Geslagten Hooge Raad)",
            "designation_kind": "JABATAN_ADAT_BERTEMPAT",
            "individual_identity_claimed": False,
            "source_forms": ["Maleyo", "maleijo"],
            "gloss_status": "SOURCE_STATED",
            "note": (
                f"{MARK} Kursi salah satu dari empat pengulu suku asal Bandar Sapuluah (4 pounglous uyt de soucos of 4 geslagten) "
                "yang diwajibkan bermukim dan bersidang tetap di Salido sejak 1687 serta memperoleh alokasi 1 coijang garam dan geregtigheijt bersama 4 pengulu Salido."
            ),
            "evidence": [
                _ev("CD3", "docs/CD/CD3.md", "pounglous uyt de soucos of 4 geslagten, als Maleyo, Tigalares."),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0262.txt", "de 4 panigious uijt de soucas en 4 geslagten als maleijo, tiga„"),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0281.txt", "1 d.o aende 4 pongleus der ampatsoucas."),
                _ev("LIT-WESTENENK", "docs/westenenk_nagari.md", "of panghoeloe soekoe (aclat),"),
            ],
        },
        {
            "seat_id": "SEAT:SALIDO:TIGALARES",
            "structure_id": "STRUCT:SALIDO_HOOGE_RAAD",
            "label": "Pengulu Suku Tigalares / Tiga Lareh di Sillida (Anggota 4 Geslagten Hooge Raad)",
            "designation_kind": "JABATAN_ADAT_BERTEMPAT",
            "individual_identity_claimed": False,
            "source_forms": ["Tigalares", "tiga„ Taris"],
            "gloss_status": "SOURCE_STATED",
            "note": f"{MARK} Kursi suku Tiga Lareh dalam representasi 4 suku Bandar Sapuluah di Hooge Raad Salido (1687); ejaan HTR terpotong baris 'tiga„ / Taris'.",
            "evidence": [
                _ev("CD3", "docs/CD/CD3.md", "pounglous uyt de soucos of 4 geslagten, als Maleyo, Tigalares."),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0262.txt", "Taris, Pannij en Campeij tot Zilleda residerende voor"),
            ],
        },
        {
            "seat_id": "SEAT:SALIDO:PANNY",
            "structure_id": "STRUCT:SALIDO_HOOGE_RAAD",
            "label": "Pengulu Suku Panny / Panai di Sillida (Anggota 4 Geslagten Hooge Raad)",
            "designation_kind": "JABATAN_ADAT_BERTEMPAT",
            "individual_identity_claimed": False,
            "source_forms": ["Panny", "Pannij"],
            "gloss_status": "SOURCE_STATED",
            "note": f"{MARK} Kursi suku Panai dalam representasi 4 suku Bandar Sapuluah di Hooge Raad Salido (1687).",
            "evidence": [
                _ev("CD3", "docs/CD/CD3.md", "Panny en Campey, tot Sillida residerende voor gecommitteerde,"),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0262.txt", "Taris, Pannij en Campeij tot Zilleda residerende voor"),
            ],
        },
        {
            "seat_id": "SEAT:SALIDO:CAMPEY",
            "structure_id": "STRUCT:SALIDO_HOOGE_RAAD",
            "label": "Pengulu Suku Campey / Kampai di Sillida (Anggota 4 Geslagten Hooge Raad)",
            "designation_kind": "JABATAN_ADAT_BERTEMPAT",
            "individual_identity_claimed": False,
            "source_forms": ["Campey", "Campeij"],
            "gloss_status": "SOURCE_STATED",
            "note": f"{MARK} Kursi suku Kampai dalam representasi 4 suku Bandar Sapuluah di Hooge Raad Salido (1687).",
            "evidence": [
                _ev("CD3", "docs/CD/CD3.md", "Panny en Campey, tot Sillida residerende voor gecommitteerde,"),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0262.txt", "Taris, Pannij en Campeij tot Zilleda residerende voor"),
            ],
        },
    ]


def build_struct_edges():
    return [
        {
            "edge_id": "SE:SALIDO_HOOGE_RAAD_WAKIL_BANDAR_X",
            "kind": "ASAL_USUL_WILAYAH",
            "from_id": "STRUCT:SALIDO_HOOGE_RAAD",
            "to_id": "STRUCT:BANDAR_X",
            "confidence": "HIGH",
            "quote": "de 4 panigious uijt de soucas en 4 geslagten als maleijo, tiga„",
            "locator": _loc("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0262.txt", "de 4 panigious uijt de soucas en 4 geslagten als maleijo, tiga„"),
            "note": (
                f"{MARK} Keempat pangulu suku (Maleyo, Tigalares, Panny, Campey) merupakan gecommitteerdens perwakilan federasi Sapoelo Boabandaars (Bandar X) "
                "yang ditempatkan di Salido dalam Hooge Raad bentukan VOC 24 Jun 1687 (CD3 & NA 8492 f.0262). Perbandingan Westenenk: alih-alih poetjoek adat nagari, "
                "struktur ini menempatkan VOC (presidie) dan Panglima (vicepreses) di puncak majelis."
            ),
        }
    ]


def build_holders():
    return [
        {
            "holder_id": "H:SULTHAN_ACHMET_CHIA_BAYANG_1667",
            "holder_kind": "NAMED_UNBOUND",
            "identity_status": "UNRESOLVED",
            "period": "1667",
            "place_hint": "Bayang",
            "polity": "BAYANG",
            "source_form": "den sulthan tot Bajang, Achmet Chia",
            "title_line_id": None,
            "evidence": [_ev("CD2", "docs/CD/CD2.md", "heeft den sulthan tot Bajang, Achmet Chia, sulthan")],
            "note": f"{MARK} Penyerah bersama wilayah Sillida dan Pulau Cingkuk kepada Commandeur Jacob Jorisz Pits (Juli 1667, CD II hlm. 369-370). Dicatat terpisah per tahun/berkas dan tidak ditautkan otomatis ke penguasa tahun lain.",
        },
        {
            "holder_id": "H:SULTHAN_MAMET_CHIA_INDRAPURA_1667",
            "holder_kind": "NAMED_UNBOUND",
            "identity_status": "UNRESOLVED",
            "period": "1667",
            "place_hint": "Indrapoura",
            "polity": "INDRAPURA",
            "source_form": "sulthan Mamet Chia van Indrapoura",
            "title_line_id": None,
            "evidence": [_ev("CD2", "docs/CD/CD2.md", "Mam et Chia van Indrapoura, radja van Trousang ende gesamentlyke")],
            "note": f"{MARK} Salah satu dari tiga penguasa tetangga dalam akta penyerahan Sillida & Cingkuk Juli 1667 (CD II hlm. 369-370). Dicatat terpisah dari atestasi Indrapura tahun lain.",
        },
        {
            "holder_id": "H:RADJA_TROUSANG_1667",
            "holder_kind": "NAMED_UNBOUND",
            "identity_status": "UNRESOLVED",
            "period": "1667",
            "place_hint": "Trousang",
            "polity": "OTHER",
            "source_form": "radja van Trousang",
            "title_line_id": None,
            "evidence": [_ev("CD2", "docs/CD/CD2.md", "Mam et Chia van Indrapoura, radja van Trousang ende gesamentlyke")],
            "note": f"{MARK} Penguasa Tarusan dalam akta penyerahan Sillida & Cingkuk Juli 1667 (CD II hlm. 369-370), sebelum penandatanganan pembaruan 1681.",
        },
        {
            "holder_id": "H:SULTHAN_MAMET_CHIA_INDRAPURA_1681",
            "holder_kind": "TITLED_AT_TIME",
            "identity_status": "UNRESOLVED",
            "period": "1681",
            "place_hint": "Indrapoura",
            "polity": "INDRAPURA",
            "source_form": "Jang de Pertuan Sultan Mamet-chia, keyser van Indrapoura",
            "title_line_id": "TITLE:JANG_DE_PERTUAN",
            "evidence": [
                _ev("CD3", "docs/CD/CD3.md", "Achmet-chia tot Ba jang, Jang de Pertuan Sultan Mamet-chia,"),
                _ev("CD3", "docs/CD/CD3.md", "keyser van Indrapoura, en Jang de Pertuan Sulthan Besaar,"),
            ],
            "note": f"{MARK} Pemegang gelar Jang de Pertuan di Indrapura pada pembaruan akta penyerahan Sillida & Cingkuk 27 Feb 1681 (CD III hlm. 256-259).",
        },
        {
            "holder_id": "H:SULTHAN_BESAAR_TROESANG_1681",
            "holder_kind": "TITLED_AT_TIME",
            "identity_status": "UNRESOLVED",
            "period": "1681",
            "place_hint": "Troesang",
            "polity": "OTHER",
            "source_form": "Jang de Pertuan Sulthan Besaar, coning van Troesang",
            "title_line_id": "TITLE:JANG_DE_PERTUAN",
            "evidence": [
                _ev("CD3", "docs/CD/CD3.md", "keyser van Indrapoura, en Jang de Pertuan Sulthan Besaar,"),
                _ev("CD3", "docs/CD/CD3.md", "coning van Troesang, in het jaar naar Mahomets geboorte"),
            ],
            "note": f"{MARK} Raja Tarusan pada pembaruan akta penyerahan Sillida & Cingkuk 27 Feb 1681 (CD III hlm. 256-259); dicatat bersama Achmet-chia (Bayang) dan Mamet-chia (Indrapura).",
        },
        {
            "holder_id": "H:SULTHAN_SAMPOURNA_RADJA_CARBOU_1681",
            "holder_kind": "TITLED_AT_TIME",
            "identity_status": "UNRESOLVED",
            "period": "1681",
            "place_hint": "Pynang",
            "polity": "OTHER",
            "source_form": "sultan Sampourna, alias radja Carbouw",
            "title_line_id": "TITLE:RADJA_CARBOU",
            "evidence": [
                _ev("CD3", "docs/CD/CD3.md", "desen door sultan Sampourna, alias radja Carbouw,"),
                _ev("CD3", "docs/CD/CD3.md", "vryheer en wettig ervbesitter derselver, mitsgaders"),
            ],
            "note": (
                f"{MARK} Penyerah wilayah Painan (Pynang) pada 10 Mar 1681 (CD III hlm. 259-261): berstatus vryheer di Painan sekaligus pounglou/raadsheer di Sillida. "
                "Sumber ini membedakan posisi Radja Carbouw (Painan) dari gouverneur/panglima Sirre Narra di Salido."
            ),
        },
        {
            "holder_id": "H:DATON_SIRI_NARA_SILLIDA_1687",
            "holder_kind": "TITLED_AT_TIME",
            "identity_status": "UNRESOLVED",
            "period": "1687",
            "place_hint": "Sillida",
            "polity": "BANDAR_X",
            "source_form": "den panglima tot Zillida daton sirij narra",
            "title_line_id": "TITLE:SIRY_NARA",
            "evidence": [
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0275.txt", "den panglima tot Zillida daton sirij narra"),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0281.txt", "5 d:os voor den panglima"),
            ],
            "note": (
                f"{MARK} Panglima Salido (Daton Sirij Narra) tahun 1687 (NA 8492 f.0275, f.0281): dicatat terpisah dari radja carbouw inde pijnang pada tabel tunggakan f3074.5.1 dan jatah garam 5 coijangs. "
                "Bukan tokoh yang sama dengan Radja Carbouw."
            ),
        },
        {
            "holder_id": "H:RADJA_CARBOU_PAINAN_1687",
            "holder_kind": "TITLED_AT_TIME",
            "identity_status": "UNRESOLVED",
            "period": "1687",
            "place_hint": "Pijnang (Painan)",
            "polity": "OTHER",
            "source_form": "radja carbouw inde pijnang",
            "title_line_id": "TITLE:RADJA_CARBOU",
            "evidence": [
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0275.txt", "radja carbouw inde pijnang"),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0281.txt", "5. coijangs aen radja carbouw hooft vande pijnangh."),
            ],
            "note": (
                f"{MARK} Kepala Painan (radja carbouw inde pijnang / hooft vande pijnangh) tahun 1687 (NA 8492 f.0275, f.0281), tercatat dengan tunggakan f708.15.- dan jatah garam 5 coijangs "
                "di daftar berbeda dari Daton Sirij Narra (panglima Salido)."
            ),
        },
        {
            "holder_id": "H:KOLEKTIF_REGENT_BATANG_KAPAS_1687",
            "holder_kind": "COLLECTIVE_SPEAKER",
            "identity_status": "UNRESOLVED",
            "period": "1687",
            "place_hint": "Batang Capas",
            "polity": "BANDAR_X",
            "source_form": "Radjas en Regenten der Sapoelaboabandaars (Batang kappar)",
            "title_line_id": None,
            "evidence": [
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0260.txt", "van Batang kappar tello,"),
                _ev("NA8491", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8491_0178.txt", "menigvuldige trouwcoos heden van die van batang cappas"),
            ],
            "note": (
                f"{MARK} Kolektif regent Batang Kapas ('Batang kappar' / 'batang cappas') dalam krisis 1686-1687: bernegosiasi melalui dua radja tandingan dengan EIC sebelum menyerah "
                "dalam Acte van Submissie Banda Sapuluah 24 Jun 1687."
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
