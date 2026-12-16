"""Promosi temuan korpus primer cetak VOC Track 2 (Indrapura I2 x Kerinci) ke
linimasa_events.csv (+11 baris GM4/GM5/GM6/GM7/GM12) dan adat_tree_seed.json (+8 holder).

Aturan ketat:
- Hanya sumber primer tercetak VOC (CD2, GM4-GM7, GM12) yang dipromosikan; sumber sekunder
  (Veevers/SFR) dan Tambo Inderapura tetap terpisah di data/research/indrapura_kerinci_eic/.
- Seluruh holder baru berstatus UNRESOLVED dan tidak ada klaim identitas atau tautan antar-holder.
- Idempoten: python3 -B tools/adat_tree/add_indrapura_kerinci_track2.py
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
MARK = "[indrapura_kerinci_track2]"

_DOC_CACHE = {}


def _ev(vol, relpath, line_start, line_end, quote):
    lines = _DOC_CACHE.setdefault(relpath, (ROOT / relpath).read_text(encoding="utf-8", errors="ignore").splitlines())
    seg = "\n".join(lines[line_start - 1 : line_end])
    norm = lambda s: re.sub(r"\s+", "", s).lower()
    assert norm(quote) in norm(seg), f"Verbatim mismatch: {relpath}:{line_start}-{line_end} -> {quote!r}"
    return {"quote": quote, "locator": {"volume": vol, "file": relpath, "line_start": line_start, "line_end": line_end}}


NEW_HOLDERS = [
    {
        "holder_id": "H:DUA_BELAS_DEPATI_CORINCIEN_1668",
        "holder_kind": "COLLECTIVE_SPEAKER",
        "identity_status": "UNRESOLVED",
        "period": "1668",
        "place_hint": "Kerinci",
        "polity": "OTHER",
        "source_form": "de 12 depaus off outsten van Corincien",
        "title_line_id": None,
        "evidence": [
            _ev("CD2", "docs/cd/CD2.md", 18629, 18655, "met de 12 depaus 4) off outsten van Corincien"),
            _ev("CD2", "docs/cd/CD2.md", 18650, 18655, "sullen gaan, maar ’t selve op Majutta ter marckt"),
        ],
        "note": f"{MARK} Kolektif dua belas depati/penghulu Kerinci dalam traktat emas 1668 bersama Radja Adil Majutta dan tommagon Katip Moeda (CD2 hlm. 410-411). [glosa peneliti 16 Des 2026: \"12 Depati Kerinci ?\", selaras dengan catatan editor CD2 hlm. 410 fn. 4 (\"Schrijffout voor depati's?\")]. Tanpa tautan identitas atau sisi kerabat.",
    },
    {
        "holder_id": "H:CORINTISE_BERGVOLKEREN_1712",
        "holder_kind": "COLLECTIVE_SPEAKER",
        "identity_status": "UNRESOLVED",
        "period": "1712",
        "place_hint": "Kerinci",
        "polity": "OTHER",
        "source_form": "de Corintise bergvolkeren / die van 't Corintsise gebergte",
        "title_line_id": None,
        "evidence": [
            _ev("GM06", "docs/GM/GeneraleMissiven_6.md", 37721, 37722, "on de Corintise bergvolkeren meede genegen waren aldaar ton handel te koomon"),
            _ev("GM06", "docs/GM/GeneraleMissiven_6.md", 38626, 38627, "en hadden die van 't Corintsise gebergte meedo toesegginge gedaen"),
        ],
        "note": f"{MARK} Kelompok masyarakat pegunungan Kerinci yang dilaporkan GM VI (Feb & Nov 1712, hlm. 840, 861) bersedia kembali berdagang ke Indrapura/VOC. [glosa peneliti 16 Des 2026: Corintise = Kerinci (varian ejaan)]. Tidak ditautkan dengan entri tahun lain.",
    },
    {
        "holder_id": "H:EMPAT_HOOFTREGENTEN_SONGY_PAGY_1713",
        "holder_kind": "COLLECTIVE_SPEAKER",
        "identity_status": "UNRESOLVED",
        "period": "1713",
        "place_hint": "Sungai Pagu",
        "polity": "SUNGAI_PAGU",
        "source_form": "de 4 hooftregenten van Songy Pagy",
        "title_line_id": None,
        "evidence": [
            _ev("GM07", "docs/GM/GeneraleMissiven_7.md", 878, 880, "hadden de 4 hooftregenten van Songy Pagy ^) toesegginge gedaen om haer met die van Corintsche"),
        ],
        "note": f"{MARK} Empat kepala negeri Sungai Pagu (GM VII, 20 Nov 1713, hlm. 16) berjanji turun membantu sekutu VOC bersama masyarakat Kerinci (Corintsche) saat ancaman pasukan Radja Gagaralam/Saurouassa. [glosa peneliti 16 Des 2026: Songy Pagy = ejaan lain dari Sungai Pagu].",
    },
    {
        "holder_id": "H:CRINTJESSE_VOLKEREN_1715",
        "holder_kind": "COLLECTIVE_SPEAKER",
        "identity_status": "UNRESOLVED",
        "period": "1715",
        "place_hint": "Kerinci",
        "polity": "OTHER",
        "source_form": "Crintjesse volkeren / volkeren van 't Corintische gebergte",
        "title_line_id": None,
        "evidence": [
            _ev("GM07", "docs/GM/GeneraleMissiven_7.md", 7992, 8006, "soo tot Marangin ') als Crintjesse *), hier"),
            _ev("GM07", "docs/GM/GeneraleMissiven_7.md", 8158, 8159, "dewijl de volkeren van 't Corintische gebergte desel-"),
        ],
        "note": f"{MARK} Atestasi ganda Kerinci pada GM VII (28 Nov 1715, hlm. 175-176 & 179): ke arah timur diundang Sultan Jambi (pembebasan upeti 3 tahun), ke arah barat menjadi pertimbangan pos VOC di Indrapura. [glosa peneliti 16 Des 2026: Crintjesse = ejaan lain dari Kerinci].",
    },
    {
        "holder_id": "H:ZULTHAN_MAMETCHIA_WAFAT_1706",
        "holder_kind": "NAMED_UNBOUND",
        "identity_status": "UNRESOLVED",
        "period": "1706",
        "place_hint": "Indrapura",
        "polity": "INDRAPURA",
        "source_form": "den ouden Zulthan Mametchia (overleden 1706)",
        "title_line_id": None,
        "evidence": [
            _ev("GM06", "docs/GM/GeneraleMissiven_6.md", 19440, 19441, "Tot Indrapoura is overleden den ouden Zulthan Mametchia en dat r\\jk alsoo geraakt aan den jongen Radzja Passisser"),
        ],
        "note": f"{MARK} Catatan wafatnya Sultan Mametchia tua di Indrapura (GM VI, 30 Nov 1706, hlm. 433) dan beralihnya kerajaan ke Radzja Passisser muda. Disimpan terpisah untuk membedakan kronologi pemegang tanpa menggabungkan tokoh secara otomatis.",
    },
    {
        "holder_id": "H:RADJA_SELEMAN_MAJUTTA_1717",
        "holder_kind": "NAMED_UNBOUND",
        "identity_status": "UNRESOLVED",
        "period": "1717",
        "place_hint": "Menjuta",
        "polity": "INDRAPURA",
        "source_form": "Radja Seleman (Majuisen regent)",
        "title_line_id": None,
        "evidence": [
            _ev("GM07", "docs/GM/GeneraleMissiven_7.md", 12214, 12215, "tegens de Majuisen regenten Radja Seleman ^)en Rad ja Mangsor"),
        ],
        "note": f"{MARK} Regent Manjuta yang menjadi sasaran tindakan Inggris sebelum pecahnya perang Sultan Glomat (GM VII, 15 Jan 1717, hlm. 270). Tidak ditautkan ke nama Radja Sulaiman tahun lain.",
    },
    {
        "holder_id": "H:RADJA_MANGSOR_MAJUTTA_1717",
        "holder_kind": "NAMED_UNBOUND",
        "identity_status": "UNRESOLVED",
        "period": "1717",
        "place_hint": "Menjuta",
        "polity": "INDRAPURA",
        "source_form": "Radja Mangsor (Majuisen regent)",
        "title_line_id": None,
        "evidence": [
            _ev("GM07", "docs/GM/GeneraleMissiven_7.md", 12214, 12215, "tegens de Majuisen regenten Radja Seleman ^)en Rad ja Mangsor"),
        ],
        "note": f"{MARK} Regent Manjuta dalam laporan perang EIC-Glomat (GM VII, 15 Jan 1717, hlm. 270). Berbeda wilayah/tahun dan TIDAK ditautkan dengan Radja Mangsor Indrapura 1692 maupun ejaan Mansur lain.",
    },
    {
        "holder_id": "H:RADJA_AGMEICHA_OURY_1717",
        "holder_kind": "NAMED_UNBOUND",
        "identity_status": "UNRESOLVED",
        "period": "1717",
        "place_hint": "Urai",
        "polity": "OTHER",
        "source_form": "den hooftregent tot Oury Radja Agmeicha",
        "title_line_id": None,
        "evidence": [
            _ev("GM07", "docs/GM/GeneraleMissiven_7.md", 12215, 12216, "onthoofden van den hooPdregent tol Oury ') Radja Ag- meicha"),
        ],
        "note": f"{MARK} Kepala regent Urai yang dipenggal pasukan Inggris (GM VII, 15 Jan 1717, hlm. 270, ejaan cetak OCR 'hooPdregent tol Oury'); dicatat editor GM sama dengan Radja Achmatsjah (hlm. 270 fn. 4). Tanpa tautan identitas antar-periode.",
    },
]

# 11 primary VOC printed rows for linimasa_events.csv (validated verbatim against docs/GM/*)
NEW_LINIMASA = [
    {
        "file": "docs/GM/GeneraleMissiven_4.md",
        "s": 36053,
        "e": 36062,
        "row": {
            "source_document": "GM4",
            "source_page": "813-814",
            "book_page": "813-814",
            "event_date_raw": "11 Desember 1685",
            "year": "1685",
            "event_type": "konflik",
            "ruler_actor": "Sultan Indrapura (Mametchia); Commandeur Van Leene; Clement du Jardin (EIC); Majutters",
            "title": "Indrapura membuka akses Inggris usai gagal memperoleh bantuan vs Manjuta dan sengketa cukai dari Van Leene",
            "text_asli": "te admitteren, maer en konden sij deselve *) daar niet U3rt8etten, want hadden hen tegen hare vijanden, de Majutters, met volck en ammunitie van oorlog g'adsisteert, dat sij van den coramand.ï\" Van Leene niet hadde kunnen obtineren ... klagende voorts den Sulthan niet weynig over den voorn.« Van Leene, zoo wegena veelvoudige affronten als verkorting in sijne bedongen goregtigheden. [GeneraleMissiven_4.md:36054-36062]",
            "notes": f"{MARK} SUMBER: Generale Missiven IV (Camphuys, 11 Des 1685), hlm. 813-814. Kesaksian kontemporer korpus cetak VOC yang mendukung kerangka sengketa kontrak bilateral D-6 sebelum memoar Vogel 1690.",
            "era_slug": "pengusiran-penataan",
            "fort_name": "Inderapura",
            "dominion_status": "foreign_orbit",
            "tags": "indrapura|eic|manjuta|d6|gm4|1685",
        },
    },
    {
        "file": "docs/GM/GeneraleMissiven_5.md",
        "s": 24683,
        "e": 24709,
        "row": {
            "source_document": "GM5",
            "source_page": "538-539",
            "book_page": "538-539",
            "event_date_raw": "11 Desember 1692 (kejadian 3 April 1692)",
            "year": "1692",
            "event_type": "suksesi",
            "ruler_actor": "Sulthan Mametchia; Radja Mangsor (sustera soon); Zacharias Coenraats; Anthonie van Heyst; Jan Uyl",
            "title": "Mametchia alihkan pemerintahan ke kemenakan Radja Mangsor akibat utang ke Inggris; 3 oknum Pulau Cingkuak langgar perintah Padang",
            "text_asli": "vermits hij sijne agterstallcn en schulden aan de Engelsen niet kan opbrengen ... als de regeering aan sijn sustera soon Radja Mangsor ^), die hem dog succederen moet ... maar dit bij den commandeur en raad, excepto gem.*^° Uyl, te- regt ingesicn ... (Coenraats en Uyl zijn met stilstand van gage opgeroepen [GeneraleMissiven_5.md:24694-24709]",
            "notes": f"{MARK} SUMBER: Generale Missiven V (Van Outhoorn, 11 Des 1692), hlm. 538-539. Mengoreksi pembacaan sekunder (Veevers h. 213) mengenai peran VOC: Komandan & Dewan Padang menolak memberi pasukan dan Batavia menghukum skors oknum Pulau Cingkuak yang berangkat tanpa izin.",
            "era_slug": "pengusiran-penataan",
            "fort_name": "Inderapura",
            "dominion_status": "internal_conflict",
            "tags": "indrapura|radja-mangsor|pulau-cingkuak|eic|gm5|1692",
        },
    },
    {
        "file": "docs/GM/GeneraleMissiven_6.md",
        "s": 19440,
        "e": 19450,
        "row": {
            "source_document": "GM6",
            "source_page": "433",
            "book_page": "433",
            "event_date_raw": "30 November 1706",
            "year": "1706",
            "event_type": "suksesi",
            "ruler_actor": "Zulthan Mametchia (alm.); Radzja Passisser; Panglima Ticou; Datou Bandhara Radja Darad",
            "title": "Wafatnya Sultan Mametchia tua di Indrapura dan beralihnya takhta kepada Radja Passisser muda",
            "text_asli": "Tot Indrapoura is overleden den ouden Zulthan Mametchia en dat r\\jk alsoo geraakt aan den jongen Radzja Passisser, die gesegt werd geregeert te werden door den bekenden quaadwilligen Panglima Ticou ... Datou bandhara Radja Darad, die aldaar bekend en vermaagschapt, ia, een togtje der waarts te laten doen. [GeneraleMissiven_6.md:19440-19450]",
            "notes": f"{MARK} SUMBER: Generale Missiven VI (Van Hoorn, 30 Nov 1706), hlm. 433. Menjadi pemisah kronologis bahwa Sultan Mametchia wafat 1706 dan berbeda dari penguasa berikutnya Radzja Passisser.",
            "era_slug": "pengusiran-penataan",
            "fort_name": "Inderapura",
            "dominion_status": "internal_conflict",
            "tags": "indrapura|mametchia|radja-passisir|gm6|1706",
        },
    },
    {
        "file": "docs/GM/GeneraleMissiven_6.md",
        "s": 37714,
        "e": 37724,
        "row": {
            "source_document": "GM6",
            "source_page": "840",
            "book_page": "840",
            "event_date_raw": "12 Februari 1712",
            "year": "1712",
            "event_type": "diplomasi",
            "ruler_actor": "Sabandhar Hendrick Vlasvat; Radja Pasissir Barat; Mantris Indrapura; Corintise bergvolkeren",
            "title": "Radja Pasissir Barat ajukan pemulihan pos VOC Indrapura seiring penyatuan Manjuta dan minat dagang Kerinci",
            "text_asli": "desselfa Vorst Radja Pasissir Barat benevens sijne mantrys ... te meer dewijl het rijk van Majutte sig met haor nu weeder stond te vereenigen on de Corintise bergvolkeren meede genegen waren aldaar ton handel te koomon [GeneraleMissiven_6.md:37718-37722]",
            "notes": f"{MARK} SUMBER: Generale Missiven VI (Van Riebeeck, 12 Feb 1712), hlm. 840. Menghubungkan penanaman lada Indrapura dan Manjuta dengan masyarakat pegunungan Kerinci.",
            "era_slug": "pengusiran-penataan",
            "fort_name": "Inderapura",
            "dominion_status": "voc_alliance",
            "tags": "indrapura|kerinci|manjuta|radja-passisir|gm6|1712",
        },
    },
    {
        "file": "docs/GM/GeneraleMissiven_6.md",
        "s": 38625,
        "e": 38634,
        "row": {
            "source_document": "GM6",
            "source_page": "861",
            "book_page": "861",
            "event_date_raw": "26 November 1712",
            "year": "1712",
            "event_type": "administratif",
            "ruler_actor": "Corintsise gebergte; Ministers Padang (VOC)",
            "title": "Janji dagang pegunungan Kerinci mendorong usulan pemindahan faktorij Air Haji ke muara Indrapura",
            "text_asli": "de men ook een grooter toeloop van bergvolkoren en hadden die van 't Corintsise gebergte meedo toesegginge gedaen van weeder bij d'E. Comp. ter handel te zullen komen ... om 't jongst opgeregte factorijtje van Ayer Hadja te verplaatsen na Indrapoura [GeneraleMissiven_6.md:38626-38630]",
            "notes": f"{MARK} SUMBER: Generale Missiven VI (Van Riebeeck, 26 Nov 1712), hlm. 861. Batavia menunda persetujuan sambil menunggu hasil kebun lada baru.",
            "era_slug": "pengusiran-penataan",
            "fort_name": "Inderapura",
            "dominion_status": "voc_alliance",
            "tags": "indrapura|kerinci|air-haji|gm6|1712",
        },
    },
    {
        "file": "docs/GM/GeneraleMissiven_7.md",
        "s": 827,
        "e": 881,
        "row": {
            "source_document": "GM7",
            "source_page": "16",
            "book_page": "16",
            "event_date_raw": "20 November 1713",
            "year": "1713",
            "event_type": "diplomasi",
            "ruler_actor": "Radja Passissir Barat; Radja Gagaralam; Radja Saurouassa; 4 Hooftregenten Songy Pagy; Orang Corintsche",
            "title": "Sultan Indrapura mediasi krisis Padang 1713; empat kepala Sungai Pagu dan Kerinci berjanji membantu sekutu VOC",
            "text_asli": "had men Radja Passissir Barai, Sulthan van Indrapoura. doenmaels tot Padang zijnde, gebruykt om te ondersoeken ... hadden de 4 hooftregenten van Songy Pagy ^) toesegginge gedaen om haer met die van Corintsche *) en andre nabij gelegene bergvolkeren op d'eerste tijding daervan te zullen komen bijspringen. [GeneraleMissiven_7.md:827-880]",
            "notes": f"{MARK} SUMBER: Generale Missiven VII (Van Swoll, 20 Nov 1713), hlm. 16. Menunjukkan peran ganda koridor Indrapura-Sungai Pagu-Kerinci dalam perimbangan Padang.",
            "era_slug": "pengusiran-penataan",
            "fort_name": "Padang",
            "dominion_status": "voc_alliance",
            "tags": "indrapura|sungai-pagu|kerinci|padang|gm7|1713",
        },
    },
    {
        "file": "docs/GM/GeneraleMissiven_7.md",
        "s": 4728,
        "e": 4733,
        "row": {
            "source_document": "GM7",
            "source_page": "101",
            "book_page": "101",
            "event_date_raw": "26 November 1714",
            "year": "1714",
            "event_type": "konflik",
            "ruler_actor": "Rakyat Majutte; Radja Passissir Barat; Inggris (EIC)",
            "title": "Mayoritas penduduk Manjuta mengungsi ke Indrapura menghindari pemerasan Inggris",
            "text_asli": "ook waren die in 'l Majutse rijck mede geëynigt en de meeste volckeren van daer nae Indrapoura onder Radja Passissir Barat geretireert om de gedurige vexatie der Engelse te ontgaan [GeneraleMissiven_7.md:4729-4731]",
            "notes": f"{MARK} SUMBER: Generale Missiven VII (Van Swoll, 26 Nov 1714), hlm. 101. Sumber cetak VOC yang selaras dengan catatan koersi EIC di masa Joseph Collet.",
            "era_slug": "pengusiran-penataan",
            "fort_name": "Inderapura",
            "dominion_status": "voc_alliance",
            "tags": "manjuta|indrapura|eic|vexatie|gm7|1714",
        },
    },
    {
        "file": "docs/GM/GeneraleMissiven_7.md",
        "s": 7990,
        "e": 8009,
        "row": {
            "source_document": "GM7",
            "source_page": "175-176",
            "book_page": "175-176",
            "event_date_raw": "28 November 1715",
            "year": "1715",
            "event_type": "diplomasi",
            "ruler_actor": "Sultan Jambi; Radin Samoed Jacktie; Kepala Marangin & Crintjesse (Kerinci)",
            "title": "Sultan Jambi mengundang penghulu Marangin dan Kerinci serta membebaskan upeti tiga tahun demi lada",
            "text_asli": "desselfs *) onderhoorige volkeren, soo tot Marangin ') als Crintjesse *), hier van kennisse (liet) geven ... waerop de Crintjesse volkeren met beloften van de peperculture te behartigen seer content na hare landen vertrocken sijn. ... aen de pattys of groeten van Maralnlgin den jaer- lijxe tribuyl voor den tijd van drie jaren quydgescholden. [GeneraleMissiven_7.md:7992-8008]",
            "notes": f"{MARK} SUMBER: Generale Missiven VII (Van Swoll, 28 Nov 1715), hlm. 175-176. Memperlihatkan hubungan timur-barat Kerinci ke kesultanan Jambi.",
            "era_slug": "pengusiran-penataan",
            "fort_name": "",
            "dominion_status": "",
            "tags": "jambi|kerinci|merangin|lada|gm7|1715",
        },
    },
    {
        "file": "docs/GM/GeneraleMissiven_7.md",
        "s": 8152,
        "e": 8168,
        "row": {
            "source_document": "GM7",
            "source_page": "179",
            "book_page": "179",
            "event_date_raw": "28 November 1715",
            "year": "1715",
            "event_type": "administratif",
            "ruler_actor": "Sultan Indrapura (Radja Passisir Barat); 10 Mantris; VOC Padang & Hoge Regering",
            "title": "Sultan Indrapura dan 10 mantri ajukan pagar VOC; Padang menonjolkan kedekatan jalur Kerinci",
            "text_asli": "de Sultan van Indrapura met 10 mantris vroeg om een V.O.C, pagar en factorij: het personeel raadt aan.) dat men aldaar een redoutable veldschans behoorde op te werpen ... dewijl de volkeren van 't Corintische gebergte desel- ve nader leggen en de peper van de aangrensende Majutters daardoor tsoo sij meenden) we der soude konnen bemagtigt werden. [GeneraleMissiven_7.md:8152-8160]",
            "notes": f"{MARK} SUMBER: Generale Missiven VII (Van Swoll, 28 Nov 1715), hlm. 179. Melatari misi Bernard Draypon ke Indrapura pada 1716 (CD4 hlm. 483-484).",
            "era_slug": "pengusiran-penataan",
            "fort_name": "Inderapura",
            "dominion_status": "voc_alliance",
            "tags": "indrapura|kerinci|manjuta|pagar|gm7|1715",
        },
    },
    {
        "file": "docs/GM/GeneraleMissiven_7.md",
        "s": 12211,
        "e": 12258,
        "row": {
            "source_document": "GM7",
            "source_page": "270-271",
            "book_page": "270-271",
            "event_date_raw": "15 Januari 1717",
            "year": "1717",
            "event_type": "konflik",
            "ruler_actor": "Sultan Glomat (Gulemat); Radja Seleman; Radja Mangsor; Radja Agmeicha; Radja Pasisser Barat",
            "title": "Sultan Glomat mengungsi ke pegunungan Kerinci usai aksi Inggris atas Urai dan Manjuta; Radja Pasisser tolak tawaran EIC",
            "text_asli": "verfoeyelijke handeling der Engelse tegens de Majuisen regenten Radja Seleman ^)en Rad ja Mangsor , mitsgaders het onthoofden van den hooPdregent tol Oury ') Radja Ag- meicha ... Inmiddels was Sultan Glomat na 't Corintise gebergte geweken ... Ook had den Sultan van Indrapoura Radja Pasisser bij zijn aanwesen op Padang ... hadde afgeslagen en den brief gescheurd. ... waartoe mede 500 slaven van Madagas kar gebruykt wierden [GeneraleMissiven_7.md:12214-12257]",
            "notes": f"{MARK} SUMBER: Generale Missiven VII (Van Swoll, 15 Jan 1717), hlm. 270-271. Menambah detail suaka Kerinci dan 500 budak Madagaskar di Fort Marlborough.",
            "era_slug": "pengusiran-penataan",
            "fort_name": "Inderapura",
            "dominion_status": "foreign_orbit",
            "tags": "gulemat|kerinci|urai|indrapura|eic|madagaskar|gm7|1717",
        },
    },
    {
        "file": "docs/GM/GLOBALISE/GM_12.txt",
        "s": 8953,
        "e": 8958,
        "row": {
            "source_document": "GM12",
            "source_page": "190",
            "book_page": "fol. 190:29-33",
            "event_date_raw": "c. 1754 (GM XII fol. 190)",
            "year": "1754",
            "event_type": "administratif",
            "ruler_actor": "Pemasok Kerinci; EIC Bengkulu; VOC Pulau Cingkuak & Padang",
            "title": "Kayu manis liar terbaik Sumatra dari pegunungan Kerinci disalurkan ke Bengkulu dan Pulau Cingkuak",
            "text_asli": "Ook geeft Sumatra wilde caneel en wel het beste omtrent ’t Corintijs gebergte ... vanwaar d’ Engelse te Bancoeloe deselve bekomen ... is des begeerende even gemackelijk te Poelo Chinco voor de Nederlandse Compagnie te [GM_12.txt:8954-8957]",
            "notes": f"{MARK} SUMBER: Generale Missiven XII (transkripsi GLOBALISE fol. 190:29-33). Memperlihatkan kesinambungan komoditas Kerinci pertengahan abad ke-18 antara pos Inggris Bengkulu dan pos VOC Pulau Cingkuak.",
            "era_slug": "pengusiran-penataan",
            "fort_name": "Pulau Cingkuak",
            "dominion_status": "voc_alliance",
            "tags": "kerinci|kayu-manis|bengkulu|pulau-cingkuak|eic|gm12|1754",
        },
    },
]

FORBIDDEN = re.compile(
    r"\b(terbukti|dikonfirmasi|terkonfirmasi|mengonfirmasi|membuktikan|identik|pasti|mutlak|tuntas)\b|orang yang sama",
    re.I,
)


def _check_text(obj_label, txt):
    m = FORBIDDEN.search(txt or "")
    assert m is None, f"Overclaim word {m.group(0)!r} found in {obj_label}"


def main():
    # Verify NEW_LINIMASA verbatim fragments
    for item in NEW_LINIMASA:
        lines = (ROOT / item["file"]).read_text(encoding="utf-8", errors="ignore").splitlines()
        seg = "\n".join(lines[item["s"] - 1 : item["e"]])
        norm = lambda s: re.sub(r"\s+", "", s).lower()
        body = re.sub(r"\s*\[[^\]]+\]\s*$", "", item["row"]["text_asli"])
        for frag in body.split(" ... "):
            assert norm(frag) in norm(seg), f"Linimasa quote mismatch: {item['file']} -> {frag!r}"
        _check_text(item["row"]["title"], item["row"]["title"] + " " + item["row"]["notes"])

    for h in NEW_HOLDERS:
        _check_text(h["holder_id"], h["note"])

    # Update adat_tree_seed.json idempotently
    seed = json.loads(SEED.read_text(encoding="utf-8"))
    by_id = {h["holder_id"]: h for h in seed["holders"]}
    added_h = 0
    for h in NEW_HOLDERS:
        if h["holder_id"] in by_id:
            idx = next(i for i, x in enumerate(seed["holders"]) if x["holder_id"] == h["holder_id"])
            seed["holders"][idx] = h
        else:
            seed["holders"].append(h)
            added_h += 1

    seed["holders"].sort(key=lambda h: h["holder_id"])
    errs = S.validate(seed)
    assert not errs, f"adat_tree schema validation failed: {errs}"
    SEED.write_text(S.canonical_dumps(seed), encoding="utf-8")

    # Update linimasa_events.csv idempotently
    with LINIMASA.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames
        lin_rows = list(reader)

    have_keys = {(r["source_document"], r["source_page"], r["year"], r["title"]) for r in lin_rows}
    added_l = 0
    for item in NEW_LINIMASA:
        r = item["row"]
        k = (r["source_document"], r["source_page"], r["year"], r["title"])
        if k not in have_keys:
            lin_rows.append(r)
            have_keys.add(k)
            added_l += 1

    with LINIMASA.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\r\n")
        w.writeheader()
        for r in lin_rows:
            w.writerow(r)

    print(f"Track 2 promotion complete: holders={len(seed['holders'])} (+{added_h}), linimasa={len(lin_rows)} (+{added_l}), schema=VALID")


if __name__ == "__main__":
    main()
