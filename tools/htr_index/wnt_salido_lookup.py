#!/usr/bin/env python3
"""Query IVdNT Woordenboek der Nederlandsche Taal (WNT) for Salido technical,
accounting, legal, and [?] terms (1670-1738).

Preserves exact WNT lemma IDs, headings, historical 17th/18th-century attestations,
and URLs. Records German mining loanwords honestly as non-WNT German technical terms
without inventing WNT entries.
"""
from __future__ import annotations

import html
import json
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_JSON = ROOT / "data/research/enclosure_salido/wnt_salido_glossary.json"
UA = {"User-Agent": "westkust-routes-research-client/1.0"}

# (modern WNT lemma, archival form(s) in HTR/DOCX, stems to look for in citations, bab4_note)
DUTCH_LEMMAS = [
    ("afschrijving", "afschrijving / afschrijven / affschrijvinge", ["afschrij", "affschrij"], "Penghapusan buku (budak meninggal/melarikan diri dan susut barang <=3%)."),
    ("staken", "staken / gestaekt / te staaken", ["stak", "staak", "gestaekt"], "Penghentian resmi operasi tambang atas perintah Batavia (1737-1738)."),
    ("abandonneren", "abandoneeren / 't abandoneren / abandonneeren", ["abandon"], "Pelepasan/penelantaran resmi konsesi dan instalasi tambang."),
    ("bepaggering", "bepaggering / paggar / omver gehaald", ["pagger", "bepagger"], "Pagar palisade kayu pengurung enklave (diratakan 16 Jan 1738)."),
    ("pagger", "pagger / bovenpagger / benedenpagger", ["pagger"], "Benteng/kamp berpagar kayu VOC di tambang dan hilir."),
    ("verklaring", "verklaring / verklaringen / declaratie", ["verklar", "verclaar"], "Akta kesaksian tertulis resmi (medis ahli bedah atau inspeksi)."),
    ("opneming", "opneminge / opnemingh en bevindingh", ["opnem", "opneem"], "Audit/inventarisasi fisik serah-terima aset dan persediaan gudang."),
    ("lastpost", "lastpost / lastposten / lastrekening", ["lastpost", "lasten"], "Pos beban/rugi operasional pada pembukuan pos VOC."),
    ("lijfeigene", "lijfeijgenen / lijfijgene / lyfeygene", ["lijfeigen", "lijfeygen", "lijff"], "Istilah hukum-administratif VOC untuk orang terperbudak."),
    ("rantsoen", "rantsoen / rijstrantsoenen / randsoen", ["rantsoen", "randsoen"], "Jatah pangan standar bulanan (40 pon beras/kapita + tambahan 5 pon pekerja berat)."),
    ("schicht", "schichten / schigten", ["schicht", "schigt"], "Giliran kerja / shift penambang dan budak di lorong tambang."),
    ("schacht", "schagt / zuijder-schagt / ziehschagt / vaartschagt", ["schagt", "schacht"], "Sumuran/poros vertikal tambang; bergabung dengan awalan Jerman."),
    ("schot", "schooten / schoten / afschieten", ["schot", "schoot", "schiet"], "Peledakan lubang bor mesiu di batuan keras."),
    ("bergboor", "berghboters / berghborers / bergborens", ["boor", "borer"], "Bor batu tambang (verifikasi varian OCR berghboters/berghborers pada inv. 7964)."),
    ("zitbank", "sitbanck / scheijdebanck", ["zitbank", "sitbanck", "bank"], "Bangku kayu / meja kerja pemilahan bijih atau perabot pos (inv. 7964)."),
    ("instrijken", "instrijken / sonder in stricen", ["instrijk", "strijk"], "Menyapukan/melapiskan lempung atau mortir pada penyangga sumuran (inv. 8536)."),
    ("pennist", "pennisten / pennist", ["pennist"], "Juru tulis / klerek administrasi dan pembukuan VOC (inv. 8536)."),
    ("wondheler", "wondseringen / wondheler / chirurgijn", ["wond"], "Terkait alat bedah/perawatan luka (klene thine wondseringen: spuit/semprit luka berbahan timah)."),
    ("buskruit", "buskruit / buskruijt / buskhuijt", ["buskruit", "buskruijt", "kruit"], "Mesiu untuk peledakan batuan dan pertahanan pos (inv. 8536)."),
    ("smokkelen", "smokelen / smakelen / sworkelen van buskruijt", ["smokkel", "smokel"], "Penyelundupan/penggelapan mesiu di tambang (inv. 8536)."),
    ("brandstichting", "brandstigting / verbranding", ["brandsticht", "brand"], "Pembakaran sengaja/sabotase bangunan tambang (inv. 9372 & 8530, 1733-1735)."),
    ("huurling", "huurlingen", ["huurl"], "Tenaga upahan/kuli sewaan pra-enklave (ekspedisi Thomas de Lima 1681, inv. 1369)."),
    ("boei", "boeij met 5 beugels / boeij met drie beugels", ["boei", "boeij"], "Padanan asli Belanda untuk 'belenggu' (SP-01267 / SP-01344 pada inv. 7964)."),
    ("recognitie", "recognitie / 80 rd=rs recognitie", ["recognit"], "Uang sewa/pengakuan hak garap tambang oleh penguasa lokal (inv. 8510)."),
    ("gerechtigheid", "geregtigheijt / sillidase gerechtigheijt", ["gerechtig"], "Hak/pungutan cukai atau bagian pendapatan otoritas lokal (inv. 8492)."),
    ("soldij", "soldij / zoldij boeken / soldij rekening", ["soldij", "zoldij"], "Buku rekening upah dan potongan pegawai/serdadu VOC (inv. 8526, 8536)."),
    ("spillage", "spellagien / spielagie / ondermaat", ["spillage", "spellag"], "Susut timbang/takar akibat pengangkutan, penguapan, atau penjatahan (inv. 8530, 8536)."),
    ("afdingen", "affugie / fugie / wegloopers", ["fugi", "wegloop"], "Pelarian/desersi orang terperbudak; catat juga padanan Latin-hukum 'affugie' pada inv. 8536."),
]

