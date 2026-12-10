"""Enam pemegang bertahun 1682 dari borgtocht Radja Cambang (data/research/adat_tree/kambang_1682_borgtogt_statements.csv; Nationaal Archief 1.04.02 inv. 8488
p. 396-397). Daftar nama tanda tangan Cambang tidak dipecah menjadi pemegang; Commandant VOC bukan pemegang lokal. Tanpa penyatuan dengan pemegang tahun lain.
Penetapan peneliti 'Kambang bagian Bandar X' adalah hipotesis peneliti, bukan temuan sumber. Idempoten: python3 -B tools/adat_tree/add_kambang_1682.py"""
import csv, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
CSV = ROOT / "data/research/adat_tree/kambang_1682_borgtogt_statements.csv"
DOC = "docs/NL-HaNA_1.04.02_8488_p396-397_transkribus.md"
MARK = "Bacaan kambang_1682_borgtogt_statements.csv"
TAIL = " Tahun 1682 berasal dari deskripsi arsip dan dikuatkan oleh klausa penutup (salinan disahkan 8 Juli 1682 oleh jurutulis VOC); transkripsi dirapikan dan diperiksa peneliti terhadap scan."
CAMBANG = (" Penetapan peneliti: Kambang bagian dari Bandar X (Sapuluah Buah Banda); itu hipotesis peneliti, bukan temuan sumber, dan tetap berstatus hipotesis. "
           "Tidak ditautkan dengan Radja Cambang 1663 atau 1667 (tahun dan dokumen berbeda). Pada dokumen ini sang tahanan Baginda Sattij hanya boleh tinggal di Sillida atau Cambangh, "
           "dan gubernur serta pounglous Sillida menjadi penjamin bagi Radja dan regenten Cambangh: lokasi berpori, polity hanya penunjuk, bukan batas tertutup.")


def _h(hid, kind, title, form, place, polity, evid, extra):
    return {"holder_id": hid, "kind": kind, "title_line_id": title, "source_form": form, "place_hint": place, "polity": polity, "evidence": evid, "extra": extra}


