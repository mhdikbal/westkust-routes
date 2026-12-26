"""Pemodelan 8 Simpul Pasisia & Rantau Tertipis di Graf v2 (1663-1780).

Target: Kroonenburg, Bungo Pasang, Kambang, Lubuk Alung, Siak-Kuantan, Pasaman, Singkil, Air Bangis.
Prinsip:
- Gelar != nama personal; seluruh pemegang baru berstatus `UNRESOLVED`.
- Kutipan diverifikasi verbatim terhadap berkas lokal (mengupas awalan `L<n>\t`).
- Idempoten: python3 -B tools/adat_tree/add_pasisia_rantau_1663_1780.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
MARK = "[pasisia_rantau_1663_1780]"

HTR_7536_0150 = "data/research/htr_extracts/7536_0150.txt"
HTR_7654_0173 = "data/research/htr_extracts/7654_0173.txt"
HTR_8364_0360 = "data/research/htr_extracts/8364_0360.txt"
HTR_8501_0187 = "data/research/htr_extracts/8501_0187.txt"
CD4_FILE = "docs/CD/CD4.md"
DR1663_FILE = "docs/DR/DR1663.md"


def ev(f, a, b, vol, q):
    return {"quote": q, "locator": {"file": f, "line_start": a, "line_end": b, "volume": vol}}


def H(hid, kind, form, place, period, title, evidence, note):
    return {
        "holder_id": hid,
        "holder_kind": kind,
        "identity_status": "UNRESOLVED",
        "period": period,
        "place_hint": place,
        "source_form": form,
        "title_line_id": title,
        "polity": "MINANGKABAU",
        "evidence": evidence,
        "note": f"{MARK} {note}",
    }


HOLDERS = [
    H(
        "H:DATO_SIERE_NARE_BONGEPASSANG_1663",
        "NAMED_UNBOUND",
        "Dato Siere Nare (van wegen die van Songey Pagou over Bongepassang, 1663)",
        "Bunga Pasang",
        "1663",
        None,
        [ev(DR1663_FILE, 34833, 34836, "DR1663", "van wegen die van Songey Pagou over een gehucht, genaemt Bongepassang, omtrent een half my buyten Sillida gelegen, het gesach heeft")],
        "Pemegang otoritas Bungo Pasang atas nama Sungai Pagu yang memimpin 300-400 pasukan bersenjata pada krisis Salido Desember 1663.",
    ),
    H(
        "H:RADJA_MINUASSA_SINCKEL_1693",
        "NAMED_UNBOUND",
        "Radja Minuassa (dogterssoon van radja d'Houlou tot Sinckel, 1693)",
        "Singkil",
        "1693",
        None,
        [ev(CD4_FILE, 6608, 6613, "CD4", "Radja Minuassa,*) by de bergvolckeren bemind, ende een dogterssoon sijnde van den ouden en jegenwoordig tot Sinckel remorerende radja d’Houlou,")],
        "Cucu perempuan Radja d'Houlou (Singkil) yang dicalonkan VOC sebagai juru bicara wilayah Dairi dan Baros (1693).",
    ),
    H(
        "H:REGENTEN_PASSAMAN_CONTRACT_1693",
        "COLLECTIVE_SPEAKER",
        "de regenten, Pounglous, en gemeente van't landschap Passaman (5 Feb 1693)",
        "Pasaman",
        "1693",
        None,
        [ev(HTR_8364_0360, 38, 43, "NA8364", "Dat de regenten, Pounglous, en gemeente van’t landschap Passa„ man beneffens hare onderhoorige negorijen, haar onder de bescherminge van d’EComp:,")],
        "[HTR_UNCHECKED] Dewan regent, penghulu, dan masyarakat Pasaman pada kontrak persekutuan 5 Februari 1693 bersama Nicolaas Spring.",
    ),
    H(
        "H:RADJA_SITTIA_PANGSOR_CHINCOL_1710",
        "NAMED_UNBOUND",
        "radja Sittia Pangsor (Paniglima uijt het pangsorse geslagt na Chincol, 1710)",
        "Singkil",
        "1710",
        None,
        [ev(HTR_7536_0150, 12, 22, "NA7536", "twee Chincollesen uijt het pang„ sorse geslagt na Chincol hadde gesonden om daer de regering te aenvaerden den eenen als Panij glima enden anderen als pan „geia wakiel, synde d’ eerst: genoemde die radja Sittia Pangsor")],
        "[HTR_UNCHECKED] Tokoh keluarga Pangsor asal Singkil yang dikirim Aceh sebagai Panglima ke Singkil dan memicu ketegangan Radja Baros vs Magat Soucat.",
    ),
    H(
        "H:BANDHARA_MOEDA_SINTOE_LOUBOUALONG_1730",
        "NAMED_UNBOUND",
        "bandhara moeda & de negen ponglous van batipoe (sintoe louboualong, 1730)",
        "Lubuk Alung",
        "1730",
        None,
        [ev(HTR_8501_0187, 27, 35, "NA8501", "sintoe louboualong in waarh„t in hare vrijheijt sijn gestelt door bandhara moeda, en de negen ponglous van batipoe mitsg:s door die van oulaccan, en tapa„ kis,")],
        "[HTR_UNCHECKED] Pembebasan Sintuk–Lubuk Alung oleh Bandhara Moeda dan 9 penghulu Batipuah bersama Ulakan dan Tapakis (2 Nov 1730).",
    ),
    H(
        "H:RADJA_JOUHAN_PHALOUWAN_ALAM_1730",
        "NAMED_UNBOUND",
        "radja jouhan phalouwan alam tot oulaccan (1730)",
        "Ulakan",
        "1730",
        None,
        [ev(HTR_8501_0187, 6, 9, "NA8501", "Translaat uijt een maleijtse brieff door radja jouhan phalouwan alam tot oulaccan, aan den E: heer Johan dewolff,")],
        "[HTR_UNCHECKED] Penguasa Ulakan yang melaporkan manuver Soutan Amaas/Soutan Barat serta pembebasan Sintuk–Lubuk Alung.",
    ),
    H(
        "H:KONINGEN_PASSAMANG_KINALI_1760S",
        "COLLECTIVE_SPEAKER",
        "de Koningen van groot en klein Passamang en van Kinali",
        "Pasaman",
        "1765",
        None,
        [ev(HTR_7654_0173, 15, 21, "NA7654", "dat hij gezogt heeft de Koningen van groot en klein Passamang en van Kinali tot enige Con„ =tracten te disponeren,")],
        "[HTR_UNCHECKED] Raja Pasaman Besar, Pasaman Kecil, dan Kinali yang didekati residen Inggris di Natal Richard Maidman.",
    ),
]


def verify_verbatim():
    cache = {}
    for h in HOLDERS:
        for e in h["evidence"]:
            loc = e["locator"]
            fp = ROOT / loc["file"]
            if fp not in cache:
                cache[fp] = fp.read_text(encoding="utf-8", errors="ignore").splitlines()
            lines = cache[fp]
            a, b = max(1, loc["line_start"]), min(len(lines), loc["line_end"])
            stripped = [re.sub(r"^L\d+\t", "", ln) for ln in lines[a - 1 : b]]
            chunk = " ".join(" ".join(stripped).split())
            q = " ".join(e["quote"].split())
            if q not in chunk:
                raise AssertionError(
                    f"Verbatim mismatch in {h['holder_id']} ({loc['file']}:{a}-{b})\n"
                    f"  quote: {q}\n  chunk: {chunk}"
                )


def main():
    verify_verbatim()
    doc = json.loads(SEED.read_text(encoding="utf-8"))
    by_id = {h["holder_id"]: h for h in doc["holders"]}
    added = 0
    updated = 0
    for h in HOLDERS:
        if h["holder_id"] in by_id:
            by_id[h["holder_id"]] = h
            updated += 1
        else:
            by_id[h["holder_id"]] = h
            added += 1
    doc["holders"] = sorted(by_id.values(), key=lambda x: x["holder_id"])
    SEED.write_text(S.canonical_dumps(doc), encoding="utf-8")
    print(f"add_pasisia_rantau_1663_1780: added={added}, updated={updated}, total={len(doc['holders'])}")


if __name__ == "__main__":
    main()