GERMAN_MINING_TERMS = [
    {"term": "Ziehschagt (Ziehschacht)", "archival_variants": ["Zieschagt", "ziehschagt"], "status": "ISTILAH_TAMBANG_JERMAN_NON_WNT", "meaning_id": "Sumuran derek/kerek vertikal untuk menaikkan bijih, batuan buangan, dan air tambang.", "source": "Leksikon pertambangan Jerman abad ke-17/18 (Bergmannssprache); muncul di inv. 8536 & Bab IV."},
    {"term": "Vaartschagt (Fahrtsschacht)", "archival_variants": ["vaartschagt", "vaard schagt"], "status": "ISTILAH_TAMBANG_JERMAN_NON_WNT", "meaning_id": "Sumuran tangga/lintasan keluar-masuk pekerja tambang secara vertikal.", "source": "Bergmannssprache (Fahrt = tangga tambang); muncul berpasangan dengan Zieschagt di inv. 8536."},
    {"term": "Strosse", "archival_variants": ["strosse", "stroffen", "strossen"], "status": "ISTILAH_TAMBANG_JERMAN_NON_WNT", "meaning_id": "Undakan/jenjang penggalian batuan bertingkat di dalam terowongan tambang.", "source": "Bergmannssprache; muncul di inv. 7964 & 8495 (1682, 1691)."},
    {"term": "Daggang / Velt-oort / Stol", "archival_variants": ["Z:Z:W: daggang", "Princestolle", "velt-oort"], "status": "ISTILAH_TAMBANG_JERMAN_NON_WNT", "meaning_id": "Terowongan dangkal permukaan (Tagegang), ujung muka galian (Feldort), dan galeri datar utama (Stollen).", "source": "Bergmannssprache; Vogel (1704) & inv. 7964, 8495, 8585."},
    {"term": "Oppersteijger / Marckscheijder / Assaijeur", "archival_variants": ["Oppersteijger", "Marckscheijder", "Assaijeur"], "status": "ISTILAH_TAMBANG_JERMAN_NON_WNT", "meaning_id": "Mandor tambang senior (Obersteiger), juru ukur lorong bawah tanah (Markscheider), dan penguji kadar emas/perak (Assayeur/Probierer).", "source": "Hierarki teknis Sachsen/Harz yang diimpor VOC; inv. 7964 & Vogel (1704)."},
    {"term": "Hahnenfechten", "archival_variants": ["hahnenfechten", "Hanen-Gefechte"], "status": "ISTILAH_JERMAN_VOGEL_1704", "meaning_id": "Sabung ayam mingguan di pasar Muaro Tambang yang diamati Vogel (1704: 386-388) sebagai katup pengaman sosial.", "source": "Vogel (1704) / bsb10468472.txt; rujukan Bab IV §4.2.3."},
    {"term": "Verwandroeden / Biene / Verpolst", "archival_variants": ["verwandroeden", "verwand roede", "biene", "verpolst", "verpolts"], "status": "ISTILAH_TEKNIS_TAMBANG_PERLU_CEK_SCAN", "meaning_id": "Istilah pertukangan kayu sumuran tambang (Jerman: Wandruthen = balok penyangga dinding sumuran; Bühne = panggung/pelantar istirahat tiap 8 depa [vadem] untuk bergman; verpolst = diuji/disokong tiang kayu). Perlu pemeriksaan scan asli untuk memastikan bacaan HTR 'verpolts'/'verwandrood'.", "source": "inv. 8536_0030 L13 & 8536_0035 L9-L27 + tradisi Bergmannssprache (Bühne/Wandruthen)."},
    {"term": "Jalimale & Tingangse planken", "archival_variants": ["Jali male planken", "tingangse d=o"], "status": "ISTILAH_LOKAL_NUSANTARA_PERLU_CEK_SCAN", "meaning_id": "Jenis papan kayu lokal/perkapalan Nusantara yang tercatat dalam inventaris sisa gudang Salido 1737/1738 (inv. 8536_0085 L11-L12); bukan lema WNT standar.", "source": "inv. 8536_0085 L11-L12."},
]


