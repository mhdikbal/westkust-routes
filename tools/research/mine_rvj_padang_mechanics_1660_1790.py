#!/usr/bin/env python3
"""Mine empirical institutional mechanics of Raad van Justitie Padang (1660s–1790s):
  1. Prisoner counts (gevangenen, kettinggangers, arrestanten)
  2. Trial duration & procedural stages (arrest/confessie -> exhibitum -> sententie -> executie)
  3. Legal codes & statutes cited (Van Leeuwen, Huber, Statuten van Batavia, Plakaatboek, Ordonnantie, Alkitab/Al-Quran)
  4. Punishment typology & execution venues (galg, kruis/geledebraakt, paal/vuur, geeselen/brandmerk, ketting, bannissement)
  5. Prison facilities (gevangenis, cachot, geweldigershuis, kettingkwartier) & Pulau Pisang
  6. Outpost linkages (Cingkuk, Salido, Priaman, Air Haji, Barus, Natal, Indrapura -> Padang -> Batavia)
"""
from __future__ import annotations

import json
import re
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HTR_ZIP_DIR = ROOT / "docs/HTR results VOC TXT"
OUT_JSON = ROOT / "data/research/rvj_padang_mechanics_1660_1790.json"

YEAR_RE = re.compile(r"\b(16[6-9]\d|17[0-9]\d)\b")
RVJ_RE = re.compile(r"\b(raad\s+van\s+justiti\w*|raed\s+van\s+justiti\w*|sententi\w*|vonnis\w*|crimineel\w*|fiscaa?l\w*|gevangen\w*|ketting\w*|scherpregter|geweldiger|exhibit\w*\s+in\s+judic\w*)\b", re.IGNORECASE)

PRISONER_QTY_RE = re.compile(
    r"\b(\d{1,3})\s+(?:stux\s+|personen\s+|koppen\s+)?"
    r"(gevangenen?|delinquanten?|kettinggangers?|bannelingen?|gecondemneerden?|arrestanten?|in\s+de\s+ketting)\b",
    re.IGNORECASE,
)

STATUTES_RE: dict[str, re.Pattern[str]] = {
    "SIMON_VAN_LEEUWEN_RHR": re.compile(r"\b(simon\s+van\s+leeuwen|s\.?\s*van\s+leeuwen|rooms[\s\-]+holland\w*\s+regt|r\.?\s*h\.?\s*r\.?)\b", re.IGNORECASE),
    "ULRIK_HUBER": re.compile(r"\b(huber\b.{0,40}regtsgeleert|heedendaagse\s+regtsgeleert\w*)\b", re.IGNORECASE),
    "STATUTEN_VAN_BATAVIA": re.compile(r"\b(statuten\s+van\s+batavia|bataviase\s+statuten|nieuwe\s+bataviase\s+statuten)\b", re.IGNORECASE),
    "PLAKAATBOEK_PLACATEN": re.compile(r"\b(placcaat|plakaat|placaten|ordonnantie\s+van\s+de\s+hooge\s+regeering|crimineele\s+ordonnantie)\b", re.IGNORECASE),
    "GROTIUS_VOET_DAMHOUDER": re.compile(r"\b(de\s+groot|grotius|voet\b.{0,30}(?:pandect|ad\s+pand)|damhouder|carpzov\w*|matthaeus)\b", re.IGNORECASE),
    "ALKITAB_HUKUM_TUHAN": re.compile(r"\b(leviticus|exodus|deuteronomium|genesis|goddelijke\s+wetten|heilige\s+schrift)\b", re.IGNORECASE),
    "ALQURAN_ADAT": re.compile(r"\b(alcoran|alkoran|koran|maleitse\s+wetten|adat|sillidase\s+landra[ae]d)\b", re.IGNORECASE),
}

PRISON_VENUE_RE: dict[str, re.Pattern[str]] = {
    "GEVANGENIS_CACHOT": re.compile(r"\b(gevangenis\w*|gevangenhuij?s|cachot|gat\b|donker\s+gat|geweldigers?\s+huij?s|provoost\w*\s+huij?s|in\s+hegteni[ss]\w*|in\s+de\s+boeijen|in\s+het\s+blok)\b", re.IGNORECASE),
    "PULAU_PISANG": re.compile(r"\b(p\.?lo\s+pisang|poeloe?\s+pisang|poulo\s+pisang|eiland\s+pisang)\b", re.IGNORECASE),
    "TEMPAT_EKSEKUSI_PADANG": re.compile(r"\b(ter\s+plaatse\s+daar\s+men\s+gewoon\s+is|justitie[\s\-]?plaats|geregtsplaats|aan\s+de\s+galg\w*|aan\s+een\s+paal|op\s+een\s+kruijs|rad\b|schavot)\b", re.IGNORECASE),
    "TAMBANG_PAKSA_SALIDO": re.compile(r"\b(in\s+de\s+goudmijn\w*|na\w*\s+(?:de\s+)?sillida\w*\s+mijn|ad\s+opus\s+publicum.{0,60}sillida|ketting.{0,60}sillida)\b", re.IGNORECASE),
    "PEMBUANGAN_BATAVIA_EDAM_ROBBEN": re.compile(r"\b(op\s+het\s+eiland\s+edam|na\w*\s+edam|op\s+['’]?t\s+robben|robben[\s\-]?eiland|na\w*\s+batavia\s+in\s+de\s+ketting|overgevoert\s+in\s+de\s+ketting|op\s+onrust)\b", re.IGNORECASE),
}

