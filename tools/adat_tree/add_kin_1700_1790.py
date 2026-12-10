"""Tujuh sisi kerabat 1705-1719 (GM06, GM07) antar pemegang yang sudah ada. Hanya bila kedua ujung disebut dalam satu kutipan dan masing-masing cocok ke tepat
satu pemegang pada tahun itu. Tanpa UNCLE_NEPHEW (perlu dua kutipan korroborasi), tanpa arah garis keturunan (sumber tidak menyatakan), tanpa penyatuan lintas
ejaan atau tahun. Sisi 'neef' memakai OTHER karena kata itu dapat berarti keponakan atau sepupu. Idempoten: python3 -B tools/adat_tree/add_kin_1700_1790.py"""
import csv, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402
from adat_tree.add_ranji_1700_1790 import locate, volume_of  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
AT = ROOT / "data/research/adat_tree"
SRC = {"RS": "ranji_1700_1790_statements", "PO": "padang_offices_1698_1715"}
NEEF = ("'neef' dalam bahasa Belanda abad ke-18 dapat berarti keponakan atau sepupu; tidak ditentukan. Hubungan ini tidak dibaca sebagai UNCLE_NEPHEW "
        "(validator menuntut dua kutipan korroborasi). ")
GM7_Q = ("Den Maningcaboescn Prince Radja Sourouassa van meeninge soude zijn een nader be- sendinge na Padang te doen en daartoe te gebruyken sijnen neef. "
         "Radja Pasissir gen.', die dan aldaar meteenen stond te trouwen met de dogter van den panglima, dog dit berigt is ten deele onwaar bevonden, dewijl op den "
         "27*^\" octob. uyi de bovenlanden tot Padang ver scheen Sulthan Abdul Jaliel *), ouder broeder van gem. prince")


def _e(eid, frm, to, rel, term, row, quote, names, conf, caveat):
    return {"edge_id": eid, "from": frm, "to": to, "relation": rel, "term": term, "row": row, "quote": quote,
            "name_in_quote": names, "confidence": conf, "caveat": caveat}