def http_get(url: str) -> str:
    last_err = None
    for _ in range(3):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.read().decode("utf-8", "ignore")
        except Exception as exc:
            last_err = exc
            time.sleep(1.0)
    raise RuntimeError(f"HTTP failed for {url}: {last_err}")


def strip_html(raw: str) -> str:
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", raw, flags=re.S)
    s = re.sub(r"<br\s*/?>|</p>|</div>|</li>", "\n", s)
    s = html.unescape(re.sub(r"<[^>]+>", "", s))
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t]+", " ", s)).strip()


def run_lookup() -> dict:
    wnt_entries = []
    errors = []
    for lem, form, stems, note in DUTCH_LEMMAS:
        q = urllib.parse.urlencode({"actie": "results", "wdb": "WNT", "lemmodern": lem})
        search_url = "https://gtb.ivdnt.org/iWDB/search?" + q
        try:
            xml_raw = http_get(search_url)
            root = ET.fromstring(xml_raw)
            time.sleep(0.35)
        except Exception as exc:
            errors.append({"lemma": lem, "error": str(exc)})
            wnt_entries.append({
                "modern_lemma": lem,
                "archival_forms": form,
                "bab4_note": note,
                "status": "LOOKUP_ERROR",
                "error": str(exc),
                "entries": [],
            })
            continue

        mains = [
            r for r in root.iter("result")
            if r.get("Subentry") != "true" and (r.get("Modern_lemma") or "").strip().lower() == lem
        ]
        if not mains:
            mains = [r for r in root.iter("result") if r.get("Subentry") != "true"][:2]

        parsed_entries = []
        for r in mains[:2]:
            eid = r.get("id", "")
            art_url = f"https://gtb.ivdnt.org/iWDB/search?actie=article_content&id={urllib.parse.quote(eid)}&wdb=WNT"
            try:
                art_html = http_get(art_url)
                art = strip_html(art_html)
                time.sleep(0.35)
            except Exception as exc:
                parsed_entries.append({"id": eid, "error": str(exc), "url": art_url})
                continue

            body = art.split("Modern lemma:", 1)[-1] if "Modern lemma:" in art else art
            years = sorted({int(y) for y in re.findall(r"\[([1][5-8]\d\d)", art) if 1580 <= int(y) <= 1760})
            cites = []
            for m in re.finditer(r"[^.\n]{0,80}\b(?:" + "|".join(re.escape(s) for s in stems) + r")[^.\n]{0,80}\[(?:1[5-8]\d\d)[^\]]*\]", art, flags=re.I):
                cites.append(m.group(0).strip()[:220])
                if len(cites) >= 2:
                    break
            parsed_entries.append({
                "id": eid,
                "lemma": r.get("Lemma", ""),
                "modern_lemma": r.get("Modern_lemma", ""),
                "woordsoort": r.get("Woordsoort", ""),
                "definition_excerpt": body[:480].replace("\n", " "),
                "years_17_18c": years[:8],
                "historical_cites": cites,
                "url": art_url,
            })

        wnt_entries.append({
            "modern_lemma": lem,
            "archival_forms": form,
            "bab4_note": note,
            "status": "FOUND_WNT" if parsed_entries else "NOT_FOUND_IN_WNT",
            "entries": parsed_entries,
        })
        print(f"WNT {lem:18s} -> {len(parsed_entries)} entry(ies)")

    payload = {
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "source": "Instituut voor de Nederlandse Taal (INT) — Woordenboek der Nederlandsche Taal (gtb.ivdnt.org/iWDB)",
        "dutch_wnt_entries": wnt_entries,
        "non_wnt_german_and_technical_terms": GERMAN_MINING_TERMS,
        "error_count": len(errors),
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved WNT glossary ({len(wnt_entries)} WNT + {len(GERMAN_MINING_TERMS)} non-WNT) -> {OUT_JSON}")
    return payload


if __name__ == "__main__":
    run_lookup()