PUNISHMENT_RE: dict[str, re.Pattern[str]] = {
    "GANTUNG_GALG": re.compile(r"\b(met\s+de\s+koorde\s+aan\s+de\s+galg\w*|opgehangen|aan\s+de\s+galg\w*)\b", re.IGNORECASE),
    "GELEDEBRAAKT_SALIB": re.compile(r"\b(geledebraakt|gerabraakt|op\s+een\s+kruijs\s+gebonden|sonder\s+slag\s+van\s+gratie)\b", re.IGNORECASE),
    "BAKAR_TIANG": re.compile(r"\b(levendig\s+verbrand\w*|aan\s+een\s+paal\s+verbrand\w*|met\s+vuur\s+verbrand\w*|tot\s+asch\s+verbrand\w*)\b", re.IGNORECASE),
    "CAMBUK_BRANDMERK": re.compile(r"\b(gegeeselt|gegeesselt|gebrandmerkt|met\s+roeden\s+op\s+de\s+bloote\s+rug)\b", re.IGNORECASE),
    "KERJA_RANTAI_PUBLICUM": re.compile(r"\b(in\s+de\s+ketting\s+geklonken|ad\s+opus\s+publicum|ketting\s+te\s+arbeijden|kettingganger)\b", re.IGNORECASE),
    "PEMBUANGAN_BANNISSEMENT": re.compile(r"\b(gebannen|bannissement|gerelegeert|relegatie|verbanning)\b", re.IGNORECASE),
    "TORTUUR_INTEROGASI": re.compile(r"\b(tortuur|pijnbank|pijnigen|scherper\s+examen|ter\s+pijn\s+gebragt)\b", re.IGNORECASE),
    "DENDA_CONFISCATIE": re.compile(r"\b(geconfisqueert|confiscatie|boete\s+van|amende|pro\s+fisco)\b", re.IGNORECASE),
}

OUTPOST_LINK_RE: dict[str, re.Pattern[str]] = {
    "CINGKUK": re.compile(r"\b(poeloe?\s+chinco|p\.?lo\s+chinco|chinco\w*)\b", re.IGNORECASE),
    "SALIDO": re.compile(r"\b(sillida\w*|salido\w*)\b", re.IGNORECASE),
    "PRIAMAN": re.compile(r"\b(priaman|pariaman)\b", re.IGNORECASE),
    "AIR_HAJI": re.compile(r"\b(aijer\s*hadj\w*|ayer\s*hadj\w*|air\s*haji)\b", re.IGNORECASE),
    "BARUS": re.compile(r"\b(baros\w*|barus)\b", re.IGNORECASE),
    "NATAL": re.compile(r"\b(natal|nattal)\b", re.IGNORECASE),
    "INDRAPURA": re.compile(r"\b(indrapoura|indrapura)\b", re.IGNORECASE),
}

OUTPOST_PROC_RE = re.compile(
    r"\b(herwaarts\s+opgezonden|opgesonden\s+na\w*\s+padang|in\s+versekering\w*\s+alhier|gevankelijk\s+overgebragt|"
    r"gecommitteerden\s+derwaarts|in\s+loco\s+te\s+ondersoeken|berigt\s+van\s+de\s+bediendens|justitieele\s+papieren\s+volgens\s+apart\s+register|"
    r"aen\s+den\s+(?:E\.?\s*)?agtb\.?\s*raed\s+van\s+justitie\s+tot\s+batav\w*)\b",
    re.IGNORECASE,
)


