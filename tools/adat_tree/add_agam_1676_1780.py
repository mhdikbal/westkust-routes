"""Pemodelan pemegang & kolektif Agam (1676-1759) pada benih ranji, serta 21 baris linimasa Agam (1676-1780).

Prinsip:
- Gelar != nama personal; pemegang lintas waktu/tempat tidak pernah disatukan (identity_status = UNRESOLVED).
- Korpus cetak (GM4, GM5, GM7, GLOBALISE GM_8) dipisahkan dari HTR_UNCHECKED (ditandai eksplisit [HTR_UNCHECKED] pada note).
- Setiap kutipan pada evidence diverifikasi verbatim terhadap berkas locator-nya sebelum menulis.
- Idempoten: python3 -B tools/adat_tree/add_agam_1676_1780.py
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
LINIMASA = ROOT / "data/research/linimasa_events.csv"
MARK = "[agam_1676_1780]"

GM4 = "docs/GM/GeneraleMissiven_4.md"
GM5 = "docs/GM/GeneraleMissiven_5.md"
GM7 = "docs/GM/GeneraleMissiven_7.md"
GM8 = "docs/GM/GLOBALISE/GM_8.txt"

HTR_1557_0860 = "data/research/htr_extracts/NL-HaNA_1.04.02_1557_0860.txt"
HTR_1557_0862 = "data/research/htr_extracts/NL-HaNA_1.04.02_1557_0862.txt"
HTR_8083_0425 = "data/research/htr_extracts/NL-HaNA_1.04.02_8083_0425.txt"
HTR_8365_0537 = "data/research/htr_extracts/NL-HaNA_1.04.02_8365_0537.txt"
HTR_8368_0179 = "data/research/htr_extracts/NL-HaNA_1.04.02_8368_0179.txt"
HTR_8377_0018 = "data/research/htr_extracts/NL-HaNA_1.04.02_8377_0018.txt"
HTR_8488_0088 = "data/research/htr_extracts/NL-HaNA_1.04.02_8488_0088.txt"
HTR_8492_0087 = "data/research/htr_extracts/NL-HaNA_1.04.02_8492_0087.txt"
HTR_8492_0100 = "data/research/htr_extracts/NL-HaNA_1.04.02_8492_0100.txt"
HTR_8502_0014 = "data/research/htr_extracts/NL-HaNA_1.04.02_8502_0014.txt"
HTR_8503_0372 = "data/research/htr_extracts/NL-HaNA_1.04.02_8503_0372.txt"
HTR_8504_0107 = "data/research/htr_extracts/NL-HaNA_1.04.02_8504_0107.txt"
HTR_8511_0143 = "data/research/htr_extracts/NL-HaNA_1.04.02_8511_0143.txt"
HTR_8518_0238 = "data/research/htr_extracts/NL-HaNA_1.04.02_8518_0238.txt"
HTR_8528_0480 = "data/research/htr_extracts/NL-HaNA_1.04.02_8528_0480.txt"
HTR_8528_0485 = "data/research/htr_extracts/NL-HaNA_1.04.02_8528_0485.txt"
HTR_8531_0113 = "data/research/htr_extracts/NL-HaNA_1.04.02_8531_0113.txt"
HTR_8541_0610 = "data/research/htr_extracts/NL-HaNA_1.04.02_8541_0610.txt"
HTR_8556_0264 = "data/research/htr_extracts/NL-HaNA_1.04.02_8556_0264.txt"
HTR_8564_0113 = "data/research/htr_extracts/NL-HaNA_1.04.02_8564_0113.txt"
HTR_8565_0015 = "data/research/htr_extracts/NL-HaNA_1.04.02_8565_0015.txt"
HTR_8572_0128 = "data/research/htr_extracts/NL-HaNA_1.04.02_8572_0128.txt"
HTR_8589_0149 = "data/research/htr_extracts/NL-HaNA_1.04.02_8589_0149.txt"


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
    # Korpus Cetak (GM4, GM5, GM8)
    H("H:RADJA_IBRAHIM_PRIAMAN_AGAM_1676", "NAMED_UNBOUND", "Radja Ibrahim (Priaman-Agam, 1676)", "Agam", "1676", None,
      [ev(GM5, 4209, 4211, "GM05", "totdat hij a.\" 1676, misnoegt sijnde, na de Agammers zig heeft geretircert en vervolgens met deselve tegen d'onse aan gespannen")],
      "[KORPUS_CETAK] Pengungsi Pariaman ke Agam pada 1676 (dilaporkan GM5 28 Feb 1687). Dipisahkan dari Radja Ibrahim van Bato (1722), Radja Ibrahim van Ticou (1733-1736), dan Radja Ibrahim Rembau (1677)."),
    H("H:RADJA_MACOTA_TOEDJOE_COTTAS_1683", "NAMED_UNBOUND", "Radja Macota (Toedjoe Cottas, 1683)", "Agam", "1683", None,
      [ev(GM4, 24822, 24824, "GM04", "dat de Agammers hun mccde wilde laten disponeren, die wel belooft hadden onpartijdig te zullen blijven, maar onder de hand gemelte Orangkaya Bazaar en Radja Macota tegen Padang behulpsaam zijn.")],
      "[KORPUS_CETAK] Pemegang gelar Radja Macota VII Koto yang dibantu diam-diam oleh Agam pada 1683. Dipisahkan tegas dari Radja Macoeta VII Koto (1726-1733)."),
    H("H:AGAMSE_GOUDMIJN_REGENTEN_1697", "TITLED_AT_TIME", "regenten of eygenaars van de Agamse goudmijnen", "Agam", "1697", "TITLE:REGENT",
      [ev(GM5, 38530, 38531, "GM05", "welke de regenten of eygenaars van de Agamse, Songy Payangse, Abouse en Songy Pagouse goudmijnen met de gravers aangaan")],
      "[KORPUS_CETAK] Pemilik/regent tambang emas Agam di hulu Tiku dengan rasio adat 15/16 pekerja : 1/16 pemilik tambang."),
    H("H:LOEBOE_AGAMME_COLLECTIVE_1725", "COLLECTIVE_SPEAKER", "die van Loeboe Agamme (1725)", "Agam", "1725", None,
      [ev(GM8, 2133, 2135, "GM08", "aan die van Padang hadde geclaagt, dat hunne onderdanen 8 48:36  door die van Loeboe Agamme 8 48:37  voor slaven wierden verkogt")],
      "[KORPUS_CETAK] Kolektif Lubuak Agam dalam sengketa penjualan budak dan serangan lintas batas dengan VII Koto pada 1725."),

    # HTR_UNCHECKED (berkas lokal bernomor baris di data/research/htr_extracts/)
    H("H:SULTHAN_BECOPIA_DUABLAS_COTAS_1683", "NAMED_UNBOUND", "sulthan becopia (Duablas Cotas, 1683)", "Agam", "1683", None,
      [ev(HTR_8589_0149, 17, 18, "NA8589", "dat die van Agam mittsgaders sulthan becopia int nederdeel der duablas Cotas")],
      "[HTR_UNCHECKED] Atestasi 1683 di XII Koto bersama Agam. Terpisah dari atestasi 1687 (NA 8492_0087) agar tidak menyatukan tahun."),
    H("H:SULTHAN_BECOPIA_1687", "NAMED_UNBOUND", "sultan becopia (batou bangaun, 1687)", "Agam", "1687", None,
      [ev(HTR_8492_0087, 45, 53, "NA8492", "sultan becopia tot batou bangaun inde duablas Catas")],
      "[HTR_UNCHECKED] Dilaporkan memeras rombongan garam Agam menuju Pariaman dan menjual tawanan ke Aceh sebelum diserbu pasukan pegunungan Agam (NA 8492_0100)."),
    H("H:DATO_SIRINARRA_AGAM_1694", "NAMED_UNBOUND", "hooft Regent dato sirinarra (Agam, 1694)", "Agam", "1694", None,
      [ev(HTR_1557_0860, 5, 6, "NA1557", "Regent uijt het agamse geberghte mahorom afgesant van den hooft Regent dato sirinarra")],
      "[HTR_UNCHECKED] Kepala regent pegunungan Agam (1694). Dibiarkan NAMED_UNBOUND tanpa TITLE:SIRI_NARA_PESISIR_UTARA agar tidak bercampur dengan garis Sri Nara Salido/Sungai Pagu."),
    H("H:MAHOROM_REGENT_AGAM_1694", "TITLED_AT_TIME", "Regent uijt het agamse geberghte mahorom", "Agam", "1694", "TITLE:REGENT",
      [ev(HTR_1557_0860, 4, 6, "NA1557", "de Regent uijt het agamse geberghte mahorom afgesant van den hooft Regent dato sirinarra")],
      "[HTR_UNCHECKED] Utusan Agam yang berunding di benteng Pariaman bersama Boekhouder Steur dan Panglima Radja (25 Jan 1694)."),
    H("H:DATO_BANDHARA_PANJANG_AGAM_1713", "NAMED_UNBOUND", "dato bandhara panjang (IX Koto-Loubou Agam, 1713)", "Agam", "1713", None,
      [ev(HTR_8504_0107, 9, 14, "NA8504", "mitsgaders de gesamentl: regenten van Sambilang Cottas af tot aan Loubon agam toe afgegaan in dato 18:' Januarij 1713. den gesaghebber en raad hebben den brief Ovan dato bandhara panjang")],
      "[HTR_UNCHECKED] Pengirim surat bersama dewan IX Koto hingga Loubou Agam (18 Jan / 22 Mar 1713). Dipisahkan dari Bandhara Panjang Batipuah 1676 tanpa penggabungan orang."),
    H("H:REGENTEN_AGAM_1714", "TITLED_AT_TIME", "gesamentl: Regenten van Agam (1714)", "Agam", "1714", "TITLE:REGENT",
      [ev(HTR_8083_0425, 17, 23, "NA8083", "aan de gesamentl: Regente van agam gesz: in dato 4=e 9ber: 1714.")],
      "[HTR_UNCHECKED] Para regent Agam yang memukul mundur Radja Sijoenjang (surat Padang 4 Nov 1714)."),
    H("H:RADJA_SIJOENJANG_AGAM_1714", "NAMED_UNBOUND", "radja Sijoenjang (lawan Agam, 1714)", "Agam", "1714", None,
      [ev(HTR_8083_0425, 22, 23, "NA8083", "overwinnaars van hun troosten vijand den radja Sijoenjang en zijn aanhang")],
      "[HTR_UNCHECKED] Panglima lawan 5 Nagari Agam (Koto Gadang, Sianok, Guguak, Tabek Sarojo, Koto Tuo) pada 1714 (NA 8377_0018-0019)."),
    H("H:RADJA_MACOETA_TOEDJOE_COTTAS_1727", "TITLED_AT_TIME", "hoofdpongoeloe der toedjoe cottas radja macoeta (1727)", "Agam", "1727", "TITLE:PENGHULU_PONGLOU",
      [ev(HTR_8518_0238, 10, 13, "NA8518", "d’ agammers alhier met hun aanwelsen geklaagd hebben over de quellingen van den hoofdpongoeloe der toedjoe cottas radja macoeta")],
      "[HTR_UNCHECKED] Kepala penghulu VII Koto (1726-1733, wafat Jun 1733) yang bersengketa dengan Agam soal pasar di V Koto. Dipisahkan dari Radja Macota 1683."),
    H("H:RADJA_ANGE_TOEDJOE_COTTAS_1733", "NAMED_UNBOUND", "Radja Ange (Toedjoe Cottas-Agam, 1733)", "Agam", "1733", None,
      [ev(HTR_8528_0485, 6, 8, "NA8528", "Radja Macotta Voor eenige dagen overleeden is, en tegens: Woordig Radja Ange en den ponghoulous Van Aggam")],
      "[HTR_UNCHECKED] Penerus di VII Koto setelah Radja Macotta wafat (Jun 1733), membuat kesepakatan keamanan dengan penghulu Agam. Tidak digabung otomatis dengan Radja Angat 1742."),
    H("H:PONGHOULOUS_AGGAM_1733", "TITLED_AT_TIME", "drie Pongroulous van Aggam (1733)", "Agam", "1733", "TITLE:PENGHULU_PONGLOU",
      [ev(HTR_8528_0480, 14, 16, "NA8528", "Op den 26 Jongtleden baman alhier ver„ scheenen drie Pongroulous van Aggam")],
      "[HTR_UNCHECKED] Tiga penghulu Agam yang hadir berunding di benteng Vredenburg (Pariaman) pada Jun 1733."),
    H("H:PONGELS_SALOEBOE_AGAM_1742", "TITLED_AT_TIME", "Twee Pongels van het gebergte selveboe Agam (1742)", "Agam", "1742", "TITLE:PENGHULU_PONGLOU",
      [ev(HTR_8541_0610, 3, 12, "NA8541", "alhier met Twee Pongels van het gebergte selveboe Agam Jn presentie van d’ Priamanse regen„ ten is verscheenen")],
      "[HTR_UNCHECKED] Dua penghulu Saloeboe Agam (~60 orang) yang menemui Radja Angat dan regent Pariaman untuk membuka kembali balai pasar biji-bijian."),
    H("H:DATO_PATIA_BAWAN_AGAM_1753", "TITLED_AT_TIME", "dato Patia Hoofd regent (Bawan-Agam, 1753)", "Agam", "1753", "TITLE:REGENT",
      [ev(HTR_8556_0264, 7, 13, "NA8556", "eenen dato Patia Hoofd regent, nevens eenen Nachoda Caijd ban„ dhara van de Negorie Allampang en zig noords qualificeerende, als zendelingen van de Negorien Loubou Rcapping, malampa, Compoulan, en andere mindere uijt de districten van Bau„ wa en agam")],
      "[HTR_UNCHECKED] Kepala regent utusan Bawan dan Agam (bersama Nachoda Caijd Bandhara dari Allampang) yang memohon pasar Massang di utara Tiku."),
    H("H:BANDHARA_RADJA_DANAU_AGAM_1759", "TITLED_AT_TIME", "bandhara radja (Danau-Agam, 1759)", "Agam", "1759", "TITLE:REGENT",
      [ev(HTR_8564_0113, 7, 12, "NA8564", "den gewesen hoofd regent der Nego= „rie maleh in't district van Douablas Cottas, bandhara radja, die als hoofd van en met een parthij hier en daar uit de landschappen Dan= =nauw en Agam")],
      "[HTR_UNCHECKED] Mantan kepala Nagari Maleh (XII Koto) yang memimpin pasukan Danau (Maninjau) dan Agam menyerang pos Tiku (Mei 1759). Dipisahkan dari pemegang gelar Bandhara lain."),
]

LCOLS = "source_document,source_page,book_page,event_date_raw,year,event_type,ruler_actor,title,text_asli,notes,era_slug,fort_name,dominion_status,tags".split(",")
LIN = [
    ("GM5", "L4209-4211", "86", "28 Februari 1687 (peristiwa 1676)", "1676", "konflik",
     "Radja Ibrahim (Pariaman); Agammers; EIC (Inggris)",
     "Pelarian Radja Ibrahim ke Agam pada 1676 dan persekutuannya melawan VOC serta Pariaman",
     "totdat hij a.\" 1676, misnoegt sijnde, na de Agammers zig heeft geretircert en vervolgens met deselve tegen d'onse aan gespannen [GeneraleMissiven_5.md L4209-4211]",
     "[KORPUS_CETAK] SUMBER: Generale Missiven V (28 Feb 1687, hlm. 86). Menjadi titik awal keterlibatan Radja Ibrahim dengan Agam (kelak dimanfaatkan EIC pada 1685).",
     "pengusiran-penataan", "Pariaman", "internal_conflict", "agam|pariaman|radja-ibrahim|eic|gm5|1676"),
    ("8488", "0088;0111;0440", "", "April–Desember 1682", "1682", "konflik",
     "Radja Ibrahim; Agammers; Sultan Indrapura; Panglima Radja; Orangcaij Inharadia",
     "Tekanan bersenjata Agam & Radja Ibrahim ke Pariaman serta mediasi Sultan Indrapura",
     "dat de Agammers naer priaman afquamen en voorga ven reden te willen vorderen waerom radia Ebrahim sodaenigh was uijtgebannen [NL-HaNA_1.04.02_8488_0088.txt L17-19]",
     "[HTR_UNCHECKED] Teks mesin HTR, BELUM_DIPERIKSA_PENELITI; locator data/research/htr_extracts/NL-HaNA_1.04.02_8488_0088.txt, _0111.txt, _0440.txt.",
     "pengusiran-penataan", "Pariaman", "internal_conflict", "htr|agam|pariaman|radja-ibrahim|indrapura|1682"),
    ("GM4", "L24822-24824", "556-558", "19 Maret 1683", "1683", "diplomasi",
     "Agammers; IX Koto; Orangkaja Besar Tiku; Radja Macota VII Koto; Radja Ibrahim; Maccassaarsen Sisanti",
     "Pembaruan persahabatan Agam-IX Koto, bantuan terselubung Agam ke Tiku/VII Koto, & pelarian Sisanti",
     "dat de Agammers hun mccde wilde laten disponeren, die wel belooft hadden onpartijdig te zullen blijven, maar onder de hand gemelte Orangkaya Bazaar en Radja Macota tegen Padang behulpsaam zijn. [GeneraleMissiven_4.md L24822-24824]",
     "[KORPUS_CETAK] SUMBER: Generale Missiven IV (19 Mar 1683, hlm. 556-558). Mencatat sayembara VOC atas pelarian Makassar Sisanti bersama Radja Ibrahim.",
     "pengusiran-penataan", "Pariaman", "voc_alliance", "agam|tiku|pariaman|vii-koto|sisanti|gm4|1683"),
    ("8492", "0087;0100", "", "1687 (peristiwa Feb 1687)", "1687", "konflik",
     "Sulthan Becopia (XII Koto); Sultan Larangan; Commandeur Boudens; Agamse bergvolkeren; Aceh",
     "Pemerasan jalur garam Agam & penjualan tawanan ke Aceh oleh Becopia sebelum disergap orang Agam",
     "welcke gevangen hij aende aatchinders voorslaven verkoopt; oock laet hij niet na de bergluijden die uijt agam om zout tekoopen naer Chiaman afkomen optehouden [NL-HaNA_1.04.02_8492_0087.txt L50-53]",
     "[HTR_UNCHECKED] Teks mesin HTR, BELUM_DIPERIKSA_PENELITI; locator data/research/htr_extracts/NL-HaNA_1.04.02_8492_0087.txt & _0100.txt (silang GM5 hlm. 135).",
     "pengusiran-penataan", "Pariaman", "internal_conflict", "htr|agam|becopia|aceh|garam|boudens|1687"),
    ("GM5", "L10760-10768", "227;270;325;410", "23 Desember 1688 (hingga 1691)", "1688", "konflik",
     "Regenten van Oulakkan; Agammers; Commandeur Lesage; putra Panglima Radja",
     "Sengketa cukai kapas 8-10 perahu Sapuluah Buah Banda antara Ulakan dan Agam",
     "Tusschen die van Oulakkan ende de Agaramers is een geschil ontstaen, veroorzaekt doordien van de Soepoela Boabandaara 8 a 10 vaertuygen, met cattoen geladen, daer waren aengekomen [GeneraleMissiven_5.md L10760-10762]",
     "[KORPUS_CETAK] SUMBER: Generale Missiven V (23 Des 1688, hlm. 227; lanjutan hlm. 270, 325, 410). Diselesaikan melalui mediasi Commandeur Lesage dan putra Panglima Radja.",
     "pengusiran-penataan", "Pariaman", "voc_alliance", "agam|ulakan|kapas|lesage|gm5|1688"),
    ("8365", "0537-0540", "", "3 November 1693", "1693", "diplomasi",
     "Pounglous van Agam; Vaandrig Joannes Sas; Panglima Radja; Radja Mampoele",
     "Upaya VOC & Panglima Radja menarik pasokan beras dan padi Agam, IX Koto, dan VII Koto ke Pariaman",
     "doen alle debvoiren, om volgens ordre van d’ E. h:r Command:r, en Raad de agammers te bewegen van dat met hun rijst, en mondt kost tot Priaman souden afkomen [NL-HaNA_1.04.02_8365_0537.txt L17-19]",
     "[HTR_UNCHECKED] Teks mesin HTR, BELUM_DIPERIKSA_PENELITI; locator data/research/htr_extracts/NL-HaNA_1.04.02_8365_0537.txt..0540.txt.",
     "pengusiran-penataan", "Pariaman", "voc_alliance", "htr|agam|pariaman|beras|sas|mampoele|1693"),
    ("1557", "0860-0862", "", "25 Januari 1694", "1694", "diplomasi",
     "Dato Sirinarra (Agam); Mahorom; Pounglous Agam; Boekhouder Steur; Panglima Radja; pedagang Moor Bengkulu",
     "Misi utusan Agam Mahorom (wakil Dato Sirinarra) di Pariaman dan hadiah kain VOC",
     "de Regent uijt het agamse geberghte mahorom afgesant van den hooft Regent dato sirinarra [NL-HaNA_1.04.02_1557_0860.txt L5-6]",
     "[HTR_UNCHECKED] Teks mesin HTR, BELUM_DIPERIKSA_PENELITI; locator data/research/htr_extracts/NL-HaNA_1.04.02_1557_0860.txt..0862.txt. Juga mencatat pedagang Moor dari Bengkulu pada sidang Pariaman.",
     "pengusiran-penataan", "Pariaman", "voc_alliance", "htr|agam|dato-sirinarra|mahorom|steur|moor|1694"),
    ("GM5", "L38529-38534", "758;844", "30 November 1697", "1697", "administratif",
     "Regenten/eigenaars van de Agamse goudmijnen; pekerja tambang",
     "Tambang emas Agam di hulu Tiku dengan rasio bagi hasil adat 15/16 pekerja dan 1/16 pemilik tambang",
     "welke de regenten of eygenaars van de Agamse, Songy Payangse, Abouse en Songy Pagouse goudmijnen met de gravers aangaan, alsoo deselve 15 delen aan de arbeyders laten volgen en slegts een sesthienden deel voor hare geregtigheyd trecken. [GeneraleMissiven_5.md L38530-38533]",
     "[KORPUS_CETAK] SUMBER: Generale Missiven V (30 Nov 1697, hlm. 758, 844). Mencatat lokasi tambang Agam di atas Tiku ('boven Ticou').",
     "pengusiran-penataan", "Tiku", "", "agam|tiku|tambang-emas|bagi-hasil|gm5|1697"),
    ("8368", "0179;0184;0240-0241", "", "5 Februari 1702", "1702", "konflik",
     "Koalisi Pariaman, Pauh, Koto Tangah, Ulakan, Tobo, Agam, V/VII/VIII/IX Koto, Batipuah; Korporal Leendert Orim",
     "Koalisi pesisir-pedalaman mengusir Korporal Leendert Orim dan membakar pagar VOC Pariaman",
     "dat de Priamanders, gesterckt met die van Pauw, Cottatenga, Oulaccan, Cobo, d’Agammers Lima Toejoe selappan en Sambilang Cottas, haar vijandlijk gedwongen hebben [NL-HaNA_1.04.02_8368_0179.txt L8-11]",
     "[HTR_UNCHECKED] Teks mesin HTR, BELUM_DIPERIKSA_PENELITI; locator data/research/htr_extracts/NL-HaNA_1.04.02_8368_0179.txt, _0184.txt, _0240.txt, _0241.txt.",
     "pengusiran-penataan", "Pariaman", "internal_conflict", "htr|agam|pariaman|koalisi|orim|1702"),
    ("8502", "0014-0015;0072", "", "12 Maret 1711", "1711", "konflik",
     "Loeboeagam (Nagari Sigantang); Biri Amar; Soutan Padang Mangis; Radja Jouan Phalouwan Alam (Ulakan); Radja Augit",
     "Suaka pelarian di Sigantang (Lubuak Agam) dan peredaman pasukan ke V Koto oleh kepala Ulakan",
     "weder herstelt te werden inde negorij Sigantang onder het gebied van loeboeagam [NL-HaNA_1.04.02_8502_0015.txt L13-14]",
     "[HTR_UNCHECKED] Teks mesin HTR, BELUM_DIPERIKSA_PENELITI; locator data/research/htr_extracts/NL-HaNA_1.04.02_8502_0014.txt, _0015.txt, _0072.txt.",
     "pengusiran-penataan", "Pariaman", "internal_conflict", "htr|agam|loeboeagam|sigantang|ulakan|1711"),
    ("8503", "0372", "", "1712", "1712", "administratif",
     "VOC Pariaman; 4 sudut benteng Vreedeburg",
     "Penamaan empat sudut benteng Vreedeburg Pariaman menurut 4 penjuru pedalaman: termasuk sudut utara Agam",
     "de oostelijke met de naem van tiga blas cotta, de Zuijdelijke songi pagon, de westelijke ininangcabou en de noordelijke agam benoemd hadde [NL-HaNA_1.04.02_8503_0372.txt L13-15]",
     "[HTR_UNCHECKED] Teks mesin HTR, BELUM_DIPERIKSA_PENELITI; locator data/research/htr_extracts/NL-HaNA_1.04.02_8503_0372.txt.",
     "pengusiran-penataan", "Pariaman", "voc_alliance", "htr|agam|pariaman|vreedeburg|1712"),
    ("8504", "0107;0146-0148", "", "22 Maret 1713", "1713", "diplomasi",
     "Dato Bandhara Panjang; Radja Batipoe; regenten IX Koto, Laras Mangkauwas, Loubou/Saloebou Agam; Panglima Radja",
     "Korespondensi lintas nagari IX Koto hingga Lubuak Agam bersama Batipuah menuju Pariaman",
     "mitsgaders de gesamentl: regenten van Sambilang Cottas af tot aan Loubon agam toe afgegaan in dato 18:' Januarij 1713. [NL-HaNA_1.04.02_8504_0107.txt L9-12]",
     "[HTR_UNCHECKED] Teks mesin HTR, BELUM_DIPERIKSA_PENELITI; locator data/research/htr_extracts/NL-HaNA_1.04.02_8504_0107.txt & _0146.txt..0148.txt.",
     "pengusiran-penataan", "Pariaman", "voc_alliance", "htr|agam|batipuah|ix-koto|bandhara-panjang|1713"),
    ("8377", "0018-0019;0154", "", "6 April – 4 November 1714", "1714", "konflik",
     "5 Nagari Agam (Koto Gadang, Sianok, Guguak, Tabek Sarojo, Koto Tuo); gesamentlijke Regenten van Agam; Radja Sijoenjang; Tijoen; C.E. Hofman; 19 serdadu Bugis",
     "Perlawanan 5 Nagari Agam melawan Radja Sijoenjang & Tijoen serta ucapan selamat Padang",
     "Leed hij mede aanstoot van sommige agammers uijt de 5. negorijs genaamt Cottagadang, Shano, goedoe, Jabe Saroodje, en cotta toea [NL-HaNA_1.04.02_8377_0018.txt L23-26]",
     "[HTR_UNCHECKED] Teks mesin HTR, BELUM_DIPERIKSA_PENELITI; locator data/research/htr_extracts/NL-HaNA_1.04.02_8377_0018.txt & NL-HaNA_1.04.02_8083_0425.txt (4 Nov 1714); berujung pemulangan 19 serdadu Bugis ke Batavia pada Jan 1715 (GM7 hlm. 154).",
     "pengusiran-penataan", "Pariaman", "voc_alliance", "htr|agam|5-nagari|sijoenjang|bugis|1714"),
    ("GM7", "L27034-27038", "599", "30 November 1722", "1722", "konflik",
     "Agammers (3.000-4.000 orang); Pakandangan; Ulakan; Radja Ibrahim van Bato; Souta Moeda van Ticou",
     "Bentrok Pakandangan dengan orang gunung Agam (6 kampung terbakar) dan mobilisasi ke Ulakan",
     "alwaar die van Pankandang hadde last geleden van de bergvolkeren van Agamma, onder de Toedjoe Cottas gelegen [GeneraleMissiven_7.md L27035-27036]",
     "[KORPUS_CETAK] SUMBER: Generale Missiven VII (30 Nov 1722, hlm. 599), disilang dengan NA 8511_0101 & _0143 (3.000-4.000 orang Agam ke Ulakan).",
     "pengusiran-penataan", "Pariaman", "internal_conflict", "agam|pakandangan|ulakan|gm7|1722"),
    ("GM8", "L2134-2140", "48", "20 Oktober 1725 (hingga 1727)", "1725", "konflik",
     "Loeboe Agamme; Toedjoe Kottas (Radja Macoeta); Vaandrig Joost Harmensz; Secretaris Josias Jacobus Sas",
     "Sengketa perbudakan dan penutupan pasar baru Agam di V Koto oleh Radja Macoeta VII Koto",
     "Die van de Toedjoe Kottas aan die van Padang hadde geclaagt, dat hunne onderdanen door die van Loeboe Agamme voor slaven wierden verkogt [GM_8.txt L2134-2139]",
     "[KORPUS_CETAK] SUMBER: GLOBALISE GM_8.txt hlm. 48 (20 Okt 1725), berlanjut pada misi Vaandrig Harmensz (1726, NA 8516_0133) dan Secretaris Sas (1727, NA 8518_0238).",
     "pengusiran-penataan", "Padang", "internal_conflict", "agam|vii-koto|perbudakan|pasar|gm8|1725"),
    ("8528", "0033;0480;0485", "", "3–29 Juni & 15 Desember 1733", "1733", "diplomasi",
     "3 Ponghoulous van Aggam; Radja Ange (VII Koto); Radja Macotta (alm.); Soethan Macoeto; C:t Laba",
     "Wafatnya Radja Macotta, delegasi 3 penghulu Agam di Vredenburg, dan pakta keamanan Radja Ange",
     "Radja Macotta Voor eenige dagen overleeden is, en tegens: Woordig Radja Ange en den ponghoulous Van Aggam Voor 6. Negoryjen op Toutjou Cattas [NL-HaNA_1.04.02_8528_0485.txt L6-8]",
     "[HTR_UNCHECKED] Teks mesin HTR, BELUM_DIPERIKSA_PENELITI; locator data/research/htr_extracts/NL-HaNA_1.04.02_8528_0033.txt, _0480.txt, _0485.txt.",
     "pengusiran-penataan", "Pariaman", "voc_alliance", "htr|agam|radja-ange|vredenburg|1733"),
    ("8531", "0113;0196", "", "1736", "1736", "konflik",
     "Atchinsen Paap Daan die Passie; 200 orang pegunungan Agam / IX Koto; Ragia Ange (VII Koto); Radja Hrahim van Ticou",
     "Pemuka Aceh memimpin 200 orang dari pegunungan Agam / IX Koto turun ke VII Koto mendirikan benteng",
     "uyjt 't agamse gebergte van de Sambelang Cottas, aan het hooft hebbende eenen atchinsen Paap daan die passie, inde toedjatottas voorsz waren [NL-HaNA_1.04.02_8531_0113.txt L23-27]",
     "[HTR_UNCHECKED] Teks mesin HTR, BELUM_DIPERIKSA_PENELITI; locator data/research/htr_extracts/NL-HaNA_1.04.02_8531_0113.txt & _0196.txt.",
     "pengusiran-penataan", "Pariaman", "internal_conflict", "htr|agam|aceh|vii-koto|tiku|1736"),
    ("8541", "0610", "", "24 Januari 1742 (juga 14 Sep 1741)", "1742", "diplomasi",
     "2 Pongels Saloeboe Agam (60 orang); Radja Angat (VII Koto); regenten Pariaman; Vendrig Ryswyk",
     "Dua penghulu Saloeboe Agam memohon pembukaan kembali balai pasar padi di VII Koto",
     "alhier met Twee Pongels van het gebergte selveboe Agam Jn presentie van d’ Priamanse regen„ ten is verscheenen ... om aldaar een Balle weederom op te rigten [NL-HaNA_1.04.02_8541_0610.txt L3-11]",
     "[HTR_UNCHECKED] Teks mesin HTR, BELUM_DIPERIKSA_PENELITI; locator data/research/htr_extracts/NL-HaNA_1.04.02_8541_0610.txt & _8542_0534.txt.",
     "pengusiran-penataan", "Pariaman", "voc_alliance", "htr|agam|saloeboe-agam|pasar|padi|1742"),
    ("8556", "0264", "", "1753", "1753", "diplomasi",
     "Dato Patia; Nachoda Caijd Bandhara (Allampang); utusan Bawan & Agam",
     "Delegasi Bawan dan Agam (Dato Patia & Nachoda Caijd Bandhara) memohon pembukaan kembali pasar Massang",
     "eenen dato Patia Hoofd regent, nevens eenen Nachoda Caijd ban„ dhara van de Negorie Allampang ... uijt de districten van Bau„ wa en agam ... omme inde Negorie massang, of’t noor„ delijkste van ’t territoir van evengem: Ticou„ ... maerkt, en handel blaetzen [NL-HaNA_1.04.02_8556_0264.txt L7-19]",
     "[HTR_UNCHECKED] Teks mesin HTR, BELUM_DIPERIKSA_PENELITI; locator data/research/htr_extracts/NL-HaNA_1.04.02_8556_0264.txt.",
     "pengusiran-penataan", "Tiku", "voc_alliance", "htr|agam|bawan|tiku|massang|dato-patia|1753"),
    ("8564", "0113", "", "10 Mei 1759", "1759", "konflik",
     "Bandhara Radja (eks kepala Maleh XII Koto); koalisi Danau & Agam; Willem van Lier & 20 serdadu Bugis; Radja Passemang Southan Kinalij; Bagindo Maharadja Lillo; Thomas Fips",
     "Serangan Bandhara Radja bersama orang Danau & Agam ke pos Tiku dihadapi 20 serdadu Bugis",
     "bandhara radja, die als hoofd van en met een parthij hier en daar uit de landschappen Dan= =nauw en Agam te samen Gerotte quaad Willige een en andermaal afgekoomen is, om de post op Ticou te beoorlogen [NL-HaNA_1.04.02_8564_0113.txt L9-13]",
     "[HTR_UNCHECKED] Teks mesin HTR, BELUM_DIPERIKSA_PENELITI; locator data/research/htr_extracts/NL-HaNA_1.04.02_8564_0113.txt, _8565_0015.txt (misi kain Thomas Fips ke Loubou Agam), serta _8572_0128.txt (1767).",
     "pengusiran-penataan", "Tiku", "voc_alliance", "htr|agam|danau|tiku|bugis|bandhara-radja|1759"),
    ("dataverse-iish-jpjj0m", "L942;L1332", "", "4 Januari & 14 Maret 1780", "1780", "administratif",
     "2 laki-laki diperbudak asal Agam; penjual/pembeli Tionghoa & Melayu Padang-Batavia",
     "Dua akta Acten van Transport mencatat dua orang diperbudak asal Agam di Padang dan Batavia",
     "\"VOC Archief (Acten van Transport)\" \"6904-346-1\" \"1780-01-04\" \"Padang\" \"Maleijer\" \"Chinees\" \"1\" \"m\" \"van Agam\" ... \"6904-22722-1\" \"1780-03-14\" \"Batavia - Ommelanden\" \"Chinees; Jongst van Padang\" \"Chinees\" \"1\" \"m\" \"van Agam\" [jpjj0m_slave_prices_database.tab L942, L1332]",
     "[DATAVERSE_IISH] SUMBER: data/sources/dataverse_iish/jpjj0m_slave_prices_database.tab L942 & L1332. Memperlihatkan sirkulasi orang asal Agam dalam jaringan niaga budak Padang-Batavia 1780.",
     "pengusiran-penataan", "Padang", "", "dataverse-iish|agam|perbudakan|padang|tionghoa|1780"),
]


def _norm(s):
    return re.sub(r"\s+", " ", s).strip()


def verify_verbatim():
    for h in HOLDERS:
        for e in h["evidence"]:
            loc = e["locator"]
            p = ROOT / loc["file"]
            assert p.exists(), f"Missing locator file: {p}"
            lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
            seg = _norm(" ".join(lines[loc["line_start"] - 1: loc["line_end"]]))
            q = _norm(e["quote"])
            assert q in seg, f"Quote mismatch in {h['holder_id']} ({loc['file']} L{loc['line_start']}-{loc['line_end']}):\n  Q: {q}\n  S: {seg}"


def run():
    verify_verbatim()
    doc = json.loads(SEED.read_text(encoding="utf-8"))
    old_count = len(doc["holders"])
    doc["holders"] = [h for h in doc["holders"] if MARK not in (h.get("note") or "")]
    existing_ids = {h["holder_id"] for h in doc["holders"]}
    for h in HOLDERS:
        assert h["holder_id"] not in existing_ids, f"Duplicate holder_id {h['holder_id']}"
        doc["holders"].append(h)
    doc["holders"].sort(key=lambda h: h["holder_id"])

    errs = S.validate(doc)
    assert not errs, f"Schema validation errors: {errs}"
    SEED.write_text(S.canonical_dumps(doc), encoding="utf-8")

    # Idempotent append to linimasa_events.csv without altering existing raw lines
    raw_text = LINIMASA.read_text(encoding="utf-8")
    raw_lines = raw_text.splitlines(keepends=True)
    header_line = raw_lines[0]
    new_keys = {(x[0], x[1], x[3]) for x in LIN}
    kept_raw = [header_line]
    for line in raw_lines[1:]:
        if not line.strip():
            continue
        parsed = next(csv.reader([line]))
        key = (parsed[0], parsed[1], parsed[3]) if len(parsed) >= 4 else None
        if key not in new_keys:
            kept_raw.append(line if line.endswith("\n") else line + "\n")

    import io
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=LCOLS, lineterminator="\n")
    for row_tup in LIN:
        w.writerow(dict(zip(LCOLS, row_tup)))
    LINIMASA.write_text("".join(kept_raw) + buf.getvalue(), encoding="utf-8")

    with LINIMASA.open(newline="", encoding="utf-8") as f:
        final_rows = list(csv.DictReader(f))
    print(f"OK: seed holders {old_count} -> {len(doc['holders'])}; linimasa {len(raw_lines) - 1} -> {len(final_rows)} rows")


if __name__ == "__main__":
    run()
