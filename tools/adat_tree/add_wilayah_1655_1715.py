"""Empat pemegang dari Tugas 38 (data/research/adat_tree/wilayah_1660_1790_statements.csv): tiga sebutan 'Radja <Air Haji>' (1706, 1711, 1712)
dan Maharadja Lelo (Salida 1657). Penjaga pos, garnisun, daftar, dan pelaku non-penguasa TIDAK dijadikan pemegang. Polity BANDAR_X mengikuti
penetapan peneliti (Kambang dan Air Haji bagian dari Bandar X): hipotesis peneliti, bukan temuan sumber; catatan sumber yang tidak sejalan
dicantumkan di catatan pemegang. Idempoten: python3 -B tools/adat_tree/add_wilayah_1655_1715.py"""
import csv, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402
from adat_tree.add_ranji_1700_1790 import _ev  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
CSV = ROOT / "data/research/adat_tree/wilayah_1660_1790_statements.csv"
MARK = "Bacaan wilayah_1660_1790_statements.csv"
AIR_HAJI_DECISION = (" Penetapan peneliti: Air Haji bagian dari Bandar X (Sapuluah Buah Banda); itu hipotesis peneliti, bukan temuan sumber, dan tetap berstatus hipotesis. "
                     "Catatan sumber yang perlu diperhatikan: GM 1702 (WL008) menyebut 'die van Ayer Hadje' dan 'de Sapouloboabandaars' sebagai dua pihak yang didamaikan, "
                     "dan catatan editor GM 1675 (WL005) menempatkan Air Hadji di selatan Sapuluh Buah Bandar; keduanya dicatat tanpa menyatakan penetapan peneliti keliru.")
KAMBANG_DECISION = (" Penetapan peneliti: Kambang bagian dari Bandar X (Sapuluah Buah Banda); itu hipotesis peneliti, bukan temuan sumber, dan tetap berstatus hipotesis. "
                    "Catatan sumber: DR1663 L4488-4525 mencantumkan Cambang pada daftar sepuluh bandar dan kursi Radja Cambang sudah ada pada struktur Bandar X; "
                    "catatan editor GM 1686 (WL042) hanya menyebut Kambang sebagai dorp di Pantai Barat. Tahun tidak tertulis pada kutipan: tahun mengikuti penanggalan pemegang lain "
                    "pada bagian volume yang sama, bukan penanggalan sumber. Konstelasi politik Pantai Barat berpori: polity hanya penunjuk, bukan batas tertutup.")
POROUS_1663 = (" Menurut kutipan, Radja Cambang memiliki di bawahnya pongelou Radja Couto di Batancapas dan Radja Mamet yang tinggal di Sillida: bawahan tertulis bertempat di negeri lain, "
               "jadi hubungan ini tidak mengikuti batas tempat. Nama Radja Couto dan Radja Mamet dicatat apa adanya di sini; tidak dijadikan pemegang dan tidak ditautkan.")
SALIDA_NOTE = " Polity BANDAR_X mengikuti pengelompokan Salida/Sillida (Salido, Banda X) yang sudah dipakai pada ranji ini."


def _h(hid, form, year, rows, place, extra, quote=None):
    return {"holder_id": hid, "source_form": form, "year": year, "rows": rows, "place_hint": place, "extra": extra, "quote": quote}


HOLDERS = [
    _h("H:RADJA_AIRHADJI_BANDAR_X_1706", "den trouwen Radja van Airhadji", 1706, ["WL012"], "Airhadji", AIR_HAJI_DECISION),
    _h("H:RADJA_PASAISIR_AYER_HADJA_BANDAR_X_1711", "Radja Pasaisir", 1711, ["WL015"], "Ayer Hadja", AIR_HAJI_DECISION),
    _h("H:RADJA_AYER_HADJA_BANDAR_X_1712", "Radja Ayer Hadja", 1712, ["WL019"], "Ayer Hadja", AIR_HAJI_DECISION),
    _h("H:RADJA_CAMBANG_BANDAR_X_1663", "Radja Cambang", 1663, ["WL039"], "Cambang", KAMBANG_DECISION + POROUS_1663,
       "De tweede is genaemt Radja Cambang ende heeft onder sich den pongelou Radja Couto in Batancapas en Radja Mamet, in Sillida woonachtig."),
    _h("H:RADJA_CAMBANG_BANDAR_X_1667", "Radja Cambang", 1667, ["WL040"], "Cambang",
       KAMBANG_DECISION + " Kutipan memuat pula empat raetsheeren van de stadt Cambang (kelompok penasihat, tidak dijadikan pemegang).",
       "met de nedrigheyt van Radja Cambang en de vier raetsheeren van de stadt Cambang"),
    _h("H:MAHARADJA_LELO_SALIDA_BANDAR_X_1657", "Maharadja Lelo", 1657, ["WL062"], "Salida", SALIDA_NOTE),
]


def _entry(spec, rows):
    rs = [dict(rows[r], quote=spec["quote"]) if spec.get("quote") else rows[r] for r in spec["rows"]]
    roles = "; ".join(f'{r["id"]}: {r["role_as_written"]}' for r in rs)
    note = (f"{MARK} ({roles}). Sebutan menurut tempat atau nama pada waktu itu seperti tertulis; "
            "tidak ditautkan dengan pemegang lain, ejaan lain, atau tahun lain.")
    if any(r["status"] == "CATATAN_EDITOR" for r in rs):
        note += " Termasuk catatan editor GM (bukan pernyataan sumber VOC)."
    note += spec["extra"]
    return {"holder_id": spec["holder_id"], "holder_kind": "NAMED_UNBOUND", "identity_status": "UNRESOLVED", "note": note,
            "period": str(spec["year"]), "place_hint": spec["place_hint"], "polity": "BANDAR_X", "source_form": spec["source_form"],
            "title_line_id": None, "evidence": [_ev(r) for r in rs]}


def apply(raw):
    seed = json.loads(raw)
    rows = {r["id"]: r for r in csv.DictReader(open(CSV, newline="", encoding="utf-8"))}
    mine = {s["holder_id"] for s in HOLDERS}
    taken = {h["holder_id"] for h in seed["holders"] if not (h.get("note") or "").startswith(MARK)}
    assert not (mine & taken), f"id bentrok dengan pemegang lain: {mine & taken}"
    seed["holders"] = [h for h in seed["holders"] if h["holder_id"] in taken]
    seed["holders"].extend(_entry(s, rows) for s in HOLDERS)
    seed["holders"].sort(key=lambda h: h["holder_id"])
    return S.canonical_dumps(seed)


if __name__ == "__main__":
    raw = SEED.read_text(encoding="utf-8")
    out = apply(raw)
    if out != raw:
        SEED.write_text(out, encoding="utf-8")
    print("holders:", len(json.loads(out)["holders"]))