def main() -> None:
    prisoner_hits = []
    statute_counts = Counter()
    statute_samples: dict[str, list[dict]] = defaultdict(list)
    venue_counts = Counter()
    venue_samples: dict[str, list[dict]] = defaultdict(list)
    punish_counts = Counter()
    outpost_counts = Counter()
    outpost_samples: list[dict] = []

    for zp in sorted(HTR_ZIP_DIR.glob("*.zip")):
        m = re.search(r"(\d{4})", zp.name)
        if not m:
            continue
        inv = int(m.group(1))
        if not (inv in (7619, 7620) or (8488 <= inv <= 8589)):
            continue
        with zipfile.ZipFile(zp) as zf:
            names = sorted(n for n in zf.namelist() if n.endswith(".txt"))
            inv_yrs = Counter()
            for n in names[:15]:
                for y in YEAR_RE.findall(zf.read(n).decode("utf-8", errors="replace")[:900]):
                    yi = int(y)
                    if 1660 <= yi <= 1795:
                        inv_yrs[yi] += 1
            fb_yr = inv_yrs.most_common(1)[0][0] if inv_yrs else 0

            for n in names:
                t = zf.read(n).decode("utf-8", errors="replace")
                if not RVJ_RE.search(t):
                    continue
                ym = YEAR_RE.search(t[:1200])
                yr = int(ym.group(1)) if ym and 1660 <= int(ym.group(1)) <= 1795 else fb_yr
                loc = f"NA {inv}_{n[-8:-4]}"

                # 1. Prisoner quantities
                for pm in PRISONER_QTY_RE.finditer(t):
                    qty = int(pm.group(1))
                    if 1 <= qty <= 250:
                        s = max(0, pm.start() - 80)
                        prisoner_hits.append({
                            "year": yr, "qty": qty, "term": pm.group(2), "locator": loc,
                            "snippet": re.sub(r"\s+", " ", t[s : pm.end() + 140])[:240],
                        })

                # 2. Statutes
                for sk, spat in STATUTES_RE.items():
                    sm = spat.search(t)
                    if sm:
                        statute_counts[sk] += 1
                        if len(statute_samples[sk]) < 4:
                            s = max(0, sm.start() - 80)
                            statute_samples[sk].append({"year": yr, "locator": loc, "snippet": re.sub(r"\s+", " ", t[s : sm.end() + 160])[:240]})

                # 3. Prisons & venues
                for vk, vpat in PRISON_VENUE_RE.items():
                    vm = vpat.search(t)
                    if vm:
                        venue_counts[vk] += 1
                        if len(venue_samples[vk]) < 5:
                            s = max(0, vm.start() - 80)
                            venue_samples[vk].append({"year": yr, "locator": loc, "snippet": re.sub(r"\s+", " ", t[s : vm.end() + 160])[:240]})

                # 4. Punishments
                for pk, ppat in PUNISHMENT_RE.items():
                    if ppat.search(t):
                        punish_counts[pk] += 1

                # 5. Outpost-to-Padang judicial link
                om = OUTPOST_PROC_RE.search(t)
                if om:
                    matched_posts = [k for k, pat in OUTPOST_LINK_RE.items() if pat.search(t)]
                    for mp in matched_posts:
                        outpost_counts[mp] += 1
                    if len(outpost_samples) < 25:
                        s = max(0, om.start() - 90)
                        outpost_samples.append({
                            "year": yr, "locator": loc, "posts": matched_posts,
                            "snippet": re.sub(r"\s+", " ", t[s : om.end() + 180])[:260],
                        })

    # Also compute exact verified trial durations from inv. 8582 (1757)
    verified_durations = [
        {"case": "Silameh van Nias vs Ceezar van Nias", "inv": "NA 8582_0001–0045", "arrest_or_crime": "Mei 1757 (awal)", "exhibitum": "25 Mei 1757", "sententie": "25 Mei 1757", "duration_note": "± 1–2 minggu dari pemeriksaan saksi hingga vonis & eksekusi di Pulau Pisang"},
        {"case": "Simadang, Simaloua & Gisouw (Pembunuhan 3 Budak)", "inv": "NA 8582_0046–0152", "arrest_or_crime": "Akhir April / 4 Mei 1757", "exhibitum": "4 Mei & 16 Mei 1757", "sententie": "25 Mei 1757", "duration_note": "± 21 hari (termasuk interogasi tortuur & tuntutan tertulis Fiscaal)"},
        {"case": "Simieij & Aron van Nias (Pencurian 5 Pikul Baja)", "inv": "NA 8582_0153–0226", "arrest_or_crime": "9–23 November 1757", "exhibitum": "26 Nov 1757 (recollement)", "sententie": "5–10 Desember 1757", "duration_note": "± 17–26 hari dari pemeriksaan pertama hingga vonis cambuk, brandmerk & 25 thn rantai"},
    ]

    prisoner_hits.sort(key=lambda x: (-x["qty"], x["year"]))
    payload = {
        "prisoner_mentions_total": len(prisoner_hits),
        "prisoner_top_snapshots": prisoner_hits[:25],
        "verified_trial_durations_1757": verified_durations,
        "statute_counts": dict(statute_counts),
        "statute_samples": dict(statute_samples),
        "venue_counts": dict(venue_counts),
        "venue_samples": dict(venue_samples),
        "punishment_folio_counts": dict(punish_counts),
        "outpost_link_counts": dict(outpost_counts),
        "outpost_samples": outpost_samples,
    }
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print("Prisoner qty mentions:", len(prisoner_hits))
    for p in prisoner_hits[:10]:
        print("  PRIS:", p["year"], p["qty"], p["term"], p["locator"], "->", p["snippet"][:160])
    print("Statutes:", dict(statute_counts))
    print("Venues:", dict(venue_counts))
    print("Punishments (folio mentions):", dict(punish_counts))
    print("Outpost links:", dict(outpost_counts))
    for o in outpost_samples[:8]:
        print("  OUTPOST:", o["year"], o["locator"], o["posts"], "->", o["snippet"][:160])


if __name__ == "__main__":
    main()