HOLDERS = [
    _h("H:RADJA_CAMBANG_BANDAR_X_1682", "NAMED_UNBOUND", None, "Radja Cambangh", "Cambang", "BANDAR_X",
       ["Translaet Maleijtse Borgtogt door den Radja van Cambang en pounglous ende aensienelijckste uijt har egemeente", "was getekent Radja Cambangh"],
       "Radja Cambang yang mengajukan borgtocht dan menandatanganinya, bersama empat pounglous off regenten dan empat tokoh komunitas (tidak dijadikan pemegang)." + CAMBANG),
    _h("H:BAGINDA_SATTIJ_SILLIDA_BANDAR_X_1682", "NAMED_UNBOUND", None, "Baginda Sattij", "Sillida", "BANDAR_X",
       ["aengaende den gevangenen gewesen, Pounglou tot Sillida Baginda Sattij", "sal nergens anders als tot Sillida off tot Cambangh vermogen te wonen ende sigh aldaer moeten onthouden"],
       "Tahanan (pounglou tot Sillida) yang dijaminkan; hanya boleh tinggal di Sillida atau Cambangh. Polity BANDAR_X mengikuti pengelompokan Sillida pada ranji ini; polity hanya penunjuk."),
    _h("H:SIRRENARRA_SILLIDA_1682", "TITLED_AT_TIME", "TITLE:SIRY_NARA", "gouverneur Siri Narra tot Sillida", "Sillida", "BANDAR_X",
       ["bent vens den gouverneur Siri Narra tot SilLida en Pounglous", "getekent de gouverneur Sirrenarra (Sri Nara/Sinaro)"],
       "Gubernur Sillida yang bersama pounglous Sillida menjadi penjamin bagi Radja dan regenten Cambangh; ejaan 'Siri Narra' dan 'Sirrenarra (Sri Nara/Sinaro)' dalam satu dokumen. "
       "Tidak ditautkan dengan Sirre Narra Sillida 1680 atau pemegang lain pada garis gelar yang sama."),
    _h("H:SULTHAN_INDRAPOURA_1682", "NAMED_UNBOUND", None, "Sulthan van Indrapoura", "Indrapoura", "INDRAPURA",
       ["Den Sulthan van Indrapoura verbint sigh mits desen tot borgh voor Radja Adil", "wasgetekentsultganmametchia"],
       "Sulthan van Indrapoura yang menjadi penjamin Radja Adil pada borgtocht kedua (7 Juli 1682, dilewatkan di Padang); tanda tangan tertulis 'sultganmametchia' (HTR tanpa spasi, belum diperiksa ulang terhadap scan). "
       "Tidak ditautkan dengan Sultan Mametchia 1663 atau pemegang Indrapura lain; kesamaan bunyi nama bukan penyatuan."),
    _h("H:RADJA_ADIL_1682", "NAMED_UNBOUND", None, "Radja Adil", None, "OTHER",
       ["voor den persoon Radja Adil", "dat den selven niet meer sal over tweden noch mitdoen tegen d’ E Compagnie"],
       "Orang yang dijamin oleh Sulthan van Indrapoura; tempat kedudukannya tidak tertulis. Tidak ditautkan dengan Radja Adil Majulte 1716 (hoofdregent van Majulte) meskipun namanya sama: "
       "selisih 34 tahun dan dokumen berbeda."),
    _h("H:RADJA_CARBOU_1682", "NAMED_UNBOUND", None, "Radja Carbou", None, "OTHER", ["(Sri Nara/Sinaro) Radja Carbou"],
       "Penandatangan borg bersama gubernur Sillida; tempat kedudukannya tidak tertulis. Tidak ditautkan dengan garis gelar TITLE:RADJA_CARBOU atau pemegang lain."),
    _h("H:SULTAN_NENWEDA_1682", "NAMED_UNBOUND", None, "Sultan Nenweda", None, "OTHER", ["Sultan Nenweda ende Sultan Langit"],
       "Penandatangan borg bersama gubernur Sillida; tempat kedudukannya tidak tertulis."),
    _h("H:SULTAN_LANGIT_1682", "NAMED_UNBOUND", None, "Sultan Langit", None, "OTHER", ["Sultan Nenweda ende Sultan Langit"],
       "Penandatangan borg bersama gubernur Sillida; tempat kedudukannya tidak tertulis."),
]


def _nz(s):
    return re.sub(r"\s+", "", s).lower()


def _locator(lines, quote):
    ln = [n for n, l in enumerate(lines, 1) if _nz(quote) in _nz(l)]
    assert len(ln) == 1, f"kutipan harus tepat satu baris: {quote[:40]!r} -> {ln}"
    return {"file": DOC, "line_start": ln[0], "line_end": ln[0], "volume": "NA8488"}


def _entry(spec, lines):
    return {"holder_id": spec["holder_id"], "holder_kind": spec["kind"], "identity_status": "UNRESOLVED",
            "note": f"{MARK}. Pernyataan borgtocht 26 Juni 1682 (translaat). Nama menurut ejaan yang tertulis; tidak ditautkan dengan pemegang lain, ejaan lain, atau tahun lain. {spec['extra']}{TAIL}",
            "period": "1682", "place_hint": spec["place_hint"], "polity": spec["polity"], "source_form": spec["source_form"], "title_line_id": spec["title_line_id"],
            "evidence": [{"quote": q, "locator": _locator(lines, q)} for q in spec["evidence"]]}


def apply(raw):
    seed = json.loads(raw)
    lines = (ROOT / DOC).read_text(encoding="utf-8").split("\n")
    mine = {s["holder_id"] for s in HOLDERS}
    taken = {h["holder_id"] for h in seed["holders"] if not (h.get("note") or "").startswith(MARK)}
    assert not (mine & taken), f"id bentrok: {mine & taken}"
    seed["holders"] = [h for h in seed["holders"] if h["holder_id"] in taken]
    seed["holders"].extend(_entry(s, lines) for s in HOLDERS)
    seed["holders"].sort(key=lambda h: h["holder_id"])
    return S.canonical_dumps(seed)


if __name__ == "__main__":
    raw = SEED.read_text(encoding="utf-8")
    out = apply(raw)
    if out != raw:
        SEED.write_text(out, encoding="utf-8")
    print("holders:", len(json.loads(out)["holders"]))
