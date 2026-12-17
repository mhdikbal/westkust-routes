import re, html, json, time, urllib.request, urllib.parse, xml.etree.ElementTree as ET
UA = {"User-Agent": "research-client"}
def get(url):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return r.read().decode("utf-8", "ignore")
        except Exception as e:
            err = e; time.sleep(1.5)
    return ""
def text(h):
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", h, flags=re.S)
    s = re.sub(r"<br\s*/?>|</p>|</div>|</li>", "\n", s); s = html.unescape(re.sub(r"<[^>]+>", "", s))
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t]+", " ", s)).strip()
# lema modern -> (bentuk pada transkripsi, potongan ejaan lama yang dicari di sitiran)
LEMMAS = [("borgtocht","Borgtogt / borgtogten",["borgtog","borchtoch","borgtoch"]),("borgschrift","borgschrift",["borgschrift"]),("borg","tot borgen stellen",["tot borg","te borge","tot borgen"]),
 ("gedoente","'t gedoente",["gedoent"]),("aanrichten","aenregten",["aenrigt","aanrigt","aenregt","aanregt"]),("onbehoorlijkheid","onbehoorlijckheden",["onbehoor"]),
 ("onlust","onlusten",["onlust"]),("aanzienlijk","aensienelijckste",["aensien","aanzien"]),("gemeente","(e)gemeente",["gemeente","gemeijnte","gemeynte"]),
 ("collationeren","gecollationeert",["collation"]),("oppergebieder","Oppergebieder",["opperge"]),("redoute","Redouwt",["redout","redou"]),
 ("onderdanigheid","onder danigheijt",["onderdanig"]),("gehoorzaamheid","gehoorsaemheijt",["gehoorsaem","gehoorzaam"]),("onderwerping","onderwerpingh",["onderwerp"]),
 ("ordonnantie","ordonnantien",["ordonnan"]),("gevangene","gevangenen",["gevangen"]),("onthouden","sigh onthouden",["onthoud"]),("vermogen","vermogen te wonen",["vermog"]),
 ("zulks","ietssulx",["sulx","zulks"]),("volharden","volherden",["volhard","volherd"]),("translaat","Translaet",["translaat","translaet"])]
out = []
for lem, form, stems in LEMMAS:
    q = urllib.parse.urlencode({"actie": "results", "wdb": "WNT", "lemmodern": lem})
    x = get("https://gtb.ivdnt.org/iWDB/search?" + q); time.sleep(0.8)
    try: root = ET.fromstring(x)
    except Exception: out.append({"lemma": lem, "form": form, "error": "XML tidak terbaca"}); continue
    mains = [r for r in root.iter("result") if r.get("Subentry") != "true" and (r.get("Modern_lemma") or "").strip().lower() == lem]
    ent = []
    for r in mains[:2]:
        art = text(get("https://gtb.ivdnt.org/iWDB/search?actie=article_content&id=%s&wdb=WNT" % r.get("id"))); time.sleep(0.8)
        body = art.split("Modern lemma:", 1)[-1]
        years = sorted({int(y) for y in re.findall(r"\[(1[67]\d\d)", art) if 1600 <= int(y) <= 1700})
        mnl = re.findall(r"(?:Mnl\.|mnl\.)[^.;]{0,90}", art)[:2]
        hit = {s: len(re.findall(s, art, flags=re.I)) for s in stems}
        cites = []
        for m in re.finditer(r"[^.\n]{0,90}\b(?:%s)[^.\n]{0,70}\[(1[67]\d\d)[^\]]*\]" % "|".join(stems), art, flags=re.I):
            cites.append(m.group(0).strip()[:190])
            if len(cites) >= 2: break
        ent.append({"id": r.get("id"), "lemma": r.get("Lemma"), "wc": r.get("Woordsoort"), "etym_def": body[:420].replace("\n", " "), "mnl": mnl, "jaar17": years[:6], "stems": hit, "cites": cites,
                    "url": "https://gtb.ivdnt.org/iWDB/search?actie=article_content&id=%s&wdb=WNT" % r.get("id")})
    out.append({"lemma": lem, "form": form, "entries": ent, "n_main": len(mains)})
json.dump(out, open("hasil.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for o in out:
    if "entries" not in o: print(o["lemma"], o.get("error")); continue
    if not o["entries"]: print(f"{o['lemma']:17s} | TIDAK ADA entri utama WNT"); continue
    e = o["entries"][0]
    print(f"{o['lemma']:17s} | {e['id']:9s} {e['lemma'][:14]:14s} {str(e['wc'])[:12]:12s} | thn17e: {e['jaar17'][:4]} | stem: {e['stems']} | n_utama={o['n_main']}")