EDGES = [
    _e("K:SOUIAN_ABDUI_JAHL_SOEROEASSA_1717", "H:SOUIAN_ABDUI_JAHL_PADANG_1717", "H:RADJA_SOEROEASSA_MINANGKABAU_1717", "SIBLING", "ouder broeder", "RS167",
       "Souian AbduI Jahl.diegezegl wierd te zijn de ouder broeder van den Maningcaboese prins Radja Soeroeassa",
       {"H:SOUIAN_ABDUI_JAHL_PADANG_1717": "Souian AbduI Jahl", "H:RADJA_SOEROEASSA_MINANGKABAU_1717": "Radja Soeroeassa"}, "LOW",
       "Pernyataan 'gezegd te zijn' (dikatakan). Kalimat berikutnya pada bagian yang sama mencatat desas-desus di kalangan penduduk bahwa ia bukan saudara pangeran itu "
       "melainkan seorang yang palsu ('geen broeder [was] van gem. Vorst, maar een valsche'): sumber sendiri mempersengketakan klaim ini, jadi sisi ini mencatat apa yang "
       "dikatakan, tanpa menyatakan hubungan itu ada atau tidak ada."),
    _e("K:ABDUL_JALIEL_SOUROUASSA_1718", "H:SULTHAN_ABDUL_JALIEL_PADANG_1718", "H:RADJA_SOUROUASSA_MINANGKABAU_1718", "SIBLING", "ouder broeder", "RS177", GM7_Q,
       {"H:SULTHAN_ABDUL_JALIEL_PADANG_1718": "Sulthan Abdul Jaliel", "H:RADJA_SOUROUASSA_MINANGKABAU_1718": "Radja Sourouassa"}, "MEDIUM",
       "'gem. prince' menunjuk kembali ke Radja Sourouassa pada kalimat yang sama; ejaan nama pada tahun lain (mis. Soeroeassa 1717) tidak ditautkan."),
    _e("K:PASISSIR_SOUROUASSA_NEEF_1718", "H:RADJA_PASISSIR_PADANG_1718", "H:RADJA_SOUROUASSA_MINANGKABAU_1718", "OTHER", "neef", "RS174", GM7_Q,
       {"H:RADJA_PASISSIR_PADANG_1718": "Radja Pasissir", "H:RADJA_SOUROUASSA_MINANGKABAU_1718": "Radja Sourouassa"}, "LOW",
       NEEF + "Kalimat yang sama menyatakan berita pengiriman Radja Pasissir itu 'ten deele onwaar bevonden' (sebagian tidak benar). Ejaan Pasissir 1718 tidak ditautkan "
       "dengan Pasisir 1719."),
    _e("K:SURUASO_PASISIR_NEEF_1719", "H:RADJA_PASISIR_SURUASO_1719", "H:RADJA_SURUASO_SURUASO_1719", "OTHER", "neef", "RS188",
       "Radja Suruaso zond geen gezantschap, maar een brief door middel van zijn neef Radja Pasisir",
       {"H:RADJA_PASISIR_SURUASO_1719": "Radja Pasisir", "H:RADJA_SURUASO_SURUASO_1719": "Radja Suruaso"}, "LOW",
       NEEF + "Kutipan ini bagian dari catatan editor GM; ejaan Pasisir 1719 tidak ditautkan dengan Pasissir 1718."),
    _e("K:DATOUW_MAHARADJA_LELLO_1711", "H:DATOUW_MAHARAJA_AYOR_BANGIS_1711", "H:MAHARADJA_LELLO_AYOR_BANGIS_1711", "SIBLING", "broeder", "RS082",
       "gesz. Datouw Maharadja on dessolfs broeder Maharadja Lello",
       {"H:DATOUW_MAHARAJA_AYOR_BANGIS_1711": "Datouw Maharadja", "H:MAHARADJA_LELLO_AYOR_BANGIS_1711": "Maharadja Lello"}, "MEDIUM",
       "Pada kutipan yang sama nama ditulis 'Datouw Maharaja' (sebelumnya) dan 'Datouw Maharadja'; 'gesz.' (gemelde) pada kalimat itu menunjuk kembali ke Datouw yang disebut sebelumnya; ejaan berbeda dicatat apa adanya. "
       "'on' pada teks adalah galat OCR dari 'en'."),
    _e("K:MAHKOTA_SULAIMAN_1717", "H:RADJA_MAHKOTA_NOPLACE_1717", "H:RADJA_SULAIMAN_NOPLACE_1717", "PARENT_CHILD", "zoon", "RS163",
       "Radja Sulaiman was de zoon van Gulemai's stiefvader. Radja Mahkota",
       {"H:RADJA_MAHKOTA_NOPLACE_1717": "Radja Mahkota", "H:RADJA_SULAIMAN_NOPLACE_1717": "Radja Sulaiman"}, "LOW",
       "Catatan kaki editor GM, bukan pernyataan sumber VOC. Kalimat itu menyebut Radja Mahkota sebagai stiefvader (ayah tiri) Gulemai dan Sulaiman sebagai 'zoon' Mahkota; "
       "istilah 'zoon' tidak menyatakan ayah kandung atau tiri."),
    _e("K:MAHARADJA_INDRA_MAHARA_LAUWT_1705", "H:MAHARADJA_INDRA_PADANG_1705", "H:MAHARA_LAUWT_PADANG_1705", "SIBLING", "jonger broeder", "PO025",
       "jonger broeder van voorsz. Maharadja Indra, genaamt Mahara Lauwt",
       {"H:MAHARADJA_INDRA_PADANG_1705": "Maharadja Indra", "H:MAHARA_LAUWT_PADANG_1705": "Mahara Lauwt"}, "MEDIUM",
       "Pemilihan 19 Juni 1705 jatuh pada 'jonger broeder' dari Maharadja Indra yang terbunuh. Maharadja Indra tahun lain (1702, 1703, 1711) tidak ditautkan."),
]


def _src_row(rid):
    path = AT / f"{SRC[rid[:2]]}.csv"
    return next(r for r in csv.DictReader(open(path, newline="", encoding="utf-8")) if r["id"] == rid)


def _edge(spec):
    row = dict(_src_row(spec["row"]), quote=spec["quote"])
    a, b, quote = locate(row)
    e = {"edge_id": spec["edge_id"], "from_id": spec["from"], "to_id": spec["to"], "relation_type": spec["relation"],
         "kin_term_source": spec["term"], "quote": quote, "confidence": spec["confidence"], "attested_by_source": True,
         "interpretation_caveat": spec["caveat"],
         "locator": {"file": row["file"], "line_start": a, "line_end": b, "volume": volume_of(row["volume"]) if "volume" in row else "GM06"}}
    if "volume" not in row:
        e["locator"]["volume"] = "GM06"
    return e


def apply(raw):
    seed = json.loads(raw)
    mine = {s["edge_id"] for s in EDGES}
    seed["kin_edges"] = [k for k in seed["kin_edges"] if k["edge_id"] not in mine]
    seed["kin_edges"].extend(_edge(s) for s in EDGES)
    seed["kin_edges"].sort(key=lambda k: k["edge_id"])
    return S.canonical_dumps(seed)


if __name__ == "__main__":
    raw = SEED.read_text(encoding="utf-8")
    out = apply(raw)
    if out != raw:
        SEED.write_text(out, encoding="utf-8")
    print("kin_edges:", len(json.loads(out)["kin_edges"]))
